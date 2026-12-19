# AURA CoMpass (NCT06007690): Stage 3 trial simulation

**Status:** Sensitivity grid - pending cited natural-history control arm. No sham-arm hazard is cited yet. Every power figure below is conditional on an assumed sham progression rate and an assumed HR.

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
- 4,000 simulated trials per cell. Monte Carlo SE is at most 0.8 points at 50% power. Same random draws across HR and sham-rate cells, so differences between cells are smoother than the SE suggests.

## Table 1. Power at base case (alpha 0.025 two-sided, q12w scans, exponential, LPI 2026-07-15, dropout 15%/yr)

### Rule (a): each patient truncated at 65 weeks

| Sham progressed by wk 65 | HR 0.25 | HR 0.35 | HR 0.45 | HR 0.55 | HR 0.65 | HR 0.75 |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 36% | 25% | 16% | 10% | 6% | 4% |
| 30% | 58% | 39% | 26% | 16% | 9% | 5% |
| 40% | 75% | 53% | 35% | 21% | 12% | 6% |
| 50% | 85% | 66% | 46% | 27% | 16% | 8% |
| 60% | 93% | 76% | 55% | 34% | 19% | 10% |

### Rule (b): all follow-up to data cutoff

| Sham progressed by wk 65 | HR 0.25 | HR 0.35 | HR 0.45 | HR 0.55 | HR 0.65 | HR 0.75 |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 59% | 40% | 26% | 16% | 9% | 5% |
| 30% | 78% | 59% | 40% | 24% | 13% | 7% |
| 40% | 90% | 72% | 50% | 31% | 17% | 9% |
| 50% | 95% | 81% | 60% | 37% | 20% | 10% |
| 60% | 98% | 88% | 67% | 43% | 24% | 12% |

## Table 2. Analysed events (80 ug + sham), HR 0.45, mean (10th-90th percentile)

| Sham progressed by wk 65 | Rule a: cont. | Rule a: q12w | Rule a: q24w | Rule b: cont. | Rule b: q12w | Rule b: q24w |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 12 (8-15) | 11 (7-15) | 11 (7-15) | 18 (14-23) | 18 (13-22) | 17 (12-21) |
| 30% | 18 (13-22) | 17 (13-22) | 17 (12-22) | 27 (22-32) | 26 (20-31) | 25 (20-30) |
| 40% | 24 (19-29) | 23 (18-29) | 23 (18-28) | 35 (29-40) | 33 (28-39) | 32 (27-38) |
| 50% | 30 (25-36) | 30 (24-35) | 29 (24-35) | 42 (37-48) | 41 (35-46) | 39 (33-45) |
| 60% | 37 (32-43) | 36 (31-42) | 36 (30-41) | 49 (44-55) | 48 (42-53) | 46 (40-52) |

## Table 3. Alpha sensitivity, sham 40% at week 65 (q12w, base LPI and dropout)

| HR | Rule a: 0.005 | Rule a: 0.025 | Rule a: 0.05 | Rule b: 0.005 | Rule b: 0.025 | Rule b: 0.05 |
|---|---:|---:|---:|---:|---:|---:|
| 0.25 | 51% | 75% | 82% | 74% | 90% | 94% |
| 0.35 | 30% | 53% | 66% | 49% | 72% | 81% |
| 0.45 | 16% | 35% | 47% | 28% | 50% | 62% |
| 0.55 | 8% | 21% | 30% | 14% | 31% | 41% |
| 0.65 | 4% | 12% | 19% | 6% | 17% | 26% |
| 0.75 | 2% | 6% | 11% | 3% | 9% | 14% |

### Rule (a) at alpha 0.005

| Sham progressed by wk 65 | HR 0.25 | HR 0.35 | HR 0.45 | HR 0.55 | HR 0.65 | HR 0.75 |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 15% | 9% | 5% | 3% | 2% | 1% |
| 30% | 33% | 19% | 10% | 5% | 3% | 2% |
| 40% | 51% | 30% | 16% | 8% | 4% | 2% |
| 50% | 68% | 43% | 23% | 12% | 5% | 3% |
| 60% | 80% | 56% | 32% | 16% | 8% | 3% |

### Rule (b) at alpha 0.005

| Sham progressed by wk 65 | HR 0.25 | HR 0.35 | HR 0.45 | HR 0.55 | HR 0.65 | HR 0.75 |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 33% | 19% | 10% | 6% | 3% | 1% |
| 30% | 58% | 35% | 19% | 10% | 5% | 2% |
| 40% | 74% | 49% | 28% | 14% | 6% | 3% |
| 50% | 86% | 63% | 37% | 19% | 8% | 4% |
| 60% | 93% | 73% | 45% | 22% | 10% | 4% |

### Rule (a) at alpha 0.05

| Sham progressed by wk 65 | HR 0.25 | HR 0.35 | HR 0.45 | HR 0.55 | HR 0.65 | HR 0.75 |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 49% | 35% | 24% | 17% | 11% | 7% |
| 30% | 70% | 52% | 36% | 23% | 15% | 9% |
| 40% | 82% | 66% | 47% | 30% | 19% | 11% |
| 50% | 91% | 76% | 57% | 38% | 23% | 14% |
| 60% | 96% | 84% | 65% | 45% | 27% | 16% |

### Rule (b) at alpha 0.05

| Sham progressed by wk 65 | HR 0.25 | HR 0.35 | HR 0.45 | HR 0.55 | HR 0.65 | HR 0.75 |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 70% | 52% | 36% | 24% | 15% | 9% |
| 30% | 86% | 69% | 51% | 33% | 20% | 12% |
| 40% | 94% | 81% | 62% | 41% | 26% | 14% |
| 50% | 98% | 88% | 70% | 48% | 29% | 16% |
| 60% | 99% | 93% | 77% | 55% | 33% | 18% |

## Table 4. Scan-interval sensitivity, sham 40% at week 65, alpha 0.025

| HR | Rule a: cont. | Rule a: q12w | Rule a: q24w | Rule b: cont. | Rule b: q12w | Rule b: q24w |
|---|---:|---:|---:|---:|---:|---:|
| 0.25 | 75% | 75% | 74% | 91% | 90% | 88% |
| 0.35 | 55% | 53% | 53% | 74% | 72% | 70% |
| 0.45 | 36% | 35% | 34% | 52% | 50% | 48% |
| 0.55 | 21% | 21% | 20% | 32% | 31% | 29% |
| 0.65 | 12% | 12% | 11% | 18% | 17% | 17% |
| 0.75 | 6% | 6% | 6% | 9% | 9% | 9% |

## Table 5. Weibull shape sensitivity, sham 40% at week 65, alpha 0.025, q12w

| HR | Rule a: exp (k=1) | Rule a: k=0.75 | Rule a: k=1.5 | Rule b: exp (k=1) | Rule b: k=0.75 | Rule b: k=1.5 |
|---|---:|---:|---:|---:|---:|---:|
| 0.25 | 75% | 75% | 73% | 90% | 86% | 94% |
| 0.35 | 53% | 54% | 53% | 72% | 68% | 79% |
| 0.45 | 35% | 35% | 34% | 50% | 46% | 56% |
| 0.55 | 21% | 21% | 21% | 31% | 29% | 36% |
| 0.65 | 12% | 12% | 12% | 17% | 16% | 19% |
| 0.75 | 6% | 6% | 6% | 9% | 9% | 9% |

## Table 6. LPI x dropout, sham 40% at week 65, HR 0.45, alpha 0.025, q12w

| LPI \ dropout/yr | Rule a: 5% | Rule a: 15% | Rule a: 25% | Rule b: 5% | Rule b: 15% | Rule b: 25% |
|---|---:|---:|---:|---:|---:|---:|
| 2026-06-15 | 38% | 34% | 32% | 56% | 49% | 43% |
| 2026-07-15 | 39% | 35% | 33% | 58% | 50% | 46% |
| 2026-08-11 | 38% | 35% | 32% | 56% | 51% | 44% |

## Table 7. Largest observed (Pike) HR that still wins, by alpha (true HR 0.55 cells, q12w)

Approximate hurdle: the observed HR must come in at or below this value for the trial to succeed.

| Sham progressed by wk 65 | Rule a: 0.005 | Rule a: 0.025 | Rule a: 0.05 | Rule b: 0.005 | Rule b: 0.025 | Rule b: 0.05 |
|---|---:|---:|---:|---:|---:|---:|
| 20% | 0.26 | 0.38 | 0.43 | 0.33 | 0.42 | 0.48 |
| 30% | 0.32 | 0.40 | 0.46 | 0.36 | 0.47 | 0.51 |
| 40% | 0.36 | 0.45 | 0.49 | 0.41 | 0.49 | 0.54 |
| 50% | 0.39 | 0.47 | 0.53 | 0.42 | 0.52 | 0.56 |
| 60% | 0.42 | 0.50 | 0.54 | 0.44 | 0.53 | 0.57 |

## Table 8. Type I error check (true HR = 1.0, total two-sided rejection, averaged over all null cells)

| Rule | Scan | alpha 0.005 | alpha 0.025 | alpha 0.05 |
|---|---|---:|---:|---:|
| a_trunc65 | continuous | 0.48% | 2.49% | 5.04% |
| a_trunc65 | q12w | 0.47% | 2.51% | 5.03% |
| a_trunc65 | q24w | 0.47% | 2.48% | 5.00% |
| b_to_cutoff | continuous | 0.54% | 2.58% | 5.10% |
| b_to_cutoff | q12w | 0.53% | 2.58% | 5.08% |
| b_to_cutoff | q24w | 0.51% | 2.53% | 5.08% |

## Context, not a model input

The Phase 2 open-label split (80% vs 20% tumour control at 12 months, n=10 each, post hoc dose grouping, no sham) implies HR of about ln(0.80)/ln(0.20) = 0.14 if read literally. That is below the grid floor of 0.25 and is not used.

## Sanity checks

See `sanity_checks.txt`.
