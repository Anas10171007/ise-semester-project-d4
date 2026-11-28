"""Slice 02 — Household Profile Setup, Reuse Across Cycles & Provider Management.

Functional + negative + EP/BVA. Strict vertical slice:
UI (delivery-boundary) -> application-workflows -> published-interface ->
internal repository -> SQLite -> tests.

Requirements: FR-07.1, FR-07.2, FR-07.3, FR-07.4(no appliance change here);
EC-44, EC-45; BR-11 (no unverified tariffs); CON-10 (no universal coverage);
ADR-001/002/003/004/006/007/009. No invented rules; OQ-11/OQ-22 remain open
in PRD; ratified working decisions per ADR-009 used only as recorded.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

# ---------- fixtures ----------

@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db = tmp_path / "data" / "app.db"
    monkeypatch.setenv("APP_DB_PATH", str(db))
    return TestClient(fastapi_app)


@pytest.fixture()
def conn(db_path: Path):
    workflows.initialize_application(db_path)
    c = sqlite3.connect(str(db_path))
    c.execute("PRAGMA foreign_keys = ON")
    yield c
    c.close()


household = get_module_interface("household_management")
billing = get_module_interface("billing_information")

PAKISTANI = {"IESCO", "LESCO", "K-Electric", "MEPCO", "FESCO", "PESCO", "HESCO", "SEPCO", "QESCO", "TESCO"}


# ---------- module structure / ownership ----------

def test_household_management_published_interface_and_internal_repo():
    assert household.MODULE_NAME == "household_management"
    assert "household_profile" in household.OWNED_TABLES
    assert callable(household.initialize_schema)
    assert callable(household.get_profile)
    assert callable(household.set_household_label)
    assert household.status()["wired_in_process"] is True


def test_billing_information_published_interface_and_provider_storage():
    assert billing.MODULE_NAME == "billing_information"
    assert "billing_provider_catalog" in billing.OWNED_TABLES
    assert "billing_provider_profile" in billing.OWNED_TABLES
    assert callable(billing.initialize_schema)
    assert callable(billing.list_provider_catalog)
    assert callable(billing.set_selected_provider)
    assert callable(billing.get_selected_provider)
    assert callable(billing.get_provider_verification)
    assert callable(billing.clear_provider_verification)


# ---------- provider catalog ----------

def test_provider_catalog_contains_required_pakistani_providers_and_other(conn):
    names = {p["provider_name"] for p in billing.list_provider_catalog(conn)}
    assert PAKISTANI <= names
    assert "Other/Unlisted" in names
    assert billing.OTHER_UNLISTED_PROVIDER_NAME == "Other/Unlisted"
    # selection list is NOT a tariff verification claim
    assert all(p["coverage_verified"] is False for p in billing.list_provider_catalog(conn))


def test_provider_selection_is_optional(conn):
    assert billing.get_selected_provider(conn) is None
    assert billing.set_selected_provider(conn, None) is None
    assert billing.get_selected_provider(conn) is None


# ---------- FR-07.1 create/edit/persist + FR-07.2 reuse + EC-44 ----------

def test_create_edit_persist_household_label_and_provider(db_path: Path):
    # create
    saved = workflows.save_household_settings(db_path, household_label="Home", provider_id="iesco")
    assert saved["household_label"] == "Home"
    assert saved["selected_provider_id"] == "iesco"
    assert saved["selected_provider"]["provider_name"] == "IESCO"
    # reload -> persists
    again = workflows.get_household_settings(db_path)
    assert again["household_label"] == "Home"
    assert again["selected_provider_id"] == "iesco"
    # edit -> updates persist (EC-44)
    edited = workflows.save_household_settings(db_path, household_label="Apartment", provider_id="lesco")
    assert edited["household_label"] == "Apartment"
    assert edited["selected_provider"]["provider_name"] == "LESCO"
    reloaded = workflows.get_household_settings(db_path)
    assert reloaded["household_label"] == "Apartment"
    assert reloaded["selected_provider_id"] == "lesco"


def test_update_helpers_persist_edits(db_path: Path):
    workflows.save_household_settings(db_path, household_label="Home", provider_id="iesco")
    workflows.update_household_label(db_path, "Renamed")
    assert workflows.get_household_settings(db_path)["household_label"] == "Renamed"
    workflows.update_selected_provider(db_path, "mepco")
    assert workflows.get_household_settings(db_path)["selected_provider_id"] == "mepco"


def test_saved_common_details_prepopulate_new_cycle(db_path: Path):
    workflows.save_household_settings(db_path, household_label="Home", provider_id="iesco")
    prefill = workflows.get_new_cycle_prefill(db_path)
    assert prefill["household_label"] == "Home"
    assert prefill["provider_id"] == "iesco"
    assert prefill["provider_name"] == "IESCO"
    # FR-07.3 — meter readings + billing dates NEVER carried over
    for key in ("meter_reading", "reading_value", "reading_date",
                "billing_start_date", "billing_end_date", "start_date", "end_date", "opening_reading"):
        assert prefill[key] is None, key
    assert prefill["readings_carried_over"] is False
    assert prefill["billing_dates_carried_over"] is False


def test_household_stores_no_reading_or_billing_data(conn):
    household.set_household_label(conn, "Home")
    cols = [r[1] for r in conn.execute("PRAGMA table_info(household_profile)").fetchall()]
    assert {"household_id", "household_label", "created_at", "updated_at"} <= set(cols)
    # no reading/billing data; `monthly_target` (FR-17/D-16) added Slice 12, separate from readings + thresholds
    for forbidden in ("reading", "reading_value", "reading_date", "start_date", "end_date", "opening_reading", "meter_id"):
        assert forbidden not in cols


# ---------- negative / blank label ----------

def test_blank_household_label_still_works_without_blocking(db_path: Path):
    saved = workflows.save_household_settings(db_path, household_label="", provider_id=None)
    assert saved["household_label"] == ""
    assert workflows.get_household_settings(db_path)["household_label"] == ""
    prefill = workflows.get_new_cycle_prefill(db_path)
    assert prefill["household_label"] == ""  # no blocking


def test_blank_label_none_allowed(conn):
    prof = household.set_household_label(conn, None)
    assert prof["household_label"] == ""


def test_unknown_provider_rejected_and_state_unchanged(conn):
    billing.set_selected_provider(conn, "iesco")
    with pytest.raises(ValueError):
        billing.set_selected_provider(conn, "not_a_real_provider")
    # unknown rejected WITHOUT changing current selection
    assert billing.get_selected_provider(conn)["provider_id"] == "iesco"


def test_unknown_provider_in_combined_save_rolls_back_label(db_path: Path):
    workflows.save_household_settings(db_path, household_label="Home", provider_id="iesco")
    with pytest.raises(ValueError):
        workflows.save_household_settings(db_path, household_label="CHANGED", provider_id="bogus_provider")
    # atomic: label NOT changed when provider invalid
    state = workflows.get_household_settings(db_path)
    assert state["household_label"] == "Home"
    assert state["selected_provider_id"] == "iesco"


# ---------- EC-45 provider change clears tariff verification ----------

def _seed_verified(conn, provider_id: str):
    """Simulate a (later-slice) verified provider-specific tariff state."""
    conn.execute(
        """
        UPDATE billing_provider_profile
        SET selected_provider_id = ?,
            tariff_verification_status = 'verified',
            tariff_source_reference = 'https://example.invalid/official-source',
            tariff_verified_at = '2026-11-01',
            tariff_scope_note = 'residential; scope example'
        WHERE profile_id = 1
        """,
        (provider_id,),
    )
    conn.commit()


def test_provider_change_clears_prior_tariff_verification(conn):
    billing.set_selected_provider(conn, "iesco")
    _seed_verified(conn, "iesco")
    before = billing.get_provider_verification(conn)
    assert before["tariff_verified"] is True
    assert before["tariff_verification_status"] == "verified"
    assert before["tariff_source_reference"]

    # change Provider A -> Provider B (EC-45)
    billing.set_selected_provider(conn, "lesco")

    after = billing.get_provider_verification(conn)
    assert after["tariff_verification_status"] == billing.TARIFF_VERIFICATION_UNVERIFIED
    assert after["tariff_verified"] is False
    assert after["tariff_source_reference"] is None
    assert after["tariff_verified_at"] is None
    assert after["tariff_scope_note"] is None
    # selected provider itself is now B
    assert billing.get_selected_provider(conn)["provider_id"] == "lesco"


def test_change_to_other_unlisted_clears_verification(conn):
    billing.set_selected_provider(conn, "iesco")
    _seed_verified(conn, "iesco")
    billing.set_selected_provider(conn, billing.OTHER_UNLISTED_PROVIDER_ID)
    after = billing.get_provider_verification(conn)
    assert after["tariff_verified"] is False
    assert after["tariff_verification_status"] == "unverified"
    assert billing.get_selected_provider(conn)["provider_id"] == "other_unlisted"


def test_clearing_provider_clears_verification(conn):
    billing.set_selected_provider(conn, "iesco")
    _seed_verified(conn, "iesco")
    billing.set_selected_provider(conn, None)
    assert billing.get_selected_provider(conn) is None
    assert billing.get_provider_verification(conn)["tariff_verified"] is False


def test_resaving_same_provider_does_not_clear(conn):
    billing.set_selected_provider(conn, "iesco")
    _seed_verified(conn, "iesco")
    billing.set_selected_provider(conn, "iesco")  # same provider re-saved
    assert billing.get_provider_verification(conn)["tariff_verified"] is True


def test_no_verified_tariff_created_in_slice02(conn):
    billing.set_selected_provider(conn, "iesco")
    v = billing.get_provider_verification(conn)
    assert v["tariff_verification_status"] == "unverified"
    assert v["tariff_verified"] is False
    assert v["tariff_source_reference"] is None
    # no verified tariff rules CREATED in Slice 02 (structure added later; `billing_tariff` may exist in Slice 11 but no verified rows here)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    if "billing_tariff" in tables:
        assert conn.execute("SELECT COUNT(*) FROM billing_tariff").fetchone()[0] == 0  # no verified tariff facts
    assert "billing_tariff_rules" not in tables


# ---------- ownership isolation ----------

def test_household_does_not_own_provider(conn):
    household.set_household_label(conn, "Home")
    cols = [r[1] for r in conn.execute("PRAGMA table_info(household_profile)").fetchall()]
    assert "provider_id" not in cols and "provider" not in cols


def test_billing_does_not_own_household_label(conn):
    billing.set_selected_provider(conn, "iesco")
    cols = [r[1] for r in conn.execute("PRAGMA table_info(billing_provider_profile)").fetchall()]
    assert "household_label" not in cols


def test_monthly_target_not_added_in_slice02(conn):
    # FR-17/D-16 target is Slice 12 (Household-owned, NOT Threshold); Slice 02 itself does not create it.
    household.set_household_label(conn, "Home")
    # target is household-level, NOT in Threshold Management tables
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    assert not any("target" in t and t.startswith("threshold") for t in tables)
    # no monthly target SET in slice 2 (unset until Slice 12)
    assert household.get_monthly_target(conn) is None


# ---------- strict vertical slice: UI -> workflows -> published -> SQLite ----------

def test_settings_page_renders_and_persists_via_ui(client: TestClient):
    # GET renders
    r = client.get("/settings")
    assert r.status_code == 200
    assert "Household" in r.text and "provider" in r.text.lower()
    for name in PAKISTANI | {"Other/Unlisted"}:
        assert name in r.text
    # blank label + provider none allowed
    r = client.post("/settings", data={"household_label": "", "provider_id": ""}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/settings"
    # save
    r = client.post("/settings", data={"household_label": "Home", "provider_id": "iesco"}, follow_redirects=False)
    assert r.status_code == 303
    # reload -> persisted + pre-populated
    page = client.get("/settings").text
    assert 'value="Home"' in page
    assert "IESCO" in page
    # honesty notices
    assert "not a claim of verified tariff" in page.lower() or "not a claim of verified tariff or eligibility" in page.lower()
    assert "never" in page.lower() and "carried over" in page.lower()


def test_ui_edit_provider_clears_verification(client: TestClient, tmp_path: Path):
    # reach DB created by app
    db = tmp_path / "data" / "app.db"
    client.post("/settings", data={"household_label": "Home", "provider_id": "iesco"}, follow_redirects=False)
    # seed verified state on owned table (simulating later slice), then change provider via UI
    c = sqlite3.connect(str(db))
    c.execute("UPDATE billing_provider_profile SET tariff_verification_status='verified', tariff_source_reference='x' WHERE profile_id=1")
    c.commit(); c.close()
    client.post("/settings", data={"household_label": "Home", "provider_id": "mepco"}, follow_redirects=False)
    page = client.get("/settings").text
    assert "unverified" in page
    # provider changed
    assert "MEPCO" in page


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
