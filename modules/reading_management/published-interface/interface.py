"""Published interface — Reading Management.

Cross-module access goes through this file only; ``internal/`` is private.
Owns manual meter-reading entry, validation, accepted readings and reading
history; derives actual cycle-to-date consumption, the cycle-to-cycle
consumption difference (D-19, D-26 — cycle-to-cycle in Slice 14) and target
progress figures (D-28 — Slice 12). Slice 04 implements manual readings +
BR-07(a) + D-19 actual cycle-to-date. Does NOT calculate forecasts or own
billing-cycle/meter baselines.

ONE-WAY dependency: Reading Management requests baseline information through
Baseline Management's published interface; Baseline Management must NOT depend
back on Reading Management (ADR-002, D-09, ADR-004). Cross-module reading+
baseline workflows are coordinated by Application Workflows.

Slice 04 (FR-01, FR-05.1, FR-05.2, FR-11.1, FR-11.5, FR-06.3, BR-07(a),
BR-21, CON-03, CON-04, D-19, EC-03, EC-06; OQ-03/OQ-14 per ADR-009):
- accept manual reading `reading_value` (numeric, non-negative, not missing),
  `reading_date` (ISO; within [cycle.start_date, cycle.end_date]), optional
  `note`, tied to active `cycle_id` + `meter_id` baseline;
- reject missing / non-numeric / negative / invalid-date / out-of-cycle /
  unknown-meter / no-active-cycle; **invalid reading does NOT replace/overwrite
  accepted readings; prior valid readings remain; does not update forecast**
  (BR-07(a), BR-21, FR-05.2, EC-03, EC-06); nothing invented;
- **D-19** actual cycle-to-date consumption by Reading Management using baseline
  from Baseline Management; returns `"unavailable"` when no valid opening
  baseline or no accepted reading; NEVER forecast values; NOT derived in
  Application Workflows/Delivery Boundary;
- readings labeled **Entered Meter Readings** (CON-03); reading history
  preserved with cycle/meter ids; no real-time monitoring; no OCR; no scheduler.
- Lower-reading interception + meter replacement = Slice 06 (BR-07(b), BR-10);
  NOT in Slice 04.
"""

from __future__ import annotations

import sqlite3
from datetime import date

from modules.baseline_management import interface as _baseline
from modules.reading_management.internal import attachments as _attachments
from modules.reading_management.internal import repository as _repo

MODULE_NAME = "reading_management"
DISPLAY_NAME = "Reading Management"

RESPONSIBILITY = (
    "Manual meter-reading entry, validation, accepted readings and reading "
    "history; derives actual cycle-to-date consumption, cycle-to-cycle "
    "difference and target progress. One-way dependency on Baseline Management. "
    "Does not calculate forecasts or own baselines."
)

OWNED_TABLES: tuple[str, ...] = (_repo.TABLE, _attachments.ATTACHMENT_TABLE)  # reading + reading_attachment
PERSISTENCE_STATUS = (
    "Slice 04: owns `reading` (accepted manual readings; insert-only; no "
    "cross-module FK; CON-03); BR-07(a); D-19; Slice 06 adds BR-07(b)."
)

DEPENDS_ON = ("baseline_management",)  # one-way, published interface only
VALUE_LABEL_ENTERED = "Entered Meter Reading"
UNAVAILABLE = _repo.UNAVAILABLE

# D-19 ownership restated; PRD notes derivation-rule details remain OQ-03/OQ-17 in PRD;
# slice-04 working per checklist + ratified ADR-009.
ACTUAL_CONSUMPTION_RULE = (
    "cycle_to_date_consumption = latest accepted reading on active meter within "
    "cycle MINUS baseline opening_reading (baseline from Baseline Management); "
    "no reading => unavailable; no valid opening baseline => unavailable; "
    "never invented; never forecast."
)


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables in the shared DB (idempotent)."""

    _repo.initialize_schema(connection)
    _attachments.initialize_attachment_schema(connection)


def submit_reading(
    connection: sqlite3.Connection,
    *,
    reading_value,
    reading_date,
    meter_id: str | None = None,
    note: str | None = None,
    cycle_id: str | None = None,
    reading_id: str | None = None,
) -> dict:
    """Validate + accept a manual reading. BR-07(a)/BR-21: invalid => reject; nothing overwritten.

    ONE-WAY: uses Baseline Management published interface for active cycle +
    baseline to validate date range + meter + opening baseline. FR-11.1 valid
    reading at any point in active cycle. FR-11.5 invalid not treated as valid.
    """

    # --- reading value ---
    value = _repo._parse_reading_value(reading_value)

    # --- reading date (ISO; within cycle) ---
    reading_day = _repo._parse_iso_date(reading_date, "reading_date")

    # --- active cycle (Baseline Management published; one-way) ---
    if cycle_id is None:
        cycle = _baseline.get_active_cycle(connection)
    else:
        cycle = _baseline.get_cycle(connection, cycle_id)
    if cycle is None:
        raise ValueError("No active billing cycle / valid baseline; request baseline information first (EC-36); cannot tie reading to a cycle.")

    cycle_id = cycle["cycle_id"]
    start = date.fromisoformat(cycle["start_date"])
    end = date.fromisoformat(cycle["end_date"])
    if not (start <= reading_day <= end):
        raise ValueError(
            f"reading_date {reading_day.isoformat()} outside [cycle.start_date {start.isoformat()}, cycle.end_date {end.isoformat()}]; "
            "reading dates outside the active cycle are rejected (EC-03, EC-06; OQ-03/OQ-14 per ADR-009). Prior valid readings untouched."
        )

    # --- meter baseline match (Baseline Management published; one-way) ---
    baselines = _baseline.list_meter_baselines(connection, cycle_id)
    if not baselines:
        raise ValueError("No valid meter baseline for active cycle; request baseline information (EC-36); nothing invented.")
    meter = (meter_id or "").strip() if isinstance(meter_id, str) else meter_id
    if meter in (None, ""):
        if len(baselines) == 1:
            meter = baselines[0]["meter_id"]
        else:
            raise ValueError("Missing required meter_id; multiple meter baselines exist; specify meter.")
    matching = [b for b in baselines if b["meter_id"] == meter]
    if not matching:
        raise ValueError(f"Unknown meter_id {meter!r} for active cycle; no matching meter baseline (FR-06.3, BR-21).")

    # note optional; no invented content
    clean_note = None if note is None else str(note)

    reading_day_iso = reading_day.isoformat()

    # Slice 06 BR-07(b): strictly LOWER than previous ACCEPTED reading on SAME
    # meter + cycle => hold as pending_confirmation; NOT accepted; NOT silently
    # accepted; NOT auto-corrected; NOT auto meter-replacement; no forecast
    # update; actual consumption unchanged. User must choose Correct Typo OR
    # Confirm Meter Replacement (never chosen by system; app-workflows
    # coordinates Baseline Management for BR-10 replacement baseline).
    previous = _repo.get_previous_accepted_reading(connection, cycle_id=cycle_id, meter_id=meter)
    if previous is not None and value < float(previous["reading_value"]):
        return _repo.insert_pending_reading(
            connection,
            cycle_id=cycle_id,
            meter_id=meter,
            reading_value=value,
            reading_date=reading_day_iso,
            note=clean_note,
            reading_id=reading_id,
            pending_reason=(
                f"reading {value} strictly lower than previous accepted reading "
                f"{previous['reading_value']} on meter {meter} + cycle {cycle_id}; "
                "BR-07(b): choose Correct Typo or Confirm Meter Replacement; not accepted; no forecast update."
            ),
        )

    # insert-only accepted; never overwrites; prior untouched
    return _repo.insert_accepted_reading(
        connection,
        cycle_id=cycle_id,
        meter_id=meter,
        reading_value=value,
        reading_date=reading_day_iso,
        note=clean_note,
        reading_id=reading_id,
    )


def resolve_pending_correction(
    connection: sqlite3.Connection,
    *,
    pending_reading_id: str,
    corrected_value,
    corrected_date: str | None = None,
    meter_id: str | None = None,
    note: str | None = None,
    reading_id: str | None = None,
) -> dict:
    """BR-07(b) Correct Typo: discard pending; RE-VALIDATE corrected like any new reading.

    Never auto-chosen; corrected value validated (numeric/non-negative/in-cycle/
    meter/active-cycle); if corrected is valid + not lower -> accepted; if
    corrected is still strictly lower -> a NEW pending; if invalid -> raises and
    the original pending is NOT discarded. No forecast; no baseline change.
    """

    pending = _repo.get_pending_reading(connection, pending_reading_id)
    if pending is None:
        raise ValueError(f"No pending_confirmation reading {pending_reading_id!r} to correct.")

    corrected_day = corrected_date or pending["reading_date"]
    meter = meter_id or pending["meter_id"]
    clean_note = pending["note"] if note is None else note

    # re-validate + insert corrected like any new reading (original pending not counted; not accepted)
    result = submit_reading(
        connection,
        reading_value=corrected_value,
        reading_date=corrected_day,
        meter_id=meter,
        note=clean_note,
        cycle_id=pending["cycle_id"],
        reading_id=reading_id,
    )
    # original pending discarded (replaced by corrected); accepted readings untouched
    _repo.discard_pending_reading(connection, pending_reading_id)
    return result


def get_pending_readings(connection: sqlite3.Connection, *, cycle_id: str | None = None, meter_id: str | None = None) -> list[dict]:
    return _repo.list_pending_readings(connection, cycle_id=cycle_id, meter_id=meter_id)


def get_pending_reading(connection: sqlite3.Connection, reading_id: str) -> dict | None:
    return _repo.get_pending_reading(connection, reading_id)


def discard_pending_reading(connection: sqlite3.Connection, reading_id: str) -> bool:
    """Discard a pending_confirmation reading (e.g., resolving replacement). Accepted readings untouched."""

    return _repo.discard_pending_reading(connection, reading_id)


def get_previous_accepted_reading(connection: sqlite3.Connection, *, cycle_id: str, meter_id: str) -> dict | None:
    return _repo.get_previous_accepted_reading(connection, cycle_id=cycle_id, meter_id=meter_id)


def list_reading_history(
    connection: sqlite3.Connection,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
) -> list[dict]:
    """Accepted reading history with cycle/meter ids; CON-03 entered readings; never rewritten."""

    return _repo.list_readings(connection, cycle_id=cycle_id, meter_id=meter_id)


def get_reading(connection: sqlite3.Connection, reading_id: str) -> dict | None:
    return _repo.get_reading(connection, reading_id)


def get_actual_cycle_to_date_consumption(
    connection: sqlite3.Connection,
    *,
    cycle_id: str | None = None,
    meter_id: str | None = None,
) -> dict:
    """D-19: actual cycle-to-date consumption from accepted readings + baseline.

    Owned by Reading Management; baseline from Baseline Management; one-way.
    Returns `"unavailable"` (not an invented number) when no active cycle, no
    valid opening baseline, or no accepted reading. NEVER forecast values;
    NOT computed in Application Workflows/Delivery Boundary.
    """

    # active cycle
    if cycle_id is None:
        cycle = _baseline.get_active_cycle(connection)
    else:
        cycle = _baseline.get_cycle(connection, cycle_id)
    if cycle is None:
        return {"status": UNAVAILABLE, "reason": "no active billing cycle / valid baseline", "consumed_to_date": None, "value_label": "actual recorded consumption"}
    cycle_id = cycle["cycle_id"]

    baselines = _baseline.list_meter_baselines(connection, cycle_id)
    if not baselines:
        return {"status": UNAVAILABLE, "reason": "no valid opening baseline (meter baseline missing)", "consumed_to_date": None, "cycle_id": cycle_id, "value_label": "actual recorded consumption"}

    # choose meter
    meter = meter_id or baselines[0]["meter_id"]
    matching = [b for b in baselines if b["meter_id"] == meter]
    if not matching:
        return {"status": UNAVAILABLE, "reason": f"no valid opening baseline for meter {meter!r}", "consumed_to_date": None, "cycle_id": cycle_id, "meter_id": meter, "value_label": "actual recorded consumption"}
    baseline_info = matching[0]
    opening = baseline_info["opening_reading"]
    if opening is None:
        return {"status": UNAVAILABLE, "reason": "no valid opening_reading baseline", "consumed_to_date": None, "cycle_id": cycle_id, "meter_id": meter, "value_label": "actual recorded consumption"}

    readings = _repo.list_readings(connection, cycle_id=cycle_id, meter_id=meter)
    if not readings:
        return {"status": UNAVAILABLE, "reason": "no accepted reading recorded yet in active cycle", "consumed_to_date": None, "cycle_id": cycle_id, "meter_id": meter, "opening_reading": opening, "value_label": "actual recorded consumption"}

    latest = readings[-1]
    consumed = float(latest["reading_value"]) - float(opening)
    return {
        "status": "available",
        "consumed_to_date": consumed,                    # D-28 name
        "actual_cycle_to_date_consumption": consumed,    # explicit
        "cycle_to_date_consumption": consumed,           # explicit
        "consumption": consumed,
        "cycle_id": cycle_id,
        "meter_id": meter,
        "opening_reading": opening,
        "latest_reading_value": latest["reading_value"],
        "latest_reading_date": latest["reading_date"],
        "reading_count": len(readings),
        "value_label": "actual recorded consumption",     # CON-03; never forecast
        "is_forecast": False,
    }


def validate_bill_image(*, filename, content_type, size_bytes, data) -> dict:
    """Validate reference-image TYPE + SIZE only (not image-based validation; no OCR/extraction; BR-19, CON-05, AGENTS)."""

    return _attachments.validate_bill_image(filename=filename, content_type=content_type, size_bytes=size_bytes, data=data)


def list_attachments(connection: sqlite3.Connection, *, reading_id: str | None = None, cycle_id: str | None = None) -> list[dict]:
    """Reference-only bill-image attachment metadata (CON-05; no OCR/extraction)."""

    return _attachments.list_attachments(connection, reading_id=reading_id, cycle_id=cycle_id)


def submit_reading_with_optional_image(
    connection: sqlite3.Connection,
    *,
    reading_value,
    reading_date,
    meter_id: str | None = None,
    note: str | None = None,
    cycle_id: str | None = None,
    reading_id: str | None = None,
    image: dict | None = None,
    attachments_dir=None,
) -> dict:
    """Slice 05: valid reading + OPTIONAL reference-only bill image (atomic).

    BR-19/CON-05/FR-01.3: image optional; **zero OCR/extraction/auto-fill/
    image-based validation**; **reading value + billing date STILL required
    manually; attaching an image does NOT satisfy them (EC-11, EC-42)**; reading
    validity unchanged (BR-07(a), BR-21); invalid image rejected; nothing
    invented; no forecast. `image` = {"filename","content_type","data": bytes}.
    Reference metadata linked to reading + cycle; file stored locally under
    data/attachments/; reference-only. NOT a scanner; NOT a bill parser.
    """

    # EC-11/EC-42 explicit: reading value + billing date required manually; image never substitutes
    if reading_value is None or (isinstance(reading_value, str) and reading_value.strip() == ""):
        raise ValueError(
            "Missing required reading_value; enter reading manually. An attached bill image does NOT fill it (EC-11, EC-42, BR-19)."
        )
    if reading_date is None or (isinstance(reading_date, str) and reading_date.strip() == ""):
        raise ValueError(
            "Missing required reading_date / billing date; enter manually. An attached bill image does NOT fill it (EC-11, EC-42, BR-19)."
        )

    # validate optional image (type + size only; NOT image-based validation; no OCR/extraction)
    img_meta = None
    img_data = None
    if image is not None:
        img_data = image.get("data") or b""
        img_meta = _attachments.validate_bill_image(
            filename=image.get("filename"),
            content_type=image.get("content_type"),
            size_bytes=len(img_data),
            data=img_data,
        )

    # reading validation + accepted insert (reuses BR-07(a)/BR-21 path; reading value re-validated)
    reading = submit_reading(
        connection,
        reading_value=reading_value,
        reading_date=reading_date,
        meter_id=meter_id,
        note=note,
        cycle_id=cycle_id,
        reading_id=reading_id,
    )

    attachments = []
    if img_meta is not None:
        from pathlib import Path as _Path
        attachments_dir = _Path(attachments_dir) if attachments_dir is not None else (_Path("data") / "attachments")
        stored_filename, storage_path = _attachments.save_bill_image_file(
            attachments_dir, reading["reading_id"], img_meta["extension"], img_data,
        )
        attachment = _attachments.insert_attachment(
            connection,
            reading_id=reading["reading_id"],
            cycle_id=reading["cycle_id"],
            original_filename=img_meta["original_filename"],
            stored_filename=stored_filename,
            storage_path=str(storage_path),
            media_type=img_meta["media_type"],
            content_type=img_meta["content_type"],
            byte_size=img_meta["byte_size"],
        )
        attachments.append(attachment)

    result = dict(reading)
    result["attachments"] = attachments
    result["bill_image_reference_only"] = True
    result["ocr_performed"] = False
    result["extraction_performed"] = False
    result["auto_populated_from_image"] = False
    return result


def get_target_progress(
    connection: sqlite3.Connection,
    *,
    target,
    cycle_id: str | None = None,
    meter_id: str | None = None,
) -> dict:
    """FR-17/D-28 target progress from ACTUAL recorded consumption current cycle; never forecast. Reading Management provides arithmetic.

    `consumed_to_date` actual (D-19); `remaining = max(0, target - consumed_to_date)`; `percent_used = consumed/target*100`;
    at/past target remaining 0 + target reached/exceeded + no alert; no recorded consumption yet; `target` passed in (owned by
    Household Management, not Reading); no invented; no target-based alerts; no forecast; no real-time. (No target -> caller hides.)
    """

    target_value = float(target)
    actual = get_actual_cycle_to_date_consumption(connection, cycle_id=cycle_id, meter_id=meter_id)
    base = {
        "target": target_value, "value_label": "recorded to date", "is_forecast": False,
        "target_reached_or_exceeded": False, "no_alert": True, "no_target_based_alerts": True, "real_time_monitoring": False,
        "cycle_id": actual.get("cycle_id"), "meter_id": actual.get("meter_id"),
    }
    if actual.get("status") != "available" or actual.get("consumed_to_date") is None:
        return {**base, "no_recorded_consumption_yet": True, "consumed_to_date": None, "remaining": None, "percent_used": None,
                "note": "no recorded consumption yet", "reason": actual.get("reason")}
    consumed = float(actual["consumed_to_date"])
    remaining = max(0.0, target_value - consumed)
    percent_used = (consumed / target_value) * 100.0
    reached = consumed >= target_value
    return {
        **base, "no_recorded_consumption_yet": False, "consumed_to_date": consumed,
        "remaining": remaining, "percent_used": percent_used, "target_reached_or_exceeded": reached,
        "note": ("target reached or exceeded" if reached else "recorded to date"),
    }


def get_cycle_to_cycle_delta(
    connection: sqlite3.Connection,
    *,
    cycle_id: str,
    meter_id: str | None = None,
    previous_cycle_id: str | None = None,
) -> dict:
    """FR-18/D-23/D-24/D-26: cycle-to-cycle ACTUAL consumption difference (units), Reading Management-owned, read-only.

    Compare report cycle's actual recorded consumption vs immediately preceding
    cycle's actual recorded consumption (actual vs actual; NOT forecasts; D-19).
    Returns `"not available"` + reason if either cycle lacks defensible actual
    consumption OR no prior cycle. `previous_cycle_id` resolved by caller
    (Baseline) else this needs explicit. no invented. (which meter...) 
    """

    current = get_actual_cycle_to_date_consumption(connection, cycle_id=cycle_id, meter_id=meter_id)
    if current.get("status") != "available" or current.get("consumed_to_date") is None:
        return {"status": "not available", "reason": f"report cycle {cycle_id} lacks defensible actual recorded consumption (D-19); no comparison invented",
                "delta_units": None, "current_actual": None, "previous_actual": None, "is_forecast": False}
    if previous_cycle_id is None:
        return {"status": "not available", "reason": "no previous billing cycle; comparison not available", "delta_units": None,
                "current_actual": current["consumed_to_date"], "previous_actual": None, "is_forecast": False}
    previous = get_actual_cycle_to_date_consumption(connection, cycle_id=previous_cycle_id, meter_id=meter_id)
    if previous.get("status") != "available" or previous.get("consumed_to_date") is None:
        return {"status": "not available", "reason": f"previous cycle {previous_cycle_id} lacks defensible actual recorded consumption; no comparison invented",
                "delta_units": None, "current_actual": current["consumed_to_date"], "previous_actual": None, "is_forecast": False}
    delta = float(current["consumed_to_date"]) - float(previous["consumed_to_date"])
    return {"status": "available", "delta_units": delta, "current_actual": current["consumed_to_date"], "previous_actual": previous["consumed_to_date"],
            "previous_cycle_id": previous_cycle_id, "is_forecast": False, "actual_vs_actual": True}


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.reading_management.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "depends_on": list(DEPENDS_ON),
        "slice01_scaffold": False,
        "slice04_implemented": True,
    }
