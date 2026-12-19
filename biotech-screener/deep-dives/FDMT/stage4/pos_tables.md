# FDMT 4FRONT-1 Stage 4: probability of success

**Status:** sensitivity grid - pending cited source. Weights are analyst ranges, not cited figures. The FDA margin (4.5 letters) is primary because 4FRONT-1 is a North American trial; 4.0 is the EMA/PMDA margin.

## Table 1. PoS

| Margin | Case | P(NI win) | P(NI win and clean label) |
|---|---|---:|---:|
| 4.5 | low | 21% | 16% |
| 4.5 | base | 60% | 51% |
| 4.5 | high | 78% | 74% |
| 4.0 | low | 15% | 11% |
| 4.0 | base | 51% | 43% |
| 4.0 | high | 71% | 67% |

'Clean label' multiplies by P(burden reduction supports the label and no safety finding | NI win): 75% / 85% / 95%, unsourced.

## Table 2. Settings

| Setting | Low | Base | High |
|---|---|---|---|
| True diff weights (+1, 0, -1, -2, -3, -4, -4.5, -5, -6, -8) | 3, 10, 14, 16, 15, 13, 8, 7, 6, 8 | 8, 20, 22, 18, 12, 8, 4, 3, 2, 3 | 15, 30, 25, 14, 7, 4, 2, 1, 1, 1 |
| SD weights (11 / 13 / 15) | 10% / 40% / 50% | 25% / 50% / 25% | 50% / 40% / 10% |
| Shape | mixture 100% | mixture 50%, normal 50% | normal 100% |
| Dropout by wk 52 | 15% | 10% | 5% |
| Alpha (two-sided) | 0.005 | 0.05 | 0.05 |

Mean true difference implied by the weights: low -3.11 letters, base -1.87 letters, high -1.03 letters.

## Table 3. Base PoS by alpha (all else base)

| Margin | 0.05 | 0.025 | 0.005 |
|---|---:|---:|---:|
| 4.5 | 60% | 54% | 42% |
| 4.0 | 51% | 45% | 33% |

## Table 4. Base-case P(win) by true difference

| Margin | +1.0 | +0.0 | -1.0 | -2.0 | -3.0 | -4.0 | -4.5 | -5.0 | -6.0 | -8.0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4.5 | 99% | 96% | 84% | 57% | 26% | 6% | 3% | 1% | 0% | 0% |
| 4.0 | 98% | 91% | 72% | 41% | 14% | 3% | 1% | 0% | 0% | 0% |

## Table 5. One-at-a-time swings around base (margin 4.5)

Base PoS 60%.

| Factor | PoS at low value | PoS at high value | Swing |
|---|---:|---:|---:|
| True-difference weights | 38% | 75% | 36 pts |
| Alpha (two-sided) | 42% | 60% | 18 pts |
| SD weights | 57% | 62% | 5 pts |
| Dropout | 58% | 61% | 2 pts |
| Shape | 59% | 60% | 1 pts |

The true-difference prior dominates. Nothing in the session pins it: PRISM reports BCVA 'maintenance' with no number, and the comparator in PRISM is projected, not randomized.

Sanity checks: sanity_checks.txt.
