# Threshold Management

**Status:** Slice 03 (BR-18 reset) + Slice 09 (full) implemented.

## Responsibility (architecture.md §5, ADR-002)
Threshold configuration/evaluation and normal warning states.

## Slice 09 implemented
- `internal/repository.py` + `internal/engine.py` + `published-interface/`.
- `threshold_config` seeded **150/170/190 protected** + **non-removable non-disableable mandatory 200** (BR-01/BR-05); **custom CRUD**; positive numeric; reject blank/non-numeric/zero/negative; reject duplicate; no invented bound; protected can't remove/edit/disable; editing one no reset others; removing custom stops warnings.
- `threshold_warning_state(cycle_id,threshold_id,armed|triggered,dismissed)`. `evaluate_thresholds`: **unrounded `>=`;** armed→triggered one warning; triggered no repeat; **silently re-arm valid below; invalid not re-arm;** start armed (BR-18); **BR-14 one consolidated;** **BR-15 dismissal no rearm not reshown;** **mandatory 200 + persistent OQ-20;** Low not suppress; no unverified claim. `dismiss_warning`. 
- `reset_cycle_warnings` BR-18 + dismissed reset; preserve configured (slice-3 + slice-9). 
- app-workflows `evaluate_thresholds` + `recalculate_forecast_and_evaluate_thresholds` + CRUD + dismiss. 
- **in-app only (BR-20); no external; no scheduler.** 

## Boundary
- no scenario-only effects on normal warnings (BR-16); not monthly target (Household, D-16, ASR-12); no reading/forecast ownership; no reverse; no DB in delivery. 
- OQ-06/18/19/20 working per ratified ADR-009; PRD open. PRD OQs. no invented.
