# Household Management

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002)
Household-level information and context; the monthly consumption target value (D-16, FR-17, ASR-12).

## Boundary
- Does **not** own readings, baselines, forecasts, tariff rules, thresholds, or warning states.
- Does **not** compute target progress from readings (Reading Management does, D-28).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-22 (common household fields) remains open in the PRD; no fields are invented here.
