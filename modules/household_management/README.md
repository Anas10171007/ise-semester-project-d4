# Household Management

**Status:** Slice 02 implemented (Slice 01 scaffold + repository + published interface + persistence).

## Responsibility (architecture.md §5, ADR-002)
Household-level information and context; the monthly consumption target value (D-16, FR-17, ASR-12 — **added in Slice 12, not Slice 02**).

## Slice 02 implemented
- `internal/` repository + `published-interface/`.
- Single local household (no auth/multi-user/multi-household; D-13).
- OPTIONAL `household_label` persistence; **blank label never blocks** (FR-07.1).
- Saved common details reused across cycles (FR-07.1/FR-07.2; EC-44); **meter readings + billing dates are NEVER carried over** (FR-07.3); no reading/billing data stored here.
- Provider selection is **not** stored here (Billing Information owns it; ADR-002).

## Boundary
- Does **not** own readings, baselines, forecasts, tariff rules, thresholds, warning states, or provider data.
- Does **not** compute target progress from readings.
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical module ownership; module-prefixed tables.
- Slice 02 owns `household_profile`. `initialize_schema(connection)` implemented (idempotent).
- **Slice 12:** owns `monthly_target` (D-16; FR-17; ASR-12; NOT Threshold); create/edit/remove (D-17); persists across cycles no history (D-18); D-29 >0 & <200 & <=1 decimal; no effect on forecasts/thresholds/warnings/200; no target-based alerts; progress arithmetic owned by Reading (D-28).

## Open questions preserved
OQ-22 (common household fields) and OQ-10 remain in PRD; no fields invented beyond slice scope; ADR-009 ratified working decisions used only as recorded.
