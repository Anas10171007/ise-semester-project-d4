# plan-v06.md — Snapshot after Slice 06

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 06 — Lower-Reading Flagging & Confirmed Meter Replacement Flow (`FR-05.3`, `FR-06.2`, `BR-07(b)`, `BR-10`, `EC-37`, `EC-48`, `G-11`)
**Date:** 2026-11-27
**Mode:** AFK execution of a single slice; human review required before Slice 07. Slice 01–05 accepted; ADR-009 ratified; Slice-04 D-19 + BR-07(b)-deferral confirmed (now implemented); Slice-05 attachment resolution confirmed; Slice-03 date-boundary confirmed.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-009 accepted. No new domain module; no new technology. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 06 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Reading Management** — `reading.reading_status` = `accepted` | `pending_confirmation`.
- **BR-07(b) lower-reading interception:** `submit_reading` validates first (BR-07(a); numeric/non-neg/in-cycle/meter/active-cycle); if reading is **strictly lower than previous ACCEPTED reading on SAME meter + cycle**, hold as `pending_confirmation`; **NOT accepted; NOT silently accepted; NOT in accepted history; NOT auto-corrected; NOT auto meter-replacement; NOTHING auto-chosen; no forecast update; actual consumption unchanged; previous valid forecast would remain (FR-05.2); no forecast update until resolved.** Pending not counted as accepted for lower checks or D-19. (PRD FR-05.3, BR-07(b); human-confirmed Slice-04 deferral now implemented.)
- **Resolution — TWO explicit user choices, never system-chosen:**
  1. **Correct Typo** `resolve_pending_correction`: discard pending; **re-validate corrected value like any new reading** (numeric/non-neg/in-cycle/meter); corrected valid + not lower → accepted; corrected still strictly lower → new pending; invalid → rejected + original pending kept; accepted readings untouched. (AC-05.3)
  2. **Confirm Meter Replacement** `confirm_meter_replacement` (app-workflows): discard pending; **Baseline Management creates a separate meter baseline (BR-10)**; replacement_date + new_meter_id + opening_reading required (not missing; valid; non-numeric/negative rejected; nothing invented); old-meter readings + old baseline preserved; **never subtract old meter's last reading from new meter**; no cross-meter subtraction; no cross-meter rate; atomic; no forecast. (OQ-15 working per ratified ADR-009; PRD OQ-15 open.)
- **Proactive `declare_meter_replacement` (EC-48):** user-confirmed replacement even when new meter's reading NOT lower (e.g. 1500); separate baseline; preserve old; no cross-meter subtraction; nothing auto-chosen. 
- **app-workflows coordination;** Reading owns pending + re-validation; Baseline owns new baseline; no reverse Baseline→Reading; no rules in workflows/UI; one transaction.
- (quality gate: 1200 → 150 pending; Correct Typo →1250 accepted; then 50 pending → Confirm Replacement → MTR-2 baseline 50; old MTR-1 1200/1250 intact.)

**Baseline Management** — uses existing `add_meter_baseline` (separate baseline; no deletion; no reverse). No new table.

**application-workflows/** — `get_pending_readings`, `get_pending_reading`, `resolve_pending_correction`, `confirm_meter_replacement`, `declare_meter_replacement`; published-only; one transaction; no rules.

**delivery-boundary/** — readings page Pending section; two explicit forms (Correct Typo; Confirm Meter Replacement) + nothing-auto-chosen; proactive Declare Meter Replacement; POST `/readings/{id}/correct-typo`, `/readings/{id}/confirm-replacement`, `/meter-replacement`; PRG 303; ValueError→400; no domain rules; no DB. No new tech.

**SQLite** — `reading_status` + pending rows in `reading`; `baseline_meter` separate new meter; one shared DB; ACID; no invented schema; no cross-FK.

## Requirements / ADR coverage (Slice 06)

- **FR-05.3** lower reading flagged + held pending; user corrects or confirms replacement; system doesn't choose; not accepted/updated until resolved.
- **FR-05.2** invalid/pending doesn't update forecast; previous valid remains. **FR-11.5** pending not valid. **FR-11.4/BR-21** preserve; nothing overwritten; accepted untouched.
- **FR-06.2/BR-10** confirmed replacement separate baseline; no treat new as continuation; old history preserved; replacement fields; **no cross-meter subtraction**; recalc not in slice-6; warning-state effect OQ-15 open + Slice-09.
- **BR-07(b)** strictly-lower; pending; two choices; nothing auto. **BR-09** separate baseline retained; no reverse; no scenario.
- **CON-09** separate baselines; preserve history; **CON-03** entered vs projected. **EC-37** lower reading correct-or-confirm; **EC-48** non-lower confirmed replacement. **G-11** execution evidence (tests + uvicorn) — not claimed closed beyond slice.
- **OQ-15** working per ratified ADR-009; **PRD OQ-15 remains open; nothing invented; no claim OQ-15 resolved.** no forecasting (Slice 07); no full threshold (Slice 09).
- ADR-001/002/003/004/006/007/009; no external; no auth; no scheduler; no OCR; no appliance control; no new module/tech; no NFR claimed.

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **175 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06. Warning = third-party `StarletteDeprecationWarning` (httpx2).
  - **Quality gate:** 1200 accepted; **150 strictly lower → pending; nothing auto-chosen**; Correct Typo → **1250 accepted**; (old meter 1200/1250 intact); **50 → pending; Confirm Meter Replacement → MTR-2 baseline opening 50; old MTR-1 baseline + readings 1200/1250 intact; no cross-meter subtraction**; pending cleared. 
  - **EC-48:** proactive + confirmed replacement with **non-lower 1500** → separate baseline; old preserved.
  - BR-07(b) EP/BVA: strictly-lower vs equal vs higher; same meter+cycle; pending not accepted; pending not counted; nothing auto.
  - Negative: corrected invalid (non-numeric/negative/out-of-cycle) rejected + **original pending retained**; replacement missing/invalid replacement_date + new_meter_id + opening_reading rejected; nothing partial; **atomic rollback** (pending not discarded, baseline not added); no forecast table; no baseline change while pending.
  - **pending does not alter actual consumption; no forecast update until resolved.**
  - Architecture conformance green incl. no cross-module internal; **no Baseline→Reading**; no DB in delivery; app-workflows no rules; no forbidden libs.
- Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `PENDING_SHOWN=True`, `TWO_CHOICES=True`, `NOT_AUTO_CHOSEN=True`, `CORRECTED_1250=True`, `PENDING_CLEARED=True`, `OLD_METER_ACCEPTED=[1200,1250]`, `PENDING_COUNT=0`, `NEW_METER_MTR2=True`, `BASELINES=[(MTR-1,1000),(MTR-2,50)]`, `OLD_READINGS_INTACT=[1200,1250]`, `NEW_METER_NO_CROSS_SUBTRACT=50`, `PENDING_AFTER=0`, `ROOT_200=True`; clean uvicorn. PASS.
- Not run / not claimed: no forecasting; no full threshold; no NFR; no acceptance-test execution; no human usability test; G-11 not claimed closed beyond slice; PRD OQs open.

## Conflict / honesty flagged (not silently resolved)

- **OQ-15:** PRD says replacement details open; slice-6 working per checklist + ratified ADR-009 (replacement date + new meter id + opening reading; separate baseline; no cross-meter subtraction; **effect on warnings + remaining-cycle forecast explicitly NOT resolved**; Slice-09 thresholds + Slice-07 forecasting handle separately). Not claimed final; PRD not rewritten.
- slice-4 `submit_reading`/`submit_reading_with_optional_image` now produce `pending_confirmation` for strictly-lower; slice-4 accepted-reading guarantees unchanged (invalid rejected; nothing overwritten); slice-5 image on a lower reading is reference-only on pending; no OCR.

## Assumptions / provisional

- previous accepted reading = latest accepted on same meter + cycle; strictly lower numeric; pending not counted; re-validation reuses reading rules; corrected date defaults pending date; replacement fields required; no invented.
- single local household; no auth; no forecast.

## Next checkmark (after human approval)

Slice 07 — Core Forecasting Engine, Mid-Cycle Initial Estimate & Atomic History Handoff (`FR-04`, `FR-11.2`–`11.4`, `FR-12`, `FR-13`, `BR-06`, `BR-12`, `ADR-008`, `EC-01`, `EC-25`, `EC-26`, `EC-41`, `EC-47`). **Not started.**
