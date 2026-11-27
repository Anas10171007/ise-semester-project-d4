# Reading Management

**Status:** Slice 04 implemented (manual readings + BR-07(a) + D-19 actual consumption).

## Responsibility (architecture.md §5, ADR-002)
Manual meter-reading entry, validation, accepted readings and reading history. Derives actual cycle-to-date consumption (D-19), cycle-to-cycle difference (D-26 — Slice 14), target-progress figures (D-28 — Slice 12).

## Slice 04 implemented
- `internal/` repository + `published-interface/`.
- `reading` table: `reading_id`, `cycle_id`, `meter_id`, `reading_value`, `reading_date`, `note`, `reading_status`. Accepted manual readings; **insert-only; never overwritten** (BR-21, NFR-04); **no cross-module FK** into Baseline tables; **no forecast/consumption stored**; no reading table owned elsewhere.
- `submit_reading`: `reading_value` numeric non-negative not missing; `reading_date` ISO `YYYY-MM-DD`; **within `[cycle.start_date, cycle.end_date]` inclusive**; meter matches a cycle baseline; active cycle; optional `note`; tied to active `cycle_id`+`meter_id` (FR-11.1, FR-06.3, CON-04); **no OCR; no auto-fill**.
- **BR-07(a): invalid reading rejected; NOTHING inserted; prior valid readings untouched; no forecast update** (FR-05.1, FR-05.2, FR-11.5, EC-03, EC-06; OQ-14 ratified per ADR-009); nothing invented.
- **D-19 `get_actual_cycle_to_date_consumption`**: owned by Reading Management; baseline from Baseline Management; `consumed_to_date = latest accepted reading on active meter within cycle − opening_reading`; baseline 1000 + reading 1085 → **85.0**; `unavailable` if no active cycle / no valid opening baseline / no accepted reading; **never forecast; not derived in Application Workflows/Delivery**.
- **CON-03** readings labeled **Entered Meter Reading(s)**; actual ≠ projection. `list_reading_history`, `get_reading`.
- `initialize_schema` implemented (idempotent).

## Boundary
- Does **not** calculate forecasts or own billing-cycle/meter baselines.
- **One-way dependency:** Reading → Baseline Management published interface (`get_active_cycle`, `get_cycle`, `list_meter_baselines`); **Baseline Management must NOT depend back** (D-09, ADR-002, ADR-004); Application Workflows coordinates combined use (ADR-006).
- Invalid submissions never replace valid state (BR-07(a), BR-21); no scheduler; no real-time monitoring.
- Cross-module access only via `published-interface/`; `internal/` private.

## NOT in Slice 04
Lower-reading interception + pending_confirmation + meter replacement = **Slice 06** (BR-07(b), BR-10); bill-image attachment = **Slice 05**; cycle-to-cycle diff = **Slice 14**; target progress = **Slice 12**; forecasts = **Slice 07**; reading-cadence outdated = **Slice 08**.

## Open questions preserved
OQ-03 (working per ADR-009; PRD open), **OQ-14** (slice-04 working per checklist + ADR-009; full ruleset not claimed; PRD open; no invented rules), **OQ-17 D-19 derivation-rule details remain open in PRD (D-19 ownership only); slice-04 working per checklist + ratified ADR-009; not claimed final**, OQ-15, OQ-16, OQ-10.
