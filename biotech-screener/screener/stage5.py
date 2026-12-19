"""Stage 5: shortlist from Stage 3 passes, with Stage 4 flags carried in.

Order is by objective fields only: adjusted runway margin (months past
readout + 6, descending), then ownership rank (ascending), then market cap
(ascending). Ownership rank is fixed below; it is set per company in
review/stage5_ownership.json with the Stage 3 quote that supports it.
No loosening: if fewer than MIN names pass, all are listed with the count.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S3 = ROOT / "output" / "stage3"
S4 = ROOT / "output" / "stage4"
OUT = ROOT / "output" / "stage5"
OWN = ROOT / "review" / "stage5_ownership.json"
TIMING = ROOT / "review" / "stage4_timing.json"
MIN, MAX = 5, 15
OWNERSHIP_RANK = {
    1: "owned outright",
    2: "owned; royalties on in-licensed IP or a partner holds some territories",
    3: "in-licensed compound (milestones and royalties to licensor)",
}

COLS = ["rank", "ticker", "cik", "nct_id", "bucket", "indication", "registry_readout", "company_readout",
        "shorter_runway_months", "required_months", "runway_margin_months", "runway_q_months",
        "runway_ttm_months", "debt_due_before_readout_usd", "dilution_facilities", "ownership_rank",
        "ownership", "market_cap_usd", "market_cap_as_of", "filer_type", "periodic_filing", "open_flags"]


def read(path):
    return list(csv.DictReader(open(path))) if path.exists() and path.stat().st_size else []


def flags_for(ticker, nct, s3row, s4flags, timing):
    f = [s3row["flags"]] if s3row.get("flags") else []      # Stage 3 flags kept as written
    f += [f"stage 4: {x['flag']}" for x in s4flags if x["ticker"] == ticker and x["nct_id"] == nct]
    note = timing.get(f"{ticker}:{nct}", {}).get("decision", {}).get("note")
    if note:
        f.append(f"stage 4 decision: {note}")
    return list(dict.fromkeys(f))


def sort_key(r):
    return (-float(r["runway_margin_months"]), r["ownership_rank"], float(r["market_cap_usd"]))


def main():
    own = json.loads(OWN.read_text())["companies"]
    timing = json.loads(TIMING.read_text())["trials"]
    s4 = read(S4 / "flags.csv")
    passed = read(S3 / "stage3_pass.csv")
    rows = []
    for r in passed:
        o = own[r["ticker"]]
        if o["rank"] not in OWNERSHIP_RANK:
            raise ValueError(f"bad ownership rank for {r['ticker']}")
        rows.append({
            "ticker": r["ticker"], "cik": r["cik"], "nct_id": r["nct_id"], "bucket": r["bucket"],
            "indication": r["indication"], "registry_readout": r["registry_readout"],
            "company_readout": r["company_stated_timing"] or "not stated",
            "shorter_runway_months": r["shorter_runway_months"], "required_months": r["required_months"],
            "runway_margin_months": r["margin_months"], "runway_q_months": r["runway_q_months"],
            "runway_ttm_months": r["runway_ttm_months"], "debt_due_before_readout_usd": r["debt_due_before_readout"],
            "dilution_facilities": r["dilution_facilities"] or "none found", "ownership_rank": o["rank"],
            "ownership": f"{OWNERSHIP_RANK[o['rank']]}: {r['ownership']}", "market_cap_usd": r["market_cap_usd"],
            "market_cap_as_of": r["price_as_of"], "filer_type": "domestic", "periodic_filing": r["periodic_filing"],
            "open_flags": " | ".join(flags_for(r["ticker"], r["nct_id"], r, s4, timing))})
    rows.sort(key=sort_key)
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    short, overflow = rows[:MAX], rows[MAX:]

    manual = []
    for r in read(S3 / "stage3_needs_manual_check.csv"):
        extra = flags_for(r["ticker"], r["nct_id"], {"flags": ""}, s4, timing)
        manual.append({"ticker": r["ticker"], "cik": r["cik"], "nct_id": r["nct_id"],
                       "registry_readout": r["registry_readout"], "market_cap_usd": r["market_cap_usd"],
                       "runway_q_months": r["runway_q_months"], "runway_ttm_months": r["runway_ttm_months"],
                       "required_months": r["required_months"], "periodic_filing": r["periodic_filing"],
                       "reasons": "; ".join([r["reasons"]] + extra), "stage3_flags": r["flags"]})

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data, cols in (("shortlist", short, COLS), ("overflow", overflow, COLS),
                             ("needs_manual_check", manual, list(manual[0]) if manual else ["ticker"])):
        with open(OUT / f"{name}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(data)
    summary = {"passed": len(rows), "shortlist": len(short), "overflow": len(overflow),
               "below_minimum": len(rows) < MIN, "needs_manual_check": len(manual),
               "order": "runway margin desc, ownership rank asc, market cap asc",
               "ownership_scale": OWNERSHIP_RANK}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    sys.exit(main())
