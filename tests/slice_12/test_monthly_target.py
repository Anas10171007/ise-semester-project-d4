"""Slice 12 — Monthly Electricity Consumption Target & Actual Progress Tracker.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite -> tests.

Requirements: FR-17.1/17.2/17.3; ASR-12; D-16, D-17, D-18, D-19; D-28; D-29;
AC-17 (AC-17.1..AC-17.9); G-14. **Household owns target (D-16; NOT Threshold);
Reading provides progress arithmetic (D-28); actual recorded current cycle,
never forecast; no target-based alerts; no change mandatory 200/configured
thresholds/warnings; no history; no scheduler; no invented.**
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

household = get_module_interface("household_management")
reading = get_module_interface("reading_management")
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


def _make_cycle(db_path, cycle_id="c1", start=CYCLE_START, end=CYCLE_END, opening=1000, meter="MTR-1"):
    return workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=start, end_date=end,
                                           meter_id=meter, opening_reading=opening, baseline_date=start, cycle_id=cycle_id)


def _snap(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    finally:
        conn.close()


def _warn(db_path, cycle="c1"):
    conn = sqlite3.connect(str(db_path))
    try:
        return threshold.list_warning_states(conn, cycle)
    finally:
        conn.close()


def _thresholds(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        return sorted(t["value"] for t in threshold.list_thresholds(conn))
    finally:
        conn.close()


# ---------- ownership (D-16 / ASR-12) ----------

def test_target_owned_by_household_not_threshold(db_path):
    workflows.initialize_application(db_path)
    workflows.set_monthly_target(db_path, 180.5)
    assert workflows.get_monthly_target(db_path) == 180.5
    conn = sqlite3.connect(str(db_path))
    try:
        hcols = [r[1] for r in conn.execute("PRAGMA table_info(household_profile)").fetchall()]
        assert "monthly_target" in hcols  # household-owned
        # NOT in Threshold tables; no separate target table
        tcols = [r[1] for r in conn.execute("PRAGMA table_info(threshold_config)").fetchall()]
        assert not any("target" in c for c in tcols)
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert not any("target" in t and t.startswith("threshold") for t in tables)
        assert not any("target" in t for t in tables if t.startswith("target"))  # no separate target table
    finally:
        conn.close()
    # reading does NOT own target
    assert reading.OWNED_TABLES == ("reading", "reading_attachment")


def test_callable_interfaces(db_path):
    assert callable(household.set_monthly_target) and callable(household.clear_monthly_target) and callable(household.get_monthly_target)
    assert callable(reading.get_target_progress)
    assert callable(workflows.set_monthly_target) and callable(workflows.get_target_progress)


# ---------- D-17 create/edit/remove; D-18 carry-forward; no history ----------

def test_create_edit_remove_target(db_path):
    workflows.initialize_application(db_path)
    assert workflows.get_monthly_target(db_path) is None
    workflows.set_monthly_target(db_path, 180.5)
    assert workflows.get_monthly_target(db_path) == 180.5
    workflows.set_monthly_target(db_path, 150.0)  # edit anytime
    assert workflows.get_monthly_target(db_path) == 150.0
    workflows.clear_monthly_target(db_path)  # remove anytime
    assert workflows.get_monthly_target(db_path) is None


def test_target_carries_forward_no_history(db_path):
    _make_cycle(db_path, cycle_id="c1")
    workflows.set_monthly_target(db_path, 180.5)
    # new cycle
    workflows.start_new_cycle(db_path, cycle_label="C2", start_date="2026-12-01", end_date="2026-12-31",
                              meter_id="MTR-1", opening_reading=2000, baseline_date="2026-12-01", cycle_id="c2")
    assert workflows.get_monthly_target(db_path) == 180.5  # persists across cycles (D-18)
    # progress in new cycle uses new cycle actuals + same target
    p = workflows.get_target_progress(db_path, cycle_id="c2", meter_id="MTR-1")
    assert p["target"] == 180.5
    # no history of past targets
    conn = sqlite3.connect(str(db_path))
    try:
        assert conn.execute("SELECT monthly_target FROM household_profile").fetchone()[0] == 180.5
        assert len(conn.execute("SELECT monthly_target FROM household_profile").fetchall()) == 1
    finally:
        conn.close()


def test_target_unaffected_by_clear_readings_warnings(db_path):
    _make_cycle(db_path)
    workflows.set_monthly_target(db_path, 180.5)
    before = _snap(db_path)
    # set + read progress doesn't change readings/forecasts/warnings
    workflows.submit_reading(db_path, reading_value=1090.25, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    after = _snap(db_path)
    assert after["household_profile"] == before["household_profile"]  # target row unchanged by reading
    assert workflows.get_monthly_target(db_path) == 180.5


# ---------- D-29 validation BVA ----------

@pytest.mark.parametrize("bad", [0, 0.0, -1, -0.1, 200, 200.0, 201, 1000, "abc", "", None, "nan", "inf", 150.25, 0.05, 199.99])
def test_reject_invalid_target(db_path, bad):
    workflows.initialize_application(db_path)
    with pytest.raises(ValueError):
        workflows.set_monthly_target(db_path, bad)
    assert workflows.get_monthly_target(db_path) is None


@pytest.mark.parametrize("good", [0.1, 199.9, 150.0, 150.1, 1, 180.5, 199.0, 0.1, 100.5])
def test_accept_valid_target(db_path, good):
    workflows.initialize_application(db_path)
    workflows.set_monthly_target(db_path, good)
    assert workflows.get_monthly_target(db_path) == good


def test_target_max_one_decimal(db_path):
    workflows.initialize_application(db_path)
    workflows.set_monthly_target(db_path, 180.5); assert workflows.get_monthly_target(db_path) == 180.5
    with pytest.raises(ValueError):
        workflows.set_monthly_target(db_path, 180.55)  # 2 decimals
    with pytest.raises(ValueError):
        workflows.set_monthly_target(db_path, 150.25)  # 2 decimals
    # still 180.5
    assert workflows.get_monthly_target(db_path) == 180.5


def test_target_distinct_from_200(db_path):
    workflows.initialize_application(db_path)
    with pytest.raises(ValueError):
        workflows.set_monthly_target(db_path, 200.0)  # strictly below 200
    # mandatory 200 still intact + unaffected
    assert 200.0 in _thresholds(db_path)


# ---------- D-28 progress; actual; never forecast; recorded to date ----------

def test_target_progress_90_25_of_180_5(db_path):
    _make_cycle(db_path, opening=1000)
    workflows.set_monthly_target(db_path, 180.5)
    # actual recorded consumption totaling 90.25 (reading 1090.25 - opening 1000)
    workflows.submit_reading(db_path, reading_value=1090.25, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    p = workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    assert p["show_card"] is True and p["target"] == 180.5
    assert p["consumed_to_date"] == 90.25
    assert p["remaining"] == 90.25
    assert p["percent_used"] == 50.0
    assert p["label"] == "recorded to date" and p["value_label"] == "recorded to date"
    assert p["is_forecast"] is False and p["no_alert"] is True


def test_progress_uses_actual_not_forecast_ac17_4(db_path):
    _make_cycle(db_path, opening=1000)
    workflows.set_monthly_target(db_path, 180.5)
    workflows.submit_reading(db_path, reading_value=1010, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1020, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    p1 = workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    # recalc forecast (changes forecast, not actual)
    workflows.recalculate_forecast(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)
    p2 = workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    assert p1 == p2  # forecast change -> progress unchanged; actual-only
    assert p2["consumed_to_date"] == 20.0 and p2["is_forecast"] is False


def test_no_recorded_consumption_yet(db_path):
    _make_cycle(db_path)
    workflows.set_monthly_target(db_path, 180.5)
    p = workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    assert p["show_card"] is True and p["no_recorded_consumption_yet"] is True
    assert p["consumed_to_date"] is None and p["remaining"] is None and p["percent_used"] is None
    assert p["note"] == "no recorded consumption yet" and p["no_alert"] is True
    assert p["is_forecast"] is False


def test_at_or_past_target_remaining_zero_no_alert_ac17_9(db_path):
    _make_cycle(db_path, opening=1000)
    workflows.set_monthly_target(db_path, 180.5)
    # exceed target: actual 185 vs 180.5
    workflows.submit_reading(db_path, reading_value=1185, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    p = workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    assert p["consumed_to_date"] == 185.0
    assert p["remaining"] == 0  # max(0, ...)
    assert p["target_reached_or_exceeded"] is True
    assert p["no_alert"] is True and p["no_target_based_alerts"] is True  # zero alerts
    # mandatory 200 / warnings unaffected by target
    assert 200.0 in _thresholds(db_path)


def test_at_target_remaining_zero(db_path):
    _make_cycle(db_path, opening=1000)
    workflows.set_monthly_target(db_path, 180.5)
    workflows.submit_reading(db_path, reading_value=1180.5, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    p = workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    assert p["consumed_to_date"] == 180.5 and p["remaining"] == 0 and p["percent_used"] == 100.0 and p["target_reached_or_exceeded"]


def test_nothing_without_target(db_path):
    _make_cycle(db_path, opening=1000)
    workflows.submit_reading(db_path, reading_value=1090.25, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    p = workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    assert p["show_card"] is False and p["target_set"] is False and p["target"] is None


def test_remaining_percent_math(db_path):
    _make_cycle(db_path, opening=1000)
    workflows.set_monthly_target(db_path, 100.0)
    workflows.submit_reading(db_path, reading_value=1025, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    p = workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    assert p["consumed_to_date"] == 25.0 and p["remaining"] == 75.0 and p["percent_used"] == 25.0


# ---------- ASR-12 no effect on thresholds / warnings / forecasts / 200 ----------

def test_no_effect_on_thresholds_warnings_forecast_200(db_path):
    _make_cycle(db_path, opening=1000)
    workflows.submit_reading(db_path, reading_value=1010, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1020, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)
    th_before = _thresholds(db_path); warn_before = _warn(db_path); snap_before = _snap(db_path)
    fc_before = sqlite3.connect(str(db_path)).execute("SELECT end_of_cycle_forecast FROM forecast_current").fetchone()
    # set + edit + remove target
    workflows.set_monthly_target(db_path, 180.5)
    workflows.set_monthly_target(db_path, 50.0)
    workflows.get_target_progress(db_path, cycle_id="c1", meter_id="MTR-1")
    workflows.clear_monthly_target(db_path)
    assert _thresholds(db_path) == th_before
    assert _warn(db_path) == warn_before
    assert 200.0 in _thresholds(db_path)  # mandatory 200 unaffected
    # no target-based alerts; nothing added to warning tables
    assert _snap(db_path)["threshold_warning_state"] == snap_before["threshold_warning_state"]
    conn = sqlite3.connect(str(db_path)); conn.close()
    # forecast value unchanged
    c = sqlite3.connect(str(db_path))
    assert c.execute("SELECT end_of_cycle_forecast FROM forecast_current").fetchone() == fc_before; c.close()


def test_target_not_in_threshold_config(db_path):
    workflows.initialize_application(db_path)
    workflows.set_monthly_target(db_path, 180.5)
    conn = sqlite3.connect(str(db_path))
    try:
        assert sorted(t["value"] for t in threshold.list_thresholds(conn)) == [150.0, 170.0, 190.0, 200.0]
    finally:
        conn.close()


# ---------- strict vertical slice UI ----------

def test_target_ui(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": CYCLE_START, "end_date": CYCLE_END,
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": CYCLE_START}, follow_redirects=False)
    assert client.get("/target").status_code == 200
    # no target -> nothing shown
    assert "No target set" in client.get("/target").text or "nothing shown" in client.get("/target").text.lower()
    # set target
    client.post("/target", data={"monthly_target": "180.5"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1090.25", "reading_date": "2026-11-10", "meter_id": "MTR-1"}, follow_redirects=False)
    page = client.get("/target").text
    assert "Recorded to Date" in page or "recorded to date" in page.lower()
    assert "90.25" in page and "180.5" in page and "90.25" in page  # consumed/target/remaining
    assert "50.0" in page
    assert "no target-based alerts" in page.lower() or "no alert" in page.lower()
    assert "not the mandatory 200-unit" in page.lower() or "NOT the mandatory 200-unit" in page or "mandatory 200" in page.lower()
    # invalid target rejected
    r = client.post("/target", data={"monthly_target": "200"}, follow_redirects=False)
    assert r.status_code == 400
    # remove
    client.post("/target/clear", follow_redirects=False)
    assert "No target set" in client.get("/target").text or "nothing shown" in client.get("/target").text.lower()


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
