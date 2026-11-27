"""Baseline Management — internal persistence (PRIVATE).

Owns ``baseline_cycle`` + ``baseline_meter`` in the one shared SQLite DB.
Nothing outside this module may read/write these tables; cross-module access
goes through ``published-interface/interface.py`` (ADR-003, ADR-004).

Slice 03 (FR-01.1, FR-06.1, FR-06.3, FR-06.4, BR-09, BR-18, BR-21, EC-02,
EC-12, EC-36; OQ-03 ratified working decision per ADR-009):

- explicit billing cycle: `start_date`, `end_date`, `cycle_label`; `end_date`
  is the LAST day of the cycle (inclusive);
- REQUIRED cycle dates: reject missing/empty/invalid dates (EC-02, EC-36);
  reject impossible ordering `end_date <= start_date`;
- meter baseline per cycle: `meter_id`, `opening_reading`, `baseline_date`,
  `cycle_id`; `meter_id` + `opening_reading` + `baseline_date` required;
  `opening_reading` numeric, not missing, not negative; nothing invented;
- fresh baseline per new cycle (BR-09, FR-06.1): no previous-cycle consumption
  total is carried forward; separate baseline; nothing copied from readings
  (Reading Management owns readings; this module never reads reading tables);
- archiving a cycle does NOT delete it (BR-21, NFR-04); history preserved;
- elapsed days + remaining days consistent from current LOCAL date + documented
  inclusive boundaries; `remaining_days >= 0`; cycle ending today => 0;
- NO meter readings owned here; NO forecasts; NO consumption total; NO reverse
  dependency on Reading Management (D-09, ADR-004); NO scheduler.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date

CYCLE_TABLE = "baseline_cycle"
METER_TABLE = "baseline_meter"

STATUS_ACTIVE = "active"
STATUS_ARCHIVED = "archived"
CYCLE_STATUSES = (STATUS_ACTIVE, STATUS_ARCHIVED)

_SCHEMA_CYCLE = f"""
CREATE TABLE IF NOT EXISTS {CYCLE_TABLE} (
    cycle_id    TEXT PRIMARY KEY,
    cycle_label TEXT NOT NULL DEFAULT '',
    start_date  TEXT NOT NULL,
    end_date    TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT '{STATUS_ACTIVE}' CHECK (status IN ('{STATUS_ACTIVE}', '{STATUS_ARCHIVED}')),
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""

_SCHEMA_METER = f"""
CREATE TABLE IF NOT EXISTS {METER_TABLE} (
    baseline_id     TEXT PRIMARY KEY,
    cycle_id        TEXT NOT NULL REFERENCES {CYCLE_TABLE}(cycle_id),
    meter_id        TEXT NOT NULL,
    opening_reading REAL NOT NULL,
    baseline_date   TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA_CYCLE)
    connection.execute(_SCHEMA_METER)


# ---------- validation (no invented rules; reject missing/invalid; EC-02/EC-36) ----------

def _require_non_empty(value, field: str) -> str:
    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise ValueError(f"Missing required {field}; request it (EC-02, EC-36).")
    return str(value).strip()


def parse_iso_date(value, field: str) -> date:
    """Require a real ISO YYYY-MM-DD calendar date; reject missing/invalid."""

    raw = _require_non_empty(value, field)
    try:
        parsed = date.fromisoformat(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid {field} {raw!r}; require ISO YYYY-MM-DD calendar date (EC-02, EC-36).") from exc
    # round-trip to reject things like 2026-13-01 / non-padded variants
    if parsed.isoformat() != raw:
        raise ValueError(f"Invalid {field} {raw!r}; require ISO YYYY-MM-DD (e.g. 2026-01-05).")
    return parsed


def _parse_non_negative_number(value, field: str) -> float:
    raw = _require_non_empty(value, field)
    try:
        number = float(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid {field} {raw!r}; require a numeric value (reject non-numeric/missing).") from exc
    if number != number or number in (float("inf"), float("-inf")):  # NaN/inf
        raise ValueError(f"Invalid {field} {raw!r}; require a finite numeric value.")
    if number < 0:
        raise ValueError(f"Invalid {field} {raw!r}; negative reading not allowed.")
    return number


def validate_cycle_dates(start_date, end_date) -> tuple[date, date]:
    start = parse_iso_date(start_date, "start_date")
    end = parse_iso_date(end_date, "end_date")
    if end <= start:
        # checklist Slice 03: reject `end_date <= start_date` (reject impossible ordering; OQ-03)
        raise ValueError(
            f"Invalid cycle: end_date {end.isoformat()} <= start_date {start.isoformat()}; "
            "end_date (last day, inclusive) must be after start_date (reject end_date <= start_date; EC-02, EC-36, OQ-03)."
        )
    return start, end


# ---------- cycle creation ----------

def create_cycle(
    connection: sqlite3.Connection,
    *,
    cycle_label: str | None,
    start_date,
    end_date,
    meter_id,
    opening_reading,
    baseline_date=None,
    cycle_id: str | None = None,
    activate: bool = True,
) -> dict:
    """Create a billing cycle + a fresh meter baseline. Fresh; nothing carried over.

    Validation rejects missing dates (EC-02/EC-36), `end_date <= start_date`,
    missing meter_id/opening_reading/baseline_date, non-numeric/negative
    opening_reading. No reading/consumption data is read or copied. Atomicity
    for "archive previous + create new" is coordinated by Application Workflows
    in ONE transaction (BR-09); this function only inserts.
    """

    start, end = validate_cycle_dates(start_date, end_date)
    meter = _require_non_empty(meter_id, "meter_id")
    opening = _parse_non_negative_number(opening_reading, "opening_reading")
    # baseline_date required; default to cycle start if caller passes explicit? NO default invention:
    baseline_day = parse_iso_date(baseline_date, "baseline_date") if baseline_date not in (None, "") else None
    if baseline_day is None:
        # baseline_date is required (meter baselines: meter_id, opening_reading, baseline_date, cycle_id); EC-36
        raise ValueError("Missing required baseline_date; request it (EC-36).")

    cid = (cycle_id or f"cycle-{uuid.uuid4().hex}").strip()
    label = "" if cycle_label is None else str(cycle_label).strip()

    connection.execute(
        f"INSERT INTO {CYCLE_TABLE} (cycle_id, cycle_label, start_date, end_date, status) VALUES (?, ?, ?, ?, ?)",
        (cid, label, start.isoformat(), end.isoformat(), STATUS_ACTIVE if activate else STATUS_ARCHIVED),
    )
    connection.execute(
        f"INSERT INTO {METER_TABLE} (baseline_id, cycle_id, meter_id, opening_reading, baseline_date) VALUES (?, ?, ?, ?, ?)",
        (f"baseline-{uuid.uuid4().hex}", cid, meter, opening, baseline_day.isoformat()),
    )
    return get_cycle(connection, cid)


def add_meter_baseline(
    connection: sqlite3.Connection,
    *,
    cycle_id: str,
    meter_id,
    opening_reading,
    baseline_date,
    baseline_id: str | None = None,
) -> dict:
    """Add a meter baseline to an existing cycle (e.g., separate meter; BR-10 belongs to later slice).

    Slice 03 supports recording meter baselines; meter REPLACEMENT flow is Slice 06.
    """

    cid = _require_non_empty(cycle_id, "cycle_id")
    if get_cycle(connection, cid) is None:
        raise ValueError(f"Unknown cycle_id {cid!r}.")
    meter = _require_non_empty(meter_id, "meter_id")
    opening = _parse_non_negative_number(opening_reading, "opening_reading")
    baseline_day = parse_iso_date(baseline_date, "baseline_date")
    bid = (baseline_id or f"baseline-{uuid.uuid4().hex}").strip()
    connection.execute(
        f"INSERT INTO {METER_TABLE} (baseline_id, cycle_id, meter_id, opening_reading, baseline_date) VALUES (?, ?, ?, ?, ?)",
        (bid, cid, meter, opening, baseline_day.isoformat()),
    )
    return _meter_row(connection, bid)


def archive_cycle(connection: sqlite3.Connection, cycle_id: str) -> dict | None:
    """Archive/close a cycle WITHOUT deleting it (BR-09, BR-21). History preserved."""

    cid = _require_non_empty(cycle_id, "cycle_id")
    connection.execute(
        f"UPDATE {CYCLE_TABLE} SET status = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE cycle_id = ?",
        (STATUS_ARCHIVED, cid),
    )
    return get_cycle(connection, cid)


# ---------- retrieval ----------

def _cycle_row(connection: sqlite3.Connection, cycle_id: str) -> dict | None:
    row = connection.execute(
        f"SELECT cycle_id, cycle_label, start_date, end_date, status, created_at, updated_at FROM {CYCLE_TABLE} WHERE cycle_id = ?",
        (cycle_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "cycle_id": row[0], "cycle_label": row[1], "start_date": row[2], "end_date": row[3],
        "status": row[4], "created_at": row[5], "updated_at": row[6],
    }


def _meter_row(connection: sqlite3.Connection, baseline_id: str) -> dict | None:
    row = connection.execute(
        f"SELECT baseline_id, cycle_id, meter_id, opening_reading, baseline_date, created_at FROM {METER_TABLE} WHERE baseline_id = ?",
        (baseline_id,),
    ).fetchone()
    if row is None:
        return None
    return {"baseline_id": row[0], "cycle_id": row[1], "meter_id": row[2], "opening_reading": row[3], "baseline_date": row[4], "created_at": row[5]}


def get_cycle(connection: sqlite3.Connection, cycle_id: str) -> dict | None:
    return _cycle_row(connection, cycle_id)


def list_cycles(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        f"SELECT cycle_id FROM {CYCLE_TABLE} ORDER BY start_date ASC, created_at ASC"
    ).fetchall()
    return [_cycle_row(connection, r[0]) for r in rows]


def get_active_cycle(connection: sqlite3.Connection) -> dict | None:
    row = connection.execute(
        f"SELECT cycle_id FROM {CYCLE_TABLE} WHERE status = ? ORDER BY start_date DESC, created_at DESC LIMIT 1",
        (STATUS_ACTIVE,),
    ).fetchone()
    return _cycle_row(connection, row[0]) if row else None


def list_active_cycles(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        f"SELECT cycle_id FROM {CYCLE_TABLE} WHERE status = ? ORDER BY start_date ASC", (STATUS_ACTIVE,)
    ).fetchall()
    return [_cycle_row(connection, r[0]) for r in rows]


def list_meter_baselines(connection: sqlite3.Connection, cycle_id: str) -> list[dict]:
    rows = connection.execute(
        f"SELECT baseline_id FROM {METER_TABLE} WHERE cycle_id = ? ORDER BY created_at ASC", (cycle_id,)
    ).fetchall()
    return [_meter_row(connection, r[0]) for r in rows]


def get_meter_baseline(connection: sqlite3.Connection, cycle_id: str, meter_id: str | None = None) -> dict | None:
    baselines = list_meter_baselines(connection, cycle_id)
    if meter_id is None:
        return baselines[0] if baselines else None
    for b in baselines:
        if b["meter_id"] == meter_id:
            return b
    return None


# ---------- elapsed / remaining days (OQ-03; current LOCAL date; inclusive end) ----------

def _resolve_as_of(as_of_date=None) -> date:
    if as_of_date is None:
        return date.today()  # current LOCAL date
    if isinstance(as_of_date, date):
        return as_of_date
    return parse_iso_date(as_of_date, "as_of_date")


def compute_cycle_timing(connection: sqlite3.Connection, cycle_id: str, as_of_date=None) -> dict:
    cycle = _cycle_row(connection, _require_non_empty(cycle_id, "cycle_id"))
    if cycle is None:
        raise ValueError(f"Unknown cycle_id {cycle_id!r}.")
    start = date.fromisoformat(cycle["start_date"])
    end = date.fromisoformat(cycle["end_date"])
    as_of = _resolve_as_of(as_of_date)

    cycle_length_days = (end - start).days + 1  # inclusive last day
    elapsed_days = (as_of - start).days
    remaining_days = (end - as_of).days
    # clamp to cycle bounds; never negative; cycle ending today => 0 remaining
    elapsed_clamped = max(0, min(elapsed_days, cycle_length_days))
    remaining_clamped = max(0, min(remaining_days, cycle_length_days))

    return {
        "cycle_id": cycle["cycle_id"],
        "start_date": cycle["start_date"],
        "end_date": cycle["end_date"],
        "end_date_is_last_day_inclusive": True,
        "as_of_date": as_of.isoformat(),
        "as_of_source": "explicit" if as_of_date is not None else "current_local_date",
        "cycle_length_days": cycle_length_days,
        "elapsed_days": elapsed_clamped,
        "remaining_days": remaining_clamped,  # cycle ending today => 0; never negative
        "is_active_today": start <= as_of <= end,
    }
