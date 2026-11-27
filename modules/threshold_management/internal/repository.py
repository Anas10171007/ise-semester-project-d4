"""Threshold Management — internal persistence (PRIVATE).

Slice 09 (FR-03, FR-03.1/3.3/3.4/3.5; BR-01–BR-05, BR-13, BR-14, BR-15, BR-18,
BR-20; BR-16 scenario separation; EC-05/08/09/10/13/14/15/16/17/18/43;
OQ-06/OQ-18/OQ-19/OQ-20 working per ratified ADR-009; PRD OQ-06/18/19/20 open):

Owns `threshold_config` + `threshold_warning_state` in the shared SQLite DB.
No other module reads/writes these; cross-module access via published-interface.

`threshold_config(threshold_id, value, kind, protected, active)`:
- seeded **150, 170, 190** (BR-01) + **mandatory 200** (BR-05);
- **protected** defaults + mandatory **cannot be removed/disabled**; mandatory
  always active; (OQ-19 ratified; PRD open; nothing invented);
- **full CRUD for CUSTOM** thresholds; **positive numeric; reject blank/
  non-numeric/zero/negative; reject duplicate value** (BR-13, OQ-06); no
  invented max/min; no clamping; editing one doesn't reset others; 
- mandatory 200 cannot be removed or disabled; custom removal stops its warnings;
  mandatory 200 evaluated independently of 190 + confidence (BR-05).

`threshold_warning_state(cycle_id, threshold_id, state armed|triggered, dismissed)`:
- **armed / triggered** (BR-02); **unrounded `forecast_value >= value`** (OQ-18);
- armed + met -> one warning + triggered; triggered + still met -> no repeat;
- **silently re-arm when a VALID forecast falls strictly below** (BR-03);
  invalid reading / unable-to-calculate does NOT re-arm;
- **new cycle resets cycle-specific states to armed + not dismissed, preserving
  configured thresholds** (BR-18; slice-3 + slice-9);
- **BR-14 one consolidated warning** listing all triggered; no stacked duplicates;
- **BR-15 dismissal** hides current display; dismissal doesn't re-arm; not
  re-shown on refresh/recalc while triggered; re-armed only under BR-03;
- **OQ-20 ratified:** mandatory 200 can't be permanently dismissed while
  forecast >=200; may close detailed message for current view but **persistent
  in-app indicator** remains + re-shown on meaningful update/reopen; Low doesn't
  suppress;
- **scenario-only threshold comparison (BR-16) separate; does NOT touch these.**

IN-APP ONLY (BR-20); no SMS/email/push (EC-43). No scheduler. No reverse
Baseline->Reading; no reading ownership; no forecast ownership.
"""

from __future__ import annotations

import sqlite3
import uuid

CONFIG_TABLE = "threshold_config"
WARNING_STATE_TABLE = "threshold_warning_state"

STATE_ARMED = "armed"
STATE_TRIGGERED = "triggered"

KIND_DEFAULT = "default"
KIND_MANDATORY = "mandatory"
KIND_CUSTOM = "custom"

MANDATORY_200_ID = "mandatory_200"
MANDATORY_THRESHOLD_VALUE = 200.0
DEFAULT_THRESHOLD_VALUES = (150.0, 170.0, 190.0)

_SCHEMA_CONFIG = f"""
CREATE TABLE IF NOT EXISTS {CONFIG_TABLE} (
    threshold_id TEXT PRIMARY KEY,
    value        REAL NOT NULL CHECK (value > 0),
    kind         TEXT NOT NULL CHECK (kind IN ('{KIND_DEFAULT}', '{KIND_MANDATORY}', '{KIND_CUSTOM}')),
    protected    INTEGER NOT NULL DEFAULT 0 CHECK (protected IN (0, 1)),
    active       INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""

_SCHEMA_WARNING = f"""
CREATE TABLE IF NOT EXISTS {WARNING_STATE_TABLE} (
    cycle_id     TEXT NOT NULL,
    threshold_id TEXT NOT NULL,
    state        TEXT NOT NULL CHECK (state IN ('{STATE_ARMED}', '{STATE_TRIGGERED}')),
    dismissed    INTEGER NOT NULL DEFAULT 0 CHECK (dismissed IN (0, 1)),
    updated_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (cycle_id, threshold_id)
)
"""


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA_CONFIG)
    connection.execute(_SCHEMA_WARNING)
    _ensure_dismissed_column(connection)
    # seed protected defaults + mandatory (INSERT OR IGNORE; never overwrites user customs)
    connection.execute(
        f"INSERT OR IGNORE INTO {CONFIG_TABLE} (threshold_id, value, kind, protected, active) VALUES (?, ?, ?, 1, 1)",
        (MANDATORY_200_ID, MANDATORY_THRESHOLD_VALUE, KIND_MANDATORY),
    )
    for v in DEFAULT_THRESHOLD_VALUES:
        connection.execute(
            f"INSERT OR IGNORE INTO {CONFIG_TABLE} (threshold_id, value, kind, protected, active) VALUES (?, ?, ?, 1, 1)",
            (f"default_{int(v)}", v, KIND_DEFAULT),
        )


def _ensure_dismissed_column(connection: sqlite3.Connection) -> None:
    cols = [r[1] for r in connection.execute(f"PRAGMA table_info({WARNING_STATE_TABLE})").fetchall()]
    if "dismissed" not in cols:
        connection.execute(f"ALTER TABLE {WARNING_STATE_TABLE} ADD COLUMN dismissed INTEGER NOT NULL DEFAULT 0")


# ---------- validation ----------

def _validate_custom_value(value) -> float:
    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise ValueError("Missing threshold value; require a positive numeric value (reject blank; BR-13, OQ-06).")
    try:
        number = float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid threshold value {value!r}; require a positive numeric value; reject non-numeric (BR-13, OQ-06).") from exc
    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"Invalid threshold value {value!r}; require a finite positive number.")
    if number <= 0:
        raise ValueError(f"Invalid threshold value {value!r}; must be strictly positive; reject zero/negative (BR-13; no invented bound).")
    return number


def _reject_duplicate(connection: sqlite3.Connection, value: float, exclude_threshold_id: str | None = None) -> None:
    sql = f"SELECT threshold_id FROM {CONFIG_TABLE} WHERE value = ? AND active = 1"
    params: list = [value]
    if exclude_threshold_id is not None:
        sql += " AND threshold_id != ?"; params.append(exclude_threshold_id)
    if connection.execute(sql, params).fetchone() is not None:
        raise ValueError(f"Duplicate threshold value {value}; reject duplicates (BR-13, OQ-06).")


def _require_custom_editable(connection: sqlite3.Connection, threshold_id: str) -> dict:
    row = get_threshold(connection, threshold_id)
    if row is None:
        raise ValueError(f"Unknown threshold {threshold_id!r}.")
    if row["kind"] != KIND_CUSTOM:
        raise ValueError(f"Cannot edit/remove protected threshold {threshold_id!r}; only custom thresholds are editable/removable; mandatory 200 + defaults protected (BR-05/BR-01; OQ-19).")
    return row


# ---------- config CRUD ----------

def list_thresholds(connection: sqlite3.Connection, *, active_only: bool = True) -> list[dict]:
    sql = f"SELECT threshold_id, value, kind, protected, active FROM {CONFIG_TABLE}"
    if active_only:
        sql += " WHERE active = 1"
    sql += " ORDER BY value ASC, threshold_id ASC"
    return [_config_row(r) for r in connection.execute(sql).fetchall()]


def get_threshold(connection: sqlite3.Connection, threshold_id: str) -> dict | None:
    row = connection.execute(
        f"SELECT threshold_id, value, kind, protected, active FROM {CONFIG_TABLE} WHERE threshold_id = ?",
        (threshold_id,),
    ).fetchone()
    return _config_row(row) if row else None


def get_mandatory_200(connection: sqlite3.Connection) -> dict:
    return get_threshold(connection, MANDATORY_200_ID)


def add_custom_threshold(connection: sqlite3.Connection, value, threshold_id: str | None = None) -> dict:
    number = _validate_custom_value(value)
    _reject_duplicate(connection, number)
    tid = (threshold_id or f"custom-{uuid.uuid4().hex}").strip()
    connection.execute(
        f"INSERT INTO {CONFIG_TABLE} (threshold_id, value, kind, protected, active) VALUES (?, ?, ?, 0, 1)",
        (tid, number, KIND_CUSTOM),
    )
    return get_threshold(connection, tid)


def edit_custom_threshold(connection: sqlite3.Connection, threshold_id: str, value) -> dict:
    _require_custom_editable(connection, threshold_id)
    number = _validate_custom_value(value)
    _reject_duplicate(connection, number, exclude_threshold_id=threshold_id)
    connection.execute(
        f"UPDATE {CONFIG_TABLE} SET value = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE threshold_id = ?",
        (number, threshold_id),
    )
    return get_threshold(connection, threshold_id)


def remove_custom_threshold(connection: sqlite3.Connection, threshold_id: str) -> bool:
    _require_custom_editable(connection, threshold_id)
    connection.execute(f"DELETE FROM {CONFIG_TABLE} WHERE threshold_id = ? AND kind = ?", (threshold_id, KIND_CUSTOM))
    # stops warnings for removed custom; mandatory 200 + defaults unaffected
    connection.execute(f"DELETE FROM {WARNING_STATE_TABLE} WHERE threshold_id = ?", (threshold_id,))
    return True


def remove_threshold(connection: sqlite3.Connection, threshold_id: str) -> bool:
    """Remove a threshold. Protected/mandatory/defaults cannot be removed (BR-05/BR-01; OQ-19)."""

    row = get_threshold(connection, threshold_id)
    if row is None:
        raise ValueError(f"Unknown threshold {threshold_id!r}.")
    if row["protected"] or row["kind"] != KIND_CUSTOM:
        raise ValueError(f"Cannot remove protected threshold {threshold_id!r}; mandatory 200 + defaults protected; only custom removable (BR-05/BR-01; OQ-19).")
    return remove_custom_threshold(connection, threshold_id)


def disable_threshold(connection: sqlite3.Connection, threshold_id: str) -> None:
    """Disabling protected/mandatory not allowed; mandatory 200 cannot be disabled (BR-05)."""

    row = get_threshold(connection, threshold_id)
    if row is None:
        raise ValueError(f"Unknown threshold {threshold_id!r}.")
    if row["protected"] or row["kind"] in (KIND_MANDATORY, KIND_DEFAULT):
        raise ValueError(f"Cannot disable protected threshold {threshold_id!r}; mandatory 200 non-disableable (BR-05).")
    raise ValueError("Custom threshold disabling not implemented; remove custom instead.")


# ---------- warning state machine ----------

def _warn_row(connection: sqlite3.Connection, cycle_id: str, threshold_id: str) -> dict:
    row = connection.execute(
        f"SELECT state, dismissed FROM {WARNING_STATE_TABLE} WHERE cycle_id = ? AND threshold_id = ?",
        (cycle_id, threshold_id),
    ).fetchone()
    if row is None:
        return {"state": STATE_ARMED, "dismissed": False}
    return {"state": row[0], "dismissed": bool(row[1])}


def _set_warn(connection: sqlite3.Connection, cycle_id: str, threshold_id: str, state: str, dismissed: bool) -> None:
    connection.execute(
        f"INSERT OR REPLACE INTO {WARNING_STATE_TABLE} (cycle_id, threshold_id, state, dismissed, updated_at) VALUES (?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))",
        (cycle_id, threshold_id, state, 1 if dismissed else 0),
    )


def get_warning_state(connection: sqlite3.Connection, cycle_id: str, threshold_id: str) -> dict:
    s = _warn_row(connection, cycle_id, threshold_id)
    return {"cycle_id": cycle_id, "threshold_id": threshold_id, "state": s["state"], "dismissed": s["dismissed"]}


def list_warning_states(connection: sqlite3.Connection, cycle_id: str) -> list[dict]:
    rows = connection.execute(
        f"SELECT cycle_id, threshold_id, state, dismissed FROM {WARNING_STATE_TABLE} WHERE cycle_id = ? ORDER BY threshold_id",
        (cycle_id,),
    ).fetchall()
    return [{"cycle_id": r[0], "threshold_id": r[1], "state": r[2], "dismissed": bool(r[3])} for r in rows]


def are_all_armed(connection: sqlite3.Connection, cycle_id: str) -> bool:
    row = connection.execute(
        f"SELECT COUNT(*) FROM {WARNING_STATE_TABLE} WHERE cycle_id = ? AND state = ?",
        (cycle_id, STATE_TRIGGERED),
    ).fetchone()
    return (row[0] == 0) if row else True


def reset_cycle_warnings(connection: sqlite3.Connection, cycle_id: str) -> dict:
    """BR-18: reset cycle-specific warning states to armed + not dismissed; preserve configured thresholds."""

    connection.execute(
        f"UPDATE {WARNING_STATE_TABLE} SET state = ?, dismissed = 0, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE cycle_id = ?",
        (STATE_ARMED, cycle_id),
    )
    return {"cycle_id": cycle_id, "all_armed": are_all_armed(connection, cycle_id), "reset": True}


def dismiss_warning(connection: sqlite3.Connection, cycle_id: str, threshold_id: str) -> dict:
    """BR-15 dismissal: hide current display; NOT re-arm; not re-shown while triggered. Mandatory 200 persistent indicator remains (OQ-20)."""

    s = _warn_row(connection, cycle_id, threshold_id)
    _set_warn(connection, cycle_id, threshold_id, s["state"], dismissed=True)
    return get_warning_state(connection, cycle_id, threshold_id)


def set_warning_state(connection: sqlite3.Connection, cycle_id: str, threshold_id: str, state: str) -> None:
    if state not in (STATE_ARMED, STATE_TRIGGERED):
        raise ValueError(f"Invalid warning state {state!r}.")
    s = _warn_row(connection, cycle_id, threshold_id)
    _set_warn(connection, cycle_id, threshold_id, state, s["dismissed"])


def _config_row(r) -> dict:
    return {"threshold_id": r[0], "value": r[1], "kind": r[2], "protected": bool(r[3]), "active": bool(r[4])}
