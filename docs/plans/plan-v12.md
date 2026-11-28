# plan-v12.md — Snapshot after Slice 12

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 12 — Monthly Electricity Consumption Target & Actual Progress Tracker (`FR-17`, `ASR-12`, `D-16`–`D-19`, `D-28`, `D-29`, `AC-17`, `G-14`)
**Date:** 2026-11-28
**Mode:** AFK execution of a single slice; human review required before Slice 13. Slice 01–11 accepted; ADR-009 ratified; TA additions (FR-16/17/18, D-16–D-31) as recorded.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-008; ADR-009 accepted. No new domain module; no new technology. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 12 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Household Management owns monthly consumption target (D-16; ASR-12; NOT Threshold Management).**
- `household_profile.monthly_target REAL` (nullable); no separate target table; no history. `get_monthly_target`, `set_monthly_target`, `clear_monthly_target`, `initialize_schema` `_ensure_monthly_target_column`. 
- **`monthly_target` separate from mandatory 200-unit threshold + configured thresholds + normal warning states; no effect on forecasts/warnings/readings/200; no target-based alerts;** no threshold validation change (D-29 ≠ OQ-06). 
- **D-17 create/edit/remove at any time** (incl active cycle); **D-18 persists across cycles until changed/removed; no history.** 
- **D-29 validation:** strictly `>0`, strictly `<200`, **max 1 decimal place**; reject 0/negative/>=200/2+ decimals/blank/non-numeric; clear explanation. (e.g. accept 0.1/199.9/180.5; reject 0/200/150.25.) 

**Reading Management provides target progress (D-28; D-19).** `get_target_progress(target, cycle_id?, meter_id?)`. 
- **actual recorded consumption current billing cycle only, NEVER forecasts;** `consumed_to_date` actual (D-19 latest−opening, baseline); `target` passed in (owned by Household, not Reading); 
- `remaining = max(0, target - consumed_to_date)`; `percent_used = consumed/target*100`; **labeled `recorded to date`.** 
- **at/past target remaining 0 + `target_reached_or_exceeded` + no alert;** **`no recorded consumption yet`** (no invented 0); **no target → nothing** (caller hides); `no_alert`. 
- no real-time; no invented. 

**application-workflows/** (D-16 note + progress composition; no domain rules; published-only) — `set_monthly_target`, `clear_monthly_target`, `get_monthly_target`, `get_target_progress`. reads household target + baseline + reading; no threshold writes. 

**delivery-boundary/** — `GET /target` + `POST /target` + `POST /target/clear`. **Target Progress card labeled `Recorded to Date`.** consumed/target/remaining/percent; no-recorded; reached; hidden no target; honesty; no domain rules; no DB; **ValueError→400**; PRG. no alerts. 

**SQLite** — `household_profile.monthly_target`. 

## Requirements / ADR coverage (Slice 12)

- **FR-17.1** target below mandatory 200; **FR-17.2** progress actual current cycle; **FR-17.3** actual not forecast; **ASR-12** separate + no change 200/thresholds/warnings. 
- **D-16** Household; **D-17** edit/remove anytime; **D-18** carry-forward no history; **D-19** actual owned reading; **D-28** display; **D-29** validation; **AC-17** incl AC-17.1/2 validation; AC-17.3 progress; **AC-17.4 forecast change→progress unchanged;** AC-17.5 no effect on 200/thresholds; AC-17.6 carry-forward; AC-17.7 edit/remove; AC-17.8 household separate; **AC-17.9 remaining 0 no alert + no-recorded + no-target;** 
- **G-14** evidence; no invented; no NFR. 
- TA FR-17 not re-opened; OQ-10 no history-of-targets claim... hmm OQ-10 open; D-18 no past targets. PRD OQs open. 
- no scheduler; no appliance... no scenario... no OCR; no external. ADR-001/002/003/004/006/007/008/009. 

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **330 passed, 1 warning** (Python 3.14.0, pytest 9.2.0; third-party httpx2 only). +43 slice-12. 
  - **Gate:** target 180.5 → readings totaling 90.25 → **90.25/180.5, remaining 90.25, 50.0%, recorded to date;** forecast change → unchanged; new cycle → 180.5 carries; 
  - **BVA D-29:** reject 0; accept 0.1; accept 199.9; reject 200; reject 150.25; reject 180.55/199.99/negative/non-numeric/blank; <=1 decimal; 
  - **exceed (185 vs 180.5) remaining 0 no alert; at target remaining 0; no recorded consumption yet; no target nothing;** remaining max0; percent; 
  - **ASR-12 no effect on mandatory 200/configured/warnings/forecast; not in threshold;** no history; edit/remove; ownership; UI; conformance PASS.
- Real uvicorn boot + httpx + sqlite3 (clean DB; today 2026-11-28; cycle 11/1-11/30): `SERVER_READY=True`, `TARGET_200=True`, `RECORDED_TO_DATE=True`, `CONSUMED_TARGET=True`, `REMAINING=True`, `PERCENT=True`, `NO_ALERT=True`, `INVALID_TARGET_400=True`, `HOUSEHOLD_TARGET=180.5`, `THRESHOLDS=[150,170,190,200]`, `WARN_COUNT=0`, `ROOT_200=True`; clean uvicorn. PASS.
- Not run / not claimed: no CSV (Slice 13); no printable report (Slice 14); no NFR; no acceptance-test execution; no human usability test; G-14 not claimed closed beyond slice; nothing invented; PRD OQs open.

## Conflict / honesty flagged

- No conflict. FR-17/D-16–D-29/ASR-12 team-approved; no invented; target separate; `percent_used` label; PRD OQ-10 + OQ-06 note. 

## Next checkmark (after human approval)

Slice 13 — On-Demand Historical Data CSV Export (`FR-16`, `D-20`–`D-22`, `D-27`, `AC-16`, `G-13`). **Not started.**
