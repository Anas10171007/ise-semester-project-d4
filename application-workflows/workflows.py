"""Application Workflows — Slice 01 scaffold.

Cross-module coordination ONLY through published interfaces (ADR-004, ADR-006).
This file contains no domain business rules and owns no domain data.

Slice 01 scope:
- initialize the shared SQLite database (infrastructure schema) and invoke each
  domain module's published ``initialize_schema`` hook in-process;
- assemble root-dashboard view state by calling each module's published
  ``status()``.

SQLite infrastructure tables created here are NOT module-owned domain data:
- ``app_schema_migrations`` — applied schema version ledger;
- ``app_module_registry``  — which modules are wired in-process (no domain data).

Domain modules own their data in module-prefixed tables created via their own
published ``initialize_schema`` hooks (none own tables yet in Slice 01;
Guidance Management persistence is not decided — architecture.md §7).
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # allow running with only application-workflows on path
    sys.path.insert(0, str(ROOT))

from modules import MODULE_NAMES, get_module_interface  # noqa: E402

SCHEMA_VERSION = 1
SCHEMA_DESCRIPTION = "Slice 01 scaffold: shared DB + module registry infrastructure"

APP_TABLE_SCHEMA_MIGRATIONS = "app_schema_migrations"
APP_TABLE_MODULE_REGISTRY = "app_module_registry"

_INFRA_SCHEMA_STATEMENTS = (
    f"""
    CREATE TABLE IF NOT EXISTS {APP_TABLE_SCHEMA_MIGRATIONS} (
        version     INTEGER PRIMARY KEY,
        applied_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
        description TEXT NOT NULL
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {APP_TABLE_MODULE_REGISTRY} (
        module_name        TEXT PRIMARY KEY,
        display_name       TEXT NOT NULL,
        responsibility     TEXT NOT NULL,
        published_interface TEXT NOT NULL,
        wired_in_process   INTEGER NOT NULL CHECK (wired_in_process IN (0, 1)),
        registered_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
    )
    """,
)

SUPPORTING_AREAS_NOT_MODULES = ("application-workflows", "delivery-boundary")


def initialize_application(db_path: str | Path) -> dict:
    """Create/upgrade the shared SQLite schema. Idempotent.

    Returns a dict describing the database state. No domain records are created.
    """

    db_path = Path(db_path)
    if db_path.parent and str(db_path.parent) not in ("", "."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(db_path))
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:  # single transaction: all-or-nothing
            # Let each domain module create its own owned tables (no-op stubs in Slice 01).
            for module_name in MODULE_NAMES:
                interface = get_module_interface(module_name)
                interface.initialize_schema(connection)

            for statement in _INFRA_SCHEMA_STATEMENTS:
                connection.execute(statement)

            connection.execute(
                f"INSERT OR IGNORE INTO {APP_TABLE_SCHEMA_MIGRATIONS} (version, description) VALUES (?, ?)",
                (SCHEMA_VERSION, SCHEMA_DESCRIPTION),
            )

            for module_name in MODULE_NAMES:
                interface = get_module_interface(module_name)
                info = interface.status()
                connection.execute(
                    f"""
                    INSERT OR REPLACE INTO {APP_TABLE_MODULE_REGISTRY}
                        (module_name, display_name, responsibility, published_interface, wired_in_process)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        info["module"],
                        info["display_name"],
                        getattr(interface, "RESPONSIBILITY", ""),
                        info["published_interface"],
                        1 if info["wired_in_process"] else 0,
                    ),
                )

        tables = _list_tables(connection)
    finally:
        connection.close()

    return {"db_path": str(db_path), "schema_version": SCHEMA_VERSION, "tables": tables}


def _list_tables(connection: sqlite3.Connection) -> list[str]:
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return [row[0] for row in rows]


def get_root_dashboard_state(db_path: str | Path) -> dict:
    """Assemble root-dashboard view state (view composition data only).

    Calls every domain module's published interface in-process. Contains no
    domain business rules.
    """

    db_info = initialize_application(db_path)

    modules_view = []
    for module_name in MODULE_NAMES:
        interface = get_module_interface(module_name)
        info = interface.status()
        modules_view.append(
            {
                "module": info["module"],
                "display_name": info["display_name"],
                "wired_in_process": info["wired_in_process"],
                "published_interface": info["published_interface"],
                "owned_tables": info.get("owned_tables", []),
            }
        )

    return {
        "title": "Household Electricity Consumption Forecasting Application",
        "slice": "Slice 02 — household + provider settings implemented; no readings/forecasts/thresholds/scenarios/verified tariffs yet",
        "architecture": "Modular Monolith (ADR-001); 10 domain modules; in-process published interfaces (ADR-004)",
        "module_count": len(modules_view),
        "modules": modules_view,
        "supporting_areas_not_modules": list(SUPPORTING_AREAS_NOT_MODULES),
        "database": db_info,
        "schema_version": SCHEMA_VERSION,
        "notices": [
            "No readings, forecasts, thresholds, scenarios, verified tariffs or guidance are produced in this slice.",
            "Meter readings are manual; no real-time monitoring; forecasts will always be labeled estimates with a Low/Medium/High confidence label.",
            "Warnings are in-app only; no SMS/email/push. No OCR, no appliance control, no unverified tariff/protected-status claims.",
            "No authentication or access control (deferred); PRD open questions OQ-01–OQ-24 / G-01–G-12 remain open; not human/team-validated.",
        ],
    }


# ---------------------------------------------------------------------------
# Slice 02 — Household Profile Setup, Reuse Across Cycles & Provider Management
# (FR-07.1, FR-07.2, FR-07.3; EC-44, EC-45)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# No domain business rules here: household label persistence is owned by
# Household Management; provider selection + verification clearing (EC-45) is
# owned by Billing Information. No domain data owned here. No direct DB queries
# on module-owned tables. Provider optional; blank household label allowed;
# readings + billing dates are NEVER carried over (FR-07.3).
# ---------------------------------------------------------------------------

def _connect(db_path: str | Path) -> sqlite3.Connection:
    """Open the shared SQLite DB for transaction scope. Not a domain query."""

    connection = sqlite3.connect(str(db_path))
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _household_module():
    return get_module_interface("household_management")


def _billing_module():
    return get_module_interface("billing_information")


def get_household_settings(db_path: str | Path) -> dict:
    """Assemble Household & Provider Settings view state via published interfaces."""

    db_path = Path(db_path)
    initialize_application(db_path)
    household = _household_module()
    billing = _billing_module()
    connection = _connect(db_path)
    try:
        profile = household.get_profile(connection)
        selected_provider = billing.get_selected_provider(connection)
        verification = billing.get_provider_verification(connection)
        catalog = billing.list_provider_catalog(connection)
    finally:
        connection.close()

    return {
        "household_label": profile["household_label"],
        "household_id": profile["household_id"],
        "selected_provider": selected_provider,
        "selected_provider_id": (selected_provider or {}).get("provider_id"),
        "provider_catalog": catalog,
        "tariff_verification": verification,
        "notices": [
            "Household label is optional; a blank label never blocks saving or forecasting.",
            "Provider is optional; it is not required for forecasting.",
            "Provider name in the list is NOT a claim of verified tariff or eligibility coverage; no verified tariffs are added here (BR-11, OQ-01/OQ-02/OQ-13).",
            "Changing the provider clears any prior provider-specific tariff verification status (EC-45); old-provider rules are never applied to a new provider.",
            "Meter readings and billing dates are never carried over across cycles (FR-07.3).",
            "No authentication or multi-user/multi-household; in-app only; no unverified billing claims.",
        ],
    }


def save_household_settings(
    db_path: str | Path,
    household_label: str | None,
    provider_id: str | None,
) -> dict:
    """Persist household label + selected provider in ONE transaction.

    Coordinates two owners; domain rules stay in modules. Unknown provider_id
    raises ValueError and rolls back (no partial save; prior state kept).
    """

    db_path = Path(db_path)
    initialize_application(db_path)
    household = _household_module()
    billing = _billing_module()
    connection = _connect(db_path)
    try:
        with connection:
            household.set_household_label(connection, household_label)
            billing.set_selected_provider(connection, provider_id)
    finally:
        connection.close()
    return get_household_settings(db_path)


def update_household_label(db_path: str | Path, household_label: str | None) -> dict:
    """Edit persisted common household label (EC-44); provider untouched."""

    db_path = Path(db_path)
    initialize_application(db_path)
    household = _household_module()
    connection = _connect(db_path)
    try:
        with connection:
            household.set_household_label(connection, household_label)
    finally:
        connection.close()
    return get_household_settings(db_path)


def update_selected_provider(db_path: str | Path, provider_id: str | None) -> dict:
    """Edit/clear selected provider (EC-44); EC-45 verification clearing owned by Billing Information."""

    db_path = Path(db_path)
    initialize_application(db_path)
    billing = _billing_module()
    connection = _connect(db_path)
    try:
        with connection:
            billing.set_selected_provider(connection, provider_id)
    finally:
        connection.close()
    return get_household_settings(db_path)


def get_new_cycle_prefill(db_path: str | Path) -> dict:
    """FR-07.2 + FR-07.3: pre-populate saved COMMON details for a new cycle.

    Returns only reusable saved household label + provider. Meter readings and
    billing dates are NEVER carried over across cycles; caller must
    enter fresh reading + billing dates. No reading data is read here.
    """

    settings = get_household_settings(db_path)
    selected = settings["selected_provider"]
    return {
        # reusable common details (FR-07.1/07.2, EC-44)
        "household_label": settings["household_label"],
        "provider_id": settings["selected_provider_id"],
        "provider_name": (selected or {}).get("provider_name"),
        # FR-07.3 — never carried over; explicit None for clarity
        "meter_reading": None,
        "reading_value": None,
        "reading_date": None,
        "billing_start_date": None,
        "billing_end_date": None,
        "start_date": None,
        "end_date": None,
        "opening_reading": None,
        "readings_carried_over": False,
        "billing_dates_carried_over": False,
        "note": (
            "Saved household + provider details are pre-populated (FR-07.2); "
            "meter readings and billing dates are NOT carried over — enter fresh "
            "reading + billing dates for the new cycle (FR-07.3)."
        ),
    }
