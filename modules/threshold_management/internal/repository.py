"""Threshold Management — internal persistence (PRIVATE).

Slice 03 adds ONLY the minimum needed for BR-18 cycle-specific warning reset:
`threshold_warning_state`. Full Threshold Management (configured thresholds
150/170/190 + mandatory 200, custom CRUD, armed/triggered lifecycle, in-app
warnings, BR-01–BR-05/BR-13–BR-15/BR-20, OQ-06/18/19/20) is **Slice 09** and is
NOT built here.

Owns `threshold_warning_state` in the one shared SQLite DB. Cross-module access
only via `published-interface/interface.py` (ADR-003, ADR-004).

BR-18: starting a new billing cycle resets CYCLE-SPECIFIC warning trigger
states to `armed` for the new cycle while preserving configured threshold
values. `reset_cycle_warnings` touches ONLY warning-state rows; it never
modifies any threshold configuration (and none exists yet in Slice 03).
"""

from __future__ import annotations

import sqlite3

WARNING_STATE_TABLE = "threshold_warning_state"
STATE_ARMED = "armed"
STATE_TRIGGERED = "triggered"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {WARNING_STATE_TABLE} (
    cycle_id     TEXT NOT NULL,
    threshold_id TEXT NOT NULL,
    state        TEXT NOT NULL CHECK (state IN ('{STATE_ARMED}', '{STATE_TRIGGERED}')),
    updated_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (cycle_id, threshold_id)
)
"""


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA)


def reset_cycle_warnings(connection: sqlite3.Connection, cycle_id: str) -> dict:
    """BR-18: reset cycle-specific warning trigger states to `armed` for `cycle_id`.

    - only affects `threshold_warning_state` rows for this cycle;
    - never deletes/modifies configured threshold VALUES (separate table/owned
      data; preserved; none added in Slice 03);
    - a fresh/new cycle with no rows is trivially all-armed;
    - no scenario-only state touched.
    """

    connection.execute(
        f"UPDATE {WARNING_STATE_TABLE} SET state = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE cycle_id = ?",
        (STATE_ARMED, cycle_id),
    )
    return {"cycle_id": cycle_id, "all_armed": are_all_armed(connection, cycle_id), "reset": True}


def are_all_armed(connection: sqlite3.Connection, cycle_id: str) -> bool:
    row = connection.execute(
        f"SELECT COUNT(*) FROM {WARNING_STATE_TABLE} WHERE cycle_id = ? AND state = ?",
        (cycle_id, STATE_TRIGGERED),
    ).fetchone()
    return (row[0] == 0) if row else True


def get_warning_states(connection: sqlite3.Connection, cycle_id: str) -> list[dict]:
    rows = connection.execute(
        f"SELECT cycle_id, threshold_id, state FROM {WARNING_STATE_TABLE} WHERE cycle_id = ? ORDER BY threshold_id",
        (cycle_id,),
    ).fetchall()
    return [{"cycle_id": r[0], "threshold_id": r[1], "state": r[2]} for r in rows]


def set_warning_state(connection: sqlite3.Connection, cycle_id: str, threshold_id: str, state: str) -> None:
    """Internal helper for tests/future slice; not used to bypass reset."""

    if state not in (STATE_ARMED, STATE_TRIGGERED):
        raise ValueError(f"Invalid warning state {state!r}.")
    connection.execute(
        f"INSERT OR REPLACE INTO {WARNING_STATE_TABLE} (cycle_id, threshold_id, state, updated_at) VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))",
        (cycle_id, threshold_id, state),
    )
