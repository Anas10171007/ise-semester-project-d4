# plan-v10.md — Snapshot after Slice 10

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 10 — Appliance Inventory & Separate What-If Scenario Simulator (`FR-02`, `BR-16`, `BR-17`, `CON-07`, `EC-04`, `EC-19`–`EC-24`, `G-12`)
**Date:** 2026-11-28
**Mode:** AFK execution of a single slice; human review required before Slice 11. Slice 01–09 accepted; ADR-009 ratified.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-008; ADR-009 accepted. No new domain module; no new technology; no appliance control; no scheduler. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 10 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Appliance Management** (`modules/appliance_management/`) — `internal/repository.py` + `published-interface/`; owns `appliance`.
- `appliance(appliance_id, name, wattage_w, estimated_daily_kwh, typical_daily_hours)`. **name required; usage optional; nothing invented; non-negative numeric.**
- **FR-02.1 add/edit/remove**; FR-07.4 retained until changed/removed; FR-02.2 typical-usage entered; 
- **BR-17/FR-02.5 incomplete/missing appliance disclosed**; no appliance data → disclose; **meter-based forecast still runs**; no invented appliance; 
- **no appliance control; not evidence of actual consumption; no guaranteed savings;** planned limits NOT stored here (Scenario). `appliance_limitations`. 
- (EC-04/19/20/24.)

**Scenario Management** (`modules/scenario_management/`) — `internal/repository.py` + `published-interface/`; owns `scenario` + `scenario_result`.
- `scenario(name, cycle_id, meter_id, planned_limits[appliance_id+planned_daily_hours], notes)`; `scenario_result`; `create_scenario`, `list`, `get`, `remove`, `save_result`. 
- **Scenario Management -> Forecasting Engine** published `compute_scenario_forecast`; **no reverse**; scenario-only; 
- **scenario results SEPARATE from actual readings + typical/normal forecasts + normal warnings;** nothing written to reading/forecast/warning; 
- **scenario-only threshold comparison `scenario_threshold_comparison`** reads thresholds, **no normal warning-state change** (BR-16); 
- **OQ-21 no independent scenario alerts (ratified ADR-009; PRD open);** 
- planned usage limits affect ONLY what-if; **not assumed followed; no appliance control; no guaranteed savings;** (FR-02.3/2.4, CON-07; EC-21/22/23). 

**Forecasting Engine** — `compute_scenario_forecast` + `scenario_threshold_comparison`. 
- computes **Typical-Use first UNCHANGED** (`compute_forecast` read-only; no `recalculate`; no current mutation; no reading/warning change); scenario side-by-side; 
- **scenario-only what-if WORKING model — NOT a PRD-approved formula; PRD OQ-22 (field schema + what-if formula) remains open; flagged.** 
  `appliance_kw=wattage_w/1000`; `daily_reduction=appliance_kw * max(0, typical_daily_hours - planned_daily_hours)`; `scenario_value = typical + extra*remaining - daily_adjustment_total*remaining`; clamped nonneg; only entered appliance data + user planned limit; **nothing invented; incomplete appliance skipped + disclosed;** no appliance effect if data incomplete; 
- scenario Low; not actual; no control; no savings; scenario-only; `unavailable` not invented; 

**application-workflows/** — `list_appliances`, `get_appliance_limitations`, `add_appliance`, `edit_appliance`, `remove_appliance`, `create_scenario`, `list_scenarios`, `request_scenario_projection`, `scenario_threshold_comparison`, `get_typical_use_forecast`. no rules; published-only; no normal touch. 

**delivery-boundary/** — `GET /appliances`,`POST /appliances`,`POST /appliances/{id}/remove`, `GET /scenarios`,`POST /scenarios`; **What-If Simulator Typical-Use vs What-If distinct;** honesty; no domain rules; no DB; no calc; no scenario→normal. no new tech. 

**SQLite** — `appliance`, `scenario`, `scenario_result`; module-prefixed; no invented; separate; no cross-FK; no normal contamination. 

## Requirements / ADR coverage (Slice 10)

- **FR-02.1** add/edit/remove; **FR-02.2** typical-use + planned limits (scenario); **FR-02.3** Typical-Use vs What-If separate; **FR-02.4** planned limits only what-if, not actual/followed/control; **FR-02.5/BR-17** incomplete disclose + continue meter-based. 
- **BR-16** scenario separation + scenario-only threshold + no normal change + no appliance control + no guaranteed savings + OQ-21; **BR-17**; **CON-07**; no invented. 
- **EC-04/19/20/21/22/23/24; G-12.** **OQ-21 ratified; PRD open.** **OQ-22** working... what-if formula NOT PRD-approved; flagged. 
- ADR-001/002/003/004/006/007/008/009. no external; no auth; no scheduler; no OCR. no NFR claimed. 

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **269 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06 + 25 slice-07 + 18 slice-08 + 39 slice-09 + 12 slice-10. Warning = third-party `StarletteDeprecationWarning` (httpx2).
  - **Quality gate:** AC + Fan → scenario limiting AC 2 hrs/day → **What-If drops; Typical-Use + actual readings + normal warning states completely unchanged.** 
  - AC kw1.5 × (8-2)=9 kWh/day reduction; applied; scenario adjustment <0; 
  - **EC-24 delete all appliances → meter-based still runs + disclosure; no invented; scenario==typical.** 
  - **BR-17 incomplete disclosed; no invented.** 
  - **BR-16 scenario-only threshold no normal change; OQ-21 no scenario alert.** 
  - **no appliance control; no planned-assumed-followed; no guaranteed savings.** 
  - scenario separate storage; normal untouched; UI; conformance PASS.
- Real uvicorn boot + httpx + sqlite3 (clean DB; today 2026-11-28; as_of=today... note cycle 11/1-11/30): `SERVER_READY=True`, `APPLIANCES_200=True`, `SCENARIOS_200=True`, `NO_CONTROL=True`, `NO_SAVINGS_GUARANTEE=True`, `SCENARIO_CREATED=1`, `SCENARIO_RESULT=1`, `SCENARIO_FORECAST=(4.0,22.0)`, `NORMAL_UNCHANGED=True True True`, `ROOT_200=True`; clean uvicorn. PASS.
- Not run / not claimed: no verified billing (Slice 11); no guidance (Slice 11); no NFR; no acceptance-test execution; no human usability test; nothing invented; no PRD-approved scenario formula claimed; PRD OQs open.

## Conflict / honesty flagged (not silently resolved)

- **OQ-22 / what-if formula:** PRD says final field schema + what-if formula require product validation; PRD OQ-22 open; ratified ADR-009 working; **scenario-only model implemented as a WORKING, clearly-labeled approach, NOT claimed PRD-approved;** no invented appliance data; incomplete disclosed; human validation requested. 
- **OQ-21:** no independent scenario alerts (ratified); scenario-only comparison; PRD open. 
- appliance usage fields optional; meter-based always works. 

## Next checkmark (after human approval)

Slice 11 — Actionable Consumption Guidance & Verified Billing Information (`FR-08`, `FR-14`, `BR-11`, `EC-27`–`EC-35`, `EC-45`, `EC-46`, `G-06`, `G-08`). **Not started.**
