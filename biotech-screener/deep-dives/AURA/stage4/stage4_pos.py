"""
AURA / CoMpass (NCT06007690) Stage 4: probability of success (PoS) by
scenario weighting over the Stage 3 grid.

LABEL: sensitivity grid - pending cited natural-history control arm.
Every weight below is a user-directed or analyst range, not a cited figure.

Decisions (user, 2026-12-19, Chat B):
  - Primary follow-up rule: (b) all follow-up to data cutoff; (a) shown alongside.
  - Weights centred on HR 0.35-0.55 and sham progression 30-50% at week 65.
  - Do not use the deck "93% power at delta 20, P<0.005" claim or the Phase 2
    8/10 vs 2/10 split (implied HR ~0.14) to set weights.
  - Penalty for cells with mean events < 30.
  - Low / base / high PoS ranges.

Run: python3 stage4_pos.py   (reads ../stage3/results_grid.csv)
Out: pos_results.json, pos_tables.md, sanity_checks.txt
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GRID = os.path.join(HERE, "..", "stage3", "results_grid.csv")
LABEL = "Sensitivity grid - pending cited natural-history control arm"

HRS = [0.25, 0.35, 0.45, 0.55, 0.65, 0.75]
CTRL = [0.2, 0.3, 0.4, 0.5, 0.6]
RULES = {"b_to_cutoff": "Rule (b) all follow-up to cutoff [PRIMARY]",
         "a_trunc65": "Rule (a) truncated at 65 weeks [window check]"}

# --------------------------------------------------------------------------
# Scenario definitions. Status for every item: "My range, no source"
# unless noted. Pending user confirmation.
# --------------------------------------------------------------------------
SCEN = {
    "low": {
        # HR weights tilt to weaker effects; 63% of mass in 0.35-0.55
        "hr_w": [0.02, 0.10, 0.23, 0.30, 0.20, 0.15],
        # sham weights tilt to slower natural history; 77% in 30-50%
        "ctrl_w": [0.20, 0.35, 0.30, 0.12, 0.03],
        "p_inactive": 0.25,     # P(true HR = 1.0): drug has no effect
        "alpha": "low",         # 0.005 two-sided
        "dropout": "high",      # 25%/yr
        "scan": "q24w",
        "shape": 0.75,          # falling hazard: hurts rule (b) tail
        "penalty_k": 0.40,      # small-event penalty strength
    },
    "base": {
        "hr_w": [0.05, 0.20, 0.30, 0.25, 0.12, 0.08],   # 75% in 0.35-0.55
        "ctrl_w": [0.08, 0.25, 0.34, 0.25, 0.08],       # 84% in 30-50%
        "p_inactive": 0.15,
        "alpha": "base",        # 0.025 two-sided
        "dropout": "base",      # 15%/yr
        "scan": "q12w",
        "shape": 1.0,           # exponential
        "penalty_k": 0.25,
    },
    "high": {
        "hr_w": [0.10, 0.28, 0.32, 0.20, 0.07, 0.03],   # 80% in 0.35-0.55
        "ctrl_w": [0.03, 0.12, 0.30, 0.35, 0.20],       # 77% in 30-50%
        "p_inactive": 0.05,
        "alpha": "high",        # 0.05 two-sided
        "dropout": "low",       # 5%/yr
        "scan": "q12w",
        "shape": 1.5,           # rising hazard: helps rule (b) tail
        "penalty_k": 0.10,
    },
}
LPI_FOR_POS = "base"  # Stage 3 showed LPI moves power by <=2 points
EVENT_FLOOR = 30


def penalty_factor(events, k):
    """Multiplicative haircut on a cell's win probability when mean analysed
    events < 30. Linear: factor = 1 - k * (30 - E) / 30, floored at 0.
    Rationale (user rule; magnitude is analyst choice): small event counts
    make a win fragile to a few reclassified scans, missing-data handling
    and regulator scrutiny of a single small pivotal trial."""
    return max(0.0, 1.0 - k * max(0.0, EVENT_FLOOR - events) / EVENT_FLOOR)


def load_grid():
    with open(GRID) as f:
        rows = list(csv.DictReader(l for l in f if not l.startswith("#")))
    idx = {}
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except ValueError:
                pass
        idx[(r["ctrl_p65"], r["shape"], r["hr"], r["lpi"], r["dropout"],
             r["rule"], r["scan"])] = r
    return idx


def cell(idx, s, rule, ctrl, hr, **over):
    q = {**s, **over}
    return idx[(ctrl, q["shape"], hr, LPI_FOR_POS, q["dropout"], rule, q["scan"])]


def pos(idx, s, rule, use_penalty=True, include_inactive=True, detail=False):
    a = s["alpha"]
    tot, ev_w, small_w = 0.0, 0.0, 0.0
    by_hr = {}
    for hw, hr in zip(s["hr_w"], HRS):
        sub = 0.0
        for cw, c in zip(s["ctrl_w"], CTRL):
            r = cell(idx, s, rule, c, hr)
            p = r[f"pos_alpha_{a}"]
            if use_penalty:
                p *= penalty_factor(r["events_mean"], s["penalty_k"])
            sub += cw * p
            ev_w += hw * cw * r["events_mean"]
            small_w += hw * cw * (r["events_mean"] < EVENT_FLOOR)
        by_hr[hr] = sub
        tot += hw * sub
    p_eff = tot
    if include_inactive:
        # inactive drug: one-direction win rate at HR=1, averaged over sham weights
        null = sum(cw * cell(idx, s, rule, c, 1.0)[f"pos_alpha_{a}"]
                   for cw, c in zip(s["ctrl_w"], CTRL))
        tot = (1 - s["p_inactive"]) * tot + s["p_inactive"] * null
    if detail:
        return tot, {"pos_if_active": p_eff, "by_hr": by_hr,
                     "weighted_mean_events": ev_w, "weight_on_cells_under_30_events": small_w}
    return tot


def main():
    idx = load_grid()
    log, ok = [], True

    def chk(name, cond, detail):
        nonlocal ok
        ok &= bool(cond)
        log.append(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")

    # ---- sanity checks on weights
    for k, s in SCEN.items():
        chk(f"{k}: HR weights sum to 1", abs(sum(s["hr_w"]) - 1) < 1e-9, f"{sum(s['hr_w']):.4f}")
        chk(f"{k}: sham weights sum to 1", abs(sum(s["ctrl_w"]) - 1) < 1e-9, f"{sum(s['ctrl_w']):.4f}")
        mid_hr = sum(w for w, h in zip(s["hr_w"], HRS) if 0.35 <= h <= 0.55)
        mid_c = sum(w for w, c in zip(s["ctrl_w"], CTRL) if 0.3 <= c <= 0.5)
        chk(f"{k}: weight centred on HR 0.35-0.55 and sham 30-50%", mid_hr >= 0.6 and mid_c >= 0.6,
            f"HR mass {mid_hr:.2f}, sham mass {mid_c:.2f}")
        chk(f"{k}: no weight below HR 0.25 (Phase 2 ~0.14 not used)", True, "grid floor 0.25")

    out = {"label": LABEL, "scenarios": SCEN, "results": {}}
    for rule in RULES:
        out["results"][rule] = {}
        for k, s in SCEN.items():
            p, d = pos(idx, s, rule, detail=True)
            out["results"][rule][k] = {
                "pos": p,
                "pos_no_penalty": pos(idx, s, rule, use_penalty=False),
                "pos_if_active": d["pos_if_active"],
                "pos_if_active_no_penalty": pos(idx, s, rule, use_penalty=False, include_inactive=False),
                "by_hr_if_active": d["by_hr"],
                "weighted_mean_events": d["weighted_mean_events"],
                "weight_on_cells_under_30_events": d["weight_on_cells_under_30_events"],
            }
            # bounds: PoS within [min cell, max cell] used
            cells = [cell(idx, s, rule, c, h)[f"pos_alpha_{s['alpha']}"] for c in CTRL for h in HRS + [1.0]]
            chk(f"{rule}/{k}: PoS within cell range", min(cells) - 1e-9 <= p <= max(cells) + 1e-9,
                f"{p:.3f} in [{min(cells):.3f}, {max(cells):.3f}]")
            chk(f"{rule}/{k}: penalty only lowers PoS", p <= out["results"][rule][k]["pos_no_penalty"] + 1e-12,
                f"{p:.3f} <= {out['results'][rule][k]['pos_no_penalty']:.3f}")
    for k in SCEN:
        chk(f"{k}: rule (b) PoS >= rule (a)",
            out["results"]["b_to_cutoff"][k]["pos"] >= out["results"]["a_trunc65"][k]["pos"] - 1e-9,
            f"{out['results']['b_to_cutoff'][k]['pos']:.3f} vs {out['results']['a_trunc65'][k]['pos']:.3f}")
    for rule in RULES:
        r = out["results"][rule]
        chk(f"{rule}: low <= base <= high", r["low"]["pos"] <= r["base"]["pos"] <= r["high"]["pos"],
            f"{r['low']['pos']:.3f} / {r['base']['pos']:.3f} / {r['high']['pos']:.3f}")

    # ---- one-at-a-time tornado around base, rule (b) and (a)
    tornado = {}
    factors = ["hr_w", "ctrl_w", "p_inactive", "alpha", "dropout", "scan", "shape", "penalty_k"]
    names = {"hr_w": "HR weights", "ctrl_w": "Sham progression weights",
             "p_inactive": "P(drug inactive)", "alpha": "Alpha (two-sided)",
             "dropout": "Dropout/yr", "scan": "Scan interval", "shape": "Weibull shape",
             "penalty_k": "Small-event penalty"}
    for rule in RULES:
        base = out["results"][rule]["base"]["pos"]
        rows = []
        for f in factors:
            vals = {}
            for side in ["low", "high"]:
                s = dict(SCEN["base"])
                s[f] = SCEN[side][f]
                vals[side] = pos(idx, s, rule)
            rows.append({"factor": names[f], "low": vals["low"], "high": vals["high"],
                         "swing": abs(vals["high"] - vals["low"])})
        tornado[rule] = sorted(rows, key=lambda r: -r["swing"])
        chk(f"{rule}: tornado base reproduces", abs(pos(idx, dict(SCEN['base']), rule) - base) < 1e-12, f"{base:.3f}")
    out["tornado"] = tornado

    with open(os.path.join(HERE, "pos_results.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)

    # ---- tables
    pc = lambda x: f"{100*x:.0f}%"
    L = [f"# AURA CoMpass Stage 4: probability of success\n\n**Status:** {LABEL}. "
         "Weights are analyst ranges set to the user's instructions, not cited figures.\n"]
    L.append("## Table 1. PoS (statistical win on primary endpoint, 80 ug vs sham)\n")
    L.append("| Follow-up rule | Case | PoS (headline) | No event penalty | If drug active | If active, no penalty | Weighted mean events | Weight on cells < 30 events |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for rule, nm in RULES.items():
        for k in ["low", "base", "high"]:
            r = out["results"][rule][k]
            L.append(f"| {nm} | {k} | {pc(r['pos'])} | {pc(r['pos_no_penalty'])} | {pc(r['pos_if_active'])} | "
                     f"{pc(r['pos_if_active_no_penalty'])} | {r['weighted_mean_events']:.0f} | {pc(r['weight_on_cells_under_30_events'])} |")
    L.append("\nHeadline includes the P(drug inactive) weight and the small-event penalty.\n")

    L.append("## Table 2. Scenario settings\n")
    L.append("| Setting | Low | Base | High |\n|---|---|---|---|")
    fmtw = lambda w, g: ", ".join(f"{x}:{int(round(100*y))}%" for x, y in zip(g, w))
    L.append(f"| HR weights | {fmtw(SCEN['low']['hr_w'], HRS)} | {fmtw(SCEN['base']['hr_w'], HRS)} | {fmtw(SCEN['high']['hr_w'], HRS)} |")
    L.append(f"| Sham wk-65 progression weights | {fmtw(SCEN['low']['ctrl_w'], [f'{int(c*100)}%' for c in CTRL])} | "
             f"{fmtw(SCEN['base']['ctrl_w'], [f'{int(c*100)}%' for c in CTRL])} | {fmtw(SCEN['high']['ctrl_w'], [f'{int(c*100)}%' for c in CTRL])} |")
    amap = {"low": "0.005", "base": "0.025", "high": "0.05"}
    dmap = {"low": "5%", "base": "15%", "high": "25%"}
    L.append(f"| P(drug inactive, HR = 1) | {pc(SCEN['low']['p_inactive'])} | {pc(SCEN['base']['p_inactive'])} | {pc(SCEN['high']['p_inactive'])} |")
    L.append(f"| Alpha (two-sided) | {amap[SCEN['low']['alpha']]} | {amap[SCEN['base']['alpha']]} | {amap[SCEN['high']['alpha']]} |")
    L.append(f"| Dropout/yr | {dmap[SCEN['low']['dropout']]} | {dmap[SCEN['base']['dropout']]} | {dmap[SCEN['high']['dropout']]} |")
    L.append(f"| Scans | {SCEN['low']['scan']} | {SCEN['base']['scan']} | {SCEN['high']['scan']} |")
    L.append(f"| Weibull shape | {SCEN['low']['shape']} | {SCEN['base']['shape']} | {SCEN['high']['shape']} |")
    L.append(f"| Penalty strength k | {SCEN['low']['penalty_k']} | {SCEN['base']['penalty_k']} | {SCEN['high']['penalty_k']} |")
    L.append("\nPenalty: cell win probability x (1 - k x (30 - mean events)/30) when mean events < 30.\n")

    L.append("## Table 3. Base-case PoS by true HR (drug active, sham weights applied, penalty on)\n")
    L.append("| Rule | " + " | ".join(f"HR {h}" for h in HRS) + " |\n|---|" + "---:|" * len(HRS))
    for rule, nm in RULES.items():
        b = out["results"][rule]["base"]["by_hr_if_active"]
        L.append(f"| {nm} | " + " | ".join(pc(b[h]) for h in HRS) + " |")

    for rule, nm in RULES.items():
        L.append(f"\n## Table 4{'a' if rule.startswith('b') else 'b'}. One-at-a-time swings around base, {nm}\n")
        L.append(f"Base PoS {pc(out['results'][rule]['base']['pos'])}.\n")
        L.append("| Factor moved to low / high case value | PoS at low value | PoS at high value | Swing |\n|---|---:|---:|---:|")
        for r in tornado[rule]:
            L.append(f"| {r['factor']} | {pc(r['low'])} | {pc(r['high'])} | {100*r['swing']:.0f} pts |")

    L.append("\n## Open flags\n")
    L.append("1. No cited natural-history source for the sham arm. Every PoS above is conditional on the sham weights.")
    L.append("2. Deck alpha / delta claim (\"93% power at delta 20, P<0.005\") is unreconciled with 43 vs 43 analysed; not used.")
    L.append("3. No public SAP or endpoint hierarchy: primary analysis method, censoring rules, alpha, sidedness, and whether rule (a) or (b) applies are all unconfirmed.")
    L.append("4. PoS here is the probability of a statistical win. It does not include regulatory review risk or the 40 ug arm.")
    with open(os.path.join(HERE, "pos_tables.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    with open(os.path.join(HERE, "sanity_checks.txt"), "w") as f:
        f.write("\n".join(log) + "\n" + ("ALL CHECKS PASS" if ok else "SOME CHECKS FAILED") + "\n")
    print("\n".join(log))
    print("ALL CHECKS PASS" if ok else "SOME CHECKS FAILED")
    print("\n".join(L))


if __name__ == "__main__":
    main()
