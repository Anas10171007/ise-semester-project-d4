# Guidance Management

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002)
User-facing explanations and consumption guidance.

## Boundary
- Does **not** independently alter forecast confidence/status, readings, forecasts, or warning states.
- Guidance must not guarantee savings/threshold avoidance, assume planned limits are followed, or imply appliance control.
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- **No persistence responsibility has been decided** (architecture.md §7); no owned tables are created; `initialize_schema` is a no-op.

## Open questions preserved
OQ-24 remains open in the PRD; no guidance content rules are invented.
