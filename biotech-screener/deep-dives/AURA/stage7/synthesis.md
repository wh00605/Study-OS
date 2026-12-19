# AURA CoMpass Stage 7: bull vs bear synthesis and self-audit

**Status:** Sensitivity grid. Inputs that drive the answer are analyst ranges, not cited figures. See the self-audit (section 3) before using any number here to size a position.

**Prepared:** 2026-12-19. **Price:** $7.07 (2026-12-18). **Readout (base):** 2027-12-08, about 12 months out.

---

## 1. Where the model stands

| Item | Value | Source |
|---|---:|---|
| Market cap, basic incl. pre-funded | $788m | Stage 5 |
| Net cash 2026-09-30 (cash less all liabilities) | $263m | 10-Q Q3 2026 |
| Enterprise value | $525m | Stage 5 |
| PoS, rule (b) all follow-up to cutoff | 8% / 37% / 71% | Stage 4 (low / base / high) |
| PoS, rule (a) truncated at 65 weeks | 6% / 26% / 53% | Stage 4 |
| Expected analysed events, base | 34 (b) / 24 (a) | Stage 4 |
| Value per share on failure | $0.84 (range $0.56 to $1.18) | Stage 5 |
| Success equity $7.07 implies, base | $2.6B (b) / $3.6B (a) | Stage 5 |
| Success equity $7.07 implies, alpha 0.005 | $4.3B (b) / $7.0B (a) | Stage 6 |
| Break-even PoS at $2B success value | 48% | Stage 5 Table 7 |
| Break-even PoS at $3B success value | 32% | Stage 5 Table 7 |

---

## 2. Bull vs bear: what has to be true

| Driver | Bull case needs | Bear case needs | Public evidence today | Leans |
|---|---|---|---|---|
| **Alpha and sidedness** | 0.025 two-sided or looser (Stage 4 base or high) | 0.005 two-sided, the deck's "Phase 3 trial design" figure | Deck shows both 0.005 ("trial design") and 0.05 ("robustness"); SAP not public | Bear |
| **Follow-up rule** | Rule (b): all follow-up to cutoff counts (~34 events) | Rule (a): each patient capped at week 65 (~24 events) | 10-K "when the last patient completes 15 months" reads like a cutoff date; CT.gov "65 weeks" is ambiguous | Slight bull |
| **Sham progression by week 65** | 40% to 60%; enrolled lesions mostly growing | 20% to 30%; many slow or stable indeterminate lesions | CT.gov inclusion does not require growth; deck says "enriching for documented growth" and stratifies by growth rate; no natural-history paper cited | Unknown |
| **True treatment effect** | HR 0.25 to 0.45 (Phase 2 literal read is ~0.14) | HR 0.55 to 0.75 or inactive | Phase 2: 8/10 vs 2/10 at 12 months, open-label, post hoc dose groups, no sham, 95% CIs 44-97% and 3-56% | Bull, low confidence |
| **Event count** | ≥ 40 events, observed HR hurdle ≥ 0.49 | ≤ 24 events, observed HR must beat 0.32 to 0.40 | No blinded pooled event count disclosed | Unknown |
| **Deck power claim** | Δ is on a scale that makes "93% at P<0.005" true | Claim is wrong or relies on a near-Phase-2 effect | Not reproducible: best Δ20 reading gives 27% at 43/arm; 93% needs 165-215/arm; slide internally inconsistent | Bear |
| **Success equity value** | ≥ $2.6B: about $600m to $800m peak sales, 4,000+ treated patients/yr at $150k | $1.0B to $1.5B: niche orphan, slow uptake | No cited epidemiology, pricing or M&A comps; company pool stated as both ~8,000 and ~11,000 | Unknown, needs work |
| **Clinical adoption** | Ocular oncologists move to treating small and indeterminate lesions early to spare vision | Observation stays standard for indeterminate lesions; confirmed melanomas go to radiation | No head-to-head vs brachytherapy; ~100 US/EU ocular oncologists decide uptake | Bear |
| **Safety and metastasis** | Clean 24-month and registry data; no metastasis imbalance | Any metastasis imbalance from delayed radiation | Phase 2 safety clean (no SAEs, no grade 3-5 related AEs, n=22); no Phase 3 data | Bull, small n |
| **Dilution** | No pre-readout ATM use; raise after success at ≤ 10% discount | ATM used into weakness; large discounted raise | $200m ATM unused to 2026-09-30; runway into 1H 2029; 2026 common count up from 64m to 104m | Neutral |
| **Timing** | Topline in 2H 2027 as guided | Slip into early 2028 | 3 of 9 timing cells fall in Jan 2028; CT.gov primary completion 2027-11-15 | Neutral |
| **Licences and IP** | Inserm Phase 3 milestone small; biologic exclusivity covers early patent expiries | Milestone large | Only disclosed Inserm milestone is €0.01m (IND) | Bull |

### The bull case in one line

Alpha 0.025 or looser, rule (b), sham ≥ 40%, HR ≤ 0.45, and a $2.6B+ success value. Under those, rule (b) power is 50% or higher (Stage 3: sham 40%, HR 0.45 gives 50%; HR 0.35 gives 72%) and $7.07 is fair to cheap.

### The bear case in one line

The SPA alpha is 0.005 (PoS 22%, needs $4.3B), or the success value is $1.0B to $1.5B (EV $3.09 to $4.34 at base PoS). Either one alone makes $7.07 too high by 20% to 55%.

### Asymmetry at $7.07

| | Base (rule b, 37%) | Alpha 0.005 (22%) |
|---|---:|---:|
| EV at $1.5B success | $4.34 | $2.91 |
| EV at $2.0B success | $5.59 | $3.66 |
| EV at $3.0B success | $8.09 | $5.17 |
| Downside on failure | -88% ($0.84) | -88% |
| Upside on success at $2B | +121% ($15.60) | +121% |

Payoff is close to binary. A holder loses about 88% on failure and roughly doubles at a $2B success value. At base PoS that bet is negative EV unless success is worth $2.6B or more.

---

## 3. Self-audit: open assumptions

Each line is an input that moves the answer and is not cited. "Impact" is the swing it causes in the model, where known.

### 3a. Trial design and statistics

| # | Assumption | Status | Used as | Impact | How to close |
|---|---|---|---|---|---|
| A1 | Alpha 0.005 / 0.025 / 0.05, two-sided | My range | Base 0.025 | 22 pts PoS (largest swing) | SAP, SPA letter, FDA briefing docs, or company answer on an earnings call |
| A2 | Rule (a) vs (b) follow-up | My range | Rule (b) primary | 11 pts PoS | SAP; CT.gov results posting after readout |
| A3 | Sham progression by week 65 (20% to 60%, centre 40%) | Unknown | Weighted grid | 9 pts PoS (weights); more if the true value is outside 20-60% | Peer-reviewed natural-history papers on growing small CM / indeterminate lesions; blinded pooled event count from the company |
| A4 | Hazard shape (exponential; Weibull 0.75 / 1.5) | My range, no source | Exponential | 6 pts PoS | Same natural-history papers (look for a plateau or cure fraction) |
| A5 | HR distribution (centre 0.45 to 0.55) | My range | Weighted grid | 15 pts PoS | No public source before readout; Phase 2 24-month registry follow-up would help a little |
| A6 | P(drug inactive) 5% / 15% / 25% | My range | 15% | 8 pts PoS | None before readout |
| A7 | Dropout 5% / 15% / 25% a year | My range, no source | 15% | 8 pts PoS | Company disclosure of retention; CT.gov results |
| A8 | Scan schedule q12w / q24w | Unknown | q12w | 1 pt PoS | Protocol |
| A9 | Actual arm sizes (nominal 43 / 22 / 43) | Unknown | Nominal | Small | Company or CT.gov results |
| A10 | LPI date (2026-06-15 / 07-15 / 08-11) | My range within cited bounds | 07-15 | ≤ 2 pts power | Company disclosure; CT.gov History of Changes |
| A11 | No interim analysis | Treated as boilerplate | Fixed design | Small | SAP |
| A12 | 40 µg arm excluded from all testing | Cited (10-K, deck) | Excluded | None | None needed |
| A13 | Small-event penalty k = 0.1 / 0.25 / 0.4 | My range | 0.25 | 1 pt PoS; Stage 6 fragility table says it is probably too gentle | Judgement; consider k = 0.4 as base |
| A14 | Deck "93% power at Δ20, P<0.005" | Ambiguous, not reproducible | Not used | Credibility only | Ask the company for Δ definition, baseline rate and n |

### 3b. Valuation and capital structure

| # | Assumption | Status | Used as | Impact | How to close |
|---|---|---|---|---|---|
| V1 | Success equity value $500m to $3B | Grid, no source | Solved for | Central | Epidemiology (US and EU incidence of small CM and indeterminate lesions treated per year), net price comps for orphan ophthalmic oncology, M&A comps for single-asset ophthalmic and oncology biotechs post-Phase 3 |
| V2 | Peak-sales multiple 3x to 5x; net price $100k to $250k | My range, no source | Stage 6 commercial bar | Converts $2.6B to 2,000 to 8,000 patients/yr | Same as V1 |
| V3 | Early CM pool ~8,000 vs ~11,000 | Cited, inconsistent (log #10) | Both shown | ±37% on share needed | Ask company; read ClearView/Putnam source if published |
| V4 | Failure value 0.6x / 0.8x / 1.0x net cash | My range, no source | 0.8x | $0.56 to $1.18 | Comps of failed single-asset biotechs trading vs cash |
| V5 | Post-success raise $150m / $250m / $400m at 0% / 10% / 15% discount | My range | $250m at 10% | ~$0.40/share at $1B | Precedent raises after positive Phase 3 at similar caps |
| V6 | Discount rate 0% / 12% / 20% | My range | 12% | $2.3B to $2.8B implied | Judgement |
| V7 | Topline lag 6 / 8 / 12 weeks | My range | 8 weeks | Timing only | Company guidance updates |
| V8 | Burn rate (2026 Q1-Q3 average $29.6m/qtr) | Cited quarters, not a forecast | Average | $10m to $25m cash at readout | FY2026 10-K; 2027 guidance |
| V9 | Option strikes all at WAEP $7.47; Dec-2026 grant strike unknown | Approximation | WAEP | < $0.05/share | Proxy statement or 10-K strike table |
| V10 | Pre-readout ATM use | Cited: $0 through 2026-09-30 | None assumed | 13% to 25% more shares if fully used at $7.07 | FY2026 10-K (March 2027), later 10-Qs |
| V11 | Inserm Phase 3 milestone | Unknown amount | Not deducted | < $0.07/share even at $10m | Inserm agreement exhibit (if filed), or company |
| V12 | Warrant Black-Scholes election in a change of control | Not modelled | None | Small, matters only in an acquisition | Read 2025 common warrant Section 3(e) against a deal price |
| V13 | Regulatory review risk after a statistical win | Not modelled | PoS = statistical win only | Lowers effective PoS by a few points | Precedent for single-trial SPA BLAs; safety database size |

### 3c. Records still to obtain

| Record | Why it matters | Where |
|---|---|---|
| CT.gov History of Changes for NCT06007690 | When enrollment went from ~100 to 108, whether endpoint, time frame, or primary completion moved, whether eligibility tightened on growth | clinicaltrials.gov record history tab (not reachable from this environment's network allowlist; fetch manually) |
| Protocol / SAP | A1, A2, A8, A11, A14 | Not public; may be posted with results or in a publication |
| Natural-history papers | A3, A4 | Peer-reviewed literature on growth of small choroidal melanoma and indeterminate lesions under observation |
| Commercial comps | V1, V2, V3 | Epidemiology papers (Singh et al. 2005 is cited in the deck for nevi prevalence), pricing of orphan ophthalmic and ocular oncology products, M&A precedents |
| FY2026 10-K (expected March 2027) | V8, V10; any updated risk factors or SPA language | SEC EDGAR |

### 3d. Discrepancy log changes from this stage

- **#6 (Phase 2 vs Phase 3 dose):** likely resolved. Deck cohort 6 is "80 µg x 2 lasers QW x 3, 3 cycles" = 720 µg total, and the deck states Phase 3 uses the "same dose, regimen, route of administration". Confirm against protocol.
- **#10 (new, early CM pool):** 10-K FY2025 says ~8,000 US+EU; November 2026 deck says ~11,000/yr on one slide and "Local, early (~8,000)" on another. Same ClearView/Putnam citation. Open.
- **#11 (new, growth requirement):** CT.gov inclusion criteria do not require documented growth; deck says Phase 3 is "enriching for early documented growth" with randomisation stratified by growth rate. Open; bears on A3.
- **#12 (new, deck power claim):** "93% power (Δ20) at P<0.005" and "94% power (Δ30) at P<0.05" cannot both hold for the same trial and baseline; neither reproduces at 43/arm. Open.
