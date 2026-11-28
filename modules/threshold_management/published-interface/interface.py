"""Published interface — Threshold Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns threshold configuration/evaluation and NORMAL warning states (in-app only).
The mandatory 200-unit threshold cannot be removed or disabled (BR-05, FR-03.4).
Normal warning states are separate from scenario-only indications (BR-16);
scenario-only threshold comparison must NOT alter normal warning states.
Does NOT own the monthly consumption target (Household Management, D-16, ASR-12).
No external notifications (BR-20). 

Slice 09 implements (FR-03, FR-03.1/3.3/3.4/3.5; BR-01–BR-05, BR-13–BR-15,
BR-18, BR-20; EC-05/08/09/10/13/14/15/16/17/18/43; OQ-06/18/19/20 working per
ratified ADR-009; PRD OQ-06/18/19/20 remain open; nothing invented):

- `threshold_config` seeded **150/170/190 protected defaults** + **non-removable
  non-disableable mandatory 200**; **custom CRUD**; **positive numeric; reject
  blank/non-numeric/zero/negative; reject duplicate; no invented bound**; editing
  one doesn't reset others; removing custom stops warnings; protected can't be
  removed/disabled; 
- `evaluate_thresholds(cycle_id, forecast_value, forecast_valid=True, ...)`:
  **unrounded `>=`**; armed→triggered one warning; triggered+met no repeat;
  **silently re-arm when valid forecast strictly below; invalid/unable NOT
  re-arm;** first forecast meeting → warning (armed at cycle start; BR-18);
  **BR-14 one consolidated warning listing all triggered; no stacked dups;**
  **BR-15 dismissal hides display; doesn't re-arm; not re-shown while triggered;**
  **mandatory 200 after each valid recalc; independent of 190 + confidence;
  Low doesn't suppress; persistent in-app indicator (OQ-20); label forecast;
  no unverified billing/protected-status claims;** in-app only;
- `reset_cycle_warnings` (BR-18 slice-3 + slice-9; preserve configured thresholds);
- `list_thresholds`, `get_threshold`, `get_mandatory_200`, `add_custom_threshold`,
  `edit_custom_threshold`, `remove_custom_threshold`, `remove_threshold`,
  `disable_threshold`, `list_warning_states`, `get_warning_state`, `are_all_armed`,
  `dismiss_warning`, `initialize_schema`; no scenario contamination.
"""

from __future__ import annotations

import sqlite3

from modules.threshold_management.internal import engine as _engine
from modules.threshold_management.internal import repository as _repo

MODULE_NAME = "threshold_management"
DISPLAY_NAME = "Threshold Management"

RESPONSIBILITY = (
    "Threshold configuration/evaluation and normal warning states; mandatory "
    "200-unit threshold; in-app only. Separate from scenario-only indications "
    "and from the Household-owned monthly target."
)

OWNED_TABLES: tuple[str, ...] = (_repo.CONFIG_TABLE, _repo.WARNING_STATE_TABLE)
PERSISTENCE_STATUS = (
    "Slice 09: owns threshold_config + threshold_warning_state; protected 150/170/190 + mandatory 200; custom CRUD; armed/triggered; dismissal."
)

STATE_ARMED = _repo.STATE_ARMED
STATE_TRIGGERED = _repo.STATE_TRIGGERED
MANDATORY_200_ID = _repo.MANDATORY_200_ID
MANDATORY_THRESHOLD_VALUE = _repo.MANDATORY_THRESHOLD_VALUE
DEFAULT_THRESHOLD_VALUES = _repo.DEFAULT_THRESHOLD_VALUES
KIND_DEFAULT = _repo.KIND_DEFAULT
KIND_MANDATORY = _repo.KIND_MANDATORY
KIND_CUSTOM = _repo.KIND_CUSTOM


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade tables; seed protected defaults + mandatory 200; idempotent."""

    _repo.initialize_schema(connection)


# ---------- threshold evaluation ----------

def evaluate_thresholds(
    connection: sqlite3.Connection,
    *,
    cycle_id: str,
    forecast_value,
    forecast_valid: bool = True,
    forecast_confidence: str | None = None,
) -> dict:
    """Slice 09 evaluation on UNROUNDED projected forecast; no scenario mixing; no invented; in-app only."""

    return _engine.evaluate_thresholds(
        connection, cycle_id=cycle_id, forecast_value=forecast_value,
        forecast_valid=forecast_valid, forecast_confidence=forecast_confidence,
    )


# ---------- config CRUD ----------

def list_thresholds(connection: sqlite3.Connection, *, active_only: bool = True) -> list[dict]:
    return _repo.list_thresholds(connection, active_only=active_only)


def get_threshold(connection: sqlite3.Connection, threshold_id: str) -> dict | None:
    return _repo.get_threshold(connection, threshold_id)


def get_mandatory_200(connection: sqlite3.Connection) -> dict:
    return _repo.get_mandatory_200(connection)


def add_custom_threshold(connection: sqlite3.Connection, value, threshold_id: str | None = None) -> dict:
    return _repo.add_custom_threshold(connection, value, threshold_id=threshold_id)


def edit_custom_threshold(connection: sqlite3.Connection, threshold_id: str, value) -> dict:
    return _repo.edit_custom_threshold(connection, threshold_id, value)


def remove_custom_threshold(connection: sqlite3.Connection, threshold_id: str) -> bool:
    return _repo.remove_custom_threshold(connection, threshold_id)


def remove_threshold(connection: sqlite3.Connection, threshold_id: str) -> bool:
    return _repo.remove_threshold(connection, threshold_id)


def disable_threshold(connection: sqlite3.Connection, threshold_id: str) -> None:
    return _repo.disable_threshold(connection, threshold_id)


def scenario_threshold_comparison(connection: sqlite3.Connection, scenario_value) -> dict:
    """Slice 10 REVISED BR-16 scenario-only; pure read-only vs configured + mandatory 200; no `threshold_warning_state` read/modify; no normal change; no scenario alert."""

    return _engine.scenario_threshold_comparison(connection, scenario_value)


# ---------- warning state ----------

def list_warning_states(connection: sqlite3.Connection, cycle_id: str) -> list[dict]:
    return _repo.list_warning_states(connection, cycle_id)


def get_warning_states(connection: sqlite3.Connection, cycle_id: str) -> list[dict]:
    """Alias (Slice 03 name) for list_warning_states."""

    return _repo.list_warning_states(connection, cycle_id)


def get_warning_state(connection: sqlite3.Connection, cycle_id: str, threshold_id: str) -> dict:
    return _repo.get_warning_state(connection, cycle_id, threshold_id)


def are_all_armed(connection: sqlite3.Connection, cycle_id: str) -> bool:
    return _repo.are_all_armed(connection, cycle_id)


def reset_cycle_warnings(connection: sqlite3.Connection, cycle_id: str) -> dict:
    """BR-18 reset cycle-specific warning states to armed + not dismissed; preserve configured thresholds."""

    return _repo.reset_cycle_warnings(connection, cycle_id)


def dismiss_warning(connection: sqlite3.Connection, cycle_id: str, threshold_id: str) -> dict:
    """BR-15 dismissal; not re-arm; mandatory 200 persistent indicator remains (OQ-20)."""

    return _repo.dismiss_warning(connection, cycle_id, threshold_id)


def status() -> dict:
    return {
        "module": MODULE_NAME, "display_name": DISPLAY_NAME, "wired_in_process": True,
        "published_interface": "modules.threshold_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES), "slice01_scaffold": False,
        "slice03_implemented": "BR-18 reset", "slice09_implemented": True,
    }
