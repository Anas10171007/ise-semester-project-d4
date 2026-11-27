"""Published interface — Appliance Management.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns appliance and typical-use information. Does NOT control appliances or
assert that planned usage is followed (BR-16, CON-07). Incomplete appliance
data is disclosed as a forecast limitation, never invented (BR-17).
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "appliance_management"
DISPLAY_NAME = "Appliance Management"

RESPONSIBILITY = (
    "Appliance information and typical-use information. Does not control "
    "appliances or assert that planned usage is followed."
)

OWNED_TABLES: tuple[str, ...] = ()  # Slice 01: no owned domain tables yet.
PERSISTENCE_STATUS = "No owned domain tables in Slice 01; schema hook reserved."


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB. Slice 01 no-op."""

    return None


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.appliance_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": True,
    }
