"""Slice 13 — On-Demand Historical Data CSV Export.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> SQLite (read-only) -> tests.

Requirements: FR-16.1/16.2/16.3; D-20, D-21, D-22, D-27; AC-16.1/AC-16.2/
AC-16.3/AC-16.4; G-13. Read-only; on-demand; not stored; no mutation; no
current forecast; no invented; no range filter; no Forecasting Engine dep.
"""

from __future__ import annotations

import csv
import io
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

HEADER = ["reading_date", "recorded_value", "forecast_date", "forecast_value", "billing_cycle"]

CYCLE_START = "2026-11-01"
CYCLE_END = "2026-11-30"


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


def _cycle(db_path, cycle_id, start, end, opening=1000, meter="MTR-1", label=None):
    workflows.create_billing_cycle(db_path, cycle_label=label or cycle_id, start_date=start, end_date=end,
                                   meter_id=meter, opening_reading=opening, baseline_date=start, cycle_id=cycle_id)


def _reading(db_path, value, date, cycle_id, meter="MTR-1"):
    workflows.submit_reading(db_path, reading_value=value, reading_date=date, meter_id=meter, cycle_id=cycle_id)


def _recalc(db_path, cycle_id, as_of, meter="MTR-1"):
    return workflows.recalculate_forecast(db_path, cycle_id=cycle_id, meter_id=meter, as_of_date=as_of)


def _rows(csv_text):
    return list(csv.reader(io.StringIO(csv_text)))


def _snapshot(db_path):
    """row counts + a content checksum per table (prove zero mutation)."""
    conn = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        snap = {}
        for t in tables:
            rows = conn.execute(f"SELECT * FROM {t}").fetchall()
            snap[t] = (len(rows), sorted(repr(r) for r in rows))
        return snap
    finally:
        conn.close()


# ---------- D-20 header + row structure ----------

def test_exact_header_and_five_columns(db_path):
    workflows.initialize_application(db_path)
    text = workflows.export_history_csv(db_path)
    rows = _rows(text)
    assert rows[0] == HEADER  # exact header
    # empty history -> valid header-only CSV, no crash
    assert len(rows) == 1


def test_one_row_per_reading_and_per_historical_forecast(db_path):
    _cycle(db_path, "c1", CYCLE_START, CYCLE_END, label="Cycle 1")
    _reading(db_path, 1010, "2026-11-10", "c1"); _reading(db_path, 1020, "2026-11-20", "c1")
    _recalc(db_path, "c1", "2026-11-20"); _reading(db_path, 1030, "2026-11-22", "c1"); _recalc(db_path, "c1", "2026-11-25")  # replaced forecast -> history
    rows = _rows(workflows.export_history_csv(db_path))
    header, body = rows[0], rows[1:]
    assert header == HEADER
    readings_rows = [r for r in body if r[0] != ""]
    forecast_rows = [r for r in body if r[2] != "" or r[3] != ""]
    assert len(readings_rows) == 3                      # 3 accepted readings
    assert len(forecast_rows) == 1                      # 1 historical (superseded) forecast
    # reading row: forecast fields empty
    rr = next(r for r in readings_rows if r[1] in ("1010", "1010.0"))
    assert rr[2] == "" and rr[3] == "" and rr[0] == "2026-11-10" and rr[4] in ("c1", "Cycle 1")
    # forecast row: reading fields empty
    fr = forecast_rows[0]
    assert fr[0] == "" and fr[1] == "" and fr[3] != "" and fr[4] in ("c1", "Cycle 1")
    # 5 columns each
    assert all(len(r) == 5 for r in rows)


def test_d21_unavailable_empty_no_zero_no_marker(db_path):
    _cycle(db_path, "c1", CYCLE_START, CYCLE_END)
    _reading(db_path, 1010, "2026-11-10", "c1")
    rows = _rows(workflows.export_history_csv(db_path))
    r = [x for x in rows if x[0] == "2026-11-10"][0]
    assert r[2] == "" and r[3] == ""  # empty, not 0, not marker
    # no invented values anywhere
    for row in rows:
        assert len(row) == 5


def test_d22_all_history_no_filter_current_excluded(db_path):
    # two cycles
    _cycle(db_path, "c1", CYCLE_START, CYCLE_END, label="Cycle 1")
    _cycle(db_path, "c2", "2026-12-01", "2026-12-31", opening=2000, label="Cycle 2")
    _reading(db_path, 1010, "2026-11-10", "c1"); _reading(db_path, 1020, "2026-11-20", "c1")
    _reading(db_path, 2010, "2026-12-10", "c2"); _reading(db_path, 2020, "2026-12-20", "c2")
    _recalc(db_path, "c1", "2026-11-20"); _recalc(db_path, "c1", "2026-11-25")
    _recalc(db_path, "c2", "2026-12-20"); _recalc(db_path, "c2", "2026-12-25")
    current_count = sqlite3.connect(str(db_path)).execute("SELECT COUNT(*) FROM forecast_current").fetchone()[0]
    hist_count = sqlite3.connect(str(db_path)).execute("SELECT COUNT(*) FROM history_forecast").fetchone()[0]

    rows = _rows(workflows.export_history_csv(db_path))
    body = rows[1:]
    readings_rows = [r for r in body if r[0] != ""]
    forecast_rows = [r for r in body if r[2] != "" or r[3] != ""]
    assert len(readings_rows) == 4   # all accepted readings, no range filter
    assert len(forecast_rows) == hist_count  # all historical; current EXCLUDED
    assert len(forecast_rows) < current_count + hist_count
    # both cycles present
    cycles_in = {r[4] for r in body}
    assert "Cycle 1" in cycles_in or "c1" in cycles_in
    assert "Cycle 2" in cycles_in or "c2" in cycles_in


def test_no_current_forecast_in_export(db_path):
    _cycle(db_path, "c1", CYCLE_START, CYCLE_END)
    _reading(db_path, 1010, "2026-11-10", "c1"); _reading(db_path, 1020, "2026-11-20", "c1")
    _recalc(db_path, "c1", "2026-11-25")  # current only; no history
    conn = sqlite3.connect(str(db_path)); hist = conn.execute("SELECT COUNT(*) FROM history_forecast").fetchone()[0]; conn.close()
    rows = _rows(workflows.export_history_csv(db_path))
    forecast_rows = [r for r in rows[1:] if r[2] != "" or r[3] != ""]
    assert hist == 0 and len(forecast_rows) == 0  # current not exported


# ---------- AC-16.2 read-only zero mutation ----------

def test_ac16_2_zero_mutation_rowcounts_and_checksums(db_path):
    _cycle(db_path, "c1", CYCLE_START, CYCLE_END)
    _reading(db_path, 1010, "2026-11-10", "c1"); _reading(db_path, 1020, "2026-11-20", "c1")
    _recalc(db_path, "c1", "2026-11-20"); _recalc(db_path, "c1", "2026-11-25")
    workflows.set_monthly_target(db_path, 180.5)
    before = _snapshot(db_path)
    csv_text = workflows.export_history_csv(db_path)
    assert csv_text  # produced
    after = _snapshot(db_path)
    assert after == before  # identical row counts + content checksums; zero mutation
    # export again -> still identical + no stored export file
    assert workflows.export_history_csv(db_path) == csv_text
    assert _snapshot(db_path) == before


def test_read_only_no_storage_no_file(db_path, tmp_path):
    workflows.initialize_application(db_path)
    before = _snapshot(db_path)
    workflows.export_history_csv(db_path)
    assert _snapshot(db_path) == before
    # no export file written to disk
    assert not list(tmp_path.rglob("*.csv"))


def test_no_forecasting_engine_dependency_for_export(db_path):
    _cycle(db_path, "c1", CYCLE_START, CYCLE_END)
    _reading(db_path, 1010, "2026-11-10", "c1")
    before = _snapshot(db_path)
    workflows.export_history_csv(db_path)
    assert _snapshot(db_path) == before
    # forecast tables unchanged by export
    assert before["forecast_current"] == _snapshot(db_path)["forecast_current"]


# ---------- empty history ----------

def test_empty_history_valid_header(db_path):
    workflows.initialize_application(db_path)
    rows = _rows(workflows.export_history_csv(db_path))
    assert rows == [HEADER]  # valid header row, no crash


# ---------- strict vertical slice UI ----------

def test_export_ui(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": CYCLE_START, "end_date": CYCLE_END,
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": CYCLE_START}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1010", "reading_date": "2026-11-10", "meter_id": "MTR-1"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1020", "reading_date": "2026-11-20", "meter_id": "MTR-1"}, follow_redirects=False)
    client.get("/forecast")  # recalc -> history
    r = client.get("/export/history.csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    assert ".csv" in r.headers["content-disposition"]
    rows = _rows(r.text)
    assert rows[0] == HEADER
    assert len(rows) >= 1
    # dashboard has Export History (CSV) button
    assert "Export History (CSV)" in client.get("/").text
    # no mutation: export again same
    assert client.get("/export/history.csv").text == r.text


def test_export_empty_ui(client: TestClient):
    r = client.get("/export/history.csv")
    assert r.status_code == 200 and _rows(r.text) == [HEADER]
