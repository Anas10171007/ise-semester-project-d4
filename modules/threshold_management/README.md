# Threshold Management

**Status:** Slice 03 partial (BR-18 reset hook); full Threshold Management = **Slice 09**.

## Responsibility (architecture.md §5, ADR-002)
Threshold configuration/evaluation and normal warning states.

## Slice 03 implemented (minimum for BR-18)
- `internal/` repository + `published-interface/`.
- `threshold_warning_state(cycle_id, threshold_id, state armed|triggered)`.
- `reset_cycle_warnings(cycle_id)` → reset **cycle-specific** trigger states to `armed` for that cycle; **preserve configured threshold values** (separate; untouched; none added yet); `are_all_armed`; `get_warning_states`.
- coordinated by `application-workflows/start_new_cycle` in ONE transaction with baseline archive + fresh cycle (BR-09, BR-18, FR-06.4, EC-12, EC-39); previous-cycle state preserved; no scenario mixing.

## NOT in Slice 03 (Slice 09)
Defaults 150/170/190 + **non-removable mandatory 200**; custom-threshold CRUD + validation (BR-01/13); unrounded `>=` evaluation (OQ-18); armed/triggered lifecycle + re-arming + dismissal (BR-02–05/14/15); consolidated in-app warning; persistent 200 indicator; no external notifications (BR-20). **No `threshold_config` table added.**

## Boundary
- In-app only; no SMS/email/push; no scenario-only effects on normal warnings (BR-16); does NOT own monthly target (Household, D-16, ASR-12).
- Cross-module access only via `published-interface/`; `internal/` private.

## Open questions preserved
OQ-06/OQ-18/OQ-19/OQ-20 remain; nothing invented; ADR-009 ratified working decisions used only as recorded.
