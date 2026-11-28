# plan-v13.md — Snapshot after Slice 13

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 13 — On-Demand Historical Data CSV Export (`FR-16`, `D-20`–`D-22`, `D-27`, `AC-16`, `G-13`)
**Date:** 2026-11-28
**Mode:** AFK execution of a single slice; human review required before Slice 14. Slice 01–12 accepted; ADR-009 ratified; TA additions as recorded.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-008; ADR-009 accepted. No new domain module; no new technology. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD.

## Slice 13 implemented (vertical slice: UI → workflows → published-interface → SQLite read-only → tests)

**On-demand read-only CSV export workflow in `application-workflows/`.**
- `export_history_csv(db_path)` → CSV text; `build_history_csv_rows`. **READ-ONLY; generated on demand; NOT stored; no file on disk; no DB mutation.** 
- gathers via **published interfaces only**: **Reading Management** `list_reading_history` (all accepted readings, original meter/cycle associations, no range filter); **History Management** `list_history` (all historical forecast records, no range filter); **Baseline Management** `list_cycles` (billing-cycle metadata for `billing_cycle`). **NO Forecasting Engine dependency for export (D-22).** no rules in workflows; CSV formatting only; no invented. 
- **D-20 exact header `reading_date,recorded_value,forecast_date,forecast_value,billing_cycle`.** 
- **one row per accepted reading** (`reading_date`,`recorded_value`; `forecast_date`,`forecast_value` EMPTY) + **one row per historical forecast record** (`forecast_date`,`forecast_value`; `reading_date`,`recorded_value` EMPTY). 
- **D-21 unavailable value = EMPTY field; no marker; no zero invented; nothing invented.** 
- **D-22 all history; no range filter; current forecast EXCLUDED.** `billing_cycle` from Baseline. 
- **`app_module_registry` / `app_schema_migrations` no mutation; `initialize_application` idempotent `INSERT OR IGNORE`; no OR REPLACE;** nothing written. 
- **empty history → valid CSV header row, no crash.** `csv` stdlib. 

**`delivery-boundary/`** — `GET /export/history.csv`; **`text/csv`; `Content-Disposition: attachment; filename="history.csv"`;** no mutation; no storage; no domain logic; no DB; **"Export History (CSV)" button.** 

## Requirements / ADR coverage (Slice 13)

- **FR-16.1** export historical readings + forecasts CSV; **FR-16.2** reading dates, recorded values, forecast values, associated billing cycles; **FR-16.3** no modify stored records. 
- **D-20** row structure + exact header; **D-21** empty; **D-22** all + no current + no filter + reading/history/baseline + no FE; **D-27** on-demand not stored. 
- **AC-16.1/AC-16.3/AC-16.4** + **AC-16.2 zero mutation** (row counts + checksums + content identical; no file; no stored). **G-13** evidence; no NFR. 
- ADR-001/002/003/004/006/007/008/009. no invented; no scheduler; no external; no new module/tech. OQ-10 note. 

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **341 passed, 1 warning** (Python 3.14.0, pytest 9.2.0; third-party httpx2). +11 slice-13. 
  - exact header; 5 cols; one row per reading + per historical; empty N/A; **D-21 no zero/marker;** **D-22 2 cycles all history no filter current excluded;** reading empty-forecast + forecast empty-reading; `billing_cycle`; 
  - **AC-16.2 zero mutation row counts + checksums + identical output; no file; no stored; no FE;** `app_module_registry` not mutated (`INSERT OR IGNORE`); 
  - empty history header; UI `text/csv`+attachment+button; conformance PASS.
- Real uvicorn boot + httpx + sqlite3 (clean DB; 2 readings + replaced forecast): `SERVER_READY=True`, `CSV_200=True`, `text/csv`, `attachment; filename="history.csv"`, `HEADER=[reading_date,recorded_value,forecast_date,forecast_value,billing_cycle]`, `NCOLS=True`, `READINGS=3`, `HIST_FORECASTS=1`, `ZERO_MUTATION=True`, `CURRENT_EXCLUDED`, `BUTTON=True`, `ROOT_200=True`. PASS.
- Not run / not claimed: no printable report (Slice 14); no NFR; no acceptance-test execution; no human usability test; G-13 not claimed closed beyond slice.

## Conflict / honesty
None new. FR-16/D-20–D-22/D-27 team-approved; read-only; no invented; `recorded_value` preserved (SQLite REAL e.g. `1010.0`); no current; OQ-10 note. 

## Next checkmark (after human approval)
Slice 14 — On-Demand Printable Monthly Consumption Report (`FR-18`, `D-23`–`D-27`, `D-30`, `AC-18`, `G-15`). **Not started.**
