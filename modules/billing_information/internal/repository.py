"""Billing Information — internal persistence (PRIVATE).

Owns ``billing_provider_catalog`` + ``billing_provider_profile`` in the one
shared SQLite DB. Nothing outside this module may read/write these tables;
cross-module access goes through ``published-interface/interface.py``
(ADR-003, ADR-004).

Slice 02 stores ONLY provider-selection profile data. NO verified tariff rules
are created here. ``tariff_verification_status`` defaults to ``unverified`` and
is NEVER set to verified in Slice 02; ``coverage_verified`` is always 0.
Provider names in the catalog are NOT a claim of tariff verification or
universal provider coverage (BR-11, CON-10, OQ-01/OQ-02/OQ-13). Selecting a
provider is not required for forecasting (ADR-005, FR-08.3).

EC-45 (provider change): changing the selected provider (incl. to a different
provider, to "Other/Unlisted", or clearing selection) CLEARS any prior
provider-specific tariff verification status so old-provider tariff rules can
never be applied to the new provider. Re-saving the SAME provider does not
clear. (Nothing sets verified in Slice 02; clearing is enforced + tested.)
"""

from __future__ import annotations

import sqlite3

# Approved/listed Pakistani residential providers for SELECTION ONLY (checklist
# Slice 02; PRD CON-10 audience). Listing a name != verified tariff coverage.
PAKISTANI_RESIDENTIAL_PROVIDERS: tuple[str, ...] = (
    "IESCO", "LESCO", "K-Electric", "MEPCO", "FESCO",
    "PESCO", "HESCO", "SEPCO", "QESCO", "TESCO",
)
OTHER_UNLISTED_PROVIDER_ID = "other_unlisted"
OTHER_UNLISTED_PROVIDER_NAME = "Other/Unlisted"

CATALOG_TABLE = "billing_provider_catalog"
PROFILE_TABLE = "billing_provider_profile"
PROFILE_ID = 1

TARIFF_VERIFICATION_UNVERIFIED = "unverified"

_SCHEMA_CATALOG = f"""
CREATE TABLE IF NOT EXISTS {CATALOG_TABLE} (
    provider_id      TEXT PRIMARY KEY,
    provider_name    TEXT NOT NULL,
    is_listed        INTEGER NOT NULL DEFAULT 1 CHECK (is_listed IN (0, 1)),
    coverage_verified INTEGER NOT NULL DEFAULT 0 CHECK (coverage_verified IN (0, 1)),
    note             TEXT
)
"""

_SCHEMA_PROFILE = f"""
CREATE TABLE IF NOT EXISTS {PROFILE_TABLE} (
    profile_id             INTEGER PRIMARY KEY CHECK (profile_id = 1),
    selected_provider_id   TEXT REFERENCES {CATALOG_TABLE}(provider_id),
    tariff_verification_status TEXT NOT NULL DEFAULT '{TARIFF_VERIFICATION_UNVERIFIED}',
    tariff_source_reference TEXT,
    tariff_verified_at     TEXT,
    tariff_scope_note      TEXT,
    updated_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""


def _slug(name: str) -> str:
    slug = name.strip().lower().replace("-", "_").replace(" ", "_").replace("/", "_")
    return "".join(ch for ch in slug if ch.isalnum() or ch == "_")


def _catalog_entries() -> list[tuple[str, str, int, int, str]]:
    entries = [
        (
            _slug(name),
            name,
            1,
            0,  # coverage_verified: NOT verified (OQ-13; slice 02 makes no tariff claims)
            "Provider name for selection only; tariff/eligibility NOT verified.",
        )
        for name in PAKISTANI_RESIDENTIAL_PROVIDERS
    ]
    entries.append(
        (
            OTHER_UNLISTED_PROVIDER_ID,
            OTHER_UNLISTED_PROVIDER_NAME,
            0,  # is_listed
            0,  # coverage_verified
            "Unlisted provider; no verified tariff/eligibility; provider selection optional.",
        )
    )
    return entries


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA_CATALOG)
    connection.execute(_SCHEMA_PROFILE)
    initialize_tariff_schema(connection)
    for provider_id, name, is_listed, coverage_verified, note in _catalog_entries():
        connection.execute(
            f"INSERT OR IGNORE INTO {CATALOG_TABLE} (provider_id, provider_name, is_listed, coverage_verified, note) VALUES (?, ?, ?, ?, ?)",
            (provider_id, name, is_listed, coverage_verified, note),
        )
    connection.execute(
        f"INSERT OR IGNORE INTO {PROFILE_TABLE} (profile_id, selected_provider_id, tariff_verification_status) VALUES (?, NULL, ?)",
        (PROFILE_ID, TARIFF_VERIFICATION_UNVERIFIED),
    )


def list_provider_catalog(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        f"SELECT provider_id, provider_name, is_listed, coverage_verified, note FROM {CATALOG_TABLE} ORDER BY is_listed DESC, provider_name ASC"
    ).fetchall()
    return [
        {
            "provider_id": r[0],
            "provider_name": r[1],
            "is_listed": bool(r[2]),
            "coverage_verified": bool(r[3]),  # always False in Slice 02
            "note": r[4],
        }
        for r in rows
    ]


def _provider_by_id(connection: sqlite3.Connection, provider_id: str) -> dict | None:
    row = connection.execute(
        f"SELECT provider_id, provider_name, is_listed, coverage_verified, note FROM {CATALOG_TABLE} WHERE provider_id = ?",
        (provider_id,),
    ).fetchone()
    if row is None:
        return None
    return {"provider_id": row[0], "provider_name": row[1], "is_listed": bool(row[2]), "coverage_verified": bool(row[3]), "note": row[4]}


def _get_profile_row(connection: sqlite3.Connection) -> dict:
    row = connection.execute(
        f"SELECT selected_provider_id, tariff_verification_status, tariff_source_reference, tariff_verified_at, tariff_scope_note, updated_at FROM {PROFILE_TABLE} WHERE profile_id = ?",
        (PROFILE_ID,),
    ).fetchone()
    if row is None:
        connection.execute(
            f"INSERT OR IGNORE INTO {PROFILE_TABLE} (profile_id, tariff_verification_status) VALUES (?, ?)",
            (PROFILE_ID, TARIFF_VERIFICATION_UNVERIFIED),
        )
        return {
            "selected_provider_id": None,
            "tariff_verification_status": TARIFF_VERIFICATION_UNVERIFIED,
            "tariff_source_reference": None,
            "tariff_verified_at": None,
            "tariff_scope_note": None,
            "updated_at": None,
        }
    return {
        "selected_provider_id": row[0],
        "tariff_verification_status": row[1],
        "tariff_source_reference": row[2],
        "tariff_verified_at": row[3],
        "tariff_scope_note": row[4],
        "updated_at": row[5],
    }


def get_selected_provider(connection: sqlite3.Connection) -> dict | None:
    profile = _get_profile_row(connection)
    pid = profile["selected_provider_id"]
    provider = _provider_by_id(connection, pid) if pid else None
    if provider is None:
        return None
    provider = dict(provider)
    provider["tariff_verification_status"] = profile["tariff_verification_status"]
    provider["tariff_source_reference"] = profile["tariff_source_reference"]
    provider["tariff_verified_at"] = profile["tariff_verified_at"]
    provider["tariff_scope_note"] = profile["tariff_scope_note"]
    return provider


def get_provider_verification(connection: sqlite3.Connection) -> dict:
    profile = _get_profile_row(connection)
    return {
        "tariff_verification_status": profile["tariff_verification_status"],
        "tariff_source_reference": profile["tariff_source_reference"],
        "tariff_verified_at": profile["tariff_verified_at"],
        "tariff_scope_note": profile["tariff_scope_note"],
        "tariff_verified": profile["tariff_verification_status"] != TARIFF_VERIFICATION_UNVERIFIED,
    }


def clear_provider_verification(connection: sqlite3.Connection) -> None:
    """EC-45: clear any prior provider-specific tariff verification status."""

    connection.execute(
        f"""
        UPDATE {PROFILE_TABLE}
        SET tariff_verification_status = ?,
            tariff_source_reference = NULL,
            tariff_verified_at = NULL,
            tariff_scope_note = NULL,
            updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
        WHERE profile_id = ?
        """,
        (TARIFF_VERIFICATION_UNVERIFIED, PROFILE_ID),
    )


def set_selected_provider(connection: sqlite3.Connection, provider_id: str | None) -> dict | None:
    """Set (or clear, with None/'') the selected provider. Provider optional.

    Validates provider_id against the catalog; unknown ids rejected WITHOUT
    changing current state. EC-45: on an actual provider CHANGE, clears prior
    provider-specific tariff verification; re-saving the same provider keeps it.
    """

    connection.execute(
        f"INSERT OR IGNORE INTO {PROFILE_TABLE} (profile_id, tariff_verification_status) VALUES (?, ?)",
        (PROFILE_ID, TARIFF_VERIFICATION_UNVERIFIED),
    )

    normalized = None if provider_id is None or str(provider_id).strip() == "" else str(provider_id).strip()

    if normalized is not None and _provider_by_id(connection, normalized) is None:
        raise ValueError(
            f"Unknown provider_id {normalized!r}; choose a listed provider, '{OTHER_UNLISTED_PROVIDER_ID}', or no provider."
        )

    current = _get_profile_row(connection)["selected_provider_id"]

    if normalized != current:
        # EC-45: provider changed -> invalidate/clear old-provider verification.
        clear_provider_verification(connection)

    connection.execute(
        f"UPDATE {PROFILE_TABLE} SET selected_provider_id = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE profile_id = ?",
        (normalized, PROFILE_ID),
    )
    return get_selected_provider(connection)


# ---------------------------------------------------------------------------
# Slice 11 — Verified Billing Information (FR-08; BR-11; EC-31–EC-35; EC-45;
# no unverified claims; no external tariff service; local curated; nothing invented)
# ---------------------------------------------------------------------------

TARIFF_TABLE = "billing_tariff"

_SCHEMA_TARIFF = f"""
CREATE TABLE IF NOT EXISTS {TARIFF_TABLE} (
    tariff_id      TEXT PRIMARY KEY,
    provider_id    TEXT NOT NULL,
    slab_label     TEXT NOT NULL DEFAULT '',
    slab_min_units REAL,
    slab_max_units REAL,
    rate_amount    REAL,
    rate_unit      TEXT NOT NULL DEFAULT '',
    currency       TEXT NOT NULL DEFAULT '',
    verified       INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
    applicable     INTEGER NOT NULL DEFAULT 0 CHECK (applicable IN (0, 1)),
    eligibility_verified INTEGER NOT NULL DEFAULT 0 CHECK (eligibility_verified IN (0, 1)),
    protected_status_verified INTEGER NOT NULL DEFAULT 0 CHECK (protected_status_verified IN (0, 1)),
    source_reference TEXT,
    verified_at    TEXT,
    scope_caveat   TEXT,
    created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""


def initialize_tariff_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA_TARIFF)
    # NOTE: no shipped VERIFIED provider tariff facts; PRD OQ-01/OQ-02/OQ-08/OQ-13
    # remain open; official applicable source evidence required; nothing invented.
    # verified tariff rows are only added explicitly with verification provenance.


def _tariff_row(r) -> dict:
    return {
        "tariff_id": r[0], "provider_id": r[1], "slab_label": r[2], "slab_min_units": r[3], "slab_max_units": r[4],
        "rate_amount": r[5], "rate_unit": r[6], "currency": r[7], "verified": bool(r[8]), "applicable": bool(r[9]),
        "eligibility_verified": bool(r[10]), "protected_status_verified": bool(r[11]),
        "source_reference": r[12], "verified_at": r[13], "scope_caveat": r[14], "created_at": r[15],
    }


def list_tariffs(connection: sqlite3.Connection, *, provider_id: str | None = None) -> list[dict]:
    sql = (
        "SELECT tariff_id, provider_id, slab_label, slab_min_units, slab_max_units, rate_amount, rate_unit, currency, "
        "verified, applicable, eligibility_verified, protected_status_verified, source_reference, verified_at, scope_caveat, created_at "
        f"FROM {TARIFF_TABLE}"
    )
    params = []
    if provider_id is not None:
        sql += " WHERE provider_id = ?"; params.append(provider_id)
    sql += " ORDER BY provider_id, slab_min_units"
    return [_tariff_row(r) for r in connection.execute(sql, params).fetchall()]


def add_verified_tariff(
    connection: sqlite3.Connection, *, provider_id, slab_label="", slab_min_units=None, slab_max_units=None,
    rate_amount=None, rate_unit="", currency="", source_reference=None, verified_at=None, scope_caveat=None,
    applicable=True, eligibility_verified=False, protected_status_verified=False, tariff_id=None,
) -> dict:
    """Add a VERIFIED applicable provider tariff WITH provenance. NOTHING invented; requires source_reference + verified_at.

    Only called with real verified applicable provider/eligibility info; not a claim otherwise. protected-status not inferred.
    """

    import uuid as _uuid
    if not source_reference or not verified_at:
        raise ValueError("Verified tariff requires source_reference + verified_at; nothing invented; mark unverified otherwise.")
    tid = (tariff_id or f"tariff-{_uuid.uuid4().hex}").strip()
    connection.execute(
        f"INSERT INTO {TARIFF_TABLE} (tariff_id, provider_id, slab_label, slab_min_units, slab_max_units, rate_amount, rate_unit, "
        f"currency, verified, applicable, eligibility_verified, protected_status_verified, source_reference, verified_at, scope_caveat) "
        f"VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)",
        (tid, provider_id, slab_label, slab_min_units, slab_max_units, rate_amount, rate_unit, currency,
         1 if applicable else 0, 1 if eligibility_verified else 0, 1 if protected_status_verified else 0,
         source_reference, verified_at, scope_caveat),
    )
    # reflect verification on the provider profile (not invented; real provenance); old-provider not applied to new (EC-45 re-check)
    connection.execute(
        f"UPDATE {PROFILE_TABLE} SET tariff_verification_status = 'verified', tariff_source_reference = ?, tariff_verified_at = ?, "
        f"tariff_scope_note = ?, selected_provider_id = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE profile_id = ?",
        (source_reference, verified_at, scope_caveat, provider_id, PROFILE_ID),
    )
    row = connection.execute(
        f"SELECT tariff_id, provider_id, slab_label, slab_min_units, slab_max_units, rate_amount, rate_unit, currency, verified, "
        f"applicable, eligibility_verified, protected_status_verified, source_reference, verified_at, scope_caveat, created_at FROM {TARIFF_TABLE} WHERE tariff_id = ?",
        (tid,),
    ).fetchone()
    return _tariff_row(row)


def get_verified_tariffs(connection: sqlite3.Connection, *, provider_id: str) -> list[dict]:
    """Only VERIFIED + applicable tariffs for provider; empty if none."""

    return [t for t in list_tariffs(connection, provider_id=provider_id) if t["verified"] and t["applicable"]]


def get_billing_explanation(connection: sqlite3.Connection, *, provider_id: str | None = None) -> dict:
    """FR-08/BR-11: explain billing ONLY if selected provider has verified applicable tariff+eligibility; disclose; no claims; no invented."""

    pid = provider_id
    if pid is None:
        sel = get_selected_provider(connection)
        pid = sel["provider_id"] if sel else None

    base = {
        "no_universal_provider_coverage": True, "no_guaranteed_bill_amount": True, "no_guaranteed_savings": True,
        "no_unverified_protected_status": True, "no_recovery_period_claim": True, "no_provider_facts_invented": True,
        "no_external_tariff_service": True, "forecasting_independent_of_tariffs": True,
    }

    if pid is None:
        return {**base, "explanation_allowed": False, "disclosure": "no provider selected; no verified tariff; no billing explanation; forecasting unaffected", "provider_id": None}

    # verify selected provider still + provider-specific verification status (EC-45 re-check; old-provider not applied to new)
    prof = _get_profile_row(connection)
    profile_verified = prof["tariff_verification_status"] != TARIFF_VERIFICATION_UNVERIFIED and prof["selected_provider_id"] == pid

    verified_tariffs = get_verified_tariffs(connection, provider_id=pid)
    if not verified_tariffs or not profile_verified:
        return {
            **base, "explanation_allowed": False, "provider_id": pid, "verified_tariffs": [],
            "disclosure": (
                "provider-specific tariff/eligibility information is missing, unverified, outdated, unavailable, or provider coverage not verified; "
                "no billing explanation; no provider facts invented; no guaranteed bill/protected-status; forecasting continues independently (FR-08.2/8.3/8.5, BR-11, EC-31/32/33/34/35, EC-45; OQ-01/OQ-02/OQ-13 open)."
            ),
            "protected_status_claimed": False, "recovery_claimed": False,
        }

    # verified applicable -> explain, but never claim universal/outcome/protected-status unless verified
    return {
        **base, "explanation_allowed": True, "provider_id": pid, "verified_tariffs": verified_tariffs,
        "verified_at": verified_tariffs[0]["verified_at"], "source_reference": verified_tariffs[0]["source_reference"], "scope_caveat": verified_tariffs[0]["scope_caveat"],
        "protected_status_claimed": bool(verified_tariffs[0]["protected_status_verified"]),
        "disclosure": "verified applicable provider tariff shown with source + verification date + scope caveat; NOT a guaranteed bill amount; no universal coverage; no unverified protected-status/recovery; forecasting independent.",
    }
