import math
from datetime import date

from screener.runway import add_months, runway

BAL = date(2026, 9, 30)
READOUT = date(2027, 6, 30)          # readout + 6 months = 2027-12-30, ~15 months out


def test_add_months_clamps_day():
    assert add_months(date(2027, 8, 31), 6) == date(2028, 2, 29)


def test_normal_burning_quarter_passes():
    # 300m cash, 15m/quarter burn (5m/month) -> 60 months; TTM 72m/yr (6m/month) -> 50 months
    r = runway(300e6, -15e6, -72e6, BAL, READOUT)
    assert r.status == "pass"
    assert math.isclose(r.runway_q_months, 60) and math.isclose(r.runway_ttm_months, 50)
    assert r.shorter_months == r.runway_ttm_months
    assert r.margin_months > 0 and not r.flags


def test_normal_burning_quarter_fails_on_shorter_runway():
    # quarter says 30 months, TTM says 10 months; required ~15 -> fail on the shorter
    r = runway(60e6, -6e6, -72e6, BAL, READOUT)
    assert r.status == "fail" and math.isclose(r.shorter_months, 10)


def test_cash_generating_quarter_not_used():
    # quarter generated cash (milestone); TTM alone passes -> manual check, never infinite runway
    r = runway(300e6, 20e6, -72e6, BAL, READOUT)
    assert r.runway_q_months is None
    assert r.status == "needs_manual_check"
    assert any("cash generated" in f for f in r.flags)
    assert math.isfinite(r.shorter_months)


def test_cash_generating_quarter_but_ttm_fails():
    r = runway(30e6, 20e6, -72e6, BAL, READOUT)
    assert r.status == "fail" and math.isclose(r.shorter_months, 5)


def test_zero_burn_quarter_no_division():
    r = runway(100e6, 0.0, 0.0, BAL, READOUT)
    assert r.status == "needs_manual_check"
    assert r.runway_q_months is None and r.runway_ttm_months is None and r.shorter_months is None
    assert any("zero burn" in f for f in r.flags)


def test_near_term_debt_exceeds_cash_is_distressed():
    r = runway(50e6, -10e6, -40e6, BAL, READOUT, debt_due_before_readout=60e6)
    assert r.status == "fail" and r.distressed
    assert r.runway_q_months == 0 and r.runway_ttm_months == 0 and r.shorter_months == 0
    assert r.available_cash < 0


def test_covenant_minimum_is_unavailable():
    r = runway(100e6, -10e6, -40e6, BAL, READOUT, covenant_min_cash=40e6)
    assert r.available_cash == 60e6 and math.isclose(r.runway_q_months, 18)


def test_never_negative_months():
    r = runway(10e6, -10e6, -40e6, BAL, READOUT, debt_due_before_readout=10e6)
    assert r.distressed and r.shorter_months == 0
