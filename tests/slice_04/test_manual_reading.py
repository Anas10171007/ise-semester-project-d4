"""Slice 04 — Manual Meter-Reading Entry, Validation & Actual Consumption Derivation.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite -> tests.

Requirements: FR-01, FR-01.1(entry reading within slice scope; billing-date
cycle Slice 03), FR-05.1, FR-05.2, FR-11.1, FR-11.5, FR-06.3, FR-11.4;
BR-07(a), BR-21, CON-03, CON-04; D-19; EC-03, EC-06; OQ-03/OQ-14 per ADR-009.
One-way Reading->Baseline (ADR-002, D-09, ADR-004). No forecasting (Slice 07);
no lower-reading pending (Slice 06); no OCR; no scheduler; no invented values.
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
baseline = get_module_interface("baseline_management")

CYCLE_START = "2026-01-01"
CYCLE_END = "2026-01-31"


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


def _make_cycle(db_path, cycle_id="c1", meter="MTR-1", opening=1000,
                start=CYCLE_START, end=CYCLE_END, baseline_date=CYCLE_START):
    return workflows.create_billing_cycle(
        db_path, cycle_label="Cycle 1", start_date=start, end_date=end,
        meter_id=meter, opening_reading=opening, baseline_date=baseline_date, cycle_id=cycle_id,
    )


# ---------- module structure / ownership / one-way dependency ----------

def test_reading_management_published_interface_and_repository():
    assert reading.MODULE_NAME == "reading_management"
    assert reading.OWNED_TABLES == ("reading", "reading_attachment")
    for fn in ("initialize_schema", "submit_reading", "list_reading_history", "get_reading",
               "get_actual_cycle_to_date_consumption"):
        assert callable(getattr(reading, fn)), fn
    assert reading.DEPENDS_ON == ("baseline_management",)  # one-way Reading -> Baseline
    assert reading.VALUE_LABEL_ENTERED == "Entered Meter Reading"
    assert reading.UNAVAILABLE == "unavailable"
    assert reading.status()["wired_in_process"] is True


def test_reading_schema_has_no_forecast_or_crossmodule_fk(db_path):
    _make_cycle(db_path)
    conn = sqlite3.connect(str(db_path))
    try:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(reading)").fetchall()]
        assert {"reading_id", "cycle_id", "meter_id", "reading_value", "reading_date", "note", "reading_status"} <= set(cols)
        assert not any("forecast" in c or "consum" in c or "project" in c for c in cols)
        # no cross-module foreign key into Baseline tables
        fks = conn.execute("PRAGMA foreign_key_list(reading)").fetchall()
        assert fks == []  # ownership preserved; association by value only
    finally:
        conn.close()


# ---------- FR-01 / FR-11.1 manual reading accepted ----------

def test_submit_manual_reading(db_path):
    _make_cycle(db_path)
    r = workflows.submit_reading(db_path, reading_value=1085, reading_date="2026-01-15", note="monthly", meter_id="MTR-1")
    assert r["reading_value"] == 1085
    assert r["reading_date"] == "2026-01-15"
    assert r["note"] == "monthly"
    assert r["cycle_id"] == "c1" and r["meter_id"] == "MTR-1"
    assert r["reading_status"] == "accepted"
    assert r["value_label"] == "Entered Meter Reading"
    # optional note
    r2 = workflows.submit_reading(db_path, reading_value=1100, reading_date="2026-01-20")
    assert r2["note"] is None and r2["meter_id"] == "MTR-1"  # single baseline meter inferred


def test_reading_at_any_point_in_active_cycle(db_path):
    _make_cycle(db_path)
    # FR-11.1: any point in active cycle incl. boundaries
    assert workflows.submit_reading(db_path, reading_value=1000, reading_date=CYCLE_START, meter_id="MTR-1")["reading_status"] == "accepted"
    assert workflows.submit_reading(db_path, reading_value=1200, reading_date=CYCLE_END, meter_id="MTR-1")["reading_status"] == "accepted"


def test_reading_history_preserved_with_cycle_meter_ids(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    workflows.submit_reading(db_path, reading_value=1085, reading_date="2026-01-15", meter_id="MTR-1")
    hist = workflows.get_reading_history(db_path, cycle_id="c1")
    assert len(hist) == 1
    assert hist[0]["reading_value"] == 1085 and hist[0]["cycle_id"] == "c1" and hist[0]["meter_id"] == "MTR-1"
    assert hist[0]["value_label"] == "Entered Meter Reading"
    # baseline entry preserved separately (CON-03; BR-21); baseline 1000 + reading 1085
    conn = sqlite3.connect(str(db_path))
    try:
        assert conn.execute("SELECT opening_reading FROM baseline_meter").fetchone()[0] == 1000
        assert conn.execute("SELECT reading_value FROM reading").fetchone()[0] == 1085
    finally:
        conn.close()


# ---------- D-19 actual cycle-to-date consumption ----------

def test_actual_cycle_to_date_consumption_85(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    workflows.submit_reading(db_path, reading_value=1085, reading_date="2026-01-15", meter_id="MTR-1")
    out = workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")
    assert out["status"] == "available"
    assert out["consumed_to_date"] == 85.0
    assert out["actual_cycle_to_date_consumption"] == 85.0
    assert out["is_forecast"] is False and out["value_label"] == "actual recorded consumption"
    assert out["opening_reading"] == 1000 and out["latest_reading_value"] == 1085


def test_actual_uses_latest_reading_not_sum(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    workflows.submit_reading(db_path, reading_value=1050, reading_date="2026-01-10", meter_id="MTR-1")
    workflows.submit_reading(db_path, reading_value=1085, reading_date="2026-01-20", meter_id="MTR-1")
    out = workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")
    assert out["consumed_to_date"] == 85.0  # latest(1085) - opening(1000), not sum of deltas
    assert out["reading_count"] == 2


def test_actual_unavailable_no_invented_value(db_path):
    # no active cycle
    assert workflows.get_actual_cycle_to_date_consumption(db_path)["status"] == "unavailable"
    # cycle + baseline but no reading yet
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    out = workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")
    assert out["status"] == "unavailable" and out["consumed_to_date"] is None
    assert out["reason"]


def test_actual_unavailable_no_valid_opening_baseline(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    # unknown meter -> no valid opening baseline -> unavailable (not invented)
    out = workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="NOPE")
    assert out["status"] == "unavailable"
    assert out["consumed_to_date"] is None


def test_actual_not_derived_in_workflow_or_uses_forecast(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    workflows.submit_reading(db_path, reading_value=1085, reading_date="2026-01-15", meter_id="MTR-1")
    out = workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")
    # D-19 not derived from any forecast; reading has no forecast columns; actual only (Slice 07 adds a separate forecast table but D-19 doesn't read it)
    conn = sqlite3.connect(str(db_path))
    try:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(reading)").fetchall()]
        assert not any("forecast" in c for c in cols)
        reading_count_before = conn.execute("SELECT COUNT(*) FROM reading").fetchone()[0]
    finally:
        conn.close()
    assert out["is_forecast"] is False and reading_count_before >= 1


# ---------- BR-07(a) / BR-21 invalid rejection; nothing overwritten ----------

@pytest.mark.parametrize("value", ["abc", "", None, "-5", -5, -0.1, "nan", "inf"])
def test_reject_invalid_reading_value(db_path, value):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    with pytest.raises(ValueError):
        workflows.submit_reading(db_path, reading_value=value, reading_date="2026-01-15", meter_id="MTR-1")
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []  # nothing inserted


def test_reject_missing_reading_value(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    with pytest.raises(ValueError):
        workflows.submit_reading(db_path, reading_value=None, reading_date="2026-01-15", meter_id="MTR-1")
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []


@pytest.mark.parametrize("d", ["", None, "not-a-date", "2026-13-01", "2026-02-30", "2026-1-1", "15-01-2026"])
def test_reject_invalid_reading_date(db_path, d):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    with pytest.raises(ValueError):
        workflows.submit_reading(db_path, reading_value=1085, reading_date=d, meter_id="MTR-1")
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []


@pytest.mark.parametrize("d", ["2025-12-31", "2026-02-01", "2026-01-00", "2025-01-15"])
def test_reject_reading_date_outside_cycle(db_path, d):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    with pytest.raises(ValueError):
        workflows.submit_reading(db_path, reading_value=1085, reading_date=d, meter_id="MTR-1")
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []


def test_boundary_reading_dates_accepted(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    # [start_date, end_date] inclusive boundaries accepted (EP/BVA)
    assert workflows.submit_reading(db_path, reading_value=1001, reading_date=CYCLE_START, meter_id="MTR-1")["reading_date"] == CYCLE_START
    assert workflows.submit_reading(db_path, reading_value=1002, reading_date=CYCLE_END, meter_id="MTR-1")["reading_date"] == CYCLE_END


def test_reject_unknown_meter_and_no_active_cycle(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    with pytest.raises(ValueError):
        workflows.submit_reading(db_path, reading_value=1085, reading_date="2026-01-15", meter_id="UNKNOWN")
    # no active cycle at all
    with pytest.raises(ValueError):
        workflows.submit_reading(tmp := db_path.parent / "empty.db", reading_value=1, reading_date="2026-01-15", meter_id="MTR-1")
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []


def test_invalid_does_not_overwrite_prior_valid_and_preserves_history(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    good = workflows.submit_reading(db_path, reading_value=1085, reading_date="2026-01-15", meter_id="MTR-1", reading_id="keep")
    before = workflows.get_reading_history(db_path, cycle_id="c1")
    # a series of invalid submissions must not overwrite/alter accepted reading
    for bad in [("abc", "2026-01-16"), (-5, "2026-01-16"), (1200, "2026-02-15"), (1200, "not-a-date"), (None, "2026-01-16")]:
        with pytest.raises(ValueError):
            workflows.submit_reading(db_path, reading_value=bad[0], reading_date=bad[1], meter_id="MTR-1")
    after = workflows.get_reading_history(db_path, cycle_id="c1")
    assert after == before == [good]
    # actual consumption unchanged by invalid attempts
    assert workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")["consumed_to_date"] == 85.0


def test_invalid_does_not_update_forecast(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    workflows.submit_reading(db_path, reading_value=1085, reading_date="2026-01-15", meter_id="MTR-1")
    conn = sqlite3.connect(str(db_path))
    before = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    tables_before = sorted(r[0] for r in before)
    counts_before = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables_before if t.startswith("reading") or t.startswith("baseline")}
    conn.close()
    with pytest.raises(ValueError):
        workflows.submit_reading(db_path, reading_value="bad", reading_date="2026-01-16", meter_id="MTR-1")
    conn = sqlite3.connect(str(db_path))
    counts_after = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in counts_before}
    conn.close()
    assert counts_after == counts_before  # no reading inserted; nothing changed; no forecast table


def test_zero_reading_value_allowed(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    r = workflows.submit_reading(db_path, reading_value=0, reading_date="2026-01-15", meter_id="MTR-1")
    assert r["reading_value"] == 0


# ---------- strict vertical slice UI -> workflows -> published -> SQLite ----------

def test_reading_ui_flow(client: TestClient):
    # need active cycle first
    client.post("/cycles", data={"cycle_label": "Cycle 1", "start_date": "2026-01-01", "end_date": "2026-01-31",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01"}, follow_redirects=False)
    page = client.get("/readings")
    assert page.status_code == 200
    assert "Entered Meter Reading" in page.text or "Entered Meter Readings" in page.text
    assert "not a projection" in page.text.lower() or "not projections" in page.text.lower()
    assert 'name="reading_value"' in page.text and 'name="reading_date"' in page.text and 'name="meter_id"' in page.text
    # submit valid reading
    r = client.post("/readings", data={"reading_value": "1085", "reading_date": "2026-01-15", "meter_id": "MTR-1", "note": ""}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/readings"
    page = client.get("/readings").text
    assert "1085" in page and "MTR-1" in page
    # actual cycle-to-date shown, actual not forecast
    assert "85.0" in page
    assert "actual recorded consumption" in page.lower() and "not a forecast" in page.lower()


def test_reading_ui_invalid_rejected_400_and_prior_preserved(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": "2026-01-01", "end_date": "2026-01-31",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1085", "reading_date": "2026-01-15", "meter_id": "MTR-1"}, follow_redirects=False)
    before = client.get("/readings").text
    # invalid submissions -> 400, nothing persisted
    for bad in [{"reading_value": "abc", "reading_date": "2026-01-16", "meter_id": "MTR-1"},
                {"reading_value": "-5", "reading_date": "2026-01-16", "meter_id": "MTR-1"},
                {"reading_value": "", "reading_date": "2026-01-16", "meter_id": "MTR-1"},
                {"reading_value": "1200", "reading_date": "2026-02-15", "meter_id": "MTR-1"},
                {"reading_value": "1200", "reading_date": "2026-01-16", "meter_id": "UNKNOWN"}]:
        rr = client.post("/readings", data=bad, follow_redirects=False)
        assert rr.status_code == 400
    after = client.get("/readings").text
    assert "1085" in after  # prior valid reading untouched


def test_dashboard_still_works(client: TestClient):
    assert client.get("/").status_code == 200
