"""Published interface — Forecasting Engine.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns forecast calculations, current forecast results, confidence and potentially
outdated forecast status. Does NOT own historical forecast records, billing
tariff information, scenario definitions or normal warning state. Forecasting
must not depend on tariff availability. Scenario calculations requested by
Scenario Management stay separate from normal forecasts (ADR-002, BR-16).
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "forecasting_engine"
DISPLAY_NAME = "Forecasting Engine"

RESPONSIBILITY = (
    "Forecast calculations, current forecast results, confidence and potentially "
    "outdated status. Does not own historical forecast records, billing tariff "
    "information, scenario definitions or normal warning state."
)

OWNED_TABLES: tuple[str, ...] = ()  # Slice 01: no owned domain tables yet.
PERSISTENCE_STATUS = "No owned domain tables in Slice 01; schema hook reserved."


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB. Slice 01 no-op."""

    return None


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.forecasting_engine.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": True,
    }
