"""Published interface — Threshold Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns threshold configuration/evaluation and NORMAL warning states (in-app only).
The mandatory 200-unit threshold cannot be removed or disabled (BR-05, FR-03.4).
Normal warning states are separate from scenario-only indications (BR-16).
Scenario-only threshold comparison must not alter normal warning states.
Does NOT own the monthly consumption target (Household Management, D-16, ASR-12).
No external notifications (BR-20).

Slice 03 adds ONLY BR-18: `reset_cycle_warnings` + `get_warning_states` +
`are_all_armed`, owning minimal `threshold_warning_state`. Starting a new cycle
resets cycle-specific trigger states to `armed` while preserving configured
threshold values (none added yet). FULL Threshold Management — defaults
150/170/190 + non-removable mandatory 200, custom-threshold CRUD + validation,
unrounded `>=` evaluation, armed/triggered lifecycle, consolidated warning,
dismissal, re-arming, in-app rendering — is **Slice 09**, NOT built here.
"""

from __future__ import annotations

import sqlite3

from modules.threshold_management.internal import repository as _repo

MODULE_NAME = "threshold_management"
DISPLAY_NAME = "Threshold Management"

RESPONSIBILITY = (
    "Threshold configuration/evaluation and normal warning states; mandatory "
    "200-unit threshold; in-app only. Separate from scenario-only indications "
    "and from the Household-owned monthly target."
)

OWNED_TABLES: tuple[str, ...] = (_repo.WARNING_STATE_TABLE,)
PERSISTENCE_STATUS = (
    "Slice 03: owns threshold_warning_state (cycle-specific armed/triggered reset; "
    "BR-18); configured-threshold CRUD + mandatory-200 = Slice 09."
)

STATE_ARMED = _repo.STATE_ARMED
STATE_TRIGGERED = _repo.STATE_TRIGGERED


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB (idempotent)."""

    _repo.initialize_schema(connection)


def reset_cycle_warnings(connection: sqlite3.Connection, cycle_id: str) -> dict:
    """BR-18: reset cycle-specific warning trigger states to `armed`; preserve configured thresholds."""

    return _repo.reset_cycle_warnings(connection, cycle_id)


def are_all_armed(connection: sqlite3.Connection, cycle_id: str) -> bool:
    return _repo.are_all_armed(connection, cycle_id)


def get_warning_states(connection: sqlite3.Connection, cycle_id: str) -> list[dict]:
    return _repo.get_warning_states(connection, cycle_id)


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.threshold_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": False,
        "slice03_implemented": "BR-18 reset_cycle_warnings only; full thresholds Slice 09",
    }
