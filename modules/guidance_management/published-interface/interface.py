"""Published interface — Guidance Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns user-facing explanations and consumption guidance. Does NOT independently
alter forecast confidence/status, readings, forecasts, or warning states.
**STATELESS; no DB tables; no persistence added** (architecture.md §7; no
Guidance persistence approved).

Slice 11 implements (FR-14.1/14.2/14.3/14.4, FR-14; BR-05/06/16; CON-07;
EC-27/28/29/30/46; OQ-24 working per ratified ADR-009; PRD OQ-24 open):
- actionable non-prescriptive guidance when threshold warning triggered;
- top energy-consuming ENTERED appliances (not invented) or general steps +
  prompt to enter current reading/appliances when insufficient (EC-30);
- disclose limitation; no guaranteed savings/avoidance; no assuming planned
  limits followed; no appliance control; no real-time; no unverified billing;
- no confidence/status/warning/reading change; no persistence.
"""

from __future__ import annotations

from modules.guidance_management.internal import guidance as _guidance

MODULE_NAME = "guidance_management"
DISPLAY_NAME = "Guidance Management"

RESPONSIBILITY = (
    "User-facing explanations and consumption guidance; does not independently "
    "alter forecast confidence/status, readings, forecasts or warning states."
)

OWNED_TABLES: tuple[str, ...] = ()  # stateless; no persistence added
PERSISTENCE_STATUS = "STATELESS; no DB tables; no persistence added (architecture.md §7)."


def initialize_schema(connection) -> None:
    """No-op: Guidance Management owns no tables; persistence not added."""

    return None


def generate_guidance(
    *,
    threshold_warning_triggered: bool,
    appliances: list | None = None,
    appliance_limitations: list | None = None,
    latest_reading_available: bool = True,
    consumption_available: bool = True,
) -> dict:
    """FR-14 non-prescriptive guidance; no persistence; no state change; no invented; no unverified claims."""

    return _guidance.generate_guidance(
        threshold_warning_triggered=threshold_warning_triggered,
        appliances=appliances, appliance_limitations=appliance_limitations,
        latest_reading_available=latest_reading_available, consumption_available=consumption_available,
    )


def status() -> dict:
    return {"module": MODULE_NAME, "display_name": DISPLAY_NAME, "wired_in_process": True,
            "published_interface": "modules.guidance_management.published-interface/interface.py",
            "owned_tables": [], "stateless": True, "no_persistence_added": True, "slice01_scaffold": False, "slice11_implemented": True}
