"""
FDMT / 4FRONT-1 Stage 5: post-readout valuation with iterative dilution.

Success equity value has no cited basis in the session (no commercial comps in the repo),
so it runs as a grid ($0.5B-$5B) and the script back-solves the success value today's
price implies. Failure value = net cash at readout x a multiple (my range).

Dilution: common + pre-funded warrants + RSUs always count; options and warrants exercise
when in the money at the solved price (proceeds added); a post-success raise of R gross at
price p x (1 - discount) adds R x (1 - fee) cash and R / (p (1 - disc)) shares; p solved by
fixed-point iteration. Hercules debt is in liabilities; extra Hercules tranches are debt and
leave equity value unchanged.

Run: python3 -I stage5/stage5_valuation.py   (needs ../inputs.json, ../stage4/pos_results.json)
"""
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
INP = json.load(open(os.path.join(HERE, "..", "inputs.json")))
POSR = json.load(open(os.path.join(HERE, "..", "stage4", "pos_results.json")))
BY = {d["name"]: d for d in INP["inputs"]}
CAP = {c["instrument"]: c for c in INP["capital_structure"]}
BS = INP["balance_sheet_2026_09_30_usd_m"]

PRICE = BY["share_price"]["value"]
S0 = (CAP["Common stock"]["shares"] + CAP["Pre-funded warrants (Feb 2024, 2024 Exchange, Nov 2025, Jan 2026 Exchange)"]["shares"]
      + CAP["RSUs"]["shares"])
OPTS = [(CAP["Stock options"]["shares"], CAP["Stock options"]["wa_exercise_price"]),
        (CAP["Stock options granted after 2026-09-30"]["shares"], CAP["Stock options granted after 2026-09-30"]["wa_exercise_price"]),
        (CAP["Common warrants"]["shares"], CAP["Common warrants"]["exercise_price"])]
LIQ = BS["cash"] + BS["marketable_current"] + BS["marketable_long_term"]
LIAB = BS["total_liabilities"]
BAL_DATE = dt.date(2026, 9, 30)
UC_MILESTONES = 3.1  # $m, UC Regents development milestones (cited upper bound; applicability to 4D-150 open)

A = {  # all unsourced unless noted
    "burn_q": {"low": 75.0, "base": 64.945, "high": 56.711},   # base = mean of cited 2026 Q1-Q3 OCF; high = cited Q3; low = analyst stress
    "readout": {k: dt.date.fromisoformat(v) for k, v in BY["readout_date"]["value"].items()},
    "fail_mult": {"low": 0.6, "base": 0.8, "high": 1.0},
    "raise_usd_m": {"low": 200.0, "base": 300.0, "high": 500.0},
    "raise_discount": {"low": 0.0, "base": 0.10, "high": 0.15},
    "raise_fee": 0.03,  # Leerink Sales Agreement commission cap, used as fee proxy (cited)
    "discount_rate": {"low": 0.0, "base": 0.12, "high": 0.20},
}
E_GRID = [500, 750, 1000, 1500, 2000, 2500, 3000, 4000, 5000]
POS = {k: POSR["margins"]["4.5"]["pos_ni"][k] for k in ("low", "base", "high")}
POS_CLEAN = {k: POSR["margins"]["4.5"]["pos_ni_and_clean"][k] for k in ("low", "base", "high")}


def per_share(equity_m, raise_m=0.0, disc=0.0, fee=0.0, extra_shares=0.0, it=500):
    p = equity_m * 1e6 / S0
    for _ in range(it):
        itm = [(n, k) for n, k in OPTS if p > k]
        n_itm = sum(n for n, _ in itm)
        proceeds = sum(n * k for n, k in itm)
        new = raise_m * 1e6 / (p * (1 - disc)) if raise_m > 0 else 0.0
        p_new = (equity_m * 1e6 + proceeds + raise_m * 1e6 * (1 - fee)) / (S0 + extra_shares + n_itm + new)
        if abs(p_new - p) < 1e-10:
            p = p_new
            break
        p = 0.5 * p + 0.5 * p_new
    else:
        raise RuntimeError("no convergence")
    new = raise_m * 1e6 / (p * (1 - disc)) if raise_m > 0 else 0.0
    n_itm = sum(n for n, k in OPTS if p > k)
    return p, {"fd_shares_m": (S0 + extra_shares + n_itm + new) / 1e6, "new_shares_m": new / 1e6}


def months(d):
    return (d - BAL_DATE).days / 30.4375


def cash_at(d, burn_q):
    return LIQ - burn_q * months(d) / 3.0


def net_cash_at(d, burn_q):
    return cash_at(d, burn_q) - LIAB


def failure_value(d, burn_key="base", mult_key="base"):
    return max(net_cash_at(d, A["burn_q"][burn_key]), 0) * A["fail_mult"][mult_key] * 1e6 / S0


def success_value(e, raise_key="base", disc_key="base"):
    return per_share(e - UC_MILESTONES, A["raise_usd_m"][raise_key], A["raise_discount"][disc_key], A["raise_fee"])


def pv(d, r):
    t = (d - dt.date(2026, 12, 18)).days / 365.25
    return 1 / (1 + r) ** t, t


def ev(pos, e, d, r, f=None, raise_key="base", disc_key="base"):
    f = failure_value(d) if f is None else f
    s, _ = success_value(e, raise_key, disc_key)
    return pv(d, r)[0] * (pos * s + (1 - pos) * f)


def implied_e(pos, d, r, f=None, raise_key="base", disc_key="base", target=PRICE):
    lo, hi = 1.0, 50000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if ev(pos, mid, d, r, f, raise_key, disc_key) < target:
            lo = mid
        else:
            hi = mid
    return mid


def breakeven_pos(e, d, r, f=None):
    s, _ = success_value(e)
    f = failure_value(d) if f is None else f
    return (PRICE / pv(d, r)[0] - f) / (s - f)


def main():
    out, ok = [], True

    def chk(n, c, d):
        nonlocal ok
        ok &= bool(c)
        out.append(f"[{'PASS' if c else 'FAIL'}] {n}: {d}")

    RD = A["readout"]["base"]
    p0, _ = per_share(1000.0)
    p1, _ = per_share(1000.0, raise_m=300, disc=0.0, fee=0.0)
    chk("Raise at fair price, no fee, leaves value per share unchanged", abs(p0 - p1) < 1e-6, f"{p0:.4f} vs {p1:.4f}")
    p2, _ = per_share(1000.0, raise_m=300, disc=0.10, fee=0.03)
    chk("Discounted raise lowers value per share", p2 < p0, f"{p2:.4f} < {p0:.4f}")
    vals = [success_value(e)[0] for e in E_GRID]
    chk("Success value per share rises with equity value", all(b > a for a, b in zip(vals, vals[1:])), ", ".join(f"{v:.2f}" for v in vals))
    chk("Options out of the money at today's price ($9.96 < $12.15 lowest strike)", all(PRICE < k for _, k in OPTS), "no TSM shares today")
    mcap = PRICE * (S0 - CAP["RSUs"]["shares"]) / 1e6
    chk("Basic market cap incl. pre-funded = 72.38m x $9.96", abs(mcap - 720.95) < 0.5, f"${mcap:.1f}m")
    ie = implied_e(POS["base"], RD, A["discount_rate"]["base"])
    chk("Implied success value reproduces price", abs(ev(POS["base"], ie, RD, A["discount_rate"]["base"]) - PRICE) < 1e-3, f"E = ${ie:.0f}m")
    chk("Higher PoS needs lower implied success value", implied_e(POS["high"], RD, .12) < ie < implied_e(POS["low"], RD, .12), "ok")

    res = {"price": PRICE, "S0": S0, "liquidity_2026_09_30": LIQ, "liabilities_2026_09_30": LIAB, "assumptions": {k: {kk: str(vv) for kk, vv in v.items()} if isinstance(v, dict) else v for k, v in A.items()},
           "pos_used": {"ni": POS, "ni_and_clean": POS_CLEAN}}
    # Table: cash at readout
    T2 = []
    for rk in ("low", "base", "high"):
        for bk in ("low", "base", "high"):
            d = A["readout"][rk]
            T2.append({"readout": str(d), "burn_q": A["burn_q"][bk], "months": round(months(d), 2), "cash": round(cash_at(d, A["burn_q"][bk]), 1),
                       "net_cash": round(net_cash_at(d, A["burn_q"][bk]), 1)})
    res["cash_at_readout"] = T2
    T3 = {bk: {mk: failure_value(RD, bk, mk) for mk in A["fail_mult"]} for bk in A["burn_q"]}
    res["failure_ps"] = T3
    f_base = failure_value(RD)
    T4 = []
    for e in E_GRID:
        row = {"E": e}
        for name, rk, dk in (("no_disc_300", "base", "low"), ("disc10_200", "low", "base"), ("disc10_300", "base", "base"),
                             ("disc10_500", "high", "base"), ("disc15_500", "high", "high")):
            row[name] = success_value(e, rk, dk)[0]
        s, info = success_value(e)
        row.update(info)
        T4.append(row)
    res["success_ps"] = T4
    T5 = {}
    for lab, P in (("ni", POS), ("ni_and_clean", POS_CLEAN)):
        T5[lab] = {pk: {e: ev(P[pk], e, RD, A["discount_rate"]["base"]) for e in E_GRID} for pk in P}
    res["ev_ps"] = T5
    T6 = {}
    for lab, P in (("ni", POS), ("ni_and_clean", POS_CLEAN)):
        T6[lab] = {pk: {rk: implied_e(P[pk], RD, A["discount_rate"][rk]) for rk in A["discount_rate"]} for pk in P}
    res["implied_success_equity_m"] = T6
    T7 = {e: breakeven_pos(e, RD, A["discount_rate"]["base"]) for e in E_GRID}
    res["breakeven_pos"] = T7
    # pre-readout ATM sensitivity: $50m at $9.96, 3% fee, value-neutral check
    atm_sh = 50e6 / PRICE
    f_atm = max(net_cash_at(RD, A["burn_q"]["base"]) + 50 * 0.97, 0) * 0.8 * 1e6 / (S0 + atm_sh)
    s_atm = per_share(2000 + 48.5 - UC_MILESTONES, 300, 0.10, 0.03, extra_shares=atm_sh)[0]
    res["pre_readout_atm_50m"] = {"failure_ps": f_atm, "success_ps_at_2000": s_atm, "base_failure_ps": f_base, "base_success_ps_at_2000": success_value(2000)[0]}
    out.append(f"Overall: {'ALL PASS' if ok else 'FAILURES PRESENT'}")
    open(os.path.join(HERE, "sanity_checks.txt"), "w").write("\n".join(out) + "\n")
    json.dump(res, open(os.path.join(HERE, "valuation_results.json"), "w"), indent=1, default=str)

    usd = lambda x: f"${x:,.2f}"
    m = lambda x: f"${x:,.0f}m" if x < 1000 else f"${x/1000:,.1f}B"
    L = ["# FDMT Stage 5: valuation and dilution", "",
         "**Status:** Sensitivity grid - pending cited source. Success equity, failure multiple, burn stress, raise terms and discount rate are unsourced. "
         "PoS comes from Stage 4 (margin 4.5).", "",
         "## Table 1. Market snapshot (price 2026-12-18)", "", "| Item | Value | Status |", "|---|---:|---|",
         f"| Share price | {usd(PRICE)} | Cited (Yahoo via yfinance) |",
         f"| Common + pre-funded warrants | {(S0 - CAP['RSUs']['shares']):,} | Cited |",
         f"| RSUs (counted in full) | {CAP['RSUs']['shares']:,} | Cited |",
         f"| Options + warrants (all out of the money at $9.96) | {sum(n for n, _ in OPTS):,} | Cited |",
         f"| Market cap, common + pre-funded | {m(mcap)} | Computed |",
         f"| Cash and marketable securities 2026-09-30 | ${LIQ:.1f}m | Cited |",
         f"| Total liabilities 2026-09-30 (incl. $20m Hercules) | ${LIAB:.1f}m | Cited |",
         f"| Enterprise value (mcap - cash + liabilities) | {m(mcap - LIQ + LIAB)} | Computed |", "",
         "## Table 2. Cash at readout", "", "Burn: base = mean of cited 2026 quarterly OCF ($64.9m); high = cited Q3 ($56.7m); low = $75m stress for 4SIGHT ramp (unsourced).", "",
         "| Readout | Burn/qtr | Months from 9/30 | Cash at readout | Less 9/30 liabilities |", "|---|---:|---:|---:|---:|"]
    for r in T2:
        L.append(f"| {r['readout']} | ${r['burn_q']:.1f}m | {r['months']:.1f} | ${r['cash']:.0f}m | ${r['net_cash']:.0f}m |")
    L += ["", f"## Table 3. Value per share on failure (readout {RD})", "", "Equity = (cash less liabilities) x multiple (my range). No raise on failure.", "",
          "| Burn/qtr | 0.6x | 0.8x | 1.0x |", "|---|---:|---:|---:|"]
    for bk in ("low", "base", "high"):
        L.append(f"| ${A['burn_q'][bk]:.1f}m | " + " | ".join(usd(T3[bk][mk]) for mk in ("low", "base", "high")) + " |")
    L += ["", "## Table 4. Value per share after a positive readout (iterative dilution)", "",
          "E = total equity value right after topline, before financing (includes cash). UC Regents development milestones ($3.1m) deducted. 3% fee.", "",
          "| Success equity | No-disc. $300m | 10% disc. $200m | 10% disc. $300m (base) | 10% disc. $500m | 15% disc. $500m | FD shares, base (m) | New shares, base (m) |",
          "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in T4:
        L.append(f"| {m(r['E'])} | {usd(r['no_disc_300'])} | {usd(r['disc10_200'])} | {usd(r['disc10_300'])} | {usd(r['disc10_500'])} | {usd(r['disc15_500'])} | {r['fd_shares_m']:.1f} | {r['new_shares_m']:.1f} |")
    for lab, title in (("ni", "PoS = P(NI win)"), ("ni_and_clean", "PoS = P(NI win and clean label)")):
        L += ["", f"## Table 5{'a' if lab == 'ni' else 'b'}. Expected value per share today, {title}", "",
              f"Base failure {usd(f_base)}, base raise, 12% a year to {RD}. Compare with {usd(PRICE)}.", "",
              "| PoS case | " + " | ".join(m(e) for e in E_GRID) + " |", "|---|" + "---:|" * len(E_GRID)]
        P = POS if lab == "ni" else POS_CLEAN
        for pk in ("low", "base", "high"):
            L.append(f"| {pk} ({100*P[pk]:.0f}%) | " + " | ".join(usd(T5[lab][pk][e]) for e in E_GRID) + " |")
    L += ["", "## Table 6. Success equity value implied by $9.96", "", "Columns: annual discount rate to readout (my range).", "",
          "| PoS basis | Case | 0% | 12% | 20% |", "|---|---|---:|---:|---:|"]
    for lab in ("ni", "ni_and_clean"):
        P = POS if lab == "ni" else POS_CLEAN
        for pk in ("low", "base", "high"):
            L.append(f"| {lab} | {pk} ({100*P[pk]:.0f}%) | " + " | ".join(m(T6[lab][pk][rk]) for rk in ("low", "base", "high")) + " |")
    L += ["", "## Table 7. Break-even PoS for each success equity value (base failure, base raise, 12%)", "",
          "| Success equity | " + " | ".join(m(e) for e in E_GRID) + " |", "|---|" + "---:|" * len(E_GRID),
          "| Break-even PoS | " + " | ".join(f"{100*T7[e]:.0f}%" if 0 <= T7[e] <= 1 else ("<0%" if T7[e] < 0 else ">100%") for e in E_GRID) + " |", "",
          "## Pre-readout ATM check", "",
          f"Selling $50m at $9.96 before readout moves base failure value from {usd(f_base)} to {usd(f_atm)} and the $2B success value from "
          f"{usd(success_value(2000)[0])} to {usd(s_atm)}. At today's price the ATM is close to value-neutral; it becomes dilutive only if sold below fair value.", "",
          "Sanity checks: sanity_checks.txt."]
    open(os.path.join(HERE, "valuation_tables.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(out))
    print("fail base", f_base, "implied", {k: {pk: round(v['base']) for pk, v in T6[k].items()} for k in T6})
    print("success", [(r["E"], round(r["disc10_300"], 2)) for r in T4])
    print("BE", {e: round(v, 3) for e, v in T7.items()})


if __name__ == "__main__":
    main()
