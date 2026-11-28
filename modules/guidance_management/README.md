# Guidance Management

**Status:** Slice 11 implemented (was scaffold).

## Responsibility (architecture.md §5, ADR-002)
User-facing explanations and consumption guidance.

## Slice 11 implemented
- `internal/guidance.py` + `published-interface/`. **STATELESS; owns NO DB tables; no persistence added** (no persistence approved; `initialize_schema` no-op; `OWNED_TABLES=()`). 
- `generate_guidance(threshold_warning_triggered, appliances?, appliance_limitations?, ...)`: **FR-14 non-prescriptive guidance when threshold warning triggered (EC-46);** top energy-consuming **entered** appliances (not invented) OR general conservation + **prompt current reading/appliances when insufficient (EC-30);** disclose limitation; **no guaranteed savings/avoidance; no appliance control; planned not assumed followed; no real-time; no unverified billing;** EC-27/28/29. 
- **does NOT independently change forecast confidence/status, readings, forecasts, warning states.** app-workflows `get_consumption_guidance`. OQ-24 working per ratified ADR-009; PRD open.
