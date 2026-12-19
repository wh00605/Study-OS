import csv
import json
from datetime import date
from pathlib import Path

import pytest

from screener.http import Client
from screener import stage1
from screener.stage1 import CountMismatch, classify, fetch_all, window_position

ROOT = Path(__file__).resolve().parent.parent


def study(nct, **kw):
    return {"protocolSection": {"identificationModule": {"nctId": nct}}, **kw}


class FakeResp:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body
        self.text = json.dumps(body)

    def json(self):
        return self._body


class FakeSession:
    """Serves page N for pageToken 'tN'; records every request's params."""
    def __init__(self, pages, statuses=None):
        self.pages = pages
        self.statuses = list(statuses or [])
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(dict(params or {}))
        if self.statuses:
            return FakeResp(self.statuses.pop(0), {})
        tok = (params or {}).get("pageToken")
        idx = 0 if tok is None else int(tok[1:])
        return FakeResp(200, self.pages[idx])


def make_client(tmp_path, session):
    return Client("test", "test-agent", min_interval=0, session=session,
                  cache_dir=tmp_path, sleep=lambda s: None)


def three_pages(total=5):
    return [
        {"totalCount": total, "studies": [study("NCT1"), study("NCT2")], "nextPageToken": "t1"},
        {"studies": [study("NCT3"), study("NCT4")], "nextPageToken": "t2"},
        {"studies": [study("NCT5")]},
    ]


def test_pagination_follows_tokens_until_absent(tmp_path):
    sess = FakeSession(three_pages())
    studies, total, pages = fetch_all(make_client(tmp_path, sess), "http://x", {"a": "1"}, 2)
    assert [s["protocolSection"]["identificationModule"]["nctId"] for s in studies] == \
        ["NCT1", "NCT2", "NCT3", "NCT4", "NCT5"]
    assert total == 5 and len(pages) == 3
    # First page asks for the count; later pages pass the token we were given
    # and repeat the original params. No offsets are built.
    assert sess.calls[0].get("countTotal") == "true" and "pageToken" not in sess.calls[0]
    assert [c.get("pageToken") for c in sess.calls[1:]] == ["t1", "t2"]
    assert all(c["a"] == "1" for c in sess.calls)
    assert not any("offset" in k.lower() or k == "page" for c in sess.calls for k in c)


def test_count_mismatch_stops_run(tmp_path):
    sess = FakeSession(three_pages(total=6))
    with pytest.raises(CountMismatch):
        fetch_all(make_client(tmp_path, sess), "http://x", {}, 2)


def test_duplicate_ids_across_pages_stop_run(tmp_path):
    pages = three_pages(total=5)
    pages[2] = {"studies": [study("NCT4")]}
    with pytest.raises(CountMismatch):
        fetch_all(make_client(tmp_path, FakeSession(pages)), "http://x", {}, 2)


def test_missing_total_count_stops_run(tmp_path):
    pages = three_pages()
    del pages[0]["totalCount"]
    with pytest.raises(CountMismatch):
        fetch_all(make_client(tmp_path, FakeSession(pages)), "http://x", {}, 2)


def test_retry_on_429_then_cache(tmp_path):
    sess = FakeSession(three_pages(), statuses=[429, 403])
    c = make_client(tmp_path, sess)
    body, meta = c.get_json("http://x", {"q": 1})
    assert body["totalCount"] == 5 and c.stats["retries"] == 2
    body2, meta2 = c.get_json("http://x", {"q": 1})
    assert meta2["from_cache"] and len(sess.calls) == 3


# ---------- classification ----------

S, E, T = date(2027, 3, 19), date(2027, 12, 19), date(2026, 12, 19)


def row(**kw):
    base = dict(has_results=False, results_first_post_date=None, overall_status="ACTIVE_NOT_RECRUITING",
                primary_completion_date="2027-06-01", primary_completion_type="ESTIMATED",
                phases="PHASE3", lead_sponsor_class="INDUSTRY", industry_collaborators_raw="")
    base.update(kw)
    return base


@pytest.mark.parametrize("kw,expected", [
    ({}, "bucket_A_industry_led"),
    ({"lead_sponsor_class": "OTHER", "industry_collaborators_raw": "Acme"}, "bucket_B_collaborator_led"),
    ({"lead_sponsor_class": "NIH"}, "excluded_no_industry_party"),
    ({"has_results": True}, "dead_catalyst"),
    ({"results_first_post_date": "2026-01-01"}, "dead_catalyst"),
    ({"overall_status": "TERMINATED"}, "dead_catalyst"),
    ({"overall_status": "COMPLETED"}, "dead_catalyst"),
    ({"primary_completion_date": "2026-11-30", "primary_completion_type": "ACTUAL"}, "dead_catalyst"),
    ({"primary_completion_date": "2028-01-05"}, "excluded_outside_window"),
    ({"primary_completion_date": "2027-03-10"}, "excluded_outside_window"),
    ({"phases": "PHASE2|PHASE3"}, "parked_phase2_3"),
    ({"primary_completion_date": None}, "excluded_no_completion_date"),
])
def test_classify(kw, expected):
    assert classify(row(**kw), S, E, T)[0] == expected


def test_month_precision_edges():
    assert window_position("2027-03", S, E) == "straddles"
    assert window_position("2027-12", S, E) == "straddles"
    assert window_position("2027-04", S, E) == "inside"
    assert window_position("2028-01", S, E) == "outside"
    name, _, flags = classify(row(primary_completion_date="2027-03"), S, E, T)
    assert name == "bucket_A_industry_led" and any("straddles" in f for f in flags)


# ---------- sanity check against the last live run ----------

def test_sanity_check_trials_in_output():
    cfg = json.loads((ROOT / "config.json").read_text())
    ids = cfg["sanity_check_trials"]
    if not ids:
        pytest.skip("No verified sanity-check NCT IDs in config.json yet")
    found = {}
    for name in ("bucket_A_industry_led", "bucket_B_collaborator_led"):
        p = ROOT / "output" / "stage1" / f"{name}.csv"
        if p.exists():
            with open(p) as f:
                for r in csv.DictReader(f):
                    found[r["nct_id"]] = name
    missing = [i for i in ids if i not in found]
    assert not missing, f"Sanity-check trials missing from buckets: {missing}"
