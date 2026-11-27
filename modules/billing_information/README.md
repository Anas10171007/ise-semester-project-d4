# Billing Information

**Status:** Slice 02 implemented (provider profile storage); verified-tariff dataset deferred to Slice 11.

## Responsibility (architecture.md §5, ADR-002, ADR-005)
Selected electricity provider information and verified tariff information; billing explanations.

## Slice 02 implemented
- `internal/` repository + `published-interface/`.
- `billing_provider_catalog` seeded with Pakistani residential provider NAMES for selection + "Other/Unlisted": IESCO, LESCO, K-Electric, MEPCO, FESCO, PESCO, HESCO, SEPCO, QESCO, TESCO. **Selection list != verified tariff/eligibility coverage; `coverage_verified`=0.**
- `billing_provider_profile`: single selected provider; OPTIONAL provider; provider not required for forecasting.
- **No verified tariff rules created; `tariff_verification_status` always `unverified` in Slice 02.**
- **EC-45:** changing the selected provider (incl. to Other/Unlisted or clearing) CLEARS prior provider-specific tariff verification status; old-provider rules never applied to new provider; re-saving same provider keeps; unknown provider rejected without changing state.
- **FR-07 saved provider reused across cycles (via application-workflows).**

## Boundary
- Billing explanations only when applicable provider tariff + eligibility information is **verified**; missing/outdated/unverified/unsupported disclosed; no universal coverage; no guaranteed bills/protected-status/recovery (BR-11, CON-08, CON-10).
- **Forecasting must not depend on tariff availability** (FR-08.3).
- No external tariff service/provider API; no smart-meter (ADR-005).
- Cross-module access only via `published-interface/interface.py`; `internal/` is private.

## Persistence
- One shared SQLite DB, logical ownership; module-prefixed tables `billing_*`.
- `initialize_schema(connection)` implemented (idempotent; seeds catalog).

## Open questions preserved
OQ-01, OQ-02, OQ-08, OQ-11, OQ-13 remain; no provider/tariff facts invented; verified tariff dataset Slice 11.
