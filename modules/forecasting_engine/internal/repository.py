"""Forecasting Engine — internal persistence (PRIVATE).

Owns `forecast_current` (current forecast) in the shared SQLite DB. Historical
forecast records are owned by History Management. Nothing outside this module
may read/write `forecast_current`. ADR-008: only a forecast that becomes
current is stored; no intermediate/failed/unavailable calculations."""

from __future__ import annotations

import sqlite3
import uuid

CURRENT_TABLE = "forecast_current"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {CURRENT_TABLE} (
    forecast_id   TEXT PRIMARY KEY,
    cycle_id      TEXT NOT NULL,
    meter_id      TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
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


def get_current_forecast(connection: sqlite3.Connection, *, cycle_id: str | None = None, meter_id: str | None = None) -> dict | None:
    sql = (
        "SELECT forecast_id, cycle_id, meter_id, created_at, end_of_cycle_forecast, cycle_to_date_consumption, "
        "observed_daily_rate, remaining_days, elapsed_days, cycle_start_date, cycle_end_date, opening_reading, "
        "latest_reading_value, latest_reading_date, reading_count, confidence, value_label, relation_to_200 "
        f"FROM {CURRENT_TABLE}"
    )
    clauses, params = [], []
    if cycle_id is not None:
        clauses.append("cycle_id = ?"); params.append(cycle_id)
    if meter_id is not None:
        clauses.append("meter_id = ?"); params.append(meter_id)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY created_at DESC, forecast_id DESC LIMIT 1"
    row = connection.execute(sql, params).fetchone()
    if row is None:
        return None
    return _row(row)


def set_current_forecast(connection: sqlite3.Connection, *, proposal: dict, forecast_id: str | None = None) -> dict:
    """Write current forecast. ADR-008 handoff coordinated by app-workflows in ONE transaction.

    Called within the caller's transaction; does NOT commit; no scenario; no
    intermediate/failed. Replaces current for scope (caller archives previous)."""

    fid = (forecast_id or f"forecast-{uuid.uuid4().hex}").strip()
    # replace current for same cycle+meter scope (caller already archived previous)
    connection.execute(
        f"DELETE FROM {CURRENT_TABLE} WHERE cycle_id = ? AND meter_id = ?",
        (proposal["cycle_id"], proposal["meter_id"]),
    )
    connection.execute(
        f"""
        INSERT INTO {CURRENT_TABLE}
            (forecast_id, cycle_id, meter_id, end_of_cycle_forecast, cycle_to_date_consumption, observed_daily_rate,
             remaining_days, elapsed_days, cycle_start_date, cycle_end_date, opening_reading, latest_reading_value,
             latest_reading_date, reading_count, confidence, value_label, relation_to_200)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            fid, proposal["cycle_id"], proposal["meter_id"], proposal["end_of_cycle_forecast"],
            proposal["cycle_to_date_consumption"], proposal["observed_daily_rate"], proposal["remaining_days"],
            proposal["elapsed_days"], proposal["cycle_start_date"], proposal["cycle_end_date"], proposal["opening_reading"],
            proposal["latest_reading_value"], proposal["latest_reading_date"], proposal["reading_count"],
            proposal["confidence"], proposal["value_label"], proposal["relation_to_200"],
        ),
    )
    return get_current_forecast(connection, cycle_id=proposal["cycle_id"], meter_id=proposal["meter_id"])


def _row(r) -> dict:
    return {
        "forecast_id": r[0], "cycle_id": r[1], "meter_id": r[2], "created_at": r[3],
        "end_of_cycle_forecast": r[4], "projected_end_of_cycle_consumption": r[4],
        "cycle_to_date_consumption": r[5], "observed_daily_rate": r[6], "remaining_days": r[7], "elapsed_days": r[8],
        "cycle_start_date": r[9], "cycle_end_date": r[10], "opening_reading": r[11], "latest_reading_value": r[12],
        "latest_reading_date": r[13], "reading_count": r[14], "confidence": r[15], "confidence_label": r[15],
        "value_label": r[16], "relation_to_200": r[17],
        "is_forecast": True, "is_estimate": True, "is_actual": False, "real_time_monitoring": False,
    }
