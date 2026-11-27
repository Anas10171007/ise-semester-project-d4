# History Management

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002, ADR-008)
Preservation and retrieval of historical forecast records.

## Boundary
- Does **not** own meter-reading history (Reading Management does).
- Application Workflows coordinates the atomic handoff when a new current forecast replaces the previous current forecast: preserve previous + replace current in ONE SQLite transaction; no intermediate/failed calculations stored (ADR-008, D-07, NFR-04).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-10 (retention/deletion/export) remains open in the PRD.
