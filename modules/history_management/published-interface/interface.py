"""Published interface — History Management.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns preservation and retrieval of historical forecast records. Does NOT own
meter-reading history (Reading Management does). Application Workflows
coordinates the atomic handoff when a new current forecast replaces the previous
current forecast: preserve previous + replace current in ONE transaction, and
never store intermediate/failed calculations (ADR-008, D-07, NFR-04).
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "history_management"
DISPLAY_NAME = "History Management"

RESPONSIBILITY = (
    "Preservation and retrieval of historical forecast records; does not own "
    "meter-reading history; atomic preserve-previous + replace-current handoff "
    "coordinated by Application Workflows."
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
        "published_interface": "modules.history_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": True,
    }
