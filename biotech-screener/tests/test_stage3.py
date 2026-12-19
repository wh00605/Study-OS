from datetime import date

import pytest

from screener import stage3 as s3


def fact(s, e, v, accn="a"):
    return {"start": s, "end": e, "val": v, "accn": accn, "form": "10-Q"}


FACTS = {"facts": {"us-gaap": {s3.OCF_TAG: {"units": {"USD": [
    fact("2025-01-01", "2025-12-31", -100),           # FY
    fact("2025-01-01", "2025-09-30", -70),            # 9M prior year
    fact("2026-01-01", "2026-03-31", -30),            # Q1
    fact("2026-01-01", "2026-06-30", -55),            # 6M
    fact("2026-01-01", "2026-09-30", -95),            # 9M
]}}}}}


def test_quarters_derived_by_differencing():
    b = s3.burn_figures(FACTS)
    assert b["balance_date"] == "2026-09-30"
    assert b["ocf_q"] == -40                           # 9M - 6M
    assert b["quarters"] == {"2026-09-30": -40, "2026-06-30": -25, "2026-03-31": -30, "2025-12-31": -30}
    assert b["ocf_ttm"] == -125 and b["ocf_ytd"] == -95


def test_market_cap_cut_and_flags():
    cfg = {"market_cap": {"max_usd": 2e9, "soft_floor_flag_usd": 5e7}, "price_staleness_trading_days": 5}
    rows = [{"ticker": "BIG", "price": "20.4", "shares_outstanding": "100000000", "as_of_date": "2026-12-18"},
            {"ticker": "MIC", "price": "1", "shares_outstanding": "1000000", "as_of_date": "2026-12-18"},
            {"ticker": "OLD", "price": "10", "shares_outstanding": "1000000", "as_of_date": "2026-12-10"},
            {"ticker": "NIL", "price": "", "shares_outstanding": "", "as_of_date": ""}]
    out = {r["ticker"]: r for r in s3.market_cap_rows(rows, cfg, date(2026, 12, 19))}
    assert out["BIG"]["mcap_status"] == "fail" and "borderline" in out["BIG"]["mcap_flags"]
    assert out["MIC"]["mcap_status"] == "ok" and "microcap" in out["MIC"]["mcap_flags"]
    assert out["OLD"]["mcap_status"] == "needs_manual_check"
    assert out["NIL"]["mcap_status"] == "needs_manual_check"


def test_number_in_text():
    assert s3.number_in_text(213400000, "short-term investments 213,400 total")
    assert not s3.number_in_text(213400000, "short-term investments 1,213,400 total")


def test_readout_month_precision_uses_month_end():
    assert s3.readout_date("2027-12") == date(2027, 12, 31)
    assert s3.readout_date("2027-07-31") == date(2027, 7, 31)


def test_quote_check_rejects_paraphrase(tmp_path, monkeypatch):
    monkeypatch.setattr(s3, "ROOT", tmp_path)
    (tmp_path / "t.txt").write_text("We expect topline data in the second half of 2027.")
    ev = {"X": {"docs": {"periodic": {"text_path": "t.txt", "accession": "acc"}}}}
    s3.check_quotes({"X": {"quotes": {"t": {"doc": "periodic", "text": "expect topline data in the second  half of 2027"}}}}, ev)
    with pytest.raises(s3.StageError):
        s3.check_quotes({"X": {"quotes": {"t": {"doc": "periodic", "text": "topline expected 2H 2027"}}}}, ev)
