# FDMT 4FRONT-1 Stage 6: hostile short-seller pass

**Status:** Sensitivity grid - pending cited source. No public SAP, no numeric PRISM BCVA result, no peer-reviewed aflibercept control arm in session, no cited commercial comps. Every number below is conditional on those gaps. Computed tables are in `hostile_tables.md` (from `stage6_hostile.py`; checks in `sanity_checks.txt`, all pass).

**Prepared:** 2026-12-19. **Price:** $9.96 (2026-12-18 close, Yahoo via yfinance; matches the screener price).

Each attack gets a verdict: **Lands** (the bull case has no answer from public data), **Partly lands** (real risk, but bounded or already in the model), or **Fails** (weaker than it sounds).

---

## 1. The short thesis in one paragraph

At $9.96 the market pays $721m for 72.4m common-equivalent shares (common plus 16.0m pre-funded warrants; the screener's $562m left the warrants out). Cash and securities were $375.0m at 2026-09-30, so the enterprise value is about $437m for one asset, 4D-150, whose first Phase 3 readout (4FRONT-1, Q2 2027) is a noninferiority test on BCVA that the arm can pass with supplemental aflibercept rescue. A pass does not prove the commercial claim, which is injection-burden reduction, a secondary endpoint. Failure leaves about $1.08 a share. The company has sold Asia-Pacific to Otsuka, filed a $300m ATM the day the stock fell 7.3%, and burns $57m to $70m a quarter with R&D up 41% year on year. The $9.96 price needs a $1.6B post-readout equity value at the model's base PoS; under a skeptical effect prior it needs $2.5B or more.

---

## 2. Attack on the price

### 2a. What $9.96 requires

From Stage 5 Table 6 and Stage 6 H1 (12% a year to 2027-06-15, base raise $300m at a 10% discount):

| PoS basis | PoS | Success equity needed |
|---|---:|---:|
| Base, NI win x clean label | 51% | $1.6B |
| Base, NI win only | 60% | $1.4B |
| Alpha 0.005 | 36% | $2.3B |
| Skeptical true-difference prior (mean -3.1 letters) | 33% | $2.5B |
| Skeptical prior + alpha 0.025 | 29% | $2.8B |
| Full Stage 4 low case | 16% | $5.2B |

Success equity is total equity right after topline, before financing, and includes about $190m of cash. So $1.6B is about $1.4B for the asset after one of two Phase 3 trials, with no BLA filed, a partner owning Asia-Pacific, and two big-pharma-backed gene therapies (AbbVie/REGENXBIO, Lilly/Adverum) in the same race.

**Verdict: Partly lands.** At the base PoS the bar ($1.6B) is not extreme for a positive Phase 3 readout in wet AMD. But the bar moves fast: the effect prior alone swings PoS by 36 points (Stage 4 Table 5), and nothing in the session pins that prior.

### 2b. The downside is almost all of the price

Base failure value is $1.08 a share (net cash at readout x 0.8). The range is $0.58 to $1.67 (H7). That is an 83% to 94% loss. Otsuka can terminate on a failed primary endpoint, 4FRONT-2 would lose most of its value, and the DME Phase 3 rests on the same drug.

**Verdict: Lands.** This is a single-asset binary. Size accordingly.

### 2c. The December 18 tape

The stock fell from $10.74 to $9.96 (-7.3%) on 2.06m shares, about twice the month's typical volume, on the day the company filed a new S-3 and a $300m ATM prospectus (Amendment No. 1 to the Leerink Sales Agreement). Supply is coming before the readout.

**Verdict: Partly lands.** Real supply pressure. But see 5c: sales at or near fair value do not destroy value per share.

---

## 3. Attack on the endpoint

### 3a. Noninferiority with rescue is an easy test that proves little

The primary endpoint is BCVA change at week 52, noninferiority within 4.5 letters (FDA) of aflibercept 2 mg Q8W. Inclusion requires "demonstrated clinical response to aflibercept and functional stability" (CT.gov). The 4D-150 arm can receive supplemental aflibercept (CT.gov secondary endpoints count "aflibercept injections after Week 4" in the 4D-150 arm). So a 4D-150 patient whose expression is weak gets rescued with the comparator drug, and the BCVA test still passes.

The commercial case is burden reduction (PRISM 2-year: 78% overall, 87% recently diagnosed, against a **projected** 12.0 injections, not a randomized arm). In 4FRONT-1 that is a secondary endpoint.

**Verdict: Lands, on value not on PoS.** Rescue raises the chance of a statistical win and lowers what a win proves. A "win" with 4D-150 patients averaging 3 to 4 rescue injections a year would pass the primary and disappoint the market. The model haircuts this only through the unsourced 85% "clean label" factor.

### 3b. No number for the effect

Filings describe PRISM BCVA only as "maintenance" (10-K FY2025; 8-K 2026-07-20). There is no numeric BCVA change, no confidence interval, and no randomized comparison. Stage 4's base prior (mean true difference -1.9 letters) is an analyst range. Move it to the skeptical prior (mean -3.1) and PoS drops from 60% to 38%.

**Verdict: Lands.** The largest swing in the model has no source.

### 3c. Alpha

The SAP is not public. A 95% CI (two-sided 0.05) is the usual NI convention. At 0.025 the base PoS is 54%; at 0.005 it is 42%.

**Verdict: Partly lands.** 18-point swing, smaller than the effect prior, and 0.05 is the convention.

### 3d. The power claim is consistent

The company's "~90% power at 4 letters with 480 per trial" back-solves to an SD of about 12.8 letters at a true difference of 0, 10% dropout and a 95% CI; that SD then gives 95% power at 4.5 letters, matching ">90%". 4FRONT-1 over-enrolled to 523. Unlike the AURA deck, the power claim reproduces.

**Verdict: Fails.** But note the claim assumes a true difference of 0; it says nothing about whether 0 is right.

---

## 4. Attack on the "thin 1.3-month runway margin"

### 4a. The 1.3 months is a screener error

The screener used cash $39.1m plus current marketable securities $267.9m = $307.0m. The balance sheet also has $68.0m of long-term marketable securities (10-Q Q3 2026). On $375.0m:

| Model | Months | Margin vs 15.0 required |
|---|---:|---:|
| A. Latest quarter burn ($56.7m) | 19.8 | +4.9 |
| B. TTM ex the $85m Otsuka upfront ($62.8m/qtr) | 17.9 | +2.9 |
| C. Stress: worst 2026 quarter ($70.0m) | 16.1 | +1.1 |
| Screener as run (latest quarter, $307m) | 16.2 | +1.3 |

Company guidance: cash plus expected Otsuka payments fund operations "at least into the second half of 2028" (8-K 2026-11-12).

**Verdict: Fails as stated.** The margin is 2.9 to 4.9 months on the screener's own definitions.

### 4b. But burn is rising and the runway ends soon after the readout

R&D rose 41% year on year in Q3 2026 ($69.8m). 4SIGHT (DME, N=514) started dosing in September 2026 and 4FRONT-2 completed randomization in August. GAAP opex was $85.4m in Q3. At $75m a quarter, cash runs out around 2027-12-30, 6.5 months after the base readout (H2). The going-concern language covers only "at least one year" from November 2026.

**Verdict: Partly lands.** No forced raise before data. A raise after data is certain either way: on success to fund 4FRONT-2, the BLA and launch; on failure, a wind-down or reverse merger. Stage 5 already assumes a $300m post-success raise.

---

## 5. Attack on Hercules and dilution

### 5a. Covenants

$20.0m is drawn. The minimum cash covenant starts only after total advances exceed $25m (Exhibit K, "Initial Minimum Cash Test Date"). If the company draws Tranche 1B ($30m, available to 2027-06-15), the test starts 2028-01-01 at 50% of about $52m of obligations, about $26m, and is waived on any day market cap is at least 7x obligations (about $363m, $5.01 a share). Performance covenants apply only after FDA approval and $75m drawn. Interest-only runs to 2028-12-01 even if no milestone is met.

**Verdict: Fails.** The covenant risk is small and far off. The screener's flag ("can apply no earlier than 2028-01-01") overstated it: at $20m drawn it never applies.

### 5b. The loan is built around a post-readout equity raise

Tranche 2A ($12.5m) needs 4FRONT-1 data that supports the target product profile **and** either a qualified equity raise of a redacted size or a market cap test after topline. Tranche 2B needs both trials plus a raise or market cap test before 2027-12-15. The lender's own structure assumes the company sells stock after a good readout. The loan is senior secured on all assets, with limits on debt, liens, investments and M&A.

**Verdict: Partly lands.** Confirms the post-success raise in Stage 5; it does not add risk beyond it. The extra tranches are small ($12.5m to $25m) next to a $300m raise.

### 5c. The $300m ATM

At $9.96, $300m is 30.1m new shares, 29% of the post-sale count; at $6.00 it would be 40% (H4). In 9M 2026 the company sold 3.52m shares for $31.6m net. Share count barely moved between 2026-09-30 (56,374,519) and 2026-11-09 (56,379,402). The new S-3 needs SEC effectiveness: the amendment deletes the well-known seasoned issuer language.

Selling $50m at $9.96 before readout moves base failure value from $1.08 to $1.50 and the $2B success value from $24.46 to $23.65 (Stage 5). Pre-readout sales near fair value raise the failure floor and trim the upside; they are close to value-neutral.

**Verdict: Partly lands.** Dilution is real; destruction of value per share is not, unless sales happen well below fair value.

### 5d. Pre-funded warrants

16.0m pre-funded warrants ($0.0001 strike) sit with RA Capital, BVF and others; RA Capital and BVF swapped 6.6m common shares for warrants in January 2026. Blockers start at 4.99% or 9.99%, adjustable to 19.99% on 61 days' notice. The screener's market cap excluded them. They are economically common stock and are counted in every Stage 5 figure.

**Verdict: Fails as a dilution risk (already counted). Lands as a data point:** the headline $562m market cap understated the real one by 22%.

---

## 6. Attack on Otsuka economics

- **What 4DMT received:** $85.0m upfront (2025), clinical cost sharing ($10.7m of revenue in 9M 2026, $4.1m in Q3; about $29.3m of variable consideration on started trials), up to $335.5m of regulatory and commercial milestones, and tiered double-digit royalties in the Otsuka Territory.
- **What 4DMT gave up:** all of Japan, Korea, China, Australia and other Asia-Pacific markets. If Asia-Pacific is 10% to 20% of global sales (unsourced), the carve-out removes about 4% to 14% of global asset value net of royalties (H5).
- **Who carries the cost:** 4DMT runs and pays for the global Phase 3s and the local Asia-Pacific trials, with partial cost sharing. 4DMT also must manufacture supply at cost plus margin.
- **Walk-away right:** Otsuka may terminate country by country for convenience, for safety, or "the failure of certain of the Company's related clinical trials to achieve their primary endpoints" (10-Q Q3 2026 Note 6).
- **UC Regents:** the UC licence carries a "mid-teens to mid-twenties" percent share of sublicense consideration. The filings do not say whether 4D-150 uses UC-licensed IP or whether any share of the $85m upfront was owed. No liability is recorded. Open item.

**Verdict: Partly lands.** The deal is a fair-looking partial monetization that the market already knows about. The bear points are that milestones are back-ended and redacted, Otsuka can leave on failure, and an undisclosed UC share could take 15% to 25% of partner payments.

---

## 7. Attack on wet AMD commercial competition

Competitors named in the 10-K: ABBV-RGX-314 (AbbVie/REGENXBIO, subretinal Phase 3), Ixo-Vec (Adverum, now part of Lilly, intravitreal Phase 3), sustained-release TKIs from EyePoint and Ocular Therapeutix, Kodiak's conjugates, and marketed EYLEA, EYLEA HD, VABYSMO, LUCENTIS and SUSVIMO.

The bear case, with unsourced reasoning flagged:

1. **Two gene therapies backed by large pharma companies are in Phase 3 in the same indication.** A first-to-file or better-tolerated competitor sets the price and the retina-specialist narrative. (Cited: names and stages from the 10-K. Unsourced: relative timing.)
2. **Long-acting biologics have raised the bar.** EYLEA HD and VABYSMO already extend dosing intervals, so the burden-reduction gap a one-time therapy must beat is narrower than the 12-injection Q8W comparator in 4FRONT. (Unsourced in session; analyst knowledge.)
3. **One-time and irreversible.** Retina specialists treating elderly patients may wait for long-term safety. PRISM has 71 patients at the Phase 3 dose; IOI was 2.8% early, with steroid prophylaxis used in nearly all patients.
4. **Aflibercept biosimilars** will pressure the price of the comparator class. (Unsourced in session.)

Effect on value (H6, base PoS 51%): EV is $12.21 (+23%) at a $2.0B success value, $9.44 (-5%) at $1.5B, $6.64 (-33%) at $1.0B. Under the skeptical prior it is negative below $2.5B.

**Verdict: Lands as an unanswered question.** No cited peak-sales, pricing or comp data exist in the repo, so the success value is a grid. Competition is the main reason a bear would put success at $1.0B to $1.5B.

---

## 8. Smaller points

| Attack | Verdict | Note |
|---|---|---|
| CT.gov still shows 480 ESTIMATED vs 523 randomized | Fails | Registry lag; company 8-K is explicit. |
| NCT06864988 might not be 4FRONT-1 | Fails | Hercules Exhibit K names it. Screener flag resolved. |
| 4FRONT-2 (H2 2027) must also win | Partly lands | Two trials are the registration package; a 4FRONT-1 win de-risks 4FRONT-2 but does not finish it. Already inside the success value. |
| Readout slips past Q2 2027 | Partly lands | Last randomization March 2026 + 52 weeks puts data cleanly in Q2. A slip is a mild negative; cash covers it. |
| Q4 2026 ATM sales unknown | Partly lands | Visible only in the FY2026 10-K (March 2027). |

---

## 9. Where the hostile pass leaves the trade

1. Two screener flags were wrong in the bear's favour: runway margin (1.3 to 2.9-4.9 months) and the Hercules covenant (not active at $20m).
2. Two attacks land and are not modelled away: the effect prior has no source, and a rescue-assisted NI win may not support the commercial story.
3. The price needs about a $1.6B success value at base PoS. That is defensible but unproven. Under the skeptical prior it needs $2.5B.

Stage 7 carries these into the verdict.
