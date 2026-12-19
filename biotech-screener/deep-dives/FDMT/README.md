# FDMT / 4FRONT-1 (NCT06864988) deep-dive

Stages 0-7, run 2026-12-19. Pipeline adapted from the AURA deep-dive (branches `claude/kind-shannon-0y9lgq`, `claude/clever-fermi-4bmpkq`, `claude/eager-dirac-1pm2f7`, `claude/awesome-bohr-y1e4gs`).

| Stage | Files |
|---|---|
| 0 Fetch | `scripts/fetch_fdmt.py`, `scripts/fetch_price.py`, `manifest.json`, `ctgov/`, `sec/`, `prices/` |
| 1-2 Triage, inputs | `scripts/build_inputs.py`, `inputs.json` (runway models, capital structure, licences, discrepancy log, open items) |
| 3 Simulation | `stage3/sim_stage3.py`, `results_grid.csv`, `sanity_checks.txt`, `summary.md` |
| 4 PoS | `stage4/stage4_pos.py`, `pos_results.json`, `pos_tables.md`, `sanity_checks.txt` |
| 5 Valuation | `stage5/stage5_valuation.py`, `valuation_results.json`, `valuation_tables.md`, `sanity_checks.txt` |
| 6 Hostile pass | `stage6/hostile_pass.md`, `stage6_hostile.py`, `hostile_tables.md`, `hostile_results.json` |
| 7 Synthesis | `stage7/synthesis.md`, `stage7/executive_summary.md` |

Rerun from this folder (SEC_USER_AGENT must be set for Stage 0; needs numpy, scipy, requests, beautifulsoup4, lxml, yfinance):

```
python3 -I scripts/fetch_fdmt.py && python3 -I scripts/fetch_price.py
python3 -I scripts/build_inputs.py
python3 -I stage3/sim_stage3.py
python3 -I stage4/stage4_pos.py && python3 -I stage5/stage5_valuation.py && python3 -I stage6/stage6_hostile.py
```

Every value in `inputs.json` is marked Cited, Computed or Assumption. Results that depend on an Assumption carry the label "sensitivity grid - pending cited source".
