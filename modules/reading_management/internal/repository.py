"""Reading Management — internal persistence (PRIVATE).

Owns `reading` in the one shared SQLite DB. Nothing outside this module may
read/write reading tables; cross-module access goes through
`published-interface/interface.py` (ADR-003, ADR-004).

Slice 04 (FR-01, FR-05.1, FR-05.2, FR-11.1, FR-11.5, FR-06.3, BR-07(a),
BR-21, CON-03, CON-04, D-19, EC-03, EC-06; OQ-03/OQ-14 working per ADR-009):

- manual meter readings: `reading_value`, `reading_date`, optional `note`;
- tied to active cycle + meter baseline (`cycle_id`, `meter_id`) — values only;
  NO cross-module foreign key into Baseline Management tables (ownership!);
- **ONE-WAY dependency Reading Management -> Baseline Management** (published;
  D-09, ADR-002, ADR-004): fetch active cycle + baseline to validate reading
  date range + meter + derive actuals; Baseline Management never depends back;
- validation rejects missing / non-numeric / negative / invalid-date /
  out-of-cycle `[cycle.start_date, cycle.end_date]` readings (EC-03/EC-06;
  OQ-14 ratified per ADR-009); a reading missing a meter match / no active
  cycle / no valid opening baseline is rejected; NOTHING invented;
- **BR-07(a): invalid reading does NOT replace/overwrite accepted readings;
  prior valid readings remain untouched** (BR-21); insert-only for accepted;
- **invalid reading does not update any forecast** (FR-05.2; no forecast here);
- **D-19 actual cycle-to-date consumption** derived by Reading Management from
  accepted readings + baseline (baseline from Baseline Management); NEVER in
  Application Workflows/Delivery; NEVER forecast values; returns
  `"unavailable"` when no valid opening baseline / no accepted reading rather
  than inventing a number. (Precise derivation rule remains OQ-17 in PRD;
  slice-04 working: cycle-to-date = latest accepted reading on active meter
  within cycle MINUS opening_reading; result 85.0 for baseline 1000 + reading
  1085; no reading => unavailable; no baseline => unavailable.);
- **no forecast reading; no OCR; no smart-meter; no scheduler.**
- Lower-reading interception + meter replacement = **Slice 06** (BR-07(b)); not
  implemented here. Slice 04 implements BR-07(a) invalid rejection only; BR-07(b)
  pending-confirmation is added in Slice 06 (nothing claimed here).
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date

TABLE = "reading"

STATUS_ACCEPTED = "accepted"
STATUS_PENDING = "pending_confirmation"  # Slice 06 BR-07(b)

UNAVAILABLE = "unavailable"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    reading_id     TEXT PRIMARY KEY,
    cycle_id       TEXT NOT NULL,
    meter_id       TEXT NOT NULL,
    reading_value  REAL NOT NULL,
    reading_date   TEXT NOT NULL,
    note           TEXT,
    reading_status TEXT NOT NULL DEFAULT '{STATUS_ACCEPTED}',
    created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA)


# ---------- validation helpers (no invented rules; reject; nothing overwritten) ----------

def _require_non_empty(value, field: str) -> str:
    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise ValueError(f"Missing required {field}; request correction (EC-03, EC-06; FR-05).")
    return str(value).strip()


def _parse_iso_date(value, field: str) -> date:
    raw = _require_non_empty(value, field)
    try:
        parsed = date.fromisoformat(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid {field} {raw!r}; require ISO YYYY-MM-DD calendar date (EC-03, EC-06).") from exc
    if parsed.isoformat() != raw:
        raise ValueError(f"Invalid {field} {raw!r}; require ISO YYYY-MM-DD.")
    return parsed


def _parse_reading_value(value) -> float:
    raw = _require_non_empty(value, "reading_value")
    try:
        number = float(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid reading_value {raw!r}; require a numeric value; reject non-numeric/missing (EC-03; OQ-14).") from exc
    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"Invalid reading_value {raw!r}; require a finite number.")
    if number < 0:
        raise ValueError(f"Invalid reading_value {raw!r}; negative reading not allowed (EC-03; OQ-14 ratified per ADR-009).")
    return number


def insert_accepted_reading(
    connection: sqlite3.Connection,
    *,
    cycle_id: str,
    meter_id: str,
    reading_value: float,
    reading_date: str,
    note: str | None,
    reading_id: str | None = None,
) -> dict:
    """Insert an already-validated accepted reading. Insert-only; never overwrites."""

    rid = (reading_id or f"reading-{uuid.uuid4().hex}").strip()
    connection.execute(
        f"INSERT INTO {TABLE} (reading_id, cycle_id, meter_id, reading_value, reading_date, note, reading_status) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (rid, cycle_id, meter_id, reading_value, reading_date, note, STATUS_ACCEPTED),
    )
    return get_reading(connection, rid)


def get_reading(connection: sqlite3.Connection, reading_id: str) -> dict | None:
    row = connection.execute(
        f"SELECT reading_id, cycle_id, meter_id, reading_value, reading_date, note, reading_status, created_at FROM {TABLE} WHERE reading_id = ?",
        (reading_id,),
    ).fetchone()
    if row is None:
        return None
    return _row(row)


def _row(r) -> dict:
    return {
        "reading_id": r[0], "cycle_id": r[1], "meter_id": r[2], "reading_value": r[3],
        "reading_date": r[4], "note": r[5], "reading_status": r[6], "created_at": r[7],
        "value_label": "Entered Meter Reading",  # CON-03; not a projection
    }


def list_readings(connection: sqlite3.Connection, *, cycle_id: str | None = None, meter_id: str | None = None) -> list[dict]:
    sql = f"SELECT reading_id, cycle_id, meter_id, reading_value, reading_date, note, reading_status, created_at FROM {TABLE}"
    clauses, params = [], []
    if cycle_id is not None:
        clauses.append("cycle_id = ?"); params.append(cycle_id)
    if meter_id is not None:
        clauses.append("meter_id = ?"); params.append(meter_id)
    clauses.append("reading_status = ?"); params.append(STATUS_ACCEPTED)
    sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY reading_date ASC, created_at ASC, reading_id ASC"
    return [_row(r) for r in connection.execute(sql, params).fetchall()]


def insert_pending_reading(
    connection: sqlite3.Connection,
    *,
    cycle_id: str,
    meter_id: str,
    reading_value: float,
    reading_date: str,
    note: str | None,
    reading_id: str | None = None,
    pending_reason: str | None = None,
) -> dict:
    """Slice 06 BR-07(b): hold a strictly-lower reading as pending_confirmation.

    NOT accepted; NOT in accepted history; does NOT update forecast; does NOT
    alter actual consumption; nothing invented; NOT auto-corrected; NOT auto
    meter-replacement. User must choose Correct Typo OR Confirm Meter
    Replacement; never chosen by system.
    """

    rid = (reading_id or f"reading-{uuid.uuid4().hex}").strip()
    connection.execute(
        f"INSERT INTO {TABLE} (reading_id, cycle_id, meter_id, reading_value, reading_date, note, reading_status) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (rid, cycle_id, meter_id, reading_value, reading_date, note, STATUS_PENDING),
    )
    row = get_reading(connection, rid)
    if row is not None:
        row["pending_reason"] = pending_reason
    return row


def get_previous_accepted_reading(connection: sqlite3.Connection, *, cycle_id: str, meter_id: str) -> dict | None:
    """Latest ACCEPTED reading on same meter + cycle (by reading_date, created_at). Pending not counted."""

    row = connection.execute(
        f"""
        SELECT reading_id, cycle_id, meter_id, reading_value, reading_date, note, reading_status, created_at
        FROM {TABLE}
        WHERE cycle_id = ? AND meter_id = ? AND reading_status = ?
        ORDER BY reading_date DESC, created_at DESC, reading_id DESC
        LIMIT 1
        """,
        (cycle_id, meter_id, STATUS_ACCEPTED),
    ).fetchone()
    return _row(row) if row else None


def list_pending_readings(connection: sqlite3.Connection, *, cycle_id: str | None = None, meter_id: str | None = None) -> list[dict]:
    sql = f"SELECT reading_id, cycle_id, meter_id, reading_value, reading_date, note, reading_status, created_at FROM {TABLE} WHERE reading_status = ?"
    params: list = [STATUS_PENDING]
    if cycle_id is not None:
        sql += " AND cycle_id = ?"; params.append(cycle_id)
    if meter_id is not None:
        sql += " AND meter_id = ?"; params.append(meter_id)
    sql += " ORDER BY reading_date ASC, created_at ASC, reading_id ASC"
    return [_row(r) for r in connection.execute(sql, params).fetchall()]


def get_pending_reading(connection: sqlite3.Connection, reading_id: str) -> dict | None:
    row = get_reading(connection, reading_id)
    return row if (row and row["reading_status"] == STATUS_PENDING) else None


def discard_pending_reading(connection: sqlite3.Connection, reading_id: str) -> bool:
    """Remove a pending_confirmation reading (resolved). Accepted readings are never touched."""

    cur = connection.execute(
        f"DELETE FROM {TABLE} WHERE reading_id = ? AND reading_status = ?",
        (reading_id, STATUS_PENDING),
    )
    return cur.rowcount > 0
