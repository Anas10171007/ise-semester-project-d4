"""Shared pytest fixtures. Makes project areas importable for tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DELIVERY_BOUNDARY = ROOT / "delivery-boundary"
APPLICATION_WORKFLOWS = ROOT / "application-workflows"

for _p in (str(ROOT), str(DELIVERY_BOUNDARY), str(APPLICATION_WORKFLOWS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


@pytest.fixture()
def project_root() -> Path:
    return ROOT


@pytest.fixture()
def tmp_db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"
