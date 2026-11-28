"""Delivery Boundary — Slice 01 scaffold.

User interaction + presentation/view composition ONLY (ADR-007).
- No domain business rules.
- No direct module data access; no direct DB queries.
- Cross-module coordination is delegated to Application Workflows (ADR-006).

Run: ``uvicorn app:app --app-dir delivery-boundary``
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
WORKFLOWS_DIR = ROOT / "application-workflows"

for _path in (str(ROOT), str(WORKFLOWS_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from urllib.parse import parse_qs  # noqa: E402

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from fastapi.templating import Jinja2Templates  # noqa: E402

import workflows  # noqa: E402  (application-workflows/workflows.py)

DEFAULT_DB_PATH = ROOT / "data" / "app.db"
DB_PATH_ENV_VAR = "APP_DB_PATH"

app = FastAPI(
    title="Household Electricity Consumption Forecasting Application",
    description=(
        "Slice 01 scaffold. Modular monolith; manual readings; transparent "
        "estimates; in-app-only warnings; no unverified tariff claims. "
        "Not human/team-validated."
    ),
    version="0.1.0",
)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def _db_path() -> Path:
    """Resolve the shared SQLite path (infrastructure only; no domain data)."""

    override = os.environ.get(DB_PATH_ENV_VAR)
    return Path(override) if override else DEFAULT_DB_PATH


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """Invalid user input (e.g., missing/invalid billing dates, unknown provider) -> 400, not 500.

    Rejects without persisting partial state; message explains what to correct
    (EC-02, EC-36; invalid readings; no invented values). No domain rule here.
    """

    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    """Root dashboard: household at-a-glance view composition.

    Presentation reads published interfaces through Application Workflows;
    no domain rules or direct data access here. Route URL and method unchanged.
    """

    db = _db_path()
    state = workflows.get_root_dashboard_state(db)
    active = workflows.get_active_billing_cycle(db)
    cycle_id = active["cycle"]["cycle_id"] if active else None
    state["cycle"] = active["cycle"] if active else None
    state["usage"] = workflows.get_actual_cycle_to_date_consumption(db, cycle_id=cycle_id)
    state["forecast"] = workflows.get_current_forecast(db, cycle_id=cycle_id)
    state["target_progress"] = workflows.get_target_progress(db, cycle_id=cycle_id)
    state["evaluation"] = None
    if cycle_id is not None:
        state["evaluation"] = workflows.evaluate_thresholds(db, cycle_id=cycle_id)
    return templates.TemplateResponse(request, "dashboard.html", {"state": state})


# ---------------------------------------------------------------------------
# Slice 02 — Household & Provider Settings (FR-07, EC-44, EC-45)
# Presentation/view composition ONLY; no domain rules; no direct DB access;
# cross-module coordination delegated to application-workflows/ (ADR-006/007).
# ---------------------------------------------------------------------------

@app.get("/settings", response_class=HTMLResponse)
def household_settings_page(request: Request) -> HTMLResponse:
    """Render Household & Provider Settings; saved values pre-populate the form."""

    state = workflows.get_household_settings(_db_path())
    return templates.TemplateResponse(request, "settings.html", {"state": state})


@app.post("/settings")
async def save_household_settings(request: Request) -> RedirectResponse:
    """Persist household label + optional provider selection, then reload (PRG).

    Parses ``application/x-www-form-urlencoded`` body with the stdlib (no extra
    form-parsing dependency). Blank household label allowed; blank provider
    clears selection; unknown provider rejected by the module (no partial
    save). No domain logic here.
    """

    raw_body = (await request.body()).decode("utf-8")
    form = parse_qs(raw_body, keep_blank_values=True)
    household_label = form.get("household_label", [""])[0]
    provider_raw = form.get("provider_id", [""])[0]
    normalized_provider = provider_raw.strip() or None
    workflows.save_household_settings(
        _db_path(),
        household_label=household_label,
        provider_id=normalized_provider,
    )
    return RedirectResponse(url="/settings", status_code=303)


# ---------------------------------------------------------------------------
# Slice 03 — Billing-Cycle & Meter Baseline Configuration and New-Cycle Reset
# Presentation/view composition ONLY; no domain rules; no direct DB access;
# coordination delegated to application-workflows/ (ADR-006/007). Reading
# entry + actual consumption = Slice 04; nothing reading-related carried over.
# ---------------------------------------------------------------------------

def _first(form: dict, key: str) -> str:
    return form.get(key, [""])[0].strip()


@app.get("/cycles", response_class=HTMLResponse)
def billing_cycle_page(request: Request) -> HTMLResponse:
    """Billing Cycle Setup; lists cycles + active; pre-populated saved household/provider."""

    state = workflows.get_household_settings(_db_path())
    active = workflows.get_active_billing_cycle(_db_path())
    cycles = workflows.list_billing_cycles(_db_path())
    return templates.TemplateResponse(
        request,
        "cycles.html",
        {"household": state, "active": active, "cycles": cycles},
    )


@app.post("/cycles")
async def create_billing_cycle_route(request: Request) -> RedirectResponse:
    """Create a billing cycle (+ fresh meter baseline). No domain logic here."""

    form = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
    workflows.create_billing_cycle(
        _db_path(),
        cycle_label=_first(form, "cycle_label") or None,
        start_date=_first(form, "start_date"),
        end_date=_first(form, "end_date"),
        meter_id=_first(form, "meter_id"),
        opening_reading=_first(form, "opening_reading"),
        baseline_date=_first(form, "baseline_date"),
    )
    return RedirectResponse(url="/cycles", status_code=303)


@app.post("/cycles/start-new")
async def start_new_cycle_route(request: Request) -> RedirectResponse:
    """Start a NEW cycle: archive previous, fresh baseline, reset warnings (BR-09/BR-18). No domain logic here."""

    form = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
    workflows.start_new_cycle(
        _db_path(),
        cycle_label=_first(form, "cycle_label") or None,
        start_date=_first(form, "start_date"),
        end_date=_first(form, "end_date"),
        meter_id=_first(form, "meter_id"),
        opening_reading=_first(form, "opening_reading"),
        baseline_date=_first(form, "baseline_date"),
    )
    return RedirectResponse(url="/cycles", status_code=303)


# Slice 05: local reference-only bill-image attachments served read-only.
ATTACHMENTS_DIR = ROOT / "data" / "attachments"
ATTACHMENTS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/attachments", StaticFiles(directory=str(ATTACHMENTS_DIR), check_dir=False), name="attachments")


# ---------------------------------------------------------------------------
# Slice 04 — Manual Meter-Reading Entry + Reading History (CON-03)
# Presentation/view composition ONLY; no domain rules; no direct DB; no SQL;
# validation + accepted readings + actual consumption (D-19) are owned by
# Reading Management via application-workflows/ (ADR-006/007); NOT derived here.
# ---------------------------------------------------------------------------

@app.get("/readings", response_class=HTMLResponse)
def readings_page(request: Request) -> HTMLResponse:
    """Manual Reading Entry + Reading History; Entered Meter Readings (CON-03); actual vs not-forecast."""

    active = workflows.get_active_billing_cycle(_db_path())
    cycle_id = active["cycle"]["cycle_id"] if active else None
    history = workflows.get_reading_history(_db_path(), cycle_id=cycle_id)
    consumption = workflows.get_actual_cycle_to_date_consumption(_db_path(), cycle_id=cycle_id)
    attachments = workflows.get_reading_attachments(_db_path(), cycle_id=cycle_id)
    attachments_by_reading: dict[str, list] = {}
    for a in attachments:
        attachments_by_reading.setdefault(a["reading_id"], []).append(a)
    pending = workflows.get_pending_readings(_db_path(), cycle_id=cycle_id)
    return templates.TemplateResponse(
        request, "readings.html",
        {"active": active, "history": history, "consumption": consumption,
         "attachments_by_reading": attachments_by_reading, "pending": pending},
    )


# ---------------------------------------------------------------------------
# Slice 06 — Lower-Reading Flagging & Confirmed Meter Replacement (BR-07(b), BR-10)
# Presentation ONLY; no domain rules; no direct DB; coordination via workflows.
# Nothing auto-chosen; two explicit resolutions + proactive replacement.
# ---------------------------------------------------------------------------

@app.post("/readings/{reading_id}/correct-typo")
async def correct_typo_route(reading_id: str, request: Request) -> RedirectResponse:
    """Correct Typo: re-validate corrected number; original pending discarded. No domain logic."""

    raw = await request.body()
    content_type = request.headers.get("content-type", "")
    if content_type.lower().startswith("multipart/form-data"):
        fields, _files = _parse_multipart(content_type, raw)
        corrected_value = _firstf(fields, "corrected_value")
        corrected_date = _firstf(fields, "corrected_date") or None
    else:
        form = parse_qs(raw.decode("utf-8"), keep_blank_values=True)
        corrected_value = _first(form, "corrected_value")
        corrected_date = _first(form, "corrected_date") or None
    workflows.resolve_pending_correction(
        _db_path(), pending_reading_id=reading_id, corrected_value=corrected_value, corrected_date=corrected_date,
    )
    return RedirectResponse(url="/readings", status_code=303)


@app.post("/readings/{reading_id}/confirm-replacement")
async def confirm_replacement_route(reading_id: str, request: Request) -> RedirectResponse:
    """Confirm Meter Replacement for a pending lower reading: separate baseline; old preserved. No domain logic."""

    raw = await request.body()
    content_type = request.headers.get("content-type", "")
    if content_type.lower().startswith("multipart/form-data"):
        fields, _files = _parse_multipart(content_type, raw)
        f = lambda k: _firstf(fields, k)
    else:
        form = parse_qs(raw.decode("utf-8"), keep_blank_values=True)
        f = lambda k: _first(form, k)
    workflows.confirm_meter_replacement(
        _db_path(),
        pending_reading_id=reading_id,
        replacement_date=f("replacement_date"),
        new_meter_id=f("new_meter_id"),
        opening_reading=f("opening_reading"),
    )
    return RedirectResponse(url="/readings", status_code=303)


# ---------------------------------------------------------------------------
# Slice 07 — Core Forecasting Engine + Atomic History Handoff (ADR-008)
# Presentation ONLY; no domain rules; no DB; no calculation here; nothing invented.
# Forecasting Engine calculates; app-workflows coordinates atomic handoff;
# History Management preserves; confidence Low; estimate not actual; no real-time.
# ---------------------------------------------------------------------------

@app.get("/forecast", response_class=HTMLResponse)
def forecast_page(request: Request) -> HTMLResponse:
    """Display current forecast (recalculated on demand) + history + change explanation + Low confidence + not-actual."""

    _combined = workflows.recalculate_forecast_and_evaluate_thresholds(_db_path())  # Slice 7 recalc + ADR-008 + Slice 9 evaluate (FR-03.1); no scheduler
    result = _combined["forecast"]  # recalculate on request; no scheduler
    threshold_evaluation = _combined["threshold_evaluation"]
    cycle_id = result.get("cycle_id")
    active = workflows.get_active_billing_cycle(_db_path())
    if cycle_id is None and active:
        cycle_id = active["cycle"]["cycle_id"]
    history = workflows.get_forecast_history(_db_path(), cycle_id=cycle_id)
    current = workflows.get_current_forecast(_db_path(), cycle_id=cycle_id)
    freshness = workflows.get_forecast_with_freshness(_db_path(), cycle_id=cycle_id)  # Slice 08 on-demand; no scheduler
    return templates.TemplateResponse(
        request, "forecast.html",
        {"result": result, "current": current, "history": history, "active": active, "freshness": freshness, "threshold_evaluation": threshold_evaluation},
    )


# ---------------------------------------------------------------------------
# Slice 09 — Thresholds & In-App Warnings (FR-03; BR-01–BR-05/13–15/18/20)
# Presentation ONLY; no domain rules; no DB; no evaluation here; in-app only;
# Threshold Management owns config + state; app-workflows coordinates; no scenario.
# ---------------------------------------------------------------------------

@app.get("/thresholds", response_class=HTMLResponse)
def thresholds_page(request: Request) -> HTMLResponse:
    """Threshold settings + current in-app warnings; consolidated; persistent mandatory 200; no external."""

    db = _db_path()
    active = workflows.get_active_billing_cycle(db)
    cycle_id = active["cycle"]["cycle_id"] if active else None
    thresholds = workflows.list_thresholds(db)
    evaluation = None
    if cycle_id is not None:
        evaluation = workflows.evaluate_thresholds(db, cycle_id=cycle_id)
    return templates.TemplateResponse(
        request, "thresholds.html",
        {"thresholds": thresholds, "cycle_id": cycle_id, "evaluation": evaluation},
    )


@app.post("/thresholds")
async def add_threshold_route(request: Request) -> RedirectResponse:
    """Add custom threshold; rejects invalid/duplicate upstream; re-evaluate; no domain logic."""

    raw = await request.body()
    form = parse_qs(raw.decode("utf-8"), keep_blank_values=True)
    workflows.add_custom_threshold(_db_path(), _first(form, "value"))
    return RedirectResponse(url="/thresholds", status_code=303)


@app.post("/thresholds/remove")
async def remove_threshold_route(request: Request) -> RedirectResponse:
    """Remove a custom threshold; protected defaults and mandatory 200 rejected upstream."""

    form = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
    workflows.remove_custom_threshold(_db_path(), _first(form, "threshold_id"))
    return RedirectResponse(url="/thresholds", status_code=303)


# ---------------------------------------------------------------------------
# Slice 10 — Appliances + Separate What-If Scenario Simulator (FR-02; BR-16/17)
# Presentation ONLY; no domain rules; no DB; no calc here; scenario-only;
# Typical-Use vs What-If distinct; normal forecast + readings + warnings unchanged.
# ---------------------------------------------------------------------------

@app.get("/appliances", response_class=HTMLResponse)
def appliances_page(request: Request) -> HTMLResponse:
    appliances = workflows.list_appliances(_db_path())
    limitations = workflows.get_appliance_limitations(_db_path())
    return templates.TemplateResponse(request, "appliances.html", {"appliances": appliances, "limitations": limitations})


@app.post("/appliances")
async def add_appliance_route(request: Request) -> RedirectResponse:
    form = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
    workflows.add_appliance(_db_path(), name=_first(form, "name"),
                            wattage_w=_first(form, "wattage_w") or None,
                            estimated_daily_kwh=_first(form, "estimated_daily_kwh") or None,
                            typical_daily_hours=_first(form, "typical_daily_hours") or None)
    return RedirectResponse(url="/appliances", status_code=303)


@app.post("/appliances/{appliance_id}/remove")
async def remove_appliance_route(appliance_id: str) -> RedirectResponse:
    workflows.remove_appliance(_db_path(), appliance_id)
    return RedirectResponse(url="/appliances", status_code=303)


@app.get("/scenarios", response_class=HTMLResponse)
def scenarios_page(request: Request) -> HTMLResponse:
    """What-If Simulator: Typical-Use vs What-If distinct; scenario-only; normal unchanged."""
    db = _db_path()
    active = workflows.get_active_billing_cycle(db)
    cycle_id = active["cycle"]["cycle_id"] if active else None
    typical = workflows.get_typical_use_forecast(db, cycle_id=cycle_id)
    scenarios = workflows.list_scenarios(db)
    appliances = workflows.list_appliances(db)
    limitations = workflows.get_appliance_limitations(db)
    return templates.TemplateResponse(request, "scenarios.html", {
        "typical": typical, "scenarios": scenarios, "appliances": appliances,
        "limitations": limitations, "cycle_id": cycle_id,
    })


@app.post("/scenarios")
async def create_scenario_route(request: Request) -> RedirectResponse:
    """Create what-if scenario with planned usage limit; scenario-only; no normal change; no appliance control."""
    form = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
    appliance_id = _first(form, "appliance_id") or None
    hours = _first(form, "planned_daily_hours")
    planned = []
    if appliance_id:
        planned = [{"appliance_id": appliance_id, "planned_daily_hours": hours or None}]
    active = workflows.get_active_billing_cycle(_db_path())
    cycle_id = active["cycle"]["cycle_id"] if active else None
    workflows.create_scenario(_db_path(), name=_first(form, "name") or "What-If", planned_limits=planned, cycle_id=cycle_id, save_result=True)
    return RedirectResponse(url="/scenarios", status_code=303)


# ---------------------------------------------------------------------------
# Slice 11 — Consumption Guidance + Verified Billing Information (FR-08, FR-14)
# Presentation ONLY; no domain rules; no DB; no computation; Guidance stateless;
# billing verified-only + disclosure; no claims; no invented; no external.
# ---------------------------------------------------------------------------

@app.get("/guidance", response_class=HTMLResponse)
def guidance_page(request: Request) -> HTMLResponse:
    db = _db_path()
    active = workflows.get_active_billing_cycle(db)
    cycle_id = active["cycle"]["cycle_id"] if active else None
    guidance = workflows.get_consumption_guidance(db, cycle_id=cycle_id)
    return templates.TemplateResponse(request, "guidance.html", {"guidance": guidance})


@app.get("/billing", response_class=HTMLResponse)
def billing_page(request: Request) -> HTMLResponse:
    db = _db_path()
    settings = workflows.get_household_settings(db)
    billing = workflows.get_billing_explanation(db)
    return templates.TemplateResponse(request, "billing.html", {"settings": settings, "billing": billing})


# ---------------------------------------------------------------------------
# Slice 12 — Monthly Electricity Consumption Target & Actual Progress (FR-17)
# Presentation ONLY; no domain rules; no DB; arithmetic owned by Reading;
# target owned by Household (D-16; NOT Threshold); actual recorded only, never
# forecast; no target-based alerts; no change to mandatory 200 / warnings.
# ---------------------------------------------------------------------------

@app.get("/target", response_class=HTMLResponse)
def target_page(request: Request) -> HTMLResponse:
    """Target Progress card labeled Recorded to Date; hidden when no target; no alerts."""
    progress = workflows.get_target_progress(_db_path())
    return templates.TemplateResponse(request, "target.html", {"progress": progress, "target": workflows.get_monthly_target(_db_path())})


@app.post("/target")
async def set_target_route(request: Request) -> RedirectResponse:
    form = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
    workflows.set_monthly_target(_db_path(), _first(form, "monthly_target"))
    return RedirectResponse(url="/target", status_code=303)


@app.post("/target/clear")
async def clear_target_route() -> RedirectResponse:
    workflows.clear_monthly_target(_db_path())
    return RedirectResponse(url="/target", status_code=303)


# ---------------------------------------------------------------------------
# Slice 13 — On-Demand Historical Data CSV Export (FR-16; D-20–D-22; D-27; AC-16)
# Presentation ONLY; read-only; generated on demand; NOT stored; no DB writes;
# no mutation; text/csv + Content-Disposition attachment; no current forecast.
# ---------------------------------------------------------------------------

@app.get("/export/history.csv")
def export_history_csv_route() -> "Response":
    """Export History (CSV): exact header; one row per reading/historical forecast; empty N/A; all history; current excluded; read-only."""

    from fastapi.responses import Response
    csv_text = workflows.export_history_csv(_db_path())
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="history.csv"'},
    )


# ---------------------------------------------------------------------------
# Slice 14 — On-Demand Printable Monthly Consumption Report (FR-18; D-23–D-27;
# D-30; AC-18). Presentation ONLY; read-only; no domain rules; no DB writes;
# generated on demand; not stored; print-ready @media print; Print Report ->
# window.print(); no PDF/file; actual vs forecast distinct; no invented.
# ---------------------------------------------------------------------------

@app.get("/reports/monthly", response_class=HTMLResponse)
def monthly_report_page(request: Request, cycle_id: str | None = None) -> HTMLResponse:
    report = workflows.get_monthly_report(_db_path(), cycle_id=cycle_id)
    return templates.TemplateResponse(request, "monthly_report.html", {"report": report})


@app.post("/meter-replacement")
async def declare_replacement_route(request: Request) -> RedirectResponse:
    """Proactive Declare Meter Replacement (EC-48), even when reading not lower. Separate baseline. No domain logic."""

    raw = await request.body()
    content_type = request.headers.get("content-type", "")
    if content_type.lower().startswith("multipart/form-data"):
        fields, _files = _parse_multipart(content_type, raw)
        f = lambda k: _firstf(fields, k)
    else:
        form = parse_qs(raw.decode("utf-8"), keep_blank_values=True)
        f = lambda k: _first(form, k)
    workflows.declare_meter_replacement(
        _db_path(),
        replacement_date=f("replacement_date"),
        new_meter_id=f("new_meter_id"),
        opening_reading=f("opening_reading"),
    )
    return RedirectResponse(url="/readings", status_code=303)


def _parse_multipart(content_type: str, raw: bytes):
    """Parse multipart/form-data with the STDLIB (no extra dependency). Transport only; no domain rule.

    Returns (fields, files). files[name] = (filename, content_type, payload_bytes).
    """
    from email.parser import BytesParser
    from email.policy import default as _email_policy

    header = f"Content-Type: {content_type}\r\n\r\n".encode("utf-8")
    msg = BytesParser(policy=_email_policy).parsebytes(header + raw)
    fields: dict[str, list[str]] = {}
    files: dict[str, tuple[str, str, bytes]] = {}
    if msg.is_multipart():
        for part in msg.iter_parts():
            if part.is_multipart():
                continue
            name = part.get_param("name", header="content-disposition")
            if name is None:
                continue
            filename = part.get_filename()
            payload = part.get_payload(decode=True) or b""
            if filename is not None:
                files[name] = (filename, part.get_content_type(), payload)
            else:
                charset = part.get_content_charset() or "utf-8"
                fields.setdefault(name, []).append(payload.decode(charset, errors="replace"))
    return fields, files


def _firstf(fields: dict, key: str) -> str:
    vals = fields.get(key) or [""]
    return vals[0].strip()


@app.post("/readings")
async def submit_reading_route(request: Request) -> RedirectResponse:
    """Slice 04 manual reading + Slice 05 OPTIONAL reference-only bill image.

    No domain logic here; rejected invalid -> 400 (nothing persisted); reading
    value + reading date required manually even if an image is attached (EC-11,
    EC-42); no OCR/extraction/auto-fill/image-based validation (BR-19, CON-05).
    Supports urlencoded (no image) + multipart (optional image). NOT derived here.
    """

    raw = await request.body()
    content_type = request.headers.get("content-type", "")

    image = None
    if content_type.lower().startswith("multipart/form-data"):
        fields, files = _parse_multipart(content_type, raw)
        reading_value = _firstf(fields, "reading_value")
        reading_date = _firstf(fields, "reading_date")
        meter_id = _firstf(fields, "meter_id") or None
        note = _firstf(fields, "note") or None
        if "bill_image" in files:
            filename, ctype, payload = files["bill_image"]
            if filename.strip() and len(payload) > 0:  # empty file input = no image attached
                image = {"filename": filename, "content_type": ctype, "data": payload}
    else:
        form = parse_qs(raw.decode("utf-8"), keep_blank_values=True)
        reading_value = _first(form, "reading_value")
        reading_date = _first(form, "reading_date")
        meter_id = _first(form, "meter_id") or None
        note = _first(form, "note") or None

    workflows.submit_reading_with_optional_image(
        _db_path(),
        reading_value=reading_value,
        reading_date=reading_date,
        meter_id=meter_id,
        note=note,
        image=image,
        attachments_dir=str(ATTACHMENTS_DIR),
    )
    return RedirectResponse(url="/readings", status_code=303)
