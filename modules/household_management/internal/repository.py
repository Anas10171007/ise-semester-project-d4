"""Household Management — internal persistence (PRIVATE).

Owns ``household_profile`` in the one shared SQLite DB. Nothing outside this
module may read/write this table; cross-module access goes through
``published-interface/interface.py`` (ADR-003, ADR-004).

Single household only — no authentication, no multi-user, no multi-household
(AGENTS.md, D-13). Slice 02 stores ONLY common household context:
``household_label`` (optional). No meter readings, no billing dates, no
baselines, no forecasts, no tariffs, no monthly target (D-16 target is Slice
12, owned here later; NOT added in Slice 02). No provider data (Billing
Information owns provider selection, ADR-002).
"""

from __future__ import annotations

import sqlite3

HOUSEHOLD_ID = "default"  # single local household; no auth/multi-household
TABLE = "household_profile"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    household_id   TEXT PRIMARY KEY,
    household_label TEXT NOT NULL DEFAULT '',
    created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA)
    connection.execute(
        f"INSERT OR IGNORE INTO {TABLE} (household_id, household_label) VALUES (?, '')",
        (HOUSEHOLD_ID,),
    )


def get_profile(connection: sqlite3.Connection) -> dict:
    row = connection.execute(
        f"SELECT household_id, household_label, created_at, updated_at FROM {TABLE} WHERE household_id = ?",
        (HOUSEHOLD_ID,),
    ).fetchone()
    if row is None:  # defensive; initialize_schema seeds it
        connection.execute(
            f"INSERT OR IGNORE INTO {TABLE} (household_id, household_label) VALUES (?, '')",
            (HOUSEHOLD_ID,),
        )
        return {"household_id": HOUSEHOLD_ID, "household_label": "", "created_at": None, "updated_at": None}
    return {"household_id": row[0], "household_label": row[1], "created_at": row[2], "updated_at": row[3]}


def set_household_label(connection: sqlite3.Connection, household_label: str | None) -> dict:
    """Persist optional household label. Blank/None stores empty string; never blocks.

    No domain rule invented: any string (incl. empty) is accepted; no max length.
    """

    label = "" if household_label is None else str(household_label)
    connection.execute(
        f"INSERT OR IGNORE INTO {TABLE} (household_id, household_label) VALUES (?, '')",
        (HOUSEHOLD_ID,),
    )
    connection.execute(
        f"UPDATE {TABLE} SET household_label = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE household_id = ?",
        (label, HOUSEHOLD_ID),
    )
    return get_profile(connection)
