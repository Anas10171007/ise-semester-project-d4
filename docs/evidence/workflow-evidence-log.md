# Workflow Evidence Log

Append-only log. One entry per completed slice. Records slice ID, requirements, HITL/AFK mode, tests run, pass/fail results, `plan-vXX.md` version, and honest limitations. No test is claimed unless actually executed with output retained.

---

## Slice 01 — Stage 2 Context Validation, Tech Stack Lock (ADR-009), Living Plan (plan-v01.md) & App Skeleton

- **Slice ID:** 01
- **Mode:** AFK (single slice executed without interactive clarification; human review required before Slice 02; human ratification requested for ADR-009 + provisional OQ ledger — none obtained in-session).
- **Requirements / ADRs:**
  - Checklist Slice 01 scope + quality gates; Master Operating Rules 1–6.
  - ADR-001 (Modular Monolith), ADR-002 (ten modules + boundaries), ADR-003 (one shared DB + logical ownership + transactions), ADR-004 (in-process published interfaces; no reverse Reading→Baseline; no internal remote API/broker), ADR-005 (no external services), ADR-006 (`application-workflows/`; no domain rules/data; not a module), ADR-007 (`delivery-boundary/`; no domain rules; no direct data; not a module), ADR-008 (atomic forecast-history handoff — structure only; implemented in Slice 07), **ADR-009** (this slice).
  - architecture.md structure conventions (D-14); `tests/architecture-conformance/` reserved.
  - PRD validation-status caveat (not human/team-validated); **OQ-01–OQ-24 remain Open**; **G-01–G-12 remain open**; Appendix C proposal status not requirements; TA FR-16–FR-18/OQ-25–OQ-36 not validated + not implemented.
  - Scope guards honored: no auth, no OCR, no smart-meter, no appliance control, no SMS/email/push, no scheduler, no external service, no unverified tariff/protected-status/bill claims, no domain rules in workflows/UI, no domain tables invented, no open question silently resolved.
- **Plan snapshot:** `docs/plans/plan-v01.md` (v01).
- **Tests run (actual):**
  - `python -m pytest -v` → **21 passed, 1 warning in ~2.4s** (Python 3.14.0, pytest 9.2.0). 8 architecture-conformance + 13 slice-01. Warning = third-party `StarletteDeprecationWarning` (`httpx2`), not project code. **PASS.**
    - Functional: GET / HTTP 200 + HTML; SQLite schema initialized (`app_schema_migrations` v1, `app_module_registry` 10 rows); all 10 modules rendered; idempotent re-init + repeat request; static CSS; `/nope` 404. 
    - Negative: unknown module `KeyError`; no domain tables; repeated init no crash; missing parent dirs created.
    - EP/BVA: exactly 10 modules (not 9/11); supporting areas excluded; version=1; no duplicate names; `module_count==10`.
    - Architecture (Gate 3): required structure per module; no cross-module `internal` imports; no Baseline→Reading; no sqlite/SQL/`modules.` in delivery-boundary; app-workflows infra-only + no `.internal`; no forbidden libs (OCR/scheduler/email/SMS/smart-meter); ADR-009 + ≥2 rejected alternatives + trade-offs + OQ-01..OQ-24 + honesty markers.
  - Real uvicorn boot (subprocess + httpx, clean SQLite path): `SERVER_READY True`; `GET_ROOT_STATUS 200`; `CONTENT_TYPE text/html; charset=utf-8`; `DB_FILE_EXISTS True`; `ALL_10_MODULES_RENDERED True`; `MODULE_COUNT_10_RENDERED True`; `SCHEMA_TABLES_RENDERED True`; `UNKNOWN_ROUTE_404 True`; `SECOND_REQUEST_STATUS 200`; `REGISTRY_ROWS 10`; `SCHEMA_VERSION 1`; `TABLES [app_module_registry, app_schema_migrations]`; uvicorn clean startup logs. **PASS.**
- **Not run / not claimed:** no domain tests (no domain logic in Slice 01); no NFR-01–NFR-04 measurement; no acceptance-test execution; Slice 15 full architecture suite not built; no production/hosting; nothing claimed tested beyond listed outputs.
- **Conflicts raised (not silently resolved):**
  1. Checklist Slice 01 says "resolve OQ-01–OQ-24 using Appendix C" + "lock stack in ADR-009"; **AGENTS.md/PRD say OQs remain Open, Appendix C is proposal-only, obtain explicit human/team approval for introducing technology + resolving OQs; never silently resolve.** Resolution: recorded provisional working decisions (not normative, not validated, PRD unchanged) + **pending ratification**; Slice 01 implements no OQ-dependent behavior. See ADR-009 §4/§7.
  2. `AGENTS.md` says no technology approved; checklist Slice 01 mandates Python 3.11+/FastAPI/SQLite/Jinja2/pytest in ADR-009. Resolution: recorded as **proposed + adopted only to satisfy Slice 01 scaffolding gate; human/team approval requested.**
- **Conclusion:** Slice 01 scaffold complete; ready for human review. **Stop. Do not start Slice 02 without approval.**
