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
        "slice": "Slice 01 — scaffold; no domain logic implemented",
        "architecture": "Modular Monolith (ADR-001); 10 domain modules; in-process published interfaces (ADR-004)",
        "module_count": len(modules_view),
        "modules": modules_view,
        "supporting_areas_not_modules": list(SUPPORTING_AREAS_NOT_MODULES),
        "database": db_info,
        "schema_version": SCHEMA_VERSION,
        "notices": [
            "Scaffold only: no readings, forecasts, thresholds, scenarios, tariffs or guidance are produced yet.",
            "Meter readings are manual; no real-time monitoring; forecasts will always be labeled estimates with a Low/Medium/High confidence label.",
            "Warnings are in-app only; no SMS/email/push. No OCR, no appliance control, no unverified tariff/protected-status claims.",
            "No authentication or access control (deferred); PRD open questions OQ-01–OQ-24 / G-01–G-12 remain open; not human/team-validated.",
        ],
    }
