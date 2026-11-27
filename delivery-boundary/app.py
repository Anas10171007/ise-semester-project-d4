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
    """Root dashboard.

    Initializes SQLite tables (idempotent) and confirms all 10 domain modules
    are wired in-process, via Application Workflows.
    """

    state = workflows.get_root_dashboard_state(_db_path())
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
    return templates.TemplateResponse(
        request, "readings.html",
        {"active": active, "history": history, "consumption": consumption},
    )


@app.post("/readings")
async def submit_reading_route(request: Request) -> RedirectResponse:
    """Submit a manual reading. No domain logic here; rejected invalid -> 400 (nothing persisted)."""

    form = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
    workflows.submit_reading(
        _db_path(),
        reading_value=_first(form, "reading_value"),
        reading_date=_first(form, "reading_date"),
        meter_id=_first(form, "meter_id") or None,
        note=_first(form, "note") or None,
    )
    return RedirectResponse(url="/readings", status_code=303)
