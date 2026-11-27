# Baseline Management

**Status:** Slice 03 implemented (was Slice 01 scaffold).

## Responsibility (architecture.md §5, ADR-002)
Billing-cycle and meter-baseline information; remaining billing-cycle days.

## Slice 03 implemented
- `internal/` repository + `published-interface/`.
- `baseline_cycle`: `cycle_id`, `cycle_label`, `start_date`, `end_date`, `status`. **Explicit dates required** (EC-02/EC-36); `end_date` = **last day inclusive** (OQ-03 working decision per ADR-009); **reject `end_date <= start_date`**; valid ISO `YYYY-MM-DD`.
- `baseline_meter`: `baseline_id`, `cycle_id`, `meter_id`, `opening_reading`, `baseline_date`. `meter_id` + `opening_reading` + `baseline_date` required; `opening_reading` numeric, non-negative; nothing invented; **no consumption total; no reading data.**
- create + retrieve active cycle; list; `get_cycle`; `list_meter_baselines`; `get_meter_baseline`; `add_meter_baseline` (separate meter; replacement FLOW Slice 06); `archive_cycle` (**not delete; history preserved** BR-09/BR-21).
- `compute_cycle_timing`: `cycle_length_days` (inclusive), `elapsed_days`, `remaining_days` (**≥0; cycle ending today ⇒ 0**; current **local** date; explicit `as_of_date`), `is_active_today`.
- **Fresh baseline per new cycle; nothing carried forward (BR-09/FR-06.1); no previous total.**
- `initialize_schema` implemented (idempotent).

## Boundary
- Does **not** own meter readings or validate them; does **not** compute consumption/forecasts.
- **No reverse dependency** on Reading Management; Application Workflows coordinates both (D-09, ADR-004, ADR-006).
- **BR-09 + BR-18 atomic new-cycle reset** coordinated by `application-workflows/start_new_cycle` in ONE transaction (archive previous + fresh baseline + Threshold `reset_cycle_warnings`; all-or-nothing; nothing partial).
- Cross-module access only via `published-interface/`; `internal/` private.

## Persistence
- One shared SQLite DB, logical ownership; module-prefixed `baseline_*`; `baseline_meter.cycle_id` FK → `baseline_cycle.cycle_id`.
- No reading/consumption/forecast tables here.

## Open questions preserved
OQ-03 (working decision ratified per ADR-009; PRD OQ remains open; no irregular cycles; no invented boundaries); OQ-15 meter replacement (Slice 06); OQ-14 reading validity (Slice 04); OQ-10 retention. Full Threshold = Slice 09. No readings/forecasts.
