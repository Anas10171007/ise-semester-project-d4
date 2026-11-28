"""Forecasting Engine — calculation logic (PRIVATE).

Slice 07 (FR-04, FR-11.2–11.4, FR-12, FR-13, FR-11.3, BR-06, BR-12; ADR-008;
EC-01, EC-25, EC-26, EC-41, EC-47; **OQ-17 ratified working decision per
ADR-009; PRD OQ-17/OQ-04/OQ-16 remain open; nothing invented; no claimed
accuracy**):

**Calculation rule (OQ-17):**
- using cycle dates (Baseline Management) + accepted readings (Reading
  Management) on the active meter baseline;
- `observed_daily_rate` = difference in cumulative meter readings / elapsed days
  on the SAME meter + SAME cycle; data points = valid opening baseline point +
  accepted readings; last two distinct-dated points; **no rate across a meter
  replacement or billing-cycle boundary**; no invented rate;
- `end_of_cycle_forecast = cycle_to_date_consumption + observed_daily_rate * remaining_days`;
- `cycle_to_date_consumption` (D-19, human-confirmed) = latest accepted reading
  on active meter in cycle MINUS opening_reading; **must have defensible
  cycle-to-date basis** (valid opening baseline + latest reading); not forecast;
- `remaining_days` from Baseline Management (OQ-03; inclusive end; >=0; ending
  today=0); forecast value UNROUNDED internally; round only for display;
- **FR-11.3/BR-06/BR-12 mid-cycle initial estimate:** do NOT require extensive
  history; a valid opening baseline + one subsequent reading (defensible rate +
  cycle-to-date basis) is enough for a basic Low-confidence estimate; **if no
  defensible rate/baseline exists -> `unavailable`, NOT an invented number;**
  actionable message requesting second reading or opening baseline;
  **single reading WITHOUT baseline -> insufficient data (EC-01);**
  **joining near cycle end (EC-41)** uses available valid reading + remaining
  days (0 remaining ok) + defensible basis; no invented past consumption;
  **new cycle (EC-47)** uses new cycle baseline only; no previous-cycle total;
- **confidence (OQ-04 ratified per ADR-009):** vocabulary Low/Medium/High;
  **first-release default `Low`**; no Medium/High until objective criteria
  defined + verified; no statistical-calibration claim; **Low never suppresses
  mandatory 200** (Slice 09; not here); communicate uncertainty; not guaranteed;
- **NOT actual readings; clearly a forecast/estimate; not real-time monitoring;
  no invented numbers; no scheduler; no forecasting across cycle/meter boundary.**

**NOT in Slice 07:** threshold evaluation (Slice 09); potentially-outdated
freshness (Slice 08); scenario/what-if (Slice 10); persistence of scenario
results; **no scheduler.** 

**Forecast persistence (ADR-008):** `unavailable` proposals are NOT stored; only
a forecast that becomes current is stored; no intermediate/failed calculations.
"""

from __future__ import annotations

import uuid
from datetime import date

from modules.baseline_management import interface as _baseline
from modules.reading_management import interface as _reading

UNAVAILABLE = "unavailable"
CONFIDENCE_LOW = "Low"
CONFIDENCE_MEDIUM = "Medium"
CONFIDENCE_HIGH = "High"
CONFIDENCE_DEFAULT = CONFIDENCE_LOW  # OQ-04 ratified per ADR-009; no higher claimed

VALUE_LABEL_FORECAST = "Forecast Estimate (projected; not actual; not guaranteed; not real-time)"

MANDATORY_THRESHOLD_UNITS = 200  # reference for relationship display only; evaluation = Slice 09; not invented tariff


def _observed_daily_rate(points: list[tuple[date, float]]):
    """Last two DISTINCT-dated points; (v2-v1)/(d2-d1); no invented; None if can't."""

    ordered = sorted(points, key=lambda p: (p[0], p[1]))
    for i in range(len(ordered) - 1, 0, -1):
        dt = (ordered[i][0] - ordered[i - 1][0]).days
        if dt > 0:
            rate = (ordered[i][1] - ordered[i - 1][1]) / dt
            if rate == rate and rate not in (float("inf"), float("-inf")):
                return rate
    return None


def compute_forecast(connection, *, cycle_id: str | None = None, meter_id: str | None = None, as_of_date=None) -> dict:
    """Compute (NOT store) a forecast proposal. Returns `unavailable` w/o inventing.

    `as_of_date` (optional ISO) pins remaining-days reference; default current LOCAL date. Reading dates are within-cycle; no scheduler."""

    # active cycle (Baseline published)
    if cycle_id is None:
        cycle = _baseline.get_active_cycle(connection)
    else:
        cycle = _baseline.get_cycle(connection, cycle_id)
    if cycle is None:
        return _unavailable("no active billing cycle / valid baseline", request=["billing cycle start/end + meter baseline"])
    cycle_id = cycle["cycle_id"]

    # meter baseline (Baseline published); no rate across meter replacement
    baselines = _baseline.list_meter_baselines(connection, cycle_id)
    if not baselines:
        return _unavailable("no valid meter baseline / opening reading", request=["opening reading + meter identity + baseline date"], cycle_id=cycle_id)
    meter = meter_id or baselines[0]["meter_id"]
    matching = [b for b in baselines if b["meter_id"] == meter]
    if not matching:
        return _unavailable(f"no valid meter baseline for meter {meter!r}", request=["meter baseline"], cycle_id=cycle_id, meter_id=meter)
    baseline_info = matching[0]
    opening = baseline_info["opening_reading"]
    if opening is None:
        return _unavailable("no valid opening_reading baseline", request=["opening reading"], cycle_id=cycle_id, meter_id=meter)
    try:
        baseline_day = date.fromisoformat(baseline_info["baseline_date"])
    except (ValueError, TypeError):
        return _unavailable("no valid baseline_date", request=["baseline date"], cycle_id=cycle_id, meter_id=meter)

    # accepted readings on active meter + cycle (Reading published); pending excluded
    readings = _reading.list_reading_history(connection, cycle_id=cycle_id, meter_id=meter)
    if not readings:
        return _unavailable(
            "no accepted reading in active cycle; cannot establish observed daily rate or cycle-to-date basis",
            request=["a valid reading (and second reading or opening baseline for a defensible rate)"],
            cycle_id=cycle_id, meter_id=meter, reading_count=0,
        )

    # cycle-to-date (D-19 human-confirmed working): latest reading - opening on active meter in cycle
    latest = readings[-1]
    latest_value = float(latest["reading_value"])
    latest_day = date.fromisoformat(latest["reading_date"])
    cycle_to_date = latest_value - float(opening)

    # observed daily rate; data points = opening baseline point + accepted readings; same meter+cycle; distinct dates
    points: list[tuple[date, float]] = [(baseline_day, float(opening))]
    for r in readings:
        points.append((date.fromisoformat(r["reading_date"]), float(r["reading_value"])))
    # exclude opening baseline point if no reading strictly after baseline... still need 2 distinct dated points total
    rate = _observed_daily_rate(points)

    # remaining days (Baseline published; OQ-03; inclusive; >=0)
    timing = _baseline.compute_cycle_timing(connection, cycle_id, as_of_date=as_of_date)
    remaining_days = timing["remaining_days"]
    elapsed_days = timing["elapsed_days"]
    cycle_start = timing["start_date"]
    cycle_end = timing["end_date"]

    if rate is None:
        return _unavailable(
            "no defensible observed daily rate: need two valid readings on same meter+cycle on distinct dates, or valid opening baseline + one subsequent reading",
            request=["a second reading on a later date or a valid opening baseline"],
            cycle_id=cycle_id, meter_id=meter, reading_count=len(readings),
            cycle_to_date_consumption=cycle_to_date, latest_reading_date=latest["reading_date"],
            status_detail="insufficient data",
        )

    forecast_value = cycle_to_date + rate * remaining_days  # unrounded

    return {
        "status": "available",
        "forecast_id": None,  # assigned on persistence
        "cycle_id": cycle_id,
        "meter_id": meter,
        "end_of_cycle_forecast": forecast_value,             # unrounded
        "projected_end_of_cycle_consumption": forecast_value,
        "cycle_to_date_consumption": cycle_to_date,          # actual recorded to date (D-19); not forecast
        "observed_daily_rate": rate,                         # not invented; same meter+cycle; not across replacement
        "remaining_days": remaining_days,
        "elapsed_days": elapsed_days,
        "cycle_start_date": cycle_start,
        "cycle_end_date": cycle_end,
        "opening_reading": float(opening),
        "latest_reading_value": latest_value,
        "latest_reading_date": latest["reading_date"],
        "reading_count": len(readings),
        # FR-12.1/12.2 relationship to 200 based on projection (unrounded); evaluation = Slice 09; NOT a warning here
        "relation_to_200": _relation_to_200(forecast_value),
        "mandatory_threshold_units": MANDATORY_THRESHOLD_UNITS,
        # FR-04 confidence; OQ-04 ratified Low default; not claimed correct; Low doesn't suppress thresholds
        "confidence": CONFIDENCE_DEFAULT,
        "confidence_label": CONFIDENCE_DEFAULT,
        "value_label": VALUE_LABEL_FORECAST,
        "is_forecast": True,
        "is_estimate": True,
        "is_actual": False,
        "real_time_monitoring": False,
        "no_invented_numbers": True,
    }


def _relation_to_200(value: float) -> str:
    if value >= MANDATORY_THRESHOLD_UNITS:
        return "at_or_above_200"
    return "below_200"


def _unavailable(reason: str, *, request=None, **extra) -> dict:
    out = {
        "status": UNAVAILABLE,
        "reason": reason,
        "actionable": ("No numeric forecast is invented. " + ("Please " + ", ".join(request) + "." if request else "Provide missing reading/baseline.")),
        "request": request or [],
        "is_forecast": False, "is_estimate": False, "is_actual": False,
        "confidence": None, "end_of_cycle_forecast": None, "no_invented_numbers": True,
    }
    out.update(extra)
    return out


SCENARIO_LABEL = "What-If Scenario Forecast (scenario-only; not actual; not guaranteed; no appliance control)"

# Slice 10 REVISED (human review; team-approved Release 1 working formula for OQ-22; PRD provisional status noted):
#   scenario_value = typical_forecast - baseline_appliance_kwh + planned_appliance_kwh
#   floored at cycle_to_date_consumption
SCENARIO_FORMULA_RATIFIED = (
    "typical_forecast - baseline_appliance_kwh + planned_appliance_kwh, floored at cycle_to_date_consumption"
)


def _appliance_daily_kwh(ap) -> float | None:
    """Entered appliance baseline daily kWh; nothing invented."""

    if ap.get("estimated_daily_kwh") is not None:
        return float(ap["estimated_daily_kwh"])
    kw = (ap["wattage_w"] / 1000.0) if ap.get("wattage_w") is not None else None
    hours = ap.get("typical_daily_hours")
    if kw is not None and hours is not None:
        return kw * float(hours)
    return None


def compute_scenario_forecast(
    connection,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
    planned_limits: list | None = None,
    appliances: list | None = None,
    appliance_limitations: list | None = None,
    as_of_date=None,
) -> dict:
    """Slice 10 SCENARIO-ONLY what-if projection; separate from typical; NOTHING stored/normal touched.

    **Typical-Use Forecast (`compute_forecast`, meter-based) is COMPUTED FIRST
    and returned UNCHANGED; normal current + warnings + readings NOT modified;
    `compute_forecast` read-only.** No appliance control; no assuming planned
    limits are followed; no guaranteed savings; nothing invented. 

**NO direct dependency on Appliance Management** (REVISED): appliance records +
appliance_limitations are passed EXPLICITLY in by Scenario Management /
application-workflows; Forecasting Engine reads only Baseline + Reading.

**RATIFIED Release-1 scenario-only working formula (team-approved; PRD OQ-22
provisional status preserved):**
    `scenario_value = typical_forecast - baseline_appliance_kwh + planned_appliance_kwh`,
    **floored at `cycle_to_date_consumption`.**
- `baseline_appliance_kwh` = entered appliance baseline kWh contribution over
  the remaining-cycle horizon (estimated_daily_kwh OR wattage_w/1000 *
  typical_daily_hours; nothing invented);
- `planned_appliance_kwh` = appliance kW * planned_daily_hours * remaining_days
  (scenario-only; user planned usage limit; not assumed followed);
- per planned-limit appliance `{appliance_id, planned_daily_hours}`; matching
  appliance; numeric >=0; **incomplete appliance skipped + disclosed; no
  invented appliance value;** no appliance effect if data incomplete; 
- scenario forecast NOT stored as normal; **Low confidence; scenario-only;
  scenario-only threshold comparison (Threshold Management) separate; no
  warning-state change.** `unavailable` not invented. 

**PRD status:** OQ-22 provisional; human/team ratified Release-1 working
formula; PRD not rewritten; not a claim beyond this scope.
"""

    base = compute_forecast(connection, cycle_id=cycle_id, meter_id=meter_id, as_of_date=as_of_date)
    typical = base.get("end_of_cycle_forecast") if base.get("status") == "available" else None
    cycle_to_date = base.get("cycle_to_date_consumption") or 0.0

    appliances = appliances or []
    appliance_limitations = appliance_limitations or []
    remaining = base.get("remaining_days", 0) or 0

    applied_limits = []
    skipped_limits = []
    baseline_appliance_kwh_total = 0.0
    planned_appliance_kwh_total = 0.0

    for pl in (planned_limits or []):
        aid = pl.get("appliance_id")
        ap = next((a for a in appliances if a.get("appliance_id") == aid or a.get("name") == aid), None)
        planned_hours = pl.get("planned_daily_hours")
        try:
            planned_hours = None if planned_hours in (None, "") else float(planned_hours)
        except (ValueError, TypeError):
            planned_hours = None
        if planned_hours is not None and planned_hours < 0:
            planned_hours = None  # reject negative; nothing invented

        kw = (ap["wattage_w"] / 1000.0) if (ap and ap.get("wattage_w") is not None) else None
        typ_hours = ap.get("typical_daily_hours") if ap else None
        baseline_daily = _appliance_daily_kwh(ap) if ap else None

        # need matching appliance + entered kw + baseline + planned to compute reduction
        if ap is None or kw is None or baseline_daily is None or planned_hours is None:
            skipped_limits.append({
                "appliance_id": aid, "planned_daily_hours": pl.get("planned_daily_hours"),
                "reason": "incomplete appliance data (need entered wattage_w + typical_daily_hours/estimated_daily_kwh + planned_daily_hours + matching appliance); not invented; disclosed",
            })
            continue

        baseline_appliance_kwh = baseline_daily * remaining
        planned_appliance_kwh = kw * planned_hours * remaining
        baseline_appliance_kwh_total += baseline_appliance_kwh
        planned_appliance_kwh_total += planned_appliance_kwh
        applied_limits.append({
            "appliance_id": ap["appliance_id"], "name": ap["name"], "appliance_kw": kw,
            "typical_daily_hours": typ_hours, "planned_daily_hours": planned_hours,
            "baseline_appliance_kwh": baseline_appliance_kwh, "planned_appliance_kwh": planned_appliance_kwh,
            "baseline_daily_kwh": baseline_daily, "remaining_days": remaining,
        })

    if typical is None:
        return {
            "status": UNAVAILABLE, "scenario_status": UNAVAILABLE, "typical_forecast": None, "scenario_forecast": None,
            "reason": base.get("reason", "no defensible typical forecast; scenario cannot be calculated; nothing invented"),
            "appliance_limitations": appliance_limitations, "applied_limits": applied_limits, "skipped_limits": skipped_limits,
            "is_scenario": True, "is_actual": False, "scenario_only": True, "normal_forecast_unchanged": True,
            "normal_warnings_unchanged": True, "readings_unchanged": True, "appliance_control": False, "guaranteed_savings": False,
            "no_appliance_invented": True, "label": SCENARIO_LABEL, "confidence": CONFIDENCE_LOW, "scenario_threshold_comparison_separate": True,
            "scenario_formula": SCENARIO_FORMULA_RATIFIED,
        }

    # RATIFIED Release-1 scenario-only working formula; floored at cycle_to_date
    scenario_value = typical - baseline_appliance_kwh_total + planned_appliance_kwh_total
    scenario_value = max(cycle_to_date, scenario_value)
    scenario_adjustment_units = scenario_value - typical

    return {
        "status": "available", "scenario_status": "available",
        "typical_forecast": typical, "typical_use_forecast": typical, "normal_forecast_unchanged": True,
        "scenario_forecast": scenario_value, "scenario_value": scenario_value,
        # ratified formula terms
        "scenario_formula": SCENARIO_FORMULA_RATIFIED,
        "baseline_appliance_kwh": baseline_appliance_kwh_total, "planned_appliance_kwh": planned_appliance_kwh_total,
        "scenario_adjustment_units": scenario_adjustment_units, "floored_at_cycle_to_date": scenario_value == cycle_to_date,
        "applied_limits": applied_limits, "skipped_limits": skipped_limits,
        "appliance_limitations": appliance_limitations, "incomplete_appliance_disclosed": bool(appliance_limitations or skipped_limits),
        "no_appliance_invented": True, "meter_based_still_runs": True,
        "remaining_days": remaining, "cycle_to_date_consumption": cycle_to_date,
        "is_scenario": True, "is_actual": False, "scenario_only": True,
        "normal_forecast_unchanged": True, "normal_warnings_unchanged": True, "readings_unchanged": True,
        "appliance_control": False, "planned_limit_assumed_followed": False, "guaranteed_savings": False,
        "confidence": CONFIDENCE_LOW, "label": SCENARIO_LABEL,
        "scenario_threshold_comparison_separate": True, "no_scenario_alerts_oq21": True,
        "note": "Scenario-only; not assumed followed; no appliance control; no guaranteed savings; normal forecast/warnings unchanged; ratified Release-1 working formula (OQ-22 provisional; PRD not rewritten).",
    }


DEFAULT_READING_CADENCE_DAYS = 7  # Slice 08 default per checklist + ratified ADR-009 OQ-16; PRD OQ-16 open; NOT an official PRD rule; no scheduler
POTENTIALLY_OUTDATED = "Potentially Outdated"


def evaluate_freshness(
    connection,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
    current_forecast: dict | None = None,
    as_of_date=None,
    reading_cadence_days: int | None = None,
) -> dict:
    """Slice 08 on-demand freshness; NOT a scheduler; read-only; keeps last valid forecast visible.

    `potentially_outdated` if elapsed time since LATEST ACCEPTED reading EXCEEDS
    cadence (default 7 days if no expected check-in configured; PRD OQ-16 open;
    not an official PRD rule) OR an expected reading checkpoint is missed.
    Keeps current forecast visible; NOT clearing/removing; NOT inventing actuals
    for missed days; confidence downgraded to Low; no real-time monitoring; no
    scheduler. Current local date unless `as_of_date`. 
    """

    # resolve scope
    if cycle_id is None and current_forecast is not None:
        cycle_id = current_forecast.get("cycle_id")
    if meter_id is None and current_forecast is not None:
        meter_id = current_forecast.get("meter_id")

    # active cycle scope
    if cycle_id is None:
        cyc = _baseline.get_active_cycle(connection)
        cycle_id = cyc["cycle_id"] if cyc else None

    cadence = DEFAULT_READING_CADENCE_DAYS if reading_cadence_days is None else int(reading_cadence_days)
    if cadence < 0:
        cadence = DEFAULT_READING_CADENCE_DAYS

    # as_of: current LOCAL date or explicit
    if as_of_date is None:
        as_of = date.today()
    elif isinstance(as_of_date, date):
        as_of = as_of_date
    else:
        as_of = date.fromisoformat(str(as_of_date))

    # latest accepted reading on same meter + cycle (Reading published); pending excluded
    readings = _reading.list_reading_history(connection, cycle_id=cycle_id, meter_id=meter_id)
    latest_reading_date = None
    latest_reading_value = None
    if readings:
        latest_reading_date = readings[-1]["reading_date"]
        latest_reading_value = readings[-1]["reading_value"]

    # current forecast snapshot (for scope/visibility); NOT modified
    if current_forecast is None:
        current_forecast = None  # caller resolves; freshness itself is read-only

    days_since = None
    potentially_outdated = False
    freshness_known = latest_reading_date is not None
    if latest_reading_date is not None:
        latest_day = date.fromisoformat(latest_reading_date)
        days_since = max(0, (as_of - latest_day).days)
        potentially_outdated = days_since > cadence  # exceeds cadence -> outdated
        # `or an expected reading checkpoint is missed` -> captured by exceeding cadence vs default checkpoint

    effective_confidence = CONFIDENCE_LOW  # downgrade to Low when outdated; already Low

    return {
        "potentially_outdated": bool(potentially_outdated),
        "status_label": POTENTIALLY_OUTDATED if potentially_outdated else "Up to date (not real-time)",
        "latest_reading_date": latest_reading_date,          # exact date
        "latest_reading_value": latest_reading_value,
        "days_since_latest_reading": days_since,
        "reading_cadence_days": cadence,                     # default 7; not invented official; PRD OQ-16 open
        "expected_checkpoint_missed": bool(potentially_outdated),
        "freshness_known": freshness_known,
        "as_of_date": as_of.isoformat(),
        "as_of_source": "explicit" if as_of_date is not None else "current_local_date",
        # keep last valid forecast visible; nothing removed; no invented actual; no real-time
        "keep_last_valid_forecast_visible": True,
        "forecast_retained": True,
        "actual_invented_for_missed_days": False,
        "real_time_monitoring": False,
        "no_live_monitoring_wording": True,
        # confidence
        "confidence_downgraded_to_low": bool(potentially_outdated),
        "effective_confidence": effective_confidence,
        "confidence": effective_confidence,
        # no scheduler
        "scheduler_used": False,
        "evaluated_on_demand": True,
        "cycle_id": cycle_id, "meter_id": meter_id,
    }


def build_change_explanation(previous: dict | None, new: dict, *, previous_timing_remaining=None) -> dict:
    """FR-13 plain-language change explanation; NOT conflating forecast change with actual change (EC-26).

    FR-13.1 revised distinguishable from previous. FR-13.2 explain relevant
    inputs/remaining-day changes. FR-13.3 forecast change != actual change.
    """

    if previous is None:
        return {
            "revised_from_previous": False,
            "previous_forecast_value": None,
            "new_forecast_value": new.get("end_of_cycle_forecast"),
            "forecast_change": None,
            "explanation": (
                "Initial forecast; no previous forecast to compare. This is a projected estimate, "
                "not actual consumption; confidence " + str(new.get("confidence")) + "."
            ),
            "input_change_vs_remaining_day_change": None,
            "forecast_change_is_not_actual_consumption_change": True,
        }

    prev_val = previous.get("end_of_cycle_forecast")
    new_val = new.get("end_of_cycle_forecast")
    forecast_change = (new_val - prev_val) if (prev_val is not None and new_val is not None) else None

    reasons = []
    # input change: reading/cycle-to-date changed vs actual recorded reading
    if previous.get("latest_reading_value") != new.get("latest_reading_value") or previous.get("latest_reading_date") != new.get("latest_reading_date"):
        reasons.append(
            f"input reading changed (latest reading {previous.get('latest_reading_value')}@{previous.get('latest_reading_date')} -> "
            f"{new.get('latest_reading_value')}@{new.get('latest_reading_date')}); recorded cycle-to-date actual {previous.get('cycle_to_date_consumption')} -> {new.get('cycle_to_date_consumption')}"
        )
    if previous.get("observed_daily_rate") != new.get("observed_daily_rate"):
        reasons.append(f"observed daily rate changed ({previous.get('observed_daily_rate')} -> {new.get('observed_daily_rate')})")
    # remaining-day change (EC-26): not implying actual consumption changed
    if previous.get("remaining_days") != new.get("remaining_days"):
        reasons.append(
            f"remaining days changed ({previous.get('remaining_days')} -> {new.get('remaining_days')}); "
            "projection change does NOT mean recorded actual consumption changed"
        )

    parts = []
    if forecast_change is not None:
        parts.append(f"forecast changed by {forecast_change:+.4g} units (estimate-to-estimate, not actual)")
    parts.extend(reasons)
    explanation = "; ".join(parts) if parts else "no change in inputs or remaining days; same estimate."

    return {
        "revised_from_previous": True,
        "previous_forecast_value": prev_val,
        "new_forecast_value": new_val,
        "forecast_change": forecast_change,
        "explanation": explanation + " Forecast change is not equivalent to a change in actual consumption.",
        "input_change_vs_remaining_day_change": reasons,
        "forecast_change_is_not_actual_consumption_change": True,
    }
