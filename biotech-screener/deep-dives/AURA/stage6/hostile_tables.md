# AURA Stage 6 computed tables

Status: sensitivity grid. Hostile weights are my range, no source.

## A. PoS under hostile stacks and the success equity $7.07 then implies

| Scenario | Rule (b) PoS | Implied success equity (b) | Rule (a) PoS | Implied success equity (a) |
|---|---:|---:|---:|---:|
| Base (Stage 4) | 37% | $2,592m | 26% | $3,617m |
| Design alpha is 0.005 (deck 'Phase 3 trial design P<0.005') | 22% | $4,264m | 13% | $7,015m |
| Slow natural history (low sham weights) | 32% | $2,949m | 22% | $4,338m |
| Weaker drug (low HR weights) | 29% | $3,292m | 20% | $4,647m |
| Alpha 0.005 + slow natural history | 18% | $5,152m | 10% | $9,084m |
| Alpha 0.005 + slow natural history + weaker drug | 13% | $7,209m | 7% | $12,783m |
| Full Stage 4 low case | 8% | $11,699m | 6% | $16,816m |

## B. Event fragility (1:1, log-rank approximation; exact binomial split)

| Events | HR hurdle a=0.005 | a=0.025 | a=0.05 | Max bel-sar events to win a=0.005 | a=0.025 | a=0.05 |
|---:|---:|---:|---:|---|---|---|
| 20 | 0.28 | 0.37 | 0.42 | 3 of 20 | 4 of 20 | 5 of 20 |
| 24 | 0.32 | 0.40 | 0.45 | 4 of 24 | 6 of 24 | 6 of 24 |
| 30 | 0.36 | 0.44 | 0.49 | 6 of 30 | 8 of 30 | 9 of 30 |
| 34 | 0.38 | 0.46 | 0.51 | 8 of 34 | 10 of 34 | 10 of 34 |
| 40 | 0.41 | 0.49 | 0.54 | 10 of 40 | 12 of 40 | 13 of 40 |
| 48 | 0.44 | 0.52 | 0.57 | 13 of 48 | 15 of 48 | 16 of 48 |

## C. Deck claim check: 43 vs 43, all followed to week 65, no dropout

| Sham control at wk 65 | Bel-sar control | Delta | HR | Events | Log-rank power P<0.005 | Binary power P<0.005 | Log-rank power P<0.05 | n/arm for 93% at P<0.005 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20% | 40% | 20 | 0.57 | 60 | 27% | 23% | 59% | 165 |
| 40% | 60% | 20 | 0.56 | 43 | 19% | 18% | 48% | 215 |
| 50% | 70% | 20 | 0.51 | 34 | 20% | 19% | 50% | 208 |
| 60% | 80% | 20 | 0.44 | 26 | 24% | 23% | 56% | 178 |
| 20% | 50% | 30 | 0.43 | 56 | 63% | 60% | 88% | 80 |
| 50% | 80% | 30 | 0.32 | 30 | 62% | 60% | 87% | 82 |
| 20% | 80% | 60 | 0.14 | 43 | 100% | 100% | 100% | 19 |

## D. Commercial bar (cash at readout, base: $156m, subtracted)

| Scenario | Implied equity | Multiple of peak sales | Peak sales needed | Net price/course | Patients/yr | Share of 8,000 | Share of 11,000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Base | $2,592m | 3x | $812m | $100k | 8,118 | 101% | 74% |
| Base | $2,592m | 3x | $812m | $150k | 5,412 | 68% | 49% |
| Base | $2,592m | 3x | $812m | $250k | 3,247 | 41% | 30% |
| Base | $2,592m | 4x | $609m | $100k | 6,088 | 76% | 55% |
| Base | $2,592m | 4x | $609m | $150k | 4,059 | 51% | 37% |
| Base | $2,592m | 4x | $609m | $250k | 2,435 | 30% | 22% |
| Base | $2,592m | 5x | $487m | $100k | 4,871 | 61% | 44% |
| Base | $2,592m | 5x | $487m | $150k | 3,247 | 41% | 30% |
| Base | $2,592m | 5x | $487m | $250k | 1,948 | 24% | 18% |
| Design alpha is 0.005 | $4,264m | 3x | $1,369m | $100k | 13,691 | 171% | 124% |
| Design alpha is 0.005 | $4,264m | 3x | $1,369m | $150k | 9,127 | 114% | 83% |
| Design alpha is 0.005 | $4,264m | 3x | $1,369m | $250k | 5,476 | 68% | 50% |
| Design alpha is 0.005 | $4,264m | 4x | $1,027m | $100k | 10,268 | 128% | 93% |
| Design alpha is 0.005 | $4,264m | 4x | $1,027m | $150k | 6,845 | 86% | 62% |
| Design alpha is 0.005 | $4,264m | 4x | $1,027m | $250k | 4,107 | 51% | 37% |
| Design alpha is 0.005 | $4,264m | 5x | $821m | $100k | 8,214 | 103% | 75% |
| Design alpha is 0.005 | $4,264m | 5x | $821m | $150k | 5,476 | 68% | 50% |
| Design alpha is 0.005 | $4,264m | 5x | $821m | $250k | 3,286 | 41% | 30% |

## E. ATM overhang ($200m capacity, unused at 2026-09-30)

| Sale price | Gross | New shares | % of 111.4m base |
|---:|---:|---:|---:|
| $5.00 | $100m | 20.0m | 18% |
| $5.00 | $200m | 40.0m | 36% |
| $7.07 | $100m | 14.1m | 13% |
| $7.07 | $200m | 28.3m | 25% |
| $9.00 | $100m | 11.1m | 10% |
| $9.00 | $200m | 22.2m | 20% |
