"""Published interface — Billing Information.

Cross-module access goes through this file only; ``internal/`` is private.
Owns selected electricity provider information and verified tariff information;
billing explanations. Billing explanations require applicable VERIFIED
information; missing/outdated/unverified/unsupported coverage is disclosed; no
universal provider coverage or bill-amount/protected-status claims (BR-11,
CON-08, CON-10). Forecasting must NOT depend on tariff availability (FR-08.3).

Slice 02 adds provider profile storage: catalog of Pakistani residential
provider NAMES for selection + a single selected-provider profile.
- provider selection is OPTIONAL; not required for forecasting;
- provider NAME in catalog != verified tariff/eligibility (coverage_verified=0);
- NO verified tariff rules are created in Slice 02; tariff_verification_status
  is always 'unverified';
- EC-45: changing the selected provider CLEARS prior provider-specific tariff
  verification status so old-provider rules are never applied to the new one.
Verified tariff dataset is Slice 11. NOT added here.
"""

from __future__ import annotations

import sqlite3

from modules.billing_information.internal import repository as _repo

MODULE_NAME = "billing_information"
DISPLAY_NAME = "Billing Information"

RESPONSIBILITY = (
    "Selected provider information and verified tariff information; billing "
    "explanations only when applicable information is verified; disclose "
    "missing/outdated/unverified; forecasting independent of tariffs."
)

OWNED_TABLES: tuple[str, ...] = (_repo.CATALOG_TABLE, _repo.PROFILE_TABLE, _repo.TARIFF_TABLE)
PERSISTENCE_STATUS = (
    "Slice 02: owns billing_provider_catalog + billing_provider_profile; "
    "provider selection only; no verified tariffs; verification cleared on change."
)

PAKISTANI_RESIDENTIAL_PROVIDERS = _repo.PAKISTANI_RESIDENTIAL_PROVIDERS
OTHER_UNLISTED_PROVIDER_ID = _repo.OTHER_UNLISTED_PROVIDER_ID
OTHER_UNLISTED_PROVIDER_NAME = _repo.OTHER_UNLISTED_PROVIDER_NAME
TARIFF_VERIFICATION_UNVERIFIED = _repo.TARIFF_VERIFICATION_UNVERIFIED


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create/upgrade module-owned tables; seed provider catalog. Idempotent."""

    _repo.initialize_schema(connection)


def list_provider_catalog(connection: sqlite3.Connection) -> list[dict]:
    """List selectable providers. NOT a claim of tariff/eligibility verification."""

    return _repo.list_provider_catalog(connection)


def get_selected_provider(connection: sqlite3.Connection) -> dict | None:
    """Return currently selected provider + verification status, or None."""

    return _repo.get_selected_provider(connection)


def get_provider_verification(connection: sqlite3.Connection) -> dict:
    """Return provider-specific tariff verification state (always unverified in Slice 02)."""

    return _repo.get_provider_verification(connection)


def set_selected_provider(connection: sqlite3.Connection, provider_id: str | None) -> dict | None:
    """Set/clear selected provider. EC-45 clears verification on actual change."""

    return _repo.set_selected_provider(connection, provider_id)


def clear_provider_verification(connection: sqlite3.Connection) -> None:
    """EC-45: clear any prior provider-specific tariff verification status."""

    _repo.clear_provider_verification(connection)


def list_tariffs(connection: sqlite3.Connection, *, provider_id: str | None = None) -> list[dict]:
    return _repo.list_tariffs(connection, provider_id=provider_id)


def add_verified_tariff(connection: sqlite3.Connection, **fields) -> dict:
    """Add verified applicable provider tariff WITH source_reference + verified_at; nothing invented."""

    return _repo.add_verified_tariff(connection, **fields)


def get_verified_tariffs(connection: sqlite3.Connection, *, provider_id: str) -> list[dict]:
    return _repo.get_verified_tariffs(connection, provider_id=provider_id)


def get_billing_explanation(connection: sqlite3.Connection, *, provider_id: str | None = None) -> dict:
    """FR-08/BR-11 verified-only billing explanation + disclosure; no claims; no invented; forecasting independent."""

    return _repo.get_billing_explanation(connection, provider_id=provider_id)


def status() -> dict:
    """Report in-process wiring status. Contains no domain data."""

    return {
        "module": MODULE_NAME,
        "display_name": DISPLAY_NAME,
        "wired_in_process": True,
        "published_interface": "modules.billing_information.published-interface/interface.py",
        "owned_tables": list(OWNED_TABLES),
        "slice01_scaffold": False,
        "slice02_implemented": True,
    }
