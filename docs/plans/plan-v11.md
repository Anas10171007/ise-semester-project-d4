# plan-v11.md — Snapshot after Slice 11

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 11 — Actionable Consumption Guidance & Verified Billing Information (`FR-08`, `FR-14`, `BR-11`, `EC-27`–`EC-35`, `EC-45`, `EC-46`, `G-06`, `G-08`)
**Date:** 2026-11-28
**Mode:** AFK execution of a single slice; human review required before Slice 12. Slice 01–10 accepted; ADR-009 ratified; Slice-10 revision accepted.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-008; ADR-009 accepted; ADR-005 no external. No new domain module; no new technology. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 11 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Guidance Management** (`modules/guidance_management/`) — `internal/guidance.py` + `published-interface/`. **STATELESS; owns NO DB tables; no persistence added; `initialize_schema` no-op.** (no Guidance persistence approved; architecture §7.)
- `generate_guidance(threshold_warning_triggered, appliances?, appliance_limitations?, ...)`. 
- **FR-14.1 actionable non-prescriptive guidance when threshold warning triggered (EC-46);** **FR-14.2 disclose insufficient;** **FR-14.3 no guaranteed savings/avoidance, no assuming planned followed, no appliance control;** FR-14.4 warning triggers FR-03. 
- **top energy-consuming ENTERED appliances** (ranked; not invented; incomplete not counted) OR **general conservation steps + prompt to enter current reading/appliances when insufficient (EC-30);** EC-27/28/29. 
- **no unverified billing claims; no real-time; no invented.** 
- **does NOT independently change forecast confidence/status, readings, forecasts, warning states; no DB writes.** app-workflows `get_consumption_guidance`. OQ-24 working per ratified ADR-009; PRD OQ-24 open. 

**Billing Information** — `billing_tariff` owned (+ slice-2 provider). 
- `billing_tariff(...verified, applicable, eligibility_verified, protected_status_verified, source_reference, verified_at, scope_caveat...)`. **local curated; no shipped invented verified provider tariff facts; no official applicable source; PRD OQ-01/OQ-02/OQ-08/OQ-13 remain open; nothing invented; no external tariff service.** 
- `add_verified_tariff` requires source + verified_at; `get_verified_tariffs` verified+applicable; `list_tariffs`. 
- **`get_billing_explanation`.** **FR-08.1/8.2/8.3/8.4/8.5 + BR-11:** explain billing ONLY if selected provider has **verified + applicable** tariff + eligibility; **disclose missing/unverified/outdated/unavailable + no universal coverage; no guaranteed bill amount; no guaranteed protected status; no recovery-period; no savings; no provider facts invented; no unverified protected-status/6-month recovery;** protected_status only if verified; `protected_status_claimed`; 
- **EC-45 provider change clears old-provider verification; re-check applicability; old provider not applied to new; history not rewritten; no reverse;** 
- **forecasting independent of tariffs (FR-08.3);** no external; app-workflows. 
- (checklist says verified IESCO/LESCO example + explicit verified dataset; **conflict: no official source + no invented facts + ratified ADR-009 OQ-01/02/08/13 open → mechanism + honest unverified + test-inserted provenance; flagged.**) 

**application-workflows/** — `get_consumption_guidance`, `get_billing_explanation`; no rules; no persistence; published-only. 

**delivery-boundary/** — `GET /guidance`, `GET /billing`; honesty; no domain rules; no DB. 

**SQLite** — `billing_tariff`; no `guidance` table; no invented. 

## Requirements / ADR coverage (Slice 11)

- **FR-08.1** verified applicable only; **FR-08.2** disclose missing/outdated/unverified/unavailable + no universal; **FR-08.3** forecasting independent; **FR-08.4** no guaranteed bill/protected/financial; **FR-08.5** no universal confirmed coverage. 
- **FR-14.1/14.2/14.3/14.4;** **BR-11; BR-05/06/16; CON-08/10/07/03.** 
- **EC-27/28/29/30; EC-31/32/33/34/35; EC-45; EC-46; G-06; G-08.** 
- **OQ-24** working ratified; **PRD OQ-24 + OQ-01/OQ-02/OQ-08/OQ-13 remain open; nothing invented.** 
- ADR-001/002/003/004/005(no external)/006/007/008/009. no auth; no scheduler; no OCR. no NFR claimed. no new module/tech. 

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **287 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). ... + 18 slice-11. Warning = third-party `StarletteDeprecationWarning` (httpx2).
  - **FR-14** triggered non-prescriptive; top entered appliances; no savings/avoidance/control/invented; **EC-30 zero appliances general + disclose + prompt + no invented;** incomplete disclosed; no state change; no persistence; 
  - **FR-08/BR-11** no provider no verified → disclose; unlisted/unverified disclose; **verified applicable (test-inserted provenance) shows source+verified_at+scope;** requires provenance; no guaranteed bill/protected/recovery/savings; no universal; **no shipped invented; OQ-01/02/08/13 not claimed;** protected only if verified; 
  - **EC-45** provider change clears old; old not applied to new; history not rewritten; no reverse; 
  - **forecasting independent; no contamination; no tables for Guidance;** UI; conformance PASS.
- Not run / not claimed: no NFR; no acceptance-test execution; no human usability test; no shipped verified provider tariff facts; nothing invented; PRD OQs open.

## Conflict / honesty flagged (not silently resolved)

- Checklist slice-11 says local verified residential slab/tariff dataset for explicitly verified providers (e.g. IESCO/LESCO) + mark unverified. **PRD OQ-01 official sources + OQ-13 provider coverage + OQ-02 update responsibility + OQ-08 protected-status rationale remain open; AGENTS no invent provider facts; ratified ADR-009 keeps OQ-01/02/08/13 open pending external evidence.** Implemented **mechanism + verification gating + disclosure + no shipped invented verified facts**; verified path tested with test-inserted provenance; providers otherwise unverified; no protected-status/recovery claims. Human/team + official source required. 

## Next checkmark (after human approval)

Slice 12 — Monthly Electricity Consumption Target & Actual Progress Tracker (`FR-17`, `ASR-12`, `D-16`–`D-19`, `D-28`, `D-29`, `AC-17`, `G-14`). **Not started.**
