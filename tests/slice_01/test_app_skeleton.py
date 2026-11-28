"""Slice 01 — app skeleton, SQLite init, root dashboard.

Functional + negative + boundary checks. No domain logic is exercised because
Slice 01 implements none. Requirements/ADRs: ADR-001, ADR-002, ADR-003, ADR-004,
ADR-006, ADR-007, ADR-009; architecture.md structure conventions (D-14).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app  # delivery-boundary/app.py
from modules import EXPECTED_MODULE_COUNT, MODULE_NAMES
import workflows  # application-workflows/workflows.py

EXPECTED_MODULES = {
    "household_management",
    "reading_management",
    "baseline_management",
    "forecasting_engine",
    "threshold_management",
    "appliance_management",
    "scenario_management",
    "billing_information",
    "history_management",
    "guidance_management",
}


@pytest.fixture()
def client(tmp_db_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_db_path))
    return TestClient(fastapi_app)


# ---------- Module registry boundary checks ----------

def test_exactly_ten_approved_domain_modules():
    # BVA on module count: 10 approved (not 9, not 11); supporting areas excluded.
    assert EXPECTED_MODULE_COUNT == 10
    assert len(MODULE_NAMES) == 10
    assert set(MODULE_NAMES) == EXPECTED_MODULES
    assert len(set(MODULE_NAMES)) == 10  # no duplicates


def test_supporting_areas_are_not_domain_modules():
    assert "application-workflows" not in MODULE_NAMES
    assert "delivery-boundary" not in MODULE_NAMES


# ---------- Schema initialization ----------

def test_initialize_application_creates_infrastructure_schema(tmp_db_path: Path):
    info = workflows.initialize_application(tmp_db_path)
    assert tmp_db_path.exists()
    assert info["schema_version"] == workflows.SCHEMA_VERSION == 1
    tables = set(info["tables"])
    assert {"app_schema_migrations", "app_module_registry"} <= tables

    conn = sqlite3.connect(str(tmp_db_path))
    try:
        version = conn.execute("SELECT version FROM app_schema_migrations").fetchone()[0]
        assert version == 1
        rows = conn.execute(
            "SELECT module_name, wired_in_process FROM app_module_registry"
        ).fetchall()
        assert len(rows) == 10
        assert {r[0] for r in rows} == EXPECTED_MODULES
        assert all(r[1] == 1 for r in rows)
    finally:
        conn.close()


def test_initialize_application_is_idempotent(tmp_db_path: Path):
    # Negative / repeat-call check: running twice must not crash or duplicate.
    workflows.initialize_application(tmp_db_path)
    info = workflows.initialize_application(tmp_db_path)
    conn = sqlite3.connect(str(tmp_db_path))
    try:
        assert conn.execute("SELECT COUNT(*) FROM app_module_registry").fetchone()[0] == 10
        assert conn.execute("SELECT COUNT(*) FROM app_schema_migrations").fetchone()[0] == 1
    finally:
        conn.close()
    assert set(info["tables"]) >= {"app_schema_migrations", "app_module_registry"}


def test_initialize_application_creates_missing_parent_dirs(tmp_path: Path):
    db_path = tmp_path / "does" / "not" / "exist" / "app.db"
    workflows.initialize_application(db_path)
    assert db_path.exists()


def test_only_expected_tables_created(tmp_db_path: Path):
    info = workflows.initialize_application(tmp_db_path)
    # Slice 01 infrastructure + Slice 02 owned tables; no invented domain schema.
    # SQLite internals excluded. (Slice 01 originally asserted infra-only; updated
    # for Slice 02 which adds Household + Billing owned tables.)
    assert set(info["tables"]) == {
        "app_schema_migrations",
        "app_module_registry",
        "household_profile",
        "billing_provider_catalog",
        "billing_provider_profile",
        # Slice 03:
        "baseline_cycle",
        "baseline_meter",
        "threshold_warning_state",
        # Slice 04:
        "reading",
        # Slice 05:
        "reading_attachment",
        # Slice 07:
        "forecast_current",
        "history_forecast",
        # Slice 09:
        "threshold_config",
        # Slice 10:
        "appliance",
        "scenario",
        "scenario_result",
        # Slice 11:
        "billing_tariff",
    }


def test_unknown_module_rejected():
    # Negative: unknown module names are rejected, never silently wired.
    from modules import get_module_interface

    with pytest.raises(KeyError):
        get_module_interface("not_a_real_module")


# ---------- Root dashboard route ----------

def test_root_dashboard_returns_200(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_root_dashboard_initializes_sqlite_and_lists_all_modules(
    client: TestClient, tmp_db_path: Path
):
    response = client.get("/")
    assert response.status_code == 200
    body = response.text
    # all 10 modules rendered
    for name in EXPECTED_MODULES:
        assert name in body
    # SQLite schema initialized by the route
    assert tmp_db_path.exists()
    conn = sqlite3.connect(str(tmp_db_path))
    try:
        assert conn.execute("SELECT COUNT(*) FROM app_module_registry").fetchone()[0] == 10
        assert conn.execute("SELECT version FROM app_schema_migrations").fetchone()[0] == 1
    finally:
        conn.close()
    # semantic HTML skeleton
    assert "<main" in body
    assert "<h1" in body
    assert "<table" in body


def test_root_dashboard_is_idempotent_across_requests(client: TestClient):
    assert client.get("/").status_code == 200
    assert client.get("/").status_code == 200


def test_root_dashboard_renders_honest_scope_notices(client: TestClient):
    body = client.get("/").text.lower()
    assert "no real-time monitoring" in body
    assert "in-app only" in body
    assert "no unverified tariff" in body or "unverified tariff" in body


def test_unknown_route_returns_404(client: TestClient):
    # Negative: only GET / is defined in Slice 01.
    assert client.get("/definitely-not-a-route").status_code == 404


def test_static_stylesheet_served(client: TestClient):
    response = client.get("/static/styles.css")
    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]
