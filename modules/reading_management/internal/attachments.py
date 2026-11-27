"""Reading Management — bill-image reference attachments (PRIVATE, Slice 05).

BR-19 / CON-05 / FR-01.3 (FR-01.2 request missing manual info; EC-11, EC-42;
G-04 execution evidence; OQ-12 working per checklist + ratified ADR-009):

- bill image is OPTIONAL reference attachment ONLY;
- **zero OCR, zero text extraction, zero auto-fill/auto-population, zero
  image-based validation** (AGENTS.md; BR-19; CON-05) — we do NOT inspect image
  content, read pixels, or derive reading value/date/amount from the image;
- reading value + billing dates must STILL be entered manually; attaching an
  image does NOT satisfy required reading fields (EC-11, EC-42);
- allowed types: PNG, JPG, JPEG, WEBP; **max 5 MB per file**; non-empty;
  unsupported types (.exe/.pdf/...) rejected; (type checked by safe filename
  extension + declared content type + size, NOT image content);
- stored LOCALLY under `data/attachments/`; **no attachment-storage service**;
  safe generated storage name; no path traversal; original name kept as metadata;
- reference metadata linked to reading + cycle; **reference-only**; nothing
  modified on the reading; no billing claims.

OQ-12 remains open in PRD; slice-05 working values per checklist + ratified ADR-009.
"""

from __future__ import annotations

import re
import sqlite3
import uuid
from pathlib import Path

ATTACHMENT_TABLE = "reading_attachment"

# allowed image types (extension -> canonical media type). NOT inspecting image content.
ALLOWED_EXTENSIONS: dict[str, str] = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}
ALLOWED_MEDIA_TYPES = {"image/png", "image/jpeg", "image/webp"}
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024  # max 5 MB per file (OQ-12 working per checklist; PRD OQ-12 open)

MEDIA_TYPE_REFERENCE_ONLY = "bill_image_reference"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {ATTACHMENT_TABLE} (
    attachment_id   TEXT PRIMARY KEY,
    reading_id      TEXT NOT NULL,
    cycle_id        TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL,
    storage_path    TEXT NOT NULL,
    media_type      TEXT NOT NULL,
    content_type    TEXT NOT NULL,
    byte_size       INTEGER NOT NULL,
    reference_only  INTEGER NOT NULL DEFAULT 1 CHECK (reference_only = 1),
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
)
"""


def initialize_attachment_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_SCHEMA)


def _safe_extension(filename: str) -> str:
    name = (filename or "").strip()
    # strip any directory components (no path traversal); take final segment
    name = name.replace("\\", "/").split("/")[-1]
    lower = name.lower()
    for ext in ALLOWED_EXTENSIONS:
        if lower.endswith(ext):
            return ext
    raise ValueError(
        f"Unsupported attachment file type {filename!r}; allowed PNG/JPG/JPEG/WEBP only "
        "(reject .exe/.pdf/etc; no OCR/extraction; BR-19, CON-05)."
    )


def sanitize_original_filename(filename: str) -> str:
    name = (filename or "").replace("\\", "/").split("/")[-1].strip()
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name)
    return name or "attachment"


def validate_bill_image(
    *,
    filename: str | None,
    content_type: str | None,
    size_bytes: int,
    data: bytes,
) -> dict:
    """Validate attachment TYPE + SIZE only. NOT image-based validation.

    Rejects: no filename; unsupported extension (.exe/.pdf/...); unsupported
    declared content-type; empty file; > 5 MB. Does NOT inspect image content,
    OCR, extract, or validate reading data from the image (AGENTS/BR-19/CON-05).
    """

    if filename is None or str(filename).strip() == "":
        raise ValueError("No attachment filename; cannot attach; reading value + billing dates still required manually (EC-11).")

    ext = _safe_extension(str(filename))
    canonical_media = ALLOWED_EXTENSIONS[ext]

    # size checks (BVA); empty + >5MB rejected; exactly 5 MB allowed
    if size_bytes is None or size_bytes <= 0 or len(data) == 0:
        raise ValueError("Empty attachment file rejected; provide a valid reference image (no extraction).")
    if size_bytes != len(data):
        size_bytes = len(data)  # trust actual bytes
    if size_bytes > MAX_ATTACHMENT_BYTES:
        raise ValueError(f"Attachment too large ({size_bytes} bytes > {MAX_ATTACHMENT_BYTES} = 5 MB); rejected.")

    # declared content-type (not verifying image content); require image + matching
    ct = (content_type or "").strip().lower().split(";")[0]
    if ct and ct != canonical_media:
        # allow octet-stream? No — require image content-type matching ext; reject mismatches.
        if ct not in ALLOWED_MEDIA_TYPES:
            raise ValueError(f"Unsupported attachment content-type {content_type!r}; allowed image/png, image/jpeg, image/webp.")
        if ct != canonical_media:
            raise ValueError(f"Attachment content-type {content_type!r} does not match file type {ext}.")

    return {
        "original_filename": sanitize_original_filename(str(filename)),
        "extension": ext,
        "media_type": canonical_media,
        "content_type": canonical_media,
        "byte_size": size_bytes,
    }


def save_bill_image_file(attachments_dir: Path, reading_id: str, extension: str, data: bytes) -> tuple[str, Path]:
    """Write bytes to data/attachments with a safe generated name. No content inspection."""

    attachments_dir = Path(attachments_dir)
    attachments_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{reading_id}-{uuid.uuid4().hex}{extension}"
    storage_path = attachments_dir / stored_filename
    storage_path.write_bytes(data)
    return stored_filename, storage_path


def insert_attachment(
    connection: sqlite3.Connection,
    *,
    reading_id: str,
    cycle_id: str,
    original_filename: str,
    stored_filename: str,
    storage_path: str,
    media_type: str,
    content_type: str,
    byte_size: int,
) -> dict:
    attachment_id = f"attachment-{uuid.uuid4().hex}"
    connection.execute(
        f"""
        INSERT INTO {ATTACHMENT_TABLE}
            (attachment_id, reading_id, cycle_id, original_filename, stored_filename, storage_path, media_type, content_type, byte_size, reference_only)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (attachment_id, reading_id, cycle_id, original_filename, stored_filename, storage_path, media_type, content_type, byte_size),
    )
    return _attachment_row(connection, attachment_id)


def _attachment_row(connection: sqlite3.Connection, attachment_id: str) -> dict | None:
    row = connection.execute(
        f"SELECT attachment_id, reading_id, cycle_id, original_filename, stored_filename, storage_path, media_type, content_type, byte_size, reference_only, created_at FROM {ATTACHMENT_TABLE} WHERE attachment_id = ?",
        (attachment_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "attachment_id": row[0], "reading_id": row[1], "cycle_id": row[2], "original_filename": row[3],
        "stored_filename": row[4], "storage_path": row[5], "media_type": row[6], "content_type": row[7],
        "byte_size": row[8], "reference_only": bool(row[9]), "created_at": row[10],
        "value_label": "Reference-only bill image; no OCR/extraction/auto-fill; not used for validation",
    }


def list_attachments(connection: sqlite3.Connection, *, reading_id: str | None = None, cycle_id: str | None = None) -> list[dict]:
    sql = f"SELECT attachment_id FROM {ATTACHMENT_TABLE}"
    clauses, params = [], []
    if reading_id is not None:
        clauses.append("reading_id = ?"); params.append(reading_id)
    if cycle_id is not None:
        clauses.append("cycle_id = ?"); params.append(cycle_id)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY created_at ASC"
    rows = connection.execute(sql, params).fetchall()
    return [_attachment_row(connection, r[0]) for r in rows]
