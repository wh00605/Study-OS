# AURA CoMpass Stage 4: probability of success

**Status:** Sensitivity grid - pending cited natural-history control arm. Weights are analyst ranges set to the user's instructions, not cited figures.

## Table 1. PoS (statistical win on primary endpoint, 80 ug vs sham)

| Follow-up rule | Case | PoS (headline) | No event penalty | If drug active | If active, no penalty | Weighted mean events | Weight on cells < 30 events |
|---|---|---:|---:|---:|---:|---:|---:|
| Rule (b) all follow-up to cutoff [PRIMARY] | low | 8% | 9% | 11% | 11% | 24 | 81% |
| Rule (b) all follow-up to cutoff [PRIMARY] | base | 37% | 37% | 43% | 43% | 34 | 33% |
| Rule (b) all follow-up to cutoff [PRIMARY] | high | 71% | 71% | 74% | 75% | 48 | 3% |
| Rule (a) truncated at 65 weeks [window check] | low | 6% | 6% | 7% | 8% | 19 | 93% |
| Rule (a) truncated at 65 weeks [window check] | base | 26% | 27% | 30% | 32% | 24 | 81% |
| Rule (a) truncated at 65 weeks [window check] | high | 53% | 54% | 56% | 57% | 29 | 58% |

Headline includes the P(drug inactive) weight and the small-event penalty.

## Table 2. Scenario settings

| Setting | Low | Base | High |
|---|---|---|---|
| HR weights | 0.25:2%, 0.35:10%, 0.45:23%, 0.55:30%, 0.65:20%, 0.75:15% | 0.25:5%, 0.35:20%, 0.45:30%, 0.55:25%, 0.65:12%, 0.75:8% | 0.25:10%, 0.35:28%, 0.45:32%, 0.55:20%, 0.65:7%, 0.75:3% |
| Sham wk-65 progression weights | 20%:20%, 30%:35%, 40%:30%, 50%:12%, 60%:3% | 20%:8%, 30%:25%, 40%:34%, 50%:25%, 60%:8% | 20%:3%, 30%:12%, 40%:30%, 50%:35%, 60%:20% |
| P(drug inactive, HR = 1) | 25% | 15% | 5% |
| Alpha (two-sided) | 0.005 | 0.025 | 0.05 |
| Dropout/yr | 25% | 15% | 5% |
| Scans | q24w | q12w | q12w |
| Weibull shape | 0.75 | 1.0 | 1.5 |
| Penalty strength k | 0.4 | 0.25 | 0.1 |

Penalty: cell win probability x (1 - k x (30 - mean events)/30) when mean events < 30.

## Table 3. Base-case PoS by true HR (drug active, sham weights applied, penalty on)

| Rule | HR 0.25 | HR 0.35 | HR 0.45 | HR 0.55 | HR 0.65 | HR 0.75 |
|---|---:|---:|---:|---:|---:|---:|
| Rule (b) all follow-up to cutoff [PRIMARY] | 84% | 69% | 49% | 30% | 17% | 9% |
| Rule (a) truncated at 65 weeks [window check] | 66% | 50% | 34% | 20% | 12% | 6% |

## Table 4a. One-at-a-time swings around base, Rule (b) all follow-up to cutoff [PRIMARY]

Base PoS 37%.

| Factor moved to low / high case value | PoS at low value | PoS at high value | Swing |
|---|---:|---:|---:|
| Alpha (two-sided) | 22% | 44% | 22 pts |
| HR weights | 29% | 43% | 15 pts |
| Sham progression weights | 32% | 41% | 9 pts |
| P(drug inactive) | 32% | 41% | 8 pts |
| Dropout/yr | 33% | 41% | 8 pts |
| Weibull shape | 34% | 41% | 6 pts |
| Scan interval | 35% | 37% | 1 pts |
| Small-event penalty | 36% | 37% | 1 pts |

## Table 4b. One-at-a-time swings around base, Rule (a) truncated at 65 weeks [window check]

Base PoS 26%.

| Factor moved to low / high case value | PoS at low value | PoS at high value | Swing |
|---|---:|---:|---:|
| Alpha (two-sided) | 13% | 34% | 20 pts |
| HR weights | 20% | 31% | 11 pts |
| Sham progression weights | 22% | 30% | 9 pts |
| P(drug inactive) | 23% | 29% | 6 pts |
| Dropout/yr | 25% | 29% | 4 pts |
| Small-event penalty | 25% | 27% | 2 pts |
| Weibull shape | 26% | 25% | 1 pts |
| Scan interval | 25% | 26% | 1 pts |

## Open flags

1. No cited natural-history source for the sham arm. Every PoS above is conditional on the sham weights.
2. Deck alpha / delta claim ("93% power at delta 20, P<0.005") is unreconciled with 43 vs 43 analysed; not used.
3. No public SAP or endpoint hierarchy: primary analysis method, censoring rules, alpha, sidedness, and whether rule (a) or (b) applies are all unconfirmed.
4. PoS here is the probability of a statistical win. It does not include regulatory review risk or the 40 ug arm.
