"""Domain modules for the Household Electricity Consumption Forecasting Application.

Modular Monolith (ADR-001, ADR-002). Ten domain modules live under ``modules/``.
Cross-module access is allowed ONLY through each module's published interface
(``modules/<name>/published-interface/interface.py``); a module's ``internal/``
code and owned data are never accessed by other modules (ADR-004).

Slice 01 scaffold: structure + stubs only. No domain logic is implemented yet.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

# The ten approved domain modules (architecture.md §5, ADR-002, D-14).
# application-workflows/ and delivery-boundary/ are supporting areas,
# NOT domain modules and NOT counted here.
MODULE_NAMES: tuple[str, ...] = (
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

EXPECTED_MODULE_COUNT = len(MODULE_NAMES)  # 10

PUBLISHED_INTERFACE_DIRNAME = "published-interface"
PUBLISHED_INTERFACE_FILENAME = "interface.py"
INTERNAL_DIRNAME = "internal"


def _load_published_interface(module_name: str, package_dir: Path):
    """Load ``published-interface/interface.py`` for a module.

    The ``published-interface/`` directory name contains a hyphen, which is not a
    valid Python identifier, so the interface file is loaded via importlib and
    registered as ``modules.<name>.published_interface``. This keeps the approved
    directory layout (checklist Slice 01 / D-14) while exposing a stable import.
    """

    interface_path = package_dir / PUBLISHED_INTERFACE_DIRNAME / PUBLISHED_INTERFACE_FILENAME
    full_name = f"{module_name}.published_interface"
    spec = importlib.util.spec_from_file_location(full_name, interface_path)
    if spec is None or spec.loader is None:  # pragma: no cover - defensive
        raise ImportError(f"Cannot load published interface at {interface_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = module
    spec.loader.exec_module(module)
    return module


def get_module_interface(module_name: str):
    """Return the published interface of a domain module by name.

    Raises ``KeyError`` for unknown modules. Never exposes ``internal/``.
    """

    if module_name not in MODULE_NAMES:
        raise KeyError(
            f"Unknown module {module_name!r}; approved modules: {list(MODULE_NAMES)}"
        )
    package = importlib.import_module(f"modules.{module_name}")
    return package.interface
