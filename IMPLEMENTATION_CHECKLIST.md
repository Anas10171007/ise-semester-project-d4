# Master Vertical-Slice Implementation Checklist (Deliverable 4)
**Project:** Household Electricity Consumption Forecasting Application (Pakistan)  
**Target Architecture:** Modular Monolith (10 Domain Modules + `application-workflows/` + `delivery-boundary/`)  
**Execution Rule:** Work strictly **ONE `[ ]` checkmark at a time**, top-to-bottom. Never skip ahead or build horizontal layers.

---

## Master Prompt & Operating Rules for OpenCode (And Claude Fallback)

Copy-paste this block when starting a session with OpenCode or handing off to Claude:

> You are implementing the Household Electricity Consumption Forecasting Application for Deliverable 4. Read `AGENTS.md`, `architecture.md`, `Final_Validated_PRD.md`, `docs/adr/*.md`, and `IMPLEMENTATION_CHECKLIST.md` before writing code.
>
> **Strict Rules for Every Turn:**
> 1. **One Slice Per Turn:** Implement ONLY the single next unchecked `[ ]` slice in `IMPLEMENTATION_CHECKLIST.md`. Stop immediately after completing that slice and wait for human review.
> 2. **Strict Vertical Slice:** Every feature slice must deliver end-to-end functionality across UI (`delivery-boundary/`) → workflow coordination (`application-workflows/`) → domain modules via `published-interface/` → SQLite persistence → automated tests.
> 3. **Architecture Guardrails (`AGENTS.md` & `ADR-001`–`ADR-008`):**
>    - Keep all 10 domain modules strictly isolated under `modules/<module-name>/` (`README.md`, `published-interface/`, `internal/`).
>    - Never import another module's `internal/` code or query another module's tables directly; call `published-interface/` only.
>    - Keep `application-workflows/` and `delivery-boundary/` free of domain business rules and direct DB queries.
>    - Preserve the one-way dependency `Reading Management -> Baseline Management` (never reverse it).
>    - Keep `Scenario Management -> Forecasting Engine` isolated from normal forecasts and normal warning states.
>    - Enforce atomic replacement + history preservation when a new forecast replaces the current forecast (`History Management`).
>    - Never add OCR, smart-meter polling, background schedulers, SMS/email/push alerts, authentication, or unverified tariff/protected-status claims.
> 4. **Quality Gates & Testing:** Run functional tests, negative tests, and relevant Equivalence Partitioning (EP) / Boundary Value Analysis (BVA) tests for the slice. Never claim a test passed unless you actually ran it and show its output.
> 5. **Living Artifacts (Mandatory for D4 Marks):**
>    - Save an updated numbered snapshot `docs/plans/plan-vXX.md` (incrementing `v01`, `v02`, ...) at the end of every slice.
>    - Append an entry to `docs/evidence/workflow-evidence-log.md` recording the slice ID, requirements, HITL/AFK mode, tests run, pass/fail results, and `plan-vXX.md` version.
> 6. **Mandatory Handoff Summary:** End EVERY response with the exact `HANDOFF SUMMARY` block below so the human supervisor can review the slice in Gemini or hand off to Claude if token/rate limits are reached.

### Required `HANDOFF SUMMARY` Format (Must Appear at the End of Every AI Response)
```text
==================== HANDOFF SUMMARY ====================
Completed Slice: [Slice XX — Title]
Status: [Ready for Human Review | Needs Clarification]
PRD / ADR Coverage: [FR-xx, BR-xx, AC-xx, ADR-xxx]
Files Created / Modified:
- [path/to/file1]
- [path/to/file2]
Architecture & Boundary Checks:
- [Confirm published-interface isolation, no business rules in workflows/UI, etc.]
Tests Executed (Actual Results):
- [Test name / command] -> [PASS / FAIL + key assertion]
Living Artifacts Updated:
- Plan snapshot: docs/plans/plan-vXX.md
- Evidence log: docs/evidence/workflow-evidence-log.md
Suggested Git Commit Message:
- feat(slice-XX): <concise summary>
Next Checkmark to Execute After Approval:
- [Slice YY — Title]
=========================================================
```

---

## Implementation Checkmarks (16 Thick Vertical Slices)

### Phase 1: Stage 2 Validation, Tech Stack Lock & Project Foundation

- [x] **Slice 01: Stage 2 Context Validation, Tech Stack Lock (`ADR-009`), Living Plan (`plan-v01.md`) & App Skeleton**
  - **Scope & Deliverables:**
    - Resolve PRD open questions (`OQ-01`–`OQ-24`) using the concrete working decisions in `Final_Validated_PRD.md` Appendix C (explicit start/end cycle dates, cycle-to-date + observed daily rate × remaining days, Low confidence default, unrounded threshold comparison, non-removable 200-unit mandatory warning, reference-only image limits) and document them in `docs/adr/ADR-009-tech-stack-and-working-decisions.md`.
    - Lock the zero-friction local stack in `ADR-009` (with alternatives and trade-offs documented for the final CCP report): **Python 3.11+**, **FastAPI**, **SQLite** (single shared DB with module-prefixed tables and ACID transactions), **Jinja2 + semantic HTML/CSS/Vanilla JS** for `delivery-boundary/`, and **pytest** for verification.
    - Scaffold the exact directory layout from `architecture.md`: `modules/` with all 10 domain modules (`household_management`, `reading_management`, `baseline_management`, `forecasting_engine`, `threshold_management`, `appliance_management`, `scenario_management`, `billing_information`, `history_management`, `guidance_management`), each containing `README.md`, `published-interface/` (`interface.py`), and `internal/`; plus `application-workflows/`, `delivery-boundary/`, `tests/architecture-conformance/`, `docs/plans/plan-v01.md`, `docs/evidence/workflow-evidence-log.md`, and `docs/evidence/group-contribution-log.md`.
    - Build a working root dashboard route (`GET /`) in `delivery-boundary/` that initializes SQLite tables and confirms all 10 modules are wired in-process.
  - **Quality Gate Checks:**
    - *Functional:* App boots cleanly (`uvicorn`), initializes SQLite schema, and renders `GET /` with HTTP 200.
    - *Architecture (Gate 3):* Every module has `README.md`, `published-interface/`, and `internal/`; `ADR-009` documents at least 2 rejected alternatives and trade-offs.

---

### Phase 2: Household Setup, Baselines, Manual Readings & Meter Replacement

- [x] **Slice 02: Household Profile Setup, Reuse Across Cycles & Provider Management (`FR-07`, `EC-44`, `EC-45`)**
  - **Scope & Deliverables:**
    - Implement `Household Management` (`internal/` repository + `published-interface/`) and `Billing Information` provider profile storage so users can create, edit, and persist common household details (household label, optional provider selection from Pakistani residential providers such as IESCO, LESCO, K-Electric, MEPCO, FESCO, PESCO, HESCO, SEPCO, QESCO, TESCO, or "Other/Unlisted") and pre-populate them when starting a new cycle (`FR-07.1`, `FR-07.2`).
    - Ensure meter readings and billing dates are never carried over from previous cycles (`FR-07.3`).
    - Handle provider changes (`EC-45`): changing the saved provider invalidates/clears any prior provider-specific tariff verification status so old-provider tariff rules are never applied to the new provider.
    - Build the Household & Provider Settings UI in `delivery-boundary/` coordinated via `application-workflows/`.
  - **Quality Gate Checks:**
    - *Functional:* Save household label + provider -> reload -> values persist and pre-populate new-cycle form; edit details -> updates persist (`EC-44`).
    - *Negative:* Change provider from Provider A to Provider B -> old provider verification state is cleared (`EC-45`); blank household label still works without blocking forecasting.

- [x] **Slice 03: Billing-Cycle & Meter Baseline Configuration and New-Cycle Reset (`FR-01.1`, `FR-06.1`, `FR-06.3`, `FR-06.4`, `BR-09`, `BR-18`, `EC-02`, `EC-12`, `EC-36`)**
  - **Scope & Deliverables:**
    - Implement `Baseline Management` (`published-interface/` + `internal/`) to create and retrieve active billing cycles (explicit `start_date`, `end_date`, `cycle_label`) and meter baselines (`meter_id`, `opening_reading`, `baseline_date`, `cycle_id`), plus calculate elapsed days and remaining days consistently (`OQ-03`).
    - Enforce fresh cycle baselines (`BR-09`): starting a new billing cycle archives/closes the prior cycle without carrying forward the previous cycle's consumption total, and coordinates via `application-workflows/` with `Threshold Management` to reset cycle-specific warning trigger states to `armed` while preserving configured threshold values (`BR-18`, `EC-39`).
    - Build the Billing Cycle Setup UI in `delivery-boundary/`.
  - **Quality Gate Checks:**
    - *Functional:* Create Cycle 1 -> start Cycle 2 -> Cycle 1 history stays intact, Cycle 2 starts with 0 carried-over consumption, and warning states reset to `armed`.
    - *Negative & BVA:* Reject missing dates (`EC-02`, `EC-36`), reject `end_date <= start_date`, and test boundary dates (e.g., 1-day cycle, cycle ending today = 0 remaining days).

- [x] **Slice 04: Manual Meter-Reading Entry, Validation & Actual Consumption Derivation (`FR-01`, `FR-05.1`, `FR-05.2`, `FR-11.1`, `FR-11.5`, `BR-07(a)`, `BR-21`, `D-19`, `EC-03`, `EC-06`)**
  - **Scope & Deliverables:**
    - Implement `Reading Management` (`published-interface/` + `internal/`) to accept manual meter readings (`reading_value`, `reading_date`, optional note) tied to the active cycle and meter baseline.
    - Enforce the one-way dependency `Reading Management -> Baseline Management` (`ADR-002`, `D-09`): `Reading Management` fetches active cycle/baseline info from `Baseline Management` to validate reading dates and derive actual cycle-to-date consumption (`D-19`), returning `"unavailable"` rather than inventing numbers when no valid opening baseline exists.
    - Reject invalid inputs without overwriting accepted readings (`BR-07(a)`, `BR-21`).
    - Build the Manual Reading Entry screen and Reading History list in `delivery-boundary/`, visually labeling values as **Entered Meter Readings** (`CON-03`).
  - **Quality Gate Checks:**
    - *Functional:* Enter opening baseline 1000 and reading 1085 -> actual cycle-to-date consumption derives as `85.0` units; reading history preserves both entries with cycle/meter IDs.
    - *Negative & EP/BVA:* Reject non-numeric, negative (`-5`), missing values, and reading dates outside `[cycle.start_date, cycle.end_date]`; confirm prior valid readings remain untouched (`EC-03`, `EC-06`).

- [x] **Slice 05: Optional Reference-Only Bill Image Attachment (`FR-01.3`, `BR-19`, `CON-05`, `EC-11`, `EC-42`, `G-04`)**
  - **Scope & Deliverables:**
    - Extend `Reading Management` and the billing-entry UI to allow optional bill image uploads (`PNG`, `JPG`, `JPEG`, `WEBP`, max 5 MB per `OQ-12`), storing the file locally under `data/attachments/` and linking its reference metadata to the reading/cycle record.
    - Strictly enforce `BR-19` and `CON-05`: implement zero OCR, zero text extraction, and zero auto-fill. If the user attaches a bill image but leaves reading value or billing dates blank, reject submission and explicitly prompt for manual entry (`EC-11`, `EC-42`).
  - **Quality Gate Checks:**
    - *Functional:* Submit reading with valid PNG/JPG image -> attachment saved and viewable as reference; submit reading without image -> succeeds normally (`AC-01.3`).
    - *Negative & BVA:* Upload image with empty reading value -> rejected with prompt for manual entry (`EC-11`); reject unsupported file types (`.exe`, `.pdf`) or files `> 5 MB`.

- [x] **Slice 06: Lower-Reading Flagging & Confirmed Meter Replacement Flow (`FR-05.3`, `FR-06.2`, `BR-07(b)`, `BR-10`, `EC-37`, `EC-48`, `G-11`)**
  - **Scope & Deliverables:**
    - Implement lower-reading interception in `Reading Management` (`BR-07(b)`): when a submitted reading is strictly lower than the previous accepted reading on the same meter and cycle, hold it in `pending_confirmation` status without accepting it or updating forecasts.
    - Build the UI resolution prompt offering two explicit choices (never chosen automatically by the system): (1) **Correct Typo** (re-validates corrected number), or (2) **Confirm Meter Replacement** (collects replacement date, new meter identifier, and opening reading on the new meter per `OQ-15`).
    - Also support proactive **Declare Meter Replacement** even when the new meter's reading is not lower (`EC-48`). Coordinate via `application-workflows/` so `Baseline Management` creates a separate meter baseline (`BR-10`), preserves all old-meter readings separately, and never subtracts the old meter's last reading from the new meter's reading.
  - **Quality Gate Checks:**
    - *Functional:* Enter 1200, then enter 150 -> held pending; choose "Correct Typo" to 1250 -> accepted; enter 50 -> choose "Confirm Meter Replacement" -> new meter baseline starts at 50, old meter history (1200, 1250) stays intact (`EC-37`). Also test confirmed replacement with non-lower reading 1500 (`EC-48`).
    - *Negative:* Verify pending reading does not alter actual consumption or trigger forecast recalculation until resolved.

---

### Phase 3: Core Forecasting Engine, Freshness & Threshold Warning Lifecycle

- [x] **Slice 07: Core Forecasting Engine, Mid-Cycle Initial Estimate & Atomic History Handoff (`FR-04`, `FR-11.2`–`11.4`, `FR-12`, `FR-13`, `BR-06`, `BR-12`, `ADR-008`, `EC-01`, `EC-25`, `EC-26`, `EC-41`, `EC-47`)**
  - **Scope & Deliverables:**
    - Implement `Forecasting Engine` (`published-interface/` + `internal/`) and `History Management` (`published-interface/` + `internal/`).
    - Calculation rule (`OQ-17`): using cycle dates (`Baseline Management`) and accepted readings (`Reading Management`), compute observed daily consumption rate from valid readings on the active meter baseline and project `end_of_cycle_forecast = cycle_to_date_consumption + (observed_daily_rate * remaining_days)`. If only one reading exists and no defensible baseline/rate exists, refuse to invent a number and return an actionable explanation requesting a second reading or opening baseline (`FR-11.3`, `EC-01`, `EC-41`, `EC-47`).
    - Assign confidence label (`Low`, `Medium`, `High` — defaulting conservatively to `Low` when history is limited per `OQ-04`), visually distinguish **Entered Readings** from **Projected Forecast Estimates** (`FR-04.2`, `FR-12.2`, `NFR-03`), and generate a plain-language change explanation (`FR-13`: input change vs. remaining-day change without conflating forecast change with actual consumption change per `EC-26`).
    - Enforce `ADR-008` in `application-workflows/`: when a new forecast replaces the current forecast, execute a single SQLite transaction that archives the previous current forecast into `History Management` and writes the new current forecast into `Forecasting Engine` atomically (never storing intermediate/failed calculations).
  - **Quality Gate Checks:**
    - *Functional:* Submit 2 valid readings in active cycle -> forecast calculates, displays `Low/Medium/High` badge, distinguishes actuals vs. projection, and explains delta; submit 3rd reading -> prior forecast moves to `History Management` atomically (`AC-11.3`, `AC-13`).
    - *Negative & BVA:* Single reading without baseline -> returns "insufficient data" message instead of fabricating a forecast (`EC-01`); join 1 day before cycle end (`EC-41`); simulate DB failure during handoff to confirm atomic rollback (`ADR-008`).

- [x] **Slice 08: Missed Readings & Potentially Outdated Forecast Status (`FR-04.3`, `FR-05.4`, `FR-12.1`, `BR-08`, `UL-19`, `EC-07`, `G-09`)**
  - **Scope & Deliverables:**
    - Implement on-demand freshness evaluation inside `Forecasting Engine` whenever a forecast is requested or displayed (strictly no background scheduler or cron job per `AGENTS.md`).
    - When the elapsed time since the latest accepted reading exceeds the configured/expected reading cadence (default 7 days if user hasn't set an expected check-in interval per `OQ-16`) or an expected reading checkpoint is missed, keep the last valid forecast visible, flag it **`Potentially Outdated`**, display the exact date of the latest reading, downgrade confidence to `Low` (`BR-08`), and ensure zero wording implies live/real-time meter monitoring (`FR-12.3`).
  - **Quality Gate Checks:**
    - *Functional:* Backdate latest reading by 8 days -> forecast remains visible with `Potentially Outdated` badge, `Low` confidence, and latest reading date shown (`EC-07`); submit fresh reading today -> `Potentially Outdated` flag clears.
    - *Negative:* Verify no background thread/scheduler exists and actual consumption is never invented for missed days (`AC-05.5`).

- [x] **Slice 09: Mandatory 200-Unit Threshold & Custom Warning Lifecycle (`FR-03`, `BR-01`–`BR-05`, `BR-13`–`BR-15`, `BR-18`, `BR-20`, `EC-05`, `EC-08`–`EC-10`, `EC-13`–`EC-18`, `EC-43`)**
  - **Scope & Deliverables:**
    - Implement `Threshold Management` (`published-interface/` + `internal/`) with pre-seeded default thresholds (`150`, `170`, `190` units — protected from deletion in Release 1 per `OQ-19`) plus the non-removable, non-disableable **Mandatory 200-Unit Threshold** (`BR-05`), and full CRUD for custom thresholds (validating positive numeric values and rejecting duplicates/invalid inputs per `BR-13`, `OQ-06`).
    - Implement the `armed` / `triggered` state machine (`BR-02`, `BR-03`, `BR-04`, `BR-15`):
      - Compare **unrounded** projected forecast `>=` threshold (`OQ-18`).
      - When multiple thresholds trigger on one evaluation, render **one consolidated in-app warning banner** listing every triggered threshold without stacked duplicate alerts (`BR-14`, `EC-14`).
      - Do not repeat warnings on page refresh while `triggered`; silently re-arm when a valid forecast drops strictly below the threshold (`BR-03`, `EC-08`, `EC-09`).
      - Allow dismissing configured threshold warnings without re-arming them (`BR-15`), while keeping a persistent in-app indicator for the mandatory 200-unit warning whenever forecast `>= 200` (`OQ-20`), even at `Low` confidence (`BR-05`, `EC-10`).
      - Strictly in-app UI only (`BR-20`, `EC-43`: no email/SMS/push code).
  - **Quality Gate Checks:**
    - *Functional:* Forecast hits `175.0` -> triggers single consolidated warning for `150` and `170`; refresh page -> no duplicate; forecast drops to `160.0` -> `170` silently re-arms; forecast rises to `200.0` (even at `Low` confidence) -> mandatory 200-unit warning fires (`AC-03`, `AC-X1`, `AC-X2`).
    - *Negative & BVA:* Test exact equality `199.9` (does not trigger 200) vs `200.0` (triggers 200); reject duplicate threshold `150` or negative `-10` (`EC-13`); verify defaults `150/170/190` and mandatory `200` cannot be removed.

---

### Phase 4: Appliances, What-If Scenarios, Guidance & Verified Billing

- [x] **Slice 10: Appliance Inventory & Separate What-If Scenario Simulator (`FR-02`, `BR-16`, `BR-17`, `CON-07`, `EC-04`, `EC-19`–`EC-24`, `G-12`)**
  - **Scope & Deliverables:**
    - Implement `Appliance Management` (`published-interface/` + `internal/`) to add, edit, and remove household appliances (name, wattage/estimated daily kWh, typical daily hours) and disclose incomplete/missing appliance data as a forecast limitation without inventing values (`BR-17`, `EC-04`, `EC-19`, `EC-24`).
    - Implement `Scenario Management` (`published-interface/` + `internal/`) allowing users to create what-if scenarios with planned usage limits (e.g., reducing AC hours/day) and request scenario projections via `Forecasting Engine`'s published interface (`ADR-002`).
    - Build the **What-If Simulator** UI in `delivery-boundary/` displaying **Typical-Use Forecast** and **What-If Scenario Forecast** side-by-side with distinct labels (`FR-02.3`), showing scenario-only threshold comparisons (`BR-16`) without mutating entered readings, normal forecasts, or normal warning states, and without implying physical appliance control (`CON-07`).
  - **Quality Gate Checks:**
    - *Functional:* Add AC + Fan -> create scenario limiting AC to 2 hrs/day -> What-If forecast drops while Typical-Use forecast, actual readings, and normal warning states remain completely unchanged (`AC-02.2`, `AC-02.6`).
    - *Negative:* Delete all appliances -> meter-based forecast still runs with incomplete-appliance disclosure (`EC-24`); verify no wording implies automated appliance control or guaranteed savings.

- [x] **Slice 11: Actionable Consumption Guidance & Verified Billing Information (`FR-08`, `FR-14`, `BR-11`, `EC-27`–`EC-35`, `EC-45`, `EC-46`, `G-06`, `G-08`)**
  - **Scope & Deliverables:**
    - Implement `Guidance Management` (`published-interface/` + `internal/` — stateless per `architecture.md`, owning no DB tables) to generate actionable, non-prescriptive consumption guidance whenever a threshold warning is triggered (`FR-14`, `EC-46`): highlights top energy-consuming entered appliances (or general conservation steps + prompt to enter current reading/appliances when data is insufficient per `EC-30`), without guaranteeing savings or assuming planned limits are followed (`FR-14.3`).
    - Implement `Billing Information` (`published-interface/` + `internal/`) with a local curated dataset of verified residential slab/tariff rules (including explicit verification date, source reference, and scope caveat) for a small set of explicitly verified Pakistani providers (e.g., IESCO & LESCO residential unprotected/protected slab reference notes), while marking unverified providers as unverified.
    - Strictly enforce `FR-08` & `BR-11`: display billing slab explanations **only** when the user's selected provider has verified applicable tariff data; disclose missing/unverified/outdated status and never claim universal provider coverage, guaranteed bill amounts, or unverified protected-status/6-month recovery outcomes (`EC-31`–`EC-35`). Forecasting continues unaffected when tariff data is unavailable (`FR-08.3`).
  - **Quality Gate Checks:**
    - *Functional:* Trigger threshold warning with appliances configured -> tailored non-prescriptive guidance renders alongside warning; select verified provider -> shows verified tariff note with source/date disclosure (`AC-08.1`, `AC-14.1`).
    - *Negative:* Select unlisted/unverified provider -> discloses unverified coverage, omits tariff claims, and continues forecasting (`EC-31`, `EC-35`); trigger warning with zero appliances -> discloses limitation and offers general guidance (`EC-30`).

---

### Phase 5: TA-Provided Requirements (`FR-16`, `FR-17`, `FR-18`)

- [x] **Slice 12: Monthly Electricity Consumption Target & Actual Progress Tracker (`FR-17`, `ASR-12`, `D-16`–`D-19`, `D-28`, `D-29`, `AC-17`, `G-14`)**
  - **Scope & Deliverables:**
    - Store the user's monthly consumption target inside `Household Management` (`D-16` — never in `Threshold Management`), supporting create, edit, and remove at any time (`D-17`) and automatic carry-forward across billing cycles with no historical target log (`D-18`).
    - Enforce `D-29` validation: strictly `> 0` and `< 200`, max `1` decimal place (reject `0`, negatives, `>= 200`, or `2+` decimals with a clear explanation).
    - Expose target-progress calculation via `Reading Management`'s published interface (`D-28`) using **actual recorded consumption** for the active cycle only (never forecasts): return `consumed_to_date`, `target`, `remaining = max(0, target - consumed_to_date)`, and `percent_used`.
    - Render the Target Progress card in `delivery-boundary/` labeled **`Recorded to Date`**, displaying `"no recorded consumption yet"` when no cycle consumption exists, showing `"Target reached or exceeded"` with `0` remaining and **zero alerts** when met/exceeded, hiding the card when no target is set (`D-28`), and leaving the mandatory 200-unit threshold & normal warning states completely untouched (`ASR-12`).
  - **Quality Gate Checks:**
    - *Functional:* Set target `180.5` -> enter readings totaling `90.25` -> displays `90.25 / 180.5`, remaining `90.25`, `50.0%` labeled `Recorded to Date`; forecast changes -> target progress does not change (`AC-17.4`); start new cycle -> `180.5` target carries forward (`AC-17.6`).
    - *Negative & BVA:* Test boundaries `0` (reject), `0.1` (accept), `199.9` (accept), `200.0` (reject), `150.25` (reject >1 decimal); exceed target (`185` actual vs `180.5` target) -> remaining shows `0`, no alert raised (`AC-17.9`).

- [x] **Slice 13: On-Demand Historical Data CSV Export (`FR-16`, `D-20`–`D-22`, `D-27`, `AC-16`, `G-13`)**
  - **Scope & Deliverables:**
    - Implement an on-demand, read-only CSV export workflow in `application-workflows/` that gathers all accepted meter readings (`Reading Management`), all historical forecast records (`History Management`), and billing-cycle metadata (`Baseline Management`) through published interfaces (`D-22`, `D-27`).
    - Format the CSV strictly per `D-20` and `D-21`: exact header `reading_date,recorded_value,forecast_date,forecast_value,billing_cycle`, one row per accepted reading (leaving `forecast_date` and `forecast_value` empty) and one row per historical forecast record (leaving `reading_date` and `recorded_value` empty), covering all history with no date filter and **excluding the active current forecast** (`D-22`).
    - Add an **Export History (CSV)** button in `delivery-boundary/` returning `text/csv` download (`Content-Disposition: attachment`) without mutating any DB table or storing export files on disk (`D-27`, `AC-16.2`).
  - **Quality Gate Checks:**
    - *Functional:* Create 2 cycles with readings and replaced forecasts -> download CSV -> verify exact 5 columns, empty fields where N/A, historical forecasts present, and active current forecast excluded (`AC-16.1`, `AC-16.3`, `AC-16.4`).
    - *Negative:* Compare row counts and checksums of all SQLite tables before and after export to prove zero mutation (`AC-16.2`); test export when history is empty (returns valid CSV header row without crashing).

- [x] **Slice 14: On-Demand Printable Monthly Consumption Report (`FR-18`, `D-23`–`D-27`, `D-30`, `AC-18`, `G-15`)**
  - **Scope & Deliverables:**
    - Implement cycle-to-cycle actual consumption difference calculation in `Reading Management`'s published interface (`D-23`, `D-26`): compare the report cycle's actual recorded consumption against the immediately preceding cycle's actual recorded consumption (actual vs. actual in units), returning `"not available"` with a clear reason if either cycle lacks defensible actual consumption or no prior cycle exists (`D-24`).
    - Coordinate report composition in `application-workflows/` pulling cycle dates (`Baseline Management`), actual consumption & cycle-to-cycle delta (`Reading Management`), and current forecast (`Forecasting Engine`, labeled as **Estimate** with confidence level and generation timestamp per `D-25`, plus `"to date"` label if the cycle is still active per `D-23`).
    - Render a clean, print-ready HTML/CSS view (`GET /reports/monthly` with `@media print` stylesheet and a **Print Report** button triggering `window.print()`, producing no PDF/file on disk and storing nothing in DB per `D-27`, `D-30`).
  - **Quality Gate Checks:**
    - *Functional:* With Cycle 1 (`160` units actual) and active Cycle 2 (`95` units actual to date, `190` units forecast) -> open printable report -> verify cycle dates, `95 units (to date)` actual, `-65 units vs. previous cycle` actual comparison, and `190 units (Forecast Estimate)` clearly separated (`AC-18.1`, `AC-18.2`, `AC-18.5`).
    - *Negative:* Generate report on a user's very first cycle (no previous cycle) -> report still renders with comparison showing `"not available"` and reason (`AC-18.3`); verify zero DB writes (`AC-18.4`).

---

### Phase 6: Stage 5 Verification, Architecture Conformance & Final Deliverable Packaging

- [x] **Slice 15: Architecture Conformance, Quality Gate Test Suite & NFR Verification (`NFR-01`–`NFR-04`, `AC-X1`–`AC-X8`, `G-10`)**
  - **Scope & Deliverables:**
    - Implement automated AST/import architecture-conformance tests in `tests/architecture-conformance/test_boundaries.py` proving: (1) zero cross-module `internal/` imports, (2) zero imports from `Reading Management` inside `Baseline Management`, (3) zero DB access or domain rules in `delivery-boundary/` and `application-workflows/`, and (4) zero forbidden libraries (OCR, schedulers, email/SMS).
    - Consolidate and run the full `pytest` suite covering functional, negative, and EP/BVA cases across Slices 02–14, recording exact pass/fail evidence in `docs/evidence/test-results.md`.
    - Execute and document NFR verification checks (`NFR-01`: measure 20 consecutive reading-submission + forecast-recalculation round-trips confirming `< 5.0s` latency; `NFR-02`: define and run a timed first-time entry walkthrough `< 2 min`; `NFR-03`: inspect all forecast states for estimate + confidence labels; `NFR-04`: verify record preservation across invalid inputs, cycle resets, and meter replacements).
  - **Quality Gate Checks:**
    - *Functional & Architecture (Gates 3–5):* 100% of `pytest` unit, integration, and architecture-conformance tests pass; `NFR-01`–`NFR-04` results are measured and logged without unverified claims.

- [x] **Slice 16: Demo Data Seeder, Final `README.md` & Deliverable 4 Submission Package (`Stage 5`, `CCP Analysis`, `Evidence Logs`)**
  - **Scope & Deliverables:**
    - Create a one-command demo seeder (`python scripts/seed_demo.py`) that populates realistic Pakistani household electricity data showcasing all demo flows: completed Cycle 1, active Cycle 2, meter replacement history, triggered 200-unit mandatory warning + custom thresholds, what-if AC reduction scenario, monthly consumption target progress, verified vs. unverified provider disclosure, CSV export, and printable monthly report.
    - Finalize `README.md` with clear local setup, run, test, and demo walkthrough instructions.
    - Finalize `docs/plans/plan-v16.md`, complete `docs/evidence/workflow-evidence-log.md` (ensuring at least one revised/rejected AI output is documented for the demo), finalize `docs/evidence/group-contribution-log.md` (mapping members `25I-3062`, `25I-3020`, `25I-3158`, `26I-7740` to slices and reviews), and generate `docs/Final_Project_Report.md` containing the complete 8-section **Complex Computing Problem (CCP) Analysis** (Problem Statement, Complexity Drivers, Engineering Trade-offs, Alternatives Considered, System Integration, Solution Evaluation metrics, Scalability & Feasibility, and Ethical/Societal Impact).
  - **Quality Gate Checks:**
    - *Gate 5 Final Product Check:* Fresh clone/run from `README.md` instructions boots cleanly, `seed_demo.py` populates end-to-end flows, all tests pass, and every mandatory Deliverable 4 submission artifact is present and consistent.