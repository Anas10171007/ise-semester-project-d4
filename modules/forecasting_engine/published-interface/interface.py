"""Published interface — Forecasting Engine.

Cross-module access goes through this file only; ``internal/`` is private.
Owns forecast calculations, current forecast results, confidence and potentially
outdated forecast status. Does NOT own historical forecast records (History
Management), billing tariffs (Billing Information), scenarios (Scenario
Management) or normal warning state (Threshold Management). Forecasting must not
depend on tariff availability. Scenario calculations requested by Scenario
Management stay separate from normal forecasts/warnings (BR-16; Slice 10).

Slice 07 implements (FR-04, FR-11.2–11.4, FR-12, FR-13, FR-11.3, BR-06, BR-12;
ADR-008; EC-01, EC-25, EC-26, EC-41, EC-47; OQ-17 + OQ-04 ratified per
ADR-009; PRD OQ-17/OQ-04/OQ-16 remain open; nothing invented; no accuracy claim):

- `compute_forecast(...)`: NOT stored; returns `unavailable` w/o inventing;
- `get_current_forecast`, `set_current_forecast`, `initialize_schema`;
- `build_change_explanation` (FR-13; no conflating forecast vs actual; EC-26);
- **not actual readings; clearly estimate; not real-time monitoring; no scheduler.**
- **NOT in Slice 07:** thresholds (Slice 09); outdated freshness (Slice 08);
  scenario (Slice 10). **ADR-008 atomic handoff coordinated by app-workflows.**
"""

from __future__ import annotations

import sqlite3

from modules.forecasting_engine.internal import engine as _engine
from modules.forecasting_engine.internal import repository as _repo

MODULE_NAME = "forecasting_engine"
DISPLAY_NAME = "Forecasting Engine"

RESPONSIBILITY = (
    "Forecast calculations, current forecast results, confidence and potentially "
    "outdated status. Does not own historical forecast records, billing tariff "
    "information, scenario definitions or normal warning state."
)

OWNED_TABLES: tuple[str, ...] = (_repo.CURRENT_TABLE,)
PERSISTENCE_STATUS = (
    "Slice 07: owns forecast_current; only forecasts that become current stored; "
    "no intermediate/failed; history=History Management; atomic ADR-008."
)

CONFIDENCE_LABELS = (_engine.CONFIDENCE_LOW, _engine.CONFIDENCE_MEDIUM, _engine.CONFIDENCE_HIGH)
CONFIDENCE_DEFAULT = _engine.CONFIDENCE_DEFAULT
UNAVAILABLE = _engine.UNAVAILABLE
VALUE_LABEL_FORECAST = _engine.VALUE_LABEL_FORECAST
CALCULATION_RULE = "end_of_cycle_forecast = cycle_to_date_consumption + observed_daily_rate * remaining_days"


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables (idempotent)."""

    _repo.initialize_schema(connection)


def compute_forecast(connection: sqlite3.Connection, *, cycle_id: str | None = None, meter_id: str | None = None, as_of_date=None) -> dict:
    """Compute a forecast PROPOSAL (not stored). `unavailable` w/o inventing (FR-11.3, EC-01, EC-41, EC-47). `as_of_date` pins remaining-days; default local today."""

    return _engine.compute_forecast(connection, cycle_id=cycle_id, meter_id=meter_id, as_of_date=as_of_date)


def get_current_forecast(connection: sqlite3.Connection, *, cycle_id: str | None = None, meter_id: str | None = None) -> dict | None:
    return _repo.get_current_forecast(connection, cycle_id=cycle_id, meter_id=meter_id)


def set_current_forecast(connection: sqlite3.Connection, *, proposal: dict, forecast_id: str | None = None) -> dict:
    """Write current; caller (app-workflows) wraps in ONE transaction with history archive (ADR-008). Not committed here."""

    return _repo.set_current_forecast(connection, proposal=proposal, forecast_id=forecast_id)


def build_change_explanation(previous: dict | None, new: dict) -> dict:
    """FR-13 plain-language change explanation; no conflation forecast vs actual (EC-26)."""

    return _engine.build_change_explanation(previous, new)


def compute_scenario_forecast(
    connection: sqlite3.Connection,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
    planned_limits: list | None = None,
    appliances: list | None = None,
    appliance_limitations: list | None = None,
    as_of_date=None,
) -> dict:
    """Slice 10 scenario-only what-if; called by Scenario Management; typical + normal UNCHANGED; not stored normal; no appliance control.

    **REVISED:** NO direct dependency on Appliance Management; `appliances` +
    `appliance_limitations` passed EXPLICITLY in. **Ratified Release-1 working
    formula (OQ-22 provisional; PRD not rewritten):** `typical_forecast -
    baseline_appliance_kwh + planned_appliance_kwh`, floored at
    `cycle_to_date_consumption`. scenario-only threshold comparison lives in
    **Threshold Management** (not here)."""

    return _engine.compute_scenario_forecast(
        connection, cycle_id=cycle_id, meter_id=meter_id, planned_limits=planned_limits,
        appliances=appliances, appliance_limitations=appliance_limitations, as_of_date=as_of_date,
    )


def evaluate_freshness(
    connection: sqlite3.Connection,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
    current_forecast: dict | None = None,
    as_of_date=None,
    reading_cadence_days: int | None = None,
) -> dict:
    """Slice 08 on-demand freshness; no scheduler; read-only; keeps last valid forecast visible; no invented actual; Low."""

    return _engine.evaluate_freshness(
        connection, cycle_id=cycle_id, meter_id=meter_id, current_forecast=current_forecast,
        as_of_date=as_of_date, reading_cadence_days=reading_cadence_days,
    )


DEFAULT_READING_CADENCE_DAYS = _engine.DEFAULT_READING_CADENCE_DAYS
POTENTIALLY_OUTDATED = _engine.POTENTIALLY_OUTDATED


def status() -> dict:
    return {
        "module": MODULE_NAME, "display_name": DISPLAY_NAME, "wired_in_process": True,
        "published_interface": "modules.forecasting_engine.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES), "slice01_scaffold": False, "slice07_implemented": True,
    }
