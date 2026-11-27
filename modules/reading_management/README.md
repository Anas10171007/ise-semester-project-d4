# Reading Management

**Status:** Slice 04 + 05 + 06 implemented (manual readings + BR-07(a) + D-19 + reference-only bill image + BR-07(b) lower-reading pending + meter replacement).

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

## Slice 05 implemented
- `reading_attachment` table + `modules/reading_management/internal/attachments.py`; `submit_reading_with_optional_image`, `validate_bill_image`, `list_attachments`.
- **FR-01.3/BR-19/CON-05 reference-only bill image:** optional; **no OCR; no extraction; no auto-fill; no image-based validation**; reading value + billing date still required manually (**EC-11/EC-42**); reading validity unchanged (BR-07(a)/BR-21); nothing persisted on invalid; no forecast.
- allowed PNG/JPG/JPEG/WEBP; **max 5 MB**; non-empty; safe ext + content-type + size; not image content; unsupported rejected; safe name; no path traversal; **file local under `data/attachments/`; no service**; metadata linked reading+cycle; **viewable reference**. OQ-12 working per checklist + ADR-009; PRD OQ-12 + retention (OQ-10) open.
- no new tech (stdlib email multipart in delivery; no python-multipart).

## Slice 06 implemented
- `reading_status` `pending_confirmation`; `submit_reading` intercepts **strictly lower than previous accepted on same meter + cycle** → **pending_confirmation; not accepted; no forecast update; actual unchanged; nothing auto-chosen** (BR-07(b), FR-05.3).
- `resolve_pending_correction` (**Correct Typo**: discard pending; **re-validate corrected like any new reading**; invalid leaves pending; accepted untouched).
- `get_pending_readings`, `get_pending_reading`, `discard_pending_reading`, `get_previous_accepted_reading`.
- **Confirm Meter Replacement + proactive Declare (EC-48):** app-workflows coordinates; **Baseline Management creates separate meter baseline** (`add_meter_baseline`); replacement_date + new_meter_id + opening_reading required; old meter readings + baselines preserved; **no cross-meter subtraction**; atomic; nothing invented; no forecast. (BR-10.) OQ-15 working per ratified ADR-009; PRD OQ-15 open.

## NOT in Slice 04/05/06
cycle-to-cycle diff = **Slice 14**; target progress = **Slice 12**; forecasts = **Slice 07**; reading-cadence outdated = **Slice 08**.

## Open questions preserved
OQ-03 (working per ADR-009; PRD open), **OQ-14** (slice-04 working per checklist + ADR-009; full ruleset not claimed; PRD open; no invented rules), **OQ-17 D-19 derivation-rule details remain open in PRD (D-19 ownership only); slice-04 working per checklist + ratified ADR-009; not claimed final**, OQ-15, OQ-16, OQ-10.
