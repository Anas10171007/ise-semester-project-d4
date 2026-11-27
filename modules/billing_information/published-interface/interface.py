"""Published interface — Billing Information.

Cross-module access goes through this file only; ``internal/`` is private.
Slice 01 scaffold: no domain logic, no owned tables yet.
Owns selected electricity provider information and verified tariff information;
billing explanations. Billing explanations require applicable VERIFIED
information; missing/outdated/unverified coverage is disclosed; no universal
provider coverage or bill-amount/protected-status claims (BR-11, CON-08,
CON-10). Forecasting must NOT depend on tariff availability (FR-08.3).
"""

from __future__ import annotations

import sqlite3

MODULE_NAME = "billing_information"
DISPLAY_NAME = "Billing Information"

RESPONSIBILITY = (
    "Selected provider information and verified tariff information; billing "
    "explanations only when applicable information is verified; disclose "
    "missing/outdated/unverified; forecasting independent of tariffs."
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
        "published_interface": "modules.billing_information.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": True,
    }
