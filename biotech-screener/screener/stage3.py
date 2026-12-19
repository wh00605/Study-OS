"""Stage 3: market cap join, then financial and ownership filter from filings.

Order (user decision 2026-12-19): join market cap from the user's price file
first and fail anything over the cap before reading filings.

Numbers come from SEC XBRL companyfacts and are checked against the filing text
(the number must appear in the filing as printed, in thousands or exact).
Judgement items (debt due, covenants, dilution facilities, ownership, stated
timing) are recorded in review/stage3_review.json; every quote there must
appear verbatim in the cited filing's text or the run stops.
"""
import csv
import json
import logging
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

from .http import Client
from .runway import add_months, runway
from .secenv import load_sec_user_agent

log = logging.getLogger("stage3")
ROOT = Path(__file__).resolve().parent.parent
S1 = ROOT / "output" / "stage1"
S2 = ROOT / "output" / "stage2"
OUT = ROOT / "output" / "stage3"
TEXT = ROOT / "raw" / "stage3" / "text"
REVIEW = ROOT / "review" / "stage3_review.json"

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{:010d}.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{:010d}.json"
DOC_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{nodash}/{doc}"

CASH_TAGS = ["CashAndCashEquivalentsAtCarryingValue"]
STI_TAGS = ["ShortTermInvestments", "MarketableSecuritiesCurrent",
            "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "HeldToMaturitySecuritiesCurrent",
            "DebtSecuritiesAvailableForSaleExcludingAccruedInterestCurrent"]
OCF_TAG = "NetCashProvidedByUsedInOperatingActivities"


class StageError(RuntimeError):
    pass


# ---------- market cap ----------

def trading_days_between(a, b):
    """Weekdays after a up to and including b. No exchange holiday calendar."""
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def market_cap_rows(prices, cfg, today):
    out = []
    for r in prices:
        row = dict(r)
        try:
            px, sh = float(r["price"]), float(r["shares_outstanding"])
        except (TypeError, ValueError):
            out.append(dict(row, mcap="", mcap_status="needs_manual_check", mcap_reason="missing price or shares"))
            continue
        mcap = px * sh
        row["mcap"] = mcap
        age = trading_days_between(date.fromisoformat(r["as_of_date"]), today) if r["as_of_date"] else None
        row["quote_age_trading_days"] = age
        if mcap > cfg["market_cap"]["max_usd"]:
            row.update(mcap_status="fail", mcap_reason=f"market cap ${mcap/1e9:.2f}bn above ${cfg['market_cap']['max_usd']/1e9:.0f}bn cap")
        elif age is None or age > cfg["price_staleness_trading_days"]:
            row.update(mcap_status="needs_manual_check", mcap_reason=f"quote {r['as_of_date']} is {age} trading days old")
        else:
            row.update(mcap_status="ok", mcap_reason="")
        flags = []
        if mcap < cfg["market_cap"]["soft_floor_flag_usd"]:
            flags.append(f"microcap: ${mcap/1e6:.0f}m below ${cfg['market_cap']['soft_floor_flag_usd']/1e6:.0f}m soft floor (liquidity)")
        if mcap > cfg["market_cap"]["max_usd"] and mcap < cfg["market_cap"]["max_usd"] * 1.05:
            flags.append("borderline: within 5% above the cap; excluded strictly for v1")
        row["mcap_flags"] = "; ".join(flags)
        out.append(row)
    return out


# ---------- XBRL ----------

def _usd(facts, tag):
    return facts.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {}).get("USD", [])


def instant(facts, tag, when):
    vals = [f for f in _usd(facts, tag) if f.get("end") == when and "start" not in f]
    if not vals:
        return None
    vals.sort(key=lambda f: f.get("filed", ""))
    return vals[-1]


def quarterly_ocf(facts):
    """Discrete quarterly operating cash flow from YTD/annual facts.

    Returns {end_date: (value, how, accn)} where how says whether the quarter was
    reported directly or derived by differencing cumulative periods.
    """
    by = {}
    for f in _usd(facts, OCF_TAG):
        if "start" in f:
            by[(f["start"], f["end"])] = f
    out = {}
    for (s, e), f in by.items():
        days = (date.fromisoformat(e) - date.fromisoformat(s)).days
        if 80 <= days <= 100:
            out[e] = (f["val"], f"reported {s}..{e}", f["accn"])
    for (s, e), f in by.items():
        if e in out:
            continue
        # previous cumulative period with the same start, ending ~3 months before e
        prev = [(s2, e2) for (s2, e2) in by if s2 == s and 75 <= (date.fromisoformat(e) - date.fromisoformat(e2)).days <= 100]
        if prev:
            pf = by[prev[0]]
            out[e] = (f["val"] - pf["val"], f"derived {s}..{e} minus {s}..{prev[0][1]}", f["accn"])
    return out


def burn_figures(facts):
    q = quarterly_ocf(facts)
    if not q:
        return None
    ends = sorted(q, reverse=True)
    last = ends[0]
    chain = [last]
    for e in ends[1:]:
        gap = (date.fromisoformat(chain[-1]) - date.fromisoformat(e)).days
        if 80 <= gap <= 100:
            chain.append(e)
        if len(chain) == 4:
            break
    ttm = sum(q[e][0] for e in chain) if len(chain) == 4 else None
    ytd = [f for f in _usd(facts, OCF_TAG) if f.get("end") == last and "start" in f]
    ytd = max(ytd, key=lambda f: (date.fromisoformat(f["end"]) - date.fromisoformat(f["start"])).days) if ytd else None
    return {"balance_date": last, "ocf_ytd": ytd["val"] if ytd else None,
            "ocf_ytd_period": f"{ytd['start']}..{ytd['end']}" if ytd else "", "ocf_q": q[last][0], "ocf_q_how": q[last][1], "ocf_q_accn": q[last][2],
            "ocf_ttm": ttm, "ttm_quarters": chain if len(chain) == 4 else chain,
            "quarters": {e: q[e][0] for e in chain}}


def cash_figures(facts, when):
    cash = None
    for t in CASH_TAGS:
        cash = instant(facts, t, when)
        if cash:
            ctag = t
            break
    sti, stag = None, ""
    found = [(t, instant(facts, t, when)) for t in STI_TAGS]
    found = [(t, f) for t, f in found if f]
    if found:
        stag, sti = max(found, key=lambda x: x[1]["val"])
    return {"cash": cash["val"] if cash else None, "cash_tag": ctag if cash else "",
            "cash_accn": cash["accn"] if cash else "",
            "sti": sti["val"] if sti else 0.0, "sti_tag": stag,
            "sti_all": {t: f["val"] for t, f in found}}


# ---------- filing text ----------

def html_to_text(html):
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style"]):
        t.decompose()
    for t in soup.find_all(style=re.compile(r"display:\s*none")):
        t.decompose()
    txt = soup.get_text(" ")
    txt = txt.replace("\xa0", " ").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", txt)


def number_in_text(val, text):
    """Is this USD value printed in the filing (in thousands, or exact)?"""
    if val is None:
        return False
    forms = {f"{round(val / 1000):,}", f"{round(val):,}", f"{round(-val / 1000):,}"}
    return any(re.search(r"(?<![\d,.])" + re.escape(x) + r"(?![\d,])", text) for x in forms if x not in ("0", "-0"))


def latest(sub, forms, before=None):
    rec = sub["filings"]["recent"]
    rows = [r for r in zip(rec["form"], rec["accessionNumber"], rec["filingDate"],
                           rec["primaryDocument"], rec["reportDate"]) if r[0] in forms]
    rows.sort(key=lambda r: r[2], reverse=True)
    return rows[0] if rows else None


def fetch_doc(client, cik, row):
    form, acc, fdate, doc, rdate = row
    url = DOC_URL.format(cik=cik, nodash=acc.replace("-", ""), doc=doc)
    path = TEXT / f"{cik}_{acc}.txt"
    if not path.exists():
        html, _ = client.get_text(url)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html_to_text(html))
    return {"form": form, "accession": acc, "filing_date": fdate, "report_date": rdate,
            "url": url, "text_path": str(path.relative_to(ROOT))}


SNIPPET_GROUPS = {
    "liquidity": [r"cash,? (?:and )?cash equivalents(?:,| and)[^.]{0,80}?(?:of|totaled|were|was) (?:approximately )?\$[\d.,]+ (?:million|billion)"],
    "going_concern": [r"substantial doubt", r"going concern"],
    "runway_statement": [r"sufficient to fund", r"fund our operat\w+ (?:into|through|for at least)"],
    "atm_shelf": [r"at[- ]the[- ]market", r"sales agreement", r"shelf registration", r"Form S-3"],
    "warrants_converts": [r"pre-funded warrants", r"warrants to purchase", r"convertible (?:senior )?notes", r"convertible preferred"],
    "debt_covenants": [r"term loan", r"loan (?:and security )?agreement", r"credit (?:agreement|facility)",
                       r"minimum (?:cash|liquidity)", r"financial covenant", r"maturity date", r"principal amount"],
    "ownership": [r"exclusive license", r"license agreement", r"royalt(?:y|ies)", r"milestone payments?",
                  r"worldwide rights", r"wholly[- ]owned", r"in-licens", r"collaboration agreement"],
    "timing": [r"top-?line", r"data readout", r"readout", r"expect(?:s|ed)? to (?:report|announce)",
               r"anticipate(?:s|d)? (?:reporting|announcing)", r"primary completion"],
}


def snippets(text, patterns, width=260, limit=6):
    out, seen = [], []
    for p in patterns:
        for m in re.finditer(p, text, re.I):
            if any(abs(m.start() - s) < width for s in seen):
                continue
            seen.append(m.start())
            a = max(0, m.start() - width // 2)
            out.append(text[a:m.end() + width])
            if len(out) >= limit:
                return out
    return out


# ---------- evidence ----------

def trial_rows():
    st1 = {}
    for f in ("bucket_A_industry_led", "bucket_B_collaborator_led"):
        for r in csv.DictReader(open(S1 / f"{f}.csv")):
            st1[r["nct_id"]] = r
    out = defaultdict(list)
    for r in csv.DictReader(open(S2 / "sponsor_trial_pairs.csv")):
        if r["status"] == "matched_domestic":
            s = st1[r["nct_id"]]
            out[r["ticker"]].append({"nct_id": r["nct_id"], "bucket": r["bucket"], "sponsor_raw": r["sponsor_raw"],
                                     "primary_completion_date": s["primary_completion_date"],
                                     "primary_completion_type": s["primary_completion_type"],
                                     "interventions": s["interventions"], "conditions": s["conditions"],
                                     "flags_stage1": s["flags"], "flags_stage2": r["flags"]})
    return out


def readout_date(pcd):
    """Registry primary completion date; month precision -> last day of month."""
    parts = pcd.split("-")
    if len(parts) == 3:
        return date.fromisoformat(pcd)
    y, m = int(parts[0]), int(parts[1]) if len(parts) > 1 else 12
    return add_months(date(y, m, 1), 1) - timedelta(days=1)


def gather(client, cik):
    sub, _ = client.get_json(SUBMISSIONS_URL.format(cik))
    periodic = latest(sub, {"10-Q", "10-K", "10-Q/A", "10-K/A"})
    tenk = latest(sub, {"10-K", "10-K/A"})
    docs = {"periodic": fetch_doc(client, cik, periodic)}
    if tenk and tenk[1] != periodic[1]:
        docs["annual"] = fetch_doc(client, cik, tenk)
    facts, fmeta = client.get_json(FACTS_URL.format(cik))
    return sub, docs, facts, fmeta


def evidence(client, ticker, cik, trials):
    sub, docs, facts, fmeta = gather(client, cik)
    burn = burn_figures(facts) or {}
    cash = cash_figures(facts, burn.get("balance_date")) if burn else {}
    ptext = (ROOT / docs["periodic"]["text_path"]).read_text()
    atext = (ROOT / docs["annual"]["text_path"]).read_text() if "annual" in docs else ""
    checks = {k: number_in_text(cash.get(k) if k in ("cash", "sti") else burn.get(k), ptext + " " + atext)
              for k in ("cash", "sti", "ocf_ytd")}
    # TTM pieces: each quarter's figure is derived; check the cumulative YTD as printed instead
    drug_words = [w for i in trials for w in re.split(r"\s*\|\s*", i["interventions"])
                  if w and not re.search(r"placebo|sham|usual care|saline", w, re.I)]
    groups = {g: snippets(ptext, p) for g, p in SNIPPET_GROUPS.items()}
    groups.update({f"annual_{g}": snippets(atext, SNIPPET_GROUPS[g]) for g in ("ownership", "debt_covenants", "atm_shelf")} if atext else {})
    drug_pats = [re.escape(w.split(" (")[0][:30]) for w in dict.fromkeys(drug_words)]
    groups["drug_mentions"] = snippets(ptext + " " + atext, drug_pats, limit=8)
    return {"ticker": ticker, "cik": cik, "sec_name": sub.get("name"), "docs": docs,
            "facts_retrieved_at": fmeta["retrieved_at"], "burn": burn, "cash": cash,
            "xbrl_in_text": checks, "trials": trials, "snippets": groups}


# ---------- review file and decisions ----------

def norm_ws(s):
    s = s.replace("\xa0", " ").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip()


def check_quotes(review, ev):
    """Every quote must appear verbatim (whitespace-normalised) in the cited doc."""
    bad = []
    for t, rv in review.items():
        for item, q in rv.get("quotes", {}).items():
            for one in (q if isinstance(q, list) else [q]):
                doc = one if "text_path" in one else ev[t]["docs"][one["doc"]]
                text = (ROOT / doc["text_path"]).read_text()
                if norm_ws(one["text"]) not in text:
                    bad.append(f"{t} {item}: quote not found in {doc['accession']}: {one['text'][:80]}")
    if bad:
        raise StageError("Quotes not found verbatim:\n" + "\n".join(bad))


def decide(ticker, ev, rv, mrow, today):
    """One output row per trial."""
    rows = []
    burn, cash = ev["burn"], ev["cash"]
    for tr in ev["trials"]:
        row = {"ticker": ticker, "cik": ev["cik"], "nct_id": tr["nct_id"], "bucket": tr["bucket"],
               "indication": tr["conditions"].split(" | ")[0], "registry_readout": tr["primary_completion_date"],
               "company_stated_timing": rv.get("stated_timing", ""), "market_cap_usd": round(mrow["mcap"]),
               "price_as_of": mrow["as_of_date"], "periodic_filing": f"{ev['docs']['periodic']['form']} {ev['docs']['periodic']['accession']}",
               "balance_date": burn.get("balance_date", ""), "cash_plus_sti": None, "ocf_last_quarter": burn.get("ocf_q"),
               "ocf_trailing_4q": burn.get("ocf_ttm"), "debt_due_before_readout": rv.get("debt_due_before_readout", 0),
               "covenant_min_cash": rv.get("covenant_min_cash", 0), "dilution_facilities": rv.get("dilution", ""),
               "ownership": rv.get("ownership", ""), "going_concern": rv.get("going_concern", False)}
        reasons, flags = [], [f for f in (mrow.get("mcap_flags"), tr["flags_stage1"], tr["flags_stage2"]) if f]
        flags += rv.get("flags", [])
        if cash.get("cash") is None or not burn:
            reasons.append("cash or operating cash flow not found in XBRL")
            status = "needs_manual_check"
        else:
            total = cash["cash"] + (cash.get("sti") or 0)
            ov = rv.get("sti_override")
            if ov:
                total = cash["cash"] + ov["value"]
                flags.append(f"short-term investments {ov['value']:,.0f} taken from balance sheet text "
                             f"({ov['why']}); XBRL current-investment tags absent")
            row["cash_plus_sti"] = total
            for k, ok in ev["xbrl_in_text"].items():
                if not ok and (k != "sti" or cash.get("sti")):
                    flags.append(f"XBRL {k} value not found as printed in filing text")
            rd = readout_date(tr["primary_completion_date"])
            r = runway(total, burn["ocf_q"], burn["ocf_ttm"], date.fromisoformat(burn["balance_date"]), rd,
                       row["debt_due_before_readout"], row["covenant_min_cash"])
            row.update(runway_q_months=_r(r.runway_q_months), runway_ttm_months=_r(r.runway_ttm_months),
                       shorter_runway_months=_r(r.shorter_months), required_months=_r(r.required_months),
                       margin_months=_r(r.margin_months), available_cash=round(r.available_cash),
                       distressed=r.distressed)
            flags += r.flags
            status = r.status
            if r.distressed:
                reasons.append("distressed: no cash available after debt and covenant deductions")
            elif r.status == "fail":
                reasons.append(f"runway {r.shorter_months:.1f} months ends before readout + 6 months ({r.required_months:.1f} needed)")
            elif r.status == "needs_manual_check":
                reasons.append("runway could not be computed from both burn figures")
            if rv.get("one_offs"):
                flags.append(f"one-off items: {rv['one_offs']}")
        if rv.get("going_concern"):
            status, _ = "fail", reasons.append("going-concern language in filing")
        if rv.get("force_fail"):
            status = "fail"
            reasons.append(f"review decision: {rv['force_fail']}")
        for item in rv.get("unclear", []):
            if status != "fail":
                status = "needs_manual_check"
            reasons.append(f"unclear from filing text: {item}")
        for k, v in rv.get("notes", {}).items():
            row[k] = v
        if rv.get("dilution"):
            flags.append("active dilution facility: " + rv["dilution"])
        row.update(status=status, reasons="; ".join(reasons), flags="; ".join(dict.fromkeys(flags)))
        rows.append(row)
    return rows


def _r(x):
    return None if x is None else round(x, 1)


def write_csv(path, rows):
    if not rows:
        path.write_text("")
        return
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    mode = (argv or sys.argv[1:] or ["run"])[0]
    cfg = json.loads((ROOT / "config.json").read_text())
    today = date.fromisoformat(cfg.get("stage3_today", date.today().isoformat()))
    client = Client("sec", load_sec_user_agent(), min_interval=cfg["sec"]["min_interval_seconds"])
    prices = list(csv.DictReader(open(S2 / "price_request_filled.csv")))
    mrows = market_cap_rows(prices, cfg, today)
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "market_cap_join.csv", mrows)
    keep = [m for m in mrows if m["mcap_status"] == "ok"]
    log.info("Market cap join: %d priced, %d over cap, %d manual, %d to filings",
             len(mrows), sum(m["mcap_status"] == "fail" for m in mrows),
             sum(m["mcap_status"] == "needs_manual_check" for m in mrows), len(keep))
    trials = trial_rows()
    ev = {m["ticker"]: evidence(client, m["ticker"], int(m["cik"]), trials[m["ticker"]]) for m in keep}
    if len(ev) != len(keep):
        raise StageError("evidence count mismatch")
    (OUT / "evidence").mkdir(exist_ok=True)
    for t, e in ev.items():
        (OUT / "evidence" / f"{t}.json").write_text(json.dumps(e, indent=1))
    if mode == "evidence":
        return
    review = json.loads(REVIEW.read_text())["companies"]
    missing = set(ev) - set(review)
    if missing:
        raise StageError(f"review entries missing for {sorted(missing)}")
    check_quotes(review, ev)
    rows = []
    for m in keep:
        rows += decide(m["ticker"], ev[m["ticker"]], review[m["ticker"]], m, today)
    expected = sum(len(trials[m["ticker"]]) for m in keep)
    if len(rows) != expected:
        raise StageError(f"{expected} trial rows expected, {len(rows)} decided")
    by = defaultdict(list)
    for r in rows:
        by[r["status"]].append(r)
    for f in OUT.glob("stage3_*.csv"):
        f.unlink()
    for s, rs in by.items():
        rs.sort(key=lambda r: (r["margin_months"] is None, -(r["margin_months"] or 0)))
        write_csv(OUT / f"stage3_{s}.csv", rs)
    mc_fail = [m for m in mrows if m["mcap_status"] != "ok"]
    write_csv(OUT / "stage3_market_cap_excluded.csv", mc_fail)
    summary = {"today": str(today), "priced": len(mrows), "market_cap_fail_or_manual": len(mc_fail),
               "companies_reviewed": len(ev), "trial_rows": len(rows),
               "counts": {s: len(v) for s, v in sorted(by.items())}, "http_stats": client.stats}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    sys.exit(main())
