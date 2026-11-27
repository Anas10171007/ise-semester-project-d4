"""Published interface — Guidance Management.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns user-facing explanations and consumption guidance. Does NOT independently
alter forecast confidence/status, readings, forecasts or warning states.
PERSISTENCE NOT DECIDED: no persistence responsibility has been assigned
(architecture.md §7); no owned tables are created. Guidance is not triggered or
composed in Slice 01.
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "guidance_management"
DISPLAY_NAME = "Guidance Management"

RESPONSIBILITY = (
    "User-facing explanations and consumption guidance; does not independently "
    "alter forecast confidence/status, readings, forecasts or warning states."
)

OWNED_TABLES: tuple[str, ...] = ()  # persistence not decided; no tables
PERSISTENCE_STATUS = (
    "No persistence responsibility assigned (architecture.md §7); no owned tables."
)


def initialize_schema(connection: sqlite3.Connection) -> None:
    """No-op: Guidance Management persistence has not been decided."""

    return None


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.guidance_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": True,
    }
