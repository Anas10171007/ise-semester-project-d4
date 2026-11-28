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
    _ensure_monthly_target_column(connection)


def _ensure_monthly_target_column(connection: sqlite3.Connection) -> None:
    cols = [r[1] for r in connection.execute(f"PRAGMA table_info({TABLE})").fetchall()]
    if "monthly_target" not in cols:
        connection.execute(f"ALTER TABLE {TABLE} ADD COLUMN monthly_target REAL")


def get_profile(connection: sqlite3.Connection) -> dict:
    _ensure_monthly_target_column(connection)
    row = connection.execute(
        f"SELECT household_id, household_label, created_at, updated_at, monthly_target FROM {TABLE} WHERE household_id = ?",
        (HOUSEHOLD_ID,),
    ).fetchone()
    if row is None:  # defensive; initialize_schema seeds it
        connection.execute(
            f"INSERT OR IGNORE INTO {TABLE} (household_id, household_label) VALUES (?, '')",
            (HOUSEHOLD_ID,),
        )
        return {"household_id": HOUSEHOLD_ID, "household_label": "", "created_at": None, "updated_at": None, "monthly_target": None}
    return {"household_id": row[0], "household_label": row[1], "created_at": row[2], "updated_at": row[3], "monthly_target": row[4]}


# ---------------------------------------------------------------------------
# Slice 12 — Monthly Electricity Consumption Target (FR-17; ASR-12; D-16/D-17/
# D-18; D-29; NOT Threshold; no history; no effect on forecasts/warnings/200)
# ---------------------------------------------------------------------------

MONTHLY_TARGET_MIN = 0.0       # strictly greater than 0
MONTHLY_TARGET_MAX = 200.0     # strictly below 200
MONTHLY_TARGET_DECIMALS = 1    # max 1 decimal place


def _validate_monthly_target(value) -> float:
    """D-29: strictly >0, strictly <200, max 1 decimal; reject blank/non-numeric/zero/negative/>=200/2+decimals."""

    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise ValueError("Missing monthly target; require a number > 0 and < 200 with at most 1 decimal place (D-29), or clear to remove.")
    try:
        number = float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid monthly target {value!r}; require numeric > 0 and < 200, <=1 decimal (D-29).") from exc
    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"Invalid monthly target {value!r}; require finite number.")
    if number <= MONTHLY_TARGET_MIN:
        raise ValueError(f"Invalid monthly target {value!r}; must be strictly greater than 0 (D-29); reject 0/negative.")
    if number >= MONTHLY_TARGET_MAX:
        raise ValueError(f"Invalid monthly target {value!r}; must be strictly below 200 (D-29); 200/>=200 rejected; distinct from mandatory 200-unit threshold.")
    if round(number, MONTHLY_TARGET_DECIMALS) != number:
        raise ValueError(f"Invalid monthly target {value!r}; at most 1 decimal place (D-29); reject 2+ decimals.")
    return number


def get_monthly_target(connection: sqlite3.Connection) -> float | None:
    """FR-17 target owned by Household Management; None if not set; distinct from thresholds."""

    return get_profile(connection)["monthly_target"]


def set_monthly_target(connection: sqlite3.Connection, value) -> dict:
    """Create/edit monthly target (D-17); validate D-29; persists across cycles (D-18); no history; no threshold change."""

    number = _validate_monthly_target(value)
    connection.execute(
        f"INSERT OR IGNORE INTO {TABLE} (household_id, household_label) VALUES (?, '')", (HOUSEHOLD_ID,),
    )
    connection.execute(
        f"UPDATE {TABLE} SET monthly_target = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE household_id = ?",
        (number, HOUSEHOLD_ID),
    )
    return get_profile(connection)


def clear_monthly_target(connection: sqlite3.Connection) -> dict:
    """Remove monthly target at any time (D-17); nothing else changed; no history."""

    connection.execute(
        f"INSERT OR IGNORE INTO {TABLE} (household_id, household_label) VALUES (?, '')", (HOUSEHOLD_ID,),
    )
    connection.execute(
        f"UPDATE {TABLE} SET monthly_target = NULL, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE household_id = ?",
        (HOUSEHOLD_ID,),
    )
    return get_profile(connection)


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
