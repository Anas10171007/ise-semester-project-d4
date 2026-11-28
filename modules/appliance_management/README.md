# Appliance Management

**Status:** Slice 10 implemented.

## Responsibility (architecture.md §5, ADR-002)
Appliance information and typical-use information.

## Slice 10 implemented
- `internal/` repository + `published-interface/`; owns `appliance`; `add/edit/remove`, `list`, `get`, `appliance_limitations`, `initialize_schema`.
- `appliance(name, wattage_w, estimated_daily_kwh, typical_daily_hours)`; name required; usage optional; non-negative numeric; nothing invented; retained until changed/removed.
- **BR-17/FR-02.5 incomplete/missing disclosed; no appliance data disclosed; meter-based forecast still runs; no invented.**
- **no appliance control; not evidence of actual consumption; no guaranteed savings; planned limits not stored here (Scenario).** (FR-02.1/2.2/2.5, BR-16/17, CON-07, EC-04/19/20/24.)
