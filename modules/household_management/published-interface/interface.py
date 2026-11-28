"""Published interface — Household Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns household-level information and context, including the monthly consumption
target value (D-16, FR-17, ASR-12 — target added in Slice 12, NOT Slice 02).
Does NOT own readings, baselines, forecasts, tariff rules, thresholds, warning
states, or provider selection (Billing Information owns provider; ADR-002), and
does NOT compute target progress.

Slice 02 adds: Household Management `internal/` repository + published
interface; single local household; OPTIONAL `household_label` persistence;
reuse across cycles (FR-07.1/FR-07.2); NOTHING carried over for readings or
billing dates (FR-07.3); no meter readings or billing dates stored here.
"""

from __future__ import annotations

import sqlite3

from modules.household_management.internal import repository as _repo

MODULE_NAME = "household_management"
DISPLAY_NAME = "Household Management"

RESPONSIBILITY = (
    "Household-level information and context; the monthly consumption target "
    "value (D-16). Does not own readings, baselines, forecasts or tariff rules, "
    "and does not compute target progress from readings."
)

OWNED_TABLES: tuple[str, ...] = (_repo.TABLE,)  # household_profile
PERSISTENCE_STATUS = (
    "Slice 02: owns household_profile (single local household; optional label; "
    "no readings/billing dates; monthly target added Slice 12)."
)

# FR-07.3 — never carried over from a previous cycle:
NOT_CARRIED_OVER_FROM_PREVIOUS_CYCLE = (
    "meter_reading", "reading_value", "reading_date",
    "billing_start_date", "billing_end_date", "start_date", "end_date",
    "cycle_baseline", "opening_reading",
)


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB (idempotent)."""

    _repo.initialize_schema(connection)


def get_profile(connection: sqlite3.Connection) -> dict:
    """Return saved common household details (Slice 02: optional label only)."""

    return _repo.get_profile(connection)


def get_household_label(connection: sqlite3.Connection) -> str:
    return _repo.get_profile(connection)["household_label"]


def set_household_label(connection: sqlite3.Connection, household_label: str | None) -> dict:
    """Persist optional household label. Blank label allowed; never blocks (FR-07)."""

    return _repo.set_household_label(connection, household_label)


def get_monthly_target(connection: sqlite3.Connection) -> float | None:
    """FR-17 monthly target owned by Household Management (D-16); not Threshold; None if unset."""

    return _repo.get_monthly_target(connection)


def set_monthly_target(connection: sqlite3.Connection, value) -> dict:
    """Create/edit monthly target (D-17); validate D-29 (>0,<200,<=1 decimal); persists across cycles (D-18); no history; no threshold/forecast/warning change."""

    return _repo.set_monthly_target(connection, value)


def clear_monthly_target(connection: sqlite3.Connection) -> dict:
    """Remove monthly target at any time (D-17); no history; nothing else changed."""

    return _repo.clear_monthly_target(connection)


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.household_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": False,
        "slice02_implemented": True,
    }
