# Forecasting Engine

**Status:** Slice 07 implemented (was scaffold).

## Responsibility (architecture.md §5, ADR-002, ADR-008)
Forecast calculations, current forecast results, confidence and potentially outdated forecast status.

## Slice 07 implemented
- `internal/engine.py` + `internal/repository.py` + `published-interface/`.
- **OQ-17 ratified working rule per ADR-009:** `end_of_cycle_forecast = cycle_to_date_consumption + observed_daily_rate * remaining_days`; `observed_daily_rate` = Δcumulative reading / elapsed days on SAME meter + SAME cycle; data points = valid opening baseline + accepted readings; last two distinct-dated; **no rate across meter replacement or cycle boundary**; `cycle_to_date_consumption` (D-19 human-confirmed) = latest accepted reading − opening_reading; needs defensible cycle-to-date basis + defensible rate; `remaining_days` from Baseline (OQ-03; inclusive; ≥0; ending today=0); unrounded internally; round for display.
- **FR-11.3/BR-06/BR-12 mid-cycle:** not require extensive history; valid opening baseline + one subsequent reading OR two readings can start basic **Low** estimate; **no invented number; `unavailable` + actionable request**; single reading without defensible baseline/rate → insufficient data (EC-01); joining near end (EC-41); new cycle fresh (EC-47, no previous total).
- **confidence (OQ-04 ratified per ADR-009):** Low/Medium/High; **default Low**; no Medium/High claimed; no statistical calibration; **Low doesn't suppress warnings (Slice 09);** not guaranteed.
- **FR-12** latest reading + projection + `relation_to_200` (unrounded; evaluation Slice 09); estimate not actual; no real-time monitoring; no scheduler. **FR-04.2/CON-03** not conflated.
- **FR-13** `build_change_explanation`: revised distinguishable; input change vs remaining-day change (EC-26); **forecast change != actual change**; no invented.
- `forecast_current` owns current. `compute_forecast` not stored. `set_current_forecast` not committed. **ADR-008 atomic with History via app-workflows.** `initialize_schema`.
- **`unavailable` NOT stored; no intermediate/failed; previous current kept.**

## Boundary
- Does NOT own historical forecasts (History Management), tariffs (Billing), scenarios (Scenario), warnings (Threshold); not forecasting independent of...; **not dependent on tariffs.**
- Reads accepted readings + baseline via published; no reading/baseline ownership; no cross-module internal; **no reverse**; no cross-meter/cycle.
- **no scenario; no scheduler; no OCR; no external.**

## Slice 08 implemented
- `evaluate_freshness` on-demand; no scheduler; read-only; keep last valid forecast visible; `Potentially Outdated` if days since latest accepted reading > cadence (default 7; PRD OQ-16 open); latest reading date; Low; no invented actual for missed; no real-time; `get_forecast_with_freshness` app-workflow. no tables. (BR-08, FR-04.3, FR-05.4, FR-12.1/12.3, EC-07, AC-05.5.)

## NOT in Slice 07/08
thresholds (Slice 09); scenario (Slice 10); any accuracy claim.

## Persistence
One shared SQLite DB; `forecast_*` prefix; `forecast_current`; no invented schema; OQ-10 open.

## Open questions preserved
OQ-17 (working per ADR-009; PRD open; exact fallback + numeric not claimed; human slice-4 D-19 confirmed separately), OQ-04 (Low default; PRD open; correctness not claimed), OQ-16 (Slice 08), OQ-18 (Slice 09), OQ-10. PRD not rewritten.
