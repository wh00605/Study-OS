"""Build summary.md from results_grid.csv (Stage 3, AURA CoMpass)."""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HRS = [0.25, 0.35, 0.45, 0.55, 0.65, 0.75]
CTRL = [0.2, 0.3, 0.4, 0.5, 0.6]
LABEL = "Sensitivity grid - pending cited natural-history control arm"


def load():
    with open(os.path.join(HERE, "results_grid.csv")) as f:
        lines = [l for l in f if not l.startswith("#")]
    rows = list(csv.DictReader(lines))
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except ValueError:
                pass
    return rows


R = load()
BASE = dict(shape=1.0, lpi="base", dropout="base", scan="q12w")


def get(**kw):
    q = {**BASE, **kw}
    m = [r for r in R if all(r[k] == v for k, v in q.items())]
    assert len(m) == 1, (q, len(m))
    return m[0]


pct = lambda x: f"{100 * x:.0f}%"


def power_grid(rule, alpha="base"):
    out = ["| Sham progressed by wk 65 | " + " | ".join(f"HR {h}" for h in HRS) + " |",
           "|---|" + "---:|" * len(HRS)]
    for c in CTRL:
        out.append(f"| {int(c*100)}% | " + " | ".join(
            pct(get(ctrl_p65=c, hr=h, rule=rule)[f"pos_alpha_{alpha}"]) for h in HRS) + " |")
    return "\n".join(out)


def events_table():
    out = ["| Sham progressed by wk 65 | Rule a: cont. | Rule a: q12w | Rule a: q24w "
           "| Rule b: cont. | Rule b: q12w | Rule b: q24w |",
           "|---|" + "---:|" * 6]
    for c in CTRL:
        cells = []
        for rule in ["a_trunc65", "b_to_cutoff"]:
            for s in ["continuous", "q12w", "q24w"]:
                r = get(ctrl_p65=c, hr=0.45, rule=rule, scan=s)
                cells.append(f"{r['events_mean']:.0f} ({r['events_p10']:.0f}-{r['events_p90']:.0f})")
        out.append(f"| {int(c*100)}% | " + " | ".join(cells) + " |")
    return "\n".join(out)


def scan_table(c=0.4):
    out = ["| HR | Rule a: cont. | Rule a: q12w | Rule a: q24w | Rule b: cont. | Rule b: q12w | Rule b: q24w |",
           "|---|" + "---:|" * 6]
    for h in HRS:
        cells = [pct(get(ctrl_p65=c, hr=h, rule=rule, scan=s)["pos_alpha_base"])
                 for rule in ["a_trunc65", "b_to_cutoff"] for s in ["continuous", "q12w", "q24w"]]
        out.append(f"| {h} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def alpha_table(c=0.4):
    out = ["| HR | Rule a: 0.005 | Rule a: 0.025 | Rule a: 0.05 | Rule b: 0.005 | Rule b: 0.025 | Rule b: 0.05 |",
           "|---|" + "---:|" * 6]
    for h in HRS:
        cells = [pct(get(ctrl_p65=c, hr=h, rule=rule)[f"pos_alpha_{a}"])
                 for rule in ["a_trunc65", "b_to_cutoff"] for a in ["low", "base", "high"]]
        out.append(f"| {h} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def shape_table(c=0.4):
    out = ["| HR | Rule a: exp (k=1) | Rule a: k=0.75 | Rule a: k=1.5 | Rule b: exp (k=1) | Rule b: k=0.75 | Rule b: k=1.5 |",
           "|---|" + "---:|" * 6]
    for h in HRS:
        cells = [pct(get(ctrl_p65=c, hr=h, rule=rule, shape=k)["pos_alpha_base"])
                 for rule in ["a_trunc65", "b_to_cutoff"] for k in [1.0, 0.75, 1.5]]
        out.append(f"| {h} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def lpi_drop_table(c=0.4, h=0.45):
    out = ["| LPI \\ dropout/yr | Rule a: 5% | Rule a: 15% | Rule a: 25% | Rule b: 5% | Rule b: 15% | Rule b: 25% |",
           "|---|" + "---:|" * 6]
    names = {"low": "2026-06-15", "base": "2026-07-15", "high": "2026-08-11"}
    for l in ["low", "base", "high"]:
        cells = [pct(get(ctrl_p65=c, hr=h, rule=rule, lpi=l, dropout=d)["pos_alpha_base"])
                 for rule in ["a_trunc65", "b_to_cutoff"] for d in ["low", "base", "high"]]
        out.append(f"| {names[l]} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def win_hr_table():
    out = ["| Sham progressed by wk 65 | Rule a: 0.005 | Rule a: 0.025 | Rule a: 0.05 | Rule b: 0.005 | Rule b: 0.025 | Rule b: 0.05 |",
           "|---|" + "---:|" * 6]
    for c in CTRL:
        cells = [f"{get(ctrl_p65=c, hr=0.55, rule=rule)[f'hrhat_win_max_alpha_{a}']:.2f}"
                 for rule in ["a_trunc65", "b_to_cutoff"] for a in ["low", "base", "high"]]
        out.append(f"| {int(c*100)}% | " + " | ".join(cells) + " |")
    return "\n".join(out)


def null_table():
    out = ["| Rule | Scan | alpha 0.005 | alpha 0.025 | alpha 0.05 |", "|---|---|---:|---:|---:|"]
    for rule in ["a_trunc65", "b_to_cutoff"]:
        for s in ["continuous", "q12w", "q24w"]:
            m = [r for r in R if r["hr"] == 1.0 and r["rule"] == rule and r["scan"] == s]
            cells = []
            for a in ["low", "base", "high"]:
                rej = sum(r[f"pos_alpha_{a}"] + r[f"wrongway_alpha_{a}"] for r in m) / len(m)
                cells.append(f"{100*rej:.2f}%")
            out.append(f"| {rule} | {s} | " + " | ".join(cells) + " |")
    return "\n".join(out)


nsim = int(R[0]["nsim"])
md = f"""# AURA CoMpass (NCT06007690): Stage 3 trial simulation

**Status:** {LABEL}. No sham-arm hazard is cited yet. Every power figure below is conditional on an assumed sham progression rate and an assumed HR.

## Model

- 108 randomised 2:1:2 (80 ug : 40 ug : sham), permuted blocks of 5. Analysis is 80 ug vs sham only (about 43 vs 43); 40 ug excluded.
- Accrual: patient 1 on 2023-12-06, 86 by 2026-05-04 (uniform), remaining 22 uniform to LPI. LPI 2026-06-15 / 2026-07-15 (base) / 2026-08-11.
- Data cutoff: LPI + 65 weeks (2027-09-13 / 2027-10-13 / 2027-11-09).
- Sham: P(progressed by week 65) = 20/30/40/50/60%. Exponential base; Weibull shape 0.75 and 1.5 as unsourced shape sensitivity. No cure fraction.
- Treatment: proportional hazards, HR = 0.25 to 0.75. HR = 1.0 run for type I error only.
- Dropout: constant hazard, 5% / 15% (base) / 25% per year, independent of arm.
- Scans: continuous, every 12 weeks (base), every 24 weeks; week 65 visit always included. Progression is dated to the first scan on or after true progression; censoring is at the last scan attended.
- Follow-up rule (a): every patient censored at week 65. Rule (b): all follow-up to data cutoff; earliest patients reach about 200 weeks, so rule (b) extrapolates the hazard beyond week 65.
- Test: log-rank, two-sided alpha 0.005 / 0.025 (base) / 0.05. Success = p < alpha with fewer events than expected on 80 ug.
- {nsim:,} simulated trials per cell. Monte Carlo SE is at most 0.8 points at 50% power. Same random draws across HR and sham-rate cells, so differences between cells are smoother than the SE suggests.

## Table 1. Power at base case (alpha 0.025 two-sided, q12w scans, exponential, LPI 2026-07-15, dropout 15%/yr)

### Rule (a): each patient truncated at 65 weeks

{power_grid('a_trunc65')}

### Rule (b): all follow-up to data cutoff

{power_grid('b_to_cutoff')}

## Table 2. Analysed events (80 ug + sham), HR 0.45, mean (10th-90th percentile)

{events_table()}

## Table 3. Alpha sensitivity, sham 40% at week 65 (q12w, base LPI and dropout)

{alpha_table()}

### Rule (a) at alpha 0.005

{power_grid('a_trunc65', 'low')}

### Rule (b) at alpha 0.005

{power_grid('b_to_cutoff', 'low')}

### Rule (a) at alpha 0.05

{power_grid('a_trunc65', 'high')}

### Rule (b) at alpha 0.05

{power_grid('b_to_cutoff', 'high')}

## Table 4. Scan-interval sensitivity, sham 40% at week 65, alpha 0.025

{scan_table()}

## Table 5. Weibull shape sensitivity, sham 40% at week 65, alpha 0.025, q12w

{shape_table()}

## Table 6. LPI x dropout, sham 40% at week 65, HR 0.45, alpha 0.025, q12w

{lpi_drop_table()}

## Table 7. Largest observed (Pike) HR that still wins, by alpha (true HR 0.55 cells, q12w)

Approximate hurdle: the observed HR must come in at or below this value for the trial to succeed.

{win_hr_table()}

## Table 8. Type I error check (true HR = 1.0, total two-sided rejection, averaged over all null cells)

{null_table()}

## Context, not a model input

The Phase 2 open-label split (80% vs 20% tumour control at 12 months, n=10 each, post hoc dose grouping, no sham) implies HR of about ln(0.80)/ln(0.20) = 0.14 if read literally. That is below the grid floor of 0.25 and is not used.

## Sanity checks

See `sanity_checks.txt`.
"""
with open(os.path.join(HERE, "summary.md"), "w") as f:
    f.write(md)
print(md)
