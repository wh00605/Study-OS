"""Dual adjusted runway, per the Stage 3 spec.

All money in USD. Operating cash flow (ocf) follows the filing's sign: negative
means cash burned. Runway is computed twice, from the last quarter annualised
and from the trailing four quarters, against cash left after debt principal
due before the readout and any covenant minimum cash. The shorter runway
decides pass or fail. Never divides by zero, never returns an infinite or
negative runway.
"""
import calendar
from dataclasses import dataclass, field
from datetime import date


def add_months(d, months):
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def months_between(a, b):
    """Calendar months from a to b as a float (negative if b is before a)."""
    return (b - a).days / (365.25 / 12)


@dataclass
class RunwayResult:
    status: str                         # pass, fail, needs_manual_check
    available_cash: float
    runway_q_months: float | None       # None when not computable
    runway_ttm_months: float | None
    shorter_months: float | None
    required_months: float              # balance date -> readout + 6 months
    margin_months: float | None         # shorter minus required
    distressed: bool = False
    flags: list = field(default_factory=list)


def _one(available, ocf, months_in_period, label, flags):
    if ocf is None:
        flags.append(f"{label}: operating cash flow not available")
        return None
    if ocf >= 0:
        kind = "zero burn" if ocf == 0 else "cash generated"
        flags.append(f"{label}: {kind} (operating cash flow {ocf:,.0f}); runway not computed from it")
        return None
    monthly_burn = -ocf / months_in_period
    return available / monthly_burn


def runway(cash_sti, ocf_quarter, ocf_ttm, balance_date, readout_date,
           debt_due_before_readout=0.0, covenant_min_cash=0.0):
    required = months_between(balance_date, add_months(readout_date, 6))
    available = cash_sti - (debt_due_before_readout or 0.0) - (covenant_min_cash or 0.0)
    flags = []
    if available <= 0:
        flags.append(f"available cash after debt and covenant deductions is {available:,.0f}")
        return RunwayResult("fail", available, 0.0, 0.0, 0.0, required, 0.0 - required,
                            distressed=True, flags=flags)
    rq = _one(available, ocf_quarter, 3, "last quarter", flags)
    rt = _one(available, ocf_ttm, 12, "trailing four quarters", flags)
    computed = [r for r in (rq, rt) if r is not None]
    if not computed:
        return RunwayResult("needs_manual_check", available, None, None, None, required, None, flags=flags)
    shorter = min(computed)
    margin = shorter - required
    if len(computed) == 2:
        status = "pass" if margin >= 0 else "fail"
    else:
        # One figure unusable: the other alone can fail the company, but not pass it.
        status = "fail" if margin < 0 else "needs_manual_check"
    return RunwayResult(status, available, rq, rt, shorter, required, margin, flags=flags)
