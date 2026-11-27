# plan-v07.md — Snapshot after Slice 07

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 07 — Core Forecasting Engine, Mid-Cycle Initial Estimate & Atomic History Handoff (`FR-04`, `FR-11.2`–`11.4`, `FR-12`, `FR-13`, `BR-06`, `BR-12`, `ADR-008`, `EC-01`, `EC-25`, `EC-26`, `EC-41`, `EC-47`)
**Date:** 2026-11-27
**Mode:** AFK execution of a single slice; human review required before Slice 08. Slice 01–06 accepted; ADR-009 ratified; Slice-04 D-19 confirmed; Slice-06 confirmed.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); **ADR-008**; ADR-009 accepted. No new domain module; no new technology. PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 07 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Forecasting Engine** (`modules/forecasting_engine/`) — `internal/engine.py` + `internal/repository.py` + `published-interface/`; owns `forecast_current`.
- **`compute_forecast` (not stored):** reads active cycle + meter baseline (Baseline published) + accepted readings (Reading published); pending excluded.
- **OQ-17 ratified working rule per ADR-009; PRD OQ-17 remains open; nothing invented; no accuracy claim:**
  `end_of_cycle_forecast = cycle_to_date_consumption + observed_daily_rate * remaining_days`.
  - `observed_daily_rate` = Δcumulative reading / elapsed days; SAME meter + SAME cycle; data points = valid opening baseline point + accepted readings; last two distinct-dated; no invented; **no rate across meter replacement or cycle boundary**;
  - `cycle_to_date_consumption` (**D-19 human-confirmed** `latest_reading − opening_reading`; actual recorded; not forecast); **defensible cycle-to-date basis required**;
  - `remaining_days` Baseline (OQ-03; inclusive; ≥0; cycle ending today=0); `as_of_date` or current local date; no scheduler;
  - unrounded internally; round for display.
- **FR-11.3/BR-06/BR-12 mid-cycle initial estimate (EC-01/EC-41/EC-47):** no extensive history; valid opening baseline + one subsequent reading OR two valid readings → basic **Low** estimate; **no invented numeric rate/total; `unavailable` + actionable request (second reading / opening baseline);** single reading w/o defensible baseline/rate → insufficient; joining near end uses available valid reading + remaining (0 ok); no invented past; **new cycle (EC-47) fresh baseline only; no previous-cycle total**; invalid/pending readings not counted; no forecasting across cycle/meter.
- **confidence (FR-04; OQ-04 ratified per ADR-009; PRD OQ-04 open):** Low/Medium/High; **default Low**; no higher claimed; no calibration claim; communicate uncertainty; not guaranteed; **Low doesn't suppress mandatory 200 (Slice 09; not here)**; no real-time monitoring.
- **FR-12.1/12.2:** latest entered reading + projected estimate distinguished; relationship to 200 unrounded based on projection (`relation_to_200`; evaluation Slice 09); no real-time; no "units remaining" ambiguous; no actual/projected mixing (CON-03); no unverified billing claims. (Slice-8 outdated; Slice-9 threshold.)
- **FR-13 (EC-25/EC-26; FR-13.1–13.3):** revised distinguishable; plain-language `change_explanation`; relevant input reading change + observed-rate change + **remaining-day change (EC-26)**; **forecast change != actual consumption change**; nothing invented.
- `forecast_current`, `set_current_forecast`, `get_current_forecast`, `initialize_schema`. **Only forecasts that become current stored; no intermediate/failed; `unavailable` not stored; previous current kept.**

**History Management** (`modules/history_management/`) — owns `history_forecast`; `archive_forecast`, `list_history`, `get_history_entry`; superseded current only; no reading history; no calc; no delete; retention open (OQ-10).

**ADR-008 atomic handoff (`application-workflows/recalculate_forecast`):**
1. compute proposal first (not stored); 
2. `unavailable` → no current change, no history write, no invented, previous kept;
3. available → **ONE SQLite transaction**: write new current (Forecasting) + archive previous current (History); **all-or-nothing; rollback on any failure; no partial; no intermediate/failed; no scenario.** 
`get_current_forecast`, `get_forecast_history`. no rules in workflows.

**FR-11.4/BR-21** readings + history preserved; no reading changes; no cross-cycle/meter mixing. **FR-04.2/NFR-03** estimate+confidence label. **BR-16** no scenario contamination. no scheduler.

**delivery-boundary/** — `GET /forecast` recalculates on request + renders estimate + confidence Low + not-actual + relation-to-200 + inputs + change explanation + history + `unavailable` no-number + honesty; no domain rules; no DB; no calculation in UI. readings→forecast link. No new tech.

**SQLite** — `forecast_current`, `history_forecast`; module-prefixed; one shared DB; ACID; no invented schema; no cross-module FK.

## Requirements / ADR coverage (Slice 07)

- **FR-04** confidence Low/Med/High default Low + communicate uncertainty + actual vs projection + not guaranteed; **FR-04.1/4.2**; **FR-04.3** communicate limited data (not invented; Slice-8 outdated); OQ-04 noted. FR-04.4 not claimed.
- **FR-11.1** reading retained; **FR-11.2** recalc from valid reading + cycle info; **FR-11.3** initial estimate + no invented + request missing (EC-01); **FR-11.4** preserve readings + history (BR-21); **FR-11.5** invalid/pending not counted. (not asserting NFR-01 timing.)
- **FR-11.3/BR-06/BR-12** mid-cycle; **EC-01** insufficient; **EC-41** join near end; **EC-47** new cycle no carryover; **no invented**; **OQ-17** working per ratified ADR-009; **D-19 human-confirmed.**
- **FR-12.1/12.2/12.3/12.4** latest reading + projection + 200 relationship + confidence + not-real-time + no units-remaining ambiguity + estimate label + no unverified billing; outdated Slice-8.
- **FR-13.1/13.2/13.3** + **EC-25** + **EC-26** change explanation; not conflate; **AC-13**.
- **BR-06** initial estimate + Low + no invented; **BR-12** mid-cycle; **BR-16** no scenario; **BR-21** integrity; **CON-01/02/03/04**; **NFR-03** (not NFR-01 claimed).
- **ADR-008** atomic preserve-previous + replace-current; superseded-only; no intermediate; **ADR-008 negative test simulated DB failure → rollback.** ADR-001/002/003/004/006/007/009.
- PRD OQs remain open; nothing invented; no scheduler; no OCR; no external; no auth; no new module/tech; no NFR claimed; **no accuracy guarantee.**

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **200 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06 + 25 slice-07. Warning = third-party `StarletteDeprecationWarning` (httpx2).
  - **OQ-17 numeric:** 2 readings + opening → `cycle_to_date=20`, `rate=1`, `remaining=5`, `forecast=25`; opening+1 later reading → basic Low estimate; remaining inclusive + ending-today=0; `remaining=1` near end; `unrounded`.
  - **FR-11.3/EC-01/EC-41/EC-47:** no readings → `unavailable`; no defensible rate → `unavailable` (not invented); no active cycle; single reading no baseline; new cycle no carryover; pending excluded; no cross-meter/cycle; request text.
  - **confidence Low;** vocabulary; not claimed; not suppressing.
  - **FR-13/EC-25/EC-26:** initial vs revised; previous/new/change; input vs remaining-day; **not actual change**; `forecast_change_is_not_actual_consumption_change`.
  - **FR-12/NFR-03:** labels; relation_to_200; not actual; not real-time; not guaranteed.
  - **ADR-008:** 2 readings→current, history empty; **3rd reading→prior current archived atomically**; counts; no intermediate/failed; `unavailable` nothing stored; `unavailable` keeps current; **simulated `sqlite3.OperationalError` during handoff → rollback; current + history + counts unchanged.**
  - UI `/forecast`; conformance green incl. no cross-module internal; no DB in delivery; app-workflows infra-only; no forbidden libs; no scenario.
- Real uvicorn boot + httpx + sqlite3 (clean DB; as_of=today): `SERVER_READY=True`, `FORECAST_PAGE_200=True`, `LOW_CONFIDENCE=True`, `NOT_ACTUAL=True`, `NOT_REALTIME=True`, `NO_INVENT=True`, `FORECAST_CURRENT=1`, `CURRENT_VAL=(23.0,'Low',20.0,1.0,3)`, `HIST_BEFORE=0`, `HIST_AFTER=1`, `CURRENT_AFTER=1`, `ROOT_200=True`; clean uvicorn. PASS.
- Not run / not claimed: no thresholds (Slice 09); no outdated (Slice 08); no scenario (Slice 10); no NFR-01 measured; no acceptance-test execution; no human usability test; **no accuracy claim; nothing invented.**

## Conflict / honesty flagged (not silently resolved)

- **OQ-17/OQ-04:** PRD says these open + can't verify numeric output/label correctness; **ratified ADR-009 working decisions used** (cycle-to-date + observed daily rate × remaining; Low default); slice-4 D-19 human-confirmed `latest−opening`; no invented; no accuracy claim; PRD not rewritten. **observed-rate pairing + mid-cycle minimum implemented as defensible recent rate; exact PRD-unvalidated nuances not claimed.**
- **FR-12 `relation_to_200` informational only;** mandatory warning = Slice 09; not claimed here.
- `recalculate_forecast` recalculates on request (no scheduler); reading submission (slice-4) separate.

## Assumptions / provisional

- observed rate recent last-two-points incl. opening; reading dates within cycle; pending excluded; meter match; no cross-boundary; `as_of`/local today; no invented.
- `forecast_current` one per cycle+meter; history append; no retention claim.

## Next checkmark (after human approval)

Slice 08 — Missed Readings & Potentially Outdated Forecast Status (`FR-04.3`, `FR-05.4`, `FR-12.1`, `BR-08`, `UL-19`, `EC-07`, `G-09`). **Not started.**
