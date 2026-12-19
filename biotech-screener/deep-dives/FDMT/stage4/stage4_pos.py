"""
FDMT / 4FRONT-1 Stage 4: probability of success (Low / Base / High).

PoS = sum over Stage 3 grid cells of P(win | cell) x weight(cell). Every weight is an
UNSOURCED analyst range (sensitivity grid - pending cited source): there is no numeric
PRISM BCVA comparison in the filings and no peer-reviewed control-arm source in session.

Run: python3 -I stage4/stage4_pos.py   (needs stage3/results_grid.csv)
"""
import csv
import itertools
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GRID = os.path.join(HERE, "..", "stage3", "results_grid.csv")
LABEL = "sensitivity grid - pending cited source"

DELTAS = [1.0, 0.0, -1.0, -2.0, -3.0, -4.0, -4.5, -5.0, -6.0, -8.0]
W_DELTA = {  # true BCVA difference, 4D-150 minus aflibercept (letters); -8 = clear failure / safety-driven loss
    "low":  [3, 10, 14, 16, 15, 13, 8, 7, 6, 8],
    "base": [8, 20, 22, 18, 12, 8, 4, 3, 2, 3],
    "high": [15, 30, 25, 14, 7, 4, 2, 1, 1, 1],
}
W_SD = {"low": {15.0: .5, 13.0: .4, 11.0: .1}, "base": {15.0: .25, 13.0: .5, 11.0: .25}, "high": {15.0: .1, 13.0: .4, 11.0: .5}}
W_SHAPE = {"low": {"mixture": 1.0}, "base": {"mixture": .5, "normal": .5}, "high": {"normal": 1.0}}
DROP = {"low": 0.15, "base": 0.10, "high": 0.05}
ALPHA = {"low": 0.005, "base": 0.05, "high": 0.05}
CLEAN = {"low": 0.75, "base": 0.85, "high": 0.95}  # P(label-supportive burden cut, no safety issue | NI win); unsourced
CASES = ("low", "base", "high")
for k in CASES:
    assert sum(W_DELTA[k]) == 100 and abs(sum(W_SD[k].values()) - 1) < 1e-9 and abs(sum(W_SHAPE[k].values()) - 1) < 1e-9

with open(GRID) as f:
    G = {(float(r["delta"]), float(r["sd"]), float(r["dropout"]), r["shape"], float(r["alpha_two_sided"]), float(r["margin"])): float(r["p_win"])
         for r in csv.DictReader(f)}


def pos(margin, delta_w, sd_w, shape_w, drop, alpha):
    tot = 0.0
    for (d, wd), (sd, ws), (sh, wsh) in itertools.product(zip(DELTAS, delta_w), sd_w.items(), shape_w.items()):
        tot += wd / 100 * ws * wsh * G[(d, sd, drop, sh, alpha, margin)]
    return tot


def case(k, margin, **over):
    p = dict(delta_w=W_DELTA[k], sd_w=W_SD[k], shape_w=W_SHAPE[k], drop=DROP[k], alpha=ALPHA[k])
    p.update(over)
    return pos(margin, **p)


def main():
    res = {"label": LABEL, "margins": {}, "settings": {"W_DELTA": W_DELTA, "W_SD": {k: {str(a): b for a, b in v.items()} for k, v in W_SD.items()},
                                                      "W_SHAPE": W_SHAPE, "DROP": DROP, "ALPHA": ALPHA, "CLEAN": CLEAN}}
    out, ok = [], True

    def chk(n, c, d):
        nonlocal ok
        ok &= bool(c)
        out.append(f"[{'PASS' if c else 'FAIL'}] {n}: {d}")

    for m in (4.5, 4.0):
        r = {k: case(k, m) for k in CASES}
        r_alpha = {str(a): case("base", m, alpha=a) for a in (0.05, 0.025, 0.005)}
        by_delta = {str(d): pos(m, [100 if x == d else 0 for x in DELTAS], W_SD["base"], W_SHAPE["base"], DROP["base"], ALPHA["base"]) for d in DELTAS}
        swings = []
        for name, key, lo, hi in (("True-difference weights", "delta_w", W_DELTA["low"], W_DELTA["high"]),
                                  ("Alpha (two-sided)", "alpha", ALPHA["low"], ALPHA["high"]),
                                  ("SD weights", "sd_w", W_SD["low"], W_SD["high"]),
                                  ("Shape", "shape_w", W_SHAPE["low"], W_SHAPE["high"]),
                                  ("Dropout", "drop", DROP["low"], DROP["high"])):
            a, b = case("base", m, **{key: lo}), case("base", m, **{key: hi})
            swings.append({"factor": name, "low": a, "high": b, "swing": abs(b - a)})
        swings.sort(key=lambda s: -s["swing"])
        res["margins"][str(m)] = {"pos_ni": r, "pos_ni_and_clean": {k: r[k] * CLEAN[k] for k in CASES},
                                  "base_by_alpha": r_alpha, "base_by_true_diff": by_delta, "swings": swings}
        chk(f"Low <= Base <= High at margin {m}", r["low"] <= r["base"] <= r["high"], f"{r['low']:.3f} / {r['base']:.3f} / {r['high']:.3f}")
        chk(f"Base PoS falls as alpha tightens at margin {m}", r_alpha["0.05"] >= r_alpha["0.025"] >= r_alpha["0.005"],
            " / ".join(f"{a}: {v:.3f}" for a, v in r_alpha.items()))
        chk(f"PoS by true difference is monotone at margin {m}", all(by_delta[str(x)] >= by_delta[str(y)] - 1e-9 for x, y in zip(DELTAS, DELTAS[1:])), "ok")
    chk("Wider FDA margin gives higher PoS than 4.0", all(res["margins"]["4.5"]["pos_ni"][k] >= res["margins"]["4.0"]["pos_ni"][k] for k in CASES), "all cases")
    pt = pos(4.5, [0, 0, 0, 0, 0, 0, 100, 0, 0, 0], W_SD["base"], {"normal": 1.0}, 0.10, 0.05)
    chk("Point mass at true diff = -margin gives about one-sided alpha (with ceiling)", pt < 0.04, f"{pt:.4f}")
    out.append(f"Overall: {'ALL PASS' if ok else 'FAILURES PRESENT'}")
    open(os.path.join(HERE, "sanity_checks.txt"), "w").write("\n".join(out) + "\n")
    json.dump(res, open(os.path.join(HERE, "pos_results.json"), "w"), indent=1)

    pc = lambda x: f"{100 * x:.0f}%"
    L = ["# FDMT 4FRONT-1 Stage 4: probability of success", "",
         f"**Status:** {LABEL}. Weights are analyst ranges, not cited figures. The FDA margin (4.5 letters) is primary because 4FRONT-1 is a North American trial; 4.0 is the EMA/PMDA margin.", "",
         "## Table 1. PoS", "",
         "| Margin | Case | P(NI win) | P(NI win and clean label) |", "|---|---|---:|---:|"]
    for m in ("4.5", "4.0"):
        for k in CASES:
            r = res["margins"][m]
            L.append(f"| {m} | {k} | {pc(r['pos_ni'][k])} | {pc(r['pos_ni_and_clean'][k])} |")
    L += ["", "'Clean label' multiplies by P(burden reduction supports the label and no safety finding | NI win): 75% / 85% / 95%, unsourced.", "",
          "## Table 2. Settings", "", "| Setting | Low | Base | High |", "|---|---|---|---|",
          "| True diff weights (+1, 0, -1, -2, -3, -4, -4.5, -5, -6, -8) | " + " | ".join(", ".join(map(str, W_DELTA[k])) for k in CASES) + " |",
          "| SD weights (11 / 13 / 15) | " + " | ".join(f"{W_SD[k][11.0]:.0%} / {W_SD[k][13.0]:.0%} / {W_SD[k][15.0]:.0%}" for k in CASES) + " |",
          "| Shape | " + " | ".join(", ".join(f"{s} {w:.0%}" for s, w in W_SHAPE[k].items()) for k in CASES) + " |",
          "| Dropout by wk 52 | " + " | ".join(f"{DROP[k]:.0%}" for k in CASES) + " |",
          "| Alpha (two-sided) | " + " | ".join(str(ALPHA[k]) for k in CASES) + " |", "",
          "Mean true difference implied by the weights: " + ", ".join(f"{k} {sum(d*w for d, w in zip(DELTAS, W_DELTA[k]))/100:+.2f} letters" for k in CASES) + ".", "",
          "## Table 3. Base PoS by alpha (all else base)", "", "| Margin | 0.05 | 0.025 | 0.005 |", "|---|---:|---:|---:|"]
    for m in ("4.5", "4.0"):
        a = res["margins"][m]["base_by_alpha"]
        L.append(f"| {m} | {pc(a['0.05'])} | {pc(a['0.025'])} | {pc(a['0.005'])} |")
    L += ["", "## Table 4. Base-case P(win) by true difference", "", "| Margin | " + " | ".join(f"{d:+.1f}" for d in DELTAS) + " |", "|---|" + "---:|" * len(DELTAS)]
    for m in ("4.5", "4.0"):
        L.append(f"| {m} | " + " | ".join(pc(res['margins'][m]['base_by_true_diff'][str(d)]) for d in DELTAS) + " |")
    L += ["", "## Table 5. One-at-a-time swings around base (margin 4.5)", "",
          f"Base PoS {pc(res['margins']['4.5']['pos_ni']['base'])}.", "", "| Factor | PoS at low value | PoS at high value | Swing |", "|---|---:|---:|---:|"]
    for s in res["margins"]["4.5"]["swings"]:
        L.append(f"| {s['factor']} | {pc(s['low'])} | {pc(s['high'])} | {100*s['swing']:.0f} pts |")
    L += ["", "The true-difference prior dominates. Nothing in the session pins it: PRISM reports BCVA 'maintenance' with no number, and the comparator in PRISM is projected, not randomized.", "",
          "Sanity checks: sanity_checks.txt."]
    open(os.path.join(HERE, "pos_tables.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(out))
    for m in ("4.5", "4.0"):
        print(m, {k: round(v, 3) for k, v in res["margins"][m]["pos_ni"].items()}, res["margins"][m]["base_by_alpha"])


if __name__ == "__main__":
    main()
