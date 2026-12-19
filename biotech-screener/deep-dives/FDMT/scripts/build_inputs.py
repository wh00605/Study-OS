"""Stages 1-2: build inputs.json for FDMT / 4FRONT-1 (NCT06864988).

Every value carries source_doc, locator, quote and a status:
  Cited       - read directly from a document in this folder
  Computed    - arithmetic on Cited values (formula given)
  Assumption  - unsourced sensitivity value (label says so)
Run: python3 -I scripts/build_inputs.py
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
Q3 = "10-Q Q3 2026 (0001193125-26-458477)"
Q2 = "10-Q Q2 2026 (0001193125-26-349173)"
Q1 = "10-Q Q1 2026 (0001193125-26-211939)"
K = "10-K FY2025 (0001193125-26-114075)"
PR = "8-K 2026-11-12 Ex 99.1 Q3 2026 results (0001193125-26-458394)"
CT = "ClinicalTrials.gov API v2 NCT06864988_full.json (data timestamp 2026-12-18T10:00:05)"
HERC = "Loan and Security Agreement, Hercules Capital, 10-Q Q2 2026 Ex 10.1 (0001193125-26-349173)"
S3 = "S-3 filed 2026-12-18 (0001193125-26-503294)"


def inp(name, value, units, source_doc, locator, quote, status="Cited", **kw):
    d = {"name": name, "value": value, "units": units, "source_doc": source_doc, "locator": locator,
         "quote": quote, "status": status}
    d.update(kw)
    return d


cash, sti, lti = 39.104, 267.885, 68.044
liquidity = round(cash + sti + lti, 3)
q = {"2025Q4": 28.551, "2026Q1": -68.125, "2026Q2": -69.999, "2026Q3": -56.711}
ttm = round(sum(q.values()), 3)
ttm_ex = round(ttm - 85.0, 3)
import datetime as _dt
required = round((_dt.date(2027, 6, 30) - _dt.date(2026, 9, 30)).days / 30.4375 + 6, 2)  # 14.97: balance date to registry primary completion (end of 2027-06) + 6 months

def rw_raw(liq, burn_q):
    return liq / (abs(burn_q) / 3.0)


def rw(liq, burn_q):
    return round(rw_raw(liq, burn_q), 1)

runway = {
    "balance_date": "2026-09-30",
    "required_months": required,
    "required_months_rule": "months from balance date to readout (registry primary completion 2027-06, taken as 2027-06-30) plus 6 months; screener Stage 3 rule",
    "liquidity_usd_m": {"cash": cash, "marketable_current": sti, "marketable_long_term": lti, "total": liquidity,
                        "screener_basis_cash_plus_current_only": round(cash + sti, 3)},
    "quarterly_operating_cash_flow_usd_m": q,
    "quarterly_ocf_sources": {
        "2026Q1": f"{Q1} cash flow statement: Net cash used in operating activities (68,125)",
        "2026Q2": f"{Q2} cash flow statement: six-month (138,124) less Q1 (68,125)",
        "2026Q3": f"{Q3} cash flow statement: nine-month (194,835) less six-month (138,124)",
        "2025Q4": f"{K} FY2025 operating cash flow less 9M 2025 (137,633, {Q3} comparative column); includes $85.0m Otsuka upfront",
    },
    "models": [
        {"model": "A. Latest quarter (Q3 2026), screener definition, corrected liquidity", "burn_per_q": 56.711,
         "liquidity": liquidity, "months": rw(liquidity, 56.711), "margin": round(rw_raw(liquidity, 56.711) - required, 1), "status": "Computed"},
        {"model": "B. Trailing four quarters excluding the one-off $85.0m Otsuka upfront, corrected liquidity", "burn_per_q": round(abs(ttm_ex) / 4, 3),
         "liquidity": liquidity, "months": rw(liquidity, abs(ttm_ex) / 4), "margin": round(rw_raw(liquidity, abs(ttm_ex) / 4) - required, 1), "status": "Computed"},
        {"model": "C. Stress: worst 2026 quarter (Q2, $70.0m), corrected liquidity", "burn_per_q": 69.999,
         "liquidity": liquidity, "months": rw(liquidity, 69.999), "margin": round(rw_raw(liquidity, 69.999) - required, 1), "status": "Computed"},
        {"model": "Screener A (as run): latest quarter on cash + current securities only", "burn_per_q": 56.711,
         "liquidity": round(cash + sti, 3), "months": rw(cash + sti, 56.711), "margin": round(rw_raw(cash + sti, 56.711) - required, 1), "status": "Computed (reproduces screener 16.2 / 1.3)"},
        {"model": "Screener B (as run): TTM incl. Otsuka upfront on cash + current securities only", "burn_per_q": round(abs(ttm) / 4, 3),
         "liquidity": round(cash + sti, 3), "months": rw(cash + sti, abs(ttm) / 4), "margin": round(rw_raw(cash + sti, abs(ttm) / 4) - required, 1), "status": "Computed (reproduces screener 22.2)"},
    ],
    "company_guidance": {"value": "into the second half of 2028", "source_doc": PR, "locator": "Cash Position",
                         "quote": "existing cash, cash equivalents and marketable securities, and expected payments under our collaboration agreement with Otsuka ... will be sufficient to fund our operating expenses and capital expenditure requirements at least into the second half of 2028"},
    "going_concern_language": {"source_doc": Q3, "locator": "Note 1 Liquidity",
                               "quote": "sufficient for the Company to fund planned operations for at least one year from the issuance date of these condensed financial statements"},
    "debt_due_before_readout_usd_m": 0.0,
    "note": "Hercules principal is interest-only until the Amortization Date (2028-12-01 if no milestone is met); nothing is due before readout. Debt not deducted in models A-C; Stage 5 deducts it at readout.",
}

inputs = [
    inp("trial_id_match", "NCT06864988 = 4FRONT-1", "n/a", HERC, "Exhibit K, definition of 4FRONT-1",
        "“4FRONT-1” means Borrower’s phase 3 clinical trial ... clinicaltrials.gov identifier #NCT06864988",
        note="Resolves the screener's inferred match (Stage 4 flag). 4FRONT-2 = NCT07064759, same exhibit."),
    inp("n_randomized", 523, "patients", PR, "Recent Highlights, 4FRONT-1",
        "Enrollment completed in February 2026 and randomization completed (N=523) in March 2026; topline data expected in Q2 2027",
        population="All randomised, treatment-naive MNV secondary to nAMD, North America"),
    inp("n_registry", 480, "patients (ESTIMATED)", CT, "designModule.enrollmentInfo", "count = 480, type = ESTIMATED",
        note="Registry not updated to actual; see discrepancy log #3"),
    inp("randomization_ratio", [1, 1], "4D-150 : aflibercept", K, "Item 1, 4FRONT Global Phase 3 Registration Program",
        "Target enrollment per study is 480 patients randomized 1:1 to 4D-150 or the aflibercept comparator arm"),
    inp("primary_endpoint", "Mean change from baseline in BCVA ETDRS letter score at Week 52; noninferiority of 4D-150 3E10 vg/eye vs aflibercept 2 mg Q8W",
        "letters", f"{CT}; {K}", "outcomesModule.primaryOutcomes; Item 1 4FRONT section",
        "Mean change from baseline in BCVA ETDRS letter score at Week 52 / primary endpoint of BCVA noninferiority of 4D-150 3E10 vg/eye to aflibercept 2mg Q8W at 52 weeks"),
    inp("ni_margin", {"fda": 4.5, "ema_pmda": 4.0}, "ETDRS letters", f"{K}; 8-K 2025-12-10 (0001193125-25-314167)",
        "Item 1 4FRONT section; Item 8.01",
        "approximately 90% power with a noninferiority margin of 4 letters as aligned with the Japan Pharmaceuticals and Medical Devices Agency and EMA and over 90% power with a noninferiority margin of 4.5 letters per FDA guidance"),
    inp("company_power_claim", {"n_per_trial": 480, "power_at_4.0": "~90%", "power_at_4.5": ">90%"}, "n/a", K, "Item 1 4FRONT section",
        "Target enrollment per study is 480 patients ... providing approximately 90% power with a noninferiority margin of 4 letters ... and over 90% power with a noninferiority margin of 4.5 letters",
        note="The assumed true difference, SD, dropout and alpha behind the claim are not disclosed. Stage 3 back-solves the SD."),
    inp("alpha", {"low": 0.005, "base": 0.05, "high": 0.025, "grid_two_sided": [0.005, 0.025, 0.05]}, "two-sided", "none", "n/a",
        "SAP not public", status="Assumption",
        note="UNSOURCED SENSITIVITY. Base 0.05 two-sided (95% CI lower bound vs -margin) is the usual NI convention; 0.025 and 0.005 run as stricter cases. 'low' = strictest."),
    inp("arms", ["4D-150 IVT 3E10 vg/eye single dose Day 1", "EYLEA (aflibercept) 2 mg IVT at applicable visits (Q8W)"], "n/a", CT,
        "armsInterventionsModule", "4D-150 will be administered at the assigned dose level as a single dose IVT injection on Day 1 / Eylea (aflibercept) will be administered at applicable visits"),
    inp("masking", "QUADRUPLE (participant, care provider, investigator, outcomes assessor)", "n/a", CT, "designModule.designInfo.maskingInfo", "masking = QUADRUPLE"),
    inp("key_inclusion", "age >= 50; treatment-naive MNV secondary to nAMD; demonstrated clinical response to aflibercept and functional stability (Reading Center); BCVA 25-78 letters; CST <= 500 um",
        "n/a", CT, "eligibilityModule.eligibilityCriteria",
        "Demonstrated clinical response to aflibercept and functional stability in the study eye as confirmed by the Reading Center / BCVA between 25 and 78 ETDRS letters"),
    inp("key_secondary", "Mean annualized number of aflibercept injections after Week 4 through Weeks 52 and 104 (plus proportion injection-free, CST, BCVA over time)",
        "n/a", CT, "outcomesModule.secondaryOutcomes", "Mean annualized number of aflibercept injections after Week 4 through Weeks 52 and 104"),
    inp("primary_completion", "2027-06", "month (ESTIMATED)", CT, "statusModule.primaryCompletionDateStruct", "date = 2027-06, type = ESTIMATED"),
    inp("topline_guidance", "Q2 2027", "quarter", PR, "Recent Highlights", "topline data expected in Q2 2027"),
    inp("readout_date", {"low": "2027-05-15", "base": "2027-06-15", "high": "2027-08-15"}, "date", PR, "derived from Q2 2027 guidance",
        "topline data expected in Q2 2027", status="Assumption",
        note="Base mid-June; high = 6-week slip past guidance. Last randomization March 2026 + 52 weeks = March 2027."),
    inp("dropout_by_week52", {"low": 0.15, "base": 0.10, "high": 0.05}, "fraction", "none", "n/a", "not disclosed", status="Assumption",
        note="UNSOURCED SENSITIVITY. 'low' case = most dropout."),
    inp("bcva_sd_change", {"grid": [11.0, 13.0, 15.0], "base": 13.0}, "letters", "none (back-solved check in Stage 3)", "n/a",
        "not disclosed", status="Assumption",
        note="UNSOURCED SENSITIVITY. Stage 3 back-solves ~12.8 letters from the company power claim at true difference 0, 10% dropout, one-sided 0.025."),
    inp("true_difference_grid", [1.0, 0.0, -1.0, -2.0, -3.0, -4.0, -4.5, -5.0, -6.0, -8.0], "letters, 4D-150 minus aflibercept", "none", "n/a",
        "no randomized BCVA comparison published in filings", status="Assumption",
        note="sensitivity grid - pending cited source. PRISM Phase 2b BCVA is described only as 'maintenance' in filings (8-K 2026-07-20); no numeric BCVA difference vs aflibercept is disclosed."),
    inp("control_mean_change_wk52", {"grid": [6.0, 8.0, 10.0], "base": 8.0}, "letters", "none", "n/a", "not in session sources", status="Assumption",
        note="sensitivity grid - pending cited source. Affects only the 100-letter ceiling in simulation."),
    inp("prism_treatment_burden", {"phase2b_overall_2y": "78% reduction (2.7 vs 12.0 projected injections)", "recently_diagnosed_2y": "87% (1.6 vs 12.0)"},
        "n/a", "8-K 2026-07-20 (0001193125-26-308409)", "Item 8.01", "78% overall treatment burden reduction (2.7 mean supplemental injections per patient vs. 12.0 injections projected with on-label aflibercept 2 mg Q8W)",
        note="Comparator is projected, not randomized."),
    inp("prism_safety", "2.8% (2/71) transient 1+ IOI within 28 weeks; none after; no hypotony, endophthalmitis, vasculitis", "n/a", "8-K 2026-07-20 (0001193125-26-308409)",
        "Safety Data", "2.8% (2 of 71) of patients had 4D-150-related 1+ (mild) intraocular inflammation"),
    inp("share_price", 9.96, "USD", "prices/FDMT_yfinance.json (Yahoo Finance via yfinance)", "regularMarketTime 2026-12-18T21:00:01Z",
        "currentPrice 9.96; previousClose 10.74", status="Cited (market data)", date="2026-12-18"),
]

cap = [
    {"instrument": "Common stock", "shares": 56379402, "source": Q3, "locator": "Cover page (as of 2026-11-09)", "status": "Cited"},
    {"instrument": "Pre-funded warrants (Feb 2024, 2024 Exchange, Nov 2025, Jan 2026 Exchange)", "shares": 16004945, "exercise_price": 0.0001,
     "treatment": "counted as outstanding", "blocker": "4.99%/9.99% Maximum Percentage, adjustable up to 19.99% on 61 days' notice",
     "holders": "RA Capital 4,850,000 and BVF 1,750,000 from the Jan 2026 exchange; others per Note 14",
     "source": f"{Q3} cover page and Note 14; Form of pre-funded warrant, 8-K 2026-01-26 Ex 4.1 (0001193125-26-022559) Section 11(a)", "status": "Cited"},
    {"instrument": "Stock options", "shares": 11589618, "wa_exercise_price": 13.36, "treatment": "treasury stock method at each price",
     "source": f"{Q3} Note 13; {S3} prospectus supplement (WAEP)", "locator": "Stock options table; dilution section", "status": "Cited"},
    {"instrument": "Stock options granted after 2026-09-30", "shares": 437400, "wa_exercise_price": 12.15, "treatment": "treasury stock method",
     "source": S3, "locator": "THE OFFERING exclusions", "status": "Cited"},
    {"instrument": "RSUs", "shares": 1799682 + 246550, "treatment": "counted in full", "detail": "1,799,682 at 2026-09-30 + 246,550 granted after",
     "source": f"{Q3} Note 13; {S3}", "status": "Cited"},
    {"instrument": "Common warrants", "shares": 30000, "exercise_price": 18.00, "treatment": "treasury stock method", "source": S3, "status": "Cited"},
    {"instrument": "ATM: Leerink Sales Agreement (June 2024), amended 2026-12-18", "capacity_usd_m": 300.0,
     "used_9m_2026": "3,518,472 shares, $31.6m net", "commission": "up to 3.0% (Sales Agreement)",
     "status_note": "New $300m ATM prospectus sits in an S-3 filed 2026-12-18; the company is no longer a WKSI (amendment deletes WKSI language), so the new shelf needs SEC effectiveness. Sales continue under the prior registration until then.",
     "source": f"{Q3} Liquidity; {S3} prospectus supplement and Ex 1.1(b)", "status": "Cited"},
    {"instrument": "Hercules term loan", "principal_usd_m": 20.0, "facility_usd_m": 200.0,
     "tranches": {"1A": "20.0 drawn 2026-06-24", "1B": "30.0 at company option through 2027-06-15", "2A": "12.5 on Tranche 2 Early Draw Milestone (4FRONT-1 data supporting TPP and BLA + equity raise or market cap test)",
                  "2B": "12.5 + unfunded 2A on Tranche 2 Milestone (4FRONT-1 and -2) through 2027-12-15", "3": "50.0 on FDA approval (Approval Milestone) + financing test", "4": "25.0 milestone", "5": "50.0 at Hercules' discretion"},
     "rate": "Tranche 1A: greater of prime + 2.00% and 8.75% (9.00% at 2026-09-30); later tranches greater of prime + 2.50% and 9.25%; cap +0.75% over rate at draw",
     "interest_only_until": "2028-12-01 if no milestone met (Amortization Date); 2029-06-01 / 2030-06-01 / 2031-06-01 with Tranche 2/3/4 milestones",
     "maturity": "2031-06-01", "end_of_term_charge": "3.70% to 6.50% by repayment date", "prepayment": "3% / 2% / 1%",
     "minimum_cash_covenant": "Only after the Initial Minimum Cash Test Date: 2028-01-01 if total advances ever exceed $25m on or before then, else the first date they exceed $25m. Qualified Cash >= 50% of Secured Obligations (40% after Tranche 2 milestone, 35% after Tranche 3). Waived on any day market cap >= 7x Secured Obligations.",
     "performance_covenants": "Only after approval and >= $75m drawn (A: mkt cap > $750m and cash >= 50% of obligations; B: cash >= 125%; C: trailing 6-month net product revenue >= 70% of board forecast)",
     "covenant_status_now": "Not applicable: $20.0m drawn is below the $25m trigger",
     "source": f"{HERC} Exhibit K and Section 7.21; 8-K 2026-06-29 (0001193125-26-286880) Item 1.01; {Q3} Liquidity", "status": "Cited"},
]

licences = [
    {"counterparty": "Otsuka Pharmaceutical", "direction": "out-licence", "date": "2025-10-31",
     "territory": "Japan, Korea, China, Australia and certain other Asia-Pacific markets; 4DMT keeps US, Europe, Latin America",
     "upfront_usd_m": 85.0, "upfront_status": "received in 2025, recognized as revenue Q4 2025",
     "cost_sharing": "quarterly clinical trial cost sharing; $10.7m revenue 9M 2026 ($4.1m Q3); ~$29.3m variable consideration allocated to started obligations",
     "milestones_usd_m": 335.5, "milestone_detail": "regulatory and commercial; schedule redacted",
     "royalties": "tiered double-digit on Otsuka Territory net sales, subject to reductions",
     "supply": "4DMT manufactures and supplies at cost plus margin",
     "termination": "Otsuka may terminate for convenience country-by-country, for safety, or if certain 4DMT trials fail their primary endpoints",
     "source": f"{Q3} Note 6; Collaboration and License Agreement, {K} Ex 10.24", "status": "Cited"},
    {"counterparty": "Regents of the University of California", "direction": "in-licence (core technology incl. Therapeutic Vector Evolution)",
     "economics": "development milestones up to $3.1m; low single-digit royalties; sublicense consideration mid-teens to mid-twenties percent",
     "open_question": "Whether any UC share was owed on the $85.0m Otsuka upfront, and whether 4D-150's R100 capsid is UC-licensed IP, is not stated. No liability recorded.",
     "source": f"{Q3} Note 7", "status": "Cited (applicability to 4D-150 open)"},
    {"counterparty": "uniQure", "direction": "out-licence of selected capsid variants (non-ophthalmic targets)", "economics": "4DMT receives single-digit royalties, mid-single to mid-twenties sublicense share", "relevance": "not 4D-150", "source": f"{K} Note on uniQure", "status": "Cited"},
]

patents = [
    {"item": "Solely owned granted patents (18 US, 135 foreign)", "expiry": "May 2037 to April 2042, before PTA/PTE", "source": f"{K} Item 1 Intellectual Property", "status": "Cited"},
    {"item": "Pending US/EU applications if granted", "expiry": "May 2037 to September 2045", "source": f"{K} Item 1", "status": "Cited"},
    {"item": "US biologic exclusivity (BPCIA, 12 years from approval)", "expiry": "~2040 if approved ~2028", "source": "statute; approval date assumed", "status": "Assumption"},
    {"item": "Which patents cover 4D-150 (R100 capsid + aflibercept/anti-VEGF-C payload)", "expiry": "not itemized in filings", "status": "Open"},
]

disc = [
    {"id": 1, "item": "Liquidity used for runway", "a": "Screener: cash $39.1m + current marketable securities $267.9m = $307.0m",
     "b": f"Balance sheet also holds long-term marketable securities $68.0m; company total $375.0m ({Q3} balance sheet; {PR})",
     "use": "$375.0m", "impact": "Screener runway 16.2 months / margin 1.3 understated. Corrected: 19.8 months (latest quarter) / margin 4.9; 17.9 / 2.9 on TTM ex-upfront.", "status": "Resolved: screener error"},
    {"id": 2, "item": "4FRONT-1 NCT ID", "a": "Screener: NCT06864988 inferred from registry title and date",
     "b": "Hercules loan agreement Exhibit K names 4FRONT-1 as NCT06864988", "use": "NCT06864988", "status": "Resolved: cited"},
    {"id": 3, "item": "Sample size", "a": "CT.gov: 480 ESTIMATED (last update 2026-10-22)", "b": "Company: N=523 randomized, March 2026 (8-K 2026-11-12)",
     "use": "523", "status": "Open: registry not updated to ACTUAL"},
    {"id": 4, "item": "Market cap basis", "a": "Screener: 56.38m shares x $9.96 = $561.5m", "b": "Plus 16.00m pre-funded warrants at $0.0001 = 72.38m shares, $721.0m",
     "use": "72.38m shares", "status": "Resolved"},
    {"id": 5, "item": "Trailing four-quarter burn", "a": "Screener TTM $166.3m includes Q4 2025 inflow +$28.6m", "b": "That inflow is the $85.0m Otsuka upfront; ex-upfront TTM $251.3m",
     "use": "Both, as models B and Screener B", "status": "Resolved"},
    {"id": 6, "item": "ATM capacity", "a": f"{Q3}: $250.0m Leerink programme, $41.2m net used 2025-9M 2026", "b": f"{S3}: amended, new prospectus up to $300m (includes unsold amounts + $92.5m new)",
     "use": "$300m available once the new S-3 is effective", "status": "Resolved"},
    {"id": 7, "item": "Hercules minimum cash covenant start", "a": "Screener: 'can apply no earlier than 2028-01-01'", "b": "Agreement: only once advances exceed $25m; at $20m drawn it never starts. Drawing Tranche 1B ($30m) before 2028 starts it on 2028-01-01.",
     "use": "Not active at $20m", "status": "Resolved"},
    {"id": 8, "item": "Interest-only period", "a": "Screener: 29 months from June 2026", "b": "Exhibit K: Amortization Date 2028-12-01 if no milestone; extends to 2029-06 / 2030-06 / 2031-06",
     "use": "Exhibit K dates", "status": "Resolved: consistent"},
    {"id": 9, "item": "Target enrollment history", "a": "Original design 400 per trial (8-K 2025-12-10)", "b": "Amended to 480 for EMA/PMDA 4-letter margin; 4FRONT-1 over-enrolled to 523",
     "use": "523", "status": "Resolved"},
    {"id": 10, "item": "PRISM BCVA result", "a": "Filings: 'maintenance of BCVA'", "b": "No numeric BCVA change or comparison disclosed in any session source",
     "use": "Effect grid, unsourced", "status": "Open: blocks a cited effect prior"},
]

open_items = [
    "SAP / alpha and analysis model (MMRM vs ANCOVA, estimand, handling of supplemental aflibercept) not public",
    "Peer-reviewed aflibercept 2 mg Q8W week-52 BCVA mean and SD in treatment-naive nAMD with aflibercept lead-in: not fetched (no literature host in session)",
    "Numeric PRISM Phase 2b BCVA change (recently diagnosed subgroup) - not in filings",
    "CT.gov History of Changes not available via API v2",
    "Q4 2026 ATM usage (known at FY2026 10-K, ~March 2027)",
    "Otsuka milestone schedule (redacted) and which milestones fall on 4FRONT-1",
    "UC Regents sublicense share on Otsuka payments; whether UC IP covers 4D-150",
    "4D-150-specific patent list and expiries",
    "Commercial comps (peak sales, price per eye, M&A multiples) - not in repo; Stage 5 uses an equity grid",
    "Effectiveness date of the 2026-12-18 S-3",
]

doc = {
    "ticker": "FDMT", "cik": 1650648, "company": "4D Molecular Therapeutics, Inc.",
    "trial": "NCT06864988 (4FRONT-1, 4D-150-C003)", "prepared": "2026-12-19", "price_date": "2026-12-18",
    "status_legend": {"Cited": "read from a document in this folder", "Computed": "arithmetic on cited values",
                      "Assumption": "UNSOURCED SENSITIVITY - label every result that depends on it"},
    "inputs": inputs, "runway": runway,
    "balance_sheet_2026_09_30_usd_m": {"cash": cash, "marketable_current": sti, "marketable_long_term": lti,
                                        "total_liabilities": 90.806, "long_term_debt_carrying": 19.679, "lease_liabilities": round(5.310 + 13.424, 3),
                                        "accumulated_deficit": 936.056, "source": f"{Q3} Condensed Balance Sheets", "status": "Cited"},
    "income_q3_2026_usd_m": {"revenue": 4.145, "rd": 69.776, "ga": 15.587, "net_loss": 78.056, "sbc_q3": 8.257, "source": f"{Q3} Statements of Operations / Equity", "status": "Cited"},
    "capital_structure": cap, "licences": licences, "patents": patents,
    "competition": {"source": f"{K} Item 1 Competition", "status": "Cited",
                    "named": ["ABBV-RGX-314 (AbbVie/REGENXBIO, subretinal Phase 3 wet AMD; suprachoroidal)",
                              "Ixo-Vec (Adverum, now Eli Lilly; intravitreal Phase 3 wet AMD)",
                              "EyePoint and Ocular Therapeutix sustained-release TKIs", "Kodiak anti-VEGF/IL-6 conjugates",
                              "Merck Wnt tri-specific", "Marketed: EYLEA, EYLEA HD, VABYSMO, LUCENTIS, SUSVIMO"]},
    "interim_analyses": [], "interim_analyses_note": "None disclosed; fixed 52-week primary analysis assumed",
    "discrepancy_log": disc, "open_items": open_items,
    "currently_blocking": ["Cited effect-size prior (no numeric PRISM BCVA, no peer-reviewed control arm in session)", "Cited commercial value"],
}
(OUT / "inputs.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
for m in runway["models"]:
    print(f"{m['model'][:70]:70s} {m['months']:5.1f} mo  margin {m['margin']:+.1f}")
