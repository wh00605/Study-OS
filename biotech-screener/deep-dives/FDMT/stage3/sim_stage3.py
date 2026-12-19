"""
FDMT / 4FRONT-1 (NCT06864988) Stage 3 trial simulation.

Two-arm 1:1 noninferiority trial, 4D-150 vs aflibercept 2 mg Q8W, primary endpoint mean
change in BCVA (ETDRS letters) at week 52. NI is declared when the lower bound of the
two-sided (1 - alpha) CI for (4D-150 minus aflibercept) lies above -margin.

Cited: N = 523 randomized, 1:1, margins 4.5 (FDA) and 4.0 (EMA/PMDA), BCVA entry range 25-78.
Not cited (sensitivity grid - pending cited source): true difference, SD of change, control
mean change, dropout, alpha, distribution shape. Analysis = Welch CI on week-52 completers,
a stand-in for MMRM under missing-at-random dropout.

Run:  python3 -I stage3/sim_stage3.py [--nsim 4000] [--seed 20261219]
Outputs (this folder): results_grid.csv, sanity_checks.txt, summary.md
"""
import argparse
import csv
import itertools
import json
import os
import time

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "..", "inputs.json")
GRID_LABEL = "sensitivity grid - pending cited source"

with open(INPUTS) as f:
    RAW = json.load(f)
BY = {d["name"]: d for d in RAW["inputs"]}
N = BY["n_randomized"]["value"]
MARGINS = [BY["ni_margin"]["value"]["fda"], BY["ni_margin"]["value"]["ema_pmda"]]
ALPHAS = BY["alpha"]["value"]["grid_two_sided"]
DELTAS = BY["true_difference_grid"]["value"]
SDS = BY["bcva_sd_change"]["value"]["grid"]
DROPS = sorted(set(BY["dropout_by_week52"]["value"].values()))
CTRL = BY["control_mean_change_wk52"]["value"]["base"]
SHAPES = ["normal", "mixture"]  # mixture: 10% of 4D-150 patients lose 10 letters more, mean preserved
MIX_P, MIX_L = 0.10, 10.0
assert N == 523 and MARGINS == [4.5, 4.0]


def simulate(delta, sd, drop, shape, nsim, rng, ctrl=CTRL, n=N, ceiling=True):
    """Return (diff, se, df) arrays of length nsim from completers."""
    n_t = n // 2 + n % 2
    n_c = n // 2
    base_t = rng.uniform(25, 78, (nsim, n_t))
    base_c = rng.uniform(25, 78, (nsim, n_c))
    ch_c = ctrl + sd * rng.standard_normal((nsim, n_c))
    ch_t = ctrl + delta + sd * rng.standard_normal((nsim, n_t))
    if shape == "mixture":
        hit = rng.random((nsim, n_t)) < MIX_P
        ch_t = ch_t + np.where(hit, -MIX_L, MIX_L * MIX_P / (1 - MIX_P))
    # 0-100 letter scale: ceiling/floor on the week-52 score
    if ceiling:
        ch_t = np.clip(base_t + ch_t, 0, 100) - base_t
        ch_c = np.clip(base_c + ch_c, 0, 100) - base_c
    keep_t = rng.random((nsim, n_t)) >= drop
    keep_c = rng.random((nsim, n_c)) >= drop

    def mv(x, k):
        m = k.sum(1)
        mu = (x * k).sum(1) / m
        var = (((x - mu[:, None]) ** 2) * k).sum(1) / (m - 1)
        return mu, var, m

    mt, vt, nt = mv(ch_t, keep_t)
    mc, vc, nc = mv(ch_c, keep_c)
    se = np.sqrt(vt / nt + vc / nc)
    df = (vt / nt + vc / nc) ** 2 / ((vt / nt) ** 2 / (nt - 1) + (vc / nc) ** 2 / (nc - 1))
    return mt - mc, se, df


def win_rate(diff, se, df, alpha, margin):
    lower = diff - stats.t.ppf(1 - alpha / 2, df) * se
    return float(np.mean(lower > -margin))


def analytic_power(delta, sd, drop, alpha, margin, n=N):
    m = n / 2 * (1 - drop)
    se = sd * np.sqrt(2 / m)
    return float(stats.norm.cdf((delta + margin) / se - stats.norm.ppf(1 - alpha / 2)))


def backsolve_sd(power=0.90, margin=4.0, n=480, drop=0.10, alpha=0.05, delta=0.0):
    m = n / 2 * (1 - drop)
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    return (delta + margin) / z / np.sqrt(2 / m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nsim", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20261219)
    a = ap.parse_args()
    t0 = time.time()
    rng = np.random.default_rng(a.seed)
    rows = []
    for delta, sd, drop, shape in itertools.product(DELTAS, SDS, DROPS, SHAPES):
        diff, se, df = simulate(delta, sd, drop, shape, a.nsim, rng)
        for alpha, margin in itertools.product(ALPHAS, MARGINS):
            rows.append({"delta": delta, "sd": sd, "dropout": drop, "shape": shape, "alpha_two_sided": alpha,
                         "margin": margin, "p_win": round(win_rate(diff, se, df, alpha, margin), 4),
                         "analytic_normal": round(analytic_power(delta, sd, drop, alpha, margin), 4),
                         "mean_diff_observed": round(float(diff.mean()), 3), "nsim": a.nsim, "label": GRID_LABEL})
    with open(os.path.join(HERE, "results_grid.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    # ---------------- sanity checks
    out, ok_all = [], True

    def chk(name, cond, detail):
        nonlocal ok_all
        ok_all &= bool(cond)
        out.append(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")

    look = {(r["delta"], r["sd"], r["dropout"], r["shape"], r["alpha_two_sided"], r["margin"]): r for r in rows}
    # 1. Type I error at the margin boundary, larger nsim, for each alpha, both margins, dropout 0/10/15%
    #    (missing-data check). Run without the 0-100 ceiling so the test machinery is checked on its own;
    #    the ceiling effect is reported separately (check 1b).
    rng2 = np.random.default_rng(a.seed + 1)
    big = 40000
    for margin in MARGINS:
        for drop in (0.10, 0.15, 0.0):
            diff, se, df = simulate(-margin, 13.0, drop, "normal", big, rng2, ceiling=False)
            for alpha in ALPHAS:
                r = win_rate(diff, se, df, alpha, margin)
                tgt = alpha / 2
                tol = 3.5 * np.sqrt(tgt * (1 - tgt) / big) + 0.0005
                chk(f"Type I error, delta = -{margin}, dropout {drop:.0%}, alpha {alpha}",
                    abs(r - tgt) <= tol, f"rejection {r:.4f} vs one-sided {tgt:.4f} (tol {tol:.4f})")
    # 1b. Ceiling effect on Type I error (information; bounded)
    diff, se, df = simulate(-4.5, 13.0, 0.10, "normal", big, rng2, ceiling=True)
    r = win_rate(diff, se, df, 0.05, 4.5)
    chk("Ceiling effect on Type I error is small (< 0.6 pt over nominal)", r - 0.025 < 0.006,
        f"with 0-100 ceiling, rejection {r:.4f} vs 0.0250; observed mean diff {diff.mean():+.3f} vs true -4.5 "
        "(control arm hits the ceiling more often, which narrows the gap slightly in 4D-150's favour)")
    # 2. Monotone in true difference (power falls as 4D-150 gets worse), within MC tolerance
    bad = 0
    for sd, drop, shape, alpha, margin in itertools.product(SDS, DROPS, SHAPES, ALPHAS, MARGINS):
        seq = [look[(d, sd, drop, shape, alpha, margin)]["p_win"] for d in DELTAS]
        bad += sum(1 for x, y in zip(seq, seq[1:]) if y > x + 0.02)
    chk("Monotone: P(win) non-increasing as true difference worsens", bad == 0, f"{bad} violations > 2 pts")
    # 3. Monotone in alpha, SD, dropout, margin
    for nm, key_i, order in (("alpha", 4, ALPHAS), ("SD (higher = lower power)", 1, SDS[::-1]),
                             ("dropout (higher = lower power)", 2, DROPS[::-1]), ("margin", 5, sorted(MARGINS))):
        bad = 0
        for k, r in look.items():
            if k[key_i] != order[0]:
                continue
            seq = []
            for v in order:
                kk = list(k)
                kk[key_i] = v
                seq.append(look[tuple(kk)]["p_win"])
            bad += sum(1 for x, y in zip(seq, seq[1:]) if y < x - 0.02)
        chk(f"Monotone in {nm}", bad == 0, f"{bad} violations > 2 pts")
    # 4. Simulation matches analytic power (normal shape; ceiling is small)
    rng3 = np.random.default_rng(a.seed + 2)
    errs = []
    for d, sd, al in itertools.product(DELTAS, SDS, ALPHAS):
        diff, se, df = simulate(d, sd, 0.10, "normal", 4000, rng3, ceiling=False)
        errs.append(abs(win_rate(diff, se, df, al, 4.5) - analytic_power(d, sd, 0.10, al, 4.5)))
    chk("Simulation (no ceiling) vs analytic power, margin 4.5, dropout 10%", max(errs) < 0.03,
        f"max abs gap {max(errs):.3f}, mean {np.mean(errs):.4f} over {len(errs)} cells")
    gaps = [abs(r["p_win"] - r["analytic_normal"]) for r in rows if r["shape"] == "normal"]
    out.append(f"[INFO] Grid (with ceiling) vs analytic (no ceiling): max gap {max(gaps):.3f}, mean {np.mean(gaps):.4f}; the gap is the ceiling effect")
    # 5. Dropout / missing data: power at 15% equals analytic with effective n (i.e. MCAR only costs n)
    d15 = simulate(-2.0, 13.0, 0.15, "normal", 20000, rng3, ceiling=False)
    r15 = win_rate(*d15, 0.05, 4.5)
    a15 = analytic_power(-2.0, 13.0, 0.15, 0.05, 4.5)
    chk("Dropout costs sample size only under MCAR", abs(r15 - a15) < 0.03, f"sim {r15:.3f} vs analytic {a15:.3f} (delta -2, SD 13, 15% dropout)")
    # 6. Observed mean difference unbiased (ceiling check)
    bias = max(abs(r["mean_diff_observed"] - r["delta"]) for r in rows if r["shape"] == "normal")
    chk("Ceiling/floor does not bias the mean difference > 0.3 letters", bias < 0.3, f"max |observed - true| {bias:.3f}")
    # 7. Reproducibility
    d1 = simulate(-2.0, 13.0, 0.10, "normal", 500, np.random.default_rng(7))[0]
    d2 = simulate(-2.0, 13.0, 0.10, "normal", 500, np.random.default_rng(7))[0]
    chk("Seeded reproducibility", np.array_equal(d1, d2), "identical draws")
    # 8. Company power claim back-solve
    sd_imp = backsolve_sd()
    p45 = analytic_power(0.0, sd_imp, 0.10, 0.05, 4.5, n=480)
    chk("Company claim reproduces: SD implied by ~90% at 4.0 gives > 90% at 4.5", p45 > 0.90,
        f"implied SD {sd_imp:.2f} letters (true diff 0, 10% dropout, 95% CI, n=480); power at 4.5 = {p45:.3f}")
    out.append(f"Overall: {'ALL PASS' if ok_all else 'FAILURES PRESENT'}; {len(rows)} grid rows; nsim {a.nsim}; seed {a.seed}; {time.time()-t0:.0f}s")
    with open(os.path.join(HERE, "sanity_checks.txt"), "w") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))

    # ---------------- summary
    L = ["# FDMT 4FRONT-1 Stage 3: trial simulation", "",
         f"**Status:** {GRID_LABEL}. True difference, SD, dropout, control mean, alpha and shape are unsourced. "
         "N = 523, 1:1, margins 4.5 (FDA) / 4.0 (EMA, PMDA) are cited.", "",
         "Analysis: lower bound of the two-sided (1 - alpha) Welch CI for 4D-150 minus aflibercept on week-52 completers must exceed -margin. "
         f"Control mean change +{CTRL:.0f} letters (unsourced; matters only for the 100-letter ceiling). nsim {a.nsim} per cell.", "",
         f"Back-solve: the company's '~90% power at 4 letters, n = 480' implies SD about {sd_imp:.1f} letters if the assumed true difference is 0, "
         "dropout 10% and the test is a 95% CI. SD 13 is the base case.", ""]
    for margin in MARGINS:
        L.append(f"## P(NI win), margin {margin} letters, SD 13, dropout 10%, normal shape\n")
        L.append("| True diff (letters) | alpha 0.05 | alpha 0.025 | alpha 0.005 | mixture, alpha 0.05 |")
        L.append("|---:|---:|---:|---:|---:|")
        for d in DELTAS:
            g = lambda al, sh="normal": look[(d, 13.0, 0.10, sh, al, margin)]["p_win"]
            L.append(f"| {d:+.1f} | {g(0.05):.0%} | {g(0.025):.0%} | {g(0.005):.0%} | {g(0.05, 'mixture'):.0%} |")
        L.append("")
    L.append("## SD sensitivity, margin 4.5, alpha 0.05, dropout 10%\n")
    L.append("| True diff | SD 11 | SD 13 | SD 15 |")
    L.append("|---:|---:|---:|---:|")
    for d in DELTAS:
        L.append(f"| {d:+.1f} | " + " | ".join(f"{look[(d, s, 0.10, 'normal', 0.05, 4.5)]['p_win']:.0%}" for s in SDS) + " |")
    L.append("")
    L.append("## Reading the grid\n")
    L.append("- The trial is large. With 523 patients the 95% CI half-width is about 2.4 letters at SD 13, so the win line sits near a true difference of -2 letters at the 4.5 margin.")
    L.append("- The outcome is decided by the true BCVA gap, not by power. At a true gap of 0 to -1 letters the win is near certain; at -3 it is a coin flip or worse; at -4.5 it is the Type I error rate.")
    L.append("- Alpha matters less than in an event-driven superiority trial: moving 0.05 to 0.005 shifts the win line by about 1 letter.")
    L.append("\nSanity checks: see sanity_checks.txt.")
    with open(os.path.join(HERE, "summary.md"), "w") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
