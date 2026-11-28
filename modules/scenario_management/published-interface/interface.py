"""Published interface — Scenario Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns user-created what-if scenarios, planned usage limits and saved scenario
results. **Scenario Management -> Forecasting Engine** through its published
interface for scenario calculation; scenario results remain SEPARATE from actual
readings, normal/typical forecasts and normal warning states (ADR-002, ADR-004,
BR-16). Scenario-only threshold comparison must NOT alter normal warning
states; OQ-21 no independent scenario alerts (ratified ADR-009; PRD open).
Planned usage limits affect only what-if; NOT assumed followed; NOT actual
consumption; NO appliance control; NO guaranteed savings (CON-07, FR-02.4).
Nothing invented. Scenario outputs NOT stored as normal.

Slice 10 implements `scenario` + `scenario_result`; `create_scenario`,
`list_scenarios`, `get_scenario`, `remove_scenario`, `save_result`,
`request_scenario_projection`, `scenario_threshold_comparison`, `initialize_schema`.
"""

from __future__ import annotations

import sqlite3

from modules.appliance_management import interface as _appliance
from modules.forecasting_engine import interface as _forecasting
from modules.scenario_management.internal import repository as _repo
from modules.threshold_management import interface as _threshold

MODULE_NAME = "scenario_management"
DISPLAY_NAME = "Scenario Management"

RESPONSIBILITY = (
    "User-created what-if scenarios, planned usage limits and saved scenario "
    "results; requests calculations from Forecasting Engine; scenario results "
    "separate from actuals, normal forecasts and normal warning states."
)

OWNED_TABLES: tuple[str, ...] = (_repo.SCENARIO_TABLE, _repo.RESULT_TABLE)
PERSISTENCE_STATUS = "Slice 10: owns scenario + scenario_result; scenario-only; no normal contamination."

DEPENDS_ON = ("forecasting_engine",)  # published interface only; no reverse


def initialize_schema(connection: sqlite3.Connection) -> None:
    _repo.initialize_schema(connection)


def create_scenario(connection, *, name, planned_limits=None, cycle_id=None, meter_id=None, notes=None, scenario_id=None) -> dict:
    return _repo.create_scenario(connection, name=name, planned_limits=planned_limits, cycle_id=cycle_id, meter_id=meter_id, notes=notes, scenario_id=scenario_id)


def list_scenarios(connection) -> list[dict]:
    return _repo.list_scenarios(connection)


def get_scenario(connection, scenario_id) -> dict | None:
    return _repo.get_scenario(connection, scenario_id)


def remove_scenario(connection, scenario_id) -> bool:
    return _repo.remove_scenario(connection, scenario_id)


def save_result(connection, *, scenario_id, result: dict, result_id=None) -> dict:
    return _repo.save_result(connection, scenario_id=scenario_id, result=result, result_id=result_id)


def request_scenario_projection(
    connection,
    *,
    scenario_id: str | None = None,
    cycle_id: str | None = None,
    meter_id: str | None = None,
    planned_limits: list | None = None,
    as_of_date=None,
) -> dict:
    """Request scenario projection from Forecasting Engine published; scenario-only; normal NOT touched.

    If `scenario_id` given, load saved scenario + planned limits. Otherwise use
    explicit planned_limits. Read-only re: normal forecast/warnings.
    """

    scenario = None
    if scenario_id is not None:
        scenario = get_scenario(connection, scenario_id)
        if scenario is None:
            raise ValueError(f"Unknown scenario {scenario_id!r}.")
        planned_limits = scenario["planned_limits"]
        cycle_id = cycle_id or scenario["cycle_id"]
        meter_id = meter_id or scenario["meter_id"]

    # REVISED: Scenario Management reads Appliance Management + passes appliance records + planned limits EXPLICITLY;
    # Forecasting Engine has NO direct dependency on Appliance Management.
    appliances = _appliance.list_appliances(connection)
    appliance_limitations = _appliance.appliance_limitations(connection)

    return _forecasting.compute_scenario_forecast(
        connection, cycle_id=cycle_id, meter_id=meter_id, planned_limits=planned_limits,
        appliances=appliances, appliance_limitations=appliance_limitations, as_of_date=as_of_date,
    )


def scenario_threshold_comparison(connection, scenario_value, *, scenario_only=True) -> dict:
    """BR-16 scenario-only threshold comparison; **Threshold Management** pure read-only (configured + mandatory 200; no `threshold_warning_state` read/modify; no normal change; no scenario alert)."""

    return _threshold.scenario_threshold_comparison(connection, scenario_value)


def status() -> dict:
    return {"module": MODULE_NAME, "display_name": DISPLAY_NAME, "wired_in_process": True,
            "published_interface": "modules.scenario_management.published-interface/interface.py",
            "owned_tables": list(OWNED_TABLES), "depends_on": list(DEPENDS_ON), "slice01_scaffold": False, "slice10_implemented": True}
