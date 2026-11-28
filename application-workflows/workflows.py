"""Application Workflows — Slice 01 scaffold.

Cross-module coordination ONLY through published interfaces (ADR-004, ADR-006).
This file contains no domain business rules and owns no domain data.

Slice 01 scope:
- initialize the shared SQLite database (infrastructure schema) and invoke each
  domain module's published ``initialize_schema`` hook in-process;
- assemble root-dashboard view state by calling each module's published
  ``status()``.

SQLite infrastructure tables created here are NOT module-owned domain data:
- ``app_schema_migrations`` — applied schema version ledger;
- ``app_module_registry``  — which modules are wired in-process (no domain data).

Domain modules own their data in module-prefixed tables created via their own
published ``initialize_schema`` hooks (none own tables yet in Slice 01;
Guidance Management persistence is not decided — architecture.md §7).
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # allow running with only application-workflows on path
    sys.path.insert(0, str(ROOT))

from modules import MODULE_NAMES, get_module_interface  # noqa: E402

SCHEMA_VERSION = 1
SCHEMA_DESCRIPTION = "Slice 01 scaffold: shared DB + module registry infrastructure"

APP_TABLE_SCHEMA_MIGRATIONS = "app_schema_migrations"
APP_TABLE_MODULE_REGISTRY = "app_module_registry"

_INFRA_SCHEMA_STATEMENTS = (
    f"""
    CREATE TABLE IF NOT EXISTS {APP_TABLE_SCHEMA_MIGRATIONS} (
        version     INTEGER PRIMARY KEY,
        applied_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
        description TEXT NOT NULL
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS {APP_TABLE_MODULE_REGISTRY} (
        module_name        TEXT PRIMARY KEY,
        display_name       TEXT NOT NULL,
        responsibility     TEXT NOT NULL,
        published_interface TEXT NOT NULL,
        wired_in_process   INTEGER NOT NULL CHECK (wired_in_process IN (0, 1)),
        registered_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
    )
    """,
)

SUPPORTING_AREAS_NOT_MODULES = ("application-workflows", "delivery-boundary")


def initialize_application(db_path: str | Path) -> dict:
    """Create/upgrade the shared SQLite schema. Idempotent.

    Returns a dict describing the database state. No domain records are created.
    """

    db_path = Path(db_path)
    if db_path.parent and str(db_path.parent) not in ("", "."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(db_path))
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:  # single transaction: all-or-nothing
            # Let each domain module create its own owned tables (no-op stubs in Slice 01).
            for module_name in MODULE_NAMES:
                interface = get_module_interface(module_name)
                interface.initialize_schema(connection)

            for statement in _INFRA_SCHEMA_STATEMENTS:
                connection.execute(statement)

            connection.execute(
                f"INSERT OR IGNORE INTO {APP_TABLE_SCHEMA_MIGRATIONS} (version, description) VALUES (?, ?)",
                (SCHEMA_VERSION, SCHEMA_DESCRIPTION),
            )

            for module_name in MODULE_NAMES:
                interface = get_module_interface(module_name)
                info = interface.status()
                connection.execute(
                    f"""
                    INSERT OR IGNORE INTO {APP_TABLE_MODULE_REGISTRY}
                        (module_name, display_name, responsibility, published_interface, wired_in_process)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        info["module"],
                        info["display_name"],
                        getattr(interface, "RESPONSIBILITY", ""),
                        info["published_interface"],
                        1 if info["wired_in_process"] else 0,
                    ),
                )

        tables = _list_tables(connection)
    finally:
        connection.close()

    return {"db_path": str(db_path), "schema_version": SCHEMA_VERSION, "tables": tables}


def _list_tables(connection: sqlite3.Connection) -> list[str]:
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return [row[0] for row in rows]


def get_root_dashboard_state(db_path: str | Path) -> dict:
    """Assemble root-dashboard view state (view composition data only).

    Calls every domain module's published interface in-process. Contains no
    domain business rules.
    """

    db_info = initialize_application(db_path)

    modules_view = []
    for module_name in MODULE_NAMES:
        interface = get_module_interface(module_name)
        info = interface.status()
        modules_view.append(
            {
                "module": info["module"],
                "display_name": info["display_name"],
                "wired_in_process": info["wired_in_process"],
                "published_interface": info["published_interface"],
                "owned_tables": info.get("owned_tables", []),
            }
        )

    return {
        "title": "Household Electricity Consumption Forecasting Application",
        "slice": "Slice 12 — + household-owned monthly target + actual progress; no new module",
        "architecture": "Modular Monolith (ADR-001); 10 domain modules; in-process published interfaces (ADR-004)",
        "module_count": len(modules_view),
        "modules": modules_view,
        "supporting_areas_not_modules": list(SUPPORTING_AREAS_NOT_MODULES),
        "database": db_info,
        "schema_version": SCHEMA_VERSION,
        "notices": [
            "No readings, forecasts, thresholds, scenarios, verified tariffs or guidance are produced in this slice.",
            "Meter readings are manual; no real-time monitoring; forecasts will always be labeled estimates with a Low/Medium/High confidence label.",
            "Warnings are in-app only; no SMS/email/push. No OCR, no appliance control, no unverified tariff/protected-status claims.",
            "No authentication or access control (deferred); PRD open questions OQ-01–OQ-24 / G-01–G-12 remain open; not human/team-validated.",
        ],
    }


# ---------------------------------------------------------------------------
# Slice 02 — Household Profile Setup, Reuse Across Cycles & Provider Management
# (FR-07.1, FR-07.2, FR-07.3; EC-44, EC-45)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# No domain business rules here: household label persistence is owned by
# Household Management; provider selection + verification clearing (EC-45) is
# owned by Billing Information. No domain data owned here. No direct DB queries
# on module-owned tables. Provider optional; blank household label allowed;
# readings + billing dates are NEVER carried over (FR-07.3).
# ---------------------------------------------------------------------------

def _connect(db_path: str | Path) -> sqlite3.Connection:
    """Open the shared SQLite DB for transaction scope. Not a domain query."""

    connection = sqlite3.connect(str(db_path))
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _household_module():
    return get_module_interface("household_management")


def _billing_module():
    return get_module_interface("billing_information")


def get_household_settings(db_path: str | Path) -> dict:
    """Assemble Household & Provider Settings view state via published interfaces."""

    db_path = Path(db_path)
    initialize_application(db_path)
    household = _household_module()
    billing = _billing_module()
    connection = _connect(db_path)
    try:
        profile = household.get_profile(connection)
        selected_provider = billing.get_selected_provider(connection)
        verification = billing.get_provider_verification(connection)
        catalog = billing.list_provider_catalog(connection)
    finally:
        connection.close()

    return {
        "household_label": profile["household_label"],
        "household_id": profile["household_id"],
        "selected_provider": selected_provider,
        "selected_provider_id": (selected_provider or {}).get("provider_id"),
        "provider_catalog": catalog,
        "tariff_verification": verification,
        "notices": [
            "Household label is optional; a blank label never blocks saving or forecasting.",
            "Provider is optional; it is not required for forecasting.",
            "Provider name in the list is NOT a claim of verified tariff or eligibility coverage; no verified tariffs are added here (BR-11, OQ-01/OQ-02/OQ-13).",
            "Changing the provider clears any prior provider-specific tariff verification status (EC-45); old-provider rules are never applied to a new provider.",
            "Meter readings and billing dates are never carried over across cycles (FR-07.3).",
            "No authentication or multi-user/multi-household; in-app only; no unverified billing claims.",
        ],
    }


def save_household_settings(
    db_path: str | Path,
    household_label: str | None,
    provider_id: str | None,
) -> dict:
    """Persist household label + selected provider in ONE transaction.

    Coordinates two owners; domain rules stay in modules. Unknown provider_id
    raises ValueError and rolls back (no partial save; prior state kept).
    """

    db_path = Path(db_path)
    initialize_application(db_path)
    household = _household_module()
    billing = _billing_module()
    connection = _connect(db_path)
    try:
        with connection:
            household.set_household_label(connection, household_label)
            billing.set_selected_provider(connection, provider_id)
    finally:
        connection.close()
    return get_household_settings(db_path)


def update_household_label(db_path: str | Path, household_label: str | None) -> dict:
    """Edit persisted common household label (EC-44); provider untouched."""

    db_path = Path(db_path)
    initialize_application(db_path)
    household = _household_module()
    connection = _connect(db_path)
    try:
        with connection:
            household.set_household_label(connection, household_label)
    finally:
        connection.close()
    return get_household_settings(db_path)


def update_selected_provider(db_path: str | Path, provider_id: str | None) -> dict:
    """Edit/clear selected provider (EC-44); EC-45 verification clearing owned by Billing Information."""

    db_path = Path(db_path)
    initialize_application(db_path)
    billing = _billing_module()
    connection = _connect(db_path)
    try:
        with connection:
            billing.set_selected_provider(connection, provider_id)
    finally:
        connection.close()
    return get_household_settings(db_path)


def get_new_cycle_prefill(db_path: str | Path) -> dict:
    """FR-07.2 + FR-07.3: pre-populate saved COMMON details for a new cycle.

    Returns only reusable saved household label + provider. Meter readings and
    billing dates are NEVER carried over across cycles; caller must
    enter fresh reading + billing dates. No reading data is read here.
    """

    settings = get_household_settings(db_path)
    selected = settings["selected_provider"]
    return {
        # reusable common details (FR-07.1/07.2, EC-44)
        "household_label": settings["household_label"],
        "provider_id": settings["selected_provider_id"],
        "provider_name": (selected or {}).get("provider_name"),
        # FR-07.3 — never carried over; explicit None for clarity
        "meter_reading": None,
        "reading_value": None,
        "reading_date": None,
        "billing_start_date": None,
        "billing_end_date": None,
        "start_date": None,
        "end_date": None,
        "opening_reading": None,
        "readings_carried_over": False,
        "billing_dates_carried_over": False,
        "note": (
            "Saved household + provider details are pre-populated (FR-07.2); "
            "meter readings and billing dates are NOT carried over — enter fresh "
            "reading + billing dates for the new cycle (FR-07.3)."
        ),
    }


# ---------------------------------------------------------------------------
# Slice 03 — Billing-Cycle & Meter Baseline Configuration and New-Cycle Reset
# (FR-01.1, FR-06.1, FR-06.3, FR-06.4, BR-09, BR-18, EC-02, EC-12, EC-36)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# No domain business rules here. Baseline Management owns cycle + meter-baseline
# data + validation + elapsed/remaining days; Threshold Management owns
# cycle-specific warning-state reset (BR-18). Reading Management NOT used
# (no readings in Slice 03; nothing reading-related carried over; no reverse
# dependency). Fresh cycle + warning reset are ONE atomic SQLite transaction
# (all-or-nothing; BR-09; nothing partial persisted). No consumption carried.
# ---------------------------------------------------------------------------

def _baseline_module():
    return get_module_interface("baseline_management")


def _threshold_module():
    return get_module_interface("threshold_management")


def create_billing_cycle(
    db_path: str | Path,
    *,
    cycle_label: str | None,
    start_date,
    end_date,
    meter_id,
    opening_reading,
    baseline_date,
    cycle_id: str | None = None,
    archive_previous: bool = False,
) -> dict:
    """Create a billing cycle + fresh meter baseline; reset cycle warnings (BR-09/BR-18); one transaction.

    For starting a NEW cycle while preserving prior history, use
    `start_new_cycle`. Set `archive_previous=True` to archive currently active
    cycles first. Validation is owned by Baseline Management; invalid input
    raises ValueError and NOTHING is persisted (atomic rollback).
    """

    db_path = Path(db_path)
    initialize_application(db_path)
    baseline = _baseline_module()
    threshold = _threshold_module()
    connection = _connect(db_path)
    try:
        with connection:
            archived = []
            if archive_previous:
                for active in baseline.list_active_cycles(connection):
                    baseline.archive_cycle(connection, active["cycle_id"])
                    archived.append(active["cycle_id"])
            cycle = baseline.create_cycle(
                connection,
                cycle_label=cycle_label,
                start_date=start_date,
                end_date=end_date,
                meter_id=meter_id,
                opening_reading=opening_reading,
                baseline_date=baseline_date,
                cycle_id=cycle_id,
            )
            new_cycle_id = cycle["cycle_id"]
            threshold.reset_cycle_warnings(connection, new_cycle_id)  # BR-18
            warning = threshold.are_all_armed(connection, new_cycle_id)
            meter_baselines = baseline.list_meter_baselines(connection, new_cycle_id)
    finally:
        connection.close()

    return {
        "cycle": cycle,
        "cycle_id": new_cycle_id,
        "archived_previous_cycle_ids": archived,
        "fresh_baseline": True,
        "carried_over_consumption": 0,  # BR-09/FR-06.1: nothing carried forward
        "meter_baselines": meter_baselines,
        "warning_states_reset_to_armed": bool(warning),
        "previous_cycle_total_carried_forward": False,
    }


def start_new_cycle(
    db_path: str | Path,
    *,
    cycle_label: str | None,
    start_date,
    end_date,
    meter_id,
    opening_reading,
    baseline_date,
    cycle_id: str | None = None,
) -> dict:
    """BR-09 + BR-18 + FR-06.1 + EC-12 + EC-39: archive previous active cycle(s),

    create a fresh baseline for the new cycle WITHOUT carrying forward previous
    consumption, and reset cycle-specific warning states to `armed` while
    preserving configured threshold values — all in ONE atomic transaction.
    Previous cycle history remains intact (BR-21).
    """

    result = create_billing_cycle(
        db_path,
        cycle_label=cycle_label,
        start_date=start_date,
        end_date=end_date,
        meter_id=meter_id,
        opening_reading=opening_reading,
        baseline_date=baseline_date,
        cycle_id=cycle_id,
        archive_previous=True,
    )
    result["new_cycle_reset"] = True
    return result


def get_active_billing_cycle(db_path: str | Path) -> dict | None:
    db_path = Path(db_path)
    initialize_application(db_path)
    baseline = _baseline_module()
    connection = _connect(db_path)
    try:
        cycle = baseline.get_active_cycle(connection)
        if cycle is None:
            return None
        return {
            "cycle": cycle,
            "meter_baselines": baseline.list_meter_baselines(connection, cycle["cycle_id"]),
            "timing": baseline.compute_cycle_timing(connection, cycle["cycle_id"]),
        }
    finally:
        connection.close()


def list_billing_cycles(db_path: str | Path) -> list[dict]:
    db_path = Path(db_path)
    initialize_application(db_path)
    baseline = _baseline_module()
    connection = _connect(db_path)
    try:
        out = []
        for cycle in baseline.list_cycles(connection):
            out.append({
                "cycle": cycle,
                "meter_baselines": baseline.list_meter_baselines(connection, cycle["cycle_id"]),
            })
        return out
    finally:
        connection.close()


def get_cycle_timing(db_path: str | Path, cycle_id: str, as_of_date=None) -> dict:
    db_path = Path(db_path)
    initialize_application(db_path)
    baseline = _baseline_module()
    connection = _connect(db_path)
    try:
        return baseline.compute_cycle_timing(connection, cycle_id, as_of_date=as_of_date)
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# Slice 04 — Manual Meter-Reading Entry, Validation & Actual Consumption (D-19)
# (FR-01, FR-05.1, FR-05.2, FR-11.1, FR-11.5, FR-06.3, BR-07(a), BR-21, D-19,
#  CON-03, CON-04, EC-03, EC-06; OQ-03/OQ-14 per ADR-009)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# NO domain business rules here. Reading Management owns reading validation +
# accepted readings + actual consumption (D-19) + one-way Reading->Baseline;
# NOTHING reading-related derived in this layer or in Delivery Boundary;
# no forecast values; no reverse Baseline->Reading; no new module.
# ---------------------------------------------------------------------------

def _reading_module():
    return get_module_interface("reading_management")


def submit_reading(
    db_path: str | Path,
    *,
    reading_value,
    reading_date,
    meter_id: str | None = None,
    note: str | None = None,
    cycle_id: str | None = None,
    reading_id: str | None = None,
) -> dict:
    """Coordinate manual reading submission; validation + acceptance owned by Reading Management.

    BR-07(a)/BR-21: invalid reading rejected; nothing persisted; prior valid
    readings untouched; no forecast update. ONE atomic insert. No domain rule.
    """

    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    connection = _connect(db_path)
    try:
        with connection:
            result = reading.submit_reading(
                connection,
                reading_value=reading_value,
                reading_date=reading_date,
                meter_id=meter_id,
                note=note,
                cycle_id=cycle_id,
                reading_id=reading_id,
            )
    finally:
        connection.close()
    return result


# ---------------------------------------------------------------------------
# Slice 06 — Lower-Reading Flagging & Confirmed Meter Replacement Flow
# (FR-05.3, FR-06.2, BR-07(b), BR-10, EC-37, EC-48, G-11; OQ-15 per ADR-009)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# Reading Management owns lower-reading interception + pending_confirmation;
# Baseline Management CREATES the separate meter baseline (BR-10); nothing
# auto-chosen; no reverse Baseline->Reading; old meter readings + baselines
# preserved; NO cross-meter subtraction; no forecast update; no rules here.
# ---------------------------------------------------------------------------

def get_pending_readings(db_path: str | Path, *, cycle_id: str | None = None, meter_id: str | None = None) -> list[dict]:
    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    connection = _connect(db_path)
    try:
        return reading.get_pending_readings(connection, cycle_id=cycle_id, meter_id=meter_id)
    finally:
        connection.close()


def get_pending_reading(db_path: str | Path, reading_id: str) -> dict | None:
    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    connection = _connect(db_path)
    try:
        return reading.get_pending_reading(connection, reading_id)
    finally:
        connection.close()


def resolve_pending_correction(
    db_path: str | Path,
    *,
    pending_reading_id: str,
    corrected_value,
    corrected_date: str | None = None,
    meter_id: str | None = None,
    note: str | None = None,
    reading_id: str | None = None,
) -> dict:
    """Slice 06 Correct Typo: re-validate corrected reading like any new reading; one transaction."""

    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    connection = _connect(db_path)
    try:
        with connection:
            result = reading.resolve_pending_correction(
                connection,
                pending_reading_id=pending_reading_id,
                corrected_value=corrected_value,
                corrected_date=corrected_date,
                meter_id=meter_id,
                note=note,
                reading_id=reading_id,
            )
    finally:
        connection.close()
    return result


def confirm_meter_replacement(
    db_path: str | Path,
    *,
    replacement_date,
    new_meter_id,
    opening_reading,
    pending_reading_id: str | None = None,
    cycle_id: str | None = None,
    baseline_id: str | None = None,
) -> dict:
    """Slice 06 Confirm Meter Replacement (BR-07(b)->BR-10) + EC-48: separate meter baseline; one transaction.

    Discards the pending lower reading (if any); **Baseline Management creates a
    separate meter baseline**; old-meter readings + old baseline preserved;
    NEVER subtracts old meter's last reading from new meter; no cross-meter
    subtraction; replacement_date + new_meter_id + opening_reading required;
    nothing invented; no forecast; no rules here. (Slice-06 confirmation is
    user-initiated; nothing auto-chosen.)
    """

    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    baseline = _baseline_module()
    connection = _connect(db_path)
    try:
        with connection:
            cid = cycle_id
            if pending_reading_id is not None:
                pending = reading.get_pending_reading(connection, pending_reading_id)
                if pending is None:
                    raise ValueError(f"No pending_confirmation reading {pending_reading_id!r}.")
                cid = cid or pending["cycle_id"]
                reading.discard_pending_reading(connection, pending_reading_id)
            if cid is None:
                cid_cycle = baseline.get_active_cycle(connection)
                if cid_cycle is None:
                    raise ValueError("No active cycle / baseline; request baseline information (EC-36).")
                cid = cid_cycle["cycle_id"]
            new_baseline = baseline.add_meter_baseline(
                connection,
                cycle_id=cid,
                meter_id=new_meter_id,
                opening_reading=opening_reading,
                baseline_date=replacement_date,
                baseline_id=baseline_id,
            )
    finally:
        connection.close()
    return {
        "resolved": True,
        "cycle_id": cid,
        "new_meter_baseline": new_baseline,
        "old_meter_history_preserved": True,
        "cross_meter_subtraction": False,
        "pending_discarded": pending_reading_id is not None,
        "no_forecast_update": True,
    }


def declare_meter_replacement(
    db_path: str | Path,
    *,
    replacement_date,
    new_meter_id,
    opening_reading,
    cycle_id: str | None = None,
    baseline_id: str | None = None,
) -> dict:
    """EC-48 proactive Declare Meter Replacement (even when reading NOT lower). Separate baseline; preserve old; one transaction."""

    return confirm_meter_replacement(
        db_path,
        replacement_date=replacement_date,
        new_meter_id=new_meter_id,
        opening_reading=opening_reading,
        pending_reading_id=None,
        cycle_id=cycle_id,
        baseline_id=baseline_id,
    )


# ---------------------------------------------------------------------------
# Slice 07 — Core Forecasting Engine, Mid-Cycle Initial Estimate & Atomic
# History Handoff (FR-04, FR-11.2–11.4, FR-12, FR-13, FR-11.3, BR-06, BR-12;
# ADR-008; EC-01, EC-25, EC-26, EC-41, EC-47; OQ-17/OQ-04 per ADR-009)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# Forecasting Engine owns calculation + current; History Management owns
# history; readings + baseline via published; **no rules here; no invented
# numbers; no forecasting across cycle/meter boundary; no scenario.**
# **ADR-008: when a new forecast replaces current, ONE SQLite transaction
# archives previous current into History + writes new current into Forecasting;
# all-or-nothing; never store intermediate/failed/unavailable.**
# ---------------------------------------------------------------------------

def _forecasting_module():
    return get_module_interface("forecasting_engine")


def _history_module():
    return get_module_interface("history_management")


def recalculate_forecast(
    db_path: str | Path,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
    forecast_id: str | None = None,
    as_of_date=None,
) -> dict:
    """Compute + atomically hand off forecast (ADR-008). `unavailable` stores nothing, keeps current.

    1. compute proposal via Forecasting Engine (not stored);
    2. if not available -> NO current change, NO history write, no invented;
    3. if available -> ONE transaction: write new current + archive previous current; rollback on any failure.
    """

    db_path = Path(db_path)
    initialize_application(db_path)
    forecasting = _forecasting_module()
    history = _history_module()
    connection = _connect(db_path)
    try:
        # compute proposal first (not persisted)
        proposal = forecasting.compute_forecast(connection, cycle_id=cycle_id, meter_id=meter_id, as_of_date=as_of_date)
        if proposal.get("status") != "available":
            return {
                **proposal,
                "current_updated": False,
                "history_preserved": False,
                "atomic": True,
                "note": "no forecast stored; previous current forecast (if any) remains; nothing invented; no forecast change; defensible inputs required",
            }

        scope_cycle = proposal["cycle_id"]
        scope_meter = proposal["meter_id"]
        previous = forecasting.get_current_forecast(connection, cycle_id=scope_cycle, meter_id=scope_meter)
        change_explanation = forecasting.build_change_explanation(previous, proposal)

        # ADR-008 single atomic transaction
        with connection:
            new_current = forecasting.set_current_forecast(connection, proposal=proposal, forecast_id=forecast_id)
            history_entry = None
            if previous is not None:
                history_entry = history.archive_forecast(connection, current=previous)

        return {
            **new_current,
            "status": "available",
            "change_explanation": change_explanation,
            "previous_forecast": previous,
            "history_entry": history_entry,
            "current_updated": True,
            "history_preserved": previous is not None,
            "atomic": True,
        }
    finally:
        connection.close()


def get_forecast_with_freshness(
    db_path: str | Path,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
    as_of_date=None,
    reading_cadence_days: int | None = None,
) -> dict:
    """Slice 08: current forecast (kept visible) + on-demand freshness; no scheduler; no recalc; no rules here; no invented."""

    db_path = Path(db_path)
    initialize_application(db_path)
    forecasting = _forecasting_module()
    connection = _connect(db_path)
    try:
        current = forecasting.get_current_forecast(connection, cycle_id=cycle_id, meter_id=meter_id)
        scope_cycle = cycle_id or (current or {}).get("cycle_id")
        scope_meter = meter_id or (current or {}).get("meter_id")
        freshness = forecasting.evaluate_freshness(
            connection, cycle_id=scope_cycle, meter_id=scope_meter, current_forecast=current,
            as_of_date=as_of_date, reading_cadence_days=reading_cadence_days,
        )
    finally:
        connection.close()
    return {
        "current_forecast": current,                 # last valid forecast kept visible
        "forecast_visible": current is not None,
        **freshness,
        "confidence": freshness["effective_confidence"],
    }


def get_current_forecast(db_path: str | Path, *, cycle_id: str | None = None, meter_id: str | None = None) -> dict | None:
    db_path = Path(db_path)
    initialize_application(db_path)
    forecasting = _forecasting_module()
    connection = _connect(db_path)
    try:
        return forecasting.get_current_forecast(connection, cycle_id=cycle_id, meter_id=meter_id)
    finally:
        connection.close()


def get_forecast_history(db_path: str | Path, *, cycle_id: str | None = None, meter_id: str | None = None) -> list[dict]:
    db_path = Path(db_path)
    initialize_application(db_path)
    history = _history_module()
    connection = _connect(db_path)
    try:
        return history.list_history(connection, cycle_id=cycle_id, meter_id=meter_id)
    finally:
        connection.close()


_UNSET = object()


# ---------------------------------------------------------------------------
# Slice 09 — Mandatory 200-Unit Threshold & Custom Warning Lifecycle
# (FR-03; BR-01–BR-05, BR-13–BR-15, BR-18, BR-20; EC-05/08–10/13–18/43;
#  OQ-06/18/19/20 working per ADR-009; in-app only; no scenario mixing)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# Threshold Management owns threshold config + warning state + evaluation;
# Forecasting Engine owns current forecast; no rules here; no reverse; no DB.
# FR-03.1/BR-04: evaluate after valid forecast recalculation + threshold change.
# ---------------------------------------------------------------------------

def evaluate_thresholds(
    db_path: str | Path,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
    forecast_value=_UNSET,
    forecast_valid: bool = True,
    forecast_confidence: str | None = None,
) -> dict:
    """Evaluate current/explicit forecast against thresholds (app-workflows; no rules here).

    `forecast_value` omitted -> use Forecasting current; no current -> forecast_valid=False (no re-arm).
    """

    db_path = Path(db_path)
    initialize_application(db_path)
    threshold = _threshold_module()
    forecasting = _forecasting_module()
    connection = _connect(db_path)
    try:
        cid = cycle_id
        if cid is None:
            cyc = _baseline_module().get_active_cycle(connection)
            cid = cyc["cycle_id"] if cyc else None
        if cid is None:
            raise ValueError("No active cycle for threshold evaluation.")
        fv = forecast_value
        valid = forecast_valid
        if fv is _UNSET:
            current = forecasting.get_current_forecast(connection, cycle_id=cid, meter_id=meter_id)
            if current is None:
                fv = None; valid = False
            else:
                fv = current["end_of_cycle_forecast"]
                forecast_confidence = current.get("confidence")
        with connection:
            result = threshold.evaluate_thresholds(
                connection, cycle_id=cid, forecast_value=fv, forecast_valid=valid,
                forecast_confidence=forecast_confidence,
            )
    finally:
        connection.close()
    return result


def recalculate_forecast_and_evaluate_thresholds(
    db_path: str | Path, *, cycle_id: str | None = None, meter_id: str | None = None, as_of_date=None,
) -> dict:
    """Slice-7 recalc + ADR-008 atomic handoff, THEN Slice-9 evaluate (valid recalc only; `unavailable` no re-arm)."""

    forecast_result = recalculate_forecast(db_path, cycle_id=cycle_id, meter_id=meter_id, as_of_date=as_of_date)
    if forecast_result.get("status") == "available":
        evaluation = evaluate_thresholds(
            db_path, cycle_id=forecast_result["cycle_id"], meter_id=forecast_result.get("meter_id"),
            forecast_value=forecast_result["end_of_cycle_forecast"], forecast_valid=True,
            forecast_confidence=forecast_result.get("confidence"),
        )
    else:
        evaluation = evaluate_thresholds(
            db_path, cycle_id=cycle_id or forecast_result.get("cycle_id"), meter_id=meter_id,
            forecast_value=None, forecast_valid=False,
        )
    return {"forecast": forecast_result, "threshold_evaluation": evaluation}


# ---------- threshold config CRUD + re-evaluation (BR-04, BR-13) ----------

def list_thresholds(db_path: str | Path) -> list[dict]:
    db_path = Path(db_path); initialize_application(db_path)
    conn = _connect(db_path)
    try:
        return _threshold_module().list_thresholds(conn)
    finally:
        conn.close()


def add_custom_threshold(db_path: str | Path, value, *, cycle_id: str | None = None, meter_id: str | None = None) -> dict:
    """BR-13 add custom; BR-04 re-evaluate current afterwards (newly added already-met -> warn once; others unaffected)."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            created = _threshold_module().add_custom_threshold(conn, value)
    finally:
        conn.close()
    evaluation = evaluate_thresholds(db_path, cycle_id=cycle_id, meter_id=meter_id)
    return {"threshold": created, "threshold_evaluation": evaluation}


def edit_custom_threshold(db_path: str | Path, threshold_id: str, value, *, cycle_id: str | None = None, meter_id: str | None = None) -> dict:
    """BR-04 edit custom; re-evaluate edited; unrelated not reset; protected can't edit."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            edited = _threshold_module().edit_custom_threshold(conn, threshold_id, value)
    finally:
        conn.close()
    evaluation = evaluate_thresholds(db_path, cycle_id=cycle_id, meter_id=meter_id)
    return {"threshold": edited, "threshold_evaluation": evaluation}


def remove_custom_threshold(db_path: str | Path, threshold_id: str) -> dict:
    """EC-16 remove custom stops warnings; mandatory 200 + protected defaults cannot be removed."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            ok = _threshold_module().remove_threshold(conn, threshold_id)
    finally:
        conn.close()
    return {"removed": ok, "threshold_id": threshold_id}


def dismiss_warning(db_path: str | Path, *, cycle_id: str, threshold_id: str) -> dict:
    """BR-15 dismiss; OQ-20 mandatory persistent."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            res = _threshold_module().dismiss_warning(conn, cycle_id, threshold_id)
    finally:
        conn.close()
    return res


# ---------------------------------------------------------------------------
# Slice 10 — Appliance Inventory & Separate What-If Scenario Simulator
# (FR-02; BR-16, BR-17; CON-07; EC-04, EC-19–EC-24; G-12; OQ-21 ratified)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# Appliance Management owns appliance info; Scenario Management owns scenarios
# + planned limits + saved scenario results + calls Forecasting Engine scenario
# (Scenario -> Forecasting published; no reverse); Forecasting computes; no
# rules here; NORMAL forecast + readings + warnings UNCHANGED; scenario-only;
# no appliance control; no guaranteed savings; no invented.
# ---------------------------------------------------------------------------

def _appliance_module():
    return get_module_interface("appliance_management")


def _scenario_module():
    return get_module_interface("scenario_management")


# ---- appliance inventory ----

def list_appliances(db_path: str | Path) -> list[dict]:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        return _appliance_module().list_appliances(conn)
    finally:
        conn.close()


def get_appliance_limitations(db_path: str | Path) -> list[dict]:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        return _appliance_module().appliance_limitations(conn)
    finally:
        conn.close()


def add_appliance(db_path: str | Path, **fields) -> dict:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            r = _appliance_module().add_appliance(conn, **fields)
    finally:
        conn.close()
    return r


def edit_appliance(db_path: str | Path, appliance_id: str, **fields) -> dict:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            r = _appliance_module().edit_appliance(conn, appliance_id, **fields)
    finally:
        conn.close()
    return r


def remove_appliance(db_path: str | Path, appliance_id: str) -> dict:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            ok = _appliance_module().remove_appliance(conn, appliance_id)
    finally:
        conn.close()
    return {"removed": ok, "appliance_id": appliance_id}


# ---- what-if scenarios ----

def create_scenario(
    db_path: str | Path, *, name, planned_limits=None, cycle_id=None, meter_id=None, notes=None, scenario_id=None,
    save_result: bool = False, as_of_date=None,
) -> dict:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            scenario = _scenario_module().create_scenario(conn, name=name, planned_limits=planned_limits, cycle_id=cycle_id, meter_id=meter_id, notes=notes, scenario_id=scenario_id)
            projection = _scenario_module().request_scenario_projection(conn, scenario_id=scenario["scenario_id"], as_of_date=as_of_date)
            saved = None
            if save_result:
                saved = _scenario_module().save_result(conn, scenario_id=scenario["scenario_id"], result=projection)
    finally:
        conn.close()
    return {"scenario": scenario, "projection": projection, "saved_result": saved}


def list_scenarios(db_path: str | Path) -> list[dict]:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        return _scenario_module().list_scenarios(conn)
    finally:
        conn.close()


def request_scenario_projection(db_path: str | Path, **kw) -> dict:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        return _scenario_module().request_scenario_projection(conn, **kw)
    finally:
        conn.close()


def scenario_threshold_comparison(db_path: str | Path, scenario_value) -> dict:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        return _scenario_module().scenario_threshold_comparison(conn, scenario_value)
    finally:
        conn.close()


def get_typical_use_forecast(db_path: str | Path, *, cycle_id=None, meter_id=None, as_of_date=None) -> dict:
    """Typical-Use Forecast (meter-based; UNCHANGED; read-only; no scenario)."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        return _forecasting_module().compute_forecast(conn, cycle_id=cycle_id, meter_id=meter_id, as_of_date=as_of_date)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Slice 11 — Actionable Consumption Guidance & Verified Billing Information
# (FR-08, FR-14; BR-11; EC-27–EC-35, EC-45, EC-46; G-06, G-08; OQ-24 ratified)
#
# Guidance Management STATELESS; no DB; no persistence; no rules here;
# cannot change confidence/status/warnings/readings/forecasts. Billing verified-
# only + disclosure; no external service; no invented; no claims. Forecasting
# independent of tariffs. Cross-module via published (ADR-006).
# ---------------------------------------------------------------------------

def _guidance_module():
    return get_module_interface("guidance_management")


def _billing_module():
    return get_module_interface("billing_information")


def get_consumption_guidance(db_path: str | Path, *, cycle_id: str | None = None) -> dict:
    """FR-14 guidance when a threshold warning is triggered; app-workflows coordinates; no rules; no state change; no persistence."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        cid = cycle_id
        if cid is None:
            cyc = _baseline_module().get_active_cycle(conn); cid = cyc["cycle_id"] if cyc else None
        triggered = False
        if cid is not None:
            triggered = not _threshold_module().are_all_armed(conn, cid)
        appliances = _appliance_module().list_appliances(conn)
        lims = _appliance_module().appliance_limitations(conn)
        result = _guidance_module().generate_guidance(
            threshold_warning_triggered=triggered, appliances=appliances, appliance_limitations=lims,
            latest_reading_available=True, consumption_available=True,
        )
    finally:
        conn.close()
    return result


def get_billing_explanation(db_path: str | Path, *, provider_id: str | None = None) -> dict:
    """FR-08/BR-11 verified-only billing; disclosure; no claims; no invented; forecasting independent; no external."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        return _billing_module().get_billing_explanation(conn, provider_id=provider_id)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Slice 12 — Monthly Electricity Consumption Target & Actual Progress Tracker
# (FR-17; ASR-12; D-16/D-17/D-18; D-19; D-28; D-29; AC-17; G-14)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# **Household Management owns target (D-16; NOT Threshold); Reading Management
# provides progress arithmetic (D-28); app-workflows composes (D-16 note);**
# progress uses ACTUAL recorded consumption current cycle, NEVER forecasts;
# no target-based alerts; no change to mandatory 200 / configured thresholds /
# warning states / forecasts; no history; no scheduler. no domain rules here.
# ---------------------------------------------------------------------------

def set_monthly_target(db_path: str | Path, value) -> dict:
    """Create/edit target (D-17); D-29 validated by Household; no threshold/forecast/warning change."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            _household_module().set_monthly_target(conn, value)
    finally:
        conn.close()
    return get_target_progress(db_path)


def clear_monthly_target(db_path: str | Path) -> dict:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        with conn:
            _household_module().clear_monthly_target(conn)
    finally:
        conn.close()
    return get_target_progress(db_path)


def get_monthly_target(db_path: str | Path) -> float | None:
    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        return _household_module().get_monthly_target(conn)
    finally:
        conn.close()


def get_target_progress(db_path: str | Path, *, cycle_id: str | None = None, meter_id: str | None = None) -> dict:
    """FR-17/D-28 progress; nothing shown if no target; actual only; app-workflows composes household target + reading progress."""

    db_path = Path(db_path); initialize_application(db_path); conn = _connect(db_path)
    try:
        target = _household_module().get_monthly_target(conn)  # owned by Household (D-16)
        if target is None:
            return {"target_set": False, "show_card": False, "target": None, "note": "no target set; nothing shown", "no_alert": True}
        if cycle_id is None:
            cyc = _baseline_module().get_active_cycle(conn); cycle_id = cyc["cycle_id"] if cyc else None
        progress = _reading_module().get_target_progress(conn, target=target, cycle_id=cycle_id, meter_id=meter_id)
    finally:
        conn.close()
    return {"target_set": True, "show_card": True, **progress, "label": "recorded to date"}


# ---------------------------------------------------------------------------
# Slice 14 — On-Demand Printable Monthly Consumption Report
# (FR-18; D-23, D-24, D-25, D-26, D-27; D-30; AC-18; G-15)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# READ-ONLY; generated on demand; NOT stored; no DB writes; no new format
# (print-ready view; printed through user's device; no PDF). app-workflows pulls
# cycle dates (Baseline), actual + cycle-to-cycle delta (Reading; D-19/D-23/
# D-26), current forecast at generation (Forecasting; D-25 labeled Estimate +
# confidence + generation timestamp; "to date" if active; D-23). actual vs
# forecast distinct. no rules here; no invented. 
# ---------------------------------------------------------------------------

def get_monthly_report(db_path: str | Path, *, cycle_id: str | None = None, meter_id: str | None = None) -> dict:
    db_path = Path(db_path)
    initialize_application(db_path)
    baseline = _baseline_module()
    reading = _reading_module()
    forecasting = _forecasting_module()
    connection = _connect(db_path)
    try:
        cycles = baseline.list_cycles(connection)
        active = baseline.get_active_cycle(connection)
        cid = cycle_id or (active["cycle_id"] if active else None)
        if cid is None:
            raise ValueError("No billing cycle; cannot generate report; request baseline (EC-36).")
        cycle = baseline.get_cycle(connection, cid)
        if cycle is None:
            raise ValueError(f"Unknown cycle {cid!r}.")

        # immediately preceding cycle (ordered by start_date); previous actual via Reading
        ordered = sorted(cycles, key=lambda c: (c["start_date"], c["created_at"]))
        prev_id = None
        for i, c in enumerate(ordered):
            if c["cycle_id"] == cid and i > 0:
                prev_id = ordered[i - 1]["cycle_id"]
                break

        meter = meter_id or None
        actual = reading.get_actual_cycle_to_date_consumption(connection, cycle_id=cid, meter_id=meter)
        delta = reading.get_cycle_to_cycle_delta(connection, cycle_id=cid, meter_id=meter, previous_cycle_id=prev_id)
        timing = baseline.compute_cycle_timing(connection, cid)
        is_active_today = timing["is_active_today"]
        current_forecast = forecasting.get_current_forecast(connection, cycle_id=cid, meter_id=meter)
    finally:
        connection.close()

    # read-only; no DB writes; nothing stored
    forecast_view = None
    if current_forecast is not None:
        forecast_view = {
            "end_of_cycle_forecast": current_forecast["end_of_cycle_forecast"],
            "label": "Forecast Estimate",
            "confidence": current_forecast["confidence"],
            "generated_at": current_forecast["created_at"],          # generation timestamp
            "is_forecast": True, "is_estimate": True, "is_actual": False,
            "to_date_label": bool(is_active_today),                  # still-active cycle => "to date"
            "note": "current forecast at generation; estimate; not actual; confidence; generated timestamp",
        }

    return {
        "cycle": {
            "cycle_id": cycle["cycle_id"], "cycle_label": cycle["cycle_label"],
            "start_date": cycle["start_date"], "end_date": cycle["end_date"],
            "is_active_today": is_active_today, "status": cycle["status"],
        },
        "previous_cycle_id": prev_id,
        # ACTUAL recorded consumption (not forecast); "to date" if active
        "actual": {
            "status": actual.get("status"), "consumed_to_date": actual.get("consumed_to_date"),
            "label": "actual recorded consumption", "is_forecast": False,
            "to_date": bool(is_active_today), "reason": actual.get("reason"),
        },
        # actual vs actual cycle-to-cycle delta in units (D-23/D-24/D-26); "not available"
        "cycle_to_cycle_delta": delta,
        # current forecast at generation; separate; estimate; no conflation (D-25)
        "forecast": forecast_view,
        "actual_vs_forecast_distinct": True,
        "no_db_writes": True, "generated_on_demand": True, "not_stored": True, "print_ready": True,
    }


def submit_reading_with_optional_image(
    db_path: str | Path,
    *,
    reading_value,
    reading_date,
    meter_id: str | None = None,
    note: str | None = None,
    cycle_id: str | None = None,
    reading_id: str | None = None,
    image: dict | None = None,
    attachments_dir: str | Path | None = None,
) -> dict:
    """Slice 05: manual reading + OPTIONAL reference-only bill image; atomic; no domain rules here.

    Reading Management owns reading validation + image TYPE/SIZE validation +
    accepted reading + reference metadata; no OCR/extraction/auto-fill/image-
    based validation; reading value + billing date required manually (EC-11,
    EC-42); BR-07(a)/BR-21; nothing overwritten; no forecast. File stored under
    data/attachments/ (no service). NOT derived here.
    """

    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    connection = _connect(db_path)
    try:
        with connection:
            result = reading.submit_reading_with_optional_image(
                connection,
                reading_value=reading_value,
                reading_date=reading_date,
                meter_id=meter_id,
                note=note,
                cycle_id=cycle_id,
                reading_id=reading_id,
                image=image,
                attachments_dir=attachments_dir,
            )
    finally:
        connection.close()
    return result


def get_reading_history(db_path: str | Path, *, cycle_id: str | None = None, meter_id: str | None = None) -> list[dict]:
    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    connection = _connect(db_path)
    try:
        return reading.list_reading_history(connection, cycle_id=cycle_id, meter_id=meter_id)
    finally:
        connection.close()


def get_reading_attachments(db_path: str | Path, *, reading_id: str | None = None, cycle_id: str | None = None) -> list[dict]:
    """Reference-only bill-image attachment metadata via Reading Management; no OCR/extraction (Slice 05)."""

    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    connection = _connect(db_path)
    try:
        return reading.list_attachments(connection, reading_id=reading_id, cycle_id=cycle_id)
    finally:
        connection.close()


def get_actual_cycle_to_date_consumption(
    db_path: str | Path, *, cycle_id: str | None = None, meter_id: str | None = None
) -> dict:
    """D-19 via Reading Management published interface. NOT derived here. NOT forecast."""

    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    connection = _connect(db_path)
    try:
        return reading.get_actual_cycle_to_date_consumption(connection, cycle_id=cycle_id, meter_id=meter_id)
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# Slice 13 — On-Demand Historical Data CSV Export (FR-16; D-20, D-21, D-22, D-27)
#
# Cross-module COORDINATION ONLY through published interfaces (ADR-006).
# **READ-ONLY; generated on demand; NOT stored; no DB mutation; no file on
# disk; no Forecasting Engine dependency (D-22).** Reading Management (all
# accepted readings) + History Management (all historical forecasts) +
# Baseline Management (billing-cycle metadata). no rules here; CSV formatting
# only; nothing invented; empty fields; current forecast EXCLUDED. app-workflows
# produces CSV text; delivery presents text/csv. 
# ---------------------------------------------------------------------------

CSV_HEADER = ("reading_date", "recorded_value", "forecast_date", "forecast_value", "billing_cycle")


def _billing_cycle_label(cycle_id: str | None, cycles_by_id: dict) -> str:
    if not cycle_id:
        return ""
    c = cycles_by_id.get(cycle_id)
    if c is None:
        return str(cycle_id)
    return str(c.get("cycle_label") or c.get("cycle_id") or cycle_id)


def build_history_csv_rows(db_path: str | Path) -> list[list[str]]:
    """D-20/D-21/D-22 rows; read-only via published; nothing invented; no current; no rules."""

    db_path = Path(db_path)
    initialize_application(db_path)
    reading = _reading_module()
    history = _history_module()
    baseline = _baseline_module()
    connection = _connect(db_path)
    try:
        readings = reading.list_reading_history(connection)               # all accepted, no range filter
        historical_forecasts = history.list_history(connection)            # all historical, no range filter; current excluded
        cycles = baseline.list_cycles(connection)
    finally:
        connection.close()

    cycles_by_id = {c["cycle_id"]: c for c in cycles}
    rows: list[list[str]] = [list(CSV_HEADER)]

    # one row per accepted reading; forecast fields EMPTY (D-20/D-21)
    for r in readings:
        rows.append([
            str(r.get("reading_date") or ""),
            _num_cell(r.get("reading_value")),
            "",  # forecast_date empty
            "",  # forecast_value empty
            _billing_cycle_label(r.get("cycle_id"), cycles_by_id),
        ])

    # one row per historical forecast record; reading fields EMPTY (D-20/D-21)
    for h in historical_forecasts:
        rows.append([
            "",  # reading_date empty
            "",  # recorded_value empty
            str(h.get("forecast_created_at") or h.get("created_at") or h.get("archived_at") or ""),
            _num_cell(h.get("end_of_cycle_forecast")),
            _billing_cycle_label(h.get("cycle_id"), cycles_by_id),
        ])

    return rows


def _num_cell(value) -> str:
    """D-21 empty when unavailable; no marker; no zero invented."""

    if value is None or value == "":
        return ""
    return str(value)


def export_history_csv(db_path: str | Path) -> str:
    """FR-16 on-demand read-only CSV; exact header; no current; no mutation; no storage."""

    import csv
    import io

    rows = build_history_csv_rows(db_path)
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerows(rows)
    return buffer.getvalue()
