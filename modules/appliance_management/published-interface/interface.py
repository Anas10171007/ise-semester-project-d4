"""Published interface — Appliance Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns appliance and typical-use information. Does NOT control appliances or
assert that planned usage is followed (BR-16, CON-07); appliance info is NOT
evidence of actual consumption (FR-07.4); no appliance data invented;
incomplete/missing appliance data disclosed as a forecast limitation, meter-
based forecasting still works (BR-17, FR-02.5, EC-04, EC-19, EC-24).

Slice 10 implements (FR-02.1 add/edit/remove; FR-02.2 typical-use + planned
limits handled by Scenario; FR-02.5/BR-17): `appliance` table; `add_appliance`,
`edit_appliance`, `remove_appliance`, `list_appliances`, `get_appliance`,
`appliance_limitations`, `initialize_schema`. Planned usage limits are NOT
stored here (Scenario Management); nothing applied to normal forecasts/warnings.
"""

from __future__ import annotations

import sqlite3

from modules.appliance_management.internal import repository as _repo

MODULE_NAME = "appliance_management"
DISPLAY_NAME = "Appliance Management"

RESPONSIBILITY = (
    "Appliance information and typical-use information. Does not control "
    "appliances or assert that planned usage is followed."
)

OWNED_TABLES: tuple[str, ...] = (_repo.TABLE,)
PERSISTENCE_STATUS = "Slice 10: owns appliance; incomplete disclosed; no invented; no control."


def initialize_schema(connection: sqlite3.Connection) -> None:
    _repo.initialize_schema(connection)


def add_appliance(connection, *, name, wattage_w=None, estimated_daily_kwh=None, typical_daily_hours=None, appliance_id=None) -> dict:
    return _repo.add_appliance(connection, name=name, wattage_w=wattage_w, estimated_daily_kwh=estimated_daily_kwh, typical_daily_hours=typical_daily_hours, appliance_id=appliance_id)


def edit_appliance(connection, appliance_id, **fields) -> dict:
    return _repo.edit_appliance(connection, appliance_id, **fields)


def remove_appliance(connection, appliance_id) -> bool:
    return _repo.remove_appliance(connection, appliance_id)


def list_appliances(connection) -> list[dict]:
    return _repo.list_appliances(connection)


def get_appliance(connection, appliance_id) -> dict | None:
    return _repo.get_appliance(connection, appliance_id)


def appliance_limitations(connection) -> list[dict]:
    return _repo.appliance_limitations(connection)


def status() -> dict:
    return {"module": MODULE_NAME, "display_name": DISPLAY_NAME, "wired_in_process": True,
            "published_interface": "modules.appliance_management.published-interface/interface.py",
            "owned_tables": list(OWNED_TABLES), "slice01_scaffold": False, "slice10_implemented": True}
