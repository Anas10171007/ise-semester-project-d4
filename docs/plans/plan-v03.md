# plan-v03.md — Snapshot after Slice 03

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 03 — Billing-Cycle & Meter Baseline Configuration and New-Cycle Reset (`FR-01.1`, `FR-06.1`, `FR-06.3`, `FR-06.4`, `BR-09`, `BR-18`, `EC-02`, `EC-12`, `EC-36`)
**Date:** 2026-11-27
**Mode:** AFK execution of a single slice; human review required before Slice 04. Slice 02 accepted; Slice 01 accepted + ADR-009 ratified.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-009 accepted. No new domain module; no new technology. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 03 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Baseline Management** (`modules/baseline_management/`) — `internal/repository.py` + `published-interface/interface.py`; owns `baseline_cycle` + `baseline_meter`.
- `baseline_cycle(cycle_id, cycle_label, start_date, end_date, status active|archived, created_at, updated_at)`. **Explicit dates required** (EC-02/EC-36); **end_date = last day inclusive** (OQ-03 working per ADR-009); valid ISO `YYYY-MM-DD`; **reject `end_date <= start_date`**.
- `baseline_meter(baseline_id, cycle_id→baseline_cycle, meter_id, opening_reading, baseline_date)`. `meter_id`+`opening_reading`+`baseline_date` required; `opening_reading` numeric non-negative; **no consumption; no reading; nothing invented**.
- `create_cycle`, `add_meter_baseline`, `archive_cycle` (not delete; BR-09/BR-21), `get_cycle`, `get_active_cycle`, `list_cycles`, `list_active_cycles`, `get_meter_baseline`, `list_meter_baselines`, `compute_cycle_timing`, `validate_cycle_dates`, `initialize_schema`.
- `compute_cycle_timing`: inclusive `cycle_length_days`, `elapsed_days`, `remaining_days` ≥0, **cycle ending today ⇒ 0 remaining**, current **local** date (`date.today()`) or explicit `as_of_date`, `is_active_today`. OQ-03.
- **Fresh baseline per new cycle; nothing carried forward (BR-09/FR-06.1); no previous-cycle total.**
- **No reading ownership; no reverse dependency on Reading Management (D-09); no forecast; no scheduler.**

**Threshold Management** — minimal **BR-18** addition only: `threshold_warning_state(cycle_id, threshold_id, state armed|triggered)`; `reset_cycle_warnings(cycle_id)` → reset cycle-specific states to `armed`, **preserve configured thresholds** (untouched; none added), `are_all_armed`, `get_warning_states`, `initialize_schema`. **Full thresholds/mandatory-200/CRUD/lifecycle = Slice 09; NOT built.** No `threshold_config` table; no scenario mixing.

**application-workflows/** — `create_billing_cycle`, `start_new_cycle`, `get_active_billing_cycle`, `list_billing_cycles`, `get_cycle_timing`. 
- `start_new_cycle` = **ONE atomic SQLite transaction**: archive previous active cycle(s) → create fresh cycle + baseline → `threshold.reset_cycle_warnings` (BR-18); all-or-nothing; invalid raises + rolls back; **nothing partial**; previous history preserved; `carried_over_consumption=0`; configured thresholds preserved.
- no domain rules; published-interfaces only; no cross-module internal/DB; no reading access.

**delivery-boundary/** — `GET /cycles` Billing Cycle Setup (semantic HTML; pre-populated saved household/provider FR-07.2; required manual fields; notices; no domain rules; no DB); `POST /cycles`; `POST /cycles/start-new` (PRG 303; stdlib parse; no new dep); **`ValueError` → HTTP 400** (reject + explain; nothing persisted); dashboard link; `cycles.html` + `cycle_fields.html`.
- FR-07.3 meter readings + billing dates never carried over; reading entry + consumption Slice 04.

**SQLite** — `baseline_cycle`, `baseline_meter`, `threshold_warning_state` (module-prefixed; one shared DB; ACID); FK; no invented schema.

## Requirements / ADR coverage (Slice 03)

- **FR-01.1** manual billing-cycle dates + meter baseline (fresh; reading entry itself Slice 04; opening reading manual).
- **FR-06.1** fresh baseline per new cycle; no carry-forward (BR-09).
- **FR-06.3** readings/forecasts association foundation: correct cycle_id + meter_id; separate meter baselines; no cross-meter subtraction; no reading storage; (actual readings Slice 04, forecasts Slice 07).
- **FR-06.4 + BR-18 + EC-12 + EC-39** new cycle resets cycle-specific warning trigger states to `armed`, preserves configured thresholds; atomic with baseline; previous preserved.
- **FR-07.3** readings + billing dates not carried over.
- **BR-09** archive prior; fresh; no previous total; history; atomic. **BR-16** no scenario mixing. **BR-21** nothing deleted; correct associations.
- **EC-02 / EC-36** reject missing dates + missing baseline info; request correction; nothing persisted. **EC-12** new cycle. (EC-39 via BR-18.)
- **OQ-03** ratified working decision per ADR-009; **PRD OQ-03 remains open in PRD**; no irregular cycles; no invented boundaries.
- ADR-001/002/003/004/006/007/009; no external; no auth; no scheduler; no OCR. No reading/forecast/threshold-CRUD claimed. No NFR claimed.

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **87 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03. Warning = third-party `StarletteDeprecationWarning` (httpx2), not project code.
  - Functional: create+retrieve active cycle; meter baseline fields; opening reading entered numeric; separate meter; FR-01.1; UI create + start-new + reload; PRG; honesty notices.
  - FR-06.1/BR-09 negative+functional: Cycle1→Cycle2; Cycle1 intact + archived (dates/meter/label; BR-21); Cycle2 active; **0 carried-over; fresh baseline; no previous total**; no consumption cols; no reading tables; nothing reading copied.
  - BR-18/FR-06.4 negative+functional: triggered→armed for new cycle; unrelated cycle untouched; prior preserved; **only `threshold_warning_state` modified** (snapshot all other tables); no `threshold_config`; no scenario mixing; no mandatory-200 added.
  - FR-06.3: cycle_id + meter_id association; separate meters; old preserved; no cross-meter subtraction.
  - EP/BVA negative: missing start/end (+None/""); invalid ISO (2026-02-30, 2026-13-01, non-ISO, non-padded, day/month swap); **`end<=start`** rejected; `end==start` boundary rejected; `end==start+1` accepted (min); missing meter_id/baseline_date/opening_reading; non-numeric + negative opening; zero opening allowed; **nothing persisted on invalid**; **atomic rollback** (previous not archived, warnings not reset, no partial); unknown timing cycle; remaining/elapsed clamped ≥0; ending-today=0; current-local-date; HTTP 400.
  - Architecture conformance green incl. no cross-module internal; no Baseline→Reading; no DB in delivery; app-workflows infra-only; no forbidden libs.
- Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `GET_CYCLES_200=True`, `CREATE_C1_303=True`, `START_NEW_303=True`, `BOTH_CYCLES=True`, `C1_ARCHIVED=True`, `INVALID_400=True`, `MISSING_400=True`, `CYCLES=[('Cycle 1','archived',...),('Cycle 2','active',...)]`, `METERS=2`, `ACTIVE=Cycle 2`, `WARN_ARMED=0 triggered`, `ROOT_200=True`; clean uvicorn logs. PASS.
- Not run / not claimed: no reading/forecast/threshold-CRUD logic; no NFR; no acceptance-test execution; no human usability test.

## Conflict flagged (not silently resolved)

Checklist Slice 03 says **reject `end_date <= start_date`** AND **test a 1-day-cycle boundary**. With `end_date` = last day **inclusive** (OQ-03 working per ADR-009; "reject impossible orderings"), a same-day 1-day cycle has `end==start`, which `end_date <= start_date` rejects. **Chosen interpretation:** reject `end_date <= start_date` (literal checklist + reject impossible ordering); minimum accepted inclusive cycle = `end == start + 1 day` (length 2); boundary tested (`end==start` rejected; `end==start+1` accepted; cycle-ending-today = 0 remaining). Human review requested on whether a 1-day cycle (`end==start`, inclusive) should instead be accepted (which would require rejecting only `end_date < start_date`, conflicting with literal `end_date <= start_date`).

## Assumptions / provisional

- single local household; provider optional; no target; no readings (Slice 04); no forecasts (Slice 07); full thresholds (Slice 09); no meter-replacement flow (Slice 06; `add_meter_baseline` supports separate baseline only).
- `carried_over_consumption=0` reflects BR-09 (nothing carried); actual consumption owned by Reading Management (Slice 04, D-19).
- `threshold_warning_state` reset preserves configured thresholds; no config table yet (Slice 09).
- ADR-009 ratified; PRD unchanged; PRD OQs remain open; OQ-03 working per ADR-009; no invented rules.

## Next checkmark (after human approval)

Slice 04 — Manual Meter-Reading Entry, Validation & Actual Consumption Derivation (`FR-01`, `FR-05.1`, `FR-05.2`, `FR-11.1`, `FR-11.5`, `BR-07(a)`, `BR-21`, `D-19`, `EC-03`, `EC-06`). **Not started.**
