"""Scenario Management — internal persistence (PRIVATE).

Owns `scenario` + `scenario_result` (+ planned limits) in shared SQLite DB.
Slice 10 (FR-02.2, FR-02.3, FR-02.4; BR-16; CON-07; no scenario contamination).

**Scenario Management -> Forecasting Engine** published for scenario calc;
scenario results SEPARATE from actual readings, typical/normal forecasts, normal
warnings; **scenario-only threshold comparison doesn't alter normal warning
states;** planned usage limits affect only what-if; not assumed followed; no
appliance control; no guaranteed savings. **OQ-21 no independent scenario alerts
(ratified ADR-009); PRD OQ-21 open.**

Nothing here touches reading/forecast/warning/appliance tables.
"""

from __future__ import annotations

import sqlite3
import uuid

SCENARIO_TABLE = "scenario"
RESULT_TABLE = "scenario_result"

_SCHEMA_SCENARIO = f"""
CREATE TABLE IF NOT EXISTS {SCENARIO_TABLE} (
    scenario_id  TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    cycle_id     TEXT,
    meter_id     TEXT,
    planned_limits TEXT NOT NULL DEFAULT '[]',   -- JSON list of {{appliance_id, planned_daily_hours}}; scenario-only
    notes        TEXT,
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""

_SCHEMA_RESULT = f"""
CREATE TABLE IF NOT EXISTS {RESULT_TABLE} (
    result_id     TEXT PRIMARY KEY,
    scenario_id   TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    typical_forecast REAL,
    scenario_forecast REAL,
    confidence    TEXT,
    label         TEXT,
    is_scenario   INTEGER NOT NULL DEFAULT 1 CHECK (is_scenario = 1),
    payload       TEXT
)
"""

import json


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA_SCENARIO)
    connection.execute(_SCHEMA_RESULT)


def create_scenario(connection, *, name, planned_limits=None, cycle_id=None, meter_id=None, notes=None, scenario_id=None) -> dict:
    if name is None or str(name).strip() == "":
        raise ValueError("Scenario name required.")
    sid = (scenario_id or f"scenario-{uuid.uuid4().hex}").strip()
    # validate planned limits shape; nothing invented; numeric planned hours; scenario-only
    norm_limits = []
    for pl in (planned_limits or []):
        aid = pl.get("appliance_id")
        hours = pl.get("planned_daily_hours")
        try:
            hours = None if hours in (None, "") else float(hours)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Invalid planned_daily_hours {hours!r}; numeric required.") from exc
        if hours is not None and hours < 0:
            raise ValueError("planned_daily_hours cannot be negative.")
        norm_limits.append({"appliance_id": aid, "planned_daily_hours": hours})
    connection.execute(
        f"INSERT INTO {SCENARIO_TABLE} (scenario_id, name, cycle_id, meter_id, planned_limits, notes) VALUES (?, ?, ?, ?, ?, ?)",
        (sid, str(name).strip(), cycle_id, meter_id, json.dumps(norm_limits), notes),
    )
    return get_scenario(connection, sid)


def get_scenario(connection, scenario_id) -> dict | None:
    row = connection.execute(
        f"SELECT scenario_id, name, cycle_id, meter_id, planned_limits, notes, created_at FROM {SCENARIO_TABLE} WHERE scenario_id = ?",
        (scenario_id,),
    ).fetchone()
    if row is None:
        return None
    return {"scenario_id": row[0], "name": row[1], "cycle_id": row[2], "meter_id": row[3],
            "planned_limits": json.loads(row[4] or "[]"), "notes": row[5], "created_at": row[6]}


def list_scenarios(connection) -> list[dict]:
    rows = connection.execute(f"SELECT scenario_id FROM {SCENARIO_TABLE} ORDER BY created_at ASC").fetchall()
    return [get_scenario(connection, r[0]) for r in rows]


def remove_scenario(connection, scenario_id) -> bool:
    connection.execute(f"DELETE FROM {SCENARIO_TABLE} WHERE scenario_id = ?", (scenario_id,))
    connection.execute(f"DELETE FROM {RESULT_TABLE} WHERE scenario_id = ?", (scenario_id,))
    return True


def save_result(connection, *, scenario_id, result: dict, result_id=None) -> dict:
    rid = (result_id or f"scenario-result-{uuid.uuid4().hex}").strip()
    connection.execute(
        f"INSERT INTO {RESULT_TABLE} (result_id, scenario_id, typical_forecast, scenario_forecast, confidence, label, is_scenario, payload) VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
        (rid, scenario_id, result.get("typical_forecast"), result.get("scenario_forecast"),
         result.get("confidence"), result.get("label"), json.dumps(result)),
    )
    return {"result_id": rid, "scenario_id": scenario_id, **result}
