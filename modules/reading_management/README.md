# Reading Management

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002)
Manual meter-reading entry, validation, accepted readings and reading history. Derives actual cycle-to-date consumption, the cycle-to-cycle consumption difference (D-19, D-26) and target-progress figures (D-28).

## Boundary
- Does **not** calculate forecasts or own billing-cycle/meter baselines.
- **One-way dependency:** Reading Management requests baseline information through Baseline Management's published interface; Baseline Management must **not** depend back on Reading Management (D-09, ADR-004).
- Invalid readings never overwrite valid state (BR-07, BR-21).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-03, OQ-14, OQ-15, OQ-16 remain open in the PRD; no validation rules are invented here.
