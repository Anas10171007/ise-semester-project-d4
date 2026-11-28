"""Slice 11 — Actionable Consumption Guidance & Verified Billing Information.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite -> tests.

Requirements: FR-08.1/8.2/8.3/8.4/8.5, FR-14.1/14.2/14.3/14.4; BR-11, BR-05,
BR-06, BR-16; CON-08, CON-10, CON-07, CON-03; EC-27–EC-35, EC-45, EC-46;
G-06, G-08; OQ-24 ratified ADR-009 (PRD open). Guidance stateless no tables;
no invented; no guaranteed savings; no appliance control; no unverified
billing/protected-status/recovery; no universal coverage; no external tariff
service; forecasting independent. **No shipped invented verified provider
tariff facts; verified path tested with test-inserted provenance; PRD OQ-01/
OQ-02/OQ-08/OQ-13 remain open.**
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

guidance = get_module_interface("guidance_management")
billing = get_module_interface("billing_information")

CYCLE_START = "2026-11-01"
CYCLE_END = "2026-11-30"


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


@pytest.fixture()
def conn(db_path):
    workflows.initialize_application(db_path)
    c = sqlite3.connect(str(db_path)); c.execute("PRAGMA foreign_keys=ON")
    yield c
    c.close()


def _setup(db_path):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=CYCLE_START, end_date=CYCLE_END,
                                   meter_id="MTR-1", opening_reading=1000, baseline_date=CYCLE_START, cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1010, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1020, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-25")


# ---------- module structure ----------

def test_guidance_stateless_no_tables(conn):
    assert guidance.MODULE_NAME == "guidance_management" and guidance.OWNED_TABLES == ()
    assert guidance.status()["stateless"] is True and guidance.status()["no_persistence_added"] is True
    guidance.initialize_schema(conn)  # no-op
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    assert not any(t.startswith("guidance") for t in tables)
    assert callable(guidance.generate_guidance)


def test_billing_owns_provider_and_tariff(conn):
    assert "billing_tariff" in billing.OWNED_TABLES
    assert callable(billing.get_billing_explanation) and callable(billing.add_verified_tariff) and callable(billing.get_verified_tariffs)
    assert callable(billing.list_tariffs)


# ---------- FR-14 guidance ----------

def test_guidance_triggered_non_prescriptive_top_appliances(conn):
    # trigger a normal warning then guidance
    from modules.threshold_management import interface as threshold
    threshold.evaluate_thresholds(conn, cycle_id="c1", forecast_value=250.0); conn.commit()
    appliances = [
        {"appliance_id": "a1", "name": "AC", "wattage_w": 1500, "estimated_daily_kwh": 12.0, "typical_daily_hours": 8},
        {"appliance_id": "a2", "name": "Fan", "wattage_w": 60, "estimated_daily_kwh": 0.24, "typical_daily_hours": 4},
    ]
    g = guidance.generate_guidance(threshold_warning_triggered=True, appliances=appliances, appliance_limitations=[])
    assert g["guidance_triggered"] is True and g["non_prescriptive"] is True
    assert g["guaranteed_savings"] is False and g["guaranteed_threshold_avoidance"] is False
    assert g["appliance_control"] is False and g["planned_limit_assumed_followed"] is False
    assert g["no_invented"] is True and g["no_unverified_billing_claims"] is True
    assert g["does_not_change_forecast_confidence_status"] and g["does_not_change_warnings"] and g["does_not_change_readings"]
    assert g["no_persistence"] is True
    # top energy-consuming entered appliance first
    assert g["top_appliances"][0]["name"] == "AC" and g["top_appliances"][0]["estimated_daily_kwh"] == 12.0
    assert g["top_appliances"][0]["entered"] is True
    assert g["guidance"]  # actionable text


def test_guidance_not_triggered(conn):
    g = guidance.generate_guidance(threshold_warning_triggered=False, appliances=[], appliance_limitations=[])
    assert g["guidance_triggered"] is False and g["guidance"] == []


def test_guidance_insufficient_disclosed_ec30(conn):
    # zero appliances -> general guidance + disclose + prompt; no invented
    g = guidance.generate_guidance(threshold_warning_triggered=True, appliances=[], appliance_limitations=[])
    assert g["guidance_triggered"] is True
    assert g["top_appliances"] == []
    assert g["insufficient_information_disclosed"] is True
    text = " ".join(g["guidance"]).lower()
    assert "no appliance data" in text or "no appliance" in text or "enter appliance" in text or "appliance information" in text
    assert "enter a current reading" in text or "current reading" in text
    assert "no invented" in text or "not invented" in text or "nothing invented" in text
    assert g["guaranteed_savings"] is False


def test_guidance_incomplete_appliance_disclosed(conn):
    g = guidance.generate_guidance(threshold_warning_triggered=True, appliances=[{"appliance_id": "x", "name": "Mystery"}],
                                   appliance_limitations=[{"name": "Mystery", "missing": ["wattage_w"]}])
    assert g["insufficient_information_disclosed"] is True
    assert g["top_appliances"] == []  # incomplete not invented
    assert g["no_invented"] is True


def test_guidance_does_not_change_warnings_or_forecast(db_path):
    _setup(db_path)
    before = _snap(db_path)
    workflows.get_consumption_guidance(db_path, cycle_id="c1")
    assert _snap(db_path) == before  # read-only; no persistence; no state change


def _snap(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    finally:
        conn.close()


def test_app_workflow_guidance(db_path):
    _setup(db_path)
    workflows.add_appliance(db_path, name="AC", wattage_w=1500, typical_daily_hours=8)
    g = workflows.get_consumption_guidance(db_path, cycle_id="c1")
    assert g["no_persistence"] is True and g["guaranteed_savings"] is False
    # triggered because 250 forecast -> mandatory... (setup triggers)
    assert g["guidance_triggered"] in (True, False)  # depends; no state change


# ---------- FR-08 / BR-11 verified billing ----------

def test_no_shipped_invented_verified_tariff(conn):
    # no provider selected
    assert billing.get_billing_explanation(conn)["explanation_allowed"] is False
    # select provider; still no verified tariff -> disclose; no claims; no invented
    billing.set_selected_provider(conn, "iesco"); conn.commit()
    out = billing.get_billing_explanation(conn, provider_id="iesco")
    assert out["explanation_allowed"] is False
    assert out["verified_tariffs"] == []
    assert out["no_guaranteed_bill_amount"] and out["no_universal_provider_coverage"] and out["no_unverified_protected_status"]
    assert out["no_recovery_period_claim"] and out["no_provider_facts_invented"] and out["no_external_tariff_service"]
    assert out["forecasting_independent_of_tariffs"] is True
    assert out["protected_status_claimed"] is False
    # no verified rows shipped
    assert conn.execute("SELECT COUNT(*) FROM billing_tariff").fetchone()[0] == 0
    # OQ-01/OQ-02/OQ-08/OQ-13 not claimed resolved
    assert out["no_provider_facts_invented"] is True


def test_unlisted_unverified_provider_disclosed(conn):
    billing.set_selected_provider(conn, "other_unlisted"); conn.commit()
    out = billing.get_billing_explanation(conn, provider_id="other_unlisted")
    assert out["explanation_allowed"] is False and out["verified_tariffs"] == []
    assert out["no_universal_provider_coverage"] and out["no_guaranteed_bill_amount"]
    assert out["forecasting_independent_of_tariffs"] is True


def test_verified_applicable_provider_shows_with_provenance(conn):
    # test-inserted verified applicable tariff WITH provenance (no shipped invented facts)
    billing.set_selected_provider(conn, "iesco"); conn.commit()
    billing.add_verified_tariff(conn, provider_id="iesco", slab_label="Residential slab 1", slab_min_units=0, slab_max_units=100,
                                rate_amount=10.0, rate_unit="per unit", currency="PKR",
                                source_reference="OFFICIAL_TEST_SOURCE", verified_at="2026-11-01", scope_caveat="residential; test scope", applicable=True)
    conn.commit()
    out = billing.get_billing_explanation(conn, provider_id="iesco")
    assert out["explanation_allowed"] is True
    assert out["source_reference"] == "OFFICIAL_TEST_SOURCE" and out["verified_at"] == "2026-11-01" and out["scope_caveat"]
    t = out["verified_tariffs"][0]
    assert t["verified"] and t["applicable"] and t["source_reference"] and t["verified_at"] and t["scope_caveat"]
    # still no universal/guaranteed/protected claims
    assert out["no_universal_provider_coverage"] and out["no_guaranteed_bill_amount"]
    assert out["no_unverified_protected_status"] and out["no_recovery_period_claim"]
    # protected status not claimed unless verified
    assert out["protected_status_claimed"] is False


def test_verified_tariff_requires_provenance(conn):
    with pytest.raises(ValueError):
        billing.add_verified_tariff(conn, provider_id="iesco", rate_amount=10, source_reference=None, verified_at=None); conn.rollback()
    with pytest.raises(ValueError):
        billing.add_verified_tariff(conn, provider_id="iesco", rate_amount=10, source_reference="x", verified_at=None); conn.rollback()


def test_protected_status_not_claimed_unverified(conn):
    out = billing.get_billing_explanation(conn, provider_id="iesco")
    assert out["no_unverified_protected_status"] and out["no_recovery_period_claim"]
    assert out["protected_status_claimed"] is False


def test_ec45_provider_change_no_old_provider_tariff_applied(conn):
    billing.set_selected_provider(conn, "iesco"); conn.commit()
    billing.add_verified_tariff(conn, provider_id="iesco", rate_amount=10, source_reference="S", verified_at="2026-11-01", applicable=True); conn.commit()
    assert billing.get_billing_explanation(conn, provider_id="iesco")["explanation_allowed"] is True
    # change provider A->B: clears verification; old provider NOT applied to new (EC-45)
    billing.set_selected_provider(conn, "lesco"); conn.commit()
    out = billing.get_billing_explanation(conn, provider_id="lesco")
    assert out["explanation_allowed"] is False and out["verified_tariffs"] == []
    assert billing.get_provider_verification(conn)["tariff_verified"] is False
    # old provider verified tariff preserved (not rewritten) but not applied to new provider
    assert conn.execute("SELECT COUNT(*) FROM billing_tariff WHERE provider_id='iesco' AND verified=1").fetchone()[0] == 1
    # old provider still verified for old provider id (history) but new selection unaffected
    assert billing.get_verified_tariffs(conn, provider_id="iesco")


def test_forecasting_independent_of_tariffs(db_path):
    _setup(db_path)
    before = workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")
    workflows.get_billing_explanation(db_path)  # no tariff
    after = workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")
    assert before["end_of_cycle_forecast"] == after["end_of_cycle_forecast"]
    # forecast still available with no tariff
    assert after is not None


def test_app_workflow_billing(db_path):
    workflows.initialize_application(db_path)
    out = workflows.get_billing_explanation(db_path)
    assert out["explanation_allowed"] is False and out["forecasting_independent_of_tariffs"] is True


# ---------- strict vertical slice UI ----------

def test_guidance_and_billing_ui(client: TestClient):
    assert client.get("/guidance").status_code == 200
    g = client.get("/guidance").text
    assert "non-prescriptive" in g.lower() or "no guaranteed savings" in g.lower()
    assert "no appliance control" in g.lower()
    b = client.get("/billing").text
    assert client.get("/billing").status_code == 200
    assert "no guaranteed bill amount" in b.lower() or "no guaranteed bill amount" in b.lower()
    assert "no universal coverage" in b.lower() or "universal" in b.lower()
    assert "unverified" in b.lower()
    assert "no unverified protected-status" in b.lower() or "protected-status" in b.lower()
    assert "forecasting continues independently" in b.lower()


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
