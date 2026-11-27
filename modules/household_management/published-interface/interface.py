"""Published interface — Household Management.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns household-level information and context, including the monthly consumption
target value (D-16, FR-17, ASR-12). Does NOT own readings, baselines, forecasts,
tariff rules, thresholds, or warning states, and does NOT compute target progress.
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "household_management"
DISPLAY_NAME = "Household Management"

RESPONSIBILITY = (
    "Household-level information and context; the monthly consumption target "
    "value (D-16). Does not own readings, baselines, forecasts or tariff rules, "
    "and does not compute target progress from readings."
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
        "published_interface": "modules.household_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": True,
    }
