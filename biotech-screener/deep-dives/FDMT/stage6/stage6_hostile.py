"""
FDMT Stage 6: numbers for the hostile short-seller pass. Reuses the Stage 4 and Stage 5 code.
Every result inherits the Stage 3-5 label: sensitivity grid - pending cited source.
Run: python3 -I stage6/stage6_hostile.py
"""
import datetime as dt
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True  # importing stage4/stage5 modules must not leave __pycache__ behind
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S4 = load("s4", "stage4/stage4_pos.py")
S5 = load("s5", "stage5/stage5_valuation.py")
RD = S5.A["readout"]["base"]
R = 0.12
CLEAN_H = 0.75
out, ok = [], True


def chk(n, c, d):
    global ok
    ok &= bool(c)
    out.append(f"[{'PASS' if c else 'FAIL'}] {n}: {d}")


def m(x):
    return f"${x:,.0f}m" if x < 1000 else f"${x/1000:,.1f}B"


res = {}
# 1. Hostile PoS stacks (margin 4.5 unless stated), valued on NI x clean
stacks = [
    ("Base (Stage 4)", dict(), 4.5, S4.CLEAN["base"]),
    ("Alpha 0.005", dict(alpha=0.005), 4.5, S4.CLEAN["base"]),
    ("Alpha 0.025", dict(alpha=0.025), 4.5, S4.CLEAN["base"]),
    ("Low true-difference weights (mean -3.1 letters)", dict(delta_w=S4.W_DELTA["low"]), 4.5, S4.CLEAN["base"]),
    ("SD high + mixture tail + 15% dropout", dict(sd_w=S4.W_SD["low"], shape_w=S4.W_SHAPE["low"], drop=0.15), 4.5, S4.CLEAN["base"]),
    ("EMA/PMDA 4.0 margin as the binding bar", dict(), 4.0, S4.CLEAN["base"]),
    ("Low true difference + alpha 0.025", dict(delta_w=S4.W_DELTA["low"], alpha=0.025), 4.5, S4.CLEAN["base"]),
    ("Low true difference + alpha 0.005 + clean 75%", dict(delta_w=S4.W_DELTA["low"], alpha=0.005), 4.5, CLEAN_H),
    ("Full Stage 4 low case", None, 4.5, S4.CLEAN["low"]),
]
rows = []
for name, over, mg, clean in stacks:
    p_ni = S4.case("low", mg) if over is None else S4.case("base", mg, **over)
    p = p_ni * clean
    rows.append({"scenario": name, "pos_ni": p_ni, "pos_used": p, "implied_E": S5.implied_e(p, RD, R),
                 "ev_at_1500": S5.ev(p, 1500, RD, R), "ev_at_2500": S5.ev(p, 2500, RD, R)})
res["pos_stacks"] = rows
chk("Every hostile stack has PoS <= base", all(r["pos_used"] <= rows[0]["pos_used"] + 1e-9 for r in rows), "ok")

# 2. Runway and Hercules
liq = S5.LIQ
burns = {"Q3 2026 OCF $56.7m": 56.711, "2026 mean $64.9m": 64.945, "Stress $75m": 75.0, "Q3 GAAP opex $85.4m, no add-backs (upper bound)": 85.363}
rw = {}
for k, b in burns.items():
    months_cash = liq / (b / 3)
    zero = S5.BAL_DATE + dt.timedelta(days=months_cash * 30.4375)
    rw[k] = {"months": months_cash, "cash_zero": str(zero), "cash_at_readout": S5.cash_at(RD, b),
             "months_after_readout": months_cash - S5.months(RD)}
res["runway"] = rw
# minimum cash if Tranche 1B is drawn (advances $50m > $25m trigger): Qualified Cash >= 50% of Secured Obligations from 2028-01-01
oblig = 50.0 * (1 + 0.037)  # principal + end-of-term charge (approx. secured obligations)
res["hercules_if_1b_drawn"] = {"secured_obligations_m": oblig, "min_cash_m": 0.5 * oblig, "mcap_waiver_m": 7 * oblig,
                               "waiver_price_per_share": 7 * oblig * 1e6 / (S5.S0 - 2046232)}
res["hercules_now"] = {"drawn_m": 20.0, "covenant": "none (below $25m trigger)", "amortization_from": "2028-12-01",
                       "monthly_principal_m_if_amortizing_30m_to_2031_06": 20.0 / 30}
chk("Hercules min cash is small vs liquidity", res["hercules_if_1b_drawn"]["min_cash_m"] < 0.1 * liq, f"{res['hercules_if_1b_drawn']['min_cash_m']:.1f}m")

# 3. ATM dilution at various prices ($300m capacity)
fd_now = S5.S0
atm = []
for px in (4.0, 6.0, 8.0, 9.96, 12.0):
    sh = 300e6 * 1.0 / px
    atm.append({"price": px, "new_shares_m": sh / 1e6, "pct_of_fd": sh / (fd_now + sh)})
res["atm_300m"] = atm

# 4. Otsuka: territory carve-out and termination
otsuka = []
for apac_share in (0.10, 0.15, 0.20):
    for royalty in (0.12, 0.20):
        for margin_owned in (0.60, 0.80):  # contribution margin FDMT would earn if it owned the territory (unsourced)
            give_up = apac_share * (margin_owned - royalty) / 1.0
            otsuka.append({"apac_share": apac_share, "royalty": royalty, "owned_margin": margin_owned,
                           "share_of_global_value_given_up": give_up})
res["otsuka_carveout"] = otsuka
res["otsuka_received_m"] = {"upfront": 85.0, "cost_share_9m_2026_revenue": 10.704, "milestones_max": 335.5}

# 5. Competition haircuts on success value
comp = []
for e in (2500, 2000, 1500, 1000, 750):
    for lab, p in (("base NI x clean", rows[0]["pos_used"]), ("low-diff stack", rows[3]["pos_used"])):
        comp.append({"E": e, "pos_case": lab, "pos": p, "ev": S5.ev(p, e, RD, R), "vs_price": S5.ev(p, e, RD, R) / S5.PRICE - 1})
res["competition_grid"] = comp

# 6. Downside: failure + post-failure cash burn before strategic action
fail = {}
for mk in ("low", "base", "high"):
    for bk in ("low", "base", "high"):
        fail[f"{bk}_burn_{mk}_mult"] = S5.failure_value(RD, bk, mk)
res["failure_ps"] = fail
chk("Failure value < $2 in every case", max(fail.values()) < 2.0, f"max ${max(fail.values()):.2f}")

out.append(f"Overall: {'ALL PASS' if ok else 'FAILURES PRESENT'}")
open(os.path.join(HERE, "sanity_checks.txt"), "w").write("\n".join(out) + "\n")
json.dump(res, open(os.path.join(HERE, "hostile_results.json"), "w"), indent=1, default=str)

usd = lambda x: f"${x:,.2f}"
L = ["# FDMT Stage 6: hostile pass tables", "", "**Status:** sensitivity grid - pending cited source. Produced by stage6_hostile.py.", "",
     "## H1. Hostile PoS stacks (valued on P(NI win) x P(clean label))", "",
     "| Scenario | P(NI win) | PoS used | Success equity $9.96 implies | EV at $1.5B | EV at $2.5B |", "|---|---:|---:|---:|---:|---:|"]
for r in rows:
    L.append(f"| {r['scenario']} | {100*r['pos_ni']:.0f}% | {100*r['pos_used']:.0f}% | {m(r['implied_E'])} | {usd(r['ev_at_1500'])} | {usd(r['ev_at_2500'])} |")
L += ["", "## H2. Runway on $375.0m (no ATM, no new Hercules draws)", "", "| Burn/qtr | Months from 2026-09-30 | Cash runs out | Cash at readout (2027-06-15) | Months left after readout |", "|---|---:|---|---:|---:|"]
for k, v in rw.items():
    L.append(f"| {k} | {v['months']:.1f} | {v['cash_zero']} | ${v['cash_at_readout']:.0f}m | {v['months_after_readout']:.1f} |")
h = res["hercules_if_1b_drawn"]
L += ["", "## H3. Hercules", "",
      "- Today: $20.0m drawn, below the $25m trigger, so no minimum cash covenant applies. Interest only to 2028-12-01; about $0.67m a month of principal after that if no milestone is met.",
      f"- If Tranche 1B ($30m) is drawn: from 2028-01-01, Qualified Cash >= 50% of about ${h['secured_obligations_m']:.0f}m = ${h['min_cash_m']:.0f}m, "
      f"waived on any day market cap >= ${h['mcap_waiver_m']:.0f}m (about ${h['waiver_price_per_share']:.2f} a share on 72.4m shares).", "",
      "## H4. $300m ATM dilution by sale price", "", "| Sale price | New shares | % of post-sale shares |", "|---:|---:|---:|"]
for a in atm:
    L.append(f"| ${a['price']:.2f} | {a['new_shares_m']:.1f}m | {100*a['pct_of_fd']:.0f}% |")
L += ["", "## H5. Otsuka carve-out: share of global 4D-150 value given up (unsourced inputs)", "",
      "Value given up = APAC share of global sales x (margin 4DMT would earn owning APAC - royalty received). Upfront ($85m) and milestones ($335.5m max) not netted here.", "",
      "| APAC share of global sales | Royalty | Owned margin | Value given up |", "|---:|---:|---:|---:|"]
for o in otsuka:
    L.append(f"| {100*o['apac_share']:.0f}% | {100*o['royalty']:.0f}% | {100*o['owned_margin']:.0f}% | {100*o['share_of_global_value_given_up']:.1f}% |")
L += ["", "## H6. Competition: EV per share as the success value shrinks", "", "| Success equity | PoS case | PoS | EV | vs $9.96 |", "|---:|---|---:|---:|---:|"]
for c in comp:
    L.append(f"| {m(c['E'])} | {c['pos_case']} | {100*c['pos']:.0f}% | {usd(c['ev'])} | {100*c['vs_price']:+.0f}% |")
L += ["", "## H7. Failure value per share", "", "| Case | Value |", "|---|---:|"] + [f"| {k} | {usd(v)} |" for k, v in fail.items()]
open(os.path.join(HERE, "hostile_tables.md"), "w").write("\n".join(L) + "\n")
print("\n".join(out))
print(open(os.path.join(HERE, "hostile_tables.md")).read())
