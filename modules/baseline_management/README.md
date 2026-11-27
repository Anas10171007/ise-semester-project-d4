# Baseline Management

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002)
Billing-cycle and meter-baseline information; remaining billing-cycle days.

## Boundary
- Does **not** own meter readings or validate them.
- **No reverse dependency** on Reading Management; Application Workflows coordinates workflows involving both modules (D-09, ADR-004, ADR-006).
- Fresh baseline per new cycle; separate baseline on confirmed meter replacement; history preserved (BR-09, BR-10); cycle-specific warning reset coordinated with Threshold Management (BR-18).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-03 (billing-date fields) and OQ-15 remain open in the PRD.
