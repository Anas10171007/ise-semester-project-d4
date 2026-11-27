"""History Management — internal persistence (PRIVATE).

Owns `history_forecast` (historical forecast records) in the shared SQLite DB.
ADR-008: only superseded CURRENT forecasts are preserved; no intermediate/failed
calculations; no reading history (Reading Management owns that). Atomic
preserve-previous + replace-current coordinated by Application Workflows in ONE
transaction; nothing here commits. Retrieval read-only."""

from __future__ import annotations

import sqlite3
import uuid

HISTORY_TABLE = "history_forecast"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {HISTORY_TABLE} (
    history_id   TEXT PRIMARY KEY,
    forecast_id  TEXT NOT NULL,
    cycle_id     TEXT NOT NULL,
    meter_id     TEXT NOT NULL,
    forecast_created_at TEXT,
    archived_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    end_of_cycle_forecast REAL NOT NULL,
    cycle_to_date_consumption REAL NOT NULL,
    observed_daily_rate REAL NOT NULL,
    remaining_days INTEGER NOT NULL,
    elapsed_days INTEGER NOT NULL,
    cycle_start_date TEXT NOT NULL,
    cycle_end_date TEXT NOT NULL,
    opening_reading REAL NOT NULL,
    latest_reading_value REAL NOT NULL,
    latest_reading_date TEXT NOT NULL,
    reading_count INTEGER NOT NULL,
    confidence TEXT NOT NULL,
    value_label TEXT NOT NULL,
    relation_to_200 TEXT NOT NULL
)
"""


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA)


def archive_forecast(connection: sqlite3.Connection, *, current: dict, history_id: str | None = None) -> dict:
    """Preserve a superseded CURRENT forecast. Called in caller's ONE transaction; no commit; no delete."""

    hid = (history_id or f"history-{uuid.uuid4().hex}").strip()
    connection.execute(
        f"""
        INSERT INTO {HISTORY_TABLE}
            (history_id, forecast_id, cycle_id, meter_id, forecast_created_at, end_of_cycle_forecast,
             cycle_to_date_consumption, observed_daily_rate, remaining_days, elapsed_days, cycle_start_date,
             cycle_end_date, opening_reading, latest_reading_value, latest_reading_date, reading_count, confidence,
             value_label, relation_to_200)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            hid, current["forecast_id"], current["cycle_id"], current["meter_id"], current.get("created_at"),
            current["end_of_cycle_forecast"], current["cycle_to_date_consumption"], current["observed_daily_rate"],
            current["remaining_days"], current["elapsed_days"], current["cycle_start_date"], current["cycle_end_date"],
            current["opening_reading"], current["latest_reading_value"], current["latest_reading_date"],
            current["reading_count"], current["confidence"], current["value_label"], current["relation_to_200"],
        ),
    )
    return get_history_entry(connection, hid)


def get_history_entry(connection: sqlite3.Connection, history_id: str) -> dict | None:
    row = connection.execute(
        f"SELECT history_id, forecast_id, cycle_id, meter_id, forecast_created_at, archived_at, end_of_cycle_forecast, "
        f"cycle_to_date_consumption, observed_daily_rate, remaining_days, elapsed_days, cycle_start_date, cycle_end_date, "
        f"opening_reading, latest_reading_value, latest_reading_date, reading_count, confidence, value_label, relation_to_200 "
        f"FROM {HISTORY_TABLE} WHERE history_id = ?",
        (history_id,),
    ).fetchone()
    return _row(row) if row else None


def list_history(connection: sqlite3.Connection, *, cycle_id: str | None = None, meter_id: str | None = None) -> list[dict]:
    sql = (
        f"SELECT history_id, forecast_id, cycle_id, meter_id, forecast_created_at, archived_at, end_of_cycle_forecast, "
        f"cycle_to_date_consumption, observed_daily_rate, remaining_days, elapsed_days, cycle_start_date, cycle_end_date, "
        f"opening_reading, latest_reading_value, latest_reading_date, reading_count, confidence, value_label, relation_to_200 "
        f"FROM {HISTORY_TABLE}"
    )
    clauses, params = [], []
    if cycle_id is not None:
        clauses.append("cycle_id = ?"); params.append(cycle_id)
    if meter_id is not None:
        clauses.append("meter_id = ?"); params.append(meter_id)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY archived_at ASC, history_id ASC"
    return [_row(r) for r in connection.execute(sql, params).fetchall()]


def _row(r) -> dict:
    return {
        "history_id": r[0], "forecast_id": r[1], "cycle_id": r[2], "meter_id": r[3],
        "forecast_created_at": r[4], "archived_at": r[5], "end_of_cycle_forecast": r[6],
        "cycle_to_date_consumption": r[7], "observed_daily_rate": r[8], "remaining_days": r[9], "elapsed_days": r[10],
        "cycle_start_date": r[11], "cycle_end_date": r[12], "opening_reading": r[13], "latest_reading_value": r[14],
        "latest_reading_date": r[15], "reading_count": r[16], "confidence": r[17], "value_label": r[18], "relation_to_200": r[19],
        "is_forecast": True, "is_estimate": True, "is_actual": False, "was_current_forecast": True,
    }
