"""Published interface — Threshold Management.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns threshold configuration/evaluation and NORMAL warning states (in-app only).
The mandatory 200-unit threshold cannot be removed or disabled (BR-05).
Normal warning states are separate from scenario-only threshold indications
(BR-16). Does NOT own the monthly consumption target (Household Management,
D-16, ASR-12). No external notifications (BR-20).
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "threshold_management"
DISPLAY_NAME = "Threshold Management"

RESPONSIBILITY = (
    "Threshold configuration/evaluation and normal warning states; mandatory "
    "200-unit threshold; in-app only. Separate from scenario-only indications "
    "and from the Household-owned monthly target."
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
        "published_interface": "modules.threshold_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": True,
    }
