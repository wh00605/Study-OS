from datetime import date

from screener import stage4 as s4


def test_timing_agrees_when_topline_follows_completion():
    assert s4.timing_check("2027-11-15", ["2027-07-01", "2027-12-31"])[0]
    assert s4.timing_check("2027-06", ["2027-04-01", "2027-06-30"])[0]


def test_timing_disagrees_both_ways():
    ok, why = s4.timing_check("2027-11-15", ["2027-01-01", "2027-06-30"])
    assert not ok and "ends before" in why
    ok, why = s4.timing_check("2027-03", ["2028-01-01", "2028-03-31"])
    assert not ok and "starts more than" in why


def test_stale_estimate():
    today = date(2026, 12, 19)
    assert s4.stale_check("ESTIMATED", "2026-05-01", today)
    assert s4.stale_check("ESTIMATED", "2026-11-01", today) is None
    assert s4.stale_check("ACTUAL", "2020-01-01", today) is None


def snap(stamp, **trials):
    return {"retrieved_at": stamp, "trials": trials}


def test_diff_one_row_per_changed_field():
    f = {k: "" for k in s4.SNAPSHOT_FIELDS}
    old = snap("T1", A=dict(f, overall_status="RECRUITING", enrollment_count="100"), B=dict(f), C=dict(f))
    new = snap("T2", A=dict(f, overall_status="ACTIVE_NOT_RECRUITING", enrollment_count="120"), B=dict(f), D=dict(f))
    changes, added, removed = s4.diff_snapshots(old, new)
    assert {(c["nct_id"], c["field"], c["old_value"], c["new_value"]) for c in changes} == {
        ("A", "overall_status", "RECRUITING", "ACTIVE_NOT_RECRUITING"), ("A", "enrollment_count", "100", "120")}
    assert all(c["old_retrieved_at"] == "T1" and c["new_retrieved_at"] == "T2" for c in changes)
    assert added == ["D"] and removed == ["C"]


def test_stage5_order_is_margin_then_ownership_then_cap():
    from screener.stage5 import sort_key
    rows = [{"t": "a", "runway_margin_months": "5", "ownership_rank": 2, "market_cap_usd": "100"},
            {"t": "b", "runway_margin_months": "5", "ownership_rank": 1, "market_cap_usd": "900"},
            {"t": "c", "runway_margin_months": "5", "ownership_rank": 1, "market_cap_usd": "50"},
            {"t": "d", "runway_margin_months": "9", "ownership_rank": 3, "market_cap_usd": "999"}]
    assert [r["t"] for r in sorted(rows, key=sort_key)] == ["d", "c", "b", "a"]
