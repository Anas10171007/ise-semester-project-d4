# ampCAP — Household Electricity Consumption Forecasting Application (Pakistan)

**Deliverable 4 — Modular Monolith.** Residential household bill-payers in Pakistan: understand manually entered meter readings, transparent end-of-cycle **estimates**, uncertainty, the mandatory **200-unit** threshold + configured thresholds, in-app-only warnings, appliance + separate what-if scenarios, verified-only billing, household monthly target, CSV export, printable report.

> **Status honesty.** PRD `Final_Validated_PRD.md` is **not yet human/team-final-validated**; **OQ-01–OQ-24 + G-01–G-12 remain open**; **OQ-25–OQ-36 TA additions decided (D-16–D-31)**; Appendix C is proposal status; **nothing here claims PRD validation, accuracy, or NFR-met beyond measured outputs.** No invented rules/facts. See `docs/adr/`. Source PRD not rewritten.

## Architecture
**Modular Monolith** (`ADR-001`): **10 domain modules** under `modules/<name>/` (`README.md`, `published-interface/interface.py`, `internal/`), in-process **published-interface-only** communication, **one shared SQLite DB + logical ownership + ACID**, `application-workflows/` coordination (no rules/data), `delivery-boundary/` presentation (no rules/no DB). No new module; no external service; no auth; no OCR; no smart-meter; no appliance control; no scheduler; in-app-only warnings; no unverified tariff/protected-status/bill claims. **`ADR-001`–`ADR-009`.** **`ADR-009` accepted/ratified:** Python 3.11+ / FastAPI / SQLite / Jinja2 / pytest / raw sqlite3 (no ORM) + working-decision ledger.

## UI Theme

**Meter Amber** (Option B) dark slate theme: `--bg #0b0d0e`, `--card #1a1c1e`, `--accent #d97706`, `--warn #ef4444`, 8px card/button radii, system-font typography, 64px app header, CSS-only animations (card hover lift, button ripple, placeholder shimmer, warning pulse, page-entry fade-in), 44px high-contrast form controls, `@media print` white-paper stylesheet on the monthly report. Mobile-responsive (360px breakpoint, zero horizontal overflow).

## Local setup (exact)
Requires **Python 3.11+** (developed/tested on 3.14). 

```powershell
# from repo root
python -m venv .venv
. .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```
(or `python -m pip install fastapi uvicorn jinja2 pytest httpx`). 

## One command demo seeder
```powershell
python scripts/seed_demo.py
```
Populates `data/app.db` (override `APP_DB_PATH`) with realistic Pakistani residential demo data **through `application-workflows/` + published interfaces (no raw SQL)**: completed **Cycle 1 (160 units actual)**, active **Cycle 2**, confirmed **meter replacement** (old-meter history preserved; no cross-meter subtraction), **triggered mandatory 200-unit warning + custom thresholds**, separate **What-If AC reduction scenario**, active **monthly target (<200) with Recorded to Date progress**, **verified vs unverified provider disclosure** (no invented verified tariffs; OQ-01/02/08/13 open), **CSV export readiness**, **printable monthly report readiness**. No background process; no auth. **Smoke test:** `tests/slice_16/test_demo_seeder.py`.

## Run the app (uvicorn)

### One-click launcher (Windows)
Double-click **`start.bat`** at the repo root. It sets `APP_DB_PATH` and starts uvicorn. Then open **http://127.0.0.1:8000**.

### One-click launcher (Mac/Linux)
Run **`./start.sh`** at the repo root. Then open **http://127.0.0.1:8000**.

### Manual
```powershell
$env:APP_DB_PATH = "<repo-root>\data\app.db"
python -m uvicorn app:app --app-dir delivery-boundary
# http://127.0.0.1:8000
```
`GET /` dashboard (initializes SQLite; confirms 10 modules). Routes: `/settings`, `/cycles`, `/readings`, `/forecast`, `/thresholds`, `/appliances`, `/scenarios`, `/guidance`, `/billing`, `/target`, `/export/history.csv`, `/reports/monthly`. 

## Run tests (pytest)
```powershell
python -m pytest            # full suite (functional + negative + EP/BVA + architecture-conformance + NFR)
python -m pytest tests/architecture-conformance
python -m pytest tests/nfr -s
```
Latest measured: **365 passed, 1 warning** (third-party `httpx2`, not project code). Evidence `docs/evidence/test-results.md`, `docs/evidence/pytest-output.txt`. NFR-01 measured 95% <5.0s; NFR-02 automated `<2min` (human validation pending G-10); NFR-03/04 inspected. **No test claimed unless executed + output retained.**

## Live demo walkthrough (step-by-step)
1. `python scripts/seed_demo.py`. 
2. `uvicorn app:app --app-dir delivery-boundary`. 
3. **`GET /`** dashboard → 10 modules + DB. 
4. **`/settings`** household label + optional provider (selection-only; no verified tariffs). 
5. **`/cycles`** cycle dates + meter baseline; start new cycle (BR-09/BR-18 reset; nothing carried over; `end_date >= start+1`; reject `end_date <= start_date`). 
6. **`/readings`** manual reading (numeric, in-cycle, non-negative; invalid rejected + prior untouched; optional reference-only bill image PNG/JPG/JPEG/WEBP ≤5MB no OCR; lower-reading pending → Correct Typo / Confirm Meter Replacement / Declare; BR-07/10). 
7. **`/forecast`** Low-confidence estimate; not actual; no real-time; relationship to 200; change explanation; `Potentially Outdated` (no scheduler); history; atomic ADR-008. 
8. **`/thresholds`** 150/170/190 protected + mandatory **200** + custom; unrounded `>=`; one consolidated; silent re-arm; dismissal; persistent 200; in-app only. 
9. **`/appliances`** + **`/scenarios`** What-If (scenario-only; no normal change; no appliance control; no savings guarantee; OQ-22 provisional). 
10. **`/guidance`** non-prescriptive; **`/billing`** verified-only + disclosure (no unverified claims; OQ-01/02/08/13 open). 
11. **`/target`** monthly target `>0`/`<200`/≤1 decimal; **Recorded to Date** actual progress; `remaining=max(0,...)`; no target-based alerts; no effect on 200/thresholds; persists; no history. 
12. **`/export/history.csv`** read-only on-demand CSV (D-20/21/22; no current; no mutation; not stored). 
13. **`/reports/monthly`** print-ready `@media print`; **Print Report → `window.print()`**; actual vs actual + actual vs forecast distinct; `not available`; no PDF; no storage. 

## Deliverable 4 submission artifacts
- `docs/plans/plan-v01.md` … `plan-v16.md` (numbered snapshots; Slice 10 `plan-v10.md` + `plan-v10-revised.md`). 
- `docs/evidence/workflow-evidence-log.md` (all slices; HITL decisions; **Slice 10 REVISE → re-test → ACCEPT**; revised/rejected AI outputs; no unverified claims). 
- `docs/evidence/test-results.md`, `docs/evidence/pytest-output.txt`, `docs/evidence/group-contribution-log.md`. 
- `docs/Final_Project_Report.md` (implemented scope; `ADR-001`–`ADR-009`; engineering challenges/revisions; **8-section CCP Analysis**; known limitations/open PRD; group contributions). 
- `docs/adr/`. `AGENTS.md`, `architecture.md`, `Final_Validated_PRD.md`, `IMPLEMENTATION_CHECKLIST.md` unchanged.
