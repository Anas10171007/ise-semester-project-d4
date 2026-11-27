# plan-v09.md — Snapshot after Slice 09

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 09 — Mandatory 200-Unit Threshold & Custom Warning Lifecycle (`FR-03`, `BR-01`–`BR-05`, `BR-13`–`BR-15`, `BR-18`, `BR-20`, `EC-05`, `EC-08`–`EC-10`, `EC-13`–`EC-18`, `EC-43`)
**Date:** 2026-11-28
**Mode:** AFK execution of a single slice; human review required before Slice 10. Slice 01–08 accepted; ADR-009 ratified.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-008; ADR-009 accepted. No new domain module; no new technology; **in-app only; no scheduler.** PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 09 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Threshold Management** (`modules/threshold_management/`) — `internal/repository.py` + `internal/engine.py` + `published-interface/`; owns `threshold_config` + `threshold_warning_state`.

**Thresholds (BR-01, BR-13, OQ-06 ratified per ADR-009; PRD OQ-06 open; nothing invented):**
- seeded **150 / 170 / 190 protected defaults** (BR-01; cannot remove; nothing invented); **non-removable + non-disableable mandatory 200** (BR-05; FR-03.4; cannot remove/disable; `mandatory_200` active); mandatory evaluated independently; `INSERT OR IGNORE` doesn't overwrite; no reverse; 
- **full CRUD for custom**; **positive numeric**; **reject blank/non-numeric/zero/negative; reject duplicate** (active; incl defaults + 200); no invented max/min; **editing one doesn't reset others**; removing custom stops warnings; can't remove/edit/disable protected; `remove_threshold`, `remove_custom_threshold`, `edit_custom_threshold`, `add_custom_threshold`, `disable_threshold`, `list_thresholds`, `get_threshold`, `get_mandatory_200`. 

**armed/triggered state machine (BR-02, BR-03, BR-04, BR-15, BR-14, BR-18):**
- **unrounded projected end-of-cycle `forecast_value >= value`** (OQ-18 ratified; PRD open; round only display); based on projection not units-so-far; `>=` equality met; **199.9 vs 200**; 
- armed + met → one warning + triggered; **triggered + still met no repeat on refresh/recalc**; **EC-05 first forecast armed meeting → warning**; 
- **BR-03 silently re-arm when a VALID forecast falls strictly below; no notification; later met → warn again; invalid reading / unable-to-calculate NOT re-arm; state unchanged.** 
- **BR-04 newly added already-met → one warning + triggered; editing re-evaluate; unrelated not reset; edited own re-eval (OQ-19 ratified; PRD open).** 
- **BR-14 one consolidated warning listing every triggered by value; no stacked identical; one evaluation.** 
- **BR-15 dismissal hides current display; doesn't re-arm; not re-shown while triggered; re-arm only BR-03.** `dismiss_warning`. 
- **BR-18 new cycle reset cycle-specific to armed + not dismissed; preserve configured** (slice-3 + slice-9; `reset_cycle_warnings`; `dismissed` reset; `threshold_config` untouched). 
- `evaluate_thresholds`. `threshold_warning_state`. no scenario (BR-16); no invented. 

**Mandatory 200-unit (BR-05, FR-03.4, OQ-20 ratified per ADR-009; PRD OQ-20 open):**
- after each valid recalc evaluate 200; one in-app warning when armed + forecast>=200; **applies initial + Low-confidence; Low doesn't suppress; evaluated even if 190 removed; independent; can't remove/disable; can't be permanently dismissed while >=200; may close detailed current view but persistent in-app indicator remains + re-shown on meaningful update/reopen; `mandatory_200_persistent_indicator`; label forecast; no unverified billing/tariff/protected-status claim.** uses BR-02/03. 

**BR-20 in-app only (EC-43); no SMS/email/push; no external; no scheduler.** 

**application-workflows/** — `evaluate_thresholds`, `recalculate_forecast_and_evaluate_thresholds` (slice-7 recalc + ADR-008 then evaluate; invalid/unavailable no re-arm; FR-03.1), `list_thresholds`, `add_custom_threshold`, `edit_custom_threshold`, `remove_custom_threshold`, `dismiss_warning`. no rules; published-only; no reverse. 

**FR-03.1 + BR-04 evaluation** after valid recalc + threshold change; `/forecast` recalc→evaluate; `/thresholds`. 

**delivery-boundary/** — `GET /thresholds` + `POST /thresholds`; semantic; consolidated banner; persistent mandatory; protected display; custom add; honesty; no domain rules; no DB; no evaluation in UI. no external. 

**SQLite** — `threshold_config`, `threshold_warning_state`; module-prefixed; no invented; no cross-FK; `dismissed`; protected; migration-safe `_ensure_dismissed_column`. 

## Requirements / ADR coverage (Slice 09)

- **FR-03.1** evaluate after valid recalc + threshold change; **FR-03.2** in-app only; **FR-03.3** BR-02/03/04/14/15/18; **FR-03.4** mandatory 200 + Low + no unverified + repetition/re-arming; **FR-03.5** display 150/170/190 + custom CRUD + validate + OQ-19; 
- **BR-01** defaults + custom + OQ-19; **BR-02** met `>=`, armed/triggered, start armed, no repeat, projection; **BR-03** silent rearm + invalid not rearm; **BR-04** warning-setting changes; **BR-05** mandatory 200; **BR-13** validation + duplicates + can't remove 200; **BR-14**; **BR-15**; **BR-18**; **BR-20**; **BR-16** no scenario. 
- **EC-05/08/09/10/13/14/15/16/17/18/43.** **AC-X1/AC-X2/AC-03.** no external. 
- **OQ-06/18/19/20** working per ratified ADR-009; **PRD remains open; nothing invented; no accuracy claim; no unverified billing/protected; no scheduler; no scenario effects; no monthly target (Slice 12).** 
- ADR-001/002/003/004/006/007/008/009. no NFR claimed. 

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **257 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06 + 25 slice-07 + 18 slice-08 + 39 slice-09. Warning = third-party `StarletteDeprecationWarning` (httpx2).
  - **Seeds:** 150/170/190 protected + mandatory 200; `kind`; `protected`; `active`. 
  - **BR-02/EC-05:** `175→[150,170]` one consolidated; first armed met; unrounded `>=`; `149.999/149.99` no; equality; `199.9` vs `200`; Low doesn't suppress; not actual-so-far. 
  - **no repeat/refresh; silent rearm `170` on 160; no notification; re-trigger; invalid `None` no rearm; states.** 
  - **BR-04** newly-added met warn once; unrelated preserved; editing one no reset. 
  - **mandatory 200** even Low; independent 190; persistent; not removable/disableable; can't permanently dismiss; `199.9 vs 200`. 
  - **BR-15 dismissal** no rearm; not re-shown; only BR-03 rearm. 
  - **custom CRUD** + reject invalid/duplicate (+defaults/mandatory); `protected`. 
  - **BR-18** reset armed + not dismissed; configured preserved. 
  - **recalc+evaluate; `unavailable` no rearm; no scenario; in-app only.** 
  - UI; conformance PASS.
- Real uvicorn boot + httpx + sqlite3 (clean DB): `SERVER_READY=True`, `GET_THRESHOLDS_200=True`, `DEFAULTS=True`, `MANDATORY_200=True`, `PROTECTED=True`, `INAPP_ONLY=True`, `ONE_WARNING=True`, `CONFIG_VALS=[150,170,190,200]`, `MANDATORY_ROW=('mandatory',1,1)`, `STATES=[default_150 triggered, default_170 triggered, default_190 triggered, mandatory_200 triggered]`, `ROOT_200=True`; clean uvicorn. PASS.
- Not run / not claimed: no scenario (Slice 10); no NFR; no acceptance-test execution; no human usability test; nothing invented; no unverified billing; PRD OQs open.

## Conflict / honesty flagged (not silently resolved)

- PRD OQ-19 says default removal + edited-threshold-state open; checklist slice-9 + ratified ADR-009 → protected 150/170/190 + non-removable 200; edited re-evaluated; PRD not rewritten; nothing invented. 
- PRD OQ-06/OQ-18/OQ-20 open; working per ratified ADR-009 (positive numeric no invented bound; unrounded `>=`; mandatory persistent OQ-20); not claimed resolved in PRD. 
- `mandatory 200` not a tariff/protected-status claim; no unverified billing. 

## Next checkmark (after human approval)

Slice 10 — Appliance Inventory & Separate What-If Scenario Simulator (`FR-02`, `BR-16`, `BR-17`, `CON-07`, `EC-04`, `EC-19`–`EC-24`, `G-12`). **Not started.**
