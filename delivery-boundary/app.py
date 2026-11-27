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

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import HTMLResponse  # noqa: E402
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


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    """Root dashboard.

    Initializes SQLite tables (idempotent) and confirms all 10 domain modules
    are wired in-process, via Application Workflows.
    """

    state = workflows.get_root_dashboard_state(_db_path())
    return templates.TemplateResponse(request, "dashboard.html", {"state": state})
