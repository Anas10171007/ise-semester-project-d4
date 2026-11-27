# plan-v08.md — Snapshot after Slice 08

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 08 — Missed Readings & Potentially Outdated Forecast Status (`FR-04.3`, `FR-05.4`, `FR-12.1`, `BR-08`, `UL-19`, `EC-07`, `G-09`)
**Date:** 2026-11-28
**Mode:** AFK execution of a single slice; human review required before Slice 09. Slice 01–07 accepted; ADR-009 ratified.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-008; ADR-009 accepted. No new domain module; no new technology; **no scheduler/cron; on-demand only.** PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 08 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite → tests)

**Forecasting Engine** — `evaluate_freshness` (published), on-demand; **NOT a scheduler; read-only; no recalc inside freshness; no invented.**
- **On-demand freshness whenever a forecast is requested or displayed** (no background scheduler/cron; `scheduler_used=false`; `evaluated_on_demand=true`).
- **`potentially_outdated`** when elapsed time since **LATEST ACCEPTED** reading (same meter + cycle; pending excluded) **EXCEEDS** reading cadence; **default 7 days** if no expected check-in interval configured (checklist + ratified ADR-009 OQ-16; **PRD OQ-16 remains open; not an official PRD rule; no invented fixed number claimed**); `reading_cadence_days` optional configured; OR expected reading checkpoint missed; **`days_since_latest_reading > cadence` (strictly; equal cadence NOT outdated; BVA 0/1/6/7→not, 8/14/30→yes).**
- **Keep last valid forecast visible:** `current_forecast` retained; nothing cleared/removed; `forecast_visible`, `keep_last_valid_forecast_visible`, `forecast_retained`; `Potentially Outdated` badge; **not invalidated.**
- **`latest_reading_date` exact** + `latest_reading_value` + `days_since_latest_reading`; 
- **confidence downgrade to `Low`** (`confidence_downgraded_to_low`, `effective_confidence=Low`; already Low; **not suppressing warnings — Slice 09**); 
- **FR-12.3 no real-time monitoring; no live meter; no live/real-time wording; no scheduler;** 
- **`actual_invented_for_missed_days=false`;** no invented actual for missed days; no reading fabricated; no accepted-reading change; no forecast change by freshness eval (read-only); no history change;
- `as_of_date` or current **local** date; `as_of_source`.
- **`POTENTIALLY_OUTDATED`, `DEFAULT_READING_CADENCE_DAYS=7`.**

**application-workflows/** — `get_forecast_with_freshness` (current + freshness; no recalc; no rules; no scheduler; no invented). Slice-7 `recalculate_forecast` retained; `/forecast` recalc + on-demand freshness.

**delivery-boundary/** — `/forecast` Freshness section: `Potentially Outdated`, Low, latest reading date + days, cadence, not real-time, no scheduler, no invented; no domain rules; no DB.

**SQLite** — no new tables; read-only freshness; no mutation.

## Requirements / ADR coverage (Slice 08)

- **FR-04.3** communicate uncertainty when limited/outdated; **FR-05.4** missed reading keeps last forecast visible + `Potentially Outdated` + no invented actual (BR-08); **what counts missed OQ-16** working; **FR-12.1** latest reading + status; **FR-12.3** no real-time monitoring. 
- **BR-08** keep last visible + potentially outdated + no invented actual + no real-time + conditions working (OQ-16); lower confidence Low. **UL-19.** 
- **EC-07** backdate latest 8 days → visible + `Potentially Outdated` + Low + date; fresh today → clears. **AC-05.5** no invented for missed; no scheduler. **G-09** evidence (tests + uvicorn) not claimed closed beyond slice.
- **OQ-16** working per checklist + ratified ADR-009; **PRD OQ-16 remains open; not an official PRD rule; no invented fixed number;** no scheduler. 
- **NO scheduler/daily recalc; recalc on relevant input; freshness checked when forecast requested/displayed.** ADR-001/002/003/004/006/007/008/009. no invented; no NFR claimed. Slice-9 thresholds separate; no scenario.

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **218 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05 + 19 slice-06 + 25 slice-07 + 18 slice-08. Warning = third-party `StarletteDeprecationWarning` (httpx2).
  - **Functional:** fresh not outdated; **backdate latest reading by 8 days → visible + `Potentially Outdated` + Low + exact latest date + no invented + no real-time + no scheduler;** submit fresh reading today → clears; read-only no mutation; history unchanged; UI.
  - **EP/BVA cadence (default 7):** days_since 0/1/6/7→not; 8/14/30→outdated; strictly-exceeds; equal cadence not; configured override; default 7.
  - **Negative:** pending reading not counted; no scheduler; no invented actual; no real-time wording; no invented; Low.
  - Conformance PASS incl. no scheduler lib; no cross-module internal; no DB in delivery.
- Real uvicorn boot + httpx + sqlite3 (clean DB; reading backdated 8 days; cycle spanning today): `SERVER_READY=True`, `PAGE_200=True`, `POTENTIALLY_OUTDATED=True`, `LOW=True`, `LATEST_DATE_SHOWN=True`, `NO_REALTIME=True`, `NO_SCHEDULER=True`, `CURRENT_KEPT=1`; clean uvicorn. PASS.
- Not run / not claimed: no thresholds (Slice 09); no scenario; no NFR; no acceptance-test execution; no human usability test; G-09 not claimed closed beyond slice; PRD OQs open.

## Conflict / honesty flagged (not silently resolved)

- **OQ-16:** PRD says no time limit recorded + exact missed-reading interval open; **default 7-day working value per checklist + ratified ADR-009**; not an official PRD rule; no invented; no scheduler; PRD not rewritten. 
- `/forecast` also recalcs (slice-7); slice-8 `get_forecast_with_freshness` non-recalc read-only; freshness eval itself changes nothing. 
- pending (BR-07b) readings not counted; missed days not invented; last valid forecast kept; confidence Low; no real-time wording.

## Assumptions / provisional

- latest accepted reading by reading_date; pending excluded; cadence 7 default; `as_of`/local today; `days_since>cadence` strictly; no invented; no scheduler.

## Next checkmark (after human approval)

Slice 09 — Mandatory 200-Unit Threshold & Custom Warning Lifecycle (`FR-03`, `BR-01`–`BR-05`, `BR-13`–`BR-15`, `BR-18`, `BR-20`, `EC-05`, `EC-08`–`EC-10`, `EC-13`–`EC-18`, `EC-43`). **Not started.**
