"""Published interface — Reading Management.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns manual meter-reading entry, validation, accepted readings and reading
history; derives actual cycle-to-date consumption and the cycle-to-cycle
consumption difference (D-19, D-26) and target-progress figures (D-28).
ONE-WAY dependency: Reading Management requests baseline information through
Baseline Management's published interface; Baseline Management must NOT depend
back on Reading Management (ADR-002, D-09, ADR-004).
Does NOT calculate forecasts or own billing-cycle/meter baselines.
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "reading_management"
DISPLAY_NAME = "Reading Management"

RESPONSIBILITY = (
    "Manual meter-reading entry, validation, accepted readings and reading "
    "history; derives actual cycle-to-date consumption, cycle-to-cycle "
    "difference and target progress. One-way dependency on Baseline Management. "
    "Does not calculate forecasts or own baselines."
)

OWNED_TABLES: tuple[str, ...] = ()  # Slice 01: no owned domain tables yet.
PERSISTENCE_STATUS = "No owned domain tables in Slice 01; schema hook reserved."

DEPENDS_ON = ("baseline_management",)  # one-way, published interface only


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB. Slice 01 no-op."""

    return None


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.reading_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "depends_on": list(DEPENDS_ON),
        "slice01_scaffold": True,
    }
