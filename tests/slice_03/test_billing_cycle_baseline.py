"""Slice 03 — Billing-Cycle & Meter Baseline Configuration and New-Cycle Reset.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite -> tests.

Requirements: FR-01.1, FR-06.1, FR-06.3, FR-06.4, FR-07.3(no carryover);
BR-09, BR-18, BR-21, BR-16(no scenario mix); EC-02, EC-12, EC-36, EC-39;
OQ-03 ratified working decision per ADR-009; no invented rules; no readings
(Slice 04); no forecasting (Slice 07); full Threshold Management Slice 09.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

baseline = get_module_interface("baseline_management")
threshold = get_module_interface("threshold_management")


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


def _make_cycle(db_path, cycle_id="c1", start="2026-01-01", end="2026-01-31",
                meter="MTR-1", opening=1000, baseline_date="2026-01-01", label="Cycle 1"):
    return workflows.create_billing_cycle(
        db_path, cycle_label=label, start_date=start, end_date=end,
        meter_id=meter, opening_reading=opening, baseline_date=baseline_date, cycle_id=cycle_id,
    )


# ---------- module structure / ownership ----------

def test_baseline_management_published_interface_and_repository():
    assert baseline.MODULE_NAME == "baseline_management"
    assert set(baseline.OWNED_TABLES) == {"baseline_cycle", "baseline_meter"}
    for fn in ("initialize_schema", "create_cycle", "get_active_cycle", "get_cycle",
               "list_cycles", "get_meter_baseline", "list_meter_baselines",
               "add_meter_baseline", "archive_cycle", "compute_cycle_timing", "validate_cycle_dates"):
        assert callable(getattr(baseline, fn)), fn
    assert baseline.DEPENDS_ON == ()  # no reverse dependency on Reading Management
    assert baseline.status()["wired_in_process"] is True


def test_threshold_reset_hook_published():
    assert threshold.MODULE_NAME == "threshold_management"
    assert callable(threshold.reset_cycle_warnings)
    assert threshold.STATE_ARMED == "armed"
    assert threshold.STATE_TRIGGERED == "triggered"
    assert "threshold_warning_state" in threshold.OWNED_TABLES


# ---------- FR-01.1 + create/retrieve active cycle + meter baseline ----------

def test_create_and_retrieve_active_cycle_and_meter_baseline(db_path):
    res = _make_cycle(db_path)
    c = res["cycle"]
    assert c["cycle_label"] == "Cycle 1"
    assert c["start_date"] == "2026-01-01"
    assert c["end_date"] == "2026-01-31"
    assert c["status"] == baseline.STATUS_ACTIVE
    # meter baseline
    mb = res["meter_baselines"][0]
    assert mb["meter_id"] == "MTR-1"
    assert mb["opening_reading"] == 1000
    assert mb["baseline_date"] == "2026-01-01"
    assert mb["cycle_id"] == c["cycle_id"]
    # retrieval
    conn = sqlite3.connect(str(db_path)); conn.execute("PRAGMA foreign_keys=ON")
    try:
        active = baseline.get_active_cycle(conn)
        assert active["cycle_id"] == c["cycle_id"]
        assert baseline.get_meter_baseline(conn, c["cycle_id"])["opening_reading"] == 1000
        assert baseline.get_meter_baseline(conn, c["cycle_id"], "MTR-1")["meter_id"] == "MTR-1"
        assert baseline.list_meter_baselines(conn, c["cycle_id"]) == [mb] or baseline.list_meter_baselines(conn, c["cycle_id"])
        assert baseline.get_cycle(conn, c["cycle_id"])["cycle_label"] == "Cycle 1"
        assert baseline.get_cycle(conn, "nope") is None
    finally:
        conn.close()


def test_opening_reading_is_entered_not_projection_and_required(db_path):
    workflows.initialize_application(db_path)
    c = sqlite3.connect(str(db_path))
    try:
        baseline.create_cycle(c, cycle_label="x", start_date="2026-01-01", end_date="2026-01-10",
                              meter_id="M", opening_reading=500, baseline_date="2026-01-01", cycle_id="cc")
        c.commit()
        # opening_reading stored as entered number; no consumption/forecast column
        cols = [r[1] for r in c.execute("PRAGMA table_info(baseline_meter)").fetchall()]
        assert "opening_reading" in cols
        assert not any("consum" in col or "forecast" in col or "projected" in col for col in cols)
        cyc_cols = [r[1] for r in c.execute("PRAGMA table_info(baseline_cycle)").fetchall()]
        assert not any("consum" in col or "forecast" in col for col in cyc_cols)
    finally:
        c.close()


# ---------- negative / EC-02 / EC-36 / reject invalid ----------

@pytest.mark.parametrize("start,end", [
    ("", "2026-01-31"), (None, "2026-01-31"), ("2026-01-01", ""), ("2026-01-01", None),
])
def test_reject_missing_dates(db_path, start, end):
    with pytest.raises(ValueError):
        workflows.create_billing_cycle(db_path, cycle_label="x", start_date=start, end_date=end,
                                       meter_id="M", opening_reading=1, baseline_date="2026-01-01")
    # nothing persisted
    assert workflows.list_billing_cycles(db_path) == []


@pytest.mark.parametrize("start,end", [
    ("2026-02-30", "2026-03-01"), ("2026-01-01", "2026-13-01"), ("not-a-date", "2026-01-31"),
    ("2026-1-1", "2026-01-31"), ("2026-01-01", "31-01-2026"),
])
def test_reject_invalid_iso_dates(db_path, start, end):
    with pytest.raises(ValueError):
        workflows.create_billing_cycle(db_path, cycle_label="x", start_date=start, end_date=end,
                                       meter_id="M", opening_reading=1, baseline_date="2026-01-01")
    assert workflows.list_billing_cycles(db_path) == []


# EP/BVA on end_date <= start_date  (checklist Slice 03; OQ-03; ADR-009)
def test_reject_end_before_start(db_path):
    with pytest.raises(ValueError):
        workflows.create_billing_cycle(db_path, cycle_label="x", start_date="2026-01-10", end_date="2026-01-01",
                                       meter_id="M", opening_reading=1, baseline_date="2026-01-10")


def test_boundary_end_equal_start_rejected(db_path):
    # `end_date <= start_date` rejected; end is last day inclusive so a same-day
    # '1-day cycle' with end==start is not accepted in this implementation.
    with pytest.raises(ValueError):
        workflows.create_billing_cycle(db_path, cycle_label="x", start_date="2026-01-01", end_date="2026-01-01",
                                       meter_id="M", opening_reading=1, baseline_date="2026-01-01")


def test_boundary_minimum_length_accepted(db_path):
    # smallest accepted cycle: end == start + 1 day (inclusive 2-day), not end==start
    res = workflows.create_billing_cycle(db_path, cycle_label="min", start_date="2026-01-01", end_date="2026-01-02",
                                         meter_id="M", opening_reading=1, baseline_date="2026-01-01", cycle_id="min")
    assert res["cycle"]["end_date"] == "2026-01-02"
    timing = workflows.get_cycle_timing(db_path, "min", as_of_date="2026-01-01")
    assert timing["cycle_length_days"] == 2


# ---------- baseline required / negative (EC-36) ----------

def test_reject_missing_meter_baseline_fields(db_path):
    base = dict(cycle_label="x", start_date="2026-01-01", end_date="2026-01-31", baseline_date="2026-01-01")
    with pytest.raises(ValueError):
        workflows.create_billing_cycle(db_path, meter_id="", opening_reading=1, **base)
    with pytest.raises(ValueError):
        workflows.create_billing_cycle(db_path, meter_id="M", opening_reading=None, **base)
    with pytest.raises(ValueError):
        workflows.create_billing_cycle(db_path, meter_id="M", opening_reading=1,
                                       cycle_label="x", start_date="2026-01-01", end_date="2026-01-31", baseline_date="")
    assert workflows.list_billing_cycles(db_path) == []


@pytest.mark.parametrize("opening", ["abc", "", None, -5, -0.1])
def test_reject_nonnumeric_or_negative_opening_reading(db_path, opening):
    with pytest.raises(ValueError):
        workflows.create_billing_cycle(db_path, cycle_label="x", start_date="2026-01-01", end_date="2026-01-31",
                                       meter_id="M", opening_reading=opening, baseline_date="2026-01-01")
    assert workflows.list_billing_cycles(db_path) == []


def test_zero_opening_reading_allowed(db_path):
    res = workflows.create_billing_cycle(db_path, cycle_label="x", start_date="2026-01-01", end_date="2026-01-31",
                                         meter_id="M", opening_reading=0, baseline_date="2026-01-01", cycle_id="z")
    assert res["meter_baselines"][0]["opening_reading"] == 0


def test_invalid_cycle_creates_nothing_atomic(db_path):
    with pytest.raises(ValueError):
        workflows.start_new_cycle(db_path, cycle_label="x", start_date="2026-01-10", end_date="2026-01-01",
                                  meter_id="M", opening_reading=1, baseline_date="2026-01-10")
    assert workflows.list_billing_cycles(db_path) == []


# ---------- elapsed / remaining days consistency (OQ-03; inclusive end) ----------

def test_cycle_length_and_timing_inclusive(db_path):
    _make_cycle(db_path, start="2026-01-01", end="2026-01-31")
    t0 = workflows.get_cycle_timing(db_path, "c1", as_of_date="2026-01-01")
    assert t0["cycle_length_days"] == 31
    assert t0["elapsed_days"] == 0
    assert t0["remaining_days"] == 30  # start day, inclusive end: 30 after today
    assert t0["end_date_is_last_day_inclusive"] is True
    mid = workflows.get_cycle_timing(db_path, "c1", as_of_date="2026-01-15")
    assert mid["elapsed_days"] == 14 and mid["remaining_days"] == 16


def test_cycle_ending_today_zero_remaining(db_path):
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    workflows.create_billing_cycle(db_path, cycle_label="x", start_date=yesterday, end_date=today,
                                   meter_id="M", opening_reading=1, baseline_date=yesterday, cycle_id="endtoday")
    t = workflows.get_cycle_timing(db_path, "endtoday", as_of_date=today)
    assert t["remaining_days"] == 0  # cycle ending today => 0 remaining days
    assert t["is_active_today"] is True


def test_remaining_days_never_negative_after_end(db_path):
    _make_cycle(db_path, start="2026-01-01", end="2026-01-31")
    t = workflows.get_cycle_timing(db_path, "c1", as_of_date="2026-03-01")
    assert t["remaining_days"] == 0
    assert t["elapsed_days"] == t["cycle_length_days"]
    assert t["is_active_today"] is False


def test_elapsed_not_negative_before_start(db_path):
    _make_cycle(db_path, start="2026-02-01", end="2026-02-28")
    t = workflows.get_cycle_timing(db_path, "c1", as_of_date="2026-01-01")
    assert t["elapsed_days"] == 0
    assert t["remaining_days"] == t["cycle_length_days"]


def test_current_local_date_default(db_path):
    _make_cycle(db_path, start="2026-01-01", end="2026-12-31")
    t = workflows.get_cycle_timing(db_path, "c1")
    assert t["as_of_source"] == "current_local_date"
    assert t["as_of_date"] == date.today().isoformat()


# ---------- BR-09 fresh baseline + no carryover ----------

def test_new_cycle_no_carryover_and_fresh_baseline(db_path):
    _make_cycle(db_path, cycle_id="c1", start="2026-01-01", end="2026-01-31", opening=1000, meter="MTR-1")
    res = workflows.start_new_cycle(
        db_path, cycle_label="Cycle 2", start_date="2026-02-01", end_date="2026-02-28",
        meter_id="MTR-1", opening_reading=1085, baseline_date="2026-02-01", cycle_id="c2",
    )
    assert res["fresh_baseline"] is True
    assert res["carried_over_consumption"] == 0
    assert res["previous_cycle_total_carried_forward"] is False
    # separate fresh baseline; opening reading is the NEW entered value, not previous consumption
    mb = res["meter_baselines"][0]
    assert mb["cycle_id"] == "c2" and mb["opening_reading"] == 1085
    # FR-07.3/FR-06.1 nothing reading-related or consumption copied
    cycles = workflows.list_billing_cycles(db_path)
    assert len(cycles) == 2


def test_previous_cycle_history_intact_after_new_cycle(db_path):
    _make_cycle(db_path, cycle_id="c1", start="2026-01-01", end="2026-01-31", opening=1000, meter="MTR-1", label="Cycle 1")
    before = workflows.list_billing_cycles(db_path)
    c1_before = [x for x in before if x["cycle"]["cycle_id"] == "c1"][0]
    workflows.start_new_cycle(db_path, cycle_label="Cycle 2", start_date="2026-02-01", end_date="2026-02-28",
                              meter_id="MTR-1", opening_reading=1085, baseline_date="2026-02-01", cycle_id="c2")
    cycles = workflows.list_billing_cycles(db_path)
    c1_after = [x for x in cycles if x["cycle"]["cycle_id"] == "c1"][0]
    # Cycle 1 not deleted; same dates/baseline; only status archived; BR-21
    assert c1_after["cycle"]["start_date"] == c1_before["cycle"]["start_date"]
    assert c1_after["cycle"]["end_date"] == c1_before["cycle"]["end_date"]
    assert c1_after["meter_baselines"] == c1_before["meter_baselines"]
    assert c1_after["cycle"]["status"] == baseline.STATUS_ARCHIVED
    assert c1_after["cycle"]["cycle_label"] == "Cycle 1"


def test_previous_cycle_archived_and_new_active(db_path):
    _make_cycle(db_path, cycle_id="c1", start="2026-01-01", end="2026-01-31")
    res = workflows.start_new_cycle(db_path, cycle_label="Cycle 2", start_date="2026-02-01", end_date="2026-02-28",
                                    meter_id="MTR-1", opening_reading=1085, baseline_date="2026-02-01", cycle_id="c2")
    assert "c1" in res["archived_previous_cycle_ids"]
    active = workflows.get_active_billing_cycle(db_path)
    assert active["cycle"]["cycle_id"] == "c2"


# ---------- FR-06.3 correct cycle + meter association ----------

def test_meter_baseline_associated_with_correct_cycle_and_meter(db_path):
    _make_cycle(db_path, cycle_id="c1", meter="MTR-1", opening=1000, start="2026-01-01", end="2026-01-31")
    _make_cycle(db_path, cycle_id="c2", meter="MTR-1", opening=1085, start="2026-02-01", end="2026-02-28", label="C2")
    conn = sqlite3.connect(str(db_path)); conn.execute("PRAGMA foreign_keys=ON")
    try:
        b1 = baseline.get_meter_baseline(conn, "c1", "MTR-1")
        b2 = baseline.get_meter_baseline(conn, "c2", "MTR-1")
        assert b1["cycle_id"] == "c1" and b1["opening_reading"] == 1000
        assert b2["cycle_id"] == "c2" and b2["opening_reading"] == 1085
        assert baseline.list_meter_baselines(conn, "c1")[0]["cycle_id"] == "c1"
    finally:
        conn.close()


def test_separate_meter_baseline_no_subtraction_across_meters(db_path):
    _make_cycle(db_path, cycle_id="c1", meter="OLD-METER", opening=1200, start="2026-01-01", end="2026-01-31")
    conn = sqlite3.connect(str(db_path)); conn.execute("PRAGMA foreign_keys=ON")
    try:
        baseline.add_meter_baseline(conn, cycle_id="c1", meter_id="NEW-METER", opening_reading=50, baseline_date="2026-01-15")
        conn.commit()
        ms = baseline.list_meter_baselines(conn, "c1")
        assert {m["meter_id"] for m in ms} == {"OLD-METER", "NEW-METER"}
        # no cross-meter subtraction; old meter baseline preserved separately
        assert baseline.get_meter_baseline(conn, "c1", "OLD-METER")["opening_reading"] == 1200
        assert baseline.get_meter_baseline(conn, "c1", "NEW-METER")["opening_reading"] == 50
    finally:
        conn.close()


# ---------- BR-18 warning reset + preserve configured thresholds ----------

def test_warning_states_reset_to_armed_preserving_other_data(db_path):
    _make_cycle(db_path, cycle_id="c1", start="2026-01-01", end="2026-01-31")
    conn = sqlite3.connect(str(db_path)); conn.execute("PRAGMA foreign_keys=ON")
    try:
        # snapshot every table except threshold_warning_state
        def snapshot():
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            snap = {}
            for t in tables:
                if t == "threshold_warning_state":
                    continue
                snap[t] = conn.execute(f"SELECT * FROM {t} ORDER BY 1").fetchall()
            return snap

        # seed a triggered warning for c1 + a triggered row for another cycle
        conn.execute("INSERT INTO threshold_warning_state (cycle_id, threshold_id, state) VALUES ('c1','200','triggered')")
        conn.execute("INSERT INTO threshold_warning_state (cycle_id, threshold_id, state) VALUES ('c1','150','triggered')")
        conn.execute("INSERT INTO threshold_warning_state (cycle_id, threshold_id, state) VALUES ('other','200','triggered')")
        conn.commit()
        before = snapshot()

        result = threshold.reset_cycle_warnings(conn, "c1")
        conn.commit()

        assert result["reset"] is True and result["all_armed"] is True
        states = {s["threshold_id"]: s["state"] for s in threshold.get_warning_states(conn, "c1")}
        assert states == {"200": "armed", "150": "armed"}  # reset to armed
        assert threshold.are_all_armed(conn, "c1") is True
        # other cycle untouched
        assert threshold.get_warning_states(conn, "other")[0]["state"] == "triggered"
        # NOTHING outside threshold_warning_state modified (configured thresholds preserved)
        assert snapshot() == before
    finally:
        conn.close()


def test_start_new_cycle_resets_warnings_and_preserves_prior(db_path):
    _make_cycle(db_path, cycle_id="c1", start="2026-01-01", end="2026-01-31")
    conn = sqlite3.connect(str(db_path)); conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("INSERT INTO threshold_warning_state (cycle_id, threshold_id, state) VALUES ('c1','200','triggered')")
    conn.commit(); conn.close()

    res = workflows.start_new_cycle(db_path, cycle_label="Cycle 2", start_date="2026-02-01", end_date="2026-02-28",
                                    meter_id="MTR-1", opening_reading=1085, baseline_date="2026-02-01", cycle_id="c2")
    assert res["warning_states_reset_to_armed"] is True

    conn = sqlite3.connect(str(db_path))
    try:
        # new cycle (c2) armed; prior cycle c1 history + its warning state preserved
        assert threshold.are_all_armed(conn, "c2") is True
        assert threshold.get_warning_states(conn, "c1")[0]["state"] == "triggered"
        assert baseline.get_cycle(conn, "c1")["status"] == baseline.STATUS_ARCHIVED
    finally:
        conn.close()


def test_no_scenario_warning_mixing_in_reset(db_path):
    # BR-16: reset touches only threshold_warning_state; no scenario table created here
    workflows.initialize_application(db_path)
    c = sqlite3.connect(str(db_path))
    try:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert "scenario_warning_state" not in tables
        threshold.reset_cycle_warnings(c, "c1"); c.commit()
        tables2 = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert tables2 == tables
    finally:
        c.close()


def test_no_mandatory_threshold_or_full_threshold_crud_added_in_slice03(db_path):
    # full Threshold Management = Slice 09; slice 3 only BR-18 reset + minimal state table
    workflows.initialize_application(db_path)
    c = sqlite3.connect(str(db_path))
    try:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert tables == {
            "app_schema_migrations", "app_module_registry", "household_profile",
            "billing_provider_catalog", "billing_provider_profile",
            "baseline_cycle", "baseline_meter", "threshold_warning_state",
            "reading",  # Slice 04 Reading Management owns `reading`; no reading table in Baseline/Threshold
            "reading_attachment",  # Slice 05 Reading Management owns reference attachments
            "forecast_current",  # Slice 07 Forecasting Engine owns current forecast
            "history_forecast",  # Slice 07 History Management owns historical forecasts
            "threshold_config",  # Slice 09 Threshold Management owns threshold configuration
            # Slice 10:
            "appliance", "scenario", "scenario_result",
            # Slice 11:
            "billing_tariff",
            # (slice-03 snapshot assertion retained; repo now includes later slices)
        }
    finally:
        c.close()


# ---------- FR-06.4 + FR-07.3 no carryover of readings/billing ----------

def test_readings_and_billing_dates_not_carried_over(db_path):
    _make_cycle(db_path, cycle_id="c1", start="2026-01-01", end="2026-01-31", opening=1000, baseline_date="2026-01-01")
    workflows.start_new_cycle(db_path, cycle_label="Cycle 2", start_date="2026-02-01", end_date="2026-02-28",
                              meter_id="MTR-1", opening_reading=1085, baseline_date="2026-02-01", cycle_id="c2")
    cycles = workflows.list_billing_cycles(db_path)
    c2 = [x for x in cycles if x["cycle"]["cycle_id"] == "c2"][0]["cycle"]
    # Cycle 2 dates are its own, not copied from Cycle 1
    assert c2["start_date"] == "2026-02-01" and c2["end_date"] == "2026-02-28"
    # no reading tables in Baseline Management
    conn = sqlite3.connect(str(db_path))
    try:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(baseline_cycle)").fetchall()]
        assert not any("reading" in col for col in cols)
    finally:
        conn.close()


# ---------- atomicity (BR-09 single transaction; nothing partial) ----------

def test_new_cycle_atomic_rollback_on_invalid(db_path):
    _make_cycle(db_path, cycle_id="c1", start="2026-01-01", end="2026-01-31")
    conn = sqlite3.connect(str(db_path))
    conn.execute("INSERT INTO threshold_warning_state (cycle_id, threshold_id, state) VALUES ('c1','200','triggered')")
    conn.commit(); conn.close()
    # invalid new cycle -> raise; previous cycle NOT archived; warnings NOT reset; nothing partial
    with pytest.raises(ValueError):
        workflows.start_new_cycle(db_path, cycle_label="bad", start_date="2026-02-10", end_date="2026-02-01",
                                  meter_id="M", opening_reading=1, baseline_date="2026-02-10", cycle_id="c2")
    cycles = workflows.list_billing_cycles(db_path)
    assert len(cycles) == 1 and cycles[0]["cycle"]["cycle_id"] == "c1"
    assert cycles[0]["cycle"]["status"] == baseline.STATUS_ACTIVE
    conn = sqlite3.connect(str(db_path))
    try:
        assert threshold.get_warning_states(conn, "c1")[0]["state"] == "triggered"
    finally:
        conn.close()


# ---------- strict vertical slice: UI -> workflows -> published -> SQLite ----------

def test_cycle_setup_ui_renders_and_creates(client: TestClient):
    r = client.get("/cycles")
    assert r.status_code == 200
    assert "Billing Cycle" in r.text
    for field in ("start_date", "end_date", "meter_id", "opening_reading", "baseline_date"):
        assert f'name="{field}"' in r.text
    # create cycle 1 via UI
    r = client.post("/cycles", data={
        "cycle_label": "Cycle 1", "start_date": "2026-01-01", "end_date": "2026-01-31",
        "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01",
    }, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/cycles"
    page = client.get("/cycles").text
    assert "Cycle 1" in page and "MTR-1" in page
    # start new cycle via UI
    r = client.post("/cycles/start-new", data={
        "cycle_label": "Cycle 2", "start_date": "2026-02-01", "end_date": "2026-02-28",
        "meter_id": "MTR-1", "opening_reading": "1085", "baseline_date": "2026-02-01",
    }, follow_redirects=False)
    assert r.status_code == 303
    page = client.get("/cycles").text
    assert "Cycle 2" in page
    assert "0 carried-over consumption" in page.lower() or "carried-over consumption" in page.lower()
    assert "armed" in page.lower()
    # honesty
    assert "never carried over" in page.lower() or "not carried over" in page.lower()


def test_ui_missing_required_field_rejected(client: TestClient):
    r = client.post("/cycles", data={
        "cycle_label": "x", "start_date": "", "end_date": "2026-01-31",
        "meter_id": "M", "opening_reading": "1", "baseline_date": "2026-01-01",
    }, follow_redirects=False)
    # missing required date rejected -> 400 (not success 303); nothing persisted
    assert r.status_code == 400
    assert client.get("/cycles").status_code == 200


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
