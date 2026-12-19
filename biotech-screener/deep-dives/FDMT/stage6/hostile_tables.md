# FDMT Stage 6: hostile pass tables

**Status:** sensitivity grid - pending cited source. Produced by stage6_hostile.py.

## H1. Hostile PoS stacks (valued on P(NI win) x P(clean label))

| Scenario | P(NI win) | PoS used | Success equity $9.96 implies | EV at $1.5B | EV at $2.5B |
|---|---:|---:|---:|---:|---:|
| Base (Stage 4) | 60% | 51% | $1.6B | $9.44 | $14.98 |
| Alpha 0.005 | 42% | 36% | $2.3B | $6.95 | $10.85 |
| Alpha 0.025 | 54% | 46% | $1.8B | $8.66 | $13.68 |
| Low true-difference weights (mean -3.1 letters) | 38% | 33% | $2.5B | $6.46 | $10.03 |
| SD high + mixture tail + 15% dropout | 56% | 47% | $1.7B | $8.88 | $14.05 |
| EMA/PMDA 4.0 margin as the binding bar | 51% | 43% | $1.9B | $8.26 | $13.01 |
| Low true difference + alpha 0.025 | 34% | 29% | $2.8B | $5.77 | $8.89 |
| Low true difference + alpha 0.005 + clean 75% | 24% | 18% | $4.5B | $4.04 | $6.03 |
| Full Stage 4 low case | 21% | 16% | $5.2B | $3.61 | $5.30 |

## H2. Runway on $375.0m (no ATM, no new Hercules draws)

| Burn/qtr | Months from 2026-09-30 | Cash runs out | Cash at readout (2027-06-15) | Months left after readout |
|---|---:|---|---:|---:|
| Q3 2026 OCF $56.7m | 19.8 | 2028-05-25 | $215m | 11.4 |
| 2026 mean $64.9m | 17.3 | 2028-03-10 | $192m | 8.8 |
| Stress $75m | 15.0 | 2027-12-30 | $163m | 6.5 |
| Q3 GAAP opex $85.4m, no add-backs (upper bound) | 13.2 | 2027-11-05 | $134m | 4.7 |

## H3. Hercules

- Today: $20.0m drawn, below the $25m trigger, so no minimum cash covenant applies. Interest only to 2028-12-01; about $0.67m a month of principal after that if no milestone is met.
- If Tranche 1B ($30m) is drawn: from 2028-01-01, Qualified Cash >= 50% of about $52m = $26m, waived on any day market cap >= $363m (about $5.01 a share on 72.4m shares).

## H4. $300m ATM dilution by sale price

| Sale price | New shares | % of post-sale shares |
|---:|---:|---:|
| $4.00 | 75.0m | 50% |
| $6.00 | 50.0m | 40% |
| $8.00 | 37.5m | 34% |
| $9.96 | 30.1m | 29% |
| $12.00 | 25.0m | 25% |

## H5. Otsuka carve-out: share of global 4D-150 value given up (unsourced inputs)

Value given up = APAC share of global sales x (margin 4DMT would earn owning APAC - royalty received). Upfront ($85m) and milestones ($335.5m max) not netted here.

| APAC share of global sales | Royalty | Owned margin | Value given up |
|---:|---:|---:|---:|
| 10% | 12% | 60% | 4.8% |
| 10% | 12% | 80% | 6.8% |
| 10% | 20% | 60% | 4.0% |
| 10% | 20% | 80% | 6.0% |
| 15% | 12% | 60% | 7.2% |
| 15% | 12% | 80% | 10.2% |
| 15% | 20% | 60% | 6.0% |
| 15% | 20% | 80% | 9.0% |
| 20% | 12% | 60% | 9.6% |
| 20% | 12% | 80% | 13.6% |
| 20% | 20% | 60% | 8.0% |
| 20% | 20% | 80% | 12.0% |

## H6. Competition: EV per share as the success value shrinks

| Success equity | PoS case | PoS | EV | vs $9.96 |
|---:|---|---:|---:|---:|
| $2.5B | base NI x clean | 51% | $14.98 | +50% |
| $2.5B | low-diff stack | 33% | $10.03 | +1% |
| $2.0B | base NI x clean | 51% | $12.21 | +23% |
| $2.0B | low-diff stack | 33% | $8.24 | -17% |
| $1.5B | base NI x clean | 51% | $9.44 | -5% |
| $1.5B | low-diff stack | 33% | $6.46 | -35% |
| $1.0B | base NI x clean | 51% | $6.64 | -33% |
| $1.0B | low-diff stack | 33% | $4.65 | -53% |
| $750m | base NI x clean | 51% | $5.04 | -49% |
| $750m | low-diff stack | 33% | $3.61 | -64% |

## H7. Failure value per share

| Case | Value |
|---|---:|
| low_burn_low_mult | $0.58 |
| base_burn_low_mult | $0.81 |
| high_burn_low_mult | $1.00 |
| low_burn_base_mult | $0.78 |
| base_burn_base_mult | $1.08 |
| high_burn_base_mult | $1.33 |
| low_burn_high_mult | $0.97 |
| base_burn_high_mult | $1.35 |
| high_burn_high_mult | $1.67 |
