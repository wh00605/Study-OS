# FDMT (4D Molecular Therapeutics): 4FRONT-1 Phase 3 executive summary

**Date:** 2026-12-19 · **Price:** $9.96 (2026-12-18) · **Market cap:** $721m (incl. 16.0m pre-funded warrants) · **Cash and securities:** $375.0m (2026-09-30) · **EV:** about $437m
**Catalyst:** 4FRONT-1 (NCT06864988) topline, guided Q2 2027; model base 2027-06-15. 4FRONT-2 follows in 2H 2027.
**Status:** Sensitivity grid. Effect prior, alpha, BCVA SD and success value are not cited.

## The trade

A binary bet on one 523-patient noninferiority trial: a single intravitreal injection of 4D-150 (AAV gene therapy expressing aflibercept and anti-VEGF-C) against aflibercept 2 mg every 8 weeks in treatment-naive wet AMD. The primary endpoint is BCVA change at week 52, with a 4.5-letter FDA margin.

| Outcome | Value per share | vs $9.96 |
|---|---:|---:|
| Failure | $1.08 | -89% |
| Success at $1.0B equity | $12.82 | +29% |
| Success at $2.0B | $24.46 | +146% |
| Success at $3.0B | $36.02 | +262% |

Success values are after a modelled $300m raise at a 10% discount (26m new shares at $1B, 9m at $3B).

## What the price implies

At the base probability of a clean win (51%), $9.96 needs a **$1.6B** equity value on success. At $2B the expected value is $12.21; at $1.5B it is $9.44. Under a skeptical effect prior (true BCVA gap about -3 letters) PoS falls to 33% and the price needs **$2.5B**.

## Verdict

**Modestly positive expected value at $9.96 on base assumptions (+23% at a $2B success value), but fragile.** EV turns negative if success is worth $1.5B or less, or if the true BCVA gap is nearer -3 letters than -2. Neither number can be pinned from public data. Watch-list, not a high-conviction long.

## Corrections to the screener

| Item | Screener | Corrected |
|---|---|---|
| Runway margin | 1.3 months | 2.9 to 4.9 months ($68.0m long-term securities were left out) |
| Hercules covenant | "can apply from 2028-01-01" | Not active: $20m drawn is below the $25m trigger |
| Market cap | $562m | $721m with pre-funded warrants |
| NCT06864988 = 4FRONT-1 | inferred | cited (Hercules loan Exhibit K) |

## Bull vs bear

| | Bull | Bear |
|---|---|---|
| Effect | True BCVA gap 0 to -1 letter; P(win) 84-97% | Gap -3 letters or worse; P(win) 25% or less |
| Endpoint | Large trial; company power claim reproduces (SD ~12.8) | Rescue aflibercept props up BCVA; a pass proves little about burden reduction |
| Alpha | 0.05 (95% CI convention) | 0.005: PoS 42% |
| Cash | $375m, runway into 2H 2028, no forced raise before data | Burn rising (R&D +41% y/y); cash out ~6.5 months after readout at $75m/qtr |
| Debt | $20m Hercules, interest-only to Dec 2028, no covenant active | Senior secured lien; tranches assume a post-readout equity raise |
| Dilution | Pre-readout ATM near fair value is value-neutral | New $300m ATM = 29% more shares at $9.96; stock -7.3% on filing day |
| Otsuka | $85m upfront, cost sharing, $335.5m milestones, double-digit royalties | Asia-Pacific sold; Otsuka can exit on a failed primary; UC sublicense share undisclosed |
| Market | One-time therapy vs Q8W; 78-87% burden reduction in PRISM | AbbVie/REGENXBIO and Lilly/Adverum gene therapies in Phase 3; EYLEA HD and VABYSMO narrow the gap |
| Success value | $2.5B+: EV +50% | $1.0-1.5B: EV -5% to -33% |

## Self-audit checklist

Done and verified:

- [x] CT.gov full JSON, 10-K, three 2026 10-Qs, all 8-Ks after 2026-09-30, both 2026 S-3s, ATM agreement and amendment, Hercules loan agreement, Otsuka licence, pre-funded warrant forms in `sec/`; sha256 in `manifest.json`
- [x] Price confirmed via yfinance ($9.96 at 2026-12-18 21:00 UTC; matches screener)
- [x] Quarterly burn reconciled to cash-flow statements (Q1 $68.1m, Q2 $70.0m, Q3 $56.7m, Q4 2025 +$28.6m incl. $85m upfront)
- [x] Runway rerun on corrected liquidity, three models
- [x] Hercules covenant, amortization and tranche terms read from Exhibit K
- [x] Stage 3-6 sanity checks: all pass

Open (each changes the numbers):

- [ ] SAP: alpha, analysis model (MMRM vs ANCOVA), estimand and handling of rescue aflibercept
- [ ] Numeric PRISM Phase 2b BCVA change and SD (recently diagnosed subgroup)
- [ ] Peer-reviewed aflibercept 2 mg Q8W week-52 BCVA mean and SD in treatment-naive nAMD
- [ ] Cited success value: wet AMD epidemiology, price per eye, uptake, gene therapy and retina comps
- [ ] Otsuka milestone schedule (redacted) and any milestone tied to 4FRONT-1
- [ ] Whether UC Regents IP covers 4D-150 and any sublicense share of Otsuka payments
- [ ] 4D-150-specific patent list and expiries (portfolio expires May 2037 to Sept 2045 before extensions)
- [ ] Q4 2026 ATM usage (FY2026 10-K, March 2027) and effectiveness of the 2026-12-18 S-3
- [ ] CT.gov History of Changes (registry still says 480 ESTIMATED)
- [ ] Timing of the AbbVie/REGENXBIO and Lilly/Adverum Phase 3 readouts

## What would change the view

| Trigger | Direction | Effect |
|---|---|---|
| PRISM or a publication gives a numeric BCVA gap of 0 to -1 letter vs a comparator | More bullish | Supports base or high prior; PoS 60-78% |
| Same data show -3 letters or worse | More bearish | PoS toward 33% or below; price needs $2.5B+ |
| SAP confirms 95% CI | Neutral to bullish | Base holds |
| Competitor gene therapy reads out first with clean data | Bearish | Success value toward $1.0-1.5B |
| Price at or below about $6.60 with no new negative information | Entry zone | EV positive even at a $1.0B success value, base PoS |
| Heavy Q4 2026 ATM use below $9 | Mildly bearish | Supply, plus signal of management's cash view |

## Before risking real capital

1. Get a number for the effect. The effect prior is a 36-point PoS swing and has no source.
2. Build a cited success value. Without it, the trade is a guess on a $1B-to-$3B number that decides whether $9.96 is cheap or 30% too high.
3. Read the 4FRONT-1 rescue criteria. A pass with frequent rescue is not the product the market is paying for.
4. Size for an 89% loss on a single asset with about six months to data.

*This is an analytical model, not investment advice.*
