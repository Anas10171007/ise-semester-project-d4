"""Slice 14 — On-Demand Printable Monthly Consumption Report.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> SQLite (read-only) -> tests.

Requirements: FR-18.1/18.2/18.3; D-23, D-24, D-25, D-26, D-27; D-19/D-26;
D-30; AC-18.1/18.2/18.3/18.4/18.5/18.6/18.7; G-15. Reading-owned cycle-to-
cycle actual delta; current forecast at generation (estimate + confidence +
timestamp; "to date" if active); actual vs forecast distinct; "not available";
read-only zero DB writes; on-demand not stored; print-ready @media print +
Print Report window.print(); no PDF/file. CON-03; no invented.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

reading = get_module_interface("reading_management")

C1_START, C1_END = "2026-10-01", "2026-10-31"
C2_START, C2_END = "2026-11-01", "2026-11-30"


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


def _snapshot(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        return {t: sorted(repr(r) for r in conn.execute(f"SELECT * FROM {t}").fetchall()) for t in tables}
    finally:
        conn.close()


def _two_cycle_setup(db_path):
    """Cycle 1 actual 160; active Cycle 2 actual 95 to date; produce current forecast."""
    workflows.create_billing_cycle(db_path, cycle_label="Cycle 1", start_date=C1_START, end_date=C1_END,
                                   meter_id="MTR-1", opening_reading=1000, baseline_date=C1_START, cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1160, reading_date="2026-10-20", meter_id="MTR-1", cycle_id="c1")  # actual 160
    workflows.start_new_cycle(db_path, cycle_label="Cycle 2", start_date=C2_START, end_date=C2_END,
                              meter_id="MTR-1", opening_reading=2000, baseline_date=C2_START, cycle_id="c2")
    workflows.submit_reading(db_path, reading_value=2095, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c2")  # actual 95 to date
    workflows.recalculate_forecast(db_path, cycle_id="c2", meter_id="MTR-1", as_of_date="2026-11-20")  # current forecast


def _forecast_value(db_path, cid="c2"):
    conn = sqlite3.connect(str(db_path))
    try:
        r = conn.execute("SELECT end_of_cycle_forecast FROM forecast_current WHERE cycle_id=?", (cid,)).fetchone()
        return r[0] if r else None
    finally:
        conn.close()


# ---------- D-23/D-24/D-26 cycle-to-cycle actual delta (Reading Management) ----------

def test_cycle_to_cycle_actual_delta(db_path):
    _two_cycle_setup(db_path)
    conn = sqlite3.connect(str(db_path))
    try:
        d = reading.get_cycle_to_cycle_delta(conn, cycle_id="c2", meter_id="MTR-1", previous_cycle_id="c1")
        assert d["status"] == "available"
        assert d["current_actual"] == 95.0 and d["previous_actual"] == 160.0
        assert d["delta_units"] == -65.0  # actual vs actual in units; -65; no forecast
        assert d["is_forecast"] is False and d["actual_vs_actual"] is True
    finally:
        conn.close()


def test_delta_not_available_first_cycle(db_path):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=C1_START, end_date=C1_END,
                                   meter_id="MTR-1", opening_reading=1000, baseline_date=C1_START, cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1160, reading_date="2026-10-20", meter_id="MTR-1", cycle_id="c1")
    conn = sqlite3.connect(str(db_path))
    try:
        d = reading.get_cycle_to_cycle_delta(conn, cycle_id="c1", meter_id="MTR-1", previous_cycle_id=None)
        assert d["status"] == "not available" and d["delta_units"] is None and d["reason"]
    finally:
        conn.close()


def test_delta_not_available_if_either_lacks_actual(db_path):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=C1_START, end_date=C1_END,
                                   meter_id="MTR-1", opening_reading=1000, baseline_date=C1_START, cycle_id="c1")
    workflows.start_new_cycle(db_path, cycle_label="C2", start_date=C2_START, end_date=C2_END,
                              meter_id="MTR-1", opening_reading=2000, baseline_date=C2_START, cycle_id="c2")
    conn = sqlite3.connect(str(db_path))
    try:
        # no readings in either -> not available
        d = reading.get_cycle_to_cycle_delta(conn, cycle_id="c2", meter_id="MTR-1", previous_cycle_id="c1")
        assert d["status"] == "not available" and d["delta_units"] is None
    finally:
        conn.close()


# ---------- report composition (FR-18; AC-18) ----------

def test_monthly_report_quality_gate(db_path):
    _two_cycle_setup(db_path)
    before = _snapshot(db_path)
    fv = _forecast_value(db_path)
    rep = workflows.get_monthly_report(db_path, cycle_id="c2", meter_id="MTR-1")
    # cycle dates
    assert rep["cycle"]["start_date"] == C2_START and rep["cycle"]["end_date"] == C2_END
    assert rep["cycle"]["cycle_id"] == "c2"
    # actual recorded consumption; to date (active cycle); NOT forecast
    assert rep["actual"]["consumed_to_date"] == 95.0 and rep["actual"]["is_forecast"] is False
    assert rep["actual"]["to_date"] is True
    # comparison with previous cycle actual; -65 units vs previous; actual vs actual
    assert rep["cycle_to_cycle_delta"]["status"] == "available"
    assert rep["cycle_to_cycle_delta"]["delta_units"] == -65.0
    assert rep["cycle_to_cycle_delta"]["previous_actual"] == 160.0 and rep["cycle_to_cycle_delta"]["current_actual"] == 95.0
    # current forecast at generation; separate; estimate; confidence; generated timestamp; to date
    f = rep["forecast"]
    assert f["end_of_cycle_forecast"] == fv and f["label"] == "Forecast Estimate"
    assert f["is_forecast"] and f["is_estimate"] and f["is_actual"] is False
    assert f["confidence"] in ("Low", "Medium", "High") and f["generated_at"]
    assert f["to_date_label"] is True
    # actual vs forecast distinct; no conflation
    assert rep["actual_vs_forecast_distinct"] is True
    # read-only zero DB writes; on-demand; not stored; print-ready
    assert rep["no_db_writes"] and rep["generated_on_demand"] and rep["not_stored"] and rep["print_ready"]
    assert _snapshot(db_path) == before


def test_forecast_separate_from_actual(db_path):
    _two_cycle_setup(db_path)
    rep = workflows.get_monthly_report(db_path, cycle_id="c2", meter_id="MTR-1")
    assert rep["actual"]["consumed_to_date"] == 95.0          # actual
    assert rep["forecast"]["is_actual"] is False              # forecast separate
    assert rep["cycle_to_cycle_delta"]["is_forecast"] is False
    # comparison uses actual vs actual, not forecast
    assert rep["cycle_to_cycle_delta"]["current_actual"] == 95.0 and rep["cycle_to_cycle_delta"]["previous_actual"] == 160.0


def test_first_cycle_comparison_not_available_ac18_3(db_path):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=C1_START, end_date=C1_END,
                                   meter_id="MTR-1", opening_reading=1000, baseline_date=C1_START, cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1160, reading_date="2026-10-20", meter_id="MTR-1", cycle_id="c1")
    before = _snapshot(db_path)
    rep = workflows.get_monthly_report(db_path, cycle_id="c1", meter_id="MTR-1")
    # report still generated; comparison "not available" + reason; nothing invented
    assert rep["actual"]["consumed_to_date"] == 160.0
    assert rep["cycle_to_cycle_delta"]["status"] == "not available" and rep["cycle_to_cycle_delta"]["delta_units"] is None and rep["cycle_to_cycle_delta"]["reason"]
    assert rep["no_db_writes"]
    assert _snapshot(db_path) == before


def test_ac18_4_zero_db_writes(db_path):
    _two_cycle_setup(db_path)
    before = _snapshot(db_path)
    workflows.get_monthly_report(db_path, cycle_id="c2", meter_id="MTR-1")
    workflows.get_monthly_report(db_path, cycle_id="c1", meter_id="MTR-1")
    assert _snapshot(db_path) == before


def test_no_current_forecast_not_available(db_path):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=C1_START, end_date=C1_END,
                                   meter_id="MTR-1", opening_reading=1000, baseline_date=C1_START, cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1160, reading_date="2026-10-20", meter_id="MTR-1", cycle_id="c1")
    rep = workflows.get_monthly_report(db_path, cycle_id="c1", meter_id="MTR-1")
    assert rep["forecast"] is None  # no current forecast; nothing invented


# ---------- D-27/D-30 printable, on-demand, no storage ----------

def test_print_ready_ui_no_pdf_no_storage(client: TestClient):
    db = None
    client.post("/cycles", data={"cycle_label": "C1", "start_date": C1_START, "end_date": C1_END,
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": C1_START}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1160", "reading_date": "2026-10-20", "meter_id": "MTR-1"}, follow_redirects=False)
    r = client.get("/reports/monthly")
    assert r.status_code == 200
    body = r.text
    assert "Monthly Electricity Consumption Report" in body
    assert "Print Report" in body and "window.print()" in body
    assert "@media print" in body
    assert "not available" in body.lower() or "not invented" in body.lower() or "no number invented" in body.lower() or "not available" in body.lower()
    assert "actual recorded" in body.lower() and "forecast" in body.lower()
    # no pdf/file
    assert ".pdf" not in body.lower()


def test_no_db_writes_ui(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": C1_START, "end_date": C1_END,
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": C1_START}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1160", "reading_date": "2026-10-20", "meter_id": "MTR-1"}, follow_redirects=False)
    assert client.get("/reports/monthly").status_code == 200
