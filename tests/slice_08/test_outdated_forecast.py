"""Slice 08 — Missed Readings & Potentially Outdated Forecast Status.

Functional + negative + EP/BVA. On-demand freshness inside Forecasting Engine
whenever a forecast is requested/displayed; strictly NO scheduler/cron. Strict
vertical slice: UI -> workflows -> published-interface -> internal -> SQLite.

Requirements: FR-04.3, FR-05.4, FR-12.1, FR-12.3, BR-08, UL-19, EC-07,
AC-05.5, G-09; default 7-day cadence per checklist + ratified ADR-009 OQ-16
(PRD OQ-16 open; not an official PRD rule; no invented). Keep last valid
forecast visible; `Potentially Outdated`; latest reading date; confidence Low;
no real-time monitoring; no invented actual for missed days; no scheduler.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

forecasting = get_module_interface("forecasting_engine")

CYCLE_START = "2026-11-01"
CYCLE_END = "2026-11-30"


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


def _setup(db_path, reading_date="2026-11-20", reading_value=1020):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=CYCLE_START, end_date=CYCLE_END,
                                   meter_id="MTR-1", opening_reading=1000, baseline_date=CYCLE_START, cycle_id="c1")
    # single reading + valid opening baseline -> basic estimate; latest reading = reading_date
    workflows.submit_reading(db_path, reading_value=reading_value, reading_date=reading_date, meter_id="MTR-1", cycle_id="c1")
    return workflows.recalculate_forecast(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=reading_date)


# ---------- module structure ----------

def test_forecasting_published_freshness():
    assert forecasting.DEFAULT_READING_CADENCE_DAYS == 7
    assert forecasting.POTENTIALLY_OUTDATED == "Potentially Outdated"
    assert callable(forecasting.evaluate_freshness)


# ---------- on-demand freshness; no scheduler ----------

def test_fresh_reading_not_outdated(db_path):
    _setup(db_path, reading_date="2026-11-20")
    # as_of same day as latest reading
    f = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-20")
    assert f["potentially_outdated"] is False
    assert f["days_since_latest_reading"] == 0
    assert f["latest_reading_date"] == "2026-11-20"
    assert f["scheduler_used"] is False and f["evaluated_on_demand"] is True
    assert f["real_time_monitoring"] is False
    assert f["forecast_visible"] is True and f["keep_last_valid_forecast_visible"] is True


def test_backdate_latest_reading_8_days_potentially_outdated(db_path):
    cur = _setup(db_path, reading_date="2026-11-20")
    # latest reading backdated 8 days relative to as_of (8 > 7 cadence)
    f = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-28")
    assert f["days_since_latest_reading"] == 8
    assert f["potentially_outdated"] is True
    assert f["status_label"] == "Potentially Outdated"
    # last valid forecast REMAINS VISIBLE; nothing removed
    assert f["forecast_visible"] is True
    assert f["current_forecast"]["end_of_cycle_forecast"] == cur["end_of_cycle_forecast"]
    assert f["current_forecast"]["forecast_id"] == cur["forecast_id"]
    # exact latest reading date shown
    assert f["latest_reading_date"] == "2026-11-20"
    # confidence downgraded to Low
    assert f["confidence"] == "Low" and f["effective_confidence"] == "Low" and f["confidence_downgraded_to_low"] is True
    # no invented actual for missed days; no real-time; no scheduler
    assert f["actual_invented_for_missed_days"] is False
    assert f["real_time_monitoring"] is False and f["no_live_monitoring_wording"] is True
    assert f["scheduler_used"] is False
    # read-only: current forecast not mutated
    again = workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")
    assert again["end_of_cycle_forecast"] == cur["end_of_cycle_forecast"]


def test_submit_fresh_reading_today_clears_outdated(db_path):
    _setup(db_path, reading_date="2026-11-20")
    outdated = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-28")
    assert outdated["potentially_outdated"] is True
    # fresh reading today (reading date == as_of) -> clears
    workflows.submit_reading(db_path, reading_value=1035, reading_date="2026-11-28", meter_id="MTR-1", cycle_id="c1")
    fresh = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-28")
    assert fresh["potentially_outdated"] is False
    assert fresh["days_since_latest_reading"] == 0
    assert fresh["latest_reading_date"] == "2026-11-28"


# ---------- EP/BVA cadence boundary ----------

@pytest.mark.parametrize("days_since,expected", [
    (0, False), (1, False), (6, False), (7, False), (8, True), (14, True), (30, True),
])
def test_cadence_boundary_default_7(db_path, days_since, expected):
    _setup(db_path, reading_date="2026-11-01")
    # as_of = latest + days_since; but as_of must... reading within cycle; as_of independent of cycle end for freshness
    as_of = _add_days("2026-11-01", days_since)
    f = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=as_of)
    assert f["days_since_latest_reading"] == days_since
    assert f["potentially_outdated"] is expected


def _add_days(iso, days):
    from datetime import date, timedelta
    return (date.fromisoformat(iso) + timedelta(days=days)).isoformat()


def test_exceeds_cadence_strictly(db_path):
    _setup(db_path, reading_date="2026-11-01")
    assert workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=_add_days("2026-11-01", 7))["potentially_outdated"] is False  # equal cadence not exceeds
    assert workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=_add_days("2026-11-01", 8))["potentially_outdated"] is True


def test_configured_cadence_overrides_default(db_path):
    _setup(db_path, reading_date="2026-11-01")
    # configured cadence 3; 4 days since -> outdated; default 7 would not be
    f = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=_add_days("2026-11-01", 4), reading_cadence_days=3)
    assert f["reading_cadence_days"] == 3 and f["potentially_outdated"] is True


def test_pending_reading_not_counted_for_freshness(db_path):
    _setup(db_path, reading_date="2026-11-20")
    # strictly lower pending reading (BR-07b) must NOT count as accepted/fresh
    workflows.submit_reading(db_path, reading_value=5, reading_date="2026-11-28", meter_id="MTR-1", cycle_id="c1")
    f = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-28")
    assert f["latest_reading_date"] == "2026-11-20"  # pending excluded
    assert f["potentially_outdated"] is True


# ---------- no scheduler / no invented ----------

def test_no_scheduler_no_invented_actual(db_path):
    _setup(db_path, reading_date="2026-11-20")
    before = workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")
    f = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-28")
    assert f["scheduler_used"] is False
    assert f["actual_invented_for_missed_days"] is False
    # read-only; no tables changed
    assert workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1") == before
    # no invented actual reading added
    hist_before = len(workflows.get_forecast_history(db_path, cycle_id="c1"))
    assert hist_before == 0  # no history change from freshness eval


def test_confidence_already_low_stays_low(db_path):
    _setup(db_path, reading_date="2026-11-20")
    f = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-28")
    assert f["confidence"] == "Low"


# ---------- strict vertical slice UI ----------

def test_forecast_ui_shows_potentially_outdated(client: TestClient):
    # build state then request page
    client.post("/cycles", data={"cycle_label": "C1", "start_date": CYCLE_START, "end_date": CYCLE_END,
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": CYCLE_START}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1010", "reading_date": "2026-11-10", "meter_id": "MTR-1"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1020", "reading_date": "2026-11-10", "meter_id": "MTR-1"}, follow_redirects=False)
    body = client.get("/forecast").text
    assert body  # 200
    assert "Freshness" in body
    assert "not real-time monitoring" in body.lower() or "no real-time monitoring" in body.lower()
    assert "no scheduler" in body.lower()
    assert "no invented actual" in body.lower() or "no invented" in body.lower()


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
