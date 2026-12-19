"""AURA CoMpass Stage 6: hostile short-seller pass (quantified pieces).

Reuses Stage 4 (PoS) and Stage 5 (valuation) code. Adds:
  A. PoS under hostile scenario stacks, and the success equity $7.07 then implies
  B. Event-count fragility: critical observed HR and critical event split
  C. Reconciliation attempt for the deck claim "P<0.005, 93% power (delta 20)"
  D. Reverse-engineered commercial bar for the implied success equity
  E. Pre-readout ATM overhang arithmetic
Every hostile weight below is my range, no source.
"""
import json, math, os, sys
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "stage4"))
sys.path.insert(0, os.path.join(HERE, "..", "stage5"))
import stage4_pos as s4          # noqa: E402
import stage5_valuation as s5    # noqa: E402

OUT = {}
log = []


def chk(name, cond, detail):
    log.append(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")
    return cond


# ---------------------------------------------------------------- A. PoS stacks
idx = s4.load_grid()
B = s4.SCEN["base"]
L = s4.SCEN["low"]
stacks = {
    "Base (Stage 4)": {},
    "Design alpha is 0.005 (deck 'Phase 3 trial design P<0.005')": {"alpha": "low"},
    "Slow natural history (low sham weights)": {"ctrl_w": L["ctrl_w"]},
    "Weaker drug (low HR weights)": {"hr_w": L["hr_w"]},
    "Alpha 0.005 + slow natural history": {"alpha": "low", "ctrl_w": L["ctrl_w"]},
    "Alpha 0.005 + slow natural history + weaker drug": {"alpha": "low", "ctrl_w": L["ctrl_w"], "hr_w": L["hr_w"]},
    "Full Stage 4 low case": dict(L),
}
readout = s5.readout_date("base", "base")
f_ps = s5.failure_value(readout, "base", "base")[0]
rows = []
for name, over in stacks.items():
    s = {**B, **over}
    r = {"scenario": name}
    for rule in ("b_to_cutoff", "a_trunc65"):
        p = s4.pos(idx, s, rule)
        eq, need = s5.implied_success_equity(p, f_ps, readout, 0.12, "base", "base")
        r[rule] = {"pos": p, "implied_equity_m": eq, "need_ps_at_readout": need}
    rows.append(r)
OUT["pos_stacks"] = rows
base_b = rows[0]["b_to_cutoff"]["pos"]
chk("base stack reproduces Stage 4 rule (b) 37%", abs(base_b - 0.366) < 0.002, f"{base_b:.3f}")
chk("hostile stacks only lower PoS", all(r["b_to_cutoff"]["pos"] <= base_b + 1e-9 for r in rows), "ok")
chk("implied equity at base reproduces Stage 5 ~$2,592m",
    abs(rows[0]["b_to_cutoff"]["implied_equity_m"] - 2592) < 15, f"{rows[0]['b_to_cutoff']['implied_equity_m']:.0f}")

# ------------------------------------------------------- B. Event fragility
# Observed HR hurdle from log-rank under 1:1 allocation: HR* = exp(-2 z / sqrt(D)).
# Event split: conditional on D events and roughly equal exposure, bel-sar events
# x ~ Bin(D, HR/(1+HR)). Largest x that still gives two-sided exact p < alpha.
frag = []
for D in (20, 24, 30, 34, 40, 48):
    r = {"events": D}
    for a in (0.005, 0.025, 0.05):
        z = stats.norm.ppf(1 - a / 2)
        r[f"hr_star_{a}"] = math.exp(-2 * z / math.sqrt(D))
        xmax = None
        for x in range(0, D + 1):
            p = stats.binomtest(x, D, 0.5).pvalue
            if p < a and x < D / 2:
                xmax = x
        r[f"max_belsar_events_{a}"] = xmax
    frag.append(r)
OUT["fragility"] = frag

# ------------------------------------------- C. Deck power claim reconciliation
# Deck: "Phase 3 trial design P < 0.005 93% power (delta 20)"; "P < 0.05 94% power (delta 30)".
# Read delta as a percentage-point gap in 15-month tumour control (progression-free).
# Test both: binary comparison of proportions, and log-rank via exponential HR
# (HR = ln S_bel / ln S_sham), 43 vs 43 analysed, everyone followed to wk 65, no dropout
# (generous to the company).
n = 43
pairs = []
for (s_sham, s_bel) in [(0.20, 0.40), (0.40, 0.60), (0.50, 0.70), (0.60, 0.80),
                        (0.20, 0.50), (0.50, 0.80), (0.20, 0.80)]:
    d = round(s_bel - s_sham, 2)
    hr = math.log(s_bel) / math.log(s_sham)
    events = n * (1 - s_sham) + n * (1 - s_bel)
    out = {"sham_control": s_sham, "belsar_control": s_bel, "delta_pts": int(round(d * 100)),
           "hr": hr, "events": events}
    for a in (0.005, 0.05):
        z = stats.norm.ppf(1 - a / 2)
        # Schoenfeld, 1:1
        out[f"logrank_power_{a}"] = stats.norm.cdf(math.sqrt(events) / 2 * abs(math.log(hr)) - z)
        # two-proportion z (unpooled for power)
        se = math.sqrt(s_sham * (1 - s_sham) / n + s_bel * (1 - s_bel) / n)
        out[f"binary_power_{a}"] = stats.norm.cdf(abs(d) / se - z)
        # analysed n per arm needed for 93% (log-rank, same event fraction)
        zb = stats.norm.ppf(0.93)
        ev_needed = 4 * (z + zb) ** 2 / math.log(hr) ** 2
        frac = events / (2 * n)
        out[f"n_per_arm_for_93pct_{a}"] = ev_needed / frac / 2
    pairs.append(out)
OUT["deck_power_check"] = pairs
chk("no delta-20 reading reaches 93% at P<0.005 with 43/arm",
    all(p["logrank_power_0.005"] < 0.93 and p["binary_power_0.005"] < 0.93 for p in pairs if p["delta_pts"] == 20),
    "max " + f"{max(max(p['logrank_power_0.005'], p['binary_power_0.005']) for p in pairs if p['delta_pts']==20):.0%}")

# ---------------------------------------------- D. Commercial bar for implied equity
# Implied success equity ($m) -> peak net sales needed at an EV/peak-sales multiple
# (my range, no source), -> treated patients/yr at a net price per course (my range).
# Compared with company's own early-CM pool: ~8,000 US+EU (10-K FY2025) and
# ~11,000/yr (Nov 2026 deck, ClearView/Putnam). Both cited, inconsistent.
cash_at_readout = s5.net_cash_at(readout, s5.A["burn_q"]["base"])[1]
comm = []
for name in ("Base (Stage 4)", "Design alpha is 0.005 (deck 'Phase 3 trial design P<0.005')"):
    eq = next(r for r in rows if r["scenario"] == name)["b_to_cutoff"]["implied_equity_m"]
    asset = eq - cash_at_readout
    for mult in (3, 4, 5):
        peak = asset / mult
        for price_k in (100, 150, 250):
            pts = peak * 1e6 / (price_k * 1e3)
            comm.append({"scenario": name, "implied_equity_m": eq, "asset_value_m": asset,
                         "multiple": mult, "peak_sales_m": peak, "net_price_k": price_k,
                         "patients_per_yr": pts, "share_of_8000": pts / 8000,
                         "share_of_11000": pts / 11000})
OUT["commercial_bar"] = comm
OUT["cash_at_readout_m"] = cash_at_readout

# ------------------------------------------------------- E. ATM overhang
atm = []
for px in (5.0, 7.07, 9.0):
    for usd in (100, 200):
        sh = usd * 1e6 * (1 - 0.03) / px  # proceeds net; shares = gross/px
        sh = usd * 1e6 / px
        atm.append({"price": px, "gross_m": usd, "new_shares_m": sh / 1e6,
                    "pct_of_base": sh / s5.SHARES_BASE})
OUT["atm"] = atm

# -------------------------------------------------------------- write
with open(os.path.join(HERE, "hostile_results.json"), "w") as f:
    json.dump(OUT, f, indent=1, default=float)

md = ["# AURA Stage 6 computed tables", "",
      "Status: sensitivity grid. Hostile weights are my range, no source.", "",
      "## A. PoS under hostile stacks and the success equity $7.07 then implies", "",
      "| Scenario | Rule (b) PoS | Implied success equity (b) | Rule (a) PoS | Implied success equity (a) |",
      "|---|---:|---:|---:|---:|"]
for r in rows:
    b, a = r["b_to_cutoff"], r["a_trunc65"]
    md.append(f"| {r['scenario']} | {b['pos']:.0%} | ${b['implied_equity_m']:,.0f}m | {a['pos']:.0%} | ${a['implied_equity_m']:,.0f}m |")
md += ["", "## B. Event fragility (1:1, log-rank approximation; exact binomial split)", "",
       "| Events | HR hurdle a=0.005 | a=0.025 | a=0.05 | Max bel-sar events to win a=0.005 | a=0.025 | a=0.05 |",
       "|---:|---:|---:|---:|---|---|---|"]
for r in frag:
    md.append(f"| {r['events']} | {r['hr_star_0.005']:.2f} | {r['hr_star_0.025']:.2f} | {r['hr_star_0.05']:.2f} | "
              f"{r['max_belsar_events_0.005']} of {r['events']} | {r['max_belsar_events_0.025']} of {r['events']} | {r['max_belsar_events_0.05']} of {r['events']} |")
md += ["", "## C. Deck claim check: 43 vs 43, all followed to week 65, no dropout", "",
       "| Sham control at wk 65 | Bel-sar control | Delta | HR | Events | Log-rank power P<0.005 | Binary power P<0.005 | Log-rank power P<0.05 | n/arm for 93% at P<0.005 |",
       "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
for p in pairs:
    md.append(f"| {p['sham_control']:.0%} | {p['belsar_control']:.0%} | {p['delta_pts']} | {p['hr']:.2f} | {p['events']:.0f} | "
              f"{p['logrank_power_0.005']:.0%} | {p['binary_power_0.005']:.0%} | {p['logrank_power_0.05']:.0%} | {p['n_per_arm_for_93pct_0.005']:.0f} |")
md += ["", f"## D. Commercial bar (cash at readout, base: ${cash_at_readout:,.0f}m, subtracted)", "",
       "| Scenario | Implied equity | Multiple of peak sales | Peak sales needed | Net price/course | Patients/yr | Share of 8,000 | Share of 11,000 |",
       "|---|---:|---:|---:|---:|---:|---:|---:|"]
for c in comm:
    md.append(f"| {c['scenario'].split(' (')[0]} | ${c['implied_equity_m']:,.0f}m | {c['multiple']}x | ${c['peak_sales_m']:,.0f}m | ${c['net_price_k']}k | {c['patients_per_yr']:,.0f} | {c['share_of_8000']:.0%} | {c['share_of_11000']:.0%} |")
md += ["", "## E. ATM overhang ($200m capacity, unused at 2026-09-30)", "",
       "| Sale price | Gross | New shares | % of 111.4m base |", "|---:|---:|---:|---:|"]
for a in atm:
    md.append(f"| ${a['price']:.2f} | ${a['gross_m']}m | {a['new_shares_m']:.1f}m | {a['pct_of_base']:.0%} |")
with open(os.path.join(HERE, "hostile_tables.md"), "w") as f:
    f.write("\n".join(md) + "\n")
with open(os.path.join(HERE, "sanity_checks.txt"), "w") as f:
    f.write("\n".join(log) + ("\nALL CHECKS PASS\n" if all(l.startswith("[PASS") for l in log) else "\nFAILURES\n"))
print("\n".join(md)); print("\n".join(log))
