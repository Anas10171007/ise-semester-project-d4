"""Published interface — Baseline Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns billing-cycle and meter-baseline information; remaining billing-cycle days.
Does NOT own meter readings or validate them. NO reverse dependency on Reading
Management (D-09, ADR-002, ADR-004); Application Workflows coordinates combined
use cases. NOTHING carried over between cycles (BR-09); archiving preserves
history (BR-21); no consumption total stored.

Slice 03 implements (FR-01.1, FR-06.1, FR-06.3, FR-06.4, BR-09, BR-18, BR-21,
EC-02, EC-12, EC-36; OQ-03 ratified working decision per ADR-009):
- explicit billing cycle `start_date`/`end_date`/`cycle_label`; `end_date` =
  LAST day inclusive; required dates; reject missing/invalid (EC-02/EC-36);
  reject `end_date <= start_date`;
- meter baseline `meter_id`/`opening_reading`/`baseline_date`/`cycle_id`;
  required; `opening_reading` numeric, non-negative; nothing invented;
- create + retrieve active cycle; list; archive (not delete);
- meter baselines per cycle (separate); add meter baseline (meter replacement
  FLOW itself is Slice 06);
- elapsed days + remaining days consistent from current LOCAL date + inclusive
  boundaries; `remaining_days >= 0`; cycle ending today => 0 remaining.
Fresh cycle baseline + BR-18 warning reset are coordinated by Application
Workflows in ONE transaction (see application-workflows `start_new_cycle`).
"""

from __future__ import annotations

import sqlite3

from modules.baseline_management.internal import repository as _repo

MODULE_NAME = "baseline_management"
DISPLAY_NAME = "Baseline Management"

RESPONSIBILITY = (
    "Billing-cycle and meter-baseline information; remaining billing-cycle days. "
    "Does not own meter readings or validate them; no reverse dependency on "
    "Reading Management; Application Workflows coordinates combined use cases."
)

OWNED_TABLES: tuple[str, ...] = (_repo.CYCLE_TABLE, _repo.METER_TABLE)
PERSISTENCE_STATUS = (
    "Slice 03: owns baseline_cycle + baseline_meter; no readings; no consumption; "
    "fresh baseline per cycle; archive preserves history."
)

DEPENDS_ON: tuple[str, ...] = ()  # must NOT depend back on Reading Management
STATUS_ACTIVE = _repo.STATUS_ACTIVE
STATUS_ARCHIVED = _repo.STATUS_ARCHIVED


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB (idempotent)."""

    _repo.initialize_schema(connection)


def create_cycle(
    connection: sqlite3.Connection,
    *,
    cycle_label: str | None,
    start_date,
    end_date,
    meter_id,
    opening_reading,
    baseline_date,
    cycle_id: str | None = None,
    activate: bool = True,
) -> dict:
    """Create a billing cycle + fresh meter baseline. Rejects missing/invalid (EC-02/EC-36); end<=start; nothing carried over."""

    return _repo.create_cycle(
        connection,
        cycle_label=cycle_label,
        start_date=start_date,
        end_date=end_date,
        meter_id=meter_id,
        opening_reading=opening_reading,
        baseline_date=baseline_date,
        cycle_id=cycle_id,
        activate=activate,
    )


def add_meter_baseline(
    connection: sqlite3.Connection,
    *,
    cycle_id: str,
    meter_id,
    opening_reading,
    baseline_date,
    baseline_id: str | None = None,
) -> dict:
    """Add a separate meter baseline to a cycle (meter replacement FLOW is Slice 06)."""

    return _repo.add_meter_baseline(
        connection, cycle_id=cycle_id, meter_id=meter_id,
        opening_reading=opening_reading, baseline_date=baseline_date, baseline_id=baseline_id,
    )


def archive_cycle(connection: sqlite3.Connection, cycle_id: str) -> dict | None:
    """Archive/close a cycle WITHOUT deleting (BR-09, BR-21); history preserved."""

    return _repo.archive_cycle(connection, cycle_id)


def get_cycle(connection: sqlite3.Connection, cycle_id: str) -> dict | None:
    return _repo.get_cycle(connection, cycle_id)


def get_active_cycle(connection: sqlite3.Connection) -> dict | None:
    """Return the active billing cycle, or None."""

    return _repo.get_active_cycle(connection)


def list_cycles(connection: sqlite3.Connection) -> list[dict]:
    return _repo.list_cycles(connection)


def list_active_cycles(connection: sqlite3.Connection) -> list[dict]:
    return _repo.list_active_cycles(connection)


def get_meter_baseline(connection: sqlite3.Connection, cycle_id: str, meter_id: str | None = None) -> dict | None:
    return _repo.get_meter_baseline(connection, cycle_id, meter_id)


def list_meter_baselines(connection: sqlite3.Connection, cycle_id: str) -> list[dict]:
    return _repo.list_meter_baselines(connection, cycle_id)


def compute_cycle_timing(connection: sqlite3.Connection, cycle_id: str, as_of_date=None) -> dict:
    """Elapsed + remaining days consistent from current LOCAL date + inclusive boundaries; remaining>=0; ending today=>0."""

    return _repo.compute_cycle_timing(connection, cycle_id, as_of_date=as_of_date)


def validate_cycle_dates(start_date, end_date):
    """Public validation helper; rejects missing/invalid + end<=start."""

    return _repo.validate_cycle_dates(start_date, end_date)


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.baseline_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": False,
        "slice03_implemented": True,
    }
