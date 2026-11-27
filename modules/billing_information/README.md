# Billing Information

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002, ADR-005)
Selected electricity provider information and verified tariff information; billing explanations.

## Boundary
- Billing explanations only when applicable provider tariff + eligibility information is **verified**; missing/outdated/unverified/unsupported coverage is disclosed (BR-11, CON-08, CON-10).
- No guaranteed bill amounts, protected status, recovery periods, savings, or universal provider coverage.
- **Forecasting must not depend on tariff availability** (FR-08.3).
- No external tariff service / provider API; no smart-meter integration (ADR-005).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-01, OQ-02, OQ-08, OQ-11, OQ-13 remain open in the PRD; no provider/tariff facts are invented.
