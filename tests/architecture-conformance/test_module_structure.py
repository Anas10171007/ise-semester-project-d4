"""Slice 01 architecture-conformance subset (full boundary suite reserved for Slice 15).

Proves structural rules from AGENTS.md / architecture.md / ADR-001–ADR-009:
- every domain module has README.md + published-interface/interface.py + internal/;
- exactly ten domain modules; supporting areas not counted;
- no cross-module imports of another module's ``internal/``;
- Baseline Management has no reverse dependency on Reading Management;
- no DB access in delivery-boundary/; no direct DB access in application-workflows
  infra aside from coordinating... (Slice 01: delivery-boundary must not use sqlite3);
- no forbidden libraries (OCR, schedulers, SMS/email/push);
- ADR-009 exists, locks the stack, and documents >=2 rejected alternatives + trade-offs.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
MODULES_DIR = ROOT / "modules"
WORKFLOWS_DIR = ROOT / "application-workflows"
DELIVERY_DIR = ROOT / "delivery-boundary"

MODULE_NAMES = (
    "household_management",
    "reading_management",
    "baseline_management",
    "forecasting_engine",
    "threshold_management",
    "appliance_management",
    "scenario_management",
    "billing_information",
    "history_management",
    "guidance_management",
)

FORBIDDEN_IMPORT_ROOTS = {
    # OCR / image extraction
    "pytesseract", "tesseract", "easyocr", "cv2", "paddleocr",
    # schedulers / background jobs
    "apscheduler", "schedule", "celery", "rq", "dramatiq",
    # SMS / email / push
    "twilio", "smtplib", "aiosmtplib", "nexmo", "plivo", "pusher", "onesignal",
    # smart-meter / external integrations
    "paho", "mqtt",
}


def _iter_python_files(*roots: Path):
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            yield path


def test_all_ten_modules_have_required_structure():
    actual = sorted(p.name for p in MODULES_DIR.iterdir() if p.is_dir() and not p.name.startswith("__"))
    assert actual == sorted(MODULE_NAMES), actual
    for name in MODULE_NAMES:
        module_dir = MODULES_DIR / name
        assert (module_dir / "README.md").is_file(), f"{name}: missing README.md"
        assert (module_dir / "published-interface").is_dir(), f"{name}: missing published-interface/"
        assert (module_dir / "published-interface" / "interface.py").is_file(), (
            f"{name}: missing published-interface/interface.py"
        )
        assert (module_dir / "internal").is_dir(), f"{name}: missing internal/"


def test_application_workflows_and_delivery_boundary_are_not_modules():
    assert (WORKFLOWS_DIR).is_dir()
    assert (DELIVERY_DIR).is_dir()
    assert "application-workflows" not in MODULE_NAMES
    assert "delivery-boundary" not in MODULE_NAMES
    # no eleventh domain module hidden elsewhere under modules/
    assert len([p for p in MODULES_DIR.iterdir() if p.is_dir() and not p.name.startswith("__")]) == 10


def test_no_cross_module_internal_imports():
    # Static check: no file may import `modules.<other>.internal...`.
    pattern = re.compile(r"modules\.([a-z_]+)\.internal")
    offenders = []
    for path in _iter_python_files(MODULES_DIR, WORKFLOWS_DIR, DELIVERY_DIR):
        text = path.read_text(encoding="utf-8")
        # determine owning module (if any)
        owner = None
        if path.is_relative_to(MODULES_DIR):
            parts = path.relative_to(MODULES_DIR).parts
            if parts:
                owner = parts[0]
        for match in pattern.finditer(text):
            target = match.group(1)
            if target != owner:
                offenders.append(f"{path}: imports modules.{target}.internal")
        # also flag `from ..internal` style relative imports reaching into other packages
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.ImportFrom) and node.level >= 2 and node.module and "internal" in node.module:
                offenders.append(f"{path}: relative import reaching internal -> {node.module}")
    assert not offenders, "\n".join(offenders)


def test_baseline_management_has_no_reverse_dependency_on_reading_management():
    baseline_dir = MODULES_DIR / "baseline_management"
    for path in _iter_python_files(baseline_dir):
        text = path.read_text(encoding="utf-8")
        assert "reading_management" not in text, f"{path}: Baseline Management must not reference Reading Management"


def test_delivery_boundary_has_no_db_access_or_domain_rules():
    # Delivery Boundary must not touch SQLite, module internals, or modules
    # directly; cross-module coordination is delegated to Application Workflows.
    for path in _iter_python_files(DELIVERY_DIR):
        text = path.read_text(encoding="utf-8")
        assert "sqlite3" not in text, f"{path}: delivery-boundary must not access the database directly"
        assert ".internal" not in text, f"{path}: delivery-boundary must not import module internals"
        assert "modules." not in text, f"{path}: delivery-boundary must go through application-workflows"
        # no SQL keywords against module-owned data
        assert not re.search(r"\b(SELECT|INSERT|UPDATE|DELETE)\b\s+.*\bFROM\b", text, re.IGNORECASE), (
            f"{path}: delivery-boundary must not run SQL"
        )


def test_application_workflows_uses_published_interfaces_only():
    for path in _iter_python_files(WORKFLOWS_DIR):
        text = path.read_text(encoding="utf-8")
        assert ".internal" not in text, f"{path}: application-workflows must not import module internals"
        # must not query module-owned tables directly; infra app_* tables only.
        # scan SQL inside string literals only (not `from __future__` imports etc.);
        # only consider strings that actually look like SQL statements
        tree = ast.parse(text)
        sql_keyword = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE|CREATE|REPLACE)\b", re.IGNORECASE)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if not sql_keyword.search(node.value):
                    continue
                for match in re.finditer(r"\b(FROM|INTO|UPDATE)\s+([a-zA-Z_][a-zA-Z0-9_]*)", node.value, re.IGNORECASE):
                    table = match.group(2)
                    assert table.startswith("app_") or table == "sqlite_master", (
                        f"{path}: application-workflows touching non-infra table {table!r}"
                    )


def test_no_forbidden_libraries():
    offenders = []
    for path in _iter_python_files(MODULES_DIR, WORKFLOWS_DIR, DELIVERY_DIR, ROOT / "tests"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                root_pkg = name.split(".")[0]
                if root_pkg in FORBIDDEN_IMPORT_ROOTS or name in FORBIDDEN_IMPORT_ROOTS:
                    offenders.append(f"{path}: forbidden import {name}")
    assert not offenders, "\n".join(offenders)


def test_adr009_exists_locks_stack_and_documents_rejected_alternatives():
    adr = ROOT / "docs" / "adr" / "ADR-009-tech-stack-and-working-decisions.md"
    assert adr.is_file(), "ADR-009 missing"
    text = adr.read_text(encoding="utf-8")
    lowered = text.lower()
    # locked stack
    for token in ("python 3.11", "fastapi", "sqlite", "jinja2", "pytest"):
        assert token in lowered, f"ADR-009 missing stack token: {token}"
    # >=2 rejected alternatives
    assert lowered.count("rejected") >= 2 or len(re.findall(r"rejected alternative", lowered)) >= 2
    assert "alternative" in lowered
    assert "trade-off" in lowered or "tradeoff" in lowered
    # working-decisions ledger for OQ-01..OQ-24
    for oq in range(1, 25):
        assert f"OQ-{oq:02d}" in text, f"ADR-009 missing OQ-{oq:02d}"
    # honesty: OQs remain open / not validated
    assert "remain open" in lowered or "remains open" in lowered
    assert "not" in lowered and "validated" in lowered
