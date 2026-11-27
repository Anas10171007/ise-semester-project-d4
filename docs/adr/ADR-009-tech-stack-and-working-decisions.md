# ADR-009: Tech Stack Lock & Working Decisions

- **Status:** **Accepted.** Ratified by human team review after Slice 01 (human review decision 2026-11-27). Originally created as a Slice 01 proposal; now approved **for implementation**. Technical stack choices in §2 are approved; **no** production hosting/scaling, ORM, provider-tariff facts, or acceptance-test result is implied.
- **Decision authority:** Human/team ratification recorded 2026-11-27 (Slice 01 review); originally proposed under `IMPLEMENTATION_CHECKLIST.md` Slice 01 instruction.
- **Supersedes / amends:** Does **not** change ADR-001–ADR-008. Adds the previously deferred technology selection (`architecture.md` §9; `AGENTS.md` requires documenting need + alternatives + trade-offs + **explicit human/team approval** — **approval is now granted** for §2; **no** other technology is added).
- **Scope:** Tech-stack lock + working-decision ledger for implementation; honesty constraints in §4 unchanged.

## 1. Context

`architecture.md` approves a Modular Monolith (ADR-001) with ten domain modules (ADR-002), in-process published-interface communication (ADR-004), one shared DB with logical module ownership (ADR-003), no external services (ADR-005), separate `application-workflows/` + `delivery-boundary/` (ADR-006, ADR-007), atomic forecast-history handoff (ADR-008), **no approved language/framework/database/ORM** (architecture.md §9; ADR-001 consequence; PRD non-goal "Specify an unconfirmed technology stack"), no authentication, no scheduler, no OCR, no external notifications.

Slice 01 requires a **zero-friction local stack** that runs offline, needs no external service, and can run automated tests, while preserving every architectural boundary. The checklist mandates documenting open-question working decisions here.

## 2. Decision — locked tech stack

| Area | Choice | Need | Why this choice |
|---|---|---|---|
| Language | **Python 3.11+** (developed/tested on **Python 3.14.0**; nothing 3.11+-incompatible used) | Single local runtime; stdlib `sqlite3`; matches quality-gate "Python 3.11+" | No build step; strong stdlib; easy testing |
| Web framework | **FastAPI** (starlette/uvicorn) | `delivery-boundary/` HTTP + templating; run via **`uvicorn`** | Small, typed, well-known; no external service; plain in-process calls to workflows |
| ASGI server | **uvicorn** (local dev) | App boots cleanly; `GET /` HTTP 200 | FastAPI's standard local server; no hosting platform selected |
| Persistence | **SQLite** via stdlib **`sqlite3`**; **one shared DB** file `data/app.db`; **logical module ownership**; **module-prefixed tables**; **ACID transactions** | ADR-003; zero-config local file; needed for atomic ADR-008 handoff (Slice 07) | Single-file, no server, transactional; ownership stays logical, not physical |
| ORM | **None** — raw `sqlite3` inside each module's `internal/` | Keep boundaries explicit; no unapproved ORM | Avoids ORM magic crossing module ownership; simplest for a modular monolith |
| Presentation | **Jinja2 + semantic HTML + plain CSS + vanilla JS** (no SPA framework, no build step) in `delivery-boundary/` | Server-rendered views; no domain logic in UI | Simplest; no extra toolchain; accessible semantic HTML |
| Verification | **pytest** (+ FastAPI `TestClient`/httpx for route tests) | Functional + negative + EP/BVA + architecture-conformance tests | Standard; offline; no external test service |
| Packaging | `requirements.txt` (pinned), no other runtime services | Reproducible local setup | — |

**Module-prefixed tables (proposed convention, not an approved schema):** domain tables are named `<module_prefix>_<entity>` (e.g. `household_`, `reading_`, `baseline_`, `forecast_`, `threshold_`, `appliance_`, `scenario_`, `billing_`, `history_`); Guidance Management owns no tables (architecture.md §7). Slice 01 creates **no domain tables**, only infrastructure tables `app_schema_migrations` and `app_module_registry`. Exact schemas are deferred to the slices that own each domain (and depend on open OQs). Slice 01 invents no product rules or schema.

**Strict scope preserved:** no external service; no message broker/event bus; no internal remote API; no authentication/authorization; no accounts; no multi-user/multi-household; no OCR; no smart-meter; no appliance control; no SMS/email/push; no scheduler/background recalculation; no unverified tariff/protected-status/bill claims; no CI/CD tool; no attachment-storage service; no external tariff service. No new domain module.

## 3. Rejected alternatives and trade-offs (≥2 required)

1. **Rejected: Node.js/Express + React/Vue SPA.** A JS-only stack would need a separate frontend build + package ecosystem and still a backend; it adds toolchain complexity for no Slice-01 benefit. Trade-off accepted with Python + server-rendered Jinja2: less client-side reactivity, which is acceptable for a simple single-user form app; revisit only with a separate approved decision.
2. **Rejected: Django (full-stack) / Flask.** Django bundles ORM/admin/auth/templating that overlap with explicit module boundaries and would push domain rules toward a framework-owned layer; Flask is simpler but less typed and would still need manual wiring. Trade-off accepted with FastAPI: typed request/response + plain calls to `application-workflows/`, keeping domain rules in `internal/`.
3. **Rejected: ORM (SQLAlchemy / Django ORM / peewee).** An ORM would blur which module owns which tables and make accidental cross-module data access easier. Trade-off accepted with raw `sqlite3` + explicit per-module `internal/` repositories and a single transaction scope for atomic outcomes; more hand-written SQL, clearer ownership.
4. **Rejected: PostgreSQL / MySQL server + separate-DB-per-module.** Requires running a DB server, violates zero-friction local, and per-module DBs would break the approved **one shared DB + logical ownership** (ADR-003) and atomic cross-module transactions. Trade-off accepted with single-file SQLite; no concurrent multi-user scaling (out of scope; no auth/multi-household; production scaling would be a separate approved decision).
5. **Rejected: microservices / internal remote APIs / message broker.** Contradicts ADR-001/ADR-004 and adds distributed complexity without a documented need. Trade-off accepted with in-process calls in a modular monolith.

**Trade-offs summary:** SQLite = simple + transactional but single-writer, not for horizontal scaling (deferred); server-rendered Jinja2 = simple but less interactive UI (fine for scaffold); raw `sqlite3` = explicit but more manual SQL; FastAPI adds pydantic/starlette/uvicorn deps (pinned); **Python 3.11+** minimum chosen for safety while **tested on 3.14** — no 3.12+-only syntax used. No approval is implied for production deployment, hosting, or scale.

## 4. Working-decision ledger for PRD open questions OQ-01–OQ-24 (ratified for implementation; honesty constraints preserved)

**Read carefully — honesty requirement.** `Final_Validated_PRD.md` states **all OQ-01–OQ-24 remain Open** and **not human/team-final-validated**; Appendix C is **"proposal status"**, and **"Do not turn proposals in PRD Appendix C into requirements."** `AGENTS.md` says obtain explicit human approval before resolving any product OQ and never silently resolve open questions. `IMPLEMENTATION_CHECKLIST.md` Slice 01 instructs recording concrete working decisions here.

**Ratification status (2026-11-27).** `ADR-009`, including this working-decision ledger **as recorded**, is **accepted for implementation** by explicit human/team approval after Slice 01. This ratification adopts the *working decisions* below; it does **not** rewrite `Final_Validated_PRD.md`, does **not** mark PRD OQ rows resolved in the PRD document, does **not** create normative PRD requirements beyond what each slice plus ratified decision states, does **not** supply external evidence, and does **not** claim any acceptance test passed. The source PRD **remains not human/team-final-validated** in its own text. Entries explicitly marked **"Keep open — external evidence required"** (OQ-01/OQ-02/OQ-08/OQ-13) **remain open** pending official sources; Appendix C §C.5 acceptance-gate ordering is recorded and **not** waived; no open question is silently resolved; **external facts cannot be resolved here**; anything not covered here asks the human team.

### C.1 Core forecast behavior

| OQ | Provisional working decision (from PRD Appendix C unless noted) | Status / remaining blocker |
|---|---|---|
| **OQ-17** | Use explicit cycle `start_date`/`end_date`, meter identity/baseline, dated valid readings; observed daily rate = Δcumulative reading / elapsed days on the same meter + cycle; `end_of_cycle_forecast = cycle_to_date + rate × remaining_days`; no rate across meter replacement/cycle boundary; prefer current-cycle readings; labeled low-confidence prior-cycle-rate fallback if nothing current; **no invented numeric rate/total — request missing reading/baseline**; two dated readings or valid opening baseline + one subsequent reading can start a basic forecast. Checklist Slice 07 references this working rule. | **Open.** Appendix C "remaining blocker": exact fallback if no usable rate exists needs a human product decision; numeric output provisional (G-01, G-03, G-07; OQ-17; slice-09+ not started). |
| **OQ-04** | Vocabulary stays **Low/Medium/High**; **first-release default = Low**; no Medium/High until objective input/freshness criteria are defined + verified; no statistical-calibration claim without back-testing; **Low confidence never suppresses the mandatory 200-unit warning**. Checklist Slice 07 references this. | **Open.** No classification formula in PRD; cannot verify label correctness (G-02). |
| **OQ-05** | **Defer any numeric accuracy guarantee**; record forecasts + later observed totals for retrospective evaluation; claim no accuracy until evaluation set + metric + target are approved. | **Open.** No accuracy claim (G-01). |
| **OQ-03** | Require cycle `start_date` + `end_date` + each reading's date + value; **end date = last day of cycle**; compute remaining days consistently from current local date + documented boundaries; **reject impossible date orderings** (`end_date <= start_date`) and request correction; no irregular cycles beyond explicit start/end in first release. Checklist Slice 03 references this. | **Open.** Exact fields/boundaries + partial/irregular cycles not human-validated. |

### C.2 Reading validity, cycle changes, stale data

| OQ | Provisional working decision | Status / remaining blocker |
|---|---|---|
| **OQ-14** | Reject missing/non-numeric, negative, invalid-date, out-of-cycle readings where a current-cycle reading is required; on same meter+cycle, a reading lower than previous accepted is a **potential inconsistency**: don't overwrite, don't silently calculate; ask user to correct or confirm meter replacement; no repeated verification loops. Checklist Slice 04/06 reference this. | **Open.** Full validity ruleset not human-validated (G-09). |
| **OQ-15** | Explicit **meter-replaced** confirmation path; require replacement date + first reading on new meter; retain old meter history; create separate baseline; **never subtract old meter's last reading from new meter's**; recalc using only new meter's usable readings + remaining days; re-evaluate current-cycle warnings, preserve thresholds; request missing replacement date/baseline before any numeric post-replacement projection. Checklist Slice 06 references this. | **Open.** Replacement-confirmation fields + effect on warnings/forecast not human-validated (G-11; OQ-15). |
| **OQ-16** | No invented fixed number official; mark **Potentially Outdated** when an expected reading is missed or no update at next entered/expected checkpoint; if no schedule exists, show latest-reading date + disclose freshness cannot be assessed; keep last forecast visible; lower confidence conservatively; never present projection as actual; no real-time monitoring. Checklist Slice 08 uses a **default 7-day** reading-cadence working value where the user hasn't set one. | **Open.** Exact missed-reading interval + confidence change not human-validated; checklist default not a PRD rule. |
| **OQ-10** | Preserve prior readings + forecasts across cycle/meter changes for continued reference; **do not claim indefinite retention**; retention period + deletion/access policy **must be defined** before claiming; defer export/deletion UX if necessary. (TA FR-16/FR-18 read-only export/report are separate, on-demand, non-stored, read-only per D-20–D-27 — not a retention decision.) | **Open.** Retention/deletion/export policy not decided. |

### C.3 Thresholds & warning behavior

| OQ | Provisional working decision | Status / remaining blocker |
|---|---|---|
| **OQ-18** | Compare **unrounded** numeric projected total against threshold; round only for display; show projected, threshold, below/at/above; any "units remaining" = threshold − projected, negative allowed, basis labeled; always evaluate mandatory 200 on unrounded projection; **`>=` semantics** (BR-02). | **Open.** Final display wording not human-validated. |
| **OQ-19** | Keep defaults **150/170/190**; allow custom thresholds; **no removal of defaults in Release 1** (checklist Slice 09); on edit, re-evaluate immediately, warn once if already met, no duplicate alerts; unrelated thresholds unaffected. | **Open.** Baseline PRD keeps removal open (OQ-19); proposal not validated. |
| **OQ-20** | Mandatory 200 **cannot be permanently dismissed** while forecast ≥ 200; user may close detailed message for current view but a **persistent in-app indicator** remains + re-shown on meaningful update/reopen; Low confidence does not suppress. | **Open.** Dismissal semantics not human-validated (OQ-20; AC-X2.8). |
| **OQ-06** | Accept **positive numeric** custom thresholds at documented precision; reject blank/non-numeric/zero/negative/duplicate; consistent display precision; compare unrounded; exact max/min bounds TBD after team confirmation. | **Open.** Range/precision not human-validated. |
| **OQ-21** | **Defer independent what-if alerts**; show clearly labeled scenario result only; never change normal forecast status/warnings/persistent indicators from a hypothetical scenario (BR-16). | **Open.** Scenario-alert behavior undecided (G-12). |
| **OQ-07** | **Out of scope / defer** any "date of reaching 200" projection. | Open + not committed; defer. |
| **OQ-09** | **Out of scope / defer** shared-flat bill splitting. | Open + non-goal; defer. |

### C.4 Data fields, privacy, guidance, external facts

| OQ | Provisional working decision | Status / remaining blocker |
|---|---|---|
| **OQ-22** | Keep required data minimal: optional household label; optional provider id/name; cycle start/end; dated reading values; meter identity/change confirmation; appliance user-name + optional usage/power/duration only where needed for what-if + optional planned limits; provider + appliances not mandatory for basic meter-based forecast. Final field schema needs product validation. | **Open.** Field sets not human-validated. |
| **OQ-23** | No account/login; no auth (deferred, D-13); no browser/language commitment; restrict saved household data to the local household user unless shared access is explicitly designed; specify privacy/retention before persisting attachments; flag instructor/team confirmation rather than inventing compliance. | **Open.** Platform/access/language not decided. |
| **OQ-24** | Concise, **non-prescriptive** guidance alongside a relevant warning when enough info; may suggest checking high-use appliances, reducing discretionary use, submitting a current reading; no remote control; no guaranteed savings; disclose insufficient info; keep what-if separate. | **Open.** Guidance content/sufficiency not human-validated (G-06). |
| **OQ-11** | Provider editable reusable profile; on change apply new provider to future explanations; don't rewrite history or claim old tariff was valid; mid-cycle change → clear effective-date choice or defer provider-specific explanations; core forecasting continues. Checklist Slice 02 references clearing old-provider verification. | **Open.** Provider-change handling not human-validated. |
| **OQ-12** | Bill images optional reference only; **no OCR/extraction/validation/auto-population**; if storage/privacy limits can't be specified, defer image upload without blocking manual entry + forecasting. Checklist Slice 05 references PNG/JPG/JPEG/WEBP, max 5 MB working values. | **Open.** Attachment limits/storage/retention not human-validated (OQ-12). |
| **OQ-01** | **Keep open.** No invented official sources; no provider/tariff/protected-status facts; billing explanations only with verified applicable info; forecasting independent of tariffs. | **Open — external evidence required** (official sources). |
| **OQ-02** | **Keep open.** No update responsibility/frequency invented; no maintenance-process claim. | **Open — external evidence required.** |
| **OQ-08** | **Keep open.** 200-unit level retained as agreed monitoring target; **no protected-status / six-month recovery / official-tariff claims** without verified evidence; no invented rationale. | **Open — external evidence required.** |
| **OQ-13** | **Keep open.** No universal/confirmed provider coverage; disclose provider-information coverage limits; no claim all Pakistani providers supported. | **Open — external evidence required.** |

### Acceptance-gate ordering (PRD Appendix C §C.5, recorded, not waived)
Validate OQ-03/OQ-14/OQ-17/OQ-18 before implementing/verifying core numeric forecasts; validate OQ-04/OQ-16 before claiming confidence correctness or deterministic stale-data; validate OQ-15/OQ-22 before finalizing meter-change + storage; validate OQ-19/OQ-20 before finalizing threshold editing + mandatory-warning; obtain source evidence for OQ-01/OQ-02/OQ-08/OQ-13 before any provider/tariff/protected-status claim; execute + record acceptance tests incl. EC-41–EC-48; **do not mark any gap closed based solely on this appendix.** OQ-25–OQ-36 TA additions are separate (PRD §12.12–§12.15, D-16–D-31) and not affected by this ledger; no baseline PRD OQ is resolved here.

## 5. Requirements / ADR coverage

- ADR-001 modular monolith; ADR-002 ten modules + boundaries; ADR-003 one shared SQLite DB + logical ownership + transactions; ADR-004 in-process published interfaces; ADR-005 no external services; ADR-006 `application-workflows/`; ADR-007 `delivery-boundary/`; ADR-008 atomic forecast-history handoff (Slice 07); **ADR-009** this document.
- PRD: structure conventions (D-14), PRD validation-status caveat, Appendix C (proposal status), OQ-01–OQ-24 (remain Open), no invented rules/facts. Slice 01 only.

## 6. Consequences

- Python/FastAPI/SQLite/Jinja2/pytest are the **accepted** local stack (ratified 2026-11-27; §8); **no** hosting/CI/CD/ORM/external service is added; **no** domain schema is fixed; raw `sqlite3`; one shared DB; module-prefixed tables; boundaries enforced by convention + Slice 15 architecture-conformance tests.
- Working decisions are recorded; source PRD unchanged; **PRD OQs remain Open in the PRD**; ratified for implementation per §8; no test/production-accuracy claim is made.

## 7. Human/team questions raised (not silently resolved)
1. **DONE 2026-11-27:** tech-stack lock ratified (Python 3.11+, FastAPI, SQLite, raw sqlite3/no ORM, Jinja2+vanilla JS, pytest, uvicorn); `AGENTS.md` explicit approval granted; see §8.
2. Accept or reject each Appendix C proposal (Appendix C §C.5 order); specifically OQ-17 fallback when no defensible rate exists, OQ-04 confidence rule, OQ-16 outdated interval, OQ-19/OQ-20 threshold behavior, OQ-22 field schema, OQ-10 retention.
3. Supply external evidence for OQ-01/OQ-02/OQ-08/OQ-13 before any tariff/protected-status/provider-coverage claim.
4. Confirm any checklist working defaults referenced (e.g. Slice 05 attachment limits, Slice 08 7-day cadence, Slice 09 thresholds) are acceptable — these are checklist items, not PRD-approved rules.

## 8. Human ratification record

- **Date:** 2026-11-27
- **Decision:** Slice 01 human review = ACCEPTED; team formally ratifies **ADR-009**, namely the locked stack in §2 (Python 3.11+ / FastAPI / SQLite / Jinja2 / pytest / uvicorn / no ORM / raw sqlite3; no new technology) and the Appendix C working-decision ledger for **OQ-01–OQ-24** in §4 **as recorded**, **for implementation**.
- **Recorded in evidence:** see `docs/evidence/workflow-evidence-log.md` (Slice 01 ratification entry).
- **Not implied:** no rewrite of `Final_Validated_PRD.md`; PRD source remains not human/team-final-validated; PRD OQ register not edited; external-evidence items (OQ-01/OQ-02/OQ-08/OQ-13) remain open; Appendix C §C.5 not waived; no acceptance test claimed; no production hosting/scaling.
