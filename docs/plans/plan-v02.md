# plan-v02.md — Snapshot after Slice 02

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 02 — Household Profile Setup, Reuse Across Cycles & Provider Management (`FR-07`, `EC-44`, `EC-45`)
**Date:** 2026-11-27
**Mode:** AFK execution of a single slice; human review required before Slice 03. Slice 01 accepted + **ADR-009 ratified** (2026-11-27).
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-009 accepted stack. No new domain module; no new technology (stdlib `urllib.parse` used; no `python-multipart` added). PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 02 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Household Management** (`modules/household_management/`)
- `internal/repository.py` + `published-interface/interface.py`; owns `household_profile`.
- single local household (no auth/multi-user/multi-household; D-13); **optional** `household_label`; **blank label allowed, never blocks** (FR-07.1).
- stores **no** meter readings, billing dates, baselines, forecasts, tariffs, provider, or monthly target; nothing carried over (FR-07.3); target D-16 deferred to Slice 12.
- `initialize_schema` implemented (idempotent); `get_profile`, `set_household_label`, `get_household_label`, `status`.

**Billing Information** (`modules/billing_information/`)
- `internal/repository.py` + `published-interface/interface.py`; owns `billing_provider_catalog` + `billing_provider_profile`.
- provider-name catalog for selection + "Other/Unlisted": IESCO, LESCO, K-Electric, MEPCO, FESCO, PESCO, HESCO, SEPCO, QESCO, TESCO; **selection-only; `coverage_verified`=0; NOT a tariff/eligibility claim** (BR-11, CON-10, OQ-13).
- **optional** provider; not required for forecasting; provider persisted + reusable; `list_provider_catalog`, `get_selected_provider`, `get_provider_verification`, `set_selected_provider`, `clear_provider_verification`, `status`.
- **no verified tariff rules created; `tariff_verification_status` always `unverified`** in Slice 02 (verified dataset Slice 11); no protected-status/recovery/bill/universal-coverage claims; forecasting independent of tariffs (FR-08.3).
- **EC-45:** changing selected provider (different provider / Other-Unlisted / clear) **clears** `tariff_verification_status`→`unverified`, `tariff_source_reference`, `tariff_verified_at`, `tariff_scope_note`; old-provider rules never applied to new provider; re-saving same provider keeps; unknown provider rejected w/o state change; (also re-checked later in Slice 11 per BR-11).
- `initialize_schema` implemented (idempotent; seeds catalog).

**application-workflows/** (no domain rules/data; published interfaces only)
- `get_household_settings`, `save_household_settings` (one transaction; rolls back atomically on unknown provider), `update_household_label`, `update_selected_provider`, `get_new_cycle_prefill` (FR-07.2 + FR-07.3 prefill: only saved label+provider; readings + billing dates NOT carried over; no reading data read).
- coordinates Household + Billing via published interfaces; no cross-module internal/DB access; infra `app_*` tables untouched here.

**delivery-boundary/** (no domain rules; no direct DB; no SQL; uses workflows)
- `GET /settings` Household & Provider Settings (semantic HTML + plain CSS; saved values pre-populated; provider `<select>` incl. Other/Unlisted; honesty notices; no tariff claims).
- `POST /settings` (stdlib urlencoded parsing; no extra dependency; PRG 303 → `/settings`; blank label + blank provider allowed; unknown provider rejected upstream; no domain logic).
- dashboard `GET /` updated; link to `/settings`; no domain rules added.

**SQLite persistence (module-prefixed, one shared DB, ACID)**
- `household_profile` (household_management); `billing_provider_catalog`, `billing_provider_profile` (billing_information); plus infra `app_*`.
- `household_profile` `PRAGMA table_info` verified no reading/billing/target/provider columns; Billing profile verified no `household_label`.

## Requirements / ADR coverage (Slice 02)

- **FR-07.1** saved common details reused + editable; household label + provider persist.
- **FR-07.2** pre-populate saved common details for new cycle (`get_new_cycle_prefill` + pre-populated form).
- **FR-07.3** meter readings + billing dates never carried over; fresh entry each cycle; nothing reading-related stored.
- **FR-07.4** appliance info unchanged/untouched (Slice 10); not claimed.
- **EC-44** edit saved household/provider details persist for subsequent reuse; reading + billing dates still required per cycle.
- **EC-45** provider change clears old-provider verification (`tariff_*` reset); no old-provider rules applied; core forecasting unaffected; no rewrite of history.
- BR-11/CON-08 no unverified tariffs; CON-10 no universal coverage; FR-08.3 forecasting independent; no bill/protected/recovery/savings claims.
- ADR-001/002/003/004/006/007/009; ADR-005 no external service; no auth (D-13); no scheduler; no OCR; no appliance control; in-app-only.
- No FR-03/06/07.4/08/17 etc. claimed beyond scope; no NFR claimed.

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **44 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 architecture-conformance + 13 slice-01 + 23 slice-02. Warning = third-party `StarletteDeprecationWarning` (httpx2), not project code.
  - Functional: create/edit/persist label+provider; reload persist; edit persist (EC-44); pre-populate new-cycle prefill; UI GET/POST + reload; provider list incl. required names + Other/Unlisted; optional provider; blank label.
  - Negative: blank label works; unknown provider rejected unchanged; combined-save unknown provider **rolls back label**; EC-45 clears verification (A→B, →Other-Unlisted, clear); no verified tariff created; re-save same provider keeps; ownership isolation (no provider in household; no label in billing); no monthly target; no reading/billing columns.
  - EP/BVA: blank/None label; provider None vs listed vs other_unlisted vs unknown; same vs changed provider; verified→unverified transition; exactly required provider set; `profile_id=1`.
  - Architecture: conformance still green incl. no cross-module internal; no Baseline→Reading; no DB/SQL in delivery; app-workflows infra-only; no forbidden libs; ADR-009.
- Real uvicorn boot (subprocess + httpx + sqlite3, clean DB): `SERVER_READY=True`, `GET_SETTINGS_200=True`, `POST_SETTINGS_303=True`, `LABEL_PERSISTED=True`, `PROVIDER_PERSISTED=True`, `UNVERIFIED_SHOWN=True`, `FR073_NOTE=True`, `PROVIDER_CHANGED=True`, `ROOT_200=True`, `TABLES=[app_module_registry,app_schema_migrations,billing_provider_catalog,billing_provider_profile,household_profile]`, `CATALOG_ROWS=11`, `HOUSEHOLD_LABEL=Home`, `SELECTED_PROVIDER=('mepco','unverified')`; clean uvicorn logs. PASS.
- Not run / not claimed: no domain forecasting/threshold/reading tests; no NFR measurement; no acceptance-test execution; nothing claimed beyond outputs shown.

## Assumptions / provisional

- Single local household `household_id='default'` (no auth/multi-household; D-13).
- provider ids = normalized slugs of names; "Other/Unlisted" id `other_unlisted`; provider list = required set; optional.
- `tariff_*` fields reserved; always `unverified` in Slice 02; no verified dataset; Slice 11.
- no monthly target (Slice 12); no readings/cycles (Slice 03/04); no appliances (Slice 10); no scenarios/thresholds (Slice 09/10).
- ADR-009 ratified; PRD unchanged; OQ-11/OQ-13/OQ-22 + others remain.

## Next checkmark (after human approval)

Slice 03 — Billing-Cycle & Meter Baseline Configuration and New-Cycle Reset (`FR-01.1`, `FR-06.1`, `FR-06.3`, `FR-06.4`, `BR-09`, `BR-18`, `EC-02`, `EC-12`, `EC-36`). **Not started.**
