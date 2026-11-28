# plan-v14.md — Snapshot after Slice 14

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 14 — On-Demand Printable Monthly Consumption Report (`FR-18`, `D-23`–`D-27`, `D-30`, `AC-18`, `G-15`)
**Date:** 2026-11-28
**Mode:** AFK execution of a single slice; human review required before Slice 15. Slice 01–13 accepted; ADR-009 ratified; TA additions as recorded.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-008; ADR-009 accepted. No new domain module; no new technology. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD.

## Slice 14 implemented (vertical slice: UI → workflows → published-interface → SQLite read-only → tests)

**Reading Management `get_cycle_to_cycle_delta` (D-23, D-24, D-26).** read-only; compares report cycle's **actual recorded consumption** (D-19) vs immediately preceding cycle's actual; **actual vs actual in units; difference in units; not forecast.** `delta_units`. **`"not available"` + clear reason if either cycle lacks defensible actual OR no prior cycle (D-24). no invented.** previous cycle resolved by caller (app-workflows via Baseline). 

**Report composition in `application-workflows/get_monthly_report`.** read-only; no domain rules; pulls:
- **cycle dates (Baseline):** `start_date`,`end_date`,`cycle_label`,`status`,`is_active_today`. 
- **actual + delta (Reading):** `actual` (D-19 `consumed_to_date`, `to_date` if active, not forecast; `unavailable` not invented); `cycle_to_cycle_delta`. 
- **current forecast at generation (Forecasting `get_current_forecast`, NOT recalc; no DB write; D-25):** `end_of_cycle_forecast`, `label "Forecast Estimate"`, `confidence`, `generated_at`, `is_forecast/is_estimate`, **`to_date_label` if cycle still active (D-23)**; `not available` no invented. 
- **immediately preceding cycle** (Baseline ordered; actual previous). 
- **`actual_vs_forecast_distinct`.** 

**`FR-18.1/18.2/18.3`; `AC-18.1/18.2/18.3/18.4/18.5/18.6/18.7`.** 

**`D-27` read-only on-demand not stored; `D-30` print-ready printed through user's device; no PDF/other file.** **`D-23` actual vs actual; `D-24` not available; `D-25` estimate + confidence + generated + to date; `D-26`.** no invented; no DB writes. 

**`GET /reports/monthly`.** print-ready HTML + `@media print` + **Print Report → `window.print()`.** optional `cycle_id`. no domain rules; no DB. 

**Quality gate verified:** Cycle 1 (160 actual) + active Cycle 2 (95 actual to date, current forecast) → cycle dates; **95 units (to date) actual**; **-65 units vs previous cycle actual vs actual**; **forecast (Forecast Estimate, confidence, generated, to date) separate;** first cycle → **"not available" + reason**; **zero DB writes;** print-ready + `window.print()`; no PDF. 

**`AC-18.4` zero DB writes.** `initialize_application` idempotent `INSERT OR IGNORE` (slice-13); `get_current_forecast` read-only (NOT `recalculate_forecast`); no writes. 

## Requirements / ADR coverage (Slice 14)
- FR-18.1/18.2/18.3; D-23/D-24/D-25/D-26; D-19; D-27; D-30; AC-18.1/2/3/4/5/6/7; G-15; CON-03; no invented; no NFR. 
- ADR-001/002/003/004/006/007/008/009. no new module/tech; no scheduler; no external; no OCR. 

## Quality gates — actual results (executed; output retained)
- `python -m pytest -v` → **351 passed, 1 warning** (Python 3.14.0, pytest 9.2.0; third-party httpx2). +10 slice-14. 
  - delta -65 actual vs actual; not available first/no-reading/no-prior; not forecast; 
  - report 95 to date + -65 + forecast separate estimate+confidence+generated+to-date + cycle dates; no current→not available; **AC-18.4 zero DB writes**; first cycle not available + still generated; no invented; 
  - print-ready `@media print` + `window.print()` + Print Report + no PDF; conformance PASS.
- Real uvicorn boot + httpx + sqlite3 (clean DB; C1 160 + C2 95 + forecast): `SERVER_READY=True`, `REPORT_200=True`, `PRINT_READY=True`, `CYCLE_DATES=True`, `ACTUAL_95_TODATE=True`, `MINUS65=True`, `FORECAST_ESTIMATE=True`, `NO_PDF=True`, `ZERO_DB_WRITES=True`, `ROOT_200=True`. PASS.
- Not run / not claimed: no NFR; no acceptance-test execution; no human usability test; G-15 not claimed closed beyond slice; nothing invented; PRD OQs open.

## Conflict / honesty
None new. FR-18/D-23–D-27/D-30 team-approved; read-only; `get_current_forecast` not recalc (no write); `to date`; no invented; OQ-04 confidence note. 

## Next checkmark (after human approval)
Slice 15 — Architecture Conformance, Quality Gate Test Suite & NFR Verification (`NFR-01`–`NFR-04`, `AC-X1`–`AC-X8`, `G-10`). **Not started.**
