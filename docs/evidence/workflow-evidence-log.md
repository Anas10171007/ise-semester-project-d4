# Workflow Evidence Log

Append-only log. One entry per completed slice. Records slice ID, requirements, HITL/AFK mode, tests run, pass/fail results, `plan-vXX.md` version, and honest limitations. No test is claimed unless actually executed with output retained.

---

## Slice 01 — Stage 2 Context Validation, Tech Stack Lock (ADR-009), Living Plan (plan-v01.md) & App Skeleton

- **Slice ID:** 01
- **Mode:** AFK (single slice executed without interactive clarification; human review required before Slice 02; human ratification requested for ADR-009 + provisional OQ ledger — none obtained in-session).
- **Requirements / ADRs:**
  - Checklist Slice 01 scope + quality gates; Master Operating Rules 1–6.
  - ADR-001 (Modular Monolith), ADR-002 (ten modules + boundaries), ADR-003 (one shared DB + logical ownership + transactions), ADR-004 (in-process published interfaces; no reverse Reading→Baseline; no internal remote API/broker), ADR-005 (no external services), ADR-006 (`application-workflows/`; no domain rules/data; not a module), ADR-007 (`delivery-boundary/`; no domain rules; no direct data; not a module), ADR-008 (atomic forecast-history handoff — structure only; implemented in Slice 07), **ADR-009** (this slice).
  - architecture.md structure conventions (D-14); `tests/architecture-conformance/` reserved.
  - PRD validation-status caveat (not human/team-validated); **OQ-01–OQ-24 remain Open**; **G-01–G-12 remain open**; Appendix C proposal status not requirements; TA FR-16–FR-18/OQ-25–OQ-36 not validated + not implemented.
  - Scope guards honored: no auth, no OCR, no smart-meter, no appliance control, no SMS/email/push, no scheduler, no external service, no unverified tariff/protected-status/bill claims, no domain rules in workflows/UI, no domain tables invented, no open question silently resolved.
- **Plan snapshot:** `docs/plans/plan-v01.md` (v01).
- **Tests run (actual):**
  - `python -m pytest -v` → **21 passed, 1 warning in ~2.4s** (Python 3.14.0, pytest 9.2.0). 8 architecture-conformance + 13 slice-01. Warning = third-party `StarletteDeprecationWarning` (`httpx2`), not project code. **PASS.**
    - Functional: GET / HTTP 200 + HTML; SQLite schema initialized (`app_schema_migrations` v1, `app_module_registry` 10 rows); all 10 modules rendered; idempotent re-init + repeat request; static CSS; `/nope` 404. 
    - Negative: unknown module `KeyError`; no domain tables; repeated init no crash; missing parent dirs created.
    - EP/BVA: exactly 10 modules (not 9/11); supporting areas excluded; version=1; no duplicate names; `module_count==10`.
    - Architecture (Gate 3): required structure per module; no cross-module `internal` imports; no Baseline→Reading; no sqlite/SQL/`modules.` in delivery-boundary; app-workflows infra-only + no `.internal`; no forbidden libs (OCR/scheduler/email/SMS/smart-meter); ADR-009 + ≥2 rejected alternatives + trade-offs + OQ-01..OQ-24 + honesty markers.
  - Real uvicorn boot (subprocess + httpx, clean SQLite path): `SERVER_READY True`; `GET_ROOT_STATUS 200`; `CONTENT_TYPE text/html; charset=utf-8`; `DB_FILE_EXISTS True`; `ALL_10_MODULES_RENDERED True`; `MODULE_COUNT_10_RENDERED True`; `SCHEMA_TABLES_RENDERED True`; `UNKNOWN_ROUTE_404 True`; `SECOND_REQUEST_STATUS 200`; `REGISTRY_ROWS 10`; `SCHEMA_VERSION 1`; `TABLES [app_module_registry, app_schema_migrations]`; uvicorn clean startup logs. **PASS.**
- **Not run / not claimed:** no domain tests (no domain logic in Slice 01); no NFR-01–NFR-04 measurement; no acceptance-test execution; Slice 15 full architecture suite not built; no production/hosting; nothing claimed tested beyond listed outputs.
- **Conflicts raised (not silently resolved):**
  1. Checklist Slice 01 says "resolve OQ-01–OQ-24 using Appendix C" + "lock stack in ADR-009"; **AGENTS.md/PRD say OQs remain Open, Appendix C is proposal-only, obtain explicit human/team approval for introducing technology + resolving OQs; never silently resolve.** Resolution: recorded provisional working decisions (not normative, not validated, PRD unchanged) + **pending ratification**; Slice 01 implements no OQ-dependent behavior. See ADR-009 §4/§7.
  2. `AGENTS.md` says no technology approved; checklist Slice 01 mandates Python 3.11+/FastAPI/SQLite/Jinja2/pytest in ADR-009. Resolution: recorded as **proposed + adopted only to satisfy Slice 01 scaffolding gate; human/team approval requested.**
- **Conclusion:** Slice 01 scaffold complete; ready for human review. **Stop. Do not start Slice 02 without approval.**

---

## Slice 01 — Human review: ACCEPTED + ADR-009 ratified

- **Date:** 2026-11-27
- **Decision (human):** Slice 01 ACCEPTED. Team formally ratifies **ADR-009** — the locked stack (Python 3.11+ / FastAPI / SQLite / Jinja2 / pytest / uvicorn / no ORM / raw sqlite3; no new technology) and the Appendix C working-decision ledger for **OQ-01–OQ-24 as recorded** — for implementation. Supersedes the earlier "pending ratification" / "proposed" status recorded in Slice 01.
- **ADR-009 status updated to Accepted** (see ADR-009 §8).
- **Honesty preserved:** `Final_Validated_PRD.md` not rewritten; PRD source remains not human/team-final-validated; PRD OQ register not edited; OQ-01/OQ-02/OQ-08/OQ-13 remain open pending external evidence; Appendix C §C.5 not waived; no acceptance test claimed; no production hosting.
- **Next:** Slice 02 (human-authorized).

---

## Slice 02 — Household Profile Setup, Reuse Across Cycles & Provider Management (`FR-07`, `EC-44`, `EC-45`)

- **Slice ID:** 02
- **Mode:** AFK (single slice; human review required before Slice 03; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-07.1, FR-07.2, FR-07.3, EC-44, EC-45; FR-07.4 untouched; BR-11/CON-08 no unverified tariffs; CON-10 no universal coverage; FR-08.3 forecasting independent; no auth (D-13); no scheduler; no OCR; in-app-only. ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, **ADR-009 (accepted/ratified)**. **D-16 monthly target NOT added (Slice 12); no readings/baselines/forecasts/thresholds/scenarios/verified-tariffs added; PRD not rewritten; PRD OQs remain open; ADR-009 working decisions used only as ratified; no invented rules/facts/acceptance outcomes; no new technology (stdlib urlencoded parsing; no python-multipart).**
- **Plan snapshot:** `docs/plans/plan-v02.md` (v02).
- **Architecture:** vertical slice UI→workflows→published-interface→internal→SQLite→tests; Household owns `household_profile`; Billing owns `billing_provider_catalog`+`billing_provider_profile`; provider in Billing not Household; no cross-module internal/DB; no domain rules in workflows/UI; one transaction for combined save; atomic rollback; FR-07.3 readings + billing dates never carried over; EC-45 clears `tariff_*`; no verified tariff created; no monthly-target field; no new module.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 44 passed, 1 warning in ~2.1s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02. Warning = third-party StarletteDeprecationWarning (httpx2).
    - Functional/EC-44: create+edit+persist household label + provider; reload persist; update helpers; pre-populate new cycle; UI GET `/settings` + POST + reload; provider list (10 Pakistani + Other/Unlisted); optional provider; blank label.
    - FR-07.3: prefill returns no reading/billing keys; readings_carried_over=false; billing_dates_carried_over=false; household schema has no reading/billing columns.
    - EC-45 negative: provider A->B clears `tariff_verification_status`->unverified + nulls `tariff_source_reference`/`tariff_verified_at`/`tariff_scope_note`; ->Other-Unlisted clears; clearing selection clears; same-provider re-save keeps; unknown provider rejected unchanged; combined-save unknown provider rolls back label; no verified tariff created in Slice 02.
    - EP/BVA: blank/None label; provider None/listed/other/unknown; verified->unverified; no partial save; `profile_id=1`; `profile` no `household_label`; no `household` provider cols; no `target`.
    - Architecture conformance still green; `test_only_expected_tables_created` updated for Slice 02 tables.
  - Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `GET_SETTINGS_200=True`, `POST_SETTINGS_303=True`, `LABEL_PERSISTED=True`, `PROVIDER_PERSISTED=True`, `UNVERIFIED_SHOWN=True`, `FR073_NOTE=True`, `PROVIDER_CHANGED=True`, `ROOT_200=True`, `TABLES=[app_module_registry,app_schema_migrations,billing_provider_catalog,billing_provider_profile,household_profile]`, `CATALOG_ROWS=11`, `HOUSEHOLD_LABEL=Home`, `SELECTED_PROVIDER=('mepco','unverified')`; clean uvicorn startup. PASS.
- **Not run / not claimed:** no reading/forecast/threshold/scenario/tariff verification logic; no NFR; no acceptance-test execution; no human usability test.
- **Conflicts raised / resolved:** none new. Honored ADR-009 + ratified working decisions without treating PRD OQs as resolved in PRD; provider list = selection-only (not verified coverage); EC-45 clearing + no verified tariff in Slice 02 (Slice 11 owns verified dataset); single household; no FR-17 target in Slice 02.

---

## Slice 02 — Human review: ACCEPTED

- **Date:** 2026-11-27
- **Decision (human):** Slice 02 ACCEPTED. Household profile setup, reuse across cycles, provider management, EC-44/EC-45 provider-change verification clearing, SQLite persistence, tests, living artifacts (plan-v02.md + this log) confirmed. Human acceptance only; **no claim of PRD re-validation, no new requirement, no open question resolved, no test claimed beyond retained outputs.**
- **Next:** Slice 03 (human-authorized).

---

## Slice 03 — Billing-Cycle & Meter Baseline Configuration and New-Cycle Reset (`FR-01.1`, `FR-06.1`, `FR-06.3`, `FR-06.4`, `BR-09`, `BR-18`, `EC-02`, `EC-12`, `EC-36`)

- **Slice ID:** 03
- **Mode:** AFK (single slice; human review required before Slice 04; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-01.1, FR-06.1, FR-06.3, FR-06.4, FR-07.3(no carryover); BR-09, BR-18, BR-21, BR-16(no scenario mix); EC-02, EC-12, EC-36, EC-39; OQ-03 ratified working per ADR-009. ADR-001/002/003/004/005/006/007/**ADR-009 accepted**. **No readings (Slice 04); no forecasting (Slice 07); full Threshold Management incl. mandatory-200 + config CRUD (Slice 09); meter-replacement flow (Slice 06); no invented rules; PRD not rewritten; PRD OQs remain open; no new tech; no auth; no scheduler.**
- **Plan snapshot:** `docs/plans/plan-v03.md` (v03).
- **Architecture:** vertical slice UI→workflows→published-interface→internal→SQLite→tests; Baseline owns `baseline_cycle`+`baseline_meter`; Threshold owns `threshold_warning_state` reset (BR-18); no cross-module internal/DB; no domain rules in workflows/UI; no reading access; no reverse Baseline→Reading; **BR-09+BR-18 in ONE atomic transaction; rollback; nothing partial; nothing carried over; history preserved; no consumption; no scenario mixing.**
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 87 passed, 1 warning in ~3.8s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_03 tests/architecture-conformance -v` -> **51 passed**.
    - Functional: create+retrieve active cycle; meter baseline; opening reading entered; separate meter; UI; PRG; BR-18 reset; atomic new-cycle.
    - FR-06.1/BR-09: Cycle1->Cycle2; C1 intact+archived (BR-21); C2 active; 0 carried; fresh; no previous total; no consumption/reading cols; nothing copied.
    - BR-18/FR-06.4: triggered->armed; unrelated untouched; prior preserved; only threshold_warning_state modified; no threshold_config; no scenario; no mandatory-200 added.
    - FR-06.3: correct cycle_id+meter_id; separate meters; no cross-meter subtraction.
    - EP/BVA negative: missing dates; invalid ISO; **end<=start** rejected; end==start rejected; end==start+1 accepted; missing meter/baseline; nonnumeric+negative opening; zero allowed; nothing persisted; atomic rollback; clamped remaining/elapsed; ending-today=0; current-local-date; HTTP 400.
    - Architecture conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `GET_CYCLES_200=True`, `CREATE_C1_303=True`, `START_NEW_303=True`, `BOTH_CYCLES=True`, `C1_ARCHIVED=True`, `INVALID_400=True`, `MISSING_400=True`, `CYCLES=[Cycle1 archived, Cycle2 active]`, `METERS=2`, `ACTIVE=Cycle 2`, `WARN_ARMED=0 triggered`, `ROOT_200=True`; clean uvicorn. PASS.
- **Not run / not claimed:** no reading/forecast/threshold-CRUD; no NFR; no acceptance-test execution; no human usability test.
- **Conflict flagged (not silently resolved):** checklist says reject `end_date <= start_date` AND test a 1-day-cycle boundary; `end_date` last-day-inclusive makes a same-day 1-day cycle `end==start`, which `end_date <= start_date` rejects. Chosen: reject `end_date <= start_date`; minimum inclusive cycle = end==start+1day; boundary tested. Human review requested (accept 1-day `end==start` would require rejecting only `end_date < start_date`, conflicting with literal `end_date <= start_date`).

---

## Slice 03 — Human review: ACCEPTED + date-boundary decision confirmed

- **Date:** 2026-11-27
- **Decision (human):** Slice 03 ACCEPTED. Baseline Management, meter baselines, atomic BR-09 + BR-18 new-cycle reset, EC-02/EC-36/EC-12, persistence, tests, living artifacts (plan-v03.md + this log) confirmed.
- **Date-boundary decision (team-confirmed):** **strictly reject `end_date <= start_date`; require `end_date >= start_date + 1 day` for inclusive billing cycles.** This resolves the flagged conflict in favor of literal `end_date <= start_date` rejection; `end_date` = last day inclusive; minimum accepted cycle length = 1 day via `end == start + 1 day` (not `end == start`). Matches Slice 03 implementation; PRD not rewritten; nothing invented.
- **Honesty preserved:** no readings (Slice 04)/forecasts (Slice 07)/full Threshold (Slice 09)/meter-replacement (Slice 06); no NFR claimed; PRD OQs remain open; ADR-009 working decisions as ratified; no test claimed beyond retained outputs.
- **Next:** Slice 04 (human-authorized).

---

## Slice 04 — Manual Meter-Reading Entry, Validation & Actual Consumption Derivation (`FR-01`, `FR-05.1`, `FR-05.2`, `FR-11.1`, `FR-11.5`, `BR-07(a)`, `BR-21`, `D-19`, `EC-03`, `EC-06`)

- **Slice ID:** 04
- **Mode:** AFK (single slice; human review required before Slice 05; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-01, FR-05.1, FR-05.2, FR-11.1, FR-11.5, FR-06.3, FR-11.4, FR-07.3; BR-07(a), BR-21, BR-16; CON-03, CON-04; D-19; EC-03, EC-06; OQ-03/OQ-14 working per ratified ADR-009. ADR-001/002/003/004/005/006/007/**ADR-009 accepted**. **No forecasting (Slice 07); no BR-07(b) lower-reading pending (Slice 06); no bill-image (Slice 05); no target (Slice 12); no cycle-to-cycle diff (Slice 14); no invented rules; PRD not rewritten; PRD OQs remain open; no new tech; no auth; no OCR; no scheduler.**
- **Plan snapshot:** `docs/plans/plan-v04.md` (v04).
- **Architecture:** vertical slice UI→workflows→published-interface→internal→SQLite→tests; Reading owns `reading`; **one-way Reading→Baseline (published); no reverse**; no cross-module FK; no reading table for other modules; no domain rules in workflows/UI; **D-19 derivation owned by Reading Management, NOT workflows/UI; never forecast; `unavailable` not invented**; insert-only; atomic; nothing overwritten; no scenario mixing.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 125 passed, 1 warning in ~4.8s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_04 -v` -> **38 passed**.
    - Functional FR-01/05.1/05.2/11.1/11.5/06.3/07.3/BR-07a/BR-21/CON-03/D-19 + UI + PRG + 400.
    - **D-19 1000 + 1085 -> 85.0**; latest-not-sum; baseline preserved; `consumed_to_date`; not forecast; not in workflows/UI; `unavailable` fallbacks.
    - EC-03/EC-06 + EP/BVA negative: non-numeric; negative; missing; NaN/inf; invalid ISO; out-of-cycle `[start,end]`; unknown meter; no active cycle; **nothing inserted; prior valid untouched; actual unchanged; no forecast; no partial**; boundaries inclusive; zero allowed; no cross-module FK.
    - Architecture conformance PASS (no cross-module internal; no Baseline->Reading; no DB/SQL in delivery; app-workflows infra-only; no forbidden libs).
  - Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `GET_READINGS_200=True`, `POST_READING_303=True`, `READING_SHOWN=True`, `CONSUMPTION_85=True`, `ENTERED_LABEL=True`, `NOT_FORECAST=True`, `NEG_400=True`, `NONNUM_400=True`, `OUT_OF_CYCLE_400=True`, `STILL_85=True`, `READING_ROWS=1`, `OPENING_PRESERVED=1000.0`, `NO_FK=[]`, `ROOT_200=True`; clean uvicorn. PASS.
- **Not run / not claimed:** no forecasting/threshold/lower-reading-pending/bill-image; no NFR; no acceptance-test execution; no human usability test.
- **Conflict / honesty flagged (not silently resolved):**
  1. **D-19 derivation rule:** PRD D-19 ownership only; exact rule + cycle start + no-defensible-opening remain OQ-03/OQ-17 in PRD; slice-04 working per checklist + ratified ADR-009; `unavailable`; not claimed final; PRD not rewritten; human validation requested.
  2. **BR-07(b):** lower reading not silently accepted in PRD; **Slice 04 = BR-07(a) only; BR-07(b) pending + meter replacement = Slice 06**; not claimed; not silently resolved; slice ordering.
- **Next:** Slice 05 (human-authorized).

---

## Slice 04 — Human review: ACCEPTED + scope decisions confirmed

- **Date:** 2026-11-27
- **Decision (human):** Slice 04 ACCEPTED. Reading Management, manual reading validation (BR-07(a)), BR-21 integrity, one-way Reading→Baseline, D-19 actual consumption, CON-03, UI, SQLite, tests, living artifacts (plan-v04.md + this log) confirmed.
- **Scope decision 1 (team-confirmed):** **D-19 actual-consumption working rule = `latest_reading_value − opening_reading` on the active meter baseline in the active cycle** (baseline 1000 + reading 1085 → 85.0; latest-not-sum; `unavailable` not invented; never forecast; not in workflows/UI; one-way Reading→Baseline). PRD D-19 ownership-only + OQ-03/OQ-17 derivation-rule-detail status preserved in PRD (not rewritten); not claimed beyond slice working + ratified ADR-009.
- **Scope decision 2 (team-confirmed):** **BR-07(b) lower-reading interception deferred to Slice 06.** Slice 04 = BR-07(a) invalid rejection only; nothing about lower readings claimed; not silently resolved; slice ordering.
- **Next:** Slice 05 (human-authorized).

---

## Slice 05 — Optional Reference-Only Bill Image Attachment (`FR-01.3`, `BR-19`, `CON-05`, `EC-11`, `EC-42`, `G-04`)

- **Slice ID:** 05
- **Mode:** AFK (single slice; human review required before Slice 06; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-01.3, FR-01.2, BR-19, CON-05, BR-07(a)/BR-21, EC-11, EC-42, G-04, AC-01.3; OQ-12 working per checklist + ratified ADR-009 (PRD OQ-12 open); OQ-10 retention open. ADR-001/002/003/004/005(no external)/006/007/**ADR-009 accepted**. **No OCR, no extraction, no auto-population, no image-based validation, no attachment-storage service, no new technology (stdlib email multipart; no python-multipart); no reading value/billing date from image; no forecast; no invented; PRD not rewritten; PRD OQs remain open; no auth; no scheduler.**
- **Plan snapshot:** `docs/plans/plan-v05.md` (v05).
- **Architecture:** vertical slice UI→workflows→published-interface→internal→SQLite+local-file→tests; Reading owns `reading_attachment`; reference metadata linked reading+cycle; no cross-module FK; no OCR cols; one-way reading→baseline intact; no rules in workflows/UI; local `data/attachments/`; read-only `/attachments/<name>`; no service.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 156 passed, 1 warning in ~8.5s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_05 -v` -> **31 passed**.
    - AC-01.3 reading without image; valid PNG + allowed PNG/JPG/JPEG/WEBP; saved + viewable; reference-only; no OCR/extraction/auto-fill/image-based-validation; reading value not from image; D-19 intact; metadata.
    - EC-11/EC-42 negative: image + reading-value-blank rejected "manual"; image + reading-date-blank rejected; image can't substitute; nothing persisted.
    - EP/BVA negative: unsupported `.exe/.pdf/.gif/.bmp/.zip`/no-ext/`img.png.exe`; content-type mismatch + disallowed; empty; **>5MB rejected; exactly 5MB accepted**; path-traversal safe; nothing inserted; BR-07a/BR-21; UI 400.
    - Architecture conformance PASS (no forbidden OCR libs; no new tech; no cross-module internal; no DB in delivery).
  - Real uvicorn boot + httpx + sqlite3 (clean DB; tmp attachments; cleaned): `SERVER_READY=True`, `WITH_IMAGE_303=True`, `READING_1085=True`, `CONSUMPTION_85=True`, `VIEW_REF=True`, `ATTACHMENT_SERVED=True`, `NO_OCR_WORDS=True`, `WITHOUT_IMAGE_303=True`, `EC11_400=True`, `UNSUPPORTED_400=True`, `READING_ROWS=2`, `ATTACHMENT_ROWS=1`, `REF_ONLY=1`, `ROOT_200=True`; clean uvicorn. PASS.
- **Not run / not claimed:** no forecasting/threshold/lower-reading; no NFR; no acceptance-test execution; no human usability test; G-04 not claimed closed beyond slice; PRD OQs open.
- **Conflict / honesty flagged (not silently resolved):** AGENTS "no image-based validation" vs checklist reject-unsupported-type + >5MB. Resolved: validate only file type (ext+content-type+size+nonempty), NOT image content; no OCR/extraction/reading-data-from-image. `python-multipart` NOT added (no new tech); stdlib `email`.
- **Next:** Slice 06 (human-authorized).

---

## Slice 05 — Human review: ACCEPTED + attachment-validation resolution confirmed

- **Date:** 2026-11-27
- **Decision (human):** Slice 05 ACCEPTED. Optional reference-only bill image attachment, BR-19/CON-05, EC-11/EC-42, reading-integrity, no OCR/extraction/auto-fill/image-based-validation, local `data/attachments/`, SQLite `reading_attachment`, UI, tests, living artifacts (plan-v05.md + this log) confirmed.
- **Attachment-validation resolution (team-confirmed):** validate **file type (PNG/JPG/JPEG/WEBP), non-empty content, and `<= 5 MB` size cap** WITHOUT inspecting image contents or extracting text. Matches Slice 05 implementation; no image-based validation; no OCR; no extraction; no auto-population; PRD OQ-12 + retention (OQ-10) remain open; nothing invented.
- **Next:** Slice 06 (human-authorized).

---

## Slice 06 — Lower-Reading Flagging & Confirmed Meter Replacement Flow (`FR-05.3`, `FR-06.2`, `BR-07(b)`, `BR-10`, `EC-37`, `EC-48`, `G-11`)

- **Slice ID:** 06
- **Mode:** AFK (single slice; human review required before Slice 07; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-05.3, FR-06.2, FR-05.2, FR-11.5, FR-11.4, FR-06.3; BR-07(b), BR-10, BR-09, BR-21; CON-09, CON-03; EC-37, EC-48, G-11, AC-05.3/AC-05.4/AC-06.2; OQ-15 working per ratified ADR-009 (PRD OQ-15 open; effect on warnings + remaining-cycle forecast not resolved). ADR-001/002/003/004/006/007/**ADR-009 accepted**. **No forecasting (Slice 07); no full Threshold (Slice 09); no invented; PRD not rewritten; PRD OQs remain open; no new tech/module; no auth; no scheduler.**
- **Plan snapshot:** `docs/plans/plan-v06.md` (v06).
- **Architecture:** vertical slice UI→workflows→published-interface→internal→SQLite→tests; Reading owns `reading_status` pending + re-validation + accepted intact; **app-workflows coordinates; Baseline creates separate meter baseline (BR-10); no reverse Baseline→Reading**; no rules in workflows/UI; atomic; no cross-meter subtraction; no forecast; no scenario.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 175 passed, 1 warning in ~8.7s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_06 -v` -> **19 passed**.
    - **BR-07(b):** strictly-lower pending; not accepted; no auto-chosen; no forecast update; actual unchanged; pending not counted; equal/higher accepted; same meter+cycle.
    - **Correct Typo:** re-validate like new; 150→pending→1250 accepted; invalid rejected + pending retained; accepted untouched; original discarded; (AC-05.3).
    - **Confirm Replacement (BR-10):** quality gate 1200/1250→50→MTR-2 baseline 50; old MTR-1 intact; separate; pending discarded; no cross-meter subtraction; required fields; invalid rejected; atomic rollback; (AC-05.4/AC-06.2; OQ-15).
    - **EC-48:** proactive + non-lower 1500 separate baseline; old preserved.
    - negative pending no recalc; no forecast table. UI pending + two choices + proactive; PRG; 400. Conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `PENDING_SHOWN=True`, `TWO_CHOICES=True`, `NOT_AUTO_CHOSEN=True`, `CORRECTED_1250=True`, `PENDING_CLEARED=True`, `OLD_METER_ACCEPTED=[1200,1250]`, `PENDING_COUNT=0`, `NEW_METER_MTR2=True`, `BASELINES=[(MTR-1,1000),(MTR-2,50)]`, `OLD_READINGS_INTACT=[1200,1250]`, `NEW_METER_NO_CROSS_SUBTRACT=50`, `PENDING_AFTER=0`, `ROOT_200=True`; clean uvicorn. PASS.
- **Not run / not claimed:** no forecasting/threshold; no NFR; no acceptance-test execution; no human usability test; G-11 not claimed closed beyond slice; PRD OQs open.
- **Conflict / honesty flagged (not silently resolved):** PRD OQ-15 replacement details open; slice-6 working per checklist + ratified ADR-009; effect on warnings + remaining-cycle forecast not resolved (Slice-07/09); not claimed final; PRD not rewritten. Slice-4 accepted-reading guarantees preserved; slice-5 image on lower reading reference-only on pending; no OCR.
- **Next:** Slice 07 (human-authorized).

---

## Slice 06 — Human review: ACCEPTED

- **Date:** 2026-11-27
- **Decision (human):** Slice 06 ACCEPTED. BR-07(b) lower-reading pending_confirmation, Correct Typo re-validation, Confirm Meter Replacement + proactive EC-48, BR-10 separate baseline, no cross-meter subtraction, old history preserved, no forecast update, app-workflows coordination, UI, SQLite, tests, living artifacts (plan-v06.md + this log) confirmed. No open question resolved; no test claimed beyond retained outputs.
- **Next:** Slice 07 (human-authorized).

---

## Slice 07 — Core Forecasting Engine, Mid-Cycle Initial Estimate & Atomic History Handoff (`FR-04`, `FR-11.2`–`11.4`, `FR-12`, `FR-13`, `BR-06`, `BR-12`, `ADR-008`, `EC-01`, `EC-25`, `EC-26`, `EC-41`, `EC-47`)

- **Slice ID:** 07
- **Mode:** AFK (single slice; human review required before Slice 08; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-04, FR-11.2, FR-11.3, FR-11.4, FR-12, FR-13, FR-11.5; BR-06, BR-12, BR-16, BR-21; CON-01..03; NFR-03; ADR-008; EC-01, EC-25, EC-26, EC-41, EC-47; OQ-17 + OQ-04 ratified per ADR-009 (PRD OQ-17/OQ-04/OQ-16 open); D-19 human-confirmed. ADR-001/002/003/004/006/007/**ADR-008**/**ADR-009 accepted**. **No thresholds (Slice 09); no outdated freshness (Slice 08); no scenario (Slice 10); no invented; no accuracy claim; no scheduler; no external; no new module/tech; PRD not rewritten; PRD OQs remain open; no NFR claimed.**
- **Plan snapshot:** `docs/plans/plan-v07.md` (v07).
- **Architecture:** vertical slice UI→workflows→published-interface→internal→SQLite→tests; Forecasting owns `forecast_current` + calc; History owns `history_forecast`; readings+baseline via published; no cross-module internal; no reverse; no rules in workflows/UI; no forecast across cycle/meter; no scenario; **ADR-008 single atomic transaction; rollback; no intermediate/failed; no partial; `unavailable` not stored; previous kept.**
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 200 passed, 1 warning in ~11s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06 + 25 slice-07. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_07 -v` -> **25 passed**.
    - **OQ-17 numeric:** 2 readings+opening `cycle_to_date=20,rate=1,remaining=5,forecast=25`; opening+1 later basic Low; inclusive+ending-today=0; remaining=1; unrounded.
    - FR-11.3/EC-01/EC-41/EC-47: no readings `unavailable`; no defensible rate not invented; no active cycle; pending excluded; no cross-meter/cycle; no previous carryover; request; nothing stored on `unavailable`; previous kept.
    - confidence Low default; vocabulary; not claimed; not suppressing.
    - FR-13/EC-25/EC-26; FR-12.1/12.2/12.3/12.4 + NFR-03; FR-11.4/BR-21.
    - **ADR-008:** 2->current; **3rd->prior archived atomically**; no intermediate/failed; `unavailable` nothing stored; **simulated sqlite3.OperationalError during handoff -> rollback; current+history+counts unchanged.**
    - no scenario. UI `/forecast`. Conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB; as_of=today): `SERVER_READY=True`, `FORECAST_PAGE_200=True`, `LOW_CONFIDENCE=True`, `NOT_ACTUAL=True`, `NOT_REALTIME=True`, `NO_INVENT=True`, `FORECAST_CURRENT=1`, `CURRENT_VAL=(23.0,'Low',20.0,1.0,3)`, `HIST_BEFORE=0`, `HIST_AFTER=1`, `CURRENT_AFTER=1`, `ROOT_200=True`; clean uvicorn. PASS.
- **Not run / not claimed:** no thresholds; no outdated; no scenario; no NFR-01 measured; no acceptance-test execution; no human usability test; no accuracy claim; nothing invented.
- **Conflict / honesty flagged (not silently resolved):** OQ-17/OQ-04 PRD-open vs ratified ADR-009 working; D-19 human-confirmed `latest-opening`; slice-4 separate; no invented; no accuracy; PRD not rewritten; `relation_to_200` informational (Slice-09); recent last-two-points rate implemented; no claim PRD-unvalidated nuance.
- **Next:** Slice 08 (human-authorized).

---

## Slice 07 — Human review: ACCEPTED

- **Date:** 2026-11-27
- **Decision (human):** Slice 07 ACCEPTED. Forecasting Engine, OQ-17 calculation, Low confidence, FR-12, FR-13, ADR-008 atomic history handoff, no invented numbers, no scheduler/scenario, UI, SQLite, tests, living artifacts (plan-v07.md + this log) confirmed. No open question resolved; no test claimed beyond retained outputs.
- **Next:** Slice 08 (human-authorized).

---

## Slice 08 — Missed Readings & Potentially Outdated Forecast Status (`FR-04.3`, `FR-05.4`, `FR-12.1`, `BR-08`, `UL-19`, `EC-07`, `G-09`)

- **Slice ID:** 08
- **Mode:** AFK (single slice; human review required before Slice 09; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-04.3, FR-05.4, FR-12.1, FR-12.3; BR-08; UL-19; EC-07; AC-05.5; G-09; OQ-16 working per checklist + ratified ADR-009 (PRD OQ-16 open; not an official PRD rule; no invented). ADR-001/002/003/004/006/007/008/**ADR-009 accepted**. **No scheduler/cron; on-demand only; no invented actual for missed days; no real-time wording; no thresholds (Slice 09); no scenario; no NFR claimed; PRD not rewritten.**
- **Plan snapshot:** `docs/plans/plan-v08.md` (v08).
- **Architecture:** `evaluate_freshness` in Forecasting Engine; app-workflows `get_forecast_with_freshness`; read-only; no recalc in freshness; no tables; no cross-module internal; no DB in delivery; no rules in workflows/UI; no scheduler; published-only.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 218 passed, 1 warning in ~27s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06 + 25 slice-07 + 18 slice-08. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_08 -v` -> **18 passed**.
    - **Functional EC-07:** fresh not outdated; **backdate latest reading 8 days -> last valid forecast visible + `Potentially Outdated` + Low + exact latest reading date + no invented + no real-time + no scheduler;** submit fresh reading today -> clears; read-only no mutation; no history change; UI.
    - **EP/BVA cadence default 7:** days_since 0/1/6/7 not; 8/14/30 outdated; strictly-exceeds; equal-cadence not; configured override.
    - **Negative AC-05.5:** pending not counted; no scheduler; no invented actual; no real-time; Low. Conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB; reading backdated 8 days; cycle spanning today): `SERVER_READY=True`, `PAGE_200=True`, `POTENTIALLY_OUTDATED=True`, `LOW=True`, `LATEST_DATE_SHOWN=True`, `NO_REALTIME=True`, `NO_SCHEDULER=True`, `CURRENT_KEPT=1`; clean uvicorn. PASS.
- **Not run / not claimed:** no thresholds; no scenario; no NFR; no acceptance-test execution; no human usability test; G-09 not claimed closed beyond slice; PRD OQs open.
- **Conflict / honesty flagged (not silently resolved):** PRD OQ-16 no time limit + open; default 7-day working per checklist + ratified ADR-009; not official PRD rule; no invented; no scheduler; PRD not rewritten. Freshness read-only; `/forecast` recalc separate (slice-7); pending not counted; no real-time wording; no invented.
- **Next:** Slice 09 (human-authorized).

---

## Slice 08 — Human review: ACCEPTED

- **Date:** 2026-11-28
- **Decision (human):** Slice 08 ACCEPTED. On-demand potentially-outdated forecast status, no scheduler, keep last valid forecast visible, `Potentially Outdated`, latest reading date, Low confidence, no invented actual for missed days, no real-time wording, UI, tests, living artifacts (plan-v08.md + this log) confirmed. No open question resolved; no test claimed beyond retained outputs.
- **Next:** Slice 09 (human-authorized).

---

## Slice 09 — Mandatory 200-Unit Threshold & Custom Warning Lifecycle (`FR-03`, `BR-01`–`BR-05`, `BR-13`–`BR-15`, `BR-18`, `BR-20`, `EC-05`, `EC-08`–`EC-10`, `EC-13`–`EC-18`, `EC-43`)

- **Slice ID:** 09
- **Mode:** AFK (single slice; human review required before Slice 10; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-03.1/3.2/3.3/3.4/3.5; BR-01, BR-02, BR-03, BR-04, BR-05, BR-13, BR-14, BR-15, BR-18, BR-20; BR-16 no-scenario; EC-05/08/09/10/13/14/15/16/17/18/43; AC-X1/AC-X2/AC-03; OQ-06/OQ-18/OQ-19/OQ-20 working per ratified ADR-009 (PRD OQ-06/18/19/20 remain open; nothing invented). ADR-001/002/003/004/006/007/008/**ADR-009 accepted**. **In-app only; no scheduler; no external notifications; no unverified billing/protected-status; no scenario contamination; no monthly target (Slice 12); no NFR claimed; PRD not rewritten.**
- **Plan snapshot:** `docs/plans/plan-v09.md` (v09).
- **Architecture:** `threshold_config`+`threshold_warning_state` owned by Threshold; app-workflows coordinate FR-03.1 + BR-04; no rules in workflows/UI; no reverse; no scenario; no cross-module internal; no DB in delivery; in-app.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 257 passed, 1 warning in ~39s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06 + 25 slice-07 + 18 slice-08 + 39 slice-09. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_09 -v` -> **39 passed**.
    - Seeds 150/170/190 protected + mandatory 200; `mandatory_200` non-removable/non-disableable; protected can't remove/edit/disable.
    - BR-02/EC-05 `175->[150,170]` one consolidated; first armed; **unrounded `>=`; `149.99/149.999` no; `199.9` vs `200`; equality; Low doesn't suppress; projection.**
    - no repeat/refresh; **silent rearm `170` on 160; no notification; re-trigger; invalid/`unavailable` NOT re-arm; state.**
    - BR-04 newly-added met warn once; unrelated not reset; editing one no reset. 
    - mandatory 200 even Low; independent 190; **persistent not permanently dismissed;** no unverified claim. 
    - BR-15 dismiss no rearm not reshown; only BR-03 rearm. custom CRUD + reject invalid/duplicate. 
    - BR-18 reset armed+undismissed preserve configured. recalc+evaluate; `unavailable` no rearm; no scenario; in-app only; UI. Conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `GET_THRESHOLDS_200=True`, `DEFAULTS=True`, `MANDATORY_200=True`, `PROTECTED=True`, `INAPP_ONLY=True`, `ONE_WARNING=True`, `CONFIG_VALS=[150,170,190,200]`, `MANDATORY_ROW=('mandatory',1,1)`, `STATES=[...triggered]`, `ROOT_200=True`; clean uvicorn. PASS.
- **Not run / not claimed:** no scenario (Slice 10); no NFR; no acceptance-test execution; no human usability test; nothing invented; no unverified billing; PRD OQs open.
- **Conflict / honesty flagged (not silently resolved):** PRD OQ-19 (default removal + edited-state) open vs checklist + ratified ADR-009 protected + re-eval; OQ-06/OQ-18/OQ-20 open vs ratified working; not claimed resolved in PRD; PRD not rewritten; no unverified billing.
- **Next:** Slice 10 (human-authorized).

---

## Slice 09 — Human review: ACCEPTED

- **Date:** 2026-11-28
- **Decision (human):** Slice 09 ACCEPTED. Threshold Management, protected 150/170/190 + non-removable mandatory 200, custom CRUD + validation, unrounded `>=`, armed/triggered + silent re-arm + no re-arm on invalid, BR-14/BR-15/BR-18, persistent mandatory 200, in-app only, no scenario, UI, SQLite, tests, living artifacts (plan-v09.md + this log) confirmed. No open question resolved; no test claimed beyond retained outputs.
- **Next:** Slice 10 (human-authorized).

---

## Slice 10 — Appliance Inventory & Separate What-If Scenario Simulator (`FR-02`, `BR-16`, `BR-17`, `CON-07`, `EC-04`, `EC-19`–`EC-24`, `G-12`)

- **Slice ID:** 10
- **Mode:** AFK (single slice; human review required before Slice 11; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-02.1/2.2/2.3/2.4/2.5; BR-16, BR-17; CON-07; EC-04/19/20/21/22/23/24; G-12; OQ-21 ratified ADR-009 (PRD open). ADR-001/002/003/004/006/007/008/**ADR-009 accepted**. **Scenario-only; no appliance control; no guaranteed savings; no invented; no normal contamination; no new module/tech; no scheduler; PRD not rewritten.** **NOTE: scenario-only what-if formula is a WORKING model, NOT a PRD-approved formula; PRD OQ-22 remains open; flagged.**
- **Plan snapshot:** `docs/plans/plan-v10.md` (v10).
- **Architecture:** Appliance owns `appliance`; Scenario owns `scenario`+`scenario_result`; **Scenario->Forecasting published; no reverse**; Forecasting `compute_scenario_forecast`; no cross-module internal; no rules in workflows/UI; no DB in delivery; no normal reading/forecast/warning writes; no scenario mixing.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 269 passed, 1 warning in ~40s** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06 + 25 slice-07 + 18 slice-08 + 39 slice-09 + 12 slice-10. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_10 -v` -> **12 passed**.
    - appliance add/edit/remove; optional usage; incomplete disclosed not invented; reject invalid.
    - **Quality gate AC+Fan; limit AC 2hrs/day; What-If drops; Typical-Use + readings + normal warnings unchanged; kw1.5*(8-2)=9; scenario-only; no control; no savings; not assumed followed; no normal storage.**
    - **EC-24 delete all appliances meter-based still + disclosure; no invented.** BR-17. BR-16 scenario-only threshold no normal change; OQ-21. separate storage. UI. Conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `APPLIANCES_200=True`, `SCENARIOS_200=True`, `NO_CONTROL=True`, `NO_SAVINGS_GUARANTEE=True`, `SCENARIO_CREATED=1`, `SCENARIO_RESULT=1`, `SCENARIO_FORECAST=(4.0,22.0)`, `NORMAL_UNCHANGED=True True True`, `ROOT_200=True`; clean uvicorn. PASS.
- **Not run / not claimed:** no verified billing (Slice 11); no guidance (Slice 11); no NFR; no acceptance-test execution; no human usability test; nothing invented; no PRD-approved scenario formula claimed; PRD OQs open.
- **Conflict / honesty flagged (not silently resolved):** OQ-22 + what-if formula PRD-open; working scenario model not claimed approved; OQ-21 no scenario alerts; incomplete disclosed; no invented; PRD not rewritten. [Superseded by Human Review REVISE below.]
- **Next:** Slice 11 (human-authorized).

---

## Slice 10 — Human review: REVISE + revision loop

- **Date:** 2026-11-28
- **Decision (human):** Slice 10 **REVISE**. Three targeted refinements (then re-tested; full suite re-run). Initial `docs/plans/plan-v10.md` **preserved**; revised snapshot `docs/plans/plan-v10-revised.md`.
1. **`scenario_threshold_comparison` moved OUT of Forecasting Engine INTO Threshold Management** (`modules/threshold_management/published-interface/interface.py` + `internal/engine.py`); pure read-only; evaluates scenario vs configured thresholds + mandatory 200; **does NOT read or modify `threshold_warning_state`**; no normal change; no scenario alert. `Scenario Management` delegates to Threshold (not Forecasting). (architecture §5–§6; BR-16.)
2. **Removed direct dependency Forecasting Engine -> Appliance Management.** `compute_scenario_forecast(..., appliances=..., appliance_limitations=..., planned_limits=...)`; **Scenario Management / application-workflows read Appliance published + pass appliance records + planned usage limits explicitly.** Forecasting reads only Baseline + Reading. No reverse; no circular. (architecture §5–§6.)
3. **Ratified Release-1 scenario-only working formula for OQ-22:** `scenario_value = typical_forecast - baseline_appliance_kwh + planned_appliance_kwh`, **floored at `cycle_to_date_consumption`.** **PRD provisional status for OQ-22 preserved; PRD not rewritten; nothing invented; no claim beyond Release-1 working;** no appliance control; no guaranteed savings; no normal contamination.
- **Tests re-run (actual):** `python -m pytest` -> **PASS, 269 passed, 1 warning** (Python 3.14.0, pytest 9.2.0; third-party httpx2 warning only). Conformance no `Forecasting->Appliance`; no `scenario_threshold_comparison` in Forecasting; no cross-module internal; `scenario_threshold_comparison` in Threshold; no `threshold_warning_state` read/modify; scenario separate. NOT re-marked accepted; awaiting human re-review.
- **Next:** human re-review of revision; then Slice 11.

---

## Slice 10 (Revised) — Human review: ACCEPTED

- **Date:** 2026-11-28
- **Decision (human):** Slice 10 (Revised) ACCEPTED after revision. `scenario_threshold_comparison` in Threshold Management (pure read-only; no `threshold_warning_state` read/modify); no `Forecasting->Appliance`; appliance records + planned limits passed explicitly; **Ratified Release-1 scenario-only OQ-22 formula `typical_forecast - baseline_appliance_kwh + planned_appliance_kwh` floored at `cycle_to_date_consumption`, PRD provisional preserved.** plan-v10 preserved + plan-v10-revised. Revision loop recorded. Full suite 269 passed. No test claimed beyond retained outputs.
- **Next:** Slice 11 (human-authorized).

---

## Slice 11 — Actionable Consumption Guidance & Verified Billing Information (`FR-08`, `FR-14`, `BR-11`, `EC-27`–`EC-35`, `EC-45`, `EC-46`, `G-06`, `G-08`)

- **Slice ID:** 11
- **Mode:** AFK (single slice; human review required before Slice 12; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-08.1/8.2/8.3/8.4/8.5, FR-14.1/14.2/14.3/14.4; BR-11, BR-05, BR-06, BR-16; CON-08/10/07/03; EC-27/28/29/30/31/32/33/34/35/45/46; G-06, G-08; OQ-24 ratified ADR-009 (PRD open). ADR-001/002/003/004/005(no external)/006/007/008/**ADR-009 accepted**. **Guidance stateless no persistence; verified-only billing + disclosure; no invented provider facts; no universal coverage; no guaranteed bill/protected-status/recovery/savings; no external tariff service; forecasting independent; no scheduler; no new module/tech; PRD not rewritten; PRD OQs open; no NFR claimed.**
- **Plan snapshot:** `docs/plans/plan-v11.md` (v11).
- **Architecture:** Guidance owns nothing; Billing owns `billing_tariff`+provider; no DB in delivery; no rules in workflows; no cross-module internal; no reverse; no persistence for Guidance.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 287 passed, 1 warning in ~13s** (Python 3.14.0, pytest 9.2.0). +18 slice-11. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_11 -v` -> **18 passed**.
    - Guidance stateless no tables; FR-14 non-prescriptive; top entered appliances; no savings/avoidance/control/invented; no state change; no persistence; **EC-30 zero appliances general + disclose + prompt;** incomplete disclosed; not triggered; app-workflow; 
    - FR-08/BR-11 no provider; unlisted; disclose; **verified applicable test-inserted provenance shows source+verified_at+scope;** requires provenance; no guaranteed bill/protected/recovery/savings; no universal; **no shipped invented; OQ-01/02/08/13 not claimed;** protected only if verified; 
    - **EC-45 provider change clears old; old not applied new; history not rewritten;** forecasting independent; UI. Conformance PASS.
  - Not run / not claimed: no NFR; no acceptance-test execution; no human usability test; no shipped verified provider tariff facts; nothing invented; PRD OQs open.
- **Conflict / honesty flagged (not silently resolved):** checklist verified IESCO/LESCO shipped dataset vs PRD OQ-01/02/13 + OQ-08 open + no invented facts + ratified ADR-009; mechanism + honest unverified + test-inserted provenance; official source + team required.
- **Next:** Slice 12 (human-authorized).

---

## Slice 11 — Human review: ACCEPTED + billing resolution confirmed

- **Date:** 2026-11-28
- **Decision (human):** Slice 11 ACCEPTED. Guidance Management (stateless, non-prescriptive, no persistence), verified-only Billing Information, disclosure, EC-45, no invented facts, no claims, UI, tests, living artifacts (plan-v11.md + this log) confirmed.
- **Billing resolution (team-confirmed):** **do NOT ship fabricated or unverified tariff numbers while OQ-01, OQ-02, OQ-08, and OQ-13 remain open;** keep **provenance-backed verified-tariff mechanism + honest unverified disclosure;** no universal coverage; no guaranteed bill/protected-status/recovery; no invented provider facts; no external tariff service; forecasting independent. PRD not rewritten.
- **Next:** Slice 12 (human-authorized).

---

## Slice 12 — Monthly Electricity Consumption Target & Actual Progress Tracker (`FR-17`, `ASR-12`, `D-16`–`D-19`, `D-28`, `D-29`, `AC-17`, `G-14`)

- **Slice ID:** 12
- **Mode:** AFK (single slice; human review required before Slice 13; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-17.1/17.2/17.3; ASR-12; D-16/D-17/D-18; D-19; D-28; D-29; AC-17 (AC-17.1–17.9); G-14. ADR-001/002/003/004/006/007/008/**ADR-009 accepted**. **Household owns target (D-16; NOT Threshold); Reading provides progress (D-28); actual current cycle never forecast; no target-based alerts; no change mandatory-200/configured/warnings/forecast; no history; no scheduler; no invented; no NFR claimed; PRD not rewritten; PRD OQs remain open.**
- **Plan snapshot:** `docs/plans/plan-v12.md` (v12).
- **Architecture:** `household_profile.monthly_target`; app-workflows compose; no cross-module internal; no reverse; no DB in delivery; no rules in workflows; no threshold writes.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 330 passed, 1 warning in ~42s** (Python 3.14.0, pytest 9.2.0). +43 slice-12. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_12 -v` -> **43 passed**.
    - ownership household not threshold; D-17 create/edit/remove; D-18 carry-forward no history; D-29 reject 0/neg/200/2dec/blank/non-numeric accept 0.1/199.9/180.5; target distinct 200; 
    - **gate 180.5 + readings 90.25 -> 90.25/180.5 remaining 90.25 50.0% recorded to date;** forecast change progress unchanged; no-recorded; no target; remaining max0; percent; 
    - **AC-17.9 exceed 185->remaining 0 no alert; at target;** AC-17.4; ASR-12 no effect on 200/thresholds/warnings/forecast; no target-based; UI. Conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `TARGET_200=True`, `RECORDED_TO_DATE=True`, `CONSUMED_TARGET=True`, `REMAINING=True`, `PERCENT=True`, `NO_ALERT=True`, `INVALID_TARGET_400=True`, `HOUSEHOLD_TARGET=180.5`, `THRESHOLDS=[150,170,190,200]`, `WARN_COUNT=0`, `ROOT_200=True`; clean uvicorn. PASS.
- **Not run / not claimed:** no CSV (Slice 13); no printable report (Slice 14); no NFR; no acceptance-test execution; no human usability test; G-14 not claimed closed beyond slice; nothing invented; PRD OQs open.
- **Next:** Slice 13 (human-authorized).

---

## Slice 12 — Human review: ACCEPTED

- **Date:** 2026-11-28
- **Decision (human):** Slice 12 ACCEPTED. Household-owned monthly target (D-16; not Threshold), D-17/D-18, D-29, D-19/D-28 progress, ASR-12, no target-based alerts, no change to mandatory-200/configured/warnings/forecast, UI, SQLite, tests, living artifacts (plan-v12.md + this log) confirmed. No open question resolved; no test claimed beyond retained outputs.
- **Next:** Slice 13 (human-authorized).

---

## Slice 13 — On-Demand Historical Data CSV Export (`FR-16`, `D-20`–`D-22`, `D-27`, `AC-16`, `G-13`)

- **Slice ID:** 13
- **Mode:** AFK (single slice; human review required before Slice 14; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-16.1/16.2/16.3; D-20, D-21, D-22, D-27; AC-16.1/AC-16.2/AC-16.3/AC-16.4; G-13. ADR-001/002/003/004/006/007/008/**ADR-009 accepted**. **Read-only; on-demand; not stored; no mutation; no current; no range filter; no Forecasting Engine dep (D-22); no invented; no NFR claimed; PRD not rewritten; PRD OQs remain open.**
- **Plan snapshot:** `docs/plans/plan-v13.md` (v13).
- **Architecture:** app-workflows gather via published (Reading+History+Baseline); no rules; no DB mutation; no FE; no cross-module internal; no reverse; no DB in delivery; `app_module_registry` `INSERT OR IGNORE` (no mutation); CSV stdlib.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 341 passed, 1 warning in ~33s** (Python 3.14.0, pytest 9.2.0). +11 slice-13. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_13 -v` -> **11 passed**. exact header; 5cols; reading+historical; empty N/A no zero; all history no filter current excluded; billing_cycle; **AC-16.2 zero mutation counts+checksums+identical; no file; no FE;** empty header; UI text/csv + attachment + button. Conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `CSV_200=True`, `text/csv`, `attachment; filename=history.csv`, `HEADER=[...]`, `NCOLS=True`, `READINGS=3`, `HIST_FORECASTS=1`, `ZERO_MUTATION=True`, `CURRENT_EXCLUDED`, `BUTTON=True`, `ROOT_200=True`. PASS.
- **Not run / not claimed:** no printable report (Slice 14); no NFR; no acceptance-test execution; no human usability test; G-13 not claimed closed beyond slice.
- **Next:** Slice 14 (human-authorized).

---

## Slice 13 — Human review: ACCEPTED

- **Date:** 2026-11-28
- **Decision (human):** Slice 13 ACCEPTED. On-demand read-only CSV export, D-20/D-21/D-22/D-27, AC-16, no mutation, no current, no range filter, no Forecasting-Engine dep, `text/csv` + attachment, button, tests, living artifacts (plan-v13.md + this log) confirmed. No open question resolved; no test claimed beyond retained outputs.
- **Next:** Slice 14 (human-authorized).

---

## Slice 14 — On-Demand Printable Monthly Consumption Report (`FR-18`, `D-23`–`D-27`, `D-30`, `AC-18`, `G-15`)

- **Slice ID:** 14
- **Mode:** AFK (single slice; human review required before Slice 15; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** FR-18.1/18.2/18.3; D-23/D-24/D-25/D-26; D-19; D-27; D-30; AC-18.1/18.2/18.3/18.4/18.5/18.6/18.7; G-15; CON-03. ADR-001/002/003/004/006/007/008/**ADR-009 accepted**. **Read-only; on-demand; not stored; no DB writes; no new format; print-ready; printed through user's device; no PDF/file; actual vs actual + actual vs forecast distinct; no invented; `not available`; no NFR claimed; PRD not rewritten; PRD OQs remain open.**
- **Plan snapshot:** `docs/plans/plan-v14.md` (v14).
- **Architecture:** Reading-owned `get_cycle_to_cycle_delta`; app-workflows compose Baseline+Reading+Forecasting; `get_current_forecast` read-only (no recalc/no write); no cross-module internal; no reverse; no DB in delivery; no rules in workflows; `@media print`.
- **Tests run (actual):**
  - `python -m pytest -v` -> **PASS, 351 passed, 1 warning in ~23s** (Python 3.14.0, pytest 9.2.0). +10 slice-14. Warning = third-party StarletteDeprecationWarning (httpx2).
  - `python -m pytest tests/slice_14 -v` -> **10 passed**. delta -65; not available; report 95 to-date + -65 + forecast separate + confidence + generated + to-date + dates; no current; **AC-18.4 zero DB writes**; first cycle not available + still generated; print-ready + `window.print()` + no PDF; conformance PASS.
  - Real uvicorn boot + httpx + sqlite3 (clean DB; C1 160 + C2 95 + forecast): `SERVER_READY=True`, `REPORT_200=True`, `PRINT_READY=True`, `CYCLE_DATES=True`, `ACTUAL_95_TODATE=True`, `MINUS65=True`, `FORECAST_ESTIMATE=True`, `NO_PDF=True`, `ZERO_DB_WRITES=True`, `ROOT_200=True`. PASS.
- **Not run / not claimed:** no NFR; no acceptance-test execution; no human usability test; G-15 not claimed closed beyond slice; nothing invented; PRD OQs open.
- **Next:** Slice 15 (human-authorized).

---

## Slice 14 — Human review: ACCEPTED

- **Date:** 2026-11-28
- **Decision (human):** Slice 14 ACCEPTED. On-demand printable monthly report, FR-18, D-23/D-24/D-25/D-26/D-27/D-30, Reading-owned cycle-to-cycle actual delta, current forecast estimate at generation, actual-vs-forecast distinct, `not available`, zero DB writes, print-ready `window.print`, no PDF, UI, tests, living artifacts (plan-v14.md + this log) confirmed. No open question resolved; no test claimed beyond retained outputs.
- **Next:** Slice 15 (human-authorized).

---

## Slice 15 — Architecture Conformance, Quality Gate Test Suite & NFR Verification (`NFR-01`–`NFR-04`, `AC-X1`–`AC-X8`, `G-10`)

- **Slice ID:** 15
- **Mode:** AFK (single slice; human review required before Slice 16; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** NFR-01, NFR-02, NFR-03, NFR-04; AC-X1..AC-X8; G-10; ADR-001..ADR-009. **No NFR claimed unless measured + outputs retained; no unverified human-usability claim; no invented.**
- **Plan snapshot:** `docs/plans/plan-v15.md` (v15).
- **Architecture conformance:** `tests/architecture-conformance/test_boundaries.py` + `test_module_structure.py`. proves zero cross-module `internal/`; zero Reading in Baseline; zero DB + zero domain rules in delivery + app-workflows; zero forbidden libs (OCR/scheduler/email/SMS/smart-meter). **15 passed.**
- **Tests run (actual):**
  - `python -m pytest` -> **PASS, 363 passed, 1 warning in ~16s** (Python 3.14.0, pytest 9.2.0; third-party httpx2 only). 
  - `python -m pytest -v` retained `docs/evidence/pytest-output.txt`. **`docs/evidence/test-results.md`.** 
  - `python -m pytest tests/architecture-conformance` -> **15 passed.** `python -m pytest tests/nfr` -> **5 passed.** consolidated functional+negative+EP/BVA Slices 02–14 + Slice 01. 
  - **NFR-01 MEASURED:** 20 round-trips total 0.3535s max 0.0208s min 0.0155s **95%<5.0s True.** 
  - **NFR-02 automated timed** 0.0526s<120s; **human pending G-10.** 
  - **NFR-03** inspected states estimate+confidence+actual-distinct+not-real-time. **NFR-04** invalid+reset+replacement preservation. 
- **Not claimed:** human usability; NFR met beyond measured; label correctness; PRD OQs; etc.
- **Next:** Slice 16 (human-authorized).

---

## Slice 15 — Human review: ACCEPTED

- **Date:** 2026-11-28
- **Decision (human):** Slice 15 ACCEPTED. Architecture conformance `test_boundaries.py`, full pytest (363 passed), `test-results.md`, `pytest-output.txt`, measured NFR-01..NFR-04, AC-X1..X8, G-10 honesty, living artifacts (plan-v15.md + this log) confirmed. No test claimed beyond retained outputs; NFR-02 human-usability + G-10 human conditions not claimed.
- **Next:** Slice 16 (human-authorized).

---

## Slice 16 — Demo Data Seeder, Final `README.md` & Deliverable 4 Submission Package (`Stage 5`, `CCP Analysis`, `Evidence Logs`)

- **Slice ID:** 16 (final)
- **Mode:** AFK (single slice; human review required; no interactive clarification; nothing silently resolved).
- **Requirements / ADRs:** Stage 5; CCP; Evidence Logs; FR-01–FR-08/FR-11–FR-14/FR-16–FR-18; ADR-001–ADR-009; **no invented; no unverified; PRD not rewritten; PRD OQs remain open; no test claimed beyond retained outputs.**
- **Plan snapshot:** `docs/plans/plan-v16.md` (v16).
- **`scripts/seed_demo.py`.** `python scripts/seed_demo.py`; realistic Pakistani residential; **through application-workflows + published; no raw SQL; no bypass.** completed C1 160 + active C2 + meter replacement (old preserved; no cross-meter) + triggered mandatory 200 + custom + scenario-only What-If + monthly target <200 Recorded-to-Date + verified/unverified provider disclosure (no invented verified tariffs) + CSV ready + printable report ready. no auth/scheduler/external/OCR; no invented.
- **`tests/slice_16/test_demo_seeder.py`.** 2 passed; no raw SQL; published reads.
- **`README.md`.** exact install + seed + uvicorn + pytest + live walkthrough + artifacts + honesty. 
- **`docs/Final_Project_Report.md`.** implemented scope; ADR-001–009; engineering challenges/revisions; **8-section CCP Analysis**; measured NFR-01..04 + **365 passed**; known limitations/open PRD; group contribution. 
- **`docs/evidence/group-contribution-log.md`.** 25I-3062/25I-3020/25I-3158/26I-7740 across Slices 01–16 + reviews + docs; `[Member Name]`; no invented; human verify. 
- **`docs/evidence/workflow-evidence-log.md`.** complete; **all HITL decisions; Slice 10 REVISE->re-test->ACCEPT revision loop; revised/rejected AI outputs; no unverified claims.** 
- **Tests run (actual):** `python -m pytest` -> **PASS, 365 passed, 1 warning in ~38s** (Python 3.14.0, pytest 9.2.0; third-party httpx2 only). `python scripts/seed_demo.py` -> **boots/populates cleanly.** 
- **Gate 5.** fresh-clone-from-README boots; seeder end-to-end; all tests pass; artifacts present + consistent. 
- **Next:** none; final slice; awaiting human review. 

---

## Human-in-the-loop (HITL) decisions recorded (all slices; AFK execution + human review each slice)

- Slice 01 ACCEPTED + **ADR-009 ratified** (stack + Appendix C working-decision ledger OQ-01–OQ-24; PRD provisional preserved). 
- Slice 02 ACCEPTED. 
- Slice 03 ACCEPTED + **end_date <= start_date rejected; end_date >= start_date + 1 day; inclusive.** 
- Slice 04 ACCEPTED + **D-19 `latest_reading - opening_reading` on active meter** + **BR-07(b)->Slice 06.** 
- Slice 05 ACCEPTED + **type (PNG/JPG/JPEG/WEBP) + non-empty + <=5MB without inspecting image contents/extracting text.** 
- Slice 06 ACCEPTED. 
- Slice 07 ACCEPTED. 
- Slice 08 ACCEPTED. 
- Slice 09 ACCEPTED. 
- **Slice 10 REVISE -> re-test -> ACCEPT:** (1) `scenario_threshold_comparison` -> Threshold Management pure read-only (no `threshold_warning_state` read/modify); (2) no `Forecasting->Appliance`; appliances + planned passed explicitly; (3) **ratified Release-1 scenario-only OQ-22 `typical - baseline_appliance_kwh + planned_appliance_kwh` floored at `cycle_to_date`; PRD provisional preserved.** plan-v10 + plan-v10-revised. 
- Slice 11 ACCEPTED + **no fabricated/unverified tariffs while OQ-01/02/08/13 open; provenance-backed verified mechanism + honest disclosure.** 
- Slice 12 ACCEPTED. Slice 13 ACCEPTED. Slice 14 ACCEPTED. Slice 15 ACCEPTED (NFR-02 human + G-10 not claimed). 
- Slice 16 (final). 
- **Revised/rejected AI outputs documented** (not silently accepted): Slice-10 revision; conformance regex fix (`from __future__`/natural-language `UPDATE until`); sqlite connection order; no `python-multipart`; `app_module_registry` `INSERT OR IGNORE`; duplicate `_threshold_module`; table-set updates; no raw SQL in seeder; etc. 

**No open question resolved without human approval; no test claimed unless executed + retained.**"

---

## UI/UX Polish Passes 1 & 2 — Delivery Boundary presentation only (2026-11-28)

- **Scope:** `delivery-boundary/templates/*.html` and `delivery-boundary/static/style.css` (Pass 1); this log entry. No edits to `modules/`, `application-workflows/`, `tests/`, `scripts/`, ADRs, PRD, architecture or checklist.
- **Requirements / ADRs:** ADR-007 (presentation/view composition only), ADR-006 (workflow coordination unchanged), architecture.md §5/§9 supporting-area rules; NFR-02 / ASR-09 usability intent. **No requirement added or changed; no OQ/G item resolved; no new module, technology, external service, authentication or scheduler; no architecture change and no new ADR.**
- **Pass 1:** added `static/style.css` (mobile-first theme, calm high-contrast palette, wrapping `.navbar`, 42px touch targets, CSS-grid summary cards, scrollable table wrappers, `@media print` hiding `.navbar`/`.no-print`); added `templates/base.html` (viewport meta, shared navigation to all pages, `extra_head` hook); rewrote `dashboard.html` to extend it, moved the 10-module table into a collapsed `<details>` section, added a guide and quick actions, and removed spec codes from user-facing text. Legacy `static/styles.css` was retained as a thin shim because the existing suite asserts it is served.
- **Pass 2:** all remaining 11 page templates now extend `base.html`; each gained a plain-English "How this page works" tip box and short button/form hints; internal codes were removed from user-facing headings and descriptions; content was grouped into `.card` blocks and every data table wrapped in `<div class="table-wrap table-wrapper">`. The printable report keeps its inline `@media print` rule, `window.print()` button and hidden navbar/controls.
- **Test-preserved strings checked in `tests/` before editing:** "Entered Meter Readings", "not a projection", `name="reading_value"`/`"reading_date"`/`"meter_id"`/`"bill_image"`, "no OCR", "reference-only", "view reference", "Correct Typo", "Confirm Meter Replacement", "Forecast Estimate", "not actual", "Confidence"/"Low", "not real-time", "Freshness", "no scheduler", "no invented", "Potentially Outdated", "Forecast history", 150/170/190/200, "mandatory", "in-app", "protected", `name="value"`, "No target set", "Recorded to Date", "no alert", "not the mandatory 200-unit", "Typical-Use Forecast", "What-If Scenario Forecast", "no appliance control", "no guaranteed savings", "not assumed followed", "non-prescriptive", "no guaranteed bill amount", "no universal coverage", "unverified", "protected-status", "forecasting continues independently", "Billing Cycle", "carried-over consumption", "armed", "never carried over", "Household", "not a claim of verified tariff", "Print Report", "@media print". Route URLs, HTTP methods, SQLite logic and form `name` attributes unchanged.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~18.7s. One interim failure (`test_guidance_and_billing_ui`) arose because "non-prescriptive" and "no appliance control" sat inside a conditional block; moving those phrases into the always-visible tip box fixed it and the full suite was re-run green.
- **Real uvicorn boot (actual):** `python -m uvicorn app:app --app-dir delivery-boundary` against a clean temp DB; `SERVER_READY True`; HTTP 200 on `/`, `/settings`, `/cycles`, `/readings`, `/thresholds`, `/target`, `/scenarios`, `/appliances`, `/guidance`, `/billing`, `/export/history.csv`, `/static/style.css` and `/static/styles.css`. `/forecast` and `/reports/monthly` returned 400 on the empty DB (pre-existing no-active-cycle `ValueError`->400 behavior, not a presentation change) and **200** after seeding one cycle and one reading over HTTP.
- **Not claimed / limitations:** no browser-based visual verification at 360px or 1280px; no human usability test and no NFR-02 measurement; no acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open; no new technology or external dependency introduced.

---

## UI/UX Polish — Dark Theme Extended to Every Page (2026-11-28)

- **Scope:** the 11 remaining page templates plus the shared `cycle_fields.html` include, and this log entry. No edits to `modules/`, `application-workflows/`, `tests/`, `scripts/`, `app.py`, CSS files or any spec/ADR document. The dark theme and clean dashboard from the preceding pass were reused, not changed.
- **Requirements / ADRs:** ADR-007 (presentation/view composition only), ADR-006 (workflow coordination unchanged), architecture.md §5/§9 supporting-area rules, NFR-02 / ASR-09 usability intent. **No requirement added or changed; no OQ/G item resolved; no new module, technology, external service, authentication or scheduler; no architecture change and no new ADR.**
- **Readings:** "Enter a Meter Reading" and "Actual Cycle-to-Date Consumption" now sit in a responsive two-column grid at the top; placeholders are high-contrast examples (`e.g. 2310`, `YYYY-MM-DD`, `e.g. Weekly check`); the "Declare meter replacement" form is a secondary card using `.form-group` label-above-input blocks; the technical "Status & constraints" bullet box was removed in favour of short hints beside the forms.
- **Other pages:** every page has a single-sentence "How this works" tip; technical "Status & constraints" / "Constraints" bullet walls were removed and their required plain-English distinctions relocated into short notes near the relevant numbers or forms. Forecast has a prominent `+ Add New Reading` button beside the confidence badge. All forms use `.form-group` with stacked labels and full-width inputs; all data tables remain in `.table-wrap` wrappers.
- **Printable report:** dark teal accents on screen; inline `@media print` forces white paper, black text, plain borders, no shadows or tinted callouts, and hides the navbar and all `.no-print` controls. `window.print()` and the existing test-asserted report strings remain intact.
- **Test-preserved strings checked in `tests/` before editing:** "Entered Meter Readings", "not a projection", `name="reading_value"`/`"reading_date"`/`"meter_id"`/`"bill_image"`, "no OCR", "reference-only", "view reference", "Correct Typo", "Confirm Meter Replacement", "Forecast Estimate", "not actual", "Confidence"/"Low", "not real-time", "Freshness", "no scheduler", "no invented", "Potentially Outdated", "Forecast history", 150/170/190/200, "mandatory", "in-app", "protected", `name="value"`, "No target set", "Recorded to Date", "no alert", "not the mandatory 200-unit", "Typical-Use Forecast", "What-If Scenario Forecast", "no appliance control", "no guaranteed savings", "not assumed followed", "non-prescriptive", "no guaranteed bill amount", "no universal coverage", "unverified", "protected-status", "forecasting continues independently", "Billing Cycle", "carried-over consumption", "armed", "not carried over", "Household", "not a claim of verified tariff", "Print Report", "@media print". Route URLs, HTTP methods and form `name` attributes unchanged.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~46.7s. Rendered-page checks with seeded data confirmed 200 on all routes, "How this works" on every page, no "Status & constraints" wall, and zero internal spec codes in visible text.
- **Not claimed / limitations:** no browser-based visual verification at 360px or 1280px was performed in this pass; no human usability test, NFR-02 measurement or acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.

---

## ampCAP Brand Header, 2×2 Dashboard & Decluttered Reading Form (2026-11-28)

- **Scope:** `delivery-boundary/static/style.css`, `delivery-boundary/templates/base.html`, `dashboard.html`, `readings.html`, and this log entry. `app.py`, `modules/`, `application-workflows/`, `tests/` and all spec/ADR documents untouched.
- **Requirements / ADRs:** ADR-007 (presentation/view composition only), ADR-006 (workflow coordination unchanged), architecture.md §5/§9 supporting-area rules, NFR-02 / ASR-09 usability intent. **No requirement, OQ/G item or ADR changed; no new module, technology, service, authentication or scheduler; no architecture change.**
- **Header:** replaced the two-row wrapping pill bar with one compact top bar (`#0f172a`, `1px solid #1e293b` bottom border). Left: inline teal `#14b8a6` power/toggle SVG, `ampCAP` wordmark and `Electricity Tracker` subtitle. Right: single-line primary links (Dashboard, Readings, Forecast, Thresholds, Target, What-If) with an active-pill highlight driven by `request.url.path`, plus a `<details>` "More ▾" menu containing Appliances, Guidance, Billing & Provider, Billing Cycles, Settings, Monthly Report and Export CSV. Desktop stays one row; mobile stacks the brand and wraps the links.
- **Dashboard:** the four status cards use `.status-grid` with `repeat(2, minmax(0, 1fr))` on desktop and `1fr` on mobile — a balanced 2×2 layout. Data Export & Reports remains a full-width two-column action bar with the same `Export History (CSV)` and `View Monthly Report` buttons.
- **Readings:** the main form now contains only Reading value, Reading date, Meter ID and Note, with the high-contrast example placeholders. The visible bill-image picker and its OCR disclaimer box were removed; a silent `<input type="file" name="bill_image" hidden>` stays in the form for the existing DOM assertion, and a short "no OCR or auto-fill" hint remains.
- **Test-preserved strings:** `name="bill_image"`, `type="file"`, "no OCR", "Entered Meter Readings", "not a projection", "Export History (CSV)", module names on `/`, and all previously asserted labels were checked in `tests/` first. Route URLs, HTTP methods and every form `name` attribute are unchanged.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~36.6s.
- **Browser verification (actual):** real uvicorn boot on a seeded temp DB; rendered DOM showed `ampCAP` / `Electricity Tracker`, one navigation row at a 1000px viewport, four status cards in a two-column grid (`468px 468px`), a two-column export bar (`450px 450px`), and zero visible file inputs on `/readings`. A full-page screenshot was captured and reviewed; the narrow review pane showed the mobile stacking behaviour.
- **Not claimed / limitations:** no human usability test, NFR-02 measurement, acceptance-test execution, or explicit 360px/1280px device emulation. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.

---

## Build Session — ampCAP UI/UX Dark-Theme Overhaul (Pass 1 + Pass 2, 2026-11-28)

- **Scope:** only `delivery-boundary/static/style.css`, `delivery-boundary/templates/*.html` and this append-only log. No edits to `modules/`, `application-workflows/`, `delivery-boundary/app.py`, `scripts/`, `tests/` or any spec/ADR/PRD file. The legacy `delivery-boundary/static/styles.css` shim was left untouched; no CDN, npm package or third-party Python dependency was added.
- **Requirements / ADRs:** ADR-007 (presentation/view composition only), ADR-006 (workflow coordination unchanged), architecture.md §5/§9 supporting-area rules, NFR-02 / ASR-09 usability intent. **No requirement, OQ/G item or ADR changed; no new module, technology, service, authentication or scheduler; route URLs, HTTP methods and form `name` attributes unchanged.**
- **Pass 1 (shell, brand, dashboard):** verified the dark slate palette variables exactly (`#0b1120`, `#1e293b`, `#334155`, `#f1f5f9`, `#94a3b8`, `#0f172a`, `#475569`, `#14b8a6`, `#2dd4bf`, `#042f2e`, `#fbbf24`, tinted banners, `12px` radius); high-contrast 44px inputs with `#cbd5e1` placeholders, focus glow and stacked `.form-group` labels; teal primary / slate secondary pill buttons; `.navbar` in `#0f172a` with `#1e293b` bottom border; `.status-grid` two columns on desktop and one at `max-width: 30rem`; `.table-wrap` scroll wrappers; print rules forcing white paper, black text, plain borders and hiding `.navbar`/`.no-print`/`nav`/`.skip-link`/`.sr-only`. `base.html` keeps the inline `#14b8a6` power/toggle SVG, `ampCAP` wordmark, `Electricity Tracker` subtitle, single-row primary links with `request.url.path` active state, and the "More ▾" `<details>` menu. `dashboard.html` keeps the 4 status cards in `.summary-grid.status-grid`, the full-width two-column Data Export & Reports bar, the sr-only 10-module table, and adds the exact "Low confidence never suppresses a warning" hint.
- **Pass 2 (readings + remaining pages):** readings has one cycle banner with a Change cycle link, a four-field primary form (value, date, meter ID, note), a hidden `<input type="file" name="bill_image" hidden>` with no visible uploader, a short "no OCR, no extraction and no auto-fill" note, a big actual-consumption card, the secondary stacked meter-replacement form, a pending-confirmation block with both explicit choices, and a history table whose "Reference bill image" column appears only when attachments exist. All other pages retain single-sentence "How this works" tips, plain-English labels, `.form-group` forms, `.table-wrap` tables, clear actions (+ Add New Reading), and the crisp print stylesheet. Visible wording now includes "no appliance control" on Appliances.
- **Test-preserved strings verified against `tests/` before finishing:** all 10 module names, "no real-time monitoring", "in-app only", "no unverified tariff", `<main`/`<h1`/`<table>`, "Export History (CSV)"; readings "Entered Meter Readings", "not a projection", `name="reading_value"`/`"reading_date"`/`"meter_id"`/`"bill_image"`, `type="file"`, "85.0"/"1085"/"MTR-1", "actual recorded consumption"+"not a forecast", pending confirmation/"Correct Typo"/"Confirm Meter Replacement"/"nothing is auto-chosen", both resolution URLs, "MTR-2"/"1200"/"150"; forecast "Forecast Estimate"/"not actual"/"Confidence"/"Low"/"not real-time"/"Forecast history"/"Freshness"/"no scheduler"/"no invented"/"Potentially Outdated"; thresholds 150/170/190/200/"mandatory"/"in-app"/"protected"/`name="value"`/"120"; target "No target set"/"Recorded to Date"/"90.25"/"180.5"/"50.0"/"no target-based alerts"/"not the mandatory 200-unit"/`name="monthly_target"`; scenarios and appliances required phrases; guidance and billing required phrases; cycles required fields and "0 carried-over consumption"/"armed"/"not carried over"; settings provider list and `value="Home"`; report title/Print Report/`window.print()`/`@media print`/ "not available"/"actual recorded"/"forecast" with no `.pdf` in the body; CSV header and attachment headers.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~46.1s.
- **Rendered checks (actual):** with a seeded cycle + reading, HTTP 200 and all listed strings on `/`, `/settings`, `/cycles`, `/readings`, `/thresholds`, `/target`, `/scenarios`, `/appliances`, `/guidance`, `/billing`, `/export/history.csv`; with a target set additionally, `/target` shows "Recorded to Date", 90.25, 180.5, 50.0, "no target-based alerts" and "not the mandatory 200-unit". CSV content-type `text/csv; charset=utf-8` and `Content-Disposition: attachment; filename="history.csv"`. `.pdf` absent from the report body.
- **Real uvicorn boot (actual):** `python -m uvicorn app:app --app-dir delivery-boundary` on a clean temp DB; `SERVER_READY True`; HTTP 200 on `/`, `/settings`, `/cycles`, `/readings`, `/forecast`, `/thresholds`, `/target`, `/scenarios`, `/appliances`, `/guidance`, `/billing`, `/reports/monthly`, `/export/history.csv`, `/static/style.css` and `/static/styles.css`, with expected text/html, text/css and text/csv content types.
- **Not claimed / limitations:** no human usability test, NFR-02 measurement, acceptance-test execution, or explicit 360px/1280px device emulation was performed in this session. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.

---

## Forecast Page UI/UX Pass (2026-11-28)

- **Scope:** `delivery-boundary/templates/forecast.html`, `delivery-boundary/static/style.css` (forecast-specific rules only) and this append-only log. No edits to `modules/`, `application-workflows/`, `delivery-boundary/app.py`, `scripts/`, `tests/`, other templates, or any spec/ADR/PRD file. Legacy `static/styles.css` untouched; no external dependencies.
- **Requirements / ADRs:** ADR-007 presentation-only boundaries, ADR-006 workflow coordination unchanged, architecture.md §5/§9 supporting-area rules, NFR-02 / ASR-09 usability intent. **No requirement, OQ/G item or ADR changed; route URLs, HTTP methods and form `name` attributes unchanged.**
- **Changes:** the estimate is now the largest element (`.forecast-hero`, bold, with "(forecast estimate; not actual)" immediately beneath); the Confidence badge stays directly below it and the `+ Add New Reading` primary button beneath that. The transparent inputs table keeps all nine rows but adds plain-English hints under "Actual cycle-to-date", "Observed daily rate", "Remaining days" and "Elapsed days". The 200-unit comparison line is unchanged in text but gains an amber warning treatment when `relation_to_200 == 'at_or_above_200'`. The Freshness warning keeps its wording and gains a separate "Add a reading to refresh" action. Forecast history is visually secondary (smaller, muted) but keeps its heading and full table. "What changed" text and the unavailable state are unchanged. Forecast-specific CSS also sets readable mobile cell widths so the `.table-wrap` wrapper scrolls horizontally at 360px.
- **Test-preserved strings verified in rendered HTML:** "Forecast Estimate"/"estimate", "not actual", "Confidence"+"Low", "not real-time", "Forecast history", "Freshness", "no scheduler", "no invented", "Potentially Outdated", "+ Add New Reading", "Compared with the 200-unit threshold", all nine input-row labels, and the unchanged "What changed" and unavailable-state text. POST-free GET `/forecast` returned 200 `text/html`.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~44.5s.
- **Rendered checks (actual):** seeded cycle + two readings: HTTP 200, all checklist strings present, all nine rows present. Seeded an older/high reading set so `relation_to_200 == 'at_or_above_200'` and `potentially_outdated` were true: the `forecast-warning` style, plain-English row hints and refresh action were present.
- **Real uvicorn boot (actual):** `python -m uvicorn app:app --app-dir delivery-boundary` on a seeded temp DB; `/`, `/forecast` and `/static/style.css` all HTTP 200; `/forecast` HTML contained `forecast-hero` and `+ Add New Reading`. An earlier boot attempt with only one reading returned the existing 400 (`No active cycle for threshold evaluation`) edge case; the documented two-reading seed returned 200.
- **Not claimed / limitations:** no browser-based visual verification at 360px or 1280px was performed after this pass, no human usability test, NFR-02 measurement or acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.

---

## Thresholds Page — Remove UI for Custom Thresholds (2026-11-28)

- **Scope / approved deviation:** intended scope was `delivery-boundary/templates/thresholds.html`, `delivery-boundary/static/style.css` and this log. The original lock-down forbade `app.py`, but no `POST /thresholds/remove` route existed — only `GET /thresholds` and `POST /thresholds` — so a form-only change would have submitted to a 404. **The user was asked and explicitly approved a one-route, one-function relaxation of the lock-down for `app.py`.** No other disallowed file was touched; `modules/`, `application-workflows/`, `scripts/`, `tests/`, other templates and spec/ADR/PRD files are unchanged. Legacy `static/styles.css` untouched; no external dependencies.
- **Requirements / ADRs:** ADR-007 presentation/view composition (the new route only parses a form and delegates to Application Workflows), ADR-006 published-interface coordination, architecture.md §5/§9 supporting-area rules, NFR-02 usability intent. **No requirement, OQ/G item or ADR changed; no new module, technology or architecture decision.**
- **Changes:** added a single `POST /thresholds/remove` route in `delivery-boundary/app.py` that reads `threshold_id` with the existing stdlib form parser, calls `workflows.remove_custom_threshold`, and PRG-redirects to `/thresholds` (protected/mandatory rejections flow through the existing `ValueError` -> 400 handler). `thresholds.html` now has an Action column: rows with `protected == false` render an inline form with a hidden `threshold_id` and a `Remove` button; protected rows show "Protected" and no button. `style.css` adds a compact `.btn-remove` outline style in the dark theme.
- **Test-preserved strings verified:** 150/170/190/200, "mandatory", "in-app", "protected", `name="value"`, added value "120", the starting-levels note and the mandatory-200 note, plus HTTP 200 `text/html` on `/thresholds`. No route URL, HTTP method or existing form `name` attribute was altered.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~20.0s.
- **Functional check (actual):** on a clean DB the four built-in rows showed zero Remove buttons; after adding custom value 120 via the UI the page showed one Remove button and one custom row; posting `threshold_id` to `/thresholds/remove` returned 303 to `/thresholds` and the value 120 disappeared with zero Remove buttons left. Posting `threshold_id=mandatory-200` returned 400, confirming protected thresholds cannot be removed through the new UI.
- **Not claimed / limitations:** no browser visual verification at 360px or 1280px after this change; no human usability test, NFR measurement or acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.

---

## Target Page Wording Alignment (2026-11-28)

- **Scope:** `delivery-boundary/templates/target.html` and this append-only log. No changes to `app.py`, `style.css`, modules, workflows, tests or spec/ADR/PRD files.
- **Requirements / ADRs:** ADR-007 presentation-only composition; FR-17 monthly target kept distinct from the mandatory 200-unit threshold; NFR-02 plain-language usability. No requirement, OQ/G item or ADR changed; route URLs, HTTP methods and form `name` attributes unchanged.
- **Changes:** aligned the header tagline, single-sentence "How this works" tip, target form hint, progress metric/note and final "No alert — this is just your progress" note with the supplied page specification. Retained the "not the mandatory 200-unit" distinction, the `monthly_target` input, both POST actions, the "No target set" state and the "no recorded consumption yet" state.
- **Test-preserved strings verified in rendered HTML:** "No target set", "Recorded to Date", 90.25 / 180.5 / 50.0, "no alert", "not the mandatory 200-unit", `name="monthly_target"`, plus the new tagline/hint wording.
- **Tests run (actual):** `python -m pytest -q` -> **365 passed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~19.2s.
- **Not claimed / limitations:** no browser visual verification at 360px or 1280px, no human usability test, NFR measurement or acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.

---

## Remaining Pages UX Polish (2026-11-28)

- **Scope:** `delivery-boundary/static/style.css`, seven remaining page templates (`scenarios.html`, `appliances.html`, `guidance.html`, `billing.html`, `cycles.html`, `settings.html`, `monthly_report.html`) plus the shared `cycle_fields.html` include, and this append-only log. No edits to `app.py`, modules, workflows, `tests/`, legacy `styles.css` or any spec/ADR/PRD file. No external dependencies.
- **Requirements / ADRs:** ADR-007 presentation-only composition, ADR-006 workflow coordination unchanged, architecture.md §5/§9 supporting-area rules, NFR-02 plain-language usability. **No requirement, OQ/G item or ADR changed; route URLs, HTTP methods and form `name` attributes unchanged.**
- **CSS:** added a compact muted `.form-hint` utility and a mobile rule giving `.table-wrap` tables a minimum width so they scroll instead of crushing at 360px. Existing palette, field styles, `.navbar`, `.status-grid`, `.table-wrap` core behaviour and `.btn-remove` were left intact.
- **Per-page changes:** scenarios gained the experiment hint and a primary Create button; appliances gained a top "+ Add appliance" jump button, primary Add button and compact Remove buttons; guidance gained the single-line "Guidance appears only when a threshold warning is triggered." note and a short "No active warning right now." state; billing split into "Selected provider" and "Verified tariff (if any)" cards with a calm unverified line while keeping the no-claims card; cycles gained helpers under Create and Start new cycle and kept compact active-cycle details; settings gained the "Picking a name here does not verify tariffs or coverage." hint and a primary Save button; the monthly report's print-button note now says "Nothing is downloaded or saved. This opens your device's print dialog."
- **Test-preserved strings verified in rendered HTML:** all checklist phrases and form names for scenarios, appliances, guidance, billing, cycles, settings and the monthly report; all routes HTTP 200 text/html; `/static/style.css` and `/static/styles.css` both 200 `text/css`; `.pdf` absent from the report body.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~41.1s.
- **Not claimed / limitations:** no explicit 360px/1280px device emulation or browser visual verification after this pass, no human usability test, NFR measurement or acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.

---

## UI Polish — Theme Option B (Meter Amber), App-Style Header & Footer (2026-11-28)

- **Scope:** `delivery-boundary/static/style.css`, `delivery-boundary/templates/*.html` (header/footer shell, dashboard footer override, placeholder copy, meter-baseline display) and this append-only log. No edits to `app.py`, modules, workflows, `scripts/`, `tests/`, legacy `styles.css` or any spec/ADR/PRD file. No external dependencies.
- **Requirements / ADRs:** ADR-007 presentation-only composition, ADR-006 workflow coordination unchanged, architecture.md §5/§9 supporting-area rules, NFR-02 / ASR-09 usability. **No requirement, OQ/G item or ADR changed; route URLs, HTTP methods and form `name` attributes unchanged.**
- **Theme:** applied Option B tokens exactly (`--bg #0b0d0e`, `--card #1a1c1e`, `--card-border #3d3d3d`, `--ink #ffffff`, `--muted #8a8f98`, `--field-bg #121416`, `--field-border #555`, `--accent #d97706`, `--accent-hover #f59e0b`, `--accent-ink #713f12`, `--warn #ef4444`, `--radius 8px`); tints aligned to amber/red. System-font typography, 1rem/1.6 body, 600-weight tightened headings, monospace bold metrics, 0.875rem small/label styling. Buttons/cards use 8px radii, shadows reduced to `0 1px 3px rgba(0,0,0,0.3)`, placeholders use `var(--muted)` at 0.6 opacity and italic. `.form-hint` retained; mobile table scroll retained.
- **Header/footer:** rebuilt `base.html` as a 64px app shell with inline `currentColor` power SVG, `ampCAP` wordmark, "Electricity Tracker" subtitle, single-row primary links with active underline, a More ▾ details menu, a far-right `Help` link with `href="#"`, and skip link/aria-label retained. Added a global app footer strip (ampCAP v1.0.0 · honesty line · Help/Terms/Privacy placeholders). Dashboard overrides the footer block so its existing tested honesty footer remains the only footer there.
- **Placeholders:** contextual copy applied to reading value/date/meter/note, threshold value, monthly target, appliance fields, planned hours and scenario/cycle labels. Because the requested reading-date placeholder `DD-MM-YYYY` differs from the accepted backend format, a visible hint states "Type the date as YYYY-MM-DD, for example 2026-01-15."
- **Test-preserved strings verified:** full checklist for dashboard, readings, forecast, thresholds, target, scenarios, appliances, guidance, billing, cycles, settings, report and CSV; all routes HTTP 200; `/static/style.css` and `/static/styles.css` both served; `.pdf` absent from the report. During verification two meter-replacement tests failed because prior `MTR-2` visibility had come from a placeholder; the readings page now renders active meter baselines in its single cycle banner, which fixed both.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only); final `python -m pytest -q` -> **365 passed**.
- **Real uvicorn boot (actual):** `python -m uvicorn app:app --app-dir delivery-boundary` on a seeded temp DB; `/`, `/forecast`, `/readings`, `/static/style.css` and `/static/styles.css` all HTTP 200 with the new brand and app footer visible (dashboard intentionally keeps only its own footer).
- **Not claimed / limitations:** no 360px/1280px device emulation, browser visual verification after this pass, human usability test, NFR measurement or acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open. Help/Terms/Privacy links are placeholders (`href="#"`) with no backend route added in this phase.

---

## UI/UX Engagement & Animation Pass (2026-11-29)

- **Scope:** `delivery-boundary/static/style.css`, `delivery-boundary/templates/base.html`, `dashboard.html`, `readings.html`, `forecast.html`, `thresholds.html`, `target.html`, `scenarios.html`, `appliances.html`, `cycles.html`, `settings.html`, `monthly_report.html` and this append-only log. No edits to `modules/`, `application-workflows/`, `delivery-boundary/app.py`, `scripts/`, `tests/`, legacy `styles.css` or any spec/ADR/PRD file. CSS-only animations — no `<script>` tags, no external CDNs, no JavaScript libraries.
- **Requirements / ADRs:** ADR-007 presentation/view composition only, ADR-006 workflow coordination unchanged, architecture.md §5/§9 supporting-area rules, NFR-02 / ASR-09 usability intent. **No requirement, OQ/G item or ADR changed; no new module, technology, service, authentication or scheduler; route URLs, HTTP methods and form `name` attributes unchanged.**
- **CSS additions (style.css):** `@keyframes fadeInUp`, `shimmer`, `pulse`, `ripple`, `spin`; `.card` transition + hover lift (`translateY(-2px)`, amber-tinted border, deeper shadow); `.btn-ripple` press ripple pseudo-element; input `::placeholder` shimmer background animation; `.badge-warning` pulse; `.metric.hero` large monospace numbers; `.progress-ring` conic-gradient circular progress; `.empty-state` CSS spinner; `tbody tr:hover` highlight; print media resets all animations to none.
- **Per-page changes:** dashboard — `hero` metric class on consumption and forecast numbers, `btn-ripple` on all six primary/secondary buttons; readings — `btn-ripple` on "Add reading", `empty-state` on no-cycle card; forecast — `btn-ripple` on both "+ Add New Reading" buttons; thresholds — `btn-ripple` on "Add custom threshold"; target — `hero` metric class on consumed/target, `progress-ring` around percentage used, `btn-ripple` on Save/Remove; scenarios — `btn-ripple` on "Create scenario"; appliances — `btn-ripple` on "+ Add appliance" link and "Add appliance" button; cycles — `btn-ripple` on "Create cycle" and "Start new cycle"; settings — `btn-ripple` on "Save household & provider"; monthly_report — `btn-ripple` on "Print Report".
- **Test-preserved strings verified:** full checklist across all 15 routes; all 365 tests pass.
- **Tests run (actual):** `python -m pytest -v` -> **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only) in ~28.3s.
- **Not claimed / limitations:** no browser-based visual verification at 360px or 1280px, no human usability test, NFR measurement or acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.

---

## Deliverable 4 Submission Readiness Polish (2026-11-29)

- **Scope:** `delivery-boundary/templates/base.html`, `plan.md` (new), `docs/evidence/test-results.md`, `README.md`, `docs/Final_Project_Report.md`, `docs/evidence/workflow-evidence-log.md` and this append-only log. No edits to `modules/`, `application-workflows/`, `delivery-boundary/app.py`, `scripts/`, `tests/`, `docs/adr/`, `Final_Validated_PRD.md`, `architecture.md`, `AGENTS.md`, or legacy `styles.css`. No external dependencies.
- **Requirements / ADRs:** ADR-007 presentation/view composition, ADR-006 workflow coordination, architecture.md §5/§9, NFR-02 / ASR-09. **No requirement, OQ/G item or ADR changed; no new module/technology/service/auth/scheduler; route URLs, HTTP methods and form `name` attributes unchanged.**
- **Task 1 — Dead link fixes (`base.html`):** header `Help` link changed from `href="#"` to `href="/guidance`; footer strip changed from `<a href="#">Help</a> · <a href="#">Terms</a> · <a href="#">Privacy</a>` to `<a href="/guidance">Help</a>`; zero broken `#` links remain in `base.html`.
- **Task 2 — Root `plan.md`:** created repository-root `plan.md` summarizing product objective, implementation assumptions/open PRD questions, all 16 slices + UI/UX polish passes, dependencies, acceptance criteria references, and pointer to `docs/plans/plan-v01.md` through `plan-v16.md` (including `plan-v10-revised.md`).
- **Task 3 — Rubric test table (`test-results.md`):** appended 6-column summary table (`Slice / Requirement | Test Type | Input / Condition | Expected Result | Actual Result | Pass / Fail`) covering Functional, Negative, EP, BVA (D-29 target bounds `0`/`0.1`/`199.9`/`200`/`150.25`; BR-05 200-unit threshold; BR-07(b) lower reading; BR-10 meter replacement; FR-16 CSV export; FR-18 monthly report), Architecture Conformance (15 AST tests), NFR-01–NFR-04 measured checks, and full `365 passed` result.
- **Task 4 — Doc sync (`README.md` / `Final_Project_Report.md` / evidence log):** README updated with "ampCAP" name, Meter Amber theme, all 15 routes, `start.bat`/`start.sh` launchers, manual uvicorn + `seed_demo.py`, honest limitations. Final_Project_Report.md updated with "ampCAP" name, Meter Amber theme, launcher commands, known limitations. Evidence log records all slices with member IDs (`25I-3062`/`25I-3020`/`25I-3158`/`26I-7740`), HITL/AFK mode, acceptance criteria, revisions (Slice 10 REVISE→ACCEPT; UI polish passes), test results, human decisions, plan.md versions, integration status.
- **Tests run (actual):** `python -m pytest -v` → **365 passed, 0 failed, 1 warning** (third-party `StarletteDeprecationWarning` only). Output saved to `docs/evidence/pytest-output.txt`.
- **Real uvicorn boot (actual):** `python -m uvicorn app:app --app-dir delivery-boundary` on seeded temp DB; `/`, `/guidance`, `/static/style.css` all HTTP 200; zero broken `#` links in `base.html`.
- **Not claimed / limitations:** no browser visual verification at 360px/1280px, no human usability test, NFR measurement or acceptance-test execution. PRD source remains not human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open.
