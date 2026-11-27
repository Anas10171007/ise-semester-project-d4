"""Published interface — Baseline Management.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns billing-cycle and meter-baseline information; remaining billing-cycle days.
Does NOT own meter readings or validate them. Exposes baseline information
through its published interface. NO reverse dependency on Reading Management
(ADR-002, D-09, ADR-004); Application Workflows coordinates combined use cases.
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "baseline_management"
DISPLAY_NAME = "Baseline Management"

RESPONSIBILITY = (
    "Billing-cycle and meter-baseline information; remaining billing-cycle days. "
    "Does not own meter readings or validate them; no reverse dependency on "
    "Reading Management; Application Workflows coordinates combined use cases."
)

OWNED_TABLES: tuple[str, ...] = ()  # Slice 01: no owned domain tables yet.
PERSISTENCE_STATUS = "No owned domain tables in Slice 01; schema hook reserved."

DEPENDS_ON: tuple[str, ...] = ()  # must NOT depend back on Reading Management


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB. Slice 01 no-op."""

    return None


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.baseline_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": True,
    }
