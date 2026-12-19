"""Stage 4: date and change checks, and the snapshot for next time.

Checks run on trials still alive after Stage 3 (pass and needs_manual_check):
- registry primary completion vs the company's stated topline timing
  (review/stage4_timing.json, quotes checked verbatim against the filing);
- estimated completion dates whose registry record was last updated more than
  6 months ago. ClinicalTrials.gov API v2 records the record's last update
  post date, not when the completion date field itself changed, so the last
  update date is used as a proxy and labelled as such.
The snapshot diff covers every Stage 1 trial, on the fields in SNAPSHOT_FIELDS.
Flags are reasons to check, never automatic passes or fails.
"""
import csv
import json
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

from .runway import add_months
from .stage3 import check_quotes, readout_date

log = logging.getLogger("stage4")
ROOT = Path(__file__).resolve().parent.parent
S1 = ROOT / "output" / "stage1"
S3 = ROOT / "output" / "stage3"
OUT = ROOT / "output" / "stage4"
SNAP = ROOT / "snapshots"
TIMING = ROOT / "review" / "stage4_timing.json"

SNAPSHOT_FIELDS = ["overall_status", "primary_completion_date", "primary_completion_type",
                   "primary_outcomes", "enrollment_count", "enrollment_type", "last_update_post_date"]
STALE_DAYS = 183
LAG_MONTHS = 6


def month_start(pcd):
    parts = pcd.split("-")
    return date(int(parts[0]), int(parts[1]) if len(parts) > 1 else 1, 1)


def timing_check(pcd, window):
    """Compare a company topline window [start, end] with the registry date.

    Agree when the window overlaps [first day of the registry month,
    registry date + LAG_MONTHS]. Returns (agrees, explanation).
    """
    lo, hi = month_start(pcd), add_months(readout_date(pcd), LAG_MONTHS)
    ws, we = (date.fromisoformat(x) for x in window)
    if we < lo:
        return False, f"company window {ws}..{we} ends before registry primary completion {pcd}"
    if ws > hi:
        return False, f"company window {ws}..{we} starts more than {LAG_MONTHS} months after registry primary completion {pcd}"
    return True, f"company window {ws}..{we} overlaps registry {pcd} + up to {LAG_MONTHS} months"


def stale_check(ptype, last_update, today):
    if ptype != "ESTIMATED" or not last_update:
        return None
    age = (today - date.fromisoformat(last_update[:10])).days
    if age > STALE_DAYS:
        return (f"estimated primary completion; registry record last updated {last_update} "
                f"({age} days ago; last-update date used as proxy for the completion date field)")
    return None


def stage1_rows():
    rows = []
    for f in sorted(S1.glob("*.csv")):
        rows += list(csv.DictReader(open(f)))
    return rows


def make_snapshot(rows, retrieved_at):
    return {"retrieved_at": retrieved_at, "fields": SNAPSHOT_FIELDS,
            "trials": {r["nct_id"]: {k: r.get(k, "") for k in SNAPSHOT_FIELDS} for r in rows}}


def diff_snapshots(old, new):
    """One row per changed field, plus added/removed NCT IDs (reported separately)."""
    changes = []
    for nct, cur in sorted(new["trials"].items()):
        prev = old["trials"].get(nct)
        if prev is None:
            continue
        for k in SNAPSHOT_FIELDS:
            if (prev.get(k) or "") != (cur.get(k) or ""):
                changes.append({"nct_id": nct, "field": k, "old_value": prev.get(k, ""),
                                "new_value": cur.get(k, ""), "old_retrieved_at": old["retrieved_at"],
                                "new_retrieved_at": new["retrieved_at"]})
    added = sorted(set(new["trials"]) - set(old["trials"]))
    removed = sorted(set(old["trials"]) - set(new["trials"]))
    return changes, added, removed


def write_csv(path, rows, cols):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    today = date.today()
    s1 = stage1_rows()
    s1sum = json.loads((S1 / "summary.json").read_text())
    if len(s1) != s1sum["retrieved_unique"]:
        raise RuntimeError(f"Stage 1 rows {len(s1)} != summary {s1sum['retrieved_unique']}")
    by_nct = {r["nct_id"]: r for r in s1}

    alive = []
    for s in ("pass", "needs_manual_check"):
        p = S3 / f"stage3_{s}.csv"
        if p.exists() and p.stat().st_size:
            alive += [dict(r, stage3_status=s) for r in csv.DictReader(open(p))]
    timing = json.loads(TIMING.read_text())["trials"]
    ev = {r["ticker"]: json.loads((S3 / "evidence" / f"{r['ticker']}.json").read_text()) for r in alive}
    check_quotes({t: {"quotes": {k: v["quote"] for k, v in timing.items()
                                 if v.get("quote") and k.split(":")[0] == t}} for t in ev}, ev)

    flags = []
    for r in alive:
        key = f"{r['ticker']}:{r['nct_id']}"
        reg = by_nct[r["nct_id"]]
        t = timing.get(key)
        if t is None:
            raise RuntimeError(f"no stage4 timing entry for {key}")
        base = {"ticker": r["ticker"], "nct_id": r["nct_id"], "stage3_status": r["stage3_status"],
                "registry_primary_completion": reg["primary_completion_date"],
                "registry_type": reg["primary_completion_type"], "registry_last_update": reg["last_update_post_date"],
                "company_stated": t.get("stated", ""), "company_source": t.get("quote", {}).get("accession", "") or
                ev[r["ticker"]]["docs"]["periodic"]["accession"]}
        if not t.get("window"):
            flags.append(dict(base, check="company timing", flag="no company-stated timing for this trial in the latest filing"))
        else:
            ok, why = timing_check(reg["primary_completion_date"], t["window"])
            if not ok:
                flags.append(dict(base, check="registry vs company date", flag=why))
            elif t.get("interpretation"):
                flags.append(dict(base, check="company timing interpretation", flag=f"{why}; {t['interpretation']}"))
        st = stale_check(reg["primary_completion_type"], reg["last_update_post_date"], today)
        if st:
            flags.append(dict(base, check="stale estimate", flag=st))

    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["ticker", "nct_id", "stage3_status", "check", "flag", "registry_primary_completion", "registry_type",
            "registry_last_update", "company_stated", "company_source"]
    write_csv(OUT / "flags.csv", flags, cols)

    SNAP.mkdir(exist_ok=True)
    stamp = s1sum["retrieved_at"]
    this_name = f"ctgov_{stamp}.json"
    previous = sorted(p for p in SNAP.glob("ctgov_*.json") if p.name != this_name)
    new = make_snapshot(s1, stamp)
    if previous:
        old = json.loads(previous[-1].read_text())
        changes, added, removed = diff_snapshots(old, new)
        diff_from = previous[-1].name
    else:
        changes, added, removed, diff_from = [], [], [], None
    write_csv(OUT / "snapshot_diff.csv", changes,
              ["nct_id", "field", "old_value", "new_value", "old_retrieved_at", "new_retrieved_at"])
    (SNAP / this_name).write_text(json.dumps(new, indent=1, sort_keys=True))
    summary = {"today": str(today), "trials_checked": len(alive), "flags": len(flags),
               "flags_by_check": {c: sum(f["check"] == c for f in flags) for c in sorted({f["check"] for f in flags})},
               "snapshot_saved": f"snapshots/{this_name}", "snapshot_trials": len(new["trials"]),
               "diff_against": diff_from, "changed_fields": len(changes),
               "added_trials": len(added), "removed_trials": len(removed)}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    sys.exit(main())
