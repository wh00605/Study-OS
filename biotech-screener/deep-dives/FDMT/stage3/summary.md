# FDMT 4FRONT-1 Stage 3: trial simulation

**Status:** sensitivity grid - pending cited source. True difference, SD, dropout, control mean, alpha and shape are unsourced. N = 523, 1:1, margins 4.5 (FDA) / 4.0 (EMA, PMDA) are cited.

Analysis: lower bound of the two-sided (1 - alpha) Welch CI for 4D-150 minus aflibercept on week-52 completers must exceed -margin. Control mean change +8 letters (unsourced; matters only for the 100-letter ceiling). nsim 4000 per cell.

Back-solve: the company's '~90% power at 4 letters, n = 480' implies SD about 12.8 letters if the assumed true difference is 0, dropout 10% and the test is a 95% CI. SD 13 is the base case.

## P(NI win), margin 4.5 letters, SD 13, dropout 10%, normal shape

| True diff (letters) | alpha 0.05 | alpha 0.025 | alpha 0.005 | mixture, alpha 0.05 |
|---:|---:|---:|---:|---:|
| +1.0 | 100% | 99% | 96% | 100% |
| +0.0 | 97% | 94% | 84% | 96% |
| -1.0 | 84% | 76% | 55% | 83% |
| -2.0 | 57% | 46% | 25% | 56% |
| -3.0 | 25% | 18% | 7% | 25% |
| -4.0 | 6% | 4% | 1% | 6% |
| -4.5 | 3% | 2% | 0% | 3% |
| -5.0 | 1% | 1% | 0% | 1% |
| -6.0 | 0% | 0% | 0% | 0% |
| -8.0 | 0% | 0% | 0% | 0% |

## P(NI win), margin 4.0 letters, SD 13, dropout 10%, normal shape

| True diff (letters) | alpha 0.05 | alpha 0.025 | alpha 0.005 | mixture, alpha 0.05 |
|---:|---:|---:|---:|---:|
| +1.0 | 99% | 98% | 91% | 98% |
| +0.0 | 92% | 88% | 71% | 92% |
| -1.0 | 72% | 61% | 39% | 70% |
| -2.0 | 40% | 30% | 13% | 40% |
| -3.0 | 15% | 9% | 3% | 13% |
| -4.0 | 3% | 2% | 0% | 3% |
| -4.5 | 1% | 1% | 0% | 1% |
| -5.0 | 0% | 0% | 0% | 0% |
| -6.0 | 0% | 0% | 0% | 0% |
| -8.0 | 0% | 0% | 0% | 0% |

## SD sensitivity, margin 4.5, alpha 0.05, dropout 10%

| True diff | SD 11 | SD 13 | SD 15 |
|---:|---:|---:|---:|
| +1.0 | 100% | 100% | 98% |
| +0.0 | 99% | 97% | 92% |
| -1.0 | 94% | 84% | 75% |
| -2.0 | 70% | 57% | 47% |
| -3.0 | 32% | 25% | 22% |
| -4.0 | 7% | 6% | 6% |
| -4.5 | 3% | 3% | 3% |
| -5.0 | 1% | 1% | 1% |
| -6.0 | 0% | 0% | 0% |
| -8.0 | 0% | 0% | 0% |

## Reading the grid

- The trial is large. With 523 patients the 95% CI half-width is about 2.4 letters at SD 13, so the win line sits near a true difference of -2 letters at the 4.5 margin.
- The outcome is decided by the true BCVA gap, not by power. At a true gap of 0 to -1 letters the win is near certain; at -3 it is a coin flip or worse; at -4.5 it is the Type I error rate.
- Alpha matters less than in an event-driven superiority trial: moving 0.05 to 0.005 shifts the win line by about 1 letter.

Sanity checks: see sanity_checks.txt.
