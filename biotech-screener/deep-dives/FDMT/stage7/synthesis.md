# FDMT 4FRONT-1 Stage 7: synthesis

**Prepared:** 2026-12-19. **Price:** $9.96 (2026-12-18 close). **Trial:** NCT06864988, 4FRONT-1, 4D-150 vs aflibercept 2 mg Q8W, wet AMD, topline guided Q2 2027.
**Status:** Sensitivity grid - pending cited source for the effect prior, alpha, control-arm SD and success value. Everything financial and every design fact is cited to a filing or the registry in this folder.

## 1. What each stage found

| Stage | Output | Result |
|---|---|---|
| 0 Fetch | `manifest.json` (64 files, sha256), `ctgov/`, `sec/`, `prices/` | CT.gov full record; 10-K FY2025; 2026 10-Qs Q1-Q3; 8-Ks since 2025-10 incl. 2026-11-12; S-3s of 2026-05-07 and 2026-12-18 (new $300m ATM); Hercules loan agreement (10-Q Q2 Ex 10.1); Otsuka licence (10-K Ex 10.24); pre-funded warrant forms; Leerink Sales Agreement and Amendment No. 1. Price confirmed via yfinance: $9.96, same as the screener. |
| 1-2 Triage | `inputs.json` | Liquidity $375.0m, not $307.0m. Runway 17.9-19.8 months (margin +2.9 to +4.9), 16.1 under worst-quarter stress. 72.4m common-equivalent shares. Hercules $20m drawn, no covenant active. NCT match to 4FRONT-1 confirmed in the loan agreement. 10 discrepancies logged, 8 resolved. |
| 3 Simulation | `stage3/` | 1,080-cell grid. Win line sits near a true difference of -2 letters at the 4.5 margin (alpha 0.05, SD 13). All sanity checks pass (Type I error, five monotonicity checks, analytic match, dropout, ceiling, reproducibility, company power claim). |
| 4 PoS | `stage4/` | P(NI win) at 4.5 letters: 21% / 60% / 78%. With the 'clean label' haircut: 16% / 51% / 74%. Effect prior swing 36 points; alpha 18 points. |
| 5 Valuation | `stage5/` | Failure $1.08 (range $0.58-$1.67). Success $12.82 at $1B, $24.46 at $2B, $36.02 at $3B after a $300m raise at 10% discount. $9.96 implies $1.6B success equity at 51% PoS; break-even PoS 40% at $2B. |
| 6 Hostile | `stage6/` | Runway and Hercules attacks fail. Effect-prior, rescue-assisted endpoint and competition attacks land. Otsuka partly lands. |

## 2. The corrected financial picture

| Item | Screener | Corrected | Source |
|---|---:|---:|---|
| Cash and securities | $307.0m | $375.0m | 10-Q Q3 2026 balance sheet; 8-K 2026-11-12 |
| Shortest runway | 16.2 months | 17.9 (TTM ex-upfront) / 19.8 (Q3) | inputs.json runway models |
| Runway margin | +1.3 months | +2.9 / +4.9 | same |
| Market cap | $562m | $721m | cover page + 16.0m pre-funded warrants |
| Hercules covenant | "can apply from 2028-01-01" | not active at $20m; starts only if advances exceed $25m | Exhibit K |
| NCT to 4FRONT-1 | inferred | cited | Exhibit K |

Enterprise value: $721m - $375m + $91m liabilities = about $437m.

Burn: Q1 $68.1m, Q2 $70.0m, Q3 $56.7m operating cash outflow; Q3 GAAP opex $85.4m with R&D up 41% year on year. Cash at a mid-June 2027 readout: $163m to $215m depending on burn. Company guidance: into 2H 2028 including Otsuka payments.

## 3. How the trial is likely to read

- 523 patients, 1:1, quadruple-masked, single 4D-150 injection vs aflibercept 2 mg Q8W, BCVA change at week 52.
- NI margins 4.5 letters (FDA) and 4.0 (EMA/PMDA). Company power claim reproduces with SD about 12.8.
- At SD 13 and alpha 0.05, P(win) is 97% at a true difference of 0, 84% at -1, 57% at -2, 25% at -3 and 3% at -4.5.
- The trial is powered well; the result depends on the true BCVA gap, which public data do not pin. PRISM reports BCVA "maintenance" without numbers and compares injections against a projection.
- Rescue aflibercept in the 4D-150 arm helps the primary endpoint and dilutes what a pass proves. The injection-burden secondary decides commercial value.

## 4. Value

| Success equity | Value per share on success | EV today at 51% PoS | vs $9.96 |
|---:|---:|---:|---:|
| $1.0B | $12.82 | $6.64 | -33% |
| $1.5B | $18.68 | $9.44 | -5% |
| $2.0B | $24.46 | $12.21 | +23% |
| $2.5B | $30.24 | $14.98 | +50% |
| $3.0B | $36.02 | $17.74 | +78% |

Base failure $1.08; 12% a year to 2027-06-15; $300m post-success raise at a 10% discount, 3% fee. Options ($12.15-$13.36 strikes) enter only on success.

Implied success equity at $9.96: $1.4B (60% PoS, NI only), $1.6B (51%, NI and clean), $2.3B (alpha 0.005), $2.5B (skeptical effect prior), $5.2B (full low case).

## 5. Judgement

The screener flagged FDMT as a thin-runway pass. That flag was wrong: the company has $68m more liquidity than the screener counted and no live debt covenant. The financial risk before readout is low.

The investment question is narrower: will 4D-150 land within about 2 letters of aflibercept on BCVA, and will the market pay at least $1.6B for the asset after one of two Phase 3 trials? The first is plausible given a large, well-powered trial with rescue allowed; the second is plausible but unsupported by any cited comp in the repo. Both are unsourced.

**EV verdict:** modestly positive at $9.96 on base assumptions (+23% at a $2B success value), negative if success is worth $1.5B or less, and negative under a skeptical effect prior unless success is worth $2.5B or more. Not a high-conviction long. A watch-list name with a defined entry zone.

## 6. Limits of this work

- Analysis uses a Welch CI on completers as a stand-in for MMRM; informative dropout (patients leaving the 4D-150 arm because of poor response) is not modelled and would bias toward a win under MAR assumptions.
- No co-primary or multiplicity structure is modelled; none is disclosed.
- Success equity is a grid, not a forecast.
- 4FRONT-2 and 4SIGHT are inside the success value, not modelled separately.
- Failure value ignores any pipeline residual (4D-710 CF, 4D-175 GA) and any Otsuka continuation.
