# Final Project Report — ampCAP: Household Electricity Consumption Forecasting Application (Pakistan)

**Deliverable 4.** Document status honestly: `Final_Validated_PRD.md` **not yet human/team-final-validated**; **OQ-01–OQ-24 + G-01–G-12 remain open**; **OQ-25–OQ-36 TA additions decided (D-16–D-31)**; no accuracy/NFR claim beyond measured outputs; no invented facts. **`ADR-009` accepted/ratified.** Full suite `python -m pytest` → **365 passed, 1 warning** (third-party `httpx2`, not project code); see `docs/evidence/test-results.md` + `docs/evidence/pytest-output.txt`.

---

## 0. Implemented scope

**Functional requirements implemented (end-to-end, UI→workflows→published-interface→SQLite→tests):**
- **FR-01** manual billing entry + reading + cycle dates; **FR-01.1**; **FR-01.2** request missing; **FR-01.3** optional reference-only bill image (PNG/JPG/JPEG/WEBP ≤5MB, no OCR/extraction/auto-fill/image-based validation); **FR-01.4**; **FR-01.5**→FR-07. 
- **FR-02** appliances + what-if scenarios; **FR-02.1/2/3/4/5**; scenario-only; no appliance control; no savings guarantee; no normal contamination; OQ-22 provisional. 
- **FR-03** thresholds; **FR-03.1–3.5**; mandatory 200; 150/170/190 protected; custom CRUD; unrounded `>=`; armed/triggered; silent re-arm; no-rearm-on-invalid; one consolidated; dismissal; persistent 200; in-app only; no unverified claims. 
- **FR-04** confidence Low/Medium/High (default **Low**; correctness not claimed; OQ-04); actual vs projection; uncertainty; not guaranteed; not real-time. **FR-04.1–4.4**. 
- **FR-05** invalid reading handling; **FR-05.1/5.2**; nothing overwritten; no forecast update; **FR-05.3** lower-reading pending + Correct Typo + Confirm Meter Replacement; **FR-05.4** potentially outdated; nothing invented; OQ-14/16 working. 
- **FR-06** new cycle + meter baseline; **FR-06.1–4**; fresh baseline no carryover; archive history; BR-18 reset; separate meter replacement; no cross-meter. 
- **FR-07** household + provider reuse; **FR-07.1/2/3/4**; EC-44/45; no reading/billing carryover; provider verification clearing; no auth. 
- **FR-08** verified billing; **FR-08.1–5**; verified-only; disclosure; no universal; no guaranteed bill/protected-status/recovery/savings; no invented; no external tariff service; **forecasting independent**; OQ-01/02/08/13 open; **no fabricated verified tariffs shipped.** 
- **FR-11** valid reading + recalc; **FR-11.1–5**; mid-cycle; no invented; history preserved; invalid not counted. **FR-12** status + 200 relationship + confidence + outdated + not-real-time + estimate. **FR-13** change explanation; no forecast-vs-actual conflation; EC-26. **FR-14** guidance; FR-14.1–4. 
- **FR-16** read-only on-demand CSV (`D-20/21/22/27`; exact header; empty; all; no current; no mutation; not stored). 
- **FR-17** monthly target (`D-16/17/18`; Household-owned; `<200`; `>0`; ≤1 decimal; **`D-29`; `D-28` Recorded to Date; actual; no target-based alerts; no effect on mandatory-200/thresholds/warnings; persists; no history; `ASR-12`**). 
- **FR-18** printable monthly report (`D-23/24/25/26/27/30`; actual-vs-actual; `not available`; current forecast estimate + confidence + generated + to-date; print-ready `window.print`; no PDF; no storage; zero DB writes). 

**Cross-cutting:** no invented rules/facts; no OCR; no smart-meter; no appliance control; no scheduler; in-app-only; no external notifications; no auth/multi-user; no unverified tariff/protected-status/recovery/bill claims; nothing stores scenario in normal; no scenario contamination.

**UI Theme:** Meter Amber (Option B) dark slate theme; 64px app header; `ampCAP` wordmark + `Electricity Tracker` tag; single-row navigation with `More ▾` dropdown; app footer strip; card hover lift; button ripple; placeholder shimmer; warning pulse; page-entry fade-in; circular progress ring; empty-state spinner; 44px high-contrast inputs; `@media print` white-paper stylesheet; mobile-responsive (360px).

---

## 1. Problem Statement (CCP §1)

Residential household bill-payers in Pakistan often cannot see current-cycle electricity consumption or whether projected end-of-cycle usage will reach the **200-unit** threshold before the bill arrives. This yields late surprise and poor informed decisions. The product provides **manually entered readings**, a **transparent revisable end-of-cycle estimate**, **uncertainty (Low/Medium/High; default Low; not guaranteed)**, **mandatory 200 + configured in-app warnings**, **consumption guidance**, **separate what-if scenarios**, **verified-only billing**, **monthly target progress on actuals**, **CSV export**, and a **printable monthly report**, while **not presenting a forecast as measured fact**, **not inventing numbers**, and **not making unverified tariff/protected-status claims**. Not real-time monitoring; no OCR; no appliance control. **Complexity:** manual-data correctness, baseline/meter/cycle separation, insufficient/stale data, history preservation + atomicity, threshold lifecycle, scenario separation, verified-billing constraints, modular boundaries — **no invented domain rules; PRD open questions preserved.**

## 2. Complexity Drivers (CCP §2)

- **Domain complexity:** 10 bounded responsibilities; correct reading validation (BR-07a/b; lower-reading; replacement; no cross-meter); fresh baselines per cycle + meter replacement (BR-09/10/21); no carryover; 
- **Forecasting complexity:** minimum defensible inputs; no invented numbers; `unavailable`; observed rate; cycle-to-date; remaining days; confidence (OQ-04 open); outdated (OQ-16 working; no scheduler); **OQ-17 working; PRD open; not claimed accurate;** 
- **Threshold complexity:** unrounded `>=`; armed/triggered; re-arm; no-rearm-on-invalid; mandatory 200 + protected; one consolidated; dismissal + persistent; BR-18; no scenario contamination; 
- **Scenario complexity:** separate; no normal change; no appliance control; no guaranteed savings; **OQ-22 provisional; ratified Release-1 formula;** 
- **Integrity:** invalid inputs don't overwrite; **ADR-008 atomic** preserve-previous + replace-current; **no intermediate/failed;** read-only exports/reports zero mutation; 
- **Constraints:** verified-only billing + no invented facts + **OQ-01/02/08/13 open**; no external; no auth; no scheduler; no OCR; in-app-only; **PRD not validated; OQs open; nothing invented.** 

## 3. Engineering Trade-offs (CCP §3)

- **Modular Monolith** vs microservices/layered: boundaries + atomic SQLite, no distributed complexity (ADR-001). 
- **Single shared SQLite + logical ownership + raw `sqlite3`** vs per-module DB + ORM: simplicity + transactions + explicit ownership; no ORM (ADR-003; ADR-009 rejected alternatives); single-writer/scaling limit noted. 
- **Server-rendered Jinja2 + vanilla JS + semantic HTML/CSS** vs SPA framework: no build, no extra dep; less reactivity. 
- **FastAPI + uvicorn** vs Flask/Django/Node; typed; no domain in UI; no new tech. 
- **No `python-multipart`; stdlib `email`** multipart parsing for bill image (no new tech; reference-only; no image inspection). 
- **`scenario_threshold_comparison` in Threshold Management** (pure read-only) vs Forecasting (Slice-10 revision). 
- **No `Forecasting->Appliance`**; appliances passed explicitly (Slice-10 revision). 
- **Ratified scenario-only OQ-22 formula** provisional + no invented appliance. 
- **Verified-only billing mechanism** vs shipping fabricated tariffs (no invented; OQ-01/13 open). 
- **No scheduler; on-demand recalc + freshness.** 
- **`app_module_registry` `INSERT OR IGNORE`** read-only exports zero mutation. 
- honesty/no-invented + keep PRD open vs silently resolving. 

## 4. Alternatives Considered (CCP §4)

From `ADR-001`–`ADR-009` + PRD Appendix C + slice revisions: 
- Architecture: layered vs **modular monolith** vs microservices (rejected microservices; ADR-001). 
- Ten modules vs fewer; **app-workflows + delivery-boundary supporting** (not modules). 
- One shared DB + logical ownership vs per-module DB (rejected; ADR-003). 
- In-process published vs internal remote APIs/broker/direct internals (rejected; ADR-004). 
- **SQLite** vs PostgreSQL/MySQL server (rejected; ADR-009). raw `sqlite3` vs ORM (rejected ORM; ADR-009). 
- **Python/FastAPI** vs Node/Django/Flask (rejected; ADR-009). Jinja2 vs SPA (rejected; ADR-009). pytest vs unittest (rejected; ADR-009). no `python-multipart` (stdlib). 
- Forecast history: Forecasting+History vs all-in-one (ADR-008). 
- **scenario_threshold_comparison** Threshold vs Forecasting (revision). `Forecasting->Appliance` removed; explicit inputs (revision). 
- OQ-22 scenario formula alternatives → **ratified Release-1 provisional** + no invented. 
- Billing verified-only vs unverified claims / shipped invented (rejected; no fabricated; OQ-01/13 open). 
- `end_date <= start_date` rejected; `end>=start+1` (team). 
- `end_date` inclusive last day. 
- protected-status/recovery NOT claimed (OQ-08). 
- PRD Appendix C **proposal** not auto-accepted; ratified ADR-009 + human reviews; PRD not rewritten; OQs open. 
- `python-multipart` rejected; local attachment storage (no service). 

## 5. System Integration (CCP §5)

**Delivery Boundary** (`GET /`, `/settings`, `/cycles`, `/readings`, `/forecast`, `/thresholds`, `/appliances`, `/scenarios`, `/guidance`, `/billing`, `/target`, `/export/history.csv`, `/reports/monthly`, `POST...`, read-only `/attachments`, `/static`; `@media print`; `window.print`; `text/csv`+attachment) → **Application Workflows** (`initialize_application`, household/provider, cycle/baseline+`start_new_cycle` atomic BR-09/BR-18, reading+optional image, `recalculate_forecast` + ADR-008 + `recalculate_forecast_and_evaluate_thresholds`, `get_forecast_with_freshness`, threshold eval + CRUD, appliance + `create_scenario` + scenario-only threshold, guidance, billing, monthly target, **`export_history_csv`, `get_monthly_report`, `get_cycle_to_cycle_delta`**, `seed_demo` path) → **published-interface** only → **SQLite** (`app_*`, `household_*`, `billing_*`, `baseline_*`, `reading`, `reading_attachment`, `forecast_current`, `history_forecast`, `threshold_*`, `appliance`, `scenario*`, `billing_tariff`, `monthly_target`). 

**Dependencies preserved:** `Reading->Baseline` one-way (no reverse); `Scenario->Forecasting` + `Scenario->Threshold` + `Scenario->Appliance` (no reverse); no `Forecasting->Appliance`; no circular; no cross-module `internal`; no module-table access outside owner; no DB in delivery; no rules in workflows; **app-workflows ADR-008 atomic;** History↔Forecasting via app-workflows not direct; **no external; no scheduler.** 

**`scripts/seed_demo.py`.** `python scripts/seed_demo.py`. no raw SQL.

**One-click launchers:** `start.bat` (Windows) and `./start.sh` (Mac/Linux) at the repo root set `APP_DB_PATH` and start uvicorn on `http://127.0.0.1:8000`. Manual: `python -m uvicorn app:app --app-dir delivery-boundary` with `APP_DB_PATH` env var set.

## 6. Solution Evaluation metrics (CCP §6) — measured, not claimed

- **Tests:** `python -m pytest` → **365 passed, 1 warning** (third-party `httpx2`, not project code); functional + negative + **EP/BVA**; Slices 01–16; **architecture-conformance 15** (`test_boundaries` + `test_module_structure`); NFR; `docs/evidence/test-results.md`, `docs/evidence/pytest-output.txt`. **No claim beyond retained outputs.** 
- **NFR-01 (measured):** 20 reading-submission + forecast-recalc round-trips **total 0.3535s; max 0.0208s; min 0.0155s; 95% <5.0s True.** (env defined; local SQLite; not universal.) 
- **NFR-02:** automated timed first-time walkthrough `<2min` (**0.0526s**); **human 90% unaided NOT claimed; human test pending; G-10; conditions TBD.** 
- **NFR-03 (measured inspection):** all forecast states estimate + Low/Medium/High + actual-distinct + not-real-time; scenario separate; **label correctness not claimed (OQ-04).** 
- **NFR-04 (measured):** preservation across invalid + cycle reset + meter replacement; separate baselines; no cross-meter; history; read-only zero-mutation export/report. 
- **Architecture conformance:** zero cross-module internal; no Baseline→Reading; no DB/rules in delivery/app-workflows; no forbidden libs; no scheduler; no OCR; no external. 
- **HITL:** every slice human-reviewed; **Slice-10 REVISE→re-test→ACCEPT**; honest revisions logged; no unverified claims. 

## 7. Scalability & Feasibility (CCP §7)

Modular monolith evolvable; in-process published; single shared SQLite sufficient for a **single local household, no multi-user**; **no auth**; no external service; no scheduler; local attachments; on-demand export/report; in-app-only; works offline. **Single-writer + single-file scaling limits noted; horizontal scaling / multi-user / hosting / ORM-migration / production privacy / retention (OQ-10) / verified provider coverage (OQ-01/13) = future separate approved decisions, not claimed.** NFR targets accepted (PRD) but only measured results claimed. No Pakistani regulatory/provider facts asserted. 

## 8. Ethical / Societal Impact (CCP §8)

**Nothing invented; actuals vs estimates distinguished; uncertainty shown; no guaranteed accuracy/bill/savings/protected-status/recovery;** verified-only billing + disclosure; **OQ-01/02/08/13 open; no universal provider coverage;** no protected-status claim; no tariff invention; no real-time monitoring claim; no "live" wording; manual readings (no automatic meter reading); **no OCR/extraction;** no appliance control; no assuming planned usage followed; in-app-only warnings (no spam/SMS/email/push); **no auth added (deferred); no PII claims; local data; no external sending;** guidance non-prescriptive; honest `unavailable`/`not available`/`no recorded consumption yet`; target not tied to billing outcomes; **no unverified provider/regulatory facts; residential bill-payers; no harm; transparent limitations; human review + no silent OQ resolution; no test claimed unless run.** 

---

## Known limitations / open PRD items (not silently resolved)

- **PRD not human/team-final-validated; OQ-01–OQ-24 + G-01–G-12 remain open** (in PRD); **OQ-01/OQ-02/OQ-08/OQ-13** external evidence pending (no verified tariffs shipped); **OQ-04** label correctness not claimed; **OQ-16** outdated conditions working (default 7, PRD open); **OQ-22** appliance schema + what-if formula PRD-open (ratified Release-1 provisional working; no invented); **OQ-10** retention; **OQ-23** platform/access; **OQ-15** replacement effects on warnings/forecast partially; **G-10** human NFR-02 conditions; **OQ-12** attachments working values; etc. 
- no auth; single local household; no external; no scheduler; no OCR; no appliance control; no unverified claims; **no claim PRD re-validated; no test claimed beyond retained outputs.** 
- **NFR-02 human usability not executed; human test conditions TBD;** NFR measured outputs are automated, not human-user evidence. 

## Group contribution summary

See `docs/evidence/group-contribution-log.md`. Members `25I-3062`, `25I-3020`, `25I-3158`, `26I-7740`, `[Member Name]` placeholders; contributions to be human-verified; nothing invented. **Slice-10 revision loop** documented. 
