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
