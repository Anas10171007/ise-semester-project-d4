# Test Results — Slice 15 (Stage 5 verification)

**Date:** 2026-11-28. **Environment:** Python 3.14.0, pytest 9.2.0, FastAPI app; Windows. **No test is claimed unless actually executed; outputs retained.** (AGENTS.md.)

## Full suite (actual)
- `python -m pytest` → **363 passed, 1 warning in ~16s.** The single warning is third-party `StarletteDeprecationWarning` re `httpx2` from `fastapi.testclient`, not project code. 
- `python -m pytest -v` verbose output retained: `docs/evidence/pytest-output.txt`. 
- Consolidated coverage across **Slices 02–14** + **Slice 01** + **architecture-conformance** + **NFR**: functional + negative + **Equivalence Partitioning / Boundary Value Analysis** per slice. 
- `python -m pytest tests/architecture-conformance` → **15 passed.** 
- `python -m pytest tests/nfr` → **5 passed.** 

## Architecture-conformance (Gate 3; `tests/architecture-conformance/test_boundaries.py` + `test_module_structure.py`)
**`tests/architecture-conformance/test_boundaries.py`** (Slice 15; AST/import) proves:
1. **zero cross-module `internal/` imports** (`test_zero_cross_module_internal_imports`);
2. **zero Reading Management imports inside Baseline Management** (no reverse; D-09; `test_zero_reading_imports_in_baseline`);
3. **zero DB access** in `delivery-boundary/` (`test_zero_db_access_in_delivery_boundary`) **and zero module-table DB access in `application-workflows/`** (infra `app_*`/`sqlite_master` only; `test_zero_module_db_access_in_application_workflows`) **and no domain rules / no module bypass** (`test_no_domain_business_rules_in_delivery_and_workflows`);
4. **zero forbidden libraries** — OCR (pytesseract/tesseract/easyocr/cv2/paddleocr), **schedulers** (apscheduler/schedule/celery/rq/dramatiq/huey + no background threads), **email/SMS/push** (smtplib/twilio/sendgrid/...), **smart-meter** (paho/mqtt/pymodbus/pyserial) (`test_zero_forbidden_libraries`, `test_no_background_scheduler_threads`).
**`test_module_structure.py`** also proves 10-module structure; no `application-workflows`/`delivery-boundary` as modules; ADR-009; etc. **15 passed.**

## AC-X1–AC-X8 (actual; retained outputs)
- **AC-X1** thresholds intact 150/170/190 + mandatory 200, no removal; etc. (Slice 09; `test_acx_scope_flags`). 
- **AC-X2** warning lifecycle in-app only + no external (Slice 09; `test_acx_scope_flags`). 
- **AC-X3** reading/baseline integrity (Slices 04/06/10 NFR-04; `test_nfr04_record_preservation`). 
- **AC-X4** scope: no OCR/extraction/auto-fill; no external notification; no unverified tariff/protected claims (Slices 05/11; `test_acx_scope_flags`; conformance no-forbidden). 
- **AC-X5** NFR-01 measured below. **AC-X6** NFR-02 automated below. **AC-X7** NFR-03 below. **AC-X8** NFR-04 below. 

## NFR-01 — Forecast Performance (MEASURED; not just claimed)
- **Test:** `tests/nfr/test_nfr.py::test_nfr01_twenty_roundtrips_under_5s`. **20 consecutive reading-submission + forecast-recalculation round-trips.** 
- **Measured (actual run):** per-round-trip seconds `[0.0165, 0.0169, 0.0187, 0.0206, 0.0205, 0.0173, 0.0191, 0.0208, 0.0175, 0.0188, 0.0170, 0.0179, 0.0200, 0.0162, 0.0155, 0.0160, 0.0158, 0.0158, 0.0156, 0.0171]`; **total = 0.3535s; max = 0.0208s; min = 0.0155s; 95% < 5.0s = True.** 
- **Target:** 95% of valid reading submissions display updated forecast within 5.0s under defined normal test conditions (this environment; small local SQLite). **PASS (measured).** Test conditions documented; not a universal guarantee. 

## NFR-02 — Usability (automated timed; human validation pending)
- **Target:** 90% of representative first-time testers enter reading + billing date within 2 minutes unaided under defined conditions. **Participant selection + test conditions TBD (PRD); G-10.** 
- **Slice-15 automated:** defined first-time entry walkthrough (household optional + cycle + reading + recalc). **`test_nfr02_first_time_walkthrough_under_2min`.** **Measured elapsed = 0.0526s < 120s. PASS (automated timed).** 
- **NOT claimed:** human 90% unaided; **human usability test not executed; NFR-02 human validation pending (G-10).** 

## NFR-03 — Forecast Transparency (MEASURED inspection)
- **Test:** `tests/nfr/test_nfr.py::test_nfr03_forecast_transparency`. Inspected forecast states: **unavailable + available + current + potentially-outdated + scenario.** 
- **`test_nfr03...`.** every displayed forecast identified as **estimate**, has **Low/Medium/High** confidence, **distinguishable from entered readings**; `real_time_monitoring` not implied. **PASS.** **Label correctness vs PRD not claimed (OQ-04; confidence Low default ratified ADR-009).** scenario separate. 

## NFR-04 — Data Integrity & History Preservation (MEASURED)
- **Test:** `tests/nfr/test_nfr.py::test_nfr04_record_preservation`. 
- record preservation across **invalid reading submissions** (nothing overwritten), **cycle resets/new cycle** (prior intact + archived; separate fresh baseline; BR-09/BR-18/21), **meter replacement** (old + new meter baselines; no cross-meter subtraction; old readings preserved; BR-10). **PASS.** no mixing cycles/meters. 
- slice-13/14 read-only export/report zero-mutation; slice-8; etc. 

## G-10
**Test environment + workload + participants defined for measured automated checks (this env; local SQLite; 20 round-trips; automated walkthrough). Human usability test + representative-participant conditions still TBD/pending; no unverified human claim.** NFR targets accepted by team (PRD Rev 18) but **not claimed met beyond measured outputs above.** 

## Notes
No claim beyond executed outputs. No OCR/smart-meter/scheduler/SMS/email/push/auth/unverified-tariff. No scenario contamination. `test-results.md` + `pytest-output.txt`.
