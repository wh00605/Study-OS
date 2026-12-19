"""
AURA / CoMpass (NCT06007690) Stage 3 trial simulation.

Fixed-design, 80 ug vs sham, time to progression, two-sided log-rank.
All control-arm results are a SENSITIVITY GRID pending a cited
natural-history control arm. Treatment effect is an HR grid sweep.

Run:  python3 sim_stage3.py [--nsim 4000] [--seed 20261219]
Outputs (same folder): results_grid.csv, sanity_checks.txt, summary.md
"""
import argparse
import datetime as dt
import itertools
import json
import os
import sys
import time

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "..", "inputs.json")
WPY = 365.25 / 7.0  # weeks per year

GRID_LABEL = "sensitivity grid - pending cited natural-history control arm"


# --------------------------------------------------------------------------
# Inputs
# --------------------------------------------------------------------------
def load_inputs(path=INPUTS):
    with open(path) as f:
        raw = json.load(f)
    by = {d["name"]: d for d in raw["inputs"]}
    d = lambda s: dt.date.fromisoformat(s)
    inp = {
        "n": by["n_enrolled"]["value"],
        "ratio": by["randomization_ratio"]["value"],  # 80ug:40ug:sham
        "start": d(by["enrollment_start"]["value"]),
        "n_by_may": by["enrolled_by_2026_05_04"]["value"],
        "may": d(by["enrolled_by_2026_05_04"]["date"]),
        "lpi": {k: d(by["last_patient_in"][k]) for k in ("low", "base", "high")},
        "t_primary": by["primary_timepoint"]["value"],  # weeks
        "alpha": {k: by["alpha"][k] for k in ("low", "base", "high")},
        "dropout": {k: by["dropout_rate_annual"][k] for k in ("low", "base", "high")},
    }
    assert inp["n"] == 108 and inp["ratio"] == [2, 1, 2] and inp["t_primary"] == 65
    return inp


# --------------------------------------------------------------------------
# Design grids (user decisions, Chat B 2026-12-19)
# --------------------------------------------------------------------------
HR_GRID = [0.25, 0.35, 0.45, 0.55, 0.65, 0.75]
HR_NULL = 1.0  # sanity check only
CTRL_P65 = [0.20, 0.30, 0.40, 0.50, 0.60]  # sham P(progressed by wk 65)
# Weibull shape is NOT sourced. 1.0 = exponential (base);
# 0.75 = hazard falls over time; 1.5 = hazard rises over time.
SHAPES = [1.0, 0.75, 1.5]
SCANS = {"continuous": None, "q12w": 12, "q24w": 24}
RULES = ["a_trunc65", "b_to_cutoff"]
LPI_KEYS = ["low", "base", "high"]
DROP_KEYS = ["low", "base", "high"]
ALPHA_KEYS = ["low", "base", "high"]


# --------------------------------------------------------------------------
# Accrual and randomisation
# --------------------------------------------------------------------------
def entry_weeks(rng, nsim, inp, lpi):
    """Calendar entry in weeks after first patient, shape (nsim, n), sorted.
    Piecewise uniform: pt 1 on start date, pts 2..86 uniform up to 2026-05-04,
    pts 87..107 uniform from 2026-05-04 to LPI, pt 108 on LPI."""
    n, n1 = inp["n"], inp["n_by_may"]
    w_may = (inp["may"] - inp["start"]).days / 7.0
    w_lpi = (lpi - inp["start"]).days / 7.0
    a = np.sort(rng.uniform(0.0, w_may, (nsim, n1 - 1)), axis=1)
    b = np.sort(rng.uniform(w_may, w_lpi, (nsim, n - n1 - 1)), axis=1)
    e = np.concatenate(
        [np.zeros((nsim, 1)), a, b, np.full((nsim, 1), w_lpi)], axis=1
    )
    return e, w_lpi


def randomise(rng, nsim, n, ratio):
    """Permuted blocks of 5 (2:1:2) in entry order. 0=80ug, 1=40ug, 2=sham."""
    block = np.repeat(np.arange(3), ratio)
    nblk = int(np.ceil(n / block.size))
    arms = np.tile(block, (nsim, nblk))
    keys = rng.random(arms.shape) + np.repeat(np.arange(nblk), block.size)[None, :]
    arms = np.take_along_axis(arms, np.argsort(keys, axis=1), axis=1)
    return arms[:, :n]


# --------------------------------------------------------------------------
# Event-time model
# --------------------------------------------------------------------------
def weibull_scale(p65, shape, t=65.0):
    """Scale lambda so S(t) = exp(-(t/lambda)^k) = 1 - p65."""
    return t / (-np.log(1.0 - p65)) ** (1.0 / shape)


def progression_times(u, is_trt, p65, shape, hr):
    """Inverse-CDF with proportional hazards: H_trt = HR * H_ctrl.
    u is a common uniform so HR changes reuse the same draws."""
    lam = weibull_scale(p65, shape)
    H = -np.log(u)  # unit-exponential cumulative hazard
    H = np.where(is_trt, H / hr, H)
    return lam * H ** (1.0 / shape)


def dropout_times(u, annual):
    rate = -np.log(1.0 - annual) / WPY  # per week, constant hazard
    return -np.log(u) / rate


# --------------------------------------------------------------------------
# Observation process (scan schedule, follow-up rule)
# --------------------------------------------------------------------------
def visit_grid(interval, t_primary, horizon):
    v = set(np.arange(interval, horizon + interval, interval).tolist())
    v.add(float(t_primary))  # protocol primary visit at week 65
    return np.array(sorted(x for x in v if x <= horizon + 1e-9), dtype=float)


def observe(t_prog, t_drop, admin, interval, t_primary):
    """Return (time, event).
    admin: per-patient administrative censoring time (weeks).
    Continuous: event if t_prog <= min(t_drop, admin).
    Scheduled: progression found at the first visit >= t_prog, provided that
    visit is before dropout and <= admin. Otherwise censored at the last
    attended visit (0 if none)."""
    if interval is None:
        c = np.minimum(t_drop, admin)
        ev = t_prog <= c
        return np.where(ev, t_prog, c), ev
    horizon = float(np.max(admin))
    v = visit_grid(interval, t_primary, horizon)
    # last visit attended: visits <= min(dropout, admin)
    obs_end = np.minimum(t_drop, admin)
    k_last = np.searchsorted(v, obs_end, side="right")  # count of attended visits
    last_visit = np.where(k_last > 0, v[np.maximum(k_last - 1, 0)], 0.0)
    k_det = np.searchsorted(v, t_prog, side="left")  # first visit >= t_prog
    det_ok = k_det < k_last
    det_time = v[np.minimum(k_det, v.size - 1)]
    return np.where(det_ok, det_time, last_visit), det_ok


# --------------------------------------------------------------------------
# Vectorised log-rank (ties handled; censored at t are at risk at t)
# --------------------------------------------------------------------------
def logrank_batch(time, event, grp1, mask):
    """time,event,grp1,mask: (nsim, n). mask selects analysed patients.
    Returns Z (positive = fewer events than expected in grp1, i.e. benefit),
    two-sided p, Pike HR estimate, total events."""
    big = np.float64(1e12)
    t = np.where(mask, time, big)
    o = np.argsort(t, axis=1, kind="stable")
    t = np.take_along_axis(t, o, 1)
    d = np.take_along_axis(event & mask, o, 1).astype(float)
    g = np.take_along_axis(grp1 & mask, o, 1).astype(float)
    m = np.take_along_axis(mask, o, 1).astype(float)
    nsim, n = t.shape
    idx = np.broadcast_to(np.arange(n), (nsim, n))
    new = np.ones_like(t, dtype=bool)
    new[:, 1:] = t[:, 1:] != t[:, :-1]
    last = np.ones_like(t, dtype=bool)
    last[:, :-1] = t[:, 1:] != t[:, :-1]
    first_idx = np.maximum.accumulate(np.where(new, idx, 0), axis=1)

    def excl_cum(x):
        c = np.cumsum(x, axis=1)
        return np.concatenate([np.zeros((nsim, 1)), c[:, :-1]], axis=1), c

    m_ex, _ = excl_cum(m)
    g_ex, _ = excl_cum(g)
    d_ex, d_c = excl_cum(d)
    dg_ex, dg_c = excl_cum(d * g)
    N = m.sum(1, keepdims=True) - np.take_along_axis(m_ex, first_idx, 1)
    N1 = g.sum(1, keepdims=True) - np.take_along_axis(g_ex, first_idx, 1)
    D = d_c - np.take_along_axis(d_ex, first_idx, 1)
    D1 = dg_c - np.take_along_axis(dg_ex, first_idx, 1)
    use = last & (D > 0) & (t < big)
    Nsafe = np.where(N > 0, N, 1.0)
    E1 = D * N1 / Nsafe
    V = D * (N1 / Nsafe) * (1 - N1 / Nsafe) * (N - D) / np.where(N > 1, N - 1, 1.0)
    O_E = np.where(use, D1 - E1, 0.0).sum(1)
    Vs = np.where(use, V, 0.0).sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(Vs > 0, -O_E / np.sqrt(Vs), 0.0)
        hr_pike = np.where(Vs > 0, np.exp(O_E / Vs), np.nan)
    p = 2 * stats.norm.sf(np.abs(z))
    return z, p, hr_pike, d.sum(1)


# --------------------------------------------------------------------------
# One latent scenario -> all scan x rule analyses
# --------------------------------------------------------------------------
def run_cell(inp, nsim, seed, p65, shape, hr, lpi_key, drop_key):
    rng = np.random.default_rng(seed)  # same seed across HR/ctrl/shape: CRN
    entry, w_lpi = entry_weeks(rng, nsim, inp, inp["lpi"][lpi_key])
    arms = randomise(rng, nsim, inp["n"], inp["ratio"])
    u_prog = rng.random(entry.shape)
    u_drop = rng.random(entry.shape)
    is_trt = arms == 0
    mask = arms != 1  # 40 ug excluded from analysis
    tp = progression_times(u_prog, is_trt, p65, shape, hr)
    td = dropout_times(u_drop, inp["dropout"][drop_key])
    T65 = float(inp["t_primary"])
    cutoff = w_lpi + T65
    out = []
    for rule in RULES:
        if rule == "a_trunc65":
            admin = np.full(entry.shape, T65)
        else:
            admin = cutoff - entry
        for scan, interval in SCANS.items():
            tt, ev = observe(tp, td, admin, interval, T65)
            z, p, hrh, nev = logrank_batch(tt, ev, is_trt, mask)
            rec = {
                "ctrl_p65": p65, "shape": shape, "hr": hr,
                "lpi": lpi_key, "dropout": drop_key,
                "rule": rule, "scan": scan, "nsim": nsim,
                "events_mean": float(nev.mean()),
                "events_p10": float(np.percentile(nev, 10)),
                "events_p90": float(np.percentile(nev, 90)),
                "n_analysed_mean": float(mask.sum(1).mean()),
                "hr_hat_median": float(np.nanmedian(hrh)),
            }
            for ak in ALPHA_KEYS:
                a = inp["alpha"][ak]
                win = (p < a) & (z > 0)
                rec[f"pos_alpha_{ak}"] = float(win.mean())
                rec[f"wrongway_alpha_{ak}"] = float(((p < a) & (z < 0)).mean())
                # largest observed HR that still wins (median over winners)
                rec[f"hrhat_win_max_alpha_{ak}"] = (
                    float(np.nanmax(hrh[win])) if win.any() else np.nan
                )
            out.append(rec)
    return out


# --------------------------------------------------------------------------
# Sanity checks
# --------------------------------------------------------------------------
def sanity_checks(inp, seed, log):
    ok_all = True

    def chk(name, cond, detail):
        nonlocal ok_all
        ok_all &= bool(cond)
        log.append(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")

    rng = np.random.default_rng(seed + 1)
    ns = 20000
    # 1 Accrual
    for k in LPI_KEYS:
        e, w = entry_weeks(rng, 2000, inp, inp["lpi"][k])
        w_may = (inp["may"] - inp["start"]).days / 7.0
        n_may = (e <= w_may + 1e-9).sum(1)
        chk(f"accrual LPI={k}", (n_may == 86).all() and np.allclose(e[:, -1], w)
            and np.allclose(e[:, 0], 0) and (np.diff(e, axis=1) >= 0).all(),
            f"86 by 2026-05-04 in all draws; pt108 at week {w:.1f} "
            f"({inp['lpi'][k]}); cutoff {inp['lpi'][k] + dt.timedelta(weeks=65)}")
    # 2 Randomisation
    arms = randomise(rng, ns, 108, [2, 1, 2])
    c = np.stack([(arms == i).sum(1) for i in range(3)], 1)
    chk("randomisation 2:1:2", np.allclose(c.mean(0), [43.2, 21.6, 43.2], atol=0.3)
        and (np.abs(c[:, 0] - c[:, 2]) <= 2).all(),
        f"mean arm sizes {c.mean(0).round(2)}; max |80ug - sham| = "
        f"{np.abs(c[:, 0] - c[:, 2]).max()}")
    # 3 Control calibration at week 65, each shape
    for p65 in CTRL_P65:
        for k in SHAPES:
            tp = progression_times(rng.random(ns), np.zeros(ns, bool), p65, k, 1.0)
            obs = (tp <= 65).mean()
            se = np.sqrt(p65 * (1 - p65) / ns)
            chk(f"control P(prog<=65w) p={p65} shape={k}", abs(obs - p65) < 4 * se,
                f"simulated {obs:.4f} vs target {p65:.2f}")
    # 4 PH: treatment survival = control^HR at 65w
    for hr in HR_GRID:
        tp = progression_times(rng.random(ns), np.ones(ns, bool), 0.4, 1.5, hr)
        tgt = 1 - 0.6 ** hr
        obs = (tp <= 65).mean()
        chk(f"PH check HR={hr}", abs(obs - tgt) < 4 * np.sqrt(tgt * (1 - tgt) / ns),
            f"trt P(prog<=65w) {obs:.4f} vs 1-0.6^HR = {tgt:.4f}")
    # 5 Dropout
    for k in DROP_KEYS:
        td = dropout_times(rng.random(ns), inp["dropout"][k])
        obs = (td <= WPY).mean()
        chk(f"dropout {k}", abs(obs - inp["dropout"][k]) < 0.01,
            f"P(drop<=1y) {obs:.4f} vs {inp['dropout'][k]}")
    # 6 Log-rank vs scipy.stats.logrank on random tied/censored data
    maxdiff = 0.0
    for rep in range(40):
        r = np.random.default_rng(rep)
        n = 86
        t = r.choice([12., 24., 36., 48., 60., 65.], n) if rep % 2 else r.exponential(50, n)
        e = r.random(n) < 0.6
        g = r.random(n) < 0.5
        z, p, _, _ = logrank_batch(t[None], e[None], g[None], np.ones((1, n), bool))
        x = stats.CensoredData(uncensored=t[g & e], right=t[g & ~e])
        y = stats.CensoredData(uncensored=t[~g & e], right=t[~g & ~e])
        ref = stats.logrank(x, y)
        maxdiff = max(maxdiff, abs(p[0] - ref.pvalue))
    chk("log-rank vs scipy.stats.logrank (40 datasets, ties incl.)", maxdiff < 1e-8,
        f"max |p diff| = {maxdiff:.2e}")
    # 7 Scan detection logic on a hand example
    tp = np.array([5., 13., 30., 70., 64.9, 100.])
    td = np.array([99., 99., 20., 99., 99., 150.])
    adm = np.array([65., 65., 65., 65., 65., 120.])
    tt, ev = observe(tp, td, adm, 12, 65)
    exp_t = np.array([12., 24., 12., 65., 65., 108.])
    exp_e = np.array([True, True, False, False, True, True])
    chk("scan observation hand example (q12w)",
        np.allclose(tt, exp_t) and (ev == exp_e).all(),
        f"times {tt.tolist()} events {ev.tolist()}")
    return ok_all


def post_checks(rows, inp, log):
    """Checks on simulation output."""
    ok_all = True

    def chk(name, cond, detail):
        nonlocal ok_all
        ok_all &= bool(cond)
        log.append(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")

    # Type I error at HR=1: two-sided rejection rate ~ alpha
    nulls = [r for r in rows if r["hr"] == HR_NULL]
    for ak in ALPHA_KEYS:
        a = inp["alpha"][ak]
        rej = np.array([r[f"pos_alpha_{ak}"] + r[f"wrongway_alpha_{ak}"] for r in nulls])
        ns = nulls[0]["nsim"]
        se = np.sqrt(a * (1 - a) / ns)
        chk(f"type I error HR=1, alpha={a} two-sided",
            abs(rej.mean() - a) < 3 * se / np.sqrt(len(rej)) + 0.15 * a,
            f"mean rejection {rej.mean():.4f} over {len(rej)} null cells "
            f"(range {rej.min():.4f}-{rej.max():.4f}); one-direction win "
            f"{np.mean([r[f'pos_alpha_{ak}'] for r in nulls]):.4f} vs alpha/2={a/2}")
    # Monotonicity in HR
    viol = 0
    key = lambda r: (r["ctrl_p65"], r["shape"], r["lpi"], r["dropout"], r["rule"], r["scan"])
    groups = {}
    for r in rows:
        if r["hr"] != HR_NULL:
            groups.setdefault(key(r), []).append(r)
    for g in groups.values():
        g = sorted(g, key=lambda r: r["hr"])
        pw = [r["pos_alpha_base"] for r in g]
        viol += sum(pw[i + 1] > pw[i] + 0.005 for i in range(len(pw) - 1))
    chk("power decreases as HR rises", viol == 0, f"{viol} violations")
    # Alpha ordering
    v2 = sum(not (r["pos_alpha_low"] <= r["pos_alpha_base"] <= r["pos_alpha_high"]) for r in rows)
    chk("power ordered by alpha (0.005 <= 0.025 <= 0.05)", v2 == 0, f"{v2} violations")
    # Rule b has at least as many events as rule a (same draws)
    idx = {(key(r), r["hr"]): r for r in rows}
    v3 = 0
    for (k, hr), r in idx.items():
        if k[4] == "a_trunc65":
            rb = idx[((k[0], k[1], k[2], k[3], "b_to_cutoff", k[5]), hr)]
            v3 += rb["events_mean"] < r["events_mean"] - 1e-9
    chk("events rule b >= rule a", v3 == 0, f"{v3} violations")
    # Continuous detects >= q12 >= q24 events within rule a (fixed 65w window)
    v4 = 0
    for (k, hr), r in idx.items():
        if k[4] == "a_trunc65" and k[5] == "continuous":
            r12 = idx[((k[0], k[1], k[2], k[3], "a_trunc65", "q12w"), hr)]
            r24 = idx[((k[0], k[1], k[2], k[3], "a_trunc65", "q24w"), hr)]
            v4 += not (r["events_mean"] + 1e-9 >= r12["events_mean"] >= r24["events_mean"] - 0.5)
    chk("events continuous >= q12w >= q24w (rule a)", v4 == 0, f"{v4} violations")
    # Closed-form cross-check: continuous, exponential, rule a, base LPI/dropout.
    # Schoenfeld overstates and Freedman understates power at small event
    # counts and strong HR; the simulation should sit between them (+-2 pts).
    out_of_band = []
    za = stats.norm.isf(inp["alpha"]["base"] / 2)
    for r in rows:
        if (r["scan"] == "continuous" and r["shape"] == 1.0 and r["rule"] == "a_trunc65"
                and r["lpi"] == "base" and r["dropout"] == "base" and r["hr"] != HR_NULL):
            D, h = r["events_mean"], r["hr"]
            ps = stats.norm.cdf(np.sqrt(D / 4) * abs(np.log(h)) - za)
            pf = stats.norm.cdf(np.sqrt(D) * (1 - h) / (1 + h) - za)
            sim = r["pos_alpha_base"]
            if not (min(ps, pf) - 0.02 <= sim <= max(ps, pf) + 0.02):
                out_of_band.append((r["ctrl_p65"], h, round(sim, 3), round(pf, 3), round(ps, 3)))
    chk("simulated power between Freedman and Schoenfeld (+-2 pts), alpha 0.025, cont., exp, rule a",
        not out_of_band, f"{len(out_of_band)} of 30 cells outside band {out_of_band}")
    return ok_all


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------
def fmt_pct(x):
    return f"{100 * x:.0f}"


def pivot(rows, hr_list, filt, val="pos_alpha_base"):
    lines = []
    hdr = "| Sham prog. @65w | " + " | ".join(f"HR {h}" for h in hr_list) + " | Mean events (HR 0.45) |"
    lines.append(hdr)
    lines.append("|" + "---|" * (len(hr_list) + 2))
    for p in CTRL_P65:
        cells, ev = [], ""
        for h in hr_list:
            r = [x for x in rows if filt(x) and x["ctrl_p65"] == p and x["hr"] == h]
            assert len(r) == 1, (p, h, len(r))
            cells.append(fmt_pct(r[0][val]))
            if h == 0.45:
                ev = f"{r[0]['events_mean']:.1f}"
        lines.append(f"| {int(p*100)}% | " + " | ".join(cells) + f" | {ev} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nsim", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20261219)
    ap.add_argument("--checks-only", action="store_true",
                    help="re-run sanity checks on an existing results_grid.csv")
    args = ap.parse_args()
    inp = load_inputs()
    if args.checks_only:
        import csv
        with open(os.path.join(HERE, "results_grid.csv")) as f:
            rows = list(csv.DictReader(l for l in f if not l.startswith("#")))
        for r in rows:
            for k, v in r.items():
                try:
                    r[k] = float(v)
                except ValueError:
                    pass
        args.nsim = int(rows[0]["nsim"])
    log = [f"Stage 3 sanity checks, run {dt.datetime.now().isoformat(timespec='seconds')}, "
           f"nsim={args.nsim}, seed={args.seed}"]
    pre_ok = sanity_checks(inp, args.seed, log)
    if args.checks_only:
        post_ok = post_checks(rows, inp, log)
        with open(os.path.join(HERE, "sanity_checks.txt"), "w") as f:
            f.write("\n".join(log) + "\n")
        print("\n".join(log))
        print("ALL CHECKS PASS" if (pre_ok and post_ok) else "SOME CHECKS FAILED")
        return
    if not pre_ok:
        print("\n".join(log))
        sys.exit("Pre-simulation sanity checks failed; not running grid.")

    rows = []
    t0 = time.time()
    combos = list(itertools.product(CTRL_P65, SHAPES, LPI_KEYS, DROP_KEYS))
    for i, (p65, k, lk, dk) in enumerate(combos):
        # seed depends only on LPI/dropout so HR/ctrl/shape share draws (CRN)
        seed = args.seed + 1000 * LPI_KEYS.index(lk) + 100 * DROP_KEYS.index(dk)
        for hr in HR_GRID + [HR_NULL]:
            rows.extend(run_cell(inp, args.nsim, seed, p65, k, hr, lk, dk))
        if i % 15 == 0:
            print(f"  {i+1}/{len(combos)} latent scenarios, {time.time()-t0:.0f}s", flush=True)
    post_ok = post_checks(rows, inp, log)

    # CSV
    cols = list(rows[0].keys())
    with open(os.path.join(HERE, "results_grid.csv"), "w") as f:
        f.write("# " + GRID_LABEL + "\n")
        f.write(",".join(cols) + "\n")
        for r in rows:
            f.write(",".join(str(r[c]) for c in cols) + "\n")
    with open(os.path.join(HERE, "sanity_checks.txt"), "w") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))
    print("ALL CHECKS PASS" if (pre_ok and post_ok) else "SOME CHECKS FAILED")
    print(f"rows: {len(rows)}, elapsed {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
