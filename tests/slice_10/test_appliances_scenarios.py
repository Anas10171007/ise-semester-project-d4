"""Slice 10 — Appliance Inventory & Separate What-If Scenario Simulator.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite -> tests.

Requirements: FR-02.1/2.2/2.3/2.4/2.5; BR-16, BR-17; CON-07; EC-04, EC-19,
EC-20, EC-21, EC-22, EC-23, EC-24; G-12; OQ-21 ratified ADR-009 (PRD open).
Appliance Management; Scenario Management -> Forecasting Engine; scenario-only;
normal forecast + readings + warnings UNCHANGED; no appliance control; no
guaranteed savings; no invented; nothing mixed. NOTE scenario-only what-if
formula is a WORKING model, NOT a PRD-approved formula (OQ-22 open; flagged).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

appliance = get_module_interface("appliance_management")
scenario = get_module_interface("scenario_management")
forecasting = get_module_interface("forecasting_engine")
threshold = get_module_interface("threshold_management")

CYCLE_START = "2026-11-01"
CYCLE_END = "2026-11-30"
AS_OF = "2026-11-25"


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


def _setup(db_path):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=CYCLE_START, end_date=CYCLE_END,
                                   meter_id="MTR-1", opening_reading=1000, baseline_date=CYCLE_START, cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1010, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1020, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    workflows.recalculate_forecast(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)


def _snap(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    finally:
        conn.close()


def _warn_states(db_path, cycle="c1"):
    conn = sqlite3.connect(str(db_path))
    try:
        return threshold.list_warning_states(conn, cycle)
    finally:
        conn.close()


# ---------- module structure ----------

def test_appliance_and_scenario_published(db_path):
    assert appliance.MODULE_NAME == "appliance_management" and appliance.OWNED_TABLES == ("appliance",)
    assert scenario.MODULE_NAME == "scenario_management" and set(scenario.OWNED_TABLES) == {"scenario", "scenario_result"}
    assert scenario.DEPENDS_ON == ("forecasting_engine",)  # Scenario -> Forecasting published; no reverse
    for fn in ("add_appliance", "edit_appliance", "remove_appliance", "list_appliances", "appliance_limitations"):
        assert callable(getattr(appliance, fn))
    for fn in ("create_scenario", "request_scenario_projection", "scenario_threshold_comparison", "save_result"):
        assert callable(getattr(scenario, fn))
    assert callable(forecasting.compute_scenario_forecast)


# ---------- FR-02.1 appliance add/edit/remove ----------

def test_appliance_add_edit_remove(db_path):
    workflows.initialize_application(db_path)
    a = workflows.add_appliance(db_path, name="AC", wattage_w=1500, estimated_daily_kwh=12, typical_daily_hours=8)
    aid = a["appliance_id"]
    assert a["name"] == "AC" and a["wattage_w"] == 1500 and a["typical_daily_hours"] == 8
    # edit
    e = workflows.edit_appliance(db_path, aid, name="Air Conditioner", typical_daily_hours=6)
    assert e["name"] == "Air Conditioner" and e["typical_daily_hours"] == 6 and e["wattage_w"] == 1500
    assert len(workflows.list_appliances(db_path)) == 1
    # remove
    workflows.remove_appliance(db_path, aid)
    assert workflows.list_appliances(db_path) == []


def test_appliance_optional_usage_and_incomplete_disclosed(db_path):
    workflows.initialize_application(db_path)
    workflows.add_appliance(db_path, name="Mystery")  # name only
    lims = workflows.get_appliance_limitations(db_path)
    assert any("Mystery" in (l["name"] or "") for l in lims)
    assert lims[0]["missing"] and "no value invented" in lims[0]["note"].lower() or "not invented" in lims[0]["note"].lower()
    # nothing invented
    a = workflows.list_appliances(db_path)[0]
    assert a["wattage_w"] is None and a["estimated_daily_kwh"] is None and a["typical_daily_hours"] is None


def test_reject_invalid_appliance_numeric_and_name(db_path):
    workflows.initialize_application(db_path)
    with pytest.raises(ValueError):
        workflows.add_appliance(db_path, name="X", wattage_w="abc")
    with pytest.raises(ValueError):
        workflows.add_appliance(db_path, name="X", wattage_w=-5)
    with pytest.raises(ValueError):
        workflows.add_appliance(db_path, name="", wattage_w=100)
    with pytest.raises(ValueError):
        workflows.add_appliance(db_path, name=None)


# ---------- quality gate: AC + Fan; scenario limiting AC to 2 hrs/day; what-if drops; normal unchanged ----------

def test_ac_fan_scenario_whatif_drops_normal_unchanged(db_path):
    _setup(db_path)
    ac = workflows.add_appliance(db_path, name="AC", wattage_w=1500, typical_daily_hours=8)   # 1.5 kW
    workflows.add_appliance(db_path, name="Fan", wattage_w=60, typical_daily_hours=4)          # 0.06 kW

    # typical-use BEFORE
    conn = sqlite3.connect(str(db_path))
    typical_before = forecasting.compute_forecast(conn, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)["end_of_cycle_forecast"]
    normal_current_before = forecasting.get_current_forecast(conn, cycle_id="c1", meter_id="MTR-1")["end_of_cycle_forecast"]
    warn_before = threshold.list_warning_states(conn, "c1"); conn.close()
    readings_before = _snap(db_path)["reading"]
    current_count_before = _snap(db_path)["forecast_current"]

    # create scenario limiting AC to 2 hrs/day
    res = workflows.create_scenario(db_path, name="Reduce AC", planned_limits=[{"appliance_id": ac["appliance_id"], "planned_daily_hours": 2}],
                                    cycle_id="c1", meter_id="MTR-1", save_result=True, as_of_date=AS_OF)
    proj = res["projection"]
    assert proj["status"] == "available"
    # What-If forecast DROPS
    assert proj["scenario_forecast"] < proj["typical_forecast"]
    assert proj["scenario_forecast"] < typical_before
    # AC reduction applied: kw1.5; baseline 1.5*8=12 kWh/day; planned 1.5*2=3 kWh/day; horizon×remaining
    applied = next(a for a in proj["applied_limits"] if a["name"] == "AC")
    assert applied["appliance_kw"] == 1.5 and applied["typical_daily_hours"] == 8 and applied["planned_daily_hours"] == 2
    # ratified Release-1 scenario-only working formula: typical - baseline_appliance_kwh + planned_appliance_kwh, floored at cycle_to_date
    assert proj["scenario_formula"].startswith("typical_forecast - baseline_appliance_kwh + planned_appliance_kwh")
    assert proj["baseline_appliance_kwh"] >= applied["baseline_appliance_kwh"] > 0
    assert proj["planned_appliance_kwh"] >= applied["planned_appliance_kwh"] >= 0
    assert proj["baseline_appliance_kwh"] > proj["planned_appliance_kwh"]  # AC hours reduced
    assert proj["scenario_adjustment_units"] < 0
    assert proj["scenario_forecast"] == max(proj["cycle_to_date_consumption"], proj["typical_forecast"] - proj["baseline_appliance_kwh"] + proj["planned_appliance_kwh"])
    # scenario-only flags
    assert proj["is_scenario"] and proj["scenario_only"] and proj["is_actual"] is False
    assert proj["appliance_control"] is False and proj["planned_limit_assumed_followed"] is False and proj["guaranteed_savings"] is False
    assert proj["normal_forecast_unchanged"] and proj["normal_warnings_unchanged"] and proj["readings_unchanged"]
    assert res["saved_result"]["is_scenario"] or res["saved_result"]["scenario_forecast"] == proj["scenario_forecast"]

    # normal/typical UNCHANGED; readings unchanged; warnings unchanged; current count unchanged
    conn = sqlite3.connect(str(db_path))
    assert forecasting.compute_forecast(conn, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)["end_of_cycle_forecast"] == typical_before
    assert forecasting.get_current_forecast(conn, cycle_id="c1", meter_id="MTR-1")["end_of_cycle_forecast"] == normal_current_before
    assert threshold.list_warning_states(conn, "c1") == warn_before; conn.close()
    assert _snap(db_path)["reading"] == readings_before
    assert _snap(db_path)["forecast_current"] == current_count_before


# ---------- EC-24 delete all appliances -> meter-based still + disclosure ----------

def test_delete_all_appliances_meter_based_still_runs(db_path):
    _setup(db_path)
    a = workflows.add_appliance(db_path, name="AC", wattage_w=1500, typical_daily_hours=8)
    workflows.remove_appliance(db_path, a["appliance_id"])
    assert workflows.list_appliances(db_path) == []
    # meter-based TYPICAL forecast still runs
    conn = sqlite3.connect(str(db_path))
    typ = forecasting.compute_forecast(conn, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF); conn.close()
    assert typ["status"] == "available"
    # disclosure present (no appliance data; nothing invented)
    lims = workflows.get_appliance_limitations(db_path)
    assert lims and "not invented" in lims[0]["note"].lower() or "nothing invented" in lims[0]["note"].lower() or "not invented" in lims[0]["note"].lower() or "no appliance" in lims[0]["note"].lower()
    # scenario-only still no normal change; no appliance effect invented
    res = workflows.request_scenario_projection(db_path, cycle_id="c1", meter_id="MTR-1", planned_limits=[{"appliance_id": "x", "planned_daily_hours": 1}], as_of_date=AS_OF)
    assert res["meter_based_still_runs"] and res["no_appliance_invented"]
    assert res["scenario_forecast"] == res["typical_forecast"]  # no appliance data -> no invented effect
    assert res["incomplete_appliance_disclosed"]


# ---------- BR-17 incomplete appliance disclosure ----------

def test_incomplete_appliance_disclosed_no_invented(db_path):
    _setup(db_path)
    a = workflows.add_appliance(db_path, name="AC", wattage_w=1500)  # no typical hours
    res = workflows.request_scenario_projection(db_path, cycle_id="c1", meter_id="MTR-1",
                                                planned_limits=[{"appliance_id": a["appliance_id"], "planned_daily_hours": 2}], as_of_date=AS_OF)
    # appliance incomplete -> cannot compute its effect; disclosed; no invented; scenario==typical for this limit
    assert any(s["appliance_id"] == a["appliance_id"] for s in res["skipped_limits"])
    assert res["incomplete_appliance_disclosed"]
    assert res["scenario_forecast"] == res["typical_forecast"]
    assert res["no_appliance_invented"]
    assert any(l["name"] == "AC" for l in res["appliance_limitations"])


# ---------- BR-16 scenario-only threshold comparison; no normal warning change ----------

def test_scenario_threshold_comparison_no_normal_change(db_path):
    _setup(db_path)
    a = workflows.add_appliance(db_path, name="AC", wattage_w=1500, typical_daily_hours=8)
    before = _warn_states(db_path); counts_before = _snap(db_path)
    sc = workflows.scenario_threshold_comparison(db_path, 250.0)
    assert sc["is_scenario_result"] and sc["scenario_only"] and sc["normal_warnings_unchanged"]
    assert sc["scenario_alert"] is None and sc["oq21_no_independent_scenario_alerts"]
    assert any(c["value"] == 200.0 and c["met"] for c in sc["comparisons"])  # scenario result vs mandatory... no trigger
    # normal warnings + tables UNCHANGED
    assert _warn_states(db_path) == before
    assert _snap(db_path) == counts_before


# ---------- scenario separation; no appliance control; no guaranteed savings ----------

def test_scenario_not_actual_not_assumed_followed(db_path):
    _setup(db_path)
    a = workflows.add_appliance(db_path, name="AC", wattage_w=1500, typical_daily_hours=8)
    res = workflows.request_scenario_projection(db_path, cycle_id="c1", meter_id="MTR-1",
                                                planned_limits=[{"appliance_id": a["appliance_id"], "planned_daily_hours": 2}], as_of_date=AS_OF)
    assert res["is_actual"] is False and res["planned_limit_assumed_followed"] is False
    assert res["appliance_control"] is False and res["guaranteed_savings"] is False
    assert "scenario" in res["label"].lower()
    # readings not modified
    conn = sqlite3.connect(str(db_path)); n = conn.execute("SELECT COUNT(*) FROM reading").fetchone()[0]; conn.close()
    assert n == 2


def test_scenario_saved_separate_no_normal_storage(db_path):
    _setup(db_path)
    a = workflows.add_appliance(db_path, name="AC", wattage_w=1500, typical_daily_hours=8)
    before = _snap(db_path)
    workflows.create_scenario(db_path, name="X", planned_limits=[{"appliance_id": a["appliance_id"], "planned_daily_hours": 2}], cycle_id="c1", save_result=True, as_of_date=AS_OF)
    after = _snap(db_path)
    # scenario tables increased; normal reading/forecast/warning NOT
    assert after["scenario"] == before["scenario"] + 1
    assert after["scenario_result"] == before["scenario_result"] + 1
    assert after["reading"] == before["reading"]
    assert after["forecast_current"] == before["forecast_current"]
    assert after["threshold_warning_state"] == before["threshold_warning_state"]


# ---------- strict vertical slice UI ----------

def test_appliances_and_scenarios_ui(client: TestClient):
    # appliances page + add
    assert client.get("/appliances").status_code == 200
    client.post("/appliances", data={"name": "AC", "wattage_w": "1500", "typical_daily_hours": "8"}, follow_redirects=False)
    assert "AC" in client.get("/appliances").text
    # scenarios page
    r = client.get("/scenarios")
    assert r.status_code == 200
    body = r.text
    assert "Typical-Use Forecast" in body and "What-If Scenario Forecast" in body
    assert "no appliance control" in body.lower() or "no appliance control" in body.lower().replace("appliance control", "appliance control")
    assert "no guaranteed savings" in body.lower()
    assert "not assumed followed" in body.lower()
    # create scenario
    client.post("/scenarios", data={"name": "Reduce AC", "appliance_id": client.get("/scenarios").text and "", "planned_daily_hours": "2"}, follow_redirects=False)


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
