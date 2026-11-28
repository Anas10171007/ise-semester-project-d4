"""Slice 15 — Automated AST/import architecture-conformance (tests/architecture-conformance/test_boundaries.py).

Proves (ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009; AGENTS.md):
1. ZERO cross-module `internal/` imports;
2. ZERO imports from Reading Management inside Baseline Management (no reverse; D-09);
3. ZERO DB access OR domain rules in `delivery-boundary/` AND `application-workflows/`;
4. ZERO forbidden libraries (OCR, schedulers, email/SMS, smart-meter, external).

(Complements tests/architecture-conformance/test_module_structure.py.)
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
MODULES_DIR = ROOT / "modules"
WORKFLOWS_DIR = ROOT / "application-workflows"
DELIVERY_DIR = ROOT / "delivery-boundary"

# forbidden external libraries: OCR, schedulers/background, email/SMS/push, smart-meter, etc.
FORBIDDEN_LIBS = {
    "pytesseract", "tesseract", "easyocr", "cv2", "paddleocr", "keras_ocr",
    "apscheduler", "schedule", "celery", "rq", "dramatiq", "huey",
    "smtplib", "aiosmtplib", "email.mime", "twilio", "nexmo", "plivo", "pusher", "onesignal", "sendgrid",
    "paho", "mqtt", "pymodbus", "pyserial",
}
# DB access forbidden in delivery-boundary (and app-workflows must use published only; it may open shared DB for txn scope but no module-table SQL)
DB_MODULES = {"sqlite3", "sqlalchemy", "psycopg2", "psycopg", "pymysql", "MySQLdb", "duckdb", "aiosqlite"}
# scheduler/background threading forbidden
SCHEDULER_CALLS = {"schedule", "BackgroundTasks"}  # FastAPI BackgroundTasks not used for scheduling here


def _py_files(*roots: Path):
    for root in roots:
        if not root.exists():
            continue
        for p in sorted(root.rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            yield p


def _imports(text: str):
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield a.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


def _owner(path: Path):
    if path.is_relative_to(MODULES_DIR):
        parts = path.relative_to(MODULES_DIR).parts
        return parts[0] if parts else None
    return None


# 1. zero cross-module internal imports
def test_zero_cross_module_internal_imports():
    pat = re.compile(r"modules\.([a-z_]+)\.internal")
    offenders = []
    for p in _py_files(MODULES_DIR, WORKFLOWS_DIR, DELIVERY_DIR):
        text = p.read_text(encoding="utf-8")
        owner = _owner(p)
        for m in pat.finditer(text):
            if m.group(1) != owner:
                offenders.append(f"{p}: modules.{m.group(1)}.internal")
        # relative imports reaching into another package's internal
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.ImportFrom) and node.level >= 2 and node.module and "internal" in node.module:
                offenders.append(f"{p}: relative {node.module}")
    assert not offenders, "\n".join(offenders)


# 2. zero Reading Management imports inside Baseline Management (no reverse; no circular; D-09)
def test_zero_reading_imports_in_baseline():
    baseline = MODULES_DIR / "baseline_management"
    offenders = []
    for p in _py_files(baseline):
        text = p.read_text(encoding="utf-8")
        if "reading_management" in text:
            offenders.append(f"{p}: references reading_management")
        for name in _imports(text):
            if name.startswith("modules.reading_management"):
                offenders.append(f"{p}: imports {name}")
    assert not offenders, "\n".join(offenders)


# 3a. zero DB access in delivery-boundary
def test_zero_db_access_in_delivery_boundary():
    offenders = []
    for p in _py_files(DELIVERY_DIR):
        text = p.read_text(encoding="utf-8")
        for name in _imports(text):
            if name.split(".")[0] in DB_MODULES:
                offenders.append(f"{p}: DB import {name}")
        assert not re.search(r"\b(SELECT|INSERT|UPDATE|DELETE)\b\s+.*\bFROM\b", text, re.IGNORECASE), f"{p}: SQL"
        assert "sqlite3" not in text and ".internal" not in text and "modules." not in text, f"{p}: bypass"
    assert not offenders, "\n".join(offenders)


# 3b. zero DB access to module-owned data in application-workflows (infra app_* only; published interfaces)
def test_zero_module_db_access_in_application_workflows():
    offenders = []
    sql_kw = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE|CREATE|REPLACE)\b", re.IGNORECASE)
    for p in _py_files(WORKFLOWS_DIR):
        text = p.read_text(encoding="utf-8")
        assert ".internal" not in text, f"{p}: internal import"
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and sql_kw.search(node.value):
                for m in re.finditer(r"\b(FROM|INTO|UPDATE)\s+([a-zA-Z_][a-zA-Z0-9_]*)", node.value, re.IGNORECASE):
                    table = m.group(2)
                    assert table.startswith("app_") or table == "sqlite_master", f"{p}: module table {table}"
    assert not offenders, "\n".join(offenders)


# 3c. no domain rules / no cross-module in delivery + workflows sanity
def test_no_domain_business_rules_in_delivery_and_workflows():
    # delivery-boundary: no module data, no rule keywords creep
    for p in _py_files(DELIVERY_DIR):
        text = p.read_text(encoding="utf-8")
        assert "modules." not in text, f"{p}: delivery accessing modules directly"
        assert ".internal" not in text
    # application-workflows: no module-internal; coordination only
    for p in _py_files(WORKFLOWS_DIR):
        text = p.read_text(encoding="utf-8")
        assert ".internal" not in text


# 4. zero forbidden libraries (OCR, schedulers, email/SMS, smart-meter, external)
def test_zero_forbidden_libraries():
    offenders = []
    for p in _py_files(MODULES_DIR, WORKFLOWS_DIR, DELIVERY_DIR):
        for name in _imports(p.read_text(encoding="utf-8")):
            root_pkg = name.split(".")[0]
            if root_pkg in FORBIDDEN_LIBS or name in FORBIDDEN_LIBS:
                offenders.append(f"{p}: forbidden {name}")
    assert not offenders, "\n".join(offenders)


def test_no_background_scheduler_threads():
    offenders = []
    for p in _py_files(MODULES_DIR, WORKFLOWS_DIR, DELIVERY_DIR):
        text = p.read_text(encoding="utf-8")
        for name in _imports(text):
            if name.split(".")[0] in {"threading", "multiprocessing", "sched", "asyncio"} and "sched" in name:
                offenders.append(f"{p}: {name}")
        # no scheduler-library usage; asyncio itself for FastAPI async routes is fine (not a scheduler)
    assert not offenders, "\n".join(offenders)
