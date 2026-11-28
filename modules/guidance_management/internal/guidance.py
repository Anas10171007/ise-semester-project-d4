"""Guidance Management — user-facing explanations & consumption guidance (PRIVATE).

Slice 11 (FR-14.1/14.2/14.3/14.4, FR-08?no, FR-14; BR-05/06/16; CON-07;
EC-27/28/29/30/46; OQ-24 working per ratified ADR-009; PRD OQ-24 open):

- **STATELESS; owns NO DB tables; no persistence added** (architecture.md §7);
- actionable, **non-prescriptive** guidance when a threshold warning is triggered
  (FR-14, EC-46); 
- **highlight top energy-consuming ENTERED appliances** (not invented; appliance
  data passed in / via Appliance published); OR general conservation steps +
  **prompt to enter current reading / appliances when data insufficient (EC-30)**;
- disclose limitation when insufficient; 
- **no guarantee of savings or threshold avoidance; no assuming planned usage
  followed; no appliance control; no real-time monitoring; no unverified billing
  claims;** 
- **does NOT independently change forecast confidence/status, readings, forecasts
  or warning states;** cannot alter Threshold; not a Forecasting input. 
"""

from __future__ import annotations

NO_INVENTED = "no appliance data invented; incomplete disclosed"

GENERAL_GUIDANCE = [
    "Enter a current meter reading to refine the estimate.",
    "Consider reducing discretionary appliance use where convenient.",
    "Check high-use appliances where appliance information is available.",
    "Review appliance information if incomplete; nothing is invented.",
    "These are non-prescriptive suggestions, not guarantees.",
]


def _appliance_daily_kwh(ap) -> float | None:
    if ap.get("estimated_daily_kwh") is not None:
        return float(ap["estimated_daily_kwh"])
    kw = (ap["wattage_w"] / 1000.0) if ap.get("wattage_w") is not None else None
    hours = ap.get("typical_daily_hours")
    if kw is not None and hours is not None:
        return kw * float(hours)
    return None


def generate_guidance(
    *,
    threshold_warning_triggered: bool,
    appliances: list | None = None,
    appliance_limitations: list | None = None,
    latest_reading_available: bool = True,
    consumption_available: bool = True,
) -> dict:
    """FR-14 guidance when a threshold warning is triggered. Non-prescriptive; no invented; no state change; no persistence."""

    appliances = appliances or []
    appliance_limitations = appliance_limitations or []

    if not threshold_warning_triggered:
        return {
            "guidance_triggered": False, "guidance": [], "top_appliances": [],
            "note": "Guidance is provided alongside a triggered threshold warning (FR-14).",
            "non_prescriptive": True, "guaranteed_savings": False, "guaranteed_threshold_avoidance": False,
            "appliance_control": False, "no_invented": True, "no_unverified_billing_claims": True,
            "does_not_change_forecast_confidence_status": True, "does_not_change_warnings": True, "does_not_change_readings": True,
            "no_persistence": True,
        }

    # top energy-consuming ENTERED appliances (ranked by entered daily kWh; incomplete not invented)
    scored = []
    for a in appliances:
        kwh = _appliance_daily_kwh(a)
        if kwh is not None:
            scored.append((kwh, a["name"], a["appliance_id"]))
    scored.sort(reverse=True)
    top = [{"name": name, "appliance_id": aid, "estimated_daily_kwh": round(kwh, 4), "entered": True}
           for kwh, name, aid in scored[:5]]

    guidance = []
    insufficient = False

    if top:
        guidance.append(
            "Top energy-consuming entered appliances (entered data; not invented): "
            + ", ".join(t["name"] for t in top)
            + ". Consider whether reducing usage where convenient is appropriate; no guarantee."
        )
    if appliance_limitations or not appliances:
        insufficient = True
        guidance.append(
            "Appliance information is incomplete or missing; top-appliance personalization is limited; "
            "no appliance data is invented. Consider entering appliance details."
        )
    if not latest_reading_available or not consumption_available:
        insufficient = True
        guidance.append("Enter a current reading to improve the estimate; no consumption is invented for missing readings.")
    # general conservation steps
    guidance.append("Reduce discretionary usage where convenient; no appliance control; planned limits not assumed followed.")
    guidance.append("This guidance does not guarantee threshold avoidance, savings, or any outcome.")

    if not top and not appliances:
        guidance = GENERAL_GUIDANCE + [
            "Provide a current reading and appliance information to enable personalized suggestions (EC-30).",
            "No appliance data is available; general non-prescriptive suggestions shown; no invented figures.",
        ]
        insufficient = True

    return {
        "guidance_triggered": True,
        "guidance": guidance,
        "top_appliances": top,
        "insufficient_information_disclosed": bool(insufficient),
        "non_prescriptive": True, "guaranteed_savings": False, "guaranteed_threshold_avoidance": False,
        "appliance_control": False, "planned_limit_assumed_followed": False, "real_time_monitoring": False,
        "no_invented": True, "no_unverified_billing_claims": True,
        "does_not_change_forecast_confidence_status": True, "does_not_change_warnings": True, "does_not_change_readings": True,
        "no_persistence": True,
    }
