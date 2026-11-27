# Scenario Management

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002)
User-created what-if scenarios, planned usage limits and saved scenario results.

## Boundary
- Requests calculations from **Forecasting Engine** through its published interface; scenario results remain separate from actual readings, normal forecasts and normal warning states (BR-16, ADR-002, ADR-004).
- Scenario-only threshold comparison must not alter normal warning states.
- Planned usage limits affect only what-if results; nothing implies physical appliance control or guaranteed savings (CON-07).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-21 remains open in the PRD.
