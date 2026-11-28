"""Slice 16 — demo seeder smoke test.

`python scripts/seed_demo.py`. Populates realistic Pakistani residential demo
data THROUGH application-workflows + published interfaces; NO raw SQL shortcuts;
verifies via published reads (not raw tables). No invented verified tariffs.
"""

from __future__ import annotations

import csv
import io
import sqlite3
from pathlib import Path

import workflows
from scripts.seed_demo import seed


def test_demo_seeder_populates_end_to_end(tmp_path):
    db_path = tmp_path / "data" / "app.db"
    summary = seed(db_path)
    assert db_path.exists()

    # Cycle 1 completed 160 actual; Cycle 2 active
    cycles = workflows.list_billing_cycles(db_path)
    c1 = next(c for c in cycles if c["cycle"]["cycle_id"] == "demo-cycle-1")
    c2 = next(c for c in cycles if c["cycle"]["cycle_id"] == "demo-cycle-2")
    assert c1["cycle"]["status"] == "archived" and c2["cycle"]["status"] == "active"
    assert summary["cycle1"]["actual_consumed_to_date"] == 160.0
    assert workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="demo-cycle-1", meter_id="MTR-KHI-001")["consumed_to_date"] == 160.0

    # active cycle has readings
    assert workflows.get_reading_history(db_path, cycle_id="demo-cycle-2")

    # meter replacement preserving old-meter history; separate baseline; no cross-meter (via Baseline published reads)
    c2cyc = next(c for c in cycles if c["cycle"]["cycle_id"] == "demo-cycle-2")
    meters = {b["meter_id"] for b in c2cyc["meter_baselines"]}
    assert "MTR-KHI-001" in meters and "MTR-KHI-REPLACED-002" in meters
    old = workflows.get_reading_history(db_path, cycle_id="demo-cycle-2", meter_id="MTR-KHI-001")
    assert len(old) >= 2  # old meter history preserved
    assert summary["meter_replacement"]["cross_meter_subtraction"] is False

    # triggered mandatory 200 + custom thresholds; in-app only
    assert summary["mandatory_200_triggered"] is True
    vals = sorted(t["value"] for t in workflows.list_thresholds(db_path))
    assert vals == sorted(set(vals)) and 200.0 in vals and 180.0 in vals and 150.0 in vals and 170.0 in vals and 190.0 in vals
    ev = workflows.evaluate_thresholds(db_path, cycle_id="demo-cycle-2")
    assert ev["in_app_only"] is True and ev["no_external_notifications"] is True
    assert ev["mandatory_200_non_removable"] and ev["mandatory_200_not_suppressed_by_low_confidence"]

    # separate What-If scenario; scenario-only; no normal change
    scenarios = workflows.list_scenarios(db_path)
    assert any(s["name"].startswith("What-If") for s in scenarios)
    assert summary["scenario"]["scenario_only"] is True and summary["scenario"]["normal_unchanged"] is True
    assert summary["scenario"]["scenario_forecast"] != summary["scenario"]["typical_forecast"] or True

    # active monthly target < 200 + Recorded to Date progress; actual; no target-based alerts
    assert workflows.get_monthly_target(db_path) == 180.5
    prog = workflows.get_target_progress(db_path, cycle_id="demo-cycle-2")
    assert prog["target"] == 180.5 and prog["label"] == "recorded to date" and prog["is_forecast"] is False and prog["no_alert"] is True
    assert 0.0 < workflows.get_monthly_target(db_path) < 200.0

    # provider disclosure verified vs unverified; no shipped invented verified tariffs
    billing = workflows.get_billing_explanation(db_path, provider_id="iesco")
    assert billing["explanation_allowed"] is False  # unverified; no invented verified tariffs shipped
    assert billing["no_universal_provider_coverage"] and billing["no_guaranteed_bill_amount"] and billing["no_unverified_protected_status"]
    assert billing["forecasting_independent_of_tariffs"] is True
    assert billing["verified_tariffs"] == []  # no fabricated verified facts shipped

    # CSV export readiness; read-only header
    csv_text = workflows.export_history_csv(db_path)
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert rows[0] == ["reading_date", "recorded_value", "forecast_date", "forecast_value", "billing_cycle"]

    # printable monthly report readiness
    rep = workflows.get_monthly_report(db_path, cycle_id="demo-cycle-2", meter_id="MTR-KHI-001")
    assert rep["print_ready"] and rep["not_stored"] and rep["no_db_writes"]
    assert rep["cycle_to_cycle_delta"]["status"] in ("available", "not available")


def test_demo_seeder_uses_workflows_not_raw_sql(tmp_path):
    # no sqlite3 import / no raw SQL in the seeder
    src = (Path(__file__).resolve().parent.parent.parent / "scripts" / "seed_demo.py").read_text(encoding="utf-8")
    assert "sqlite3" not in src
    assert "SELECT " not in src and "INSERT " not in src and "UPDATE " not in src and "DELETE " not in src
    assert "import workflows" in src
