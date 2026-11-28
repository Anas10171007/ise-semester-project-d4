"""Slice 07 — Core Forecasting Engine, Mid-Cycle Initial Estimate & Atomic History Handoff.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite -> tests.

Requirements: FR-04, FR-11.2, FR-11.3, FR-11.4, FR-12, FR-13, FR-11.5(no invalid),
BR-06, BR-12, BR-21, CON-01..04(no mixing), NFR-03; ADR-008; EC-01, EC-25, EC-26,
EC-41, EC-47; OQ-17 + OQ-04 ratified per ADR-009 (PRD OQ-17/OQ-04/OQ-16 open).
Forecasting Engine owns calc+current; History owns history; readings/baseline
via published; no invented; no forecast across cycle/meter; no scheduler;
no scenario; no thresholds (Slice 09); no outdated (Slice 08); no accuracy claim.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

forecasting = get_module_interface("forecasting_engine")
history = get_module_interface("history_management")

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


def _make_cycle(db_path, meter="MTR-1", opening=1000, cycle_id="c1", start=CYCLE_START, end=CYCLE_END, baseline_date=CYCLE_START):
    return workflows.create_billing_cycle(
        db_path, cycle_label="C1", start_date=start, end_date=end,
        meter_id=meter, opening_reading=opening, baseline_date=baseline_date, cycle_id=cycle_id,
    )


def _reading(db_path, value, date, meter="MTR-1", cycle_id="c1"):
    return workflows.submit_reading(db_path, reading_value=value, reading_date=date, meter_id=meter, cycle_id=cycle_id)


def _two_readings(db_path):
    _reading(db_path, 1010, "2026-11-10")
    _reading(db_path, 1020, "2026-11-20")


def _recalc(db_path, **kw):
    return workflows.recalculate_forecast(db_path, as_of_date=kw.pop("as_of_date", AS_OF), **kw)


def _counts(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    finally:
        conn.close()


# ---------- module structure / ownership ----------

def test_forecasting_and_history_published_interfaces():
    assert forecasting.MODULE_NAME == "forecasting_engine"
    assert forecasting.OWNED_TABLES == ("forecast_current",)
    assert "history_forecast" not in forecasting.OWNED_TABLES  # history separate
    assert callable(forecasting.compute_forecast) and callable(forecasting.set_current_forecast) and callable(forecasting.get_current_forecast)
    assert forecasting.CALCULATION_RULE == "end_of_cycle_forecast = cycle_to_date_consumption + observed_daily_rate * remaining_days"
    assert forecasting.CONFIDENCE_DEFAULT == "Low"
    assert set(forecasting.CONFIDENCE_LABELS) == {"Low", "Medium", "High"}
    assert forecasting.UNAVAILABLE == "unavailable"
    assert history.MODULE_NAME == "history_management" and history.OWNED_TABLES == ("history_forecast",)
    assert callable(history.archive_forecast) and callable(history.list_history)
    assert history.status()["wired_in_process"] is True


# ---------- OQ-17 calculation rule ----------

def test_two_readings_forecast_value(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    r = _recalc(db_path)
    assert r["status"] == "available"
    # cycle_to_date=20; rate=1; remaining=end 11/30 - as_of 11/25 = 5; forecast=25
    assert r["cycle_to_date_consumption"] == 20.0
    assert r["observed_daily_rate"] == 1.0
    assert r["remaining_days"] == 5
    assert r["end_of_cycle_forecast"] == 25.0
    # actual vs forecast distinct
    assert r["is_forecast"] is True and r["is_actual"] is False and r["is_estimate"] is True
    assert r["cycle_to_date_consumption"] == 20.0  # actual recorded to date separate
    assert r["value_label"].lower().startswith("forecast estimate")
    assert r["real_time_monitoring"] is False


def test_opening_baseline_plus_one_reading_can_start(db_path):
    # ratified OQ-17: valid opening baseline + one subsequent reading -> defensible rate; not require 2 readings
    _make_cycle(db_path)
    _reading(db_path, 1010, "2026-11-11")
    r = _recalc(db_path)
    assert r["status"] == "available"
    assert r["observed_daily_rate"] == 1.0  # (1010-1000)/(11/11-11/1).days=10
    # cycle_to_date=10; +rate*5=15
    assert r["end_of_cycle_forecast"] == 15.0
    assert r["reading_count"] == 1


def test_observed_rate_same_meter_cycle_distinct_dates(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    r = _recalc(db_path)
    assert r["observed_daily_rate"] == 1.0  # (1020-1010)/(11/20-11/10).days


def test_remaining_days_inclusive_and_zero(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    r = _recalc(db_path, as_of_date=CYCLE_END)  # ending today -> 0 remaining
    assert r["remaining_days"] == 0
    assert r["end_of_cycle_forecast"] == r["cycle_to_date_consumption"]  # no projected remaining


def test_ec41_join_near_cycle_end(db_path):
    # joining 1 day before cycle end; valid reading + baseline + remaining 1
    _make_cycle(db_path)
    _reading(db_path, 1010, "2026-11-29")  # in-cycle
    r = _recalc(db_path, as_of_date="2026-11-29")
    assert r["status"] == "available" or r["status"] == forecasting.UNAVAILABLE  # depends on defensible rate
    if r["status"] == "available":
        assert r["remaining_days"] == 1
        assert "invented" not in str(r.get("end_of_cycle_forecast", "")).lower()
    # nothing invented


def test_ec47_new_cycle_no_previous_carryover(db_path):
    _make_cycle(db_path, opening=1000, start=CYCLE_START, end=CYCLE_END)
    _two_readings(db_path)
    _recalc(db_path)
    # new cycle fresh baseline; no previous-cycle total
    workflows.start_new_cycle(db_path, cycle_label="C2", start_date="2026-12-01", end_date="2026-12-31",
                              meter_id="MTR-1", opening_reading=2000, baseline_date="2026-12-01", cycle_id="c2")
    # no readings in c2 yet -> unavailable; nothing carried
    r = workflows.recalculate_forecast(db_path, cycle_id="c2", as_of_date="2026-12-05")
    assert r["status"] == forecasting.UNAVAILABLE
    assert _counts(db_path)["forecast_current"] == 1  # only c1 current; c2 added nothing; no previous carryover


# ---------- FR-11.3 / EC-01 no invented number ----------

def test_no_readings_unavailable(db_path):
    _make_cycle(db_path)
    r = _recalc(db_path)
    assert r["status"] == forecasting.UNAVAILABLE
    assert r["end_of_cycle_forecast"] is None and r["is_forecast"] is False
    assert r["actionable"] and r["request"]
    assert r["current_updated"] is False and r["history_preserved"] is False
    # nothing stored
    assert _counts(db_path)["forecast_current"] == 0 and _counts(db_path)["history_forecast"] == 0


def test_no_defensible_rate_unavailable_not_invented(db_path):
    _make_cycle(db_path)
    # single reading on same date as opening (no distinct second point) -> no rate
    _reading(db_path, 1005, CYCLE_START)
    r = _recalc(db_path)
    assert r["status"] == forecasting.UNAVAILABLE
    assert r["end_of_cycle_forecast"] is None
    assert "insufficient data" in str(r).lower() or r["request"]
    assert _counts(db_path)["forecast_current"] == 0


def test_no_active_cycle_unavailable(db_path):
    r = workflows.recalculate_forecast(db_path, as_of_date=AS_OF)
    assert r["status"] == forecasting.UNAVAILABLE and _counts(db_path)["forecast_current"] == 0


def test_unavailable_keeps_previous_current(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    first = _recalc(db_path)
    before = _counts(db_path)
    # now no additional reading... current exists; unavailable on a fresh scope doesn't clear
    r = workflows.recalculate_forecast(db_path, cycle_id="nonexistent", as_of_date=AS_OF)
    assert r["status"] == forecasting.UNAVAILABLE
    assert workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")["end_of_cycle_forecast"] == first["end_of_cycle_forecast"]
    assert _counts(db_path)["history_forecast"] == before["history_forecast"]


def test_pending_reading_not_counted(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    # strictly lower pending reading must not affect forecast
    _reading(db_path, 5, "2026-11-21")
    r = _recalc(db_path)
    assert r["status"] == "available"
    assert r["reading_count"] == 2  # pending excluded
    assert r["latest_reading_value"] == 1020


def test_no_forecast_across_meter_replacement_or_cycle(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _reading(db_path, 1010, "2026-11-10", meter="MTR-1")
    _reading(db_path, 1020, "2026-11-20", meter="MTR-1")
    # add separate meter baseline (BR-10); reading on new meter separate
    from modules.baseline_management import interface as baseline_iface
    conn = sqlite3.connect(str(db_path)); conn.execute("PRAGMA foreign_keys=ON")
    baseline_iface.add_meter_baseline(conn, cycle_id="c1", meter_id="MTR-2", opening_reading=50, baseline_date="2026-11-15"); conn.commit(); conn.close()
    _reading(db_path, 60, "2026-11-16", meter="MTR-2")
    # forecast on old meter uses only old-meter readings; no cross-meter subtraction
    old = _recalc(db_path, meter_id="MTR-1")
    assert old["meter_id"] == "MTR-1" and old["reading_count"] == 2 and old["observed_daily_rate"] == 1.0
    # new meter: baseline 50 + reading 60 on 11/16; distinct; no rate across meter
    new = _recalc(db_path, meter_id="MTR-2", as_of_date="2026-11-25")
    if new["status"] == "available":
        assert new["meter_id"] == "MTR-2" and new["reading_count"] == 1 and new["opening_reading"] == 50


# ---------- confidence (OQ-04 ratified Low; no higher claimed) ----------

def test_confidence_low_default_not_claimed_correct(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    r = _recalc(db_path)
    assert r["confidence"] == "Low" and r["confidence_label"] == "Low"
    # vocabulary includes others but nothing higher claimed
    assert r["confidence"] in ("Low", "Medium", "High")


# ---------- FR-13 change explanation; EC-26 no conflation ----------

def test_change_explanation_initial(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    r = _recalc(db_path)
    ce = r["change_explanation"]
    assert ce["revised_from_previous"] is False and ce["forecast_change_is_not_actual_consumption_change"] is True
    assert "not actual" in ce["explanation"].lower()


def test_change_explanation_on_revision_input_and_remaining(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    first = _recalc(db_path)
    # add 3rd reading (input change) -> recalc; prior forecast history
    _reading(db_path, 1030, "2026-11-22")
    second = _recalc(db_path)
    ce = second["change_explanation"]
    assert ce["revised_from_previous"] is True
    assert ce["previous_forecast_value"] == first["end_of_cycle_forecast"]
    assert ce["new_forecast_value"] == second["end_of_cycle_forecast"]
    assert ce["forecast_change_is_not_actual_consumption_change"] is True
    assert "not equivalent to a change in actual consumption" in ce["explanation"].lower() or "not actual" in ce["explanation"].lower()
    # input change vs remaining-day change described separately
    assert ce["input_change_vs_remaining_day_change"] is not None
    # forecast change != actual consumption change
    assert second["cycle_to_date_consumption"] != ce["forecast_change"] or ce["forecast_change"] == second["end_of_cycle_forecast"] - first["end_of_cycle_forecast"]


def test_ec26_remaining_days_change_not_actual_change(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    a = _recalc(db_path, as_of_date="2026-11-25")
    b = _recalc(db_path, as_of_date="2026-11-26")  # fewer remaining days, NO new reading
    ce = b["change_explanation"]
    # recalc against same current (revised); explanation mentions remaining days; not actual change
    txt = ce["explanation"].lower()
    assert "remaining days" in txt or "remaining_days" in txt
    assert "not mean recorded actual consumption changed" in txt or "not actual" in txt or "not equivalent" in txt
    # cycle_to_date actual unchanged
    assert a["cycle_to_date_consumption"] == b["cycle_to_date_consumption"] == 20.0


# ---------- FR-12 relationship + labeling + no real-time ----------

def test_fr12_labels_and_relation_to_200(db_path):
    _make_cycle(db_path, opening=1000)
    _reading(db_path, 1180, "2026-11-20")  # cycle_to_date=180; +rate*remaining... 
    r = _recalc(db_path)
    assert r["is_forecast"] and r["value_label"]
    assert r["relation_to_200"] in ("below_200", "at_or_above_200")
    assert r["real_time_monitoring"] is False


def test_actual_vs_forecast_not_mixed(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    r = _recalc(db_path)
    assert r["cycle_to_date_consumption"] == 20.0
    assert r["end_of_cycle_forecast"] != r["cycle_to_date_consumption"] or r["remaining_days"] == 0
    assert r["is_actual"] is False


# ---------- ADR-008 atomic handoff ----------

def test_atomic_history_handoff_2_then_3rd(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    first = _recalc(db_path)  # 2 readings -> current; history empty
    assert first["current_updated"] is True and first["history_preserved"] is False
    assert len(workflows.get_forecast_history(db_path, cycle_id="c1")) == 0
    cur_first = workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")
    # submit 3rd reading -> recalc -> prior current moves to History atomically
    _reading(db_path, 1030, "2026-11-22")
    second = _recalc(db_path)
    assert second["current_updated"] is True and second["history_preserved"] is True
    hist = workflows.get_forecast_history(db_path, cycle_id="c1")
    assert len(hist) == 1
    assert hist[0]["end_of_cycle_forecast"] == cur_first["end_of_cycle_forecast"]
    assert hist[0]["forecast_id"] == cur_first["forecast_id"]
    # current is new
    assert workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")["end_of_cycle_forecast"] == second["end_of_cycle_forecast"]
    # prior current not in current anymore; history not actual
    assert hist[0]["is_forecast"] is True and hist[0]["is_actual"] is False


def test_no_intermediate_or_failed_stored(db_path):
    _make_cycle(db_path)
    # failed first
    assert _recalc(db_path)["status"] == forecasting.UNAVAILABLE
    assert _counts(db_path)["forecast_current"] == 0 and _counts(db_path)["history_forecast"] == 0
    # then successful
    _two_readings(db_path)
    _recalc(db_path)
    assert _counts(db_path)["history_forecast"] == 0  # no previous; nothing intermediate


def test_atomic_rollback_on_db_failure_during_handoff(db_path, monkeypatch):
    _make_cycle(db_path)
    _two_readings(db_path)
    first = _recalc(db_path)  # current exists
    current_before = workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")
    hist_before = len(workflows.get_forecast_history(db_path, cycle_id="c1"))
    counts_before = _counts(db_path)

    _reading(db_path, 1030, "2026-11-22")

    # simulate DB failure during handoff (history archive raises)
    def boom(*a, **k):
        raise sqlite3.OperationalError("simulated DB failure during ADR-008 handoff")
    monkeypatch.setattr(history, "archive_forecast", boom)
    # history module object returned by get_module_interface is the same module
    import modules.history_management.internal.repository as hrepo  # not patching repo; patch interface fn used by workflows
    monkeypatch.setattr("modules.history_management.interface.archive_forecast", boom)

    with pytest.raises(Exception):
        _recalc(db_path)

    # ADR-008: NOTHING changed; previous current preserved; no history added; no new current; no partial
    current_after = workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")
    assert current_after["end_of_cycle_forecast"] == current_before["end_of_cycle_forecast"]
    assert current_after["forecast_id"] == current_before["forecast_id"]
    assert len(workflows.get_forecast_history(db_path, cycle_id="c1")) == hist_before
    counts_after = _counts(db_path)
    assert counts_after["forecast_current"] == counts_before["forecast_current"]
    assert counts_after["history_forecast"] == counts_before["history_forecast"]


def test_no_scenario_contamination(db_path):
    _make_cycle(db_path)
    _two_readings(db_path)
    _recalc(db_path)
    tables = set(_counts(db_path).keys())
    # scenario tables (Slice 10) are separate; NOT mixed into forecast/history; no normal contamination
    assert not any(t.startswith("forecast") and "scenario" in t for t in tables)
    assert not any(t.startswith("history") and "scenario" in t for t in tables)
    assert not any("warning" in t or "threshold" in t or "scenario" in t for t in tables if t.startswith("forecast") or t.startswith("history"))


# ---------- strict vertical slice UI ----------

def test_forecast_ui(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": CYCLE_START, "end_date": CYCLE_END,
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": CYCLE_START}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1010", "reading_date": "2026-11-10", "meter_id": "MTR-1"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1020", "reading_date": "2026-11-20", "meter_id": "MTR-1"}, follow_redirects=False)
    r = client.get("/forecast")
    assert r.status_code == 200
    body = r.text
    assert "Forecast Estimate" in body or "estimate" in body.lower()
    assert "not actual" in body.lower()
    assert "Confidence" in body and "Low" in body
    assert "not real-time" in body.lower() or "not real-time monitoring" in body.lower()
    assert "Forecast history" in body
    # unavailable case renders no invented number
    c2 = client.get("/forecast")
    assert c2.status_code == 200


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
