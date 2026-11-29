# ampCAP — Product Plan & Implementation Summary (Deliverable 4)

## Product Objective
**ampCAP** is a residential household electricity consumption tracker and end-of-cycle forecaster for Pakistan. It helps household bill-payers understand manually entered meter readings, transparent end-of-cycle consumption estimates, uncertainty, thresholds and consumption guidance — without smart-meter integration, automatic readings, OCR, image-based validation, or external tariff services.

**Core capabilities:**
- Manual meter reading entry with validation (numeric, in-cycle, non-negative)
- Actual cycle-to-date consumption derivation (latest reading − opening reading on active meter baseline)
- End-of-cycle forecast estimate with Low/Medium/High confidence (default Low; estimate not actual; not guaranteed)
- Mandatory 200-unit threshold + custom thresholds (150/170/190 protected; mandatory non-removable/disableable)
- In-app-only warnings (no SMS/email/push)
- What-if appliance scenarios (separate from normal forecast/warnings; no appliance control; no savings guarantee)
- Monthly target (household-owned, distinct from 200-unit threshold; actual progress only; no target-based alerts)
- Read-only on-demand CSV export (readings + historical forecasts; no current; no mutation)
- Print-ready monthly report (actual vs actual + actual vs forecast distinct; window.print(); no PDF; zero DB writes)

## Implementation Status
**16 vertical slices complete (Slice 01–Slice 16)** — all 365 tests pass.
- Slice 01: App skeleton, SQLite init, root dashboard, module registry (10 modules)
- Slice 02: Household profile + provider management (FR-07, EC-44/45)
- Slice 03: Billing cycle + meter baseline (FR-01.1, FR-06, BR-09/18, EC-02/12/36)
- Slice 04: Manual meter reading + actual consumption derivation (FR-01, D-19, BR-07a, BR-21)
- Slice 05: Optional reference-only bill image attachment (FR-01.3, BR-19, EC-11/42; no OCR/extraction)
- Slice 06: Lower-reading flagging + confirmed meter replacement (FR-05.3, BR-07b/10, EC-37/48)
- Slice 07: Core forecasting + atomic history handoff (FR-04/11/12/13, ADR-008)
- Slice 08: Potentially outdated forecast status (FR-04.3, BR-08, EC-07; no scheduler)
- Slice 09: Mandatory 200-unit threshold + custom warning lifecycle (FR-03, BR-01–05/13–15/18/20)
- Slice 10: Appliance inventory + what-if scenario simulator (FR-02, BR-16/17; REVISE→RE-TEST→ACCEPT)
- Slice 11: Consumption guidance + verified billing information (FR-08/14, BR-11, EC-27–35/45/46)
- Slice 12: Monthly target + actual progress tracker (FR-17, D-16–19/D-28/D-29/AC-17)
- Slice 13: On-demand read-only historical CSV export (FR-16, D-20–22/D-27/AC-16)
- Slice 14: On-demand printable monthly consumption report (FR-18, D-23–27/D-30/AC-18)
- Slice 15: Architecture conformance + NFR verification (NFR-01–04, AC-X1–X8)
- Slice 16: Demo data seeder + final README + submission package

**UI/UX Polish passes** (delivery-boundary only; templates + CSS):
- Meter Amber theme (Option B), app-style header/footer, system fonts, anti-AI-slop styling
- Card hover lift, button ripple, placeholder shimmer, warning pulse, page-entry fade-in, circular progress ring, empty-state spinner
- Decluttered readings page (hidden bill-image input, no visible uploader, one cycle banner)
- Forecast hero number, plain-English input hints, amber 200-unit treatment, actionable freshness
- Threshold Remove UI for custom thresholds only (protected/mandatory preserved)

## Implementation Assumptions & Open PRD Questions
- **App name:** ampCAP (residential household electricity tracker for Pakistan)
- **Architecture:** Modular Monolith (ADR-001–ADR-009); 10 domain modules; `application-workflows/` and `delivery-boundary/` as supporting areas (not modules); in-process communication; one shared SQLite DB; raw `sqlite3` (no ORM); FastAPI + Jinja2 + uvicorn + pytest (ADR-009 accepted/ratified)
- **No authentication / multi-user / multi-household** (deferred per AGENTS.md)
- **No smart-meter / automatic reading / OCR / image-based validation** (bill images are optional reference-only attachments)
- **No SMS / email / push** (in-app-only warnings)
- **No external tariff service** (verified-only billing; no universal coverage; no invented tariff facts)
- **No background scheduler** (on-demand recalculation + freshness check on request)
- **PRD status:** Not yet human/team-final-validated; OQ-01–OQ-24 + G-01–G-12 remain open; OQ-25–OQ-36 TA additions decided (D-16–D-31); PRD Appendix C is proposal status, not auto-accepted
- **Open questions preserved:** OQ-01/02/08/13 (external evidence for tariffs), OQ-04 (label correctness), OQ-10 (retention), OQ-12 (attachments working values), OQ-15 (replacement effects), OQ-16 (outdated conditions), OQ-22 (appliance schema + what-if formula — ratified Release-1 provisional), OQ-23 (platform/access)

## Dependencies
- Python 3.11+ (developed/tested on 3.14.0)
- FastAPI, uvicorn, jinja2, pytest, python-multipart (or stdlib `email` for multipart parsing)
- SQLite (single shared file, raw `sqlite3`, no ORM)
- No external CDNs, npm packages, third-party Python dependencies (100% offline-capable)

## Acceptance Criteria References
- **FR-01–FR-08, FR-11–FR-14, FR-16–FR-18** implemented end-to-end (UI→workflows→published-interface→SQLite→tests)
- **BR-01–BR-21** threshold/reading/cycle/replacement rules implemented
- **D-16–D-31** TA decisions implemented (monthly target, target progress, CSV export, printable report)
- **AC-X1–X8** scope checks inspected via NFR-03/NFR-04
- **NFR-01–NFR-04** measured (NFR-01: 20 round-trips total 0.3535s, 95% <5.0s; NFR-02: automated timed walkthrough 0.0526s <120s, human pending G-10; NFR-03: forecast transparency inspected; NFR-04: data integrity measured)

## Version History
Preserved version snapshots:
- `docs/plans/plan-v01.md` through `docs/plans/plan-v16.md` (numbered snapshots)
- `docs/plans/plan-v10-revised.md` (Slice 10 revision snapshot)

## Known Limitations
- Single local household; no auth/multi-user (deferred)
- Manual readings only (no automatic meter reading)
- Unverified Pakistani tariff rates (no fabricated verified tariffs shipped; OQ-01/02/08/13 open)
- Non-idempotent demo seeder — requires fresh `data/app.db` (run `python scripts/seed_demo.py` on clean DB)
- NFR-02 human usability test pending (G-10)
- PRD not yet human/team-final-validated

## Build Commands
```powershell
# One-click launcher (Windows)
start.bat

# One-click launcher (Mac/Linux)
./start.sh

# Manual run
$env:APP_DB_PATH = "<repo-root>\data\app.db"
python -m uvicorn app:app --app-dir delivery-boundary

# Seed demo data (fresh DB required)
python scripts/seed_demo.py

# Run full test suite
python -m pytest -v   # 365 passed, 0 failed
```

## Routes (15 GET + POST endpoints)
`/`, `/settings`, `/cycles`, `/readings`, `/readings/{id}/correct-typo`, `/readings/{id}/confirm-replacement`, `/meter-replacement`, `/forecast`, `/thresholds`, `/thresholds/remove`, `/target`, `/target/clear`, `/scenarios`, `/appliances`, `/guidance`, `/billing`, `/export/history.csv`, `/reports/monthly`, `/static/style.css`, `/static/styles.css`, `/attachments/<name>` (read-only)
