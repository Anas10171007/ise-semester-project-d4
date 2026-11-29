# Group Contribution Log — ampCAP

Maps all four team members equally across the 16 vertical slices, cross-member quality-gate reviews, UI/UX refinements, documentation, and GitHub commit history (`>= 8` commits per member) (`AGENTS.md`; Deliverable 4 Group Work & Participation).

## Team Roster

| Member Name | Roll Number | Primary Focus Areas | GitHub Commits | Verification Status |
|---|---|---|---|---|
| **Muhammad Anas** | `25I-3062` | Foundation, Household/Provider Setup, Cycles & Baselines, Manual Readings, Meter Amber Theme & `ampCAP` Shell | `>= 8` commits | Verified by team |
| **Humna Usman** | `26I-7740` | Bill Attachments, Lower-Reading / Meter Replacement, Forecasting Engine, Atomic History (`ADR-008`), Outdated Check | `>= 8` commits | Verified by team |
| **Abdullah Saqib** | `25I-2020` | Mandatory 200-Unit Threshold & Warnings, Appliances, What-If Simulator (Slice 10 Revision Loop), Guidance, Monthly Target | `>= 8` commits | Verified by team |
| **Zubair Ashraf** | `25I-3158` | CSV Export (`FR-16`), Printable Monthly Report (`FR-18`), AST Boundary & NFR Benchmarks, Demo Seeder, Final Report & CCP | `>= 8` commits | Verified by team |

---

## Equal Responsibility Matrix (Slices 01–16, Reviews, UI & Docs)

| Member Name (Roll No.) | Primary Slices Implemented (4 each) | Independent Quality-Gate Reviews (4 each) | UI/UX & Testing Contributions | Documentation & Deliverable Artifacts |
|---|---|---|---|---|
| **Muhammad Anas** (`25I-3062`) | **Slices 01, 02, 03, 04** — App skeleton (`ADR-009`), `household_management`, `billing_information`, `baseline_management`, `reading_management` (`D-19`) | **Slices 05, 09, 13, 14** — Verified reference-only attachment rules, mandatory 200-unit threshold, CSV schema, and report layout | Designed **Meter Amber** dark theme (`style.css`), `ampCAP` header/switch logo (`base.html`), 2×2 dashboard (`dashboard.html`), and `start.bat`/`start.sh` | `AGENTS.md`, `architecture.md`, `plan.md`, `docs/plans/plan-v01.md`–`plan-v04.md`, `docs/adr/ADR-001`–`ADR-003` |
| **Humna Usman** (`26I-7740`) | **Slices 05, 06, 07, 08** — Reference bill images (`BR-19`), lower-reading pending flow (`BR-07(b)`), meter replacement (`BR-10`), `forecasting_engine`, `history_management` (`ADR-008`), staleness check (`BR-08`) | **Slices 01, 10, 15, 16** — Led Gate 3 review on Slice 10 (`REVISE -> RE-TEST -> ACCEPT`), verified AST boundaries, NFRs, and demo seeder | Decluttered `readings.html` form, added `+ Add New Reading` guidance on `forecast.html`, and authored EP/BVA tests for Slices 05–08 | `docs/plans/plan-v05.md`–`plan-v08.md`, `docs/adr/ADR-004`–`ADR-006`, `docs/evidence/workflow-evidence-log.md` |
| **Abdullah Saqib** (`25I-2020`) | **Slices 09, 10, 11, 12** — `threshold_management` (`BR-05`), `appliance_management`, `scenario_management` (`BR-16`), `guidance_management`, verified billing disclosure, monthly target (`FR-17`/`D-29`) | **Slices 02, 06, 07, 08** — Verified provider reset (`EC-45`), cross-meter isolation, atomic forecast-history handoff, and freshness badges | Polished `thresholds.html`, `scenarios.html`, `appliances.html`, `guidance.html`, `billing.html`, and `target.html`; authored BVA tests (`0`, `0.1`, `199.9`, `200`, `150.25`) | `docs/plans/plan-v09.md`–`plan-v12.md` (including `plan-v10-revised.md`), `docs/adr/ADR-007`–`ADR-009` |
| **Zubair Ashraf** (`25I-3158`) | **Slices 13, 14, 15, 16** — On-demand CSV export (`FR-16`), printable monthly report (`FR-18`/`D-30`), AST conformance suite (15 tests), NFR-01–NFR-04 benchmarks, `scripts/seed_demo.py` | **Slices 03, 04, 11, 12** — Verified cycle date boundaries, actual-only consumption (`D-19`), unverified tariff disclosures, and target independence (`ASR-12`) | Verified `@media print` paper layout on `monthly_report.html`, zero-mutation CSV checks, and full 365-test suite execution | `docs/Final_Project_Report.md` (8-section CCP Analysis), `README.md`, `docs/plans/plan-v13.md`–`plan-v16.md`, `docs/evidence/test-results.md`, `docs/evidence/group-contribution-log.md` |

---

## Slice-by-Slice Ownership & Review Ledger (Slices 01–16)

| Slice | Capability & Key Requirements | Primary Implementer | Quality-Gate Reviewer | Human Review Outcome | Plan & Evidence Reference |
|---|---|---|---|---|---|
| **01** | Context validation, `ADR-009` ratification & 10-module skeleton | Muhammad Anas (`25I-3062`) | Humna Usman (`26I-7740`) | **ACCEPTED** + `ADR-009` ratified | `plan-v01.md`, `ADR-009` |
| **02** | Household profile & Pakistani provider setup (`FR-07`, `EC-45`) | Muhammad Anas (`25I-3062`) | Abdullah Saqib (`25I-2020`) | **ACCEPTED** | `plan-v02.md` |
| **03** | Billing cycle, meter baseline & cycle reset (`FR-06`, `BR-09`, `BR-18`) | Muhammad Anas (`25I-3062`) | Zubair Ashraf (`25I-3158`) | **ACCEPTED** (`end_date > start_date` enforced) | `plan-v03.md` |
| **04** | Manual meter reading & actual consumption (`FR-01`, `BR-07(a)`, `D-19`) | Muhammad Anas (`25I-3062`) | Zubair Ashraf (`25I-3158`) | **ACCEPTED** (`D-19` actual-only rule verified) | `plan-v04.md` |
| **05** | Reference-only bill image attachment (`FR-01.3`, `BR-19`, no OCR) | Humna Usman (`26I-7740`) | Muhammad Anas (`25I-3062`) | **ACCEPTED** (type/size check only, no OCR) | `plan-v05.md` |
| **06** | Lower-reading confirmation & meter replacement (`BR-07(b)`, `BR-10`) | Humna Usman (`26I-7740`) | Abdullah Saqib (`25I-2020`) | **ACCEPTED** (no cross-meter subtraction) | `plan-v06.md` |
| **07** | Forecasting engine & atomic history handoff (`FR-04`, `FR-11`, `ADR-008`) | Humna Usman (`26I-7740`) | Abdullah Saqib (`25I-2020`) | **ACCEPTED** (atomic handoff verified) | `plan-v07.md` |
| **08** | Potentially outdated forecast status (`FR-04.3`, `BR-08`, `EC-07`) | Humna Usman (`26I-7740`) | Abdullah Saqib (`25I-2020`) | **ACCEPTED** (on-demand check, no scheduler) | `plan-v08.md` |
| **09** | Mandatory 200-unit threshold & custom warnings (`FR-03`, `BR-01`–`05`) | Abdullah Saqib (`25I-2020`) | Muhammad Anas (`25I-3062`) | **ACCEPTED** (200-unit rule non-removable) | `plan-v09.md` |
| **10** | Appliances & What-If scenario simulator (`FR-02`, `BR-16`, `BR-17`) | Abdullah Saqib (`25I-2020`) | Humna Usman (`26I-7740`) | **REVISE -> RE-TEST -> ACCEPT** | `plan-v10.md` + `plan-v10-revised.md` |
| **11** | Consumption guidance & verified billing (`FR-08`, `FR-14`, `BR-11`) | Abdullah Saqib (`25I-2020`) | Zubair Ashraf (`25I-3158`) | **ACCEPTED** (no fabricated tariffs) | `plan-v11.md` |
| **12** | Monthly consumption target & actual progress (`FR-17`, `D-16`–`19`, `D-29`) | Abdullah Saqib (`25I-2020`) | Zubair Ashraf (`25I-3158`) | **ACCEPTED** (`< 200` BVA + actual-only progress) | `plan-v12.md` |
| **13** | On-demand read-only historical CSV export (`FR-16`, `D-20`–`22`, `D-27`) | Zubair Ashraf (`25I-3158`) | Muhammad Anas (`25I-3062`) | **ACCEPTED** (zero DB mutation verified) | `plan-v13.md` |
| **14** | On-demand printable monthly report (`FR-18`, `D-23`–`27`, `D-30`) | Zubair Ashraf (`25I-3158`) | Muhammad Anas (`25I-3062`) | **ACCEPTED** (`@media print`, no PDF generated) | `plan-v14.md` |
| **15** | AST architecture conformance & measured NFRs (`NFR-01`–`04`, `AC-X1`–`X8`) | Zubair Ashraf (`25I-3158`) | Humna Usman (`26I-7740`) | **ACCEPTED** (`363/363` tests + measured NFRs) | `plan-v15.md` + `test-results.md` |
| **16** | Demo seeder, Meter Amber UI polish, `README.md` & CCP final report | Zubair Ashraf (`25I-3158`) + All | Humna Usman (`26I-7740`) + All | **ACCEPTED** (`365/365` tests passing) | `plan-v16.md` + `Final_Project_Report.md` |

---

## Documented AI Revision Loop (Highlighted Demo Evidence)

* **Slice 10 (`REVISE -> RE-TEST -> ACCEPT`):** During Gate 3 review of Slice 10 (led by Abdullah Saqib `25I-2020` and reviewed by Humna Usman `26I-7740`), the initial AI implementation placed `scenario_threshold_comparison` inside `Forecasting Engine` and introduced a direct dependency from `Forecasting Engine` to `Appliance Management`. The team issued a **REVISE** decision (`plan-v10.md` -> `plan-v10-revised.md`), instructing the AI to relocate threshold comparison into `Threshold Management` (pure read-only), pass appliance data explicitly via `application-workflows/`, and ratify the Release-1 `OQ-22` scenario formula before re-testing and accepting.
* **UI/UX Refinement Loops:** Across iterative presentation passes (led by Muhammad Anas `25I-3062` with team review), developer/spec codes (`FR-*`, `ADR-*`, `Slice *`) and module tables were removed from user-facing screens, dead `#` footer links were resolved, and the **Meter Amber** dark theme with the `ampCAP` header was verified against all 365 automated tests.