# plan-v10-revised.md — Slice 10 REVISED (human review)

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice:** Slice 10 — Appliance Inventory & Separate What-If Scenario Simulator (`FR-02`, `BR-16`, `BR-17`, `CON-07`, `EC-04`, `EC-19`–`EC-24`, `G-12`)
**Date:** 2026-11-28
**Status:** Human review **REVISE** → revision applied; re-tested. (Initial snapshot preserved: `docs/plans/plan-v10.md`.)
**Supersedes in `plan-v10.md`:** the three items below; everything else in `plan-v10.md` stands.
**PRD status:** OQ-22 provisional preserved; nothing rewritten; no unverified claims; no NFR claimed.

## Human review decision recorded
Human review decision on Slice 10: **REVISE.** Three targeted refinements applied (then re-tested; full suite re-run).

## Revision 1 — `scenario_threshold_comparison` moved to Threshold Management (architecture §5–§6; BR-16)
- **Removed `scenario_threshold_comparison` from `Forecasting Engine`.** 
- **Added `scenario_threshold_comparison` to `Threshold Management`** (`modules/threshold_management/published-interface/interface.py` + `internal/engine.py`). 
- **Pure, read-only.** Evaluates a scenario forecast against **configured thresholds + the mandatory 200-unit threshold**, reading `threshold_config` ONLY; **does NOT read or modify `threshold_warning_state`**; no trigger/dismiss/re-arm; no scenario alert; no normal warning-state change; in-app only; no invented; labeled scenario result; unrounded `>=`. `reads_warning_state=false`, `modifies_warning_state=false`. 
- `Scenario Management.scenario_threshold_comparison` now delegates to **Threshold Management** (not Forecasting); app-workflows calls scenario published. No normal change. 

## Revision 2 — no direct Forecasting Engine → Appliance Management dependency (architecture §5–§6)
- **Removed `_appliance` / `modules.appliance_management` import from `Forecasting Engine`.** Forecasting now reads only **Baseline Management** + **Reading Management**. 
- `compute_scenario_forecast(..., appliances=None, appliance_limitations=None, planned_limits=None, ...)` receives **appliance records + appliance_limitations + planned usage limits EXPLICITLY as input parameters.** 
- **Scenario Management** reads **Appliance Management** published (`list_appliances`, `appliance_limitations`) and passes them into Forecasting; **application-workflows** coordinates. No `Forecasting -> Appliance` reverse; no cross-module internal; no circular dependency. 
- **Scenario -> Appliance** + **Scenario -> Forecasting** + **Scenario -> Threshold**; no reverse; no scenario contamination. 

## Revision 3 — RATIFIED Release-1 scenario-only formula for OQ-22
**Team-approved Release 1 working formula** (`SCENARIO_FORMULA_RATIFIED`); **PRD provisional status for OQ-22 preserved; PRD not rewritten; no claim beyond Release-1 working.** 

    scenario_value = typical_forecast - baseline_appliance_kwh + planned_appliance_kwh
    **floored at cycle_to_date_consumption.**

- `typical_forecast` = slice-7 typical-use (unchanged). 
- `baseline_appliance_kwh` = entered appliance baseline kWh contribution over remaining-cycle horizon (`estimated_daily_kwh` OR `wattage_w/1000 * typical_daily_hours`; × remaining_days; **nothing invented**). 
- `planned_appliance_kwh` = appliance_kw × planned_daily_hours × remaining_days (scenario-only user planned usage limit; **not assumed followed**). 
- per planned appliance `{appliance_id, planned_daily_hours}`; matching appliance; numeric >=0; incomplete skipped + disclosed. 
- scenario-only; `scenario_adjustment_units = scenario - typical`; `floored_at_cycle_to_date`. 
- **Supersedes the provisional `typical - baseline + planned`-style working note in `plan-v10.md`;** no normal contamination; no appliance control; no guaranteed savings; no invented; scenario separate; `unavailable` not invented. 

## Re-tested results (actual; full suite re-run)
- `python -m pytest` -> **269 passed, 1 warning** (Python 3.14.0, pytest 9.2.0; third-party httpx2 warning only). 
- Added scenario-only assertions (ratified formula; `baseline_appliance_kwh`/`planned_appliance_kwh`; floor at `cycle_to_date`; no invented; scenario-only; no normal change). 
- Conformance **no `Forecasting->Appliance`**; no cross-module internal; no `scenario_threshold_comparison` in Forecasting; `scenario_threshold_comparison` in Threshold; no `threshold_warning_state` touched; scenario separate. 

## Preserved
`docs/plans/plan-v10.md` (initial Slice 10 snapshot) unchanged. Architecture boundaries otherwise as `plan-v10.md`.
