"""Published interface — Scenario Management.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns user-created what-if scenarios, planned usage limits and saved scenario
results. Scenario Management requests calculations from Forecasting Engine
through its published interface; scenario results remain separate from actual
readings, normal forecasts and normal warning states (ADR-002, BR-16).
Scenario-only threshold comparison must not alter normal warning states.
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "scenario_management"
DISPLAY_NAME = "Scenario Management"

RESPONSIBILITY = (
    "User-created what-if scenarios, planned usage limits and saved scenario "
    "results; requests calculations from Forecasting Engine; scenario results "
    "separate from actuals, normal forecasts and normal warning states."
)

OWNED_TABLES: tuple[str, ...] = ()  # Slice 01: no owned domain tables yet.
PERSISTENCE_STATUS = "No owned domain tables in Slice 01; schema hook reserved."

DEPENDS_ON = ("forecasting_engine",)  # published interface only


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB. Slice 01 no-op."""

    return None


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.scenario_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "depends_on": list(DEPENDS_ON),
        "slice01_scaffold": True,
    }
