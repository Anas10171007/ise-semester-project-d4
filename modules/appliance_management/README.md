# Appliance Management

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002)
Appliance information and typical-use information.

## Boundary
- Does **not** control appliances or assert that planned usage is followed (BR-16, CON-07).
- Incomplete/missing appliance data is disclosed as a forecast limitation; no values invented; meter-based forecasting still works (BR-17).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-21, OQ-22 remain open in the PRD.
