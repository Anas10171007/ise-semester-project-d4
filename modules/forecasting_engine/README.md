# Forecasting Engine

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002, ADR-008)
Forecast calculations, current forecast results, confidence and potentially outdated forecast status.

## Boundary
- Does **not** own historical forecast records (History Management), billing tariffs (Billing Information), scenario definitions (Scenario Management), or normal warning state (Threshold Management).
- Forecasting must not depend on tariff availability.
- Scenario calculations requested by Scenario Management stay separate from normal forecasts and normal warnings (BR-16).
- No scheduler / time-driven recalculation; recalculate on relevant input changes; check outdated status when a forecast is requested or displayed.
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-04 (confidence rule), OQ-05, OQ-16, OQ-17, OQ-18 remain open in the PRD; no formula is invented here.
