# Threshold Management

**Status:** Slice 01 scaffold — structure only; no domain logic implemented.

## Responsibility (architecture.md §5, ADR-002)
Threshold configuration/evaluation and normal warning states.

## Boundary
- Mandatory 200-unit threshold cannot be removed or disabled; evaluated even at Low confidence (BR-05, FR-03.4).
- Normal warning states separate from scenario-only threshold indications (BR-16); scenario results never alter normal warnings.
- In-app warnings only; no SMS/email/push (BR-20).
- Does **not** own the monthly consumption target (Household Management, D-16, ASR-12).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables when added.
- No owned domain tables in Slice 01. `initialize_schema(connection)` hook is a no-op stub.

## Open questions preserved
OQ-06, OQ-18, OQ-19, OQ-20 remain open in the PRD; no threshold policy is invented here.
