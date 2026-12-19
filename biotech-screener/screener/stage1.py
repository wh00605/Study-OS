"""Stage 1: pull Phase 3 trials from ClinicalTrials.gov API v2, classify, bucket.

API facts used here were read from the live OpenAPI spec at
https://clinicaltrials.gov/api/oas/v2 (version 2.0.5) and from /studies/metadata:
- GET /studies, params filter.overallStatus, filter.advanced (Essie), countTotal,
  pageSize (max 1000), pageToken, sort, fields.
- totalCount comes with the first page only when countTotal=true.
- Follow nextPageToken until absent; later pages must repeat the same params.
- The spec states no rate limit; we throttle to 1 request/second anyway.
"""
import calendar
import csv
import json
import logging
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from .http import Client

log = logging.getLogger("stage1")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "stage1"
RAW = ROOT / "raw" / "stage1"

FIELDS = [
    "NCTId", "BriefTitle", "Phase", "OverallStatus", "LeadSponsorName", "LeadSponsorClass",
    "CollaboratorName", "CollaboratorClass", "PrimaryCompletionDate",
    "PrimaryCompletionDateType", "ResultsFirstPostDate", "LastUpdatePostDate",
    "EnrollmentCount", "EnrollmentType", "PrimaryOutcomeMeasure",
    "PrimaryOutcomeTimeFrame", "Condition", "HasResults", "InterventionName",
]

DEAD_STATUSES = {"TERMINATED", "WITHDRAWN", "SUSPENDED", "COMPLETED"}


class CountMismatch(RuntimeError):
    pass


# ---------- fetching ----------

def fetch_all(client, base, params, page_size):
    """Follow nextPageToken until absent. Returns (studies, total_count, pages)."""
    first = dict(params, countTotal="true", pageSize=page_size)
    body, meta = client.get_json(f"{base}/studies", first)
    if "totalCount" not in body:
        raise CountMismatch("First page has no totalCount; cannot verify completeness")
    total = body["totalCount"]
    pages = [{"meta": meta, "body": body}]
    studies = list(body.get("studies", []))
    token = body.get("nextPageToken")
    while token:
        nxt = dict(params, pageSize=page_size, pageToken=token)
        body, meta = client.get_json(f"{base}/studies", nxt)
        pages.append({"meta": meta, "body": body})
        studies.extend(body.get("studies", []))
        token = body.get("nextPageToken")
    ids = [s["protocolSection"]["identificationModule"]["nctId"] for s in studies]
    log.info("Expected %d studies (totalCount), got %d records, %d unique NCT IDs over %d pages",
             total, len(ids), len(set(ids)), len(pages))
    if len(ids) != len(set(ids)):
        raise CountMismatch(f"Duplicate NCT IDs across pages: {len(ids)} rows, {len(set(ids))} unique")
    if len(set(ids)) != total:
        raise CountMismatch(f"totalCount {total} != unique NCT IDs retrieved {len(set(ids))}")
    return studies, total, pages


# ---------- dates ----------

def parse_partial(d):
    """'2027-05-14' -> ('day', date). '2027-05' -> ('month', first, last). '2027' -> ('year', ...)."""
    if not d:
        return None
    parts = d.split("-")
    y = int(parts[0])
    if len(parts) == 3:
        x = date(y, int(parts[1]), int(parts[2]))
        return ("day", x, x)
    if len(parts) == 2:
        m = int(parts[1])
        return ("month", date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1]))
    return ("year", date(y, 1, 1), date(y, 12, 31))


def window_position(d, start, end):
    """'inside', 'straddles' (partial date overlaps an edge), or 'outside'."""
    p = parse_partial(d)
    if p is None:
        return "missing"
    _, lo, hi = p
    if lo >= start and hi <= end:
        return "inside"
    if hi < start or lo > end:
        return "outside"
    return "straddles"


# ---------- row building ----------

def flatten(study):
    ps = study.get("protocolSection", {})
    ident = ps.get("identificationModule", {})
    status = ps.get("statusModule", {})
    sc = ps.get("sponsorCollaboratorsModule", {})
    design = ps.get("designModule", {})
    outcomes = ps.get("outcomesModule", {})
    cond = ps.get("conditionsModule", {})
    arms = ps.get("armsInterventionsModule", {})
    lead = sc.get("leadSponsor", {})
    collabs = sc.get("collaborators", []) or []
    pcd = status.get("primaryCompletionDateStruct", {}) or {}
    enr = design.get("enrollmentInfo", {}) or {}
    prim = outcomes.get("primaryOutcomes", []) or []
    return {
        "nct_id": ident.get("nctId"),
        "brief_title": ident.get("briefTitle"),
        "phases": "|".join(design.get("phases", []) or []),
        "lead_sponsor_raw": lead.get("name"),
        "lead_sponsor_class": lead.get("class"),
        "collaborators_raw": " || ".join(c.get("name", "") for c in collabs),
        "collaborator_classes": " || ".join(c.get("class", "") for c in collabs),
        "industry_collaborators_raw": " || ".join(
            c.get("name", "") for c in collabs if c.get("class") == "INDUSTRY"),
        "overall_status": status.get("overallStatus"),
        "primary_completion_date": pcd.get("date"),
        "primary_completion_type": pcd.get("type"),
        "results_first_post_date": (status.get("resultsFirstPostDateStruct") or {}).get("date"),
        "has_results": study.get("hasResults"),
        "last_update_post_date": (status.get("lastUpdatePostDateStruct") or {}).get("date"),
        "enrollment_count": enr.get("count"),
        "enrollment_type": enr.get("type"),
        "conditions": " | ".join(cond.get("conditions", []) or []),
        "interventions": " | ".join(i.get("name", "") for i in arms.get("interventions", []) or []),
        "primary_outcomes": " || ".join(
            f"{o.get('measure', '')} [time frame: {o.get('timeFrame', '')}]" for o in prim),
    }


def classify(row, start, end, today):
    """Return (list_name, reason, flags). list_name is a bucket or an exclusion list."""
    flags = []
    if row["has_results"] or row["results_first_post_date"]:
        return "dead_catalyst", "results already posted", flags
    if row["overall_status"] in DEAD_STATUSES:
        return "dead_catalyst", f"status {row['overall_status']}", flags
    p = parse_partial(row["primary_completion_date"])
    if row["primary_completion_type"] == "ACTUAL" and p and p[2] < today:
        return "dead_catalyst", "actual primary completion date already past", flags
    if row["primary_completion_type"] == "ACTUAL":
        flags.append("ACTUAL completion type with a date not in the past")
    pos = window_position(row["primary_completion_date"], start, end)
    if pos == "missing":
        return "excluded_no_completion_date", "no primary completion date", flags
    if pos == "outside":
        return "excluded_outside_window", f"primary completion {row['primary_completion_date']} outside window", flags
    if pos == "straddles":
        flags.append(f"month-precision date {row['primary_completion_date']} straddles window edge")
    phases = set(row["phases"].split("|")) if row["phases"] else set()
    if "PHASE3" not in phases:
        return "excluded_not_phase3", f"phases {row['phases']}", flags
    if "PHASE2" in phases:
        return "parked_phase2_3", "Phase 2/3 trial, held out of main buckets for v1", flags
    if row["lead_sponsor_class"] == "INDUSTRY":
        return "bucket_A_industry_led", "", flags
    if row["industry_collaborators_raw"]:
        return "bucket_B_collaborator_led", "", flags
    return ("excluded_no_industry_party",
            f"lead sponsor class {row['lead_sponsor_class']}, no industry collaborator", flags)


# ---------- run ----------

def write_csv(path, rows, cols):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def run(config, client, today=None):
    today = today or date.today()
    start = date.fromisoformat(config["readout_window"]["start"])
    end = date.fromisoformat(config["readout_window"]["end"])
    base = config["ctgov"]["base"]

    version, vmeta = client.get_json(f"{base}/version", refresh=True)
    # Query whole boundary months so month-precision dates aren't dropped by the API;
    # exact window logic runs in code.
    q_start = start.replace(day=1)
    q_end = parse_partial(end.strftime("%Y-%m"))[2]
    params = {
        "filter.overallStatus": "|".join(config["trial_statuses"]),
        "filter.advanced": (f"AREA[Phase]{config['phase']} AND "
                            f"AREA[PrimaryCompletionDate]RANGE[{q_start},{q_end}]"),
        "fields": "|".join(FIELDS),
        "sort": "PrimaryCompletionDate:asc",
    }
    studies, total, pages = fetch_all(client, base, params, config["ctgov"]["page_size"])

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    RAW.mkdir(parents=True, exist_ok=True)
    raw_path = RAW / f"ctgov_studies_{stamp}.json"
    raw_path.write_text(json.dumps({
        "retrieved_at": stamp, "api_version": version.get("apiVersion"),
        "api_data_timestamp": version.get("dataTimestamp"), "query_params": params,
        "total_count": total, "pages": pages}, indent=1))

    lists = {}
    for s in studies:
        row = flatten(s)
        name, reason, flags = classify(row, start, end, today)
        row.update(list=name, reason=reason, flags=" ; ".join(flags),
                   bucket_label={"bucket_A_industry_led": "industry-led",
                                 "bucket_B_collaborator_led": "collaborator-led"}.get(name, ""))
        lists.setdefault(name, []).append(row)

    n_out = sum(len(v) for v in lists.values())
    if n_out != len(studies):
        raise CountMismatch(f"{len(studies)} studies in, {n_out} rows across lists")

    cols = ["nct_id", "lead_sponsor_raw", "lead_sponsor_class", "collaborators_raw",
            "collaborator_classes", "industry_collaborators_raw", "bucket_label", "overall_status",
            "primary_completion_date", "primary_completion_type", "results_first_post_date",
            "last_update_post_date", "enrollment_count", "enrollment_type", "phases",
            "conditions", "interventions", "brief_title", "primary_outcomes", "flags", "reason"]
    for f in OUT.glob("*.csv"):
        f.unlink()
    for name, rows in lists.items():
        write_csv(OUT / f"{name}.csv", rows, cols)

    summary = {
        "retrieved_at": stamp, "api_version": version.get("apiVersion"),
        "api_data_timestamp": version.get("dataTimestamp"),
        "window": [str(start), str(end)], "query_window": [str(q_start), str(q_end)],
        "query_params": params, "expected_total": total, "retrieved_unique": len(studies),
        "pages": len(pages), "counts": {k: len(v) for k, v in sorted(lists.items())},
        "reasons": {}, "raw_file": str(raw_path.relative_to(ROOT)),
        "http_stats": client.stats,
    }
    for name, rows in lists.items():
        for r in rows:
            key = f"{name}: {r['reason']}" if r["reason"] else name
            if "straddles" in r["flags"]:
                key += " [flag: month date straddles edge]"
            summary["reasons"][key] = summary["reasons"].get(key, 0) + 1
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary, lists


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    config = json.loads((ROOT / "config.json").read_text())
    client = Client("ctgov", "biotech-screener (research script)",
                    min_interval=config["ctgov"]["min_interval_seconds"])
    summary, _ = run(config, client)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    sys.exit(main())
