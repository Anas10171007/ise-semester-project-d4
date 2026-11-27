"""Published interface — History Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns preservation and retrieval of historical forecast records. Does NOT own
meter-reading history (Reading Management does). Does NOT calculate forecasts
(Forecasting Engine). 

Slice 07 implements (ADR-008; FR-11.4, FR-13, BR-21, NFR-04): `history_forecast`;
`archive_forecast` (preserve superseded CURRENT); `list_history`, `get_history_entry`;
atomic preserve-previous + replace-current coordinated by **Application
Workflows** in ONE SQLite transaction; **only superseded current forecasts
preserved; no intermediate/failed calculations; nothing deleted; no reading
history; nothing claimed retention-period (OQ-10).**
"""

from __future__ import annotations

import sqlite3

from modules.history_management.internal import repository as _repo

MODULE_NAME = "history_management"
DISPLAY_NAME = "History Management"

RESPONSIBILITY = (
    "Preservation and retrieval of historical forecast records; does not own "
    "meter-reading history; atomic preserve-previous + replace-current handoff "
    "coordinated by Application Workflows."
)

OWNED_TABLES: tuple[str, ...] = (_repo.HISTORY_TABLE,)
PERSISTENCE_STATUS = "Slice 07: owns history_forecast; superseded current only; atomic ADR-008; no reading history."


def initialize_schema(connection: sqlite3.Connection) -> None:
    _repo.initialize_schema(connection)


def archive_forecast(connection: sqlite3.Connection, *, current: dict, history_id: str | None = None) -> dict:
    """Preserve superseded current; caller's ONE transaction; no commit; no delete."""

    return _repo.archive_forecast(connection, current=current, history_id=history_id)


def list_history(connection: sqlite3.Connection, *, cycle_id: str | None = None, meter_id: str | None = None) -> list[dict]:
    return _repo.list_history(connection, cycle_id=cycle_id, meter_id=meter_id)


def get_history_entry(connection: sqlite3.Connection, history_id: str) -> dict | None:
    return _repo.get_history_entry(connection, history_id)


def status() -> dict:
    return {
        "module": MODULE_NAME, "display_name": DISPLAY_NAME, "wired_in_process": True,
        "published_interface": "modules.history_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES), "slice01_scaffold": False, "slice07_implemented": True,
    }
