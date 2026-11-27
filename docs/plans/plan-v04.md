# plan-v04.md — Snapshot after Slice 04

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 04 — Manual Meter-Reading Entry, Validation & Actual Consumption Derivation (`FR-01`, `FR-05.1`, `FR-05.2`, `FR-11.1`, `FR-11.5`, `BR-07(a)`, `BR-21`, `D-19`, `EC-03`, `EC-06`)
**Date:** 2026-11-27
**Mode:** AFK execution of a single slice; human review required before Slice 05. Slice 01–03 accepted; ADR-009 ratified; Slice-03 date-boundary confirmed (reject `end_date <= start_date`; `end_date >= start_date+1`).
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-009 accepted. No new domain module; no new technology. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 04 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Reading Management** (`modules/reading_management/`) — `internal/repository.py` + `published-interface/interface.py`; owns `reading`.
- `reading(reading_id, cycle_id, meter_id, reading_value, reading_date, note, reading_status, created_at)`. accepted manual readings; **insert-only; never overwritten** (BR-21, NFR-04); **no cross-module FK**; **no forecast/consumption stored**; not reading-owned elsewhere.
- `submit_reading(reading_value, reading_date, meter_id?, note?, cycle_id?)`:
  - `reading_value` numeric, **non-negative, not missing**, finite; reject non-numeric (EC-03; OQ-14 per ADR-009);
  - `reading_date` ISO `YYYY-MM-DD`; **within `[cycle.start_date, cycle.end_date]` inclusive**; reject invalid/outside; reading at boundaries OK; FR-11.1 any point in active cycle; CON-04 manual;
  - `meter_id` optional if one baseline; must match a cycle meter baseline; unknown rejected; no active cycle rejected; `note` optional; no invented;
  - tied to active `cycle_id` + `meter_id` (FR-06.3, BR-21); no OCR; no auto-fill; no scheduler.
- **BR-07(a)/FR-05.1/FR-05.2/FR-11.5/BR-21:** invalid reading rejected; **nothing inserted; prior valid readings untouched; does not update forecast**; previous valid state remains; atomic; no partial. (Lower-reading BR-07(b) = Slice 06.)
- **D-19 `get_actual_cycle_to_date_consumption(cycle_id?, meter_id?)`**: Reading Management owns; baseline (opening_reading) from **Baseline Management published**; `consumed_to_date = latest accepted reading on active meter within cycle − opening_reading`; baseline **1000 + reading 1085 → 85.0**; uses latest not sum; `consumed_to_date` + `actual_cycle_to_date_consumption` + `cycle_to_date_consumption`; `is_forecast=false`; **`"unavailable"` (not invented) when no active cycle / no valid opening baseline / no accepted reading**; **never forecast; NOT in Application Workflows/Delivery**; no reverse Baseline→Reading.
- `list_reading_history`, `get_reading`, `initialize_schema`. **CON-03 Entered Meter Reading(s).**
- **ONE-WAY Reading Management → Baseline Management** (`get_active_cycle`, `get_cycle`, `list_meter_baselines`); no reverse; no circular.

**application-workflows/** — `submit_reading` (one transaction; no rules), `get_reading_history`, `get_actual_cycle_to_date_consumption` (D-19 passthrough; not derived here); published-only; no domain rules/data; no reading derivation; no forecast.

**delivery-boundary/** — `GET /readings` Manual Reading Entry + Reading History (semantic HTML; active cycle + meter baseline shown; required reading_value + reading_date; optional meter/note; actual cycle-to-date shown; **Entered Meter Readings**; actual ≠ projection; honesty notices; no domain rules; no DB; no SQL); `POST /readings` (PRG 303; stdlib parse; no new dep; ValueError→400); dashboard link; `readings.html`. No new tech. Reading value/date not carried over (FR-07.3); reading entry manual.

**SQLite** — `reading` (module-prefixed; one shared DB; ACID; no FK cross-module; no invented schema; no domain schema changes to other modules).

## Requirements / ADR coverage (Slice 04)

- **FR-01** manual billing entry reading part; **FR-01.1** reading + billing-date cycle (cycle Slice 03); reading within active cycle; **FR-01.2** request missing manual info (reject missing); no OCR (Slice 05 separate). FR-01.3 = Slice 05.
- **FR-05.1** validate reading + request correction; **FR-05.2** invalid not replace valid + no forecast update + previous valid remains; **FR-05.4** nothing invented for missed (Slice 08); FR-05.3/BR-07(b) = Slice 06.
- **FR-11.1** valid reading any point active cycle; **FR-11.5** invalid not treated valid; **FR-11.4** preserve readings (BR-21); no forecast recalc (Slice 07).
- **FR-06.3** correct cycle + meter association; no cross-meter; **FR-07.3** readings not carried over.
- **BR-07(a)** invalid reading no overwrite; **BR-21** reading integrity + correct association + invalid doesn't overwrite; **BR-16** no scenario; no forecast mixing.
- **CON-03** entered readings distinguishable from projections; **CON-04** manual frequency; **CON-05** no OCR (Slice 05); no real-time monitoring (FR-12.3).
- **D-19** ownership + slice-04 working rule; **returns `unavailable`, never invented; never forecast; not in workflows/UI.**
- **EC-03** invalid reading request correction no forecast update nothing overwritten; **EC-06** invalid retain previous valid; nothing persisted.
- **OQ-03/OQ-14** working per ratified ADR-009; **PRD OQs remain open; nothing invented.** **D-19 note:** PRD D-19 settles ownership only; exact derivation-rule details remain OQ-03/OQ-17 in PRD; slice-04 working per checklist + ratified ADR-009; not claimed final; pending human validation.
- ADR-001/002/003/004/006/007/009; no external; no auth; no scheduler; no OCR; no appliance control; no unverified claims; no new module; no NFR claimed.

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **125 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04. Warning = third-party `StarletteDeprecationWarning` (httpx2), not project code.
  - Functional: submit reading; optional note; single-meter inference; boundaries; history preserved + cycle/meter ids; **1000 + 1085 → 85.0**; latest-not-sum; baseline preserved; CON-03 label; UI GET/POST + reload + consumption + PRG; 400.
  - D-19 negative: no active cycle; no reading; no valid opening baseline; unknown meter → `unavailable`; nothing invented; not forecast; not in workflows/UI.
  - BR-07(a)/BR-21 negative+EP/BVA: non-numeric; negative (-5); missing; NaN/inf; invalid ISO; out-of-cycle (before start/after end/2025/2026-02); unknown meter; no active cycle; **nothing inserted; prior valid untouched; actual unchanged; no forecast table; no reading count change**; zero allowed; boundaries `[start,end]` accepted; min/max.
  - Architecture conformance green incl. no cross-module internal; **no Baseline→Reading**; no DB/SQL in delivery; app-workflows infra-only; no forbidden libs.
- Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `GET_READINGS_200=True`, `POST_READING_303=True`, `READING_SHOWN=True`, `CONSUMPTION_85=True`, `ENTERED_LABEL=True`, `NOT_FORECAST=True`, `NEG_400=True`, `NONNUM_400=True`, `OUT_OF_CYCLE_400=True`, `STILL_85=True`, `READING_ROWS=1`, `READING=(1085.0,...,'accepted')`, `OPENING_PRESERVED=1000.0`, `NO_FK=[]`, `ROOT_200=True`; clean uvicorn. PASS.
- Not run / not claimed: no forecasting; no threshold; no lower-reading pending; no bill-image; no NFR; no acceptance-test execution; no human usability test.

## Conflict / honesty flagged (not silently resolved)

- **D-19 derivation rule:** PRD D-19 settles ownership only; precise actual-consumption derivation + cycle starting point + no-defensible-opening remain OQ-03 + OQ-17 in PRD. Implemented slice-04 working rule from checklist ("1000 + 1085 → 85.0") + ratified ADR-009 (OQ-03/OQ-17); `unavailable` otherwise; not claimed final; PRD not rewritten; human validation requested.
- **BR-07(b) lower-reading:** PRD says lower reading not silently accepted (held pending; correct or confirm replacement); **Slice 04 implements only BR-07(a); lower-reading interception = Slice 06** (ordered next-ish). Slice 4 does not claim BR-07(b); nothing about lower readings claimed; human notes slice ordering. (Not silently resolving; not building Slice 06.)

## Assumptions / provisional

- reading value non-negative numeric; date inclusive cycle; meter match; active cycle; no invented; single local household; no auth.
- actual consumption uses latest accepted reading − opening; cumulative meter; not sum-of-deltas; not forecast; `unavailable` fallback.
- no reading table cross-FK; no forecast; no reading/cycle carryover.

## Next checkmark (after human approval)

Slice 05 — Optional Reference-Only Bill Image Attachment (`FR-01.3`, `BR-19`, `CON-05`, `EC-11`, `EC-42`, `G-04`). **Not started.**
