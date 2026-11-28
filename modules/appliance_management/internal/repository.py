"""Appliance Management — internal persistence (PRIVATE).

Owns `appliance` in the shared SQLite DB. Slice 10 (FR-02.1, FR-02.2, FR-02.5,
BR-17; EC-04, EC-19, EC-20, EC-24; no invented values; no appliance control;
not evidence of actual consumption; planned limits separate in Scenario).

`appliance(appliance_id, name, wattage_w, estimated_daily_kwh, typical_daily_hours)`:
- name required; usage fields OPTIONAL; **incomplete disclosed, never invented**;
- add / edit / remove; appliance info retained until changed/removed;
- `wattage_w` numeric Watts (kW = /1000); `estimated_daily_kwh` numeric;
  `typical_daily_hours` numeric; non-negative; nothing fabricated.
"""

from __future__ import annotations

import sqlite3
import uuid

TABLE = "appliance"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    appliance_id     TEXT PRIMARY KEY,
    name             TEXT NOT NULL,
    wattage_w        REAL,
    estimated_daily_kwh REAL,
    typical_daily_hours REAL,
    created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA)


def _num_or_none(value):
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return None
    try:
        n = float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid numeric value {value!r}; reject non-numeric; nothing invented.") from exc
    if n != n or n in (float("inf"), float("-inf")):
        raise ValueError(f"Invalid numeric value {value!r}; require finite.")
    if n < 0:
        raise ValueError(f"Invalid numeric value {value!r}; negative not allowed; nothing invented.")
    return n


def add_appliance(connection, *, name, wattage_w=None, estimated_daily_kwh=None, typical_daily_hours=None, appliance_id=None) -> dict:
    if name is None or str(name).strip() == "":
        raise ValueError("Appliance name required.")
    aid = (appliance_id or f"appliance-{uuid.uuid4().hex}").strip()
    connection.execute(
        f"INSERT INTO {TABLE} (appliance_id, name, wattage_w, estimated_daily_kwh, typical_daily_hours) VALUES (?, ?, ?, ?, ?)",
        (aid, str(name).strip(), _num_or_none(wattage_w), _num_or_none(estimated_daily_kwh), _num_or_none(typical_daily_hours)),
    )
    return get_appliance(connection, aid)


def edit_appliance(connection, appliance_id, *, name=None, wattage_w=..., estimated_daily_kwh=..., typical_daily_hours=...) -> dict:
    cur = get_appliance(connection, appliance_id)
    if cur is None:
        raise ValueError(f"Unknown appliance {appliance_id!r}.")
    new_name = cur["name"] if name is None else str(name).strip()
    if new_name == "":
        raise ValueError("Appliance name required.")
    w = cur["wattage_w"] if wattage_w is ... else _num_or_none(wattage_w)
    k = cur["estimated_daily_kwh"] if estimated_daily_kwh is ... else _num_or_none(estimated_daily_kwh)
    h = cur["typical_daily_hours"] if typical_daily_hours is ... else _num_or_none(typical_daily_hours)
    connection.execute(
        f"UPDATE {TABLE} SET name=?, wattage_w=?, estimated_daily_kwh=?, typical_daily_hours=?, updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE appliance_id=?",
        (new_name, w, k, h, appliance_id),
    )
    return get_appliance(connection, appliance_id)


def remove_appliance(connection, appliance_id) -> bool:
    connection.execute(f"DELETE FROM {TABLE} WHERE appliance_id = ?", (appliance_id,))
    return True


def get_appliance(connection, appliance_id) -> dict | None:
    row = connection.execute(
        f"SELECT appliance_id, name, wattage_w, estimated_daily_kwh, typical_daily_hours FROM {TABLE} WHERE appliance_id = ?",
        (appliance_id,),
    ).fetchone()
    return _row(row) if row else None


def list_appliances(connection) -> list[dict]:
    rows = connection.execute(
        f"SELECT appliance_id, name, wattage_w, estimated_daily_kwh, typical_daily_hours FROM {TABLE} ORDER BY name ASC"
    ).fetchall()
    return [_row(r) for r in rows]


def appliance_limitations(connection) -> list[dict]:
    """BR-17 incomplete/missing appliance disclosure; nothing invented; no appliance data -> disclose."""

    appliances = list_appliances(connection)
    if not appliances:
        return [{"appliance_id": None, "name": None, "missing": ["appliance information"],
                 "note": "no appliance data; incomplete disclosed; nothing invented; meter-based forecast still runs (BR-17, EC-24)"}]
    out = []
    for a in appliances:
        missing = []
        if a["wattage_w"] is None and a["estimated_daily_kwh"] is None:
            missing.append("usage/power (wattage_w or estimated_daily_kwh)")
        if a["wattage_w"] is None:
            missing.append("wattage_w (needed for what-if reduction)")
        if a["typical_daily_hours"] is None:
            missing.append("typical_daily_hours")
        if missing:
            out.append({"appliance_id": a["appliance_id"], "name": a["name"], "missing": missing,
                        "note": "incomplete appliance data disclosed; no value invented; meter-based forecast still runs (BR-17; EC-04/19/24)"})
    return out


def _row(r) -> dict:
    return {"appliance_id": r[0], "name": r[1], "wattage_w": r[2], "estimated_daily_kwh": r[3], "typical_daily_hours": r[4]}
