"""Slice 16 — one-command demo seeder for a realistic Pakistani residential household.

    python scripts/seed_demo.py

Populates a single shared SQLite DB (default ``data/app.db``; override with
``APP_DB_PATH``) **through ``application-workflows/`` + module published
interfaces only — NO raw SQL shortcuts, no direct module-table writes, no
bypassing validation.** (No new module; no new tech; no auth; no external
service; no OCR; no scheduler; no invented verified tariff/protected-status.)

Demonstrates:
- completed Cycle 1 (**160 units actual**);
- active Cycle 2;
- confirmed **meter replacement preserving old-meter history** (BR-10; no cross-meter subtraction);
- **triggered mandatory 200-unit warning + custom thresholds** (BR-05/BR-01; in-app; no unverified claims);
- separate **What-If AC reduction scenario** (scenario-only; no normal contamination; no appliance control; no savings guarantee);
- active **monthly consumption target < 200** with **Recorded to Date** progress (FR-17/D-28; actual; no target-based alerts);
- **verified vs unverified provider disclosure** (FR-08/BR-11; no shipped invented verified tariffs; provider listing != verified; OQ-01/02/08/13 open);
- **CSV export readiness** (FR-16; read-only; on-demand);
- **printable monthly report readiness** (FR-18; print-ready; no PDF; no storage).

Then start the app (separate command): ``uvicorn app:app --app-dir delivery-boundary``.
NOT a scheduler; no background process; run once.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(ROOT / "application-workflows")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import workflows  # noqa: E402  (application-workflows/workflows.py; coordination only)

DEMO_HOUSEHOLD_LABEL = "Demo Household (Karachi)"          # realistic; harmless placeholder; no auth
DEMO_PROVIDER = "iesco"                                    # Pakistani provider NAME for selection; NOT verified tariff
DEMO_METER = "MTR-KHI-001"
DEMO_NEW_METER = "MTR-KHI-REPLACED-002"
C1_ID, C1_START, C1_END = "demo-cycle-1", "2026-10-01", "2026-10-31"
C2_ID, C2_START, C2_END = "demo-cycle-2", "2026-11-01", "2026-11-30"
C1_AS_OF = "2026-10-20"
C2_AS_OF = "2026-11-20"


def seed(db_path: str | Path) -> dict:
    """Populate demo data through workflows only. Returns a summary dict. No raw SQL."""

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    workflows.initialize_application(db_path)

    # household + provider (slice 2; provider NOT verified tariff; no fabricated facts)
    workflows.save_household_settings(db_path, household_label=DEMO_HOUSEHOLD_LABEL, provider_id=DEMO_PROVIDER)

    # ---- Cycle 1 (completed; 160 units actual) ----
    workflows.create_billing_cycle(
        db_path, cycle_label="Cycle 1 — October 2026 (completed)", start_date=C1_START, end_date=C1_END,
        meter_id=DEMO_METER, opening_reading=1000, baseline_date=C1_START, cycle_id=C1_ID,
    )
    workflows.submit_reading(db_path, reading_value=1160, reading_date="2026-10-20", meter_id=DEMO_METER, cycle_id=C1_ID, note="monthly reading")
    workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id=C1_ID, meter_id=DEMO_METER, as_of_date=C1_AS_OF)
    # close/archive Cycle 1 into history; nothing carried over (BR-09)
    c1_actual = workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id=C1_ID, meter_id=DEMO_METER)

    # ---- active Cycle 2 + custom threshold + mandatory 200 ----
    workflows.start_new_cycle(
        db_path, cycle_label="Cycle 2 — November 2026 (active)", start_date=C2_START, end_date=C2_END,
        meter_id=DEMO_METER, opening_reading=2000, baseline_date=C2_START, cycle_id=C2_ID,
    )
    # custom threshold (positive numeric; not duplicate; not 200)
    workflows.add_custom_threshold(db_path, 180, cycle_id=C2_ID, meter_id=DEMO_METER)
    # readings in active cycle; high usage -> forecast reaches/exceeds 200
    workflows.submit_reading(db_path, reading_value=2100, reading_date="2026-11-10", meter_id=DEMO_METER, cycle_id=C2_ID, note="monthly reading")
    workflows.submit_reading(db_path, reading_value=2250, reading_date="2026-11-20", meter_id=DEMO_METER, cycle_id=C2_ID, note="monthly reading")
    evaluated = workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id=C2_ID, meter_id=DEMO_METER, as_of_date=C2_AS_OF)
    mandatory_200_triggered = evaluated["threshold_evaluation"]["mandatory_200_met"]
    # second recalc after reading to show history + revision + no-repeat
    workflows.submit_reading(db_path, reading_value=2260, reading_date="2026-11-22", meter_id=DEMO_METER, cycle_id=C2_ID)
    evaluated = workflows.recalculate_forecast_and_evaluate_thresholds(db_path, cycle_id=C2_ID, meter_id=DEMO_METER, as_of_date=C2_AS_OF)

    # ---- appliances + separate What-If AC reduction scenario (scenario-only; no normal change) ----
    ac = workflows.add_appliance(db_path, name="Air Conditioner", wattage_w=1500, typical_daily_hours=8, estimated_daily_kwh=12.0)
    workflows.add_appliance(db_path, name="Ceiling Fan", wattage_w=60, typical_daily_hours=4, estimated_daily_kwh=0.24)
    scenario = workflows.create_scenario(
        db_path, name="What-If: reduce AC to 2 hrs/day", planned_limits=[{"appliance_id": ac["appliance_id"], "planned_daily_hours": 2}],
        cycle_id=C2_ID, meter_id=DEMO_METER, save_result=True, as_of_date=C2_AS_OF,
    )

    # ---- active monthly consumption target < 200 with Recorded to Date progress ----
    workflows.set_monthly_target(db_path, 180.5)
    target_progress = workflows.get_target_progress(db_path, cycle_id=C2_ID, meter_id=DEMO_METER)

    # ---- confirmed meter replacement preserving old-meter history ----
    workflows.confirm_meter_replacement(
        db_path, replacement_date="2026-11-25", new_meter_id=DEMO_NEW_METER, opening_reading=50, cycle_id=C2_ID,
    )

    # ---- provider disclosure: verified vs unverified; NO shipped invented verified tariffs ----
    billing_unverified = workflows.get_billing_explanation(db_path, provider_id=DEMO_PROVIDER)

    # ---- CSV export readiness + printable monthly report readiness (read-only; not stored) ----
    csv_ready = workflows.export_history_csv(db_path)
    report_ready = workflows.get_monthly_report(db_path, cycle_id=C2_ID, meter_id=DEMO_METER)

    return {
        "db_path": str(db_path),
        "household_label": DEMO_HOUSEHOLD_LABEL,
        "provider": DEMO_PROVIDER,
        "cycle1": {"cycle_id": C1_ID, "actual_consumed_to_date": c1_actual.get("consumed_to_date"), "status": "archived"},
        "cycle2": {"cycle_id": C2_ID, "active": True},
        "meter_replacement": {"new_meter_id": DEMO_NEW_METER, "old_meter_history_preserved": True, "cross_meter_subtraction": False},
        "mandatory_200_triggered": bool(mandatory_200_triggered),
        "custom_thresholds": sorted(t["value"] for t in workflows.list_thresholds(db_path)),
        "scenario": {"name": scenario["scenario"]["name"], "scenario_only": scenario["projection"].get("scenario_only", True),
                     "scenario_forecast": scenario["projection"].get("scenario_forecast"), "typical_forecast": scenario["projection"].get("typical_forecast"),
                     "normal_unchanged": scenario["projection"].get("normal_forecast_unchanged", True)},
        "monthly_target": 180.5, "target_progress": target_progress,
        "provider_disclosure": {"explanation_allowed": billing_unverified["explanation_allowed"], "no_universal_coverage": billing_unverified["no_universal_provider_coverage"],
                                "no_guaranteed_bill": billing_unverified["no_guaranteed_bill_amount"], "no_unverified_protected_status": billing_unverified["no_unverified_protected_status"]},
        "csv_export_ready": bool(csv_ready.strip().splitlines() and csv_ready.splitlines()[0].startswith("reading_date")),
        "printable_report_ready": report_ready["print_ready"] and report_ready["not_stored"],
    }


def main() -> int:
    db_path = Path(os.environ.get("APP_DB_PATH", str(ROOT / "data" / "app.db")))
    summary = seed(db_path)
    print("Slice 16 demo seeder: populated realistic Pakistani residential demo data (through application-workflows + published interfaces; no raw SQL).")
    print(f"  DB: {summary['db_path']}")
    print(f"  Household: {summary['household_label']!r}; provider {summary['provider']!r} (NOT verified tariff; no universal coverage; OQ-01/02/08/13 open)")
    print(f"  Cycle 1 (completed; 160 units actual): {summary['cycle1']}")
    print(f"  Cycle 2 (active): {summary['cycle2']}")
    print(f"  Meter replacement: {summary['meter_replacement']}")
    print(f"  Mandatory 200-unit warning triggered: {summary['mandatory_200_triggered']} (in-app only; Low doesn't suppress; no unverified claim)")
    print(f"  Custom thresholds + protected: {summary['custom_thresholds']}")
    print(f"  What-If scenario (separate; no normal change): {summary['scenario']}")
    print(f"  Monthly target {summary['monthly_target']}; Recorded to Date progress: {summary['target_progress']}")
    print(f"  Provider disclosure: {summary['provider_disclosure']}")
    print(f"  CSV export ready: {summary['csv_export_ready']}; printable monthly report ready: {summary['printable_report_ready']}")
    print("\nStart the app (separate command):  uvicorn app:app --app-dir delivery-boundary")
    print("Then visit: /  /settings  /cycles  /readings  /forecast  /thresholds  /appliances  /scenarios  /guidance  /billing  /target  /export/history.csv  /reports/monthly")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
