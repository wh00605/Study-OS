"""Stage 2: match Stage 1 sponsors to SEC CIKs and tickers.

SEC facts used here, read 2026-12-19 from sec.gov (pages fetched with the declared
User-Agent; see output/stage2/summary.json for the list):
- https://www.sec.gov/os/accessing-edgar-data: "Current max request rate:
  10 requests/second"; sample headers "User-Agent: Sample Company Name
  AdminContact@<sample company domain>.com" and "Accept-Encoding: gzip, deflate".
  company_tickers.json and company_tickers_exchange.json live under /files/;
  "We periodically update these files ... but do not guarantee accuracy or scope."
  cik-lookup-data.txt is the "Current list of all CIKs matched with entity name",
  "historically cumulative for company names", so it carries former names.
- https://www.sec.gov/search-filings/edgar-application-programming-interfaces:
  submissions at https://data.sec.gov/submissions/CIK##########.json, "10-digit
  central index key (CIK), including leading zeros"; it holds "current name,
  former name, and stock exchanges and ticker symbols".
- Field names (formerNames[{name, from, to}], tickers, exchanges, sicDescription,
  filings.recent{form, accessionNumber, filingDate, reportDate, primaryDocument})
  were read from cached submissions JSON, not from the docs, which don't list them.

Matching tiers (only tiers 1 and 2 pass automatically; everything else goes to
needs_review with a proposed match and the reason):
  1  exact normalised current name, one CIK with a ticker
  2  exact normalised former name, one CIK with a ticker, confirmed in that CIK's
     submissions formerNames, and the name change is older than REBRAND_DAYS
  3  match only after removing legal suffixes outside the spec list
     (incorporated, limited, a/s, se, bv, ...)
  4  match only after removing descriptive words (therapeutics, pharma, ...)
  5  subsidiary / parent: one name is a word-prefix of the other, or the sponsor
     says "a <parent> company"
  6  SEC registrant name match with no current ticker (acquired, delisted, or
     never listed): proposal is "find the economic owner"
Names with no candidate at any tier go to excluded_no_sec_match.
"""
import csv
import json
import logging
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .http import Client
from .normalize import normalize, strip_descriptive
from .secenv import load_sec_user_agent

log = logging.getLogger("stage2")
ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "output" / "stage1"
OUT = ROOT / "output" / "stage2"
ALIASES = ROOT / "aliases.json"

TICKERS_URL = "https://www.sec.gov/files/company_tickers_exchange.json"
CIK_LOOKUP_URL = "https://www.sec.gov/Archives/edgar/cik-lookup-data.txt"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{:010d}.json"
FILING_INDEX_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc_nodash}/{acc}-index.html"

REBRAND_DAYS = 730
DOMESTIC_FORMS = {"10-K", "10-Q", "10-K/A", "10-Q/A", "10-KT", "10-QT"}
FOREIGN_FORMS = {"20-F", "20-F/A", "40-F", "40-F/A", "6-K", "6-K/A"}
PERIODIC_FORMS = DOMESTIC_FORMS | {"20-F", "20-F/A", "40-F", "40-F/A"}

# Legal-entity words outside the spec's list. Removing them is allowed only to
# propose a candidate (tier 3), never to pass a match automatically.
EXTRA_LEGAL = {"incorporated", "limited", "company", "se", "bv", "srl", "kg", "sl", "spa",
               "ab", "asa", "oyj", "kk", "pte", "pty", "sarl", "sas", "lp", "llp", "the"}
EXTRA_LEGAL_PAIRS = {("a", "s"), ("and", "co"), ("co", "kg"), ("and", "company")}

PARENT_RE = re.compile(r"\b(?:a|an)\s+(.+?)\s+company$")
STATE_TAG_RE = re.compile(r"\s*/\s*[A-Za-z]{2,3}\s*/?\s*$")


class CountMismatch(RuntimeError):
    pass


# ---------- name forms ----------

def sec_name_clean(name):
    """Drop EDGAR conformed-name state tags ('VERTEX PHARMACEUTICALS INC / MA', '/DE/')."""
    prev = None
    while prev != name:
        prev, name = name, STATE_TAG_RE.sub("", name)
    return name


def extended(norm):
    """Spec-normalised name with extra legal words also removed from the end."""
    w = norm.split(" ")
    while len(w) > 1:
        if len(w) > 2 and tuple(w[-2:]) in EXTRA_LEGAL_PAIRS:
            w = w[:-2]
        elif w[-1] in EXTRA_LEGAL or w[-1] == "and":
            w.pop()
        else:
            break
    if len(w) > 1 and w[0] == "the":
        w = w[1:]
    return " ".join(w)


def forms(raw, sec=False):
    n = normalize(sec_name_clean(raw) if sec else raw)
    e = extended(n)
    return {"norm": n, "ext": e, "desc": strip_descriptive(e)}


# ---------- SEC indexes ----------

class SecIndex:
    """Name -> CIK indexes built from the ticker file and the cumulative CIK name list."""

    def __init__(self, ticker_rows, cik_lookup_lines):
        self.tickers = defaultdict(list)      # cik -> [(ticker, exchange)]
        self.current = {}                     # cik -> conformed name in ticker file
        for cik, name, ticker, exch in ticker_rows:
            self.tickers[int(cik)].append((ticker, exch))
            self.current.setdefault(int(cik), name)
        self.by = {k: defaultdict(set) for k in ("norm", "ext", "desc")}
        self.nolisted = {k: defaultdict(set) for k in ("norm", "ext")}
        self.names = defaultdict(set)         # cik -> every name seen
        self.cur_ext = defaultdict(set)       # current-name extended form -> ciks
        for cik, name in self.current.items():
            self._add(cik, name)
            self.cur_ext[forms(name, sec=True)["ext"]].add(cik)
        for line in cik_lookup_lines:
            parts = line.rsplit(":", 2)
            if len(parts) != 3 or not parts[1].strip().isdigit():
                continue
            name, cik = parts[0], int(parts[1])
            if cik in self.current:
                self._add(cik, name)
            else:
                f = forms(name, sec=True)
                if f["norm"]:
                    self.nolisted["norm"][f["norm"]].add((cik, name))
                    self.nolisted["ext"][f["ext"]].add((cik, name))
        self.ext_keys = sorted(self.by["ext"])

    def _add(self, cik, name):
        f = forms(name, sec=True)
        if not f["norm"]:
            return
        self.names[cik].add(name)
        for k in self.by:
            self.by[k][f[k]].add(cik)

    def is_current_name(self, cik, norm):
        return forms(self.current[cik], sec=True)["norm"] == norm


# ---------- candidate generation ----------

def candidates(raw, idx):
    """Return (tier, [cik...], reason, extra) for the best tier that finds anything."""
    f = forms(raw)
    if not f["norm"]:
        return 0, [], "empty name", {}
    hit = idx.by["norm"].get(f["norm"], set())
    if hit:
        cur = {c for c in hit if idx.is_current_name(c, f["norm"])}
        if cur:
            return 1, sorted(cur), "exact normalised current name", {}
        return 2, sorted(hit), "exact normalised former name", {}
    hit = idx.by["ext"].get(f["ext"], set())
    if hit:
        return 3, sorted(hit), f"match only after removing extra legal words ('{f['norm']}' -> '{f['ext']}')", {}
    hit = idx.by["desc"].get(f["desc"], set())
    if hit and f["desc"]:
        return 4, sorted(hit), f"match only after removing descriptive words ('{f['ext']}' -> '{f['desc']}')", {}
    cands, why = set(), []
    m = PARENT_RE.search(f["norm"])
    if m:
        parent = extended(m.group(1))
        p = idx.by["ext"].get(parent, set())
        if p:
            cands |= p
            why.append(f"sponsor names parent '{parent}'")
    words = f["ext"].split(" ")
    for i in range(len(words) - 1, 0, -1):          # SEC name is a prefix of sponsor
        pre = " ".join(words[:i])
        p = idx.cur_ext.get(pre, set())
        if p and strip_descriptive(pre):
            cands |= p
            why.append(f"SEC name '{pre}' is a word-prefix of sponsor '{f['ext']}' (subsidiary?)")
            break
    if not cands and len(f["ext"]) >= 4:            # sponsor is a prefix of SEC name
        longer = [k for k in idx.cur_ext if k.startswith(f["ext"] + " ")]
        if 0 < len(longer) <= 3:
            for k in longer:
                cands |= idx.cur_ext[k]
            why.append(f"sponsor '{f['ext']}' is a word-prefix of SEC name(s) {longer}")
    if cands:
        return 5, sorted(cands), "; ".join(why), {}
    nl = idx.nolisted["norm"].get(f["norm"]) or idx.nolisted["ext"].get(f["ext"])
    if not nl:
        for i in range(len(words) - 1, 1, -1):      # at least two shared words
            pre = " ".join(words[:i])
            if strip_descriptive(pre) and idx.nolisted["ext"].get(pre):
                nl = idx.nolisted["ext"][pre]
                break
    if nl:
        return 6, [], ("SEC registrant name match with no current ticker "
                       "(acquired, delisted or never listed): find the economic owner"), {
            "registrants": sorted(nl)}
    return 0, [], ("no SEC registrant name matched at any tier, listed or not; "
                   "not proof of private status: a listed parent the registry name "
                   "does not mention would also land here"), {}


# ---------- submissions ----------

def filer_profile(sub, today):
    """Filer type from the latest periodic form in filings.recent."""
    rec = sub.get("filings", {}).get("recent", {})
    rows = list(zip(rec.get("form", []), rec.get("accessionNumber", []),
                    rec.get("filingDate", []), rec.get("primaryDocument", [])))
    periodic = [r for r in rows if r[0] in PERIODIC_FORMS]
    periodic.sort(key=lambda r: r[2], reverse=True)
    any_dom = any(r[0] in DOMESTIC_FORMS for r in rows)
    any_for = any(r[0] in FOREIGN_FORMS for r in rows)
    if periodic:
        form, acc, fdate, doc = periodic[0]
        ftype = "domestic" if form in DOMESTIC_FORMS else "foreign"
    else:
        form = acc = fdate = doc = ""
        ftype = "foreign" if any_for and not any_dom else "unknown"
    return {"filer_type": ftype, "latest_periodic_form": form,
            "latest_periodic_accession": acc, "latest_periodic_date": fdate,
            "latest_periodic_doc": doc, "sic_description": sub.get("sicDescription") or "",
            "entity_type": sub.get("entityType") or "", "sec_name": sub.get("name") or "",
            "sub_tickers": "|".join(sub.get("tickers") or []),
            "sub_exchanges": "|".join(x or "" for x in (sub.get("exchanges") or []))}


def latest_filing(sub):
    rec = sub.get("filings", {}).get("recent", {})
    rows = sorted(zip(rec.get("filingDate", []), rec.get("form", []), rec.get("accessionNumber", [])),
                  reverse=True)
    return f"{rows[0][1]} {rows[0][0]} ({rows[0][2]})" if rows else ""


def recent_rebrand(sub, norm, today):
    """(is_former_name_confirmed, change_date) for a normalised sponsor name."""
    for fn in sub.get("formerNames") or []:
        if forms(fn.get("name", ""), sec=True)["norm"] == norm:
            to = (fn.get("to") or "")[:10]
            return True, to
    return False, ""


# ---------- aliases ----------

def load_aliases(path=ALIASES):
    if not path.exists():
        return {}
    blob = json.loads(path.read_text())
    return blob.get("decisions", {})


# ---------- run ----------

def sponsor_pairs():
    """Every (bucket, nct_id, role, raw name) Stage 2 must resolve."""
    pairs = []
    for r in csv.DictReader(open(IN / "bucket_A_industry_led.csv")):
        pairs.append({"bucket": "industry-led", "nct_id": r["nct_id"], "role": "lead",
                      "sponsor_raw": r["lead_sponsor_raw"],
                      "primary_completion_date": r["primary_completion_date"], "flags_stage1": r["flags"]})
    for r in csv.DictReader(open(IN / "bucket_B_collaborator_led.csv")):
        for n in r["industry_collaborators_raw"].split(" || "):
            if n.strip():
                pairs.append({"bucket": "collaborator-led", "nct_id": r["nct_id"],
                              "role": "industry collaborator", "sponsor_raw": n,
                              "primary_completion_date": r["primary_completion_date"],
                              "flags_stage1": r["flags"]})
    return pairs


def resolve(name, idx, subs, aliases, today):
    """Decide one unique sponsor name. subs(cik) returns submissions JSON."""
    f = forms(name)
    base = {"sponsor_raw": name, "normalised": f["norm"], "extended_form": f["ext"],
            "descriptive_stripped": f["desc"]}
    if name in aliases:
        a = aliases[name]
        base.update(tier="alias", reason=f"alias file: {a.get('note', '')}".strip())
        if a["action"] == "match":
            row = _company(base, int(a["cik"]), idx, subs, today, "matched")
            if a.get("flag"):
                row["flags"] = a["flag"]
            return row
        if a["action"] == "not_listed":
            return dict(base, status="excluded_no_sec_match")
        if a["action"] == "exclude":
            return dict(base, status="excluded_by_review")
        raise ValueError(f"Unknown alias action {a['action']!r} for {name!r}")
    tier, ciks, reason, extra = candidates(name, idx)
    base.update(tier=tier, reason=reason)
    if tier == 0:
        return dict(base, status="excluded_no_sec_match")
    if tier == 6:
        by_cik = defaultdict(list)
        for c, n in extra["registrants"]:
            by_cik[c].append(n)
        base["proposed"] = "; ".join(f"CIK {c} {' / '.join(ns)}" for c, ns in list(by_cik.items())[:5])
        ev = []
        for c in list(by_cik)[:3]:                 # what those registrants last filed
            sub = subs(c)
            p = filer_profile(sub, today)
            last = latest_filing(sub)
            ev.append(f"CIK {c}: latest filing {last or 'none'}; latest periodic "
                      f"{p['latest_periodic_form'] or 'none'} {p['latest_periodic_date']}".rstrip())
        base["evidence"] = " | ".join(ev)
        return dict(base, status="needs_review")
    if len(ciks) > 1:
        base["reason"] += f"; {len(ciks)} CIKs share this name"
        base["proposed"] = "; ".join(f"CIK {c} {idx.current[c]} ({'/'.join(t for t, _ in idx.tickers[c])})"
                                     for c in ciks)
        return dict(base, status="needs_review")
    cik = ciks[0]
    if tier == 1:
        return _company(base, cik, idx, subs, today, "matched")
    if tier == 2:
        sub = subs(cik)
        ok, to = recent_rebrand(sub, f["norm"], today)
        if not ok:
            base["reason"] += "; name is in the CIK name list but not in submissions formerNames"
            return _company(base, cik, idx, subs, today, "needs_review")
        base["reason"] += f"; formerNames confirms, changed {to}"
        if to and date.fromisoformat(to) >= today - timedelta(days=REBRAND_DAYS):
            base["reason"] += f"; rebrand within {REBRAND_DAYS} days"
            return _company(base, cik, idx, subs, today, "needs_review")
        return _company(base, cik, idx, subs, today, "matched")
    return _company(base, cik, idx, subs, today, "needs_review")


def _company(base, cik, idx, subs, today, status):
    sub = subs(cik)
    p = filer_profile(sub, today)
    tick = idx.tickers.get(cik, [])
    row = dict(base, cik=cik, ticker=tick[0][0] if tick else "",
               all_tickers="|".join(t for t, _ in tick),
               exchange="|".join(sorted({e or "" for _, e in tick})),
               submissions_url=SUBMISSIONS_URL.format(cik), **p)
    if p["latest_periodic_accession"]:
        acc = p["latest_periodic_accession"]
        row["latest_periodic_url"] = FILING_INDEX_URL.format(cik=cik, acc_nodash=acc.replace("-", ""), acc=acc)
    if status == "needs_review":
        row["proposed"] = f"CIK {cik} {idx.current.get(cik, p['sec_name'])} ({row['all_tickers']})"
        return dict(row, status="needs_review")
    if p["filer_type"] == "unknown":
        row["reason"] += "; no 10-K/10-Q/20-F/40-F in recent filings, filer type unknown"
        row["proposed"] = f"CIK {cik} {idx.current.get(cik)} ({row['all_tickers']})"
        return dict(row, status="needs_review")
    return dict(row, status="matched")


def write_csv(path, rows, cols):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def run(config, client, today=None):
    today = today or date.today()
    pairs = sponsor_pairs()
    names = sorted({p["sponsor_raw"] for p in pairs})
    log.info("Stage 2 input: %d sponsor-trial pairs, %d unique sponsor names", len(pairs), len(names))

    tick, tmeta = client.get_json(TICKERS_URL)
    if tick.get("fields") != ["cik", "name", "ticker", "exchange"]:
        raise CountMismatch(f"Unexpected ticker file fields {tick.get('fields')}")
    lookup, lmeta = client.get_text(CIK_LOOKUP_URL)
    lines = lookup.splitlines()
    idx = SecIndex(tick["data"], lines)
    log.info("Ticker file: %d rows, %d CIKs. CIK name list: %d lines",
             len(tick["data"]), len(idx.current), len(lines))

    sub_cache = {}

    def subs(cik):
        if cik not in sub_cache:
            sub_cache[cik], _ = client.get_json(SUBMISSIONS_URL.format(cik))
        return sub_cache[cik]

    aliases = load_aliases()
    decided = {n: resolve(n, idx, subs, aliases, today) for n in names}

    foreign_ok = config.get("include_foreign_issuers", False)
    for d in decided.values():
        if d["status"] == "matched":
            d["status"] = ("foreign_issuer_excluded" if d["filer_type"] == "foreign" and not foreign_ok
                           else f"matched_{d['filer_type']}")
            exch = [e for e in d["exchange"].split("|") if e]
            if exch and all(e == "OTC" for e in exch):
                d["flags"] = "; ".join(x for x in (d.get("flags"), "OTC-only listing") if x)

    out_pairs = []
    for p in pairs:
        d = decided[p["sponsor_raw"]]
        out_pairs.append({**p, **{k: v for k, v in d.items() if k != "sponsor_raw"}})
    if len(out_pairs) != len(pairs):
        raise CountMismatch(f"{len(pairs)} pairs in, {len(out_pairs)} out")

    by_status = defaultdict(list)
    for d in decided.values():
        by_status[d["status"]].append(d)
    if sum(len(v) for v in by_status.values()) != len(names):
        raise CountMismatch("unique sponsor names lost between resolve and output")

    trials_for = defaultdict(list)
    for p in pairs:
        trials_for[p["sponsor_raw"]].append(f"{p['nct_id']} ({p['bucket']})")
    for d in decided.values():
        d["trials"] = "; ".join(trials_for[d["sponsor_raw"]])
        d["n_trials"] = len(trials_for[d["sponsor_raw"]])

    co_cols = ["sponsor_raw", "normalised", "status", "tier", "reason", "cik", "ticker",
               "all_tickers", "exchange", "sec_name", "filer_type", "latest_periodic_form",
               "latest_periodic_date", "latest_periodic_accession", "latest_periodic_url",
               "submissions_url", "sic_description", "flags", "n_trials", "trials"]
    rev_cols = ["sponsor_raw", "normalised", "extended_form", "descriptive_stripped", "tier",
                "proposed", "reason", "evidence", "cik", "all_tickers", "exchange", "sec_name",
                "filer_type", "latest_periodic_form", "latest_periodic_date",
                "latest_periodic_accession", "sic_description", "n_trials", "trials"]
    exc_cols = ["sponsor_raw", "normalised", "extended_form", "descriptive_stripped", "reason",
                "n_trials", "trials"]

    for f in OUT.glob("*.csv"):
        f.unlink()
    for status, rows in by_status.items():
        rows.sort(key=lambda r: r["sponsor_raw"].lower())
        cols = rev_cols if status == "needs_review" else exc_cols if status.startswith("excluded") else co_cols
        write_csv(OUT / f"{status}.csv", rows, cols)
    pair_cols = ["nct_id", "bucket", "role", "sponsor_raw", "normalised", "status", "cik", "ticker",
                 "filer_type", "latest_periodic_accession", "submissions_url",
                 "primary_completion_date", "flags_stage1", "flags", "reason"]
    write_csv(OUT / "sponsor_trial_pairs.csv", out_pairs, pair_cols)

    # Price request for Stage 3: matched domestic tickers only, values left blank for the user.
    dom = sorted({(d["ticker"], d["cik"]) for d in by_status.get("matched_domestic", [])})
    write_csv(OUT / "price_request.csv",
              [{"ticker": t, "cik": c} for t, c in dom],
              ["ticker", "cik", "price", "shares_outstanding", "share_unit", "as_of_date"])

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary = {
        "run_at": stamp, "today": str(today),
        "inputs": {"pairs": len(pairs), "unique_sponsor_names": len(names),
                   "stage1_summary_retrieved_at": json.loads((IN / "summary.json").read_text())["retrieved_at"]},
        "sources": {
            "ticker_file": {"url": TICKERS_URL, "retrieved_at": tmeta["retrieved_at"], "rows": len(tick["data"])},
            "cik_name_list": {"url": CIK_LOOKUP_URL, "retrieved_at": lmeta["retrieved_at"], "lines": len(lines)},
            "submissions_fetched": len(sub_cache),
            "docs_read": ["https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
                          "https://www.sec.gov/os/accessing-edgar-data",
                          "https://www.sec.gov/about/developer-resources",
                          "https://www.sec.gov/about/webmaster-frequently-asked-questions"],
        },
        "aliases_applied": sum(1 for n in names if n in aliases),
        "counts_unique_names": {k: len(v) for k, v in sorted(by_status.items())},
        "counts_pairs": {k: sum(1 for p in out_pairs if p["status"] == k)
                         for k in sorted(by_status)},
        "tiers_unique_names": {str(k): sum(1 for d in decided.values() if str(d.get("tier")) == str(k))
                               for k in sorted({str(d.get("tier")) for d in decided.values()})},
        "rebrand_days": REBRAND_DAYS,
        "http_stats": client.stats,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary, by_status, out_pairs


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    config = json.loads((ROOT / "config.json").read_text())
    client = Client("sec", load_sec_user_agent(), min_interval=config.get("sec", {}).get("min_interval_seconds", 0.2))
    summary, _, _ = run(config, client)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    sys.exit(main())
