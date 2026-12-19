"""
AURA Stage 5: valuation and iterative capital-structure / dilution model.

LABEL: sensitivity grid - pending cited natural-history control arm, and
pending cited commercial inputs (epidemiology, pricing, M&A comps are open
items in inputs.json). The equity value after a positive readout is therefore
a GRID, not an estimate. The main output is what the current price implies.

Reads: ../inputs.json, ../stage4/pos_results.json
Writes: valuation_results.json, valuation_tables.md, sanity_checks.txt
"""
import datetime as dt
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LABEL = ("Sensitivity grid - pending cited natural-history control arm and "
         "pending cited commercial inputs")

# --------------------------------------------------------------------------
# Cited inputs (inputs.json)
# --------------------------------------------------------------------------
with open(os.path.join(HERE, "..", "inputs.json")) as f:
    RAW = json.load(f)
BY = {d["name"]: d for d in RAW["inputs"]}
CAP = {c["instrument"]: c for c in RAW["capital_structure"]}
LIC = RAW["licences"]

PRICE = BY["share_price"]["value"]                       # 7.07, 2026-12-18
PRICE_DATE = dt.date(2026, 12, 18)
SHARES_BASE = BY["shares_base_incl_prefunded"]["value"]  # 111,445,737
CASH_0930 = BY["cash_and_securities"]["value"]           # 297.2 $m
LIAB_0930 = BY["total_liabilities"]["value"]             # 34.19 $m
BURN = BY["operating_cash_burn_2026"]["value"]           # Q1..Q3 $m
BS_DATE = dt.date(2026, 9, 30)
LPI = {k: dt.date.fromisoformat(BY["last_patient_in"][k]) for k in ("low", "base", "high")}
T65 = dt.timedelta(weeks=BY["primary_timepoint"]["value"])

assert SHARES_BASE == (CAP["Common stock"]["shares"] + CAP["Pre-funded warrants 2025"]["shares"]
                       + CAP["Pre-funded warrants 2026"]["shares"])

RSUS = CAP["RSUs"]["shares"] + CAP["RSUs granted 2026-12-15"]["shares"]
# Strike-bearing instruments: (label, shares, strike, status)
INSTR = [
    ("Common warrants 2025", CAP["Common warrants 2025"]["shares"], CAP["Common warrants 2025"]["exercise_price"], "Cited"),
    ("Stock options (WAEP)", CAP["Stock options"]["shares"], CAP["Stock options"]["weighted_avg_exercise_price"],
     "Cited count; single strike at WAEP is an approximation (strike distribution not disclosed)"),
    ("Options granted 2026-12-15", CAP["Options granted 2026-12-15"]["shares"], PRICE,
     "Strike unknown; placeholder = 2026-12-18 close"),
]
MILESTONES_ON_SUCCESS = {  # $m, cited totals; timing not disclosed
    "Clearside (all milestones)": 21.0,
    "NIH dev/reg": 0.7,
    "Rakuten": 0.2,
}

# --------------------------------------------------------------------------
# Analyst ranges (status: My range, no source; pending user confirmation)
# --------------------------------------------------------------------------
A = {
    "topline_lag_weeks": {"low": 6, "base": 8, "high": 12},     # cutoff -> topline
    # quarterly burn, $m, drawn from cited 2026 quarters (not a forecast)
    "burn_q": {"low_cash": BURN["Q2"], "base": float(np.mean(list(BURN.values()))), "high_cash": BURN["Q3"]},
    # failure: market value of equity as multiple of net cash at readout
    "fail_cash_multiple": {"low": 0.6, "base": 0.8, "high": 1.0},
    # success: raise after a positive readout ($m) and discount to post-money price
    "raise_usd_m": {"low": 150.0, "base": 250.0, "high": 400.0},
    "raise_discount": {"low": 0.0, "base": 0.10, "high": 0.15},
    "raise_fee": CAP["ATM (Jefferies 2026 Sales Agreement)"]["commission"],  # 3%, cited ATM rate used as fee proxy
    "discount_rate": {"low": 0.0, "base": 0.12, "high": 0.20},  # annual, to readout
    # equity value immediately after positive topline, before financing,
    # before licence milestones ($m). GRID ONLY.
    "success_equity_grid": [500, 750, 1000, 1500, 2000, 3000],
}


# --------------------------------------------------------------------------
# Capital structure: iterative fully diluted per-share value
# --------------------------------------------------------------------------
def per_share(equity_m, raise_m=0.0, disc=0.0, fee=0.0, tol=1e-10, it=500):
    """Fixed point for value per share p given pre-financing equity value.

    Holders exercise instruments with strike < p (cash proceeds added).
    RSUs always count. A raise of raise_m gross at price p*(1-disc) adds
    raise_m*(1-fee) of cash and raise_m/(p*(1-disc)) shares.
    p = (E + proceeds(p) + net raise) / (S + itm(p) + new(p))
    Returns p, detail dict."""
    E = equity_m * 1e6
    S0 = SHARES_BASE + RSUS
    p = max(E / S0, 1e-6)
    hist = []
    for i in range(it):
        itm = [(n, k) for _, n, k, _ in INSTR if k < p]
        proceeds = sum(n * k for n, k in itm)
        n_itm = sum(n for n, _ in itm)
        new = raise_m * 1e6 / (p * (1 - disc)) if raise_m > 0 else 0.0
        p_new = (E + proceeds + raise_m * 1e6 * (1 - fee)) / (S0 + n_itm + new)
        hist.append(p_new)
        if abs(p_new - p) < tol:
            p = p_new
            break
        p = 0.5 * p + 0.5 * p_new  # damped to avoid 2-cycles at strike edges
    else:
        raise RuntimeError(f"no convergence for E={equity_m}")
    itm = [(lbl, n, k) for lbl, n, k, _ in INSTR if k < p]
    new = raise_m * 1e6 / (p * (1 - disc)) if raise_m > 0 else 0.0
    return p, {"iterations": i + 1, "itm": [x[0] for x in itm],
               "fd_shares": S0 + sum(x[1] for x in itm) + new,
               "new_shares": new, "converged_to": p}


# --------------------------------------------------------------------------
# Timeline and cash
# --------------------------------------------------------------------------
def readout_date(lpi_key, lag_key):
    return LPI[lpi_key] + T65 + dt.timedelta(weeks=A["topline_lag_weeks"][lag_key])


def cash_at(date, burn_q):
    q = (date - BS_DATE).days / (365.25 / 4)
    return CASH_0930 - burn_q * q, q


def net_cash_at(date, burn_q):
    c, q = cash_at(date, burn_q)
    return c - LIAB_0930, c, q


# --------------------------------------------------------------------------
# Valuation
# --------------------------------------------------------------------------
def failure_value(date, burn_key, mult_key):
    nc, c, q = net_cash_at(date, A["burn_q"][burn_key])
    eq = max(0.0, nc * A["fail_cash_multiple"][mult_key])
    p, d = per_share(eq)
    return p, {"net_cash_m": nc, "cash_m": c, "quarters": q, "equity_m": eq, **d}


def success_value(equity_m, raise_key, disc_key):
    eq = equity_m - sum(MILESTONES_ON_SUCCESS.values())
    return per_share(eq, A["raise_usd_m"][raise_key], A["raise_discount"][disc_key], A["raise_fee"])


def pv_factor(date, r):
    t = (date - PRICE_DATE).days / 365.25
    return 1.0 / (1.0 + r) ** t, t


def implied_success_equity(pos, f_ps, date, r, raise_key, disc_key):
    """Solve for success equity value ($m) so that discounted expected value
    per share equals today's price."""
    df, _ = pv_factor(date, r)
    target = PRICE / df  # value at readout needed
    need_ps = (target - (1 - pos) * f_ps) / pos
    lo, hi = 1.0, 50000.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if success_value(mid, raise_key, disc_key)[0] < need_ps:
            lo = mid
        else:
            hi = mid
    return mid, need_ps


def main():
    log, ok = [], True

    def chk(name, cond, detail):
        nonlocal ok
        ok &= bool(cond)
        log.append(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")

    with open(os.path.join(HERE, "..", "stage4", "pos_results.json")) as f:
        P4 = json.load(f)
    POS = {rule: {k: v["pos"] for k, v in P4["results"][rule].items()} for rule in P4["results"]}

    # ---- checks on capital structure
    p, d = per_share(PRICE * (SHARES_BASE + RSUS) / 1e6)
    chk("no strike instruments ITM below $4.90", per_share(4.0 * SHARES_BASE / 1e6)[1]["itm"] == [],
        "equity at $4.00/basic share")
    p_hi, d_hi = per_share(20 * SHARES_BASE / 1e6)
    chk("all instruments ITM at high value", len(d_hi["itm"]) == len(INSTR), f"{d_hi['itm']}")
    p0, _ = per_share(1000.0)
    p1, _ = per_share(1000.0, raise_m=300, disc=0.0, fee=0.0)
    chk("raise at fair price, no fee, leaves value per share unchanged", abs(p0 - p1) < 1e-6,
        f"{p0:.6f} vs {p1:.6f}")
    p2, _ = per_share(1000.0, raise_m=300, disc=0.10, fee=0.03)
    chk("discounted raise lowers value per share", p2 < p0, f"{p2:.4f} < {p0:.4f}")
    mono = [success_value(e, "base", "base")[0] for e in A["success_equity_grid"]]
    chk("success value per share rises with equity value", all(np.diff(mono) > 0), f"{np.round(mono, 2)}")
    # runway check vs guidance "into 1H 2029"
    for bk, b in A["burn_q"].items():
        q_left = CASH_0930 / b
        end = BS_DATE + dt.timedelta(days=q_left * 365.25 / 4)
        log.append(f"[INFO] runway at burn {b:.1f}/qtr ({bk}): cash lasts to {end}")
    end_base = BS_DATE + dt.timedelta(days=CASH_0930 / A["burn_q"]["base"] * 365.25 / 4)
    chk("runway at base burn consistent with 'into 1H 2029' guidance",
        dt.date(2028, 10, 1) <= end_base <= dt.date(2029, 6, 30), f"{end_base}")
    for lk in ["low", "base", "high"]:
        for gk in ["low", "base", "high"]:
            rd = readout_date(lk, gk)
            if rd > dt.date(2027, 12, 31):
                log.append(f"[FLAG] readout {rd} (LPI {lk}, lag {gk}) falls after 2H 2027 guidance")

    # ---- current market snapshot
    mkt_fd = per_share(PRICE * (SHARES_BASE + RSUS) / 1e6)
    S_now = SHARES_BASE + RSUS + sum(n for _, n, k, _ in INSTR if k < PRICE)
    mcap_basic = PRICE * SHARES_BASE / 1e6
    mcap_tsm = (PRICE * S_now - sum(n * k for _, n, k, _ in INSTR if k < PRICE)) / 1e6
    snap = {"price": PRICE, "shares_base": SHARES_BASE, "rsus": RSUS,
            "itm_at_price": [l for l, n, k, _ in INSTR if k < PRICE],
            "mcap_basic_m": mcap_basic, "mcap_tsm_m": mcap_tsm,
            "ev_basic_m": mcap_basic - (CASH_0930 - LIAB_0930)}

    # ---- cash at readout (base LPI)
    cash_rows = []
    for lk in ["low", "base", "high"]:
        for bk in ["low_cash", "base", "high_cash"]:
            rd = readout_date(lk, "base")
            nc, c, q = net_cash_at(rd, A["burn_q"][bk])
            cash_rows.append((lk, bk, rd, q, c, nc))

    # ---- failure value grid
    RD = readout_date("base", "base")
    fail = {}
    for bk in ["low_cash", "base", "high_cash"]:
        for mk in ["low", "base", "high"]:
            fail[(bk, mk)] = failure_value(RD, bk, mk)
    chk("failure value per share below current price in all cells",
        all(v[0] < PRICE for v in fail.values()), f"max {max(v[0] for v in fail.values()):.2f}")

    # ---- success value grid
    succ = {}
    for e in A["success_equity_grid"]:
        for rk in ["low", "base", "high"]:
            for dk in ["low", "base", "high"]:
                succ[(e, rk, dk)] = success_value(e, rk, dk)
    chk("fixed point converged in all success cells", all(v[1]["iterations"] < 500 for v in succ.values()),
        f"max iterations {max(v[1]['iterations'] for v in succ.values())}")

    # ---- expected value today: PoS case x success equity (base everything else)
    f_base = fail[("base", "base")][0]
    df_base, t_base = pv_factor(RD, A["discount_rate"]["base"])
    ev = {}
    for rule in POS:
        for pk in ["low", "base", "high"]:
            for e in A["success_equity_grid"]:
                s = succ[(e, "base", "base")][0]
                ev[(rule, pk, e)] = df_base * (POS[rule][pk] * s + (1 - POS[rule][pk]) * f_base)

    # ---- market-implied success equity
    implied = {}
    for rule in POS:
        for pk in ["low", "base", "high"]:
            for rk in ["low", "base", "high"]:
                e_imp, need = implied_success_equity(POS[rule][pk], f_base, RD, A["discount_rate"][rk], "base", "base")
                implied[(rule, pk, rk)] = (e_imp, need)
    # round-trip check
    e_chk, _ = implied[("b_to_cutoff", "base", "base")]
    s_chk = success_value(e_chk, "base", "base")[0]
    rt = df_base * (POS["b_to_cutoff"]["base"] * s_chk + (1 - POS["b_to_cutoff"]["base"]) * f_base)
    chk("implied success equity reproduces $7.07", abs(rt - PRICE) < 1e-3, f"{rt:.4f}")

    # ---- break-even PoS for each success equity
    breakeven = {}
    for e in A["success_equity_grid"]:
        s = succ[(e, "base", "base")][0]
        target = PRICE / df_base
        breakeven[e] = (target - f_base) / (s - f_base) if s > f_base else float("nan")

    # ---------------------------------------------------------------- output
    pc = lambda x: f"{100*x:.0f}%"
    usd = lambda x: f"${x:,.2f}"
    L = [f"# AURA Stage 5: valuation and dilution\n\n**Status:** {LABEL}.\n",
         "The equity value after a positive readout has no cited basis yet (epidemiology, pricing and "
         "M&A comps are open items), so it is run as a grid. The main output is what $7.07 implies.\n"]
    L.append("## Table 1. Market snapshot (price 2026-12-18)\n")
    L.append("| Item | Value | Status |\n|---|---:|---|")
    L.append(f"| Share price | {usd(PRICE)} | User input |")
    L.append(f"| Shares incl. pre-funded | {SHARES_BASE:,} | Cited |")
    L.append(f"| RSUs (counted in full) | {RSUS:,} | Cited |")
    L.append(f"| Market cap, basic incl. pre-funded | ${mcap_basic:,.0f}m | Computed |")
    L.append(f"| Market cap, TSM at $7.07 (ITM: {', '.join(snap['itm_at_price']) or 'none'}) | ${mcap_tsm:,.0f}m | Computed |")
    L.append(f"| Cash and securities 2026-09-30 | ${CASH_0930:.1f}m | Cited |")
    L.append(f"| Total liabilities 2026-09-30 | ${LIAB_0930:.1f}m | Cited |")
    L.append(f"| Enterprise value (basic mcap - cash + liabilities) | ${snap['ev_basic_m']:,.0f}m | Computed |")

    L.append("\n## Table 2. Readout timing and cash at readout\n")
    L.append("Readout = LPI + 65 weeks + topline lag (base 8 weeks; my range 6/8/12). Burn rates are the cited 2026 quarters, not a forecast.\n")
    L.append("| LPI | Burn/qtr | Readout | Quarters from 2026-09-30 | Cash at readout | Cash less 9/30 liabilities |\n|---|---|---|---:|---:|---:|")
    bname = {"low_cash": f"${A['burn_q']['low_cash']:.1f}m (Q2)", "base": f"${A['burn_q']['base']:.1f}m (Q1-Q3 avg)",
             "high_cash": f"${A['burn_q']['high_cash']:.1f}m (Q3)"}
    for lk, bk, rd, q, c, nc in cash_rows:
        L.append(f"| {LPI[lk]} | {bname[bk]} | {rd} | {q:.2f} | ${c:.0f}m | ${nc:.0f}m |")
    flags = [l for l in log if l.startswith("[FLAG]")]
    if flags:
        L.append("\n" + "\n".join(f"- {f[7:]}" for f in flags))

    L.append(f"\n## Table 3. Value per share on failure (readout {RD})\n")
    L.append("Equity = (cash less liabilities) x multiple. The multiple is my range, no source. No raise on failure.\n")
    L.append("| Burn/qtr | 0.6x net cash | 0.8x | 1.0x |\n|---|---:|---:|---:|")
    for bk in ["low_cash", "base", "high_cash"]:
        L.append(f"| {bname[bk]} | " + " | ".join(usd(fail[(bk, mk)][0]) for mk in ["low", "base", "high"]) + " |")

    L.append("\n## Table 4. Value per share after a positive readout (iterative dilution)\n")
    L.append("Equity grid is total equity value right after topline (includes cash at readout, about $156m base), pre-financing, before licence milestones. Deducts cited Clearside, NIH and Rakuten milestone totals "
             f"(${sum(MILESTONES_ON_SUCCESS.values()):.1f}m); Inserm Phase 3 milestone amount unknown and not deducted. "
             "Options and warrants exercise when in the money at the solved price; raise priced off the solved post-money price "
             f"less discount, {100*A['raise_fee']:.0f}% fee.\n")
    L.append("| Success equity ($m) | No-discount raise $250m | 10% disc. $150m | 10% disc. $250m (base) | 10% disc. $400m | 15% disc. $400m | FD shares, base (m) | New shares, base (m) |")
    L.append("|---:|---:|---:|---:|---:|---:|---:|---:|")
    for e in A["success_equity_grid"]:
        b = succ[(e, "base", "base")]
        L.append(f"| {e:,} | {usd(succ[(e,'base','low')][0])} | {usd(succ[(e,'low','base')][0])} | {usd(b[0])} | "
                 f"{usd(succ[(e,'high','base')][0])} | {usd(succ[(e,'high','high')][0])} | {b[1]['fd_shares']/1e6:.1f} | {b[1]['new_shares']/1e6:.1f} |")

    for rule, nm in [("b_to_cutoff", "Rule (b), primary"), ("a_trunc65", "Rule (a), window check")]:
        L.append(f"\n## Table 5{'a' if rule.startswith('b') else 'b'}. Expected value per share today, {nm}\n")
        L.append(f"Base failure value {usd(f_base)}, base raise, discounted {t_base:.2f} years at "
                 f"{100*A['discount_rate']['base']:.0f}%. Compare with $7.07.\n")
        L.append("| PoS case | PoS | " + " | ".join(f"${e:,}m" for e in A["success_equity_grid"]) + " |")
        L.append("|---|---:|" + "---:|" * len(A["success_equity_grid"]))
        for pk in ["low", "base", "high"]:
            L.append(f"| {pk} | {pc(POS[rule][pk])} | " + " | ".join(usd(ev[(rule, pk, e)]) for e in A["success_equity_grid"]) + " |")

    L.append("\n## Table 6. What $7.07 implies: success equity value needed ($m, pre-financing)\n")
    L.append("Base failure value and base raise. Columns are the annual discount rate to readout (my range).\n")
    L.append("| Rule | PoS case | PoS | 0% | 12% (base) | 20% | Per share needed at readout (12%) |\n|---|---|---:|---:|---:|---:|---:|")
    for rule, nm in [("b_to_cutoff", "(b) primary"), ("a_trunc65", "(a) window")]:
        for pk in ["low", "base", "high"]:
            L.append(f"| {nm} | {pk} | {pc(POS[rule][pk])} | " +
                     " | ".join(f"${implied[(rule, pk, rk)][0]:,.0f}m" for rk in ["low", "base", "high"]) +
                     f" | {usd(implied[(rule, pk, 'base')][1])} |")

    L.append("\n## Table 7. Break-even PoS for each success equity value (base failure, raise, 12%)\n")
    L.append("| Success equity ($m) | " + " | ".join(f"{e:,}" for e in A["success_equity_grid"]) + " |")
    L.append("|---|" + "---:|" * len(A["success_equity_grid"]))
    L.append("| PoS needed to justify $7.07 | " + " | ".join(pc(breakeven[e]) if breakeven[e] <= 1 else ">100%" for e in A["success_equity_grid"]) + " |")

    L.append("\n## Analyst ranges used (status: my range, no source; pending confirmation)\n")
    L.append(f"- Topline lag after cutoff: {A['topline_lag_weeks']} weeks")
    L.append(f"- Failure multiple of net cash: {A['fail_cash_multiple']}")
    L.append(f"- Post-success raise: {A['raise_usd_m']} $m at discount {A['raise_discount']}; fee {A['raise_fee']} (cited ATM commission used as proxy)")
    L.append(f"- Discount rate to readout: {A['discount_rate']}")
    L.append(f"- Success equity grid: {A['success_equity_grid']} $m")
    L.append(f"- Options: one strike at WAEP $7.47 (distribution not disclosed); 60,000 Dec-2026 options strike unknown, placeholder $7.07")
    L.append("- RSUs counted in full (no net settlement); warrant Black-Scholes election in a change of control not modelled")
    L.append("- Liabilities at 9/30 deducted in full from readout cash (conservative; includes leases and payables)")

    L.append("\n## Open flags\n")
    L.append("1. No cited natural-history source for the sham arm; all PoS inputs are a sensitivity grid.")
    L.append("2. Deck alpha / delta claim unreconciled; not used.")
    L.append("3. No public SAP or endpoint hierarchy; analysis method, alpha, sidedness and follow-up rule unconfirmed.")
    L.append("4. No cited commercial inputs; success equity is a grid, not a valuation.")
    L.append("5. Inserm Phase 3 milestone (triggered by meeting the primary endpoint) amount unknown.")
    L.append("6. Option strike distribution and the Dec-2026 grant strike are unknown.")

    with open(os.path.join(HERE, "valuation_tables.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    res = {"label": LABEL, "assumptions": A, "snapshot": snap, "readout_base": str(RD),
           "failure": {f"{k[0]}|{k[1]}": v[0] for k, v in fail.items()},
           "success": {f"{k[0]}|{k[1]}|{k[2]}": v[0] for k, v in succ.items()},
           "ev_today": {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in ev.items()},
           "implied_success_equity_m": {f"{k[0]}|{k[1]}|{k[2]}": v[0] for k, v in implied.items()},
           "breakeven_pos": breakeven}
    with open(os.path.join(HERE, "valuation_results.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)
    with open(os.path.join(HERE, "sanity_checks.txt"), "w") as f:
        f.write("\n".join(log) + "\n" + ("ALL CHECKS PASS" if ok else "SOME CHECKS FAILED") + "\n")
    print("\n".join(log))
    print("ALL CHECKS PASS" if ok else "SOME CHECKS FAILED")


if __name__ == "__main__":
    main()
