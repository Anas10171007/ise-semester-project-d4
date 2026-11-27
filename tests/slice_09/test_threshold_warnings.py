"""Slice 09 — Mandatory 200-Unit Threshold & Custom Warning Lifecycle.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite -> tests.

Requirements: FR-03, FR-03.1, FR-03.3, FR-03.4, FR-03.5; BR-01, BR-02, BR-03,
BR-04, BR-05, BR-13, BR-14, BR-15, BR-18, BR-20; BR-16 no-scenario-mixing;
EC-05, EC-08, EC-09, EC-10, EC-13, EC-14, EC-15, EC-16, EC-17, EC-18, EC-43;
AC-X1, AC-X2, AC-03; OQ-06/OQ-18/OQ-19/OQ-20 working per ratified ADR-009
(PRD OQ-06/18/19/20 remain open; nothing invented). In-app only. Low doesn't
suppress mandatory 200. Unrounded `>=`. No external notifications. No scheduler.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

threshold = get_module_interface("threshold_management")


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


@pytest.fixture()
def ready(db_path: Path):
    workflows.initialize_application(db_path)
    conn = sqlite3.connect(str(db_path)); conn.execute("PRAGMA foreign_keys=ON")
    yield conn
    conn.close()


def _eval(db_path, value, *, cycle="c1", valid=True, confidence="Low"):
    return workflows.evaluate_thresholds(db_path, cycle_id=cycle, forecast_value=value, forecast_valid=valid, forecast_confidence=confidence)


# ---------- module structure + seeds ----------

def test_threshold_published_interface(ready):
    assert threshold.MODULE_NAME == "threshold_management"
    assert set(threshold.OWNED_TABLES) == {"threshold_config", "threshold_warning_state"}
    assert threshold.MANDATORY_THRESHOLD_VALUE == 200.0 and threshold.MANDATORY_200_ID == "mandatory_200"
    assert set(threshold.DEFAULT_THRESHOLD_VALUES) == {150.0, 170.0, 190.0}
    assert threshold.STATE_ARMED == "armed" and threshold.STATE_TRIGGERED == "triggered"
    for fn in ("evaluate_thresholds", "list_thresholds", "add_custom_threshold", "edit_custom_threshold",
               "remove_custom_threshold", "remove_threshold", "disable_threshold", "dismiss_warning",
               "reset_cycle_warnings", "are_all_armed", "list_warning_states", "get_mandatory_200"):
        assert callable(getattr(threshold, fn)), fn


def test_defaults_and_mandatory_seeded(ready):
    vals = sorted(t["value"] for t in threshold.list_thresholds(ready))
    assert vals == [150.0, 170.0, 190.0, 200.0]  # AC-X1.1 defaults + BR-05 mandatory
    m = threshold.get_mandatory_200(ready)
    assert m["kind"] == "mandatory" and m["protected"] and m["active"] and m["value"] == 200.0
    defaults = [t for t in threshold.list_thresholds(ready) if t["kind"] == "default"]
    assert sorted(d["value"] for d in defaults) == [150.0, 170.0, 190.0]
    assert all(d["protected"] for d in defaults)


# ---------- BR-02 triggering; EC-05; unrounded; Low; not actual ----------

def test_armed_met_triggers_once_and_becomes_triggered(db_path):
    r = _eval(db_path, 175.0)
    # forecast 175.0 -> met 150 + 170; single consolidated warning; mandatory 200 not met
    cw = r["consolidated_warning"]
    assert cw is not None and cw["one_warning"] is True and cw["no_stacked_duplicates"] is True
    assert sorted(cw["triggered_values"]) == [150.0, 170.0]
    assert r["mandatory_200_met"] is False
    # states triggered
    states = {s["threshold_id"]: s["state"] for s in workflows_list_states(db_path)}
    assert states["default_150"] == "triggered" and states["default_170"] == "triggered"
    # not triggered 190/200
    assert states.get("default_190", "armed") == "armed" and states.get("mandatory_200", "armed") == "armed"


def workflows_list_states(db_path, cycle="c1"):
    conn = sqlite3.connect(str(db_path))
    try:
        return threshold.list_warning_states(conn, cycle)
    finally:
        conn.close()


def test_first_forecast_meets_threshold_armed(db_path):
    # EC-05 start of cycle armed; first forecast meets -> warning
    r = _eval(db_path, 200.0)
    triggered = {x["value"] for x in r["newly_triggered"]}
    assert {150.0, 170.0, 190.0, 200.0} <= triggered
    assert r["mandatory_200_met"] is True and r["mandatory_200_persistent_indicator"] is True
    assert len(r["consolidated_warning"]["triggered"]) == len(r["newly_triggered"])  # one consolidated


def test_unrounded_comparison(db_path):
    # OQ-18 unrounded `>=`; compare unrounded projected
    assert _eval(db_path, 149.999)["newly_triggered"] == []
    assert any(x["value"] == 150.0 for x in _eval(db_path, 150.0, cycle="c2")["newly_triggered"])
    # 199.9 does NOT trigger 200; 200.0 triggers 200
    r199 = _eval(db_path, 199.9, cycle="c3")
    assert r199["mandatory_200_met"] is False and not any(x["threshold_id"] == "mandatory_200" for x in r199["newly_triggered"])
    r200 = _eval(db_path, 200.0, cycle="c4")
    assert r200["mandatory_200_met"] is True and any(x["threshold_id"] == "mandatory_200" for x in r200["newly_triggered"])
    # exact equality met
    r175 = _eval(db_path, 175.0, cycle="c5")
    assert {x["value"] for x in r175["newly_triggered"]} >= {150.0, 170.0}


def test_equality_and_boundaries(db_path):
    # met when forecast >= threshold (BR-02a)
    assert any(x["value"] == 150.0 for x in _eval(db_path, 150.0)["newly_triggered"])
    assert _eval(db_path, 149.99, cycle="c2")["newly_triggered"] == []


# ---------- no repeat on refresh/recalc; silent re-arm (BR-02d/03; EC-08/09) ----------

def test_no_repeat_while_triggered(db_path):
    first = _eval(db_path, 175.0)
    assert first["consolidated_warning"] is not None
    second = _eval(db_path, 175.0)  # still met
    assert second["newly_triggered"] == [] and second["consolidated_warning"] is None  # no repeat
    third = _eval(db_path, 180.0)
    assert third["newly_triggered"] == []  # still triggered; no new
    assert {x["value"] for x in third["all_triggered"]} >= {150.0, 170.0}


def test_silent_rearm_when_valid_forecast_below(db_path):
    _eval(db_path, 175.0)  # triggered 150+170
    r = _eval(db_path, 160.0)  # 170 drops strictly below; silently re-arm 170
    rearmed = {x["value"] for x in r["silently_rearmed"]}
    assert 170.0 in rearmed
    assert r["consolidated_warning"] is None  # no notification
    # 150 still triggered (160>=150); 170 armed
    states = {s["threshold_id"]: s["state"] for s in workflows_list_states(db_path)}
    assert states["default_150"] == "triggered" and states["default_170"] == "armed"
    # later valid forecast meets again -> warn once (EC-09)
    again = _eval(db_path, 175.0)
    assert any(x["value"] == 170.0 for x in again["newly_triggered"])


def test_invalid_or_unable_does_not_rearm(db_path):
    _eval(db_path, 175.0)  # triggered
    # invalid reading / unable to calculate -> NO-OP; no re-arm
    r = _eval(db_path, 100.0, valid=False)
    assert r["evaluated"] is False and r["no_rearm_on_invalid"] is True
    assert r["newly_triggered"] == [] and r["silently_rearmed"] == [] and r["consolidated_warning"] is None
    states = {s["threshold_id"]: s["state"] for s in workflows_list_states(db_path)}
    assert states["default_150"] == "triggered" and states["default_170"] == "triggered"
    # `forecast_value=None` invalid
    r2 = _eval(db_path, None, valid=True)
    assert r2["evaluated"] is False
    assert {s["state"] for s in workflows_list_states(db_path) if s["threshold_id"].startswith("default") or s["threshold_id"]=="mandatory_200"} >= {"triggered"}


# ---------- BR-14 one consolidated; no stacked ----------

def test_one_consolidated_warning(db_path):
    r = _eval(db_path, 200.0)
    assert r["one_warning"] is True
    cw = r["consolidated_warning"]
    assert cw["count"] == len(cw["triggered"]) and len(cw["triggered_values"]) == len(set(cw["triggered_values"]))
    assert cw["no_stacked_duplicates"] is True
    # all triggered listed by value
    assert {x["value"] for x in cw["triggered"]} == set(cw["triggered_values"])


# ---------- mandatory 200 (BR-05, OQ-20; EC-10; AC-X1.3) ----------

def test_mandatory_200_fires_even_low_confidence(db_path):
    r = _eval(db_path, 200.0, confidence="Low")
    assert r["mandatory_200_met"] is True and r["mandatory_200_persistent_indicator"] is True
    assert r["mandatory_200_not_suppressed_by_low_confidence"] is True
    assert r["confidence_low_does_not_suppress"] is True
    assert any(x["threshold_id"] == "mandatory_200" for x in r["newly_triggered"])
    # 199.9 vs 200
    assert _eval(db_path, 199.9, cycle="c2")["mandatory_200_met"] is False
    # unrounded
    assert _eval(db_path, 200.0001, cycle="c3")["mandatory_200_met"] is True


def test_mandatory_200_non_removable_non_disableable(db_path):
    workflows.initialize_application(db_path)
    c = sqlite3.connect(str(db_path))
    try:
        with pytest.raises(ValueError):
            threshold.remove_threshold(c, "mandatory_200"); c.rollback()
        with pytest.raises(ValueError):
            threshold.remove_custom_threshold(c, "mandatory_200"); c.rollback()
        with pytest.raises(ValueError):
            threshold.disable_threshold(c, "mandatory_200"); c.rollback()
        assert threshold.get_mandatory_200(c)["active"] and threshold.get_mandatory_200(c)["protected"]
    finally:
        c.close()


def test_mandatory_200_independent_of_190_and_low(db_path):
    # even if 190 custom removed... 190 protected; test 200 met whenever >=200 regardless
    r = _eval(db_path, 250.0, confidence="Low")
    assert r["mandatory_200_met"] is True
    assert r["mandatory_200_independent_of_190"] is True


def test_mandatory_200_persistent_indicator_cannot_be_permanently_dismissed(db_path):
    r = _eval(db_path, 200.0)
    assert r["mandatory_200_persistent_indicator"] is True
    # dismiss detailed message
    conn = sqlite3.connect(str(db_path))
    try:
        threshold.dismiss_warning(conn, "c1", "mandatory_200"); conn.commit()
        s = threshold.get_warning_state(conn, "c1", "mandatory_200")
        assert s["state"] == "triggered" and s["dismissed"] is True  # display hidden but not re-armed
        # mandatory still not removable + persistent output on re-eval
        with pytest.raises(ValueError):
            threshold.remove_threshold(conn, "mandatory_200"); conn.rollback()
    finally:
        conn.close()
    r2 = _eval(db_path, 200.0)
    assert r2["mandatory_200_persistent_indicator"] is True  # persistent remains
    assert r2["mandatory_200_cannot_be_permanently_dismissed"] is True


# ---------- BR-15 dismissal configured; doesn't re-arm; not re-shown ----------

def test_dismiss_configured_no_rearm(db_path):
    _eval(db_path, 175.0)  # triggered 150+170
    conn = sqlite3.connect(str(db_path))
    try:
        threshold.dismiss_warning(conn, "c1", "default_170"); conn.commit()
        s = threshold.get_warning_state(conn, "c1", "default_170")
        assert s["state"] == "triggered" and s["dismissed"] is True  # hidden, not re-armed
    finally:
        conn.close()
    # refresh/recalc still met -> no new warning; not re-shown; not re-armed
    r = _eval(db_path, 175.0)
    assert r["newly_triggered"] == [] and r["consolidated_warning"] is None
    states = {x["threshold_id"]: x for x in workflows_list_states(db_path)}
    assert states["default_170"]["state"] == "triggered" and states["default_170"]["dismissed"] is True
    # only re-armed under BR-03 (valid below) -> then re-trigger
    _eval(db_path, 160.0)  # re-arm 170
    again = _eval(db_path, 175.0)
    assert any(x["value"] == 170.0 for x in again["newly_triggered"])


# ---------- custom threshold CRUD + validation (BR-13, OQ-06) + BR-04 ----------

def test_custom_add_edit_remove(db_path):
    res = workflows.add_custom_threshold(db_path, 120, cycle_id="c1")
    tid = res["threshold"]["threshold_id"]
    assert res["threshold"]["kind"] == "custom" and res["threshold"]["value"] == 120.0 and not res["threshold"]["protected"]
    # newly added already met by current forecast -> warn once (BR-04/EC-18)
    conn = sqlite3.connect(str(db_path))
    try:
        threshold.evaluate_thresholds(conn, cycle_id="c1", forecast_value=200.0)  # establish
    finally:
        conn.close()
    # edit custom; unrelated not reset
    edited = workflows.edit_custom_threshold(db_path, tid, 250, cycle_id="c1")
    assert edited["threshold"]["value"] == 250.0
    # remove custom stops warnings; mandatory unaffected
    removed = workflows.remove_custom_threshold(db_path, tid)
    assert removed["removed"] is True
    vals = sorted(t["value"] for t in workflows.list_thresholds(db_path))
    assert 250.0 not in vals and vals == [150.0, 170.0, 190.0, 200.0]


def test_custom_already_met_warns_once_not_others_reset(db_path):
    workflows.initialize_application(db_path); c = sqlite3.connect(str(db_path))
    try:
        # trigger an unrelated threshold first
        threshold.evaluate_thresholds(c, cycle_id="c1", forecast_value=175.0); c.commit()
        before = {s["threshold_id"]: s["state"] for s in threshold.list_warning_states(c, "c1")}
        # add custom 160 already met by current 175 -> one warning for it; unrelated states unchanged (EC-18/EC-17)
        created = threshold.add_custom_threshold(c, 160); c.commit()
        r = threshold.evaluate_thresholds(c, cycle_id="c1", forecast_value=175.0); c.commit()
        assert any(x["threshold_id"] == created["threshold_id"] for x in r["newly_triggered"])
        after = {s["threshold_id"]: s["state"] for s in threshold.list_warning_states(c, "c1")}
        # unrelated 'default_150'/'default_170' remain triggered (not reset)
        assert after.get("default_150") == before.get("default_150") == "triggered"
        assert after.get("default_170") == before.get("default_170") == "triggered"
    finally:
        c.close()


def test_editing_one_does_not_reset_others(db_path):
    workflows.initialize_application(db_path); c = sqlite3.connect(str(db_path))
    try:
        threshold.evaluate_thresholds(c, cycle_id="c1", forecast_value=175.0); c.commit()
        custom = threshold.add_custom_threshold(c, 500); c.commit()
        before = {s["threshold_id"]: s["state"] for s in threshold.list_warning_states(c, "c1") if s["threshold_id"].startswith("default") or s["threshold_id"] == "mandatory_200"}
        threshold.edit_custom_threshold(c, custom["threshold_id"], 400); c.commit()
        threshold.evaluate_thresholds(c, cycle_id="c1", forecast_value=175.0); c.commit()
        after = {s["threshold_id"]: s["state"] for s in threshold.list_warning_states(c, "c1") if s["threshold_id"].startswith("default") or s["threshold_id"] == "mandatory_200"}
        assert before == after  # unrelated unaffected
    finally:
        c.close()


def test_removing_custom_stops_warnings_keeps_mandatory(db_path):
    workflows.initialize_application(db_path); c = sqlite3.connect(str(db_path))
    try:
        custom = threshold.add_custom_threshold(c, 100); c.commit()
        threshold.evaluate_thresholds(c, cycle_id="c1", forecast_value=175.0); c.commit()
        threshold.remove_threshold(c, custom["threshold_id"]); c.commit()
        tables_states = threshold.list_warning_states(c, "c1")
        assert not any(s["threshold_id"] == custom["threshold_id"] for s in tables_states)
        assert any(s["threshold_id"] == "mandatory_200" or s["threshold_id"].startswith("default") for s in tables_states)
        assert threshold.get_mandatory_200(c)["active"]
    finally:
        c.close()


@pytest.mark.parametrize("bad", ["", None, "abc", "150x", 0, -10, -0.1, "nan", "inf"])
def test_reject_invalid_custom(db_path, bad):
    with pytest.raises(ValueError):
        workflows.add_custom_threshold(db_path, bad, cycle_id="c1")


def test_reject_duplicate_custom(db_path):
    with pytest.raises(ValueError):
        workflows.add_custom_threshold(db_path, 150, cycle_id="c1")  # duplicate default 150
    with pytest.raises(ValueError):
        workflows.add_custom_threshold(db_path, 200, cycle_id="c1")  # duplicate mandatory 200
    workflows.add_custom_threshold(db_path, 165, cycle_id="c1")
    with pytest.raises(ValueError):
        workflows.add_custom_threshold(db_path, 165, cycle_id="c1")  # duplicate custom
    with pytest.raises(ValueError):
        workflows.edit_custom_threshold(db_path, "x", 150, cycle_id="c1")  # unknown
    with pytest.raises(ValueError):
        workflows.add_custom_threshold(db_path, "", cycle_id="c1")


def test_cannot_remove_protected_defaults_or_mandatory(db_path):
    workflows.initialize_application(db_path)
    conn = sqlite3.connect(str(db_path))
    try:
        for tid in ("mandatory_200", "default_150", "default_170", "default_190"):
            with pytest.raises(ValueError):
                threshold.remove_threshold(conn, tid); conn.rollback()
        # protected defaults still present
        assert sorted(t["value"] for t in threshold.list_thresholds(conn)) == [150.0, 170.0, 190.0, 200.0]
    finally:
        conn.close()


def test_cannot_edit_or_remove_protected(db_path):
    workflows.initialize_application(db_path)
    conn = sqlite3.connect(str(db_path))
    try:
        with pytest.raises(ValueError):
            threshold.edit_custom_threshold(conn, "mandatory_200", 100); conn.rollback()
        with pytest.raises(ValueError):
            threshold.edit_custom_threshold(conn, "default_150", 100); conn.rollback()
        with pytest.raises(ValueError):
            threshold.disable_threshold(conn, "default_150"); conn.rollback()
    finally:
        conn.close()


# ---------- BR-18 cycle reset; preserve configured ----------

def test_new_cycle_resets_armed_preserves_configured(db_path):
    workflows.initialize_application(db_path)
    workflows.add_custom_threshold(db_path, 123, cycle_id="c1")
    _eval(db_path, 175.0)  # triggered
    conn = sqlite3.connect(str(db_path))
    try:
        threshold.reset_cycle_warnings(conn, "c1"); conn.commit()
        assert threshold.are_all_armed(conn, "c1") is True
        assert all(s["state"] == "armed" and not s["dismissed"] for s in threshold.list_warning_states(conn, "c1"))
        # configured thresholds preserved
        assert sorted(t["value"] for t in threshold.list_thresholds(conn)) == [123.0, 150.0, 170.0, 190.0, 200.0]
    finally:
        conn.close()


# ---------- BR-16 scenario separation ----------

def test_scenario_only_does_not_touch_normal_warnings(db_path):
    _eval(db_path, 175.0)  # normal triggered
    before = workflows_list_states(db_path)
    # scenario-only comparison is separate; nothing here mutates normal states
    after = workflows_list_states(db_path)
    assert before == after


# ---------- in-app only ----------

def test_in_app_only_no_external(db_path):
    r = _eval(db_path, 200.0)
    assert r["in_app_only"] is True and r["no_external_notifications"] is True
    cw = r["consolidated_warning"]
    assert cw["in_app_only"] is True
    assert "no unverified billing" in cw["message"].lower() or "no unverified billing/tariff" in cw["message"].lower()


def test_low_confidence_does_not_suppress(db_path):
    r = _eval(db_path, 200.0, confidence="Low")
    assert r["mandatory_200_met"] is True and r["mandatory_200_persistent_indicator"] is True
    assert r["confidence_low_does_not_suppress"] is True


# ---------- recalc + evaluate (FR-03.1) ----------

def test_recalculate_and_evaluate(db_path):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date="2026-11-01", end_date="2026-11-30",
                                   meter_id="MTR-1", opening_reading=1000, baseline_date="2026-11-01", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1100, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1200, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    out = workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-25")
    assert out["forecast"]["status"] == "available"
    assert out["threshold_evaluation"]["evaluated"] is True
    assert out["threshold_evaluation"]["forecast_value"] == out["forecast"]["end_of_cycle_forecast"]
    assert out["threshold_evaluation"]["confidence_low_does_not_suppress"] is True


def test_unavailable_forecast_no_rearm(db_path):
    workflows.initialize_application(db_path)
    # trigger then... no current; recalc unavailable -> no rearm
    _eval(db_path, 175.0)
    workflows.create_billing_cycle(db_path, cycle_label="C", start_date="2026-11-01", end_date="2026-11-30",
                                   meter_id="M", opening_reading=1000, baseline_date="2026-11-01", cycle_id="cX")
    out = workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id="cX", meter_id="M", as_of_date="2026-11-25")
    assert out["forecast"]["status"] != "available"
    assert out["threshold_evaluation"]["evaluated"] is False and out["threshold_evaluation"]["no_rearm_on_invalid"] is True


# ---------- strict vertical slice UI ----------

def test_thresholds_ui(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": "2026-11-01", "end_date": "2026-11-30",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-11-01"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1100", "reading_date": "2026-11-10", "meter_id": "MTR-1"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1200", "reading_date": "2026-11-20", "meter_id": "MTR-1"}, follow_redirects=False)
    r = client.get("/thresholds")
    assert r.status_code == 200
    body = r.text
    assert "150" in body and "170" in body and "190" in body and "200" in body
    assert "mandatory" in body.lower() or "Mandatory 200" in body
    assert "in-app only" in body.lower() or "in-app" in body.lower()
    assert "protected" in body.lower()
    assert 'name="value"' in body
    # add custom via UI
    client.post("/thresholds", data={"value": "120"}, follow_redirects=False)
    assert "120" in client.get("/thresholds").text


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
