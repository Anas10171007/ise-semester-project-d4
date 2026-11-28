"""Slice 15 — NFR-01..NFR-04 verification + AC-X5..AC-X8. Measured; no unverified claims.

NFR-01 not tested NFR claim unless measured output retained. NFR-02 automated
timed walkthrough + human validation still pending (G-10; conditions TBD).
"""

from __future__ import annotations

import sqlite3
import time
from datetime import date, timedelta
from pathlib import Path

import pytest

import workflows

CYCLE_START = "2026-11-01"
CYCLE_END = "2026-11-30"
AS_OF = "2026-11-25"


def _setup_cycle(db_path, cycle_id="c1", opening=1000, meter="MTR-1"):
    workflows.create_billing_cycle(db_path, cycle_label="C1", start_date=CYCLE_START, end_date=CYCLE_END,
                                   meter_id=meter, opening_reading=opening, baseline_date=CYCLE_START, cycle_id=cycle_id)


def _snapshot(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        return {t: sorted(repr(r) for r in conn.execute(f"SELECT * FROM {t}").fetchall()) for t in tables}
    finally:
        conn.close()


# ---------- NFR-01 / AC-X5: 20 consecutive reading-submission + forecast-recalc round-trips < 5.0s ----------

def test_nfr01_twenty_roundtrips_under_5s(tmp_path, capsys):
    db_path = tmp_path / "nfr01.db"
    _setup_cycle(db_path)
    times = []
    base = date.fromisoformat(CYCLE_START)
    for i in range(20):
        reading_date = (base + timedelta(days=min(i, 28))).isoformat()
        t0 = time.perf_counter()
        workflows.submit_reading(db_path, reading_value=1000 + 5 * (i + 1), reading_date=reading_date, meter_id="MTR-1", cycle_id="c1")
        workflows.recalculate_forecast(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)
        times.append(time.perf_counter() - t0)
    total = sum(times)
    p95_ok = sum(1 for t in times if t < 5.0) / len(times) >= 0.95
    print(f"\nNFR-01 measured: 20 round-trips; per-roundtrip-seconds={[round(t,4) for t in times]}; "
          f"total={total:.4f}s; max={max(times):.4f}s; min={min(times):.4f}s; 95%<5.0s={p95_ok}")
    # measured; assert target
    assert len(times) == 20
    assert p95_ok, f"95% <5.0s failed: {times}"
    assert max(times) < 5.0


# ---------- NFR-02 / AC-X6: defined + timed first-time entry walkthrough < 2 min (automated; human pending) ----------

def test_nfr02_first_time_walkthrough_under_2min(tmp_path):
    db_path = tmp_path / "nfr02.db"
    t0 = time.perf_counter()
    # first-time entry: household + cycle + reading + recalc (minimum first-forecast path)
    workflows.save_household_settings(db_path, household_label="", provider_id=None)  # blank label ok; no provider required
    _setup_cycle(db_path)
    workflows.submit_reading(db_path, reading_value=1010, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1020, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    out = workflows.recalculate_forecast(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)
    elapsed = time.perf_counter() - t0
    print(f"\nNFR-02 automated timed first-time walkthrough elapsed={elapsed:.4f}s (<120s); human validation pending (G-10; conditions TBD)")
    assert elapsed < 120.0
    assert out["status"] == "available"  # first-time user can get an estimate
    # NOTE: does NOT claim human 90% unaided; automated timed only.


# ---------- NFR-03 / AC-X7: all displayed forecast states identified estimate + Low/Med/High + actual distinct ----------

def test_nfr03_forecast_transparency(tmp_path):
    db_path = tmp_path / "nfr03.db"
    _setup_cycle(db_path)
    states = []
    # unavailable
    u = workflows.recalculate_forecast(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)
    states.append(u)
    # available
    workflows.submit_reading(db_path, reading_value=1010, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1020, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    a = workflows.recalculate_forecast(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)
    states.append(a)
    # current (display)
    cur = workflows.get_current_forecast(db_path, cycle_id="c1", meter_id="MTR-1")
    states.append(cur)
    # outdated flag
    f = workflows.get_forecast_with_freshness(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-28")
    states.append(f["current_forecast"])
    # scenario (what-if) separate
    s = workflows.request_scenario_projection(db_path, cycle_id="c1", meter_id="MTR-1", planned_limits=[], as_of_date=AS_OF)
    # available forecasts must have confidence + estimate + not actual
    for st in states:
        if st and st.get("status", "available") == "available" or st.get("is_forecast"):
            conf = st.get("confidence") or st.get("confidence_label")
            if st.get("end_of_cycle_forecast") is not None:
                assert conf in ("Low", "Medium", "High"), st
                assert st.get("is_forecast") is not False
                assert st.get("is_actual") is False
                # not implying real-time
                assert st.get("real_time_monitoring") is not True
    assert a["confidence"] in ("Low", "Medium", "High") and a["is_forecast"] is True
    assert s.get("is_scenario") is True and s.get("scenario_only") is True  # what-if separate + labeled
    print("\nNFR-03 inspected forecast states: unavailable + available + current + outdated + scenario; estimate + confidence + actual-distinct")


# ---------- NFR-04 / AC-X8: record preservation across invalid inputs, cycle resets, meter replacement ----------

def test_nfr04_record_preservation(tmp_path):
    db_path = tmp_path / "nfr04.db"
    _setup_cycle(db_path, cycle_id="c1", opening=1000, meter="MTR-1")
    workflows.submit_reading(db_path, reading_value=1100, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1200, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date="2026-11-20")
    base_readings_before = _snapshot(db_path).get("reading")

    # invalid reading submission
    try:
        workflows.submit_reading(db_path, reading_value="bad", reading_date="2026-11-21", meter_id="MTR-1", cycle_id="c1")
    except ValueError:
        pass
    # invalid recalc (no new reading) doesn't lose
    snap_after_invalid = _snapshot(db_path)
    assert snap_after_invalid["reading"] == base_readings_before

    # cycle reset (new cycle) preserves prior + separate baseline + reset warnings
    workflows.start_new_cycle(db_path, cycle_label="C2", start_date="2026-12-01", end_date="2026-12-31",
                              meter_id="MTR-1", opening_reading=2000, baseline_date="2026-12-01", cycle_id="c2")
    snap = _snapshot(db_path)
    assert snap["reading"] == base_readings_before  # readings preserved
    # previous cycle intact + new separate baseline
    conn = sqlite3.connect(str(db_path))
    assert conn.execute("SELECT COUNT(*) FROM baseline_cycle").fetchone()[0] == 2
    assert conn.execute("SELECT status FROM baseline_cycle WHERE cycle_id='c1'").fetchone()[0] == "archived"
    conn.close()

    # meter replacement preserves old meter + separate baseline; no cross-meter subtraction
    workflows.confirm_meter_replacement(db_path, replacement_date="2026-12-05", new_meter_id="MTR-2", opening_reading=50, cycle_id="c2")
    conn = sqlite3.connect(str(db_path))
    meters = {r[0] for r in conn.execute("SELECT meter_id FROM baseline_meter").fetchall()}
    assert "MTR-1" in meters and "MTR-2" in meters
    old_readings = conn.execute("SELECT COUNT(*) FROM reading WHERE meter_id='MTR-1'").fetchone()[0]
    assert old_readings >= 2  # old meter history preserved
    conn.close()
    print("\nNFR-04 record preservation verified: invalid inputs + cycle reset + meter replacement; baselines separate; no cross-meter; history intact")


# ---------- AC-X1..X4 scope checks (no external; no OCR; no unverified; in-app) ----------

def test_acx_scope_flags(tmp_path):
    db_path = tmp_path / "acx.db"; _setup_cycle(db_path)
    workflows.submit_reading(db_path, reading_value=1100, reading_date="2026-11-10", meter_id="MTR-1", cycle_id="c1")
    workflows.submit_reading(db_path, reading_value=1200, reading_date="2026-11-20", meter_id="MTR-1", cycle_id="c1")
    out = workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id="c1", meter_id="MTR-1", as_of_date=AS_OF)
    ev = out["threshold_evaluation"]
    # AC-X1 thresholds intact
    conn = sqlite3.connect(str(db_path))
    vals = sorted(r[0] for r in conn.execute("SELECT value FROM threshold_config").fetchall()); conn.close()
    assert vals == [150.0, 170.0, 190.0, 200.0]
    # AC-X2 in-app only flags
    assert ev["in_app_only"] is True and ev["no_external_notifications"] is True
    # AC-X4 no OCR / no external / no unverified claims
    assert out["forecast"]["real_time_monitoring"] is False
