# AURA CoMpass Stage 6: hostile short-seller pass

**Status:** Sensitivity grid. No cited natural-history sham hazard, no public SAP, no cited commercial inputs. Every number below is conditional on those gaps. Computed tables are in `hostile_tables.md`, produced by `stage6_hostile.py` (checks in `sanity_checks.txt`, all pass).

**Prepared:** 2026-12-19. **Price:** $7.07 (2026-12-18 close, user input).

Each attack gets a verdict: **Lands** (the bull case has no answer from public data), **Partly lands** (real risk, but bounded or already in the model), or **Fails** (the attack is weaker than it sounds).

---

## 1. The short thesis in one paragraph

At $7.07 the market pays $788m (basic, incl. pre-funded) for a company with about $263m of net cash at 2026-09-30 and a single binary readout in about 12 months. The Stage 5 model says that price needs a $2.6B post-readout equity value at a 37% probability of a statistical win. That 37% rests on an analyst-chosen sham progression rate with no cited source, an analyst-chosen alpha of 0.025 when the company's own deck labels P<0.005 as the "Phase 3 trial design", and an assumption that all follow-up to the data cutoff counts. Move the alpha to the deck's number and the implied success value rises to $4.3B. Failure leaves about $0.84 a share. The trial has about 34 expected events; 2 or 3 events landing in the other arm decide the outcome.

---

## 2. Attack on the price: $7.07 and the $2.6B implied success value

### 2a. The expected value is below the price at every success value under $2.6B

From Stage 5 Table 5a (rule b, base PoS 37%, 12% discount, base raise):

| Success equity | EV per share today | vs $7.07 |
|---:|---:|---:|
| $1.0B | $3.09 | -56% |
| $1.5B | $4.34 | -39% |
| $2.0B | $5.59 | -21% |
| $3.0B | $8.09 | +14% |

The bull needs a success value of at least $2.6B to break even, at the model's own base PoS.

**Verdict: Lands.** This is the central problem. The model has no cited basis for any success value, and $2.6B is a large number for the commercial evidence on file.

### 2b. What $2.6B requires commercially

Subtract base cash at readout ($156m) to get about $2.44B of asset value. Convert at a peak-sales multiple of 3x to 5x (my range, no source) and a net price per treatment course of $100k to $250k (my range, no source):

| Multiple | Peak sales needed | Patients/yr at $150k | Share of 8,000 (10-K) | Share of 11,000 (deck) |
|---:|---:|---:|---:|---:|
| 3x | $812m | 5,412 | 68% | 49% |
| 4x | $609m | 4,059 | 51% | 37% |
| 5x | $487m | 3,247 | 41% | 30% |

At $150k a course and a 4x multiple, bel-sar needs about 4,000 treated patients a year across the US and EU. That is half of the company's own ~8,000 "early choroidal melanoma" figure (10-K FY2025), or 37% of the ~11,000/yr in the November 2026 deck.

Three problems with that pool:

1. **The two company figures disagree.** The 10-K says ~8,000 early CM patients in the US and Europe; the November 2026 deck says ~11,000/yr early CM on one slide and "Local, early (~8,000)" on another. Both cite the same ClearView/Putnam analysis. New discrepancy log item #10.
2. **The pool includes indeterminate lesions.** The 10-K defines early CM as "small choroidal melanoma and/or indeterminate lesions". The standard approach to an indeterminate lesion that is not growing is observation. A treatment pool built from lesions that doctors currently watch is a pool doctors have to be persuaded to treat.
3. **The call point is small.** The deck counts ~100 ocular oncologists in the US and EU. Few prescribers make for cheap launch costs but also a slow, opinion-led adoption curve where a handful of centres decide uptake.

**Verdict: Lands.** The success value needs majority share of a pool whose size the company itself states two ways, and whose lower-risk half is untreated today by choice.

### 2c. Hostile PoS stacks and what the price then implies

| Hostile scenario | Rule (b) PoS | Success equity $7.07 implies | Rule (a) PoS | Implied (a) |
|---|---:|---:|---:|---:|
| Base (Stage 4) | 37% | $2.6B | 26% | $3.6B |
| Design alpha is 0.005 | 22% | $4.3B | 13% | $7.0B |
| Slow natural history (low sham weights) | 32% | $2.9B | 22% | $4.3B |
| Weaker drug (low HR weights) | 29% | $3.3B | 20% | $4.6B |
| Alpha 0.005 + slow natural history | 18% | $5.2B | 10% | $9.1B |
| Alpha 0.005 + slow NH + weaker drug | 13% | $7.2B | 7% | $12.8B |
| Full Stage 4 low case | 8% | $11.7B | 6% | $16.8B |

At $4.3B (deck alpha alone) and 4x, bel-sar needs about $1.0B peak sales, which is 86% of the 8,000 pool at $150k a course.

**Verdict: Lands, if the deck's "trial design P<0.005" is the SPA alpha.** This one disclosure is the largest single swing in the model (22-point PoS swing, Stage 4 Table 4a).

---

## 3. Attack on the endpoint: 15 months / 65 weeks, time to progression

### 3a. Surrogate, short, and measured against a sham that gets rescued

The primary endpoint is time to tumour growth (thickness +0.5 mm or LBD +1.5 mm) at 65 weeks. Sham progressors receive standard-of-care radiotherapy as rescue (10-K, Phase 3 section). So CoMpass compares bel-sar against observation with rescue on growth. It does not test:

- metastasis or survival, the outcomes that matter for a melanoma;
- vision against plaque brachytherapy (the comparison the commercial story rests on is a retrospective matched natural-history study of Phase 1b/2 IVT patients, per the 10-K, not a randomised comparison);
- durability past 15 months (24-month follow-up exists but the primary analysis is at 15 months).

FDA agreed the design under an SPA, so the surrogate is accepted for approval purposes. The risk is clinical: an ocular oncologist choosing between a single radiation treatment (plaque placed and removed in two surgeries) with a long published track record and a 9-visit, 3-cycle in-office injection regimen with 15 months of controlled data.

**Verdict: Partly lands.** Not a regulatory problem under the SPA. A real adoption problem, and it bears directly on 2b.

### 3b. Delaying definitive treatment in a melanoma

Every patient who fails bel-sar has had radiation delayed by the time it took to see growth. If the 24-month or registry data show any imbalance in metastasis, the label and adoption suffer, and the trial is far too small to rule a modest imbalance out. No public data on metastasis in the bel-sar arms exist yet.

**Verdict: Partly lands.** Low probability, high impact, not priced in the model (Stage 4 PoS is a statistical win only).

### 3c. 65 weeks vs "15 months" vs the data cutoff

65 weeks is 15.0 months, so the timepoint discrepancy (log #2) is resolved. The open question is rule (a) vs rule (b). The 10-K says endpoints compare arms "when the last patient completes 15 months of follow up". That is a cutoff date, which favours rule (b) (all follow-up to cutoff). But the CT.gov time frame "65 weeks" could also mean each patient is assessed to week 65 only. Rule (a) cuts PoS from 37% to 26% and raises the implied success value from $2.6B to $3.6B.

**Verdict: Partly lands.** The model already runs both. The SAP would settle it.

---

## 4. Pressure test of the unverified gaps

### 4a. No natural-history sham hazard

Every PoS figure depends on how many sham patients progress by week 65. The grid runs 20% to 60% with base weight centred on 40%. No peer-reviewed source is cited.

The hostile reading of the filings:

- CT.gov inclusion criteria require only "clinical diagnosis of primary indeterminate lesion or small choroidal melanoma". Documented growth is not an inclusion criterion on the registry.
- The deck says Phase 3 is "enriching for early documented growth" and randomisation is "stratified by growth rate". Stratifying by growth rate implies some enrolled lesions have low or no documented growth.
- In Phase 2, 100% of the therapeutic group had documented growth vs 86% of all participants.

If a meaningful fraction of the 108 are slow or non-growing indeterminate lesions, the sham hazard falls, events fall, and power falls. The "slow natural history" stack takes rule (b) PoS from 37% to 32% on its own.

**Verdict: Lands.** Unfalsifiable from public data until either a natural-history paper is cited or the company discloses blinded pooled events.

### 4b. The deck's "93% power at Δ20, P<0.005" claim

Reading Δ as a percentage-point gap in 15-month tumour control, with 43 vs 43 analysed, everyone followed to week 65 and no dropout (generous to the company):

| Sham control | Bel-sar control | Δ | HR | Events | Log-rank power at P<0.005 | n/arm needed for 93% |
|---:|---:|---:|---:|---:|---:|---:|
| 20% | 40% | 20 | 0.57 | 60 | 27% | 165 |
| 40% | 60% | 20 | 0.56 | 43 | 19% | 215 |
| 60% | 80% | 20 | 0.44 | 26 | 24% | 178 |
| 20% | 50% | 30 | 0.43 | 56 | 63% | 80 |
| 20% | 80% | 60 | 0.14 | 43 | 100% | 19 |

No reading of Δ20 gets past 27% power at P<0.005 with 43 per arm. Power of 93% needs 165 to 215 analysed per arm. The slide is also internally inconsistent: it claims 93% at Δ20 and P<0.005, and 94% at Δ30 and P<0.05. A smaller effect at a stricter alpha needs far more information than a larger effect at a looser one, not the same amount. The two lines cannot describe the same trial on the same baseline.

Only the "Actual data (Δ60) >99% power" line reproduces, and Δ60 is the Phase 2 open-label post hoc split (80% of 10 vs 20% of 10), which compares a 3-cycle group against a low-dose group, not against sham. Exact 95% intervals: 8/10 is 44% to 97%; 2/10 is 3% to 56%.

Possible charitable readings: Δ is defined on another scale (e.g. relative risk reduction or growth-rate units), or the power was computed for a different sample size, or "Δ20" means the effect shrinks by 20 points from Phase 2 (i.e. still a Δ40 trial). None of these is stated.

**Verdict: Lands.** "Highly powered for success" (deck headline) is not reproducible from disclosed design parameters. Either the effect assumption is near the Phase 2 Δ60, or the deck is wrong. Both are bad for a short-dated binary.

### 4c. About 34 expected events under rule (b), about 24 under rule (a)

| Analysed events | HR hurdle, α 0.025 | Max bel-sar events to win (α 0.025) | HR hurdle, α 0.005 | Max bel-sar events to win (α 0.005) |
|---:|---:|---|---:|---|
| 24 | 0.40 | 6 of 24 | 0.32 | 4 of 24 |
| 34 | 0.46 | 10 of 34 | 0.38 | 8 of 34 |
| 48 | 0.52 | 15 of 48 | 0.44 | 13 of 48 |

(1:1 analysed arms, log-rank and exact binomial approximations.)

At 34 events and α 0.025, the trial wins if bel-sar has 10 or fewer of the 34 events and loses at 11. At α 0.005 the line is 8 of 34. Progression is a 0.5 mm thickness change on ultrasound read by a central reader. A couple of borderline measurements re-adjudicated, or two dropouts in the wrong arm, move the result across the line. With 24 events (rule a) the observed HR must beat 0.40, a drug effect bigger than anything in the Stage 4 base weights' centre (0.45 to 0.55).

**Verdict: Lands.** Small-event fragility is real and partly captured by the Stage 4 penalty, which only cost 1 point of PoS. The penalty is probably too gentle.

### 4d. No public SAP or endpoint hierarchy

Unknown: alpha and sidedness, rule (a) vs (b), how dropouts and rescue are handled, whether the 40 µg arm can contribute anything, whether the composite secondary is tested hierarchically, how interval-censored scans are dated, and how stratification by growth rate enters the test. The SPA exists but its terms are not public.

**Verdict: Lands as an uncertainty, not as a direction.** Most unknowns cut both ways. The alpha does not: the only "design" alpha the company has shown is 0.005.

### 4e. Dilution: $200m ATM and the post-success raise

Facts on file:

- Common shares went from 64.15m (10-K cover, 2026-03-24) to 104.07m (10-Q cover, 2026-11-04), mostly from the May 2026 offering of 46.1m shares at $6.00 plus 3.8m pre-funded warrants at $5.64.
- A new $200m Jefferies ATM was signed 2026-08-11. Nothing was sold under it through 2026-09-30.
- After success, Stage 5 base assumes a $250m raise at a 10% discount: about 35m new shares at a $1B success value, about 12m at $3B, about 73m at $500m.

Pre-readout ATM arithmetic:

| Sale price | $100m | $200m |
|---:|---:|---:|
| $5.00 | 20.0m shares (18%) | 40.0m (36%) |
| $7.07 | 14.1m (13%) | 28.3m (25%) |

The hostile case: management has shown it will raise before data, has a fresh $200m ATM, and the 10-K cover shows the share count nearly doubled in 2026.

The counter: runway guidance is into 1H 2029, past the readout, so the company does not need the ATM before data. And selling at $7.07, when the base model's expected value is $3 to $6, is accretive to existing holders in expected-value terms. The cost is supply pressure on the price, not loss of value per share.

**Verdict: Partly lands.** The post-success raise is real and already in the model. Pre-readout ATM use is a price-pressure risk more than a value risk. Watch the 10-K for FY2026 (expected March 2027) for ATM sales in Q4.

### 4f. Undisclosed Inserm Phase 3 milestone

The 10-Q says Phase I, II and III milestones are "based on receiving a final report and achieving the primary endpoints"; Phase I and II have been achieved, and the company recorded no milestone expense in the first nine months of 2026. The only disclosed Inserm milestone amount is the IND milestone of €0.01m. Royalty on sublicense is low- to mid-single-digit with anti-stacking.

**Verdict: Fails.** The disclosed scale of this agreement points to a small milestone. Even $10m would move success value per share by under $0.07 at base. Worth closing for completeness, not a thesis driver.

### 4g. Clinical adoption: bel-sar vs plaque brachytherapy and watch-and-wait

The bull story is "vision-sparing frontline therapy". The hostile points:

1. **Against radiation:** brachytherapy is a single treatment course with decades of local-control data (published long-term control is high; citation needed in this repo). Bel-sar is 3 cycles of dosing on days 1, 8 and 15 (9 in-office dosing visits, each a suprachoroidal injection procedure plus laser; the deck shows two injections 30 minutes apart per procedure), with 80% control at 12 months in 10 patients. A patient with a confirmed growing small melanoma may prefer the procedure with the longer record, and the trial does not compare against it.
2. **Against observation:** for indeterminate lesions, observation until documented growth is standard. Bel-sar asks doctors to treat earlier. The CoMpass sham arm is that observation strategy with rescue, so a win does show bel-sar beats observation on time to growth. It does not show that treating earlier changes metastasis, which is what would move practice.
3. **Failures still get radiation.** At 80% control, 1 in 5 treated patients goes on to radiotherapy anyway, after an extra procedure series.
4. **Safety database is small.** About 65 bel-sar patients in CoMpass (43 high dose + about 22 low dose) plus 22 in Phase 2. The SPA covers design, not the size of the safety database FDA will accept.

**Verdict: Lands on commercial value, not on PoS.** This is the main reason a $1B to $1.5B success value (where $7.07 is overpriced by 39% to 56%) is as defensible as $2.6B.

---

## 5. Attacks that fail or are weaker than they look

- **Patent cliff (NIH 2028, Inserm 2029).** Bel-sar is a biologic. US reference-product exclusivity runs 12 years from approval (BPCIA; statutory, not cited in this repo), plus orphan exclusivity. Early patent expiries do not matter much. **Fails.**
- **40 µg arm wastes patients.** It is there for masking and excluded from the analysis. Costs about 22 patients of power, already modelled. **Fails as new information.**
- **Phase 2 vs Phase 3 dose (log #6).** The deck's Phase 2 cohort 6 is "80 µg x 2 lasers QW x 3, 3 cycles", total 720 µg, and the deck says Phase 3 uses the "same dose, regimen, route of administration". So "80 µg" is the per-injection dose and 720 µg is the 9-dose total. Likely resolved; confirm against the protocol. **Fails.**
- **Interim analysis surprise.** None disclosed; 10-K describes a fixed analysis at last patient 15 months. **Fails.**
- **Cash runway.** Guided into 1H 2029; Stage 5 base burn puts cash-out at 2029-04. No financing is forced before the readout. **Fails.**

## 6. Timing attack

Base readout in the Stage 5 model is 2027-12-08 (LPI 2026-07-15 + 65 weeks + 8 weeks). Three of the nine timing cells fall in January 2028, after the "2H 2027" guidance. CT.gov lists primary completion 2027-11-15, which implies topline in late December 2027 or January 2028 with a normal lag. A slip of a few weeks is not a thesis issue, but a holder paying a 12% annual cost of capital carries a binary with a non-trivial chance of slipping into a new year.

**Verdict: Partly lands.** Small.

## 7. Scorecard

| # | Attack | Verdict | Model impact |
|---|---|---|---|
| 2a | $7.07 > EV unless success value ≥ $2.6B | Lands | Central |
| 2b | $2.6B needs ~40-70% share of a disputed pool | Lands | Central |
| 2c | Deck alpha 0.005 → PoS 22%, implied $4.3B | Lands (if confirmed) | -15 pts PoS |
| 3a | Surrogate endpoint; no head-to-head vs radiation | Partly lands | Commercial |
| 3b | Metastasis risk from delayed definitive therapy | Partly lands | Tail risk |
| 3c | Rule (a) vs (b) unresolved | Partly lands | -11 pts PoS |
| 4a | No sham hazard; growth not required on CT.gov | Lands | -5 pts PoS (slow NH alone) |
| 4b | 93%/Δ20/P<0.005 not reproducible; slide inconsistent | Lands | Credibility |
| 4c | 34 events; 1 event flips the result | Lands | Fragility |
| 4d | No SAP | Lands as uncertainty | Both ways |
| 4e | ATM and post-success raise | Partly lands | Already modelled |
| 4f | Inserm milestone | Fails | < $0.07/share |
| 4g | Adoption vs brachytherapy and watch-and-wait | Lands on value | Success value |
| 5 | Patents, 40 µg arm, dose, interim, runway | Fail | None |
| 6 | Readout could slip into 2028 | Partly lands | Small |

**Bottom line of the hostile pass:** the short case does not need the trial to fail. It needs only one of two things: the SPA alpha to be 0.005, or the success value to be below about $2.6B. The public record cannot rule out either.
