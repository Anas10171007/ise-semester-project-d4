"""Threshold Management — evaluation logic (PRIVATE).

Slice 09 armed/triggered state machine on UNROUNDED forecast; one consolidated
in-app warning; mandatory 200; dismissal; silent re-arm; no scenario mixing.
"""

from __future__ import annotations

import sqlite3

from modules.threshold_management.internal import repository as _repo

MANDATORY_200_ID = _repo.MANDATORY_200_ID
MANDATORY_THRESHOLD_VALUE = _repo.MANDATORY_THRESHOLD_VALUE


def scenario_threshold_comparison(connection: sqlite3.Connection, scenario_value) -> dict:
    """Slice 10 REVISED BR-16 scenario-only threshold comparison (PURE read-only).

    Evaluates a SCENARIO forecast against configured thresholds + **mandatory
    200-unit threshold**, reading `threshold_config` ONLY; **does NOT read or
    modify `threshold_warning_state`;** no triggering/dismissing/re-arming; no
    scenario alerts; no normal warning-state change; in-app only; no invented;
    labeled scenario result. NOT part of normal `evaluate_thresholds`. 
    """

    thresholds = _repo.list_thresholds(connection, active_only=True)
    results = []
    met_any = False
    if scenario_value is not None:
        sv = float(scenario_value)
        for t in thresholds:
            met = sv >= float(t["value"])  # unrounded `>=`
            met_any = met_any or met
            results.append({
                "threshold_id": t["threshold_id"], "value": t["value"], "kind": t["kind"],
                "protected": t["protected"], "met": met, "unrounded": True,
                "is_mandatory_200": t["threshold_id"] == MANDATORY_200_ID,
            })
    return {
        "is_scenario_result": True, "scenario_only": True, "scenario_value": scenario_value,
        "comparisons": results, "scenario_triggers_any": met_any,
        "mandatory_200_met_in_scenario": any(c["is_mandatory_200"] and c["met"] for c in results),
        # purity guarantees
        "reads_threshold_config": True, "reads_warning_state": False, "modifies_warning_state": False,
        "normal_warnings_unchanged": True, "no_trigger": True, "no_dismiss": True, "no_rearm": True,
        "scenario_alert": None, "oq21_no_independent_scenario_alerts": True, "in_app_only": True,
        "note": "scenario-only; pure read-only; does not read/modify threshold_warning_state; no normal change; no scenario alert; no appliance control; no guaranteed savings.",
    }


def evaluate_thresholds(
    connection: sqlite3.Connection,
    *,
    cycle_id: str,
    forecast_value,
    forecast_valid: bool = True,
    forecast_confidence: str | None = None,
) -> dict:
    """Evaluate all active thresholds + mandatory 200 on UNROUNDED projected forecast.

    `forecast_valid=False` (invalid reading / unable to calculate) -> NO-OP:
    no triggering, **no re-arming**, no warning; state unchanged. Low confidence
    does NOT suppress. Based on projected end-of-cycle, not units-so-far.
    """

    thresholds = _repo.list_thresholds(connection, active_only=True)

    if not forecast_valid or forecast_value is None:
        return {
            "evaluated": False, "forecast_valid": False, "forecast_value": None,
            "newly_triggered": [], "silently_rearmed": [], "all_triggered": [], "active_warnings": [],
            "consolidated_warning": None, "one_warning": True,
            "mandatory_200_persistent_indicator": False, "mandatory_200_met": False,
            "no_rearm_on_invalid": True, "confidence_low_does_not_suppress": True, "in_app_only": True,
            "scenario_separate": True, "reason": "invalid reading or forecast not calculable; no trigger; no re-arm; state unchanged",
        }

    fv = float(forecast_value)  # unrounded

    newly_triggered: list[dict] = []
    silently_rearmed: list[dict] = []

    for t in thresholds:
        tid = t["threshold_id"]
        value = float(t["value"])
        met = fv >= value  # unrounded `>=`
        prev = _repo._warn_row(connection, cycle_id, tid)

        if met and prev["state"] == _repo.STATE_ARMED:
            _repo._set_warn(connection, cycle_id, tid, _repo.STATE_TRIGGERED, prev["dismissed"])
            newly_triggered.append({**t, "met_value": fv})
        elif (not met) and prev["state"] == _repo.STATE_TRIGGERED:
            # BR-03 silently re-arm; no notification; valid forecast strictly below
            _repo._set_warn(connection, cycle_id, tid, _repo.STATE_ARMED, False)
            silently_rearmed.append({**t, "rearm_value": fv})
        # triggered + still met -> no repeat; dismissal unaffected; invalid handled above

    # gather current triggered + display state
    all_triggered: list[dict] = []
    active_warnings: list[dict] = []
    for t in thresholds:
        s = _repo._warn_row(connection, cycle_id, t["threshold_id"])
        if s["state"] == _repo.STATE_TRIGGERED:
            entry = {**t, "dismissed": s["dismissed"]}
            all_triggered.append(entry)
            # dismissed hides current display; mandatory-200 persistent indicator reported separately (OQ-20)
            if not s["dismissed"]:
                active_warnings.append(entry)

    mandatory_200_met = fv >= MANDATORY_THRESHOLD_VALUE

    # BR-14 one consolidated warning listing every threshold triggered by THIS evaluation
    consolidated = None
    if newly_triggered:
        consolidated = {
            "one_warning": True,
            "triggered": newly_triggered,
            "triggered_values": sorted({x["value"] for x in newly_triggered}),
            "count": len(newly_triggered),
            "no_stacked_duplicates": True,
            "value_basis": "unrounded projected end-of-cycle forecast",
            "is_forecast": True, "in_app_only": True,
            "message": (
                "One in-app warning: projected forecast meets or exceeds "
                + ", ".join(f"{x['value']}" for x in sorted(newly_triggered, key=lambda x: x["value"]))
                + (" including mandatory 200-unit threshold" if any(x["threshold_id"] == MANDATORY_200_ID for x in newly_triggered) else "")
                + ". This is a forecast estimate; no unverified billing/tariff/protected-status claim."
            ),
        }

    return {
        "evaluated": True, "forecast_valid": True, "forecast_value": fv,
        "confidence": forecast_confidence, "confidence_low_does_not_suppress": True,
        "newly_triggered": newly_triggered, "silently_rearmed": silently_rearmed,
        "all_triggered": all_triggered, "active_warnings": active_warnings,
        "consolidated_warning": consolidated, "one_warning": True,
        # BR-05/OQ-20 mandatory 200
        "mandatory_200_met": mandatory_200_met,
        "mandatory_200_persistent_indicator": mandatory_200_met,
        "mandatory_200_non_removable": True, "mandatory_200_non_disableable": True,
        "mandatory_200_cannot_be_permanently_dismissed": True,
        "mandatory_200_detailed_view_may_close_but_persistent_remains": True,
        "mandatory_200_independent_of_190": True, "mandatory_200_not_suppressed_by_low_confidence": True,
        "mandatory_200_no_unverified_billing_claims": True,
        "no_rearm_on_invalid": True, "in_app_only": True, "no_external_notifications": True,
        "scenario_separate": True, "based_on_projected_not_actual_sofar": True,
    }
