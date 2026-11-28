# Scenario Management

**Status:** Slice 10 implemented + REVISED (human review).

## Responsibility (architecture.md §5, ADR-002, ADR-004)
User-created what-if scenarios, planned usage limits and saved scenario results.

## Slice 10 implemented
- `internal/` repository + `published-interface/`; owns `scenario` + `scenario_result`.
- `create_scenario`, `list`, `get`, `remove`, `save_result`; planned usage limits `{appliance_id, planned_daily_hours}`; numeric >=0; nothing invented.
- **Scenario -> Appliance Management** published (reads appliance + limitations, passes explicitly); **Scenario -> Forecasting Engine** published `compute_scenario_forecast`; **Scenario -> Threshold Management** `scenario_threshold_comparison`; **no reverse; no Forecasting->Appliance.**
- **scenario results separate; nothing written to reading/forecast/warning;** scenario-only threshold comparison no normal change (BR-16); **OQ-21 no independent scenario alerts.**
- planned limits only what-if; not actual; not assumed followed; no appliance control; no guaranteed savings. 

## REVISED (human review)
- `scenario_threshold_comparison` delegates to **Threshold Management** (not Forecasting). 
- appliance records + planned limits passed explicitly to Forecasting. 
- **Ratified Release-1 scenario-only working formula (OQ-22 provisional):** `scenario_value = typical_forecast - baseline_appliance_kwh + planned_appliance_kwh`, floored at `cycle_to_date_consumption`. 
