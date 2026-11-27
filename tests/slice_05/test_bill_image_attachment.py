"""Slice 05 — Optional Reference-Only Bill Image Attachment.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite + local
file -> tests.

Requirements: FR-01.3, FR-01.2, BR-19, CON-05, BR-07(a)/BR-21 (reading intact),
EC-11, EC-42, G-04, AC-01.3; OQ-12 working per checklist + ratified ADR-009
(PRD OQ-12 open). NO OCR, NO extraction, NO auto-fill, NO image-based
validation, NO attachment-storage service. Reading value + billing dates still
manual. PNG/JPG/JPEG/WEBP; max 5 MB. Stored under data/attachments/. No new tech.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

reading = get_module_interface("reading_management")

CYCLE_START = "2026-01-01"
CYCLE_END = "2026-01-31"

# minimal byte payloads; NOT inspecting image content (no image-based validation).
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 64 + b"\xff\xd9"
WEBP_BYTES = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 64

MAX_BYTES = 5 * 1024 * 1024


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def attachments_dir(tmp_path: Path) -> Path:
    d = tmp_path / "data" / "attachments"
    d.mkdir(parents=True, exist_ok=True)
    return d


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    import app as app_module
    attach = tmp_path / "data" / "attachments"
    attach.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(app_module, "ATTACHMENTS_DIR", attach)
    # point the mounted read-only static app at the same tmp dir
    for route in app_module.app.routes:
        if getattr(route, "name", None) == "attachments":
            route.app.directory = attach
            route.app.all_directories = [attach]
    return TestClient(app_module.app)


def _make_cycle(db_path, meter="MTR-1", opening=1000):
    return workflows.create_billing_cycle(
        db_path, cycle_label="C1", start_date=CYCLE_START, end_date=CYCLE_END,
        meter_id=meter, opening_reading=opening, baseline_date=CYCLE_START, cycle_id="c1",
    )


def _submit(db_path, attachments_dir, **kw):
    return workflows.submit_reading_with_optional_image(
        db_path, meter_id="MTR-1", attachments_dir=str(attachments_dir), **kw,
    )


# ---------- optional reference-only; reading without image works ----------

def test_reading_without_image_succeeds(db_path, attachments_dir):
    _make_cycle(db_path)
    r = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15")
    assert r["reading_status"] == "accepted"
    assert r["attachments"] == []
    assert r["ocr_performed"] is False and r["extraction_performed"] is False and r["auto_populated_from_image"] is False
    # D-19 still works
    assert workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")["consumed_to_date"] == 85.0


def test_reading_with_valid_png_saves_reference(db_path, attachments_dir):
    _make_cycle(db_path)
    r = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "bill.png", "content_type": "image/png", "data": PNG_BYTES})
    assert r["reading_value"] == 1085  # reading value is entered, NOT extracted from image
    assert len(r["attachments"]) == 1
    a = r["attachments"][0]
    assert a["reference_only"] is True
    assert a["media_type"] == "image/png"
    assert a["original_filename"] == "bill.png"
    assert a["reading_id"] == r["reading_id"] and a["cycle_id"] == "c1"
    assert a["byte_size"] == len(PNG_BYTES)
    # file stored locally under attachments dir
    stored = Path(a["storage_path"])
    assert stored.exists() and stored.parent == attachments_dir
    assert stored.name == a["stored_filename"]
    assert stored.read_bytes() == PNG_BYTES
    # no OCR/extraction columns invented
    cols = list(a.keys())
    assert not any("text" in c or "ocr" in c or "extract" in c or "amount" in c for c in cols if c != "value_label")


@pytest.mark.parametrize("filename,content_type,payload", [
    ("bill.png", "image/png", PNG_BYTES),
    ("bill.jpg", "image/jpeg", JPG_BYTES),
    ("bill.jpeg", "image/jpeg", JPG_BYTES),
    ("bill.webp", "image/webp", WEBP_BYTES),
])
def test_allowed_image_types(db_path, attachments_dir, filename, content_type, payload):
    _make_cycle(db_path)
    r = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": filename, "content_type": content_type, "data": payload})
    assert len(r["attachments"]) == 1
    assert r["attachments"][0]["media_type"] in ("image/png", "image/jpeg", "image/webp")


# ---------- no OCR / no extraction / no auto-fill / no image-based validation ----------

def test_image_does_not_autofill_or_override_reading_value(db_path, attachments_dir):
    _make_cycle(db_path)
    r = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "bill.png", "content_type": "image/png", "data": PNG_BYTES})
    # reading value remains the manually entered one; nothing extracted from image
    assert r["reading_value"] == 1085
    assert r["reading_date"] == "2026-01-15"
    assert r["auto_populated_from_image"] is False and r["ocr_performed"] is False and r["extraction_performed"] is False


def test_no_ocr_no_extraction_no_image_based_validation(db_path, attachments_dir):
    _make_cycle(db_path)
    # garbage image bytes still stored as reference; reading value still required separately;
    # we never inspect image content to validate reading or image.
    r = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "not_really.png", "content_type": "image/png", "data": b"not actually a png image"})
    assert len(r["attachments"]) == 1 and r["reading_value"] == 1085
    assert r["ocr_performed"] is False and r["extraction_performed"] is False


# ---------- EC-11 / EC-42 reading value + billing dates still required manually ----------

def test_image_attached_but_reading_value_blank_rejected_prompt_manual(db_path, attachments_dir):
    _make_cycle(db_path)
    for blank in ["", None, "   "]:
        with pytest.raises(ValueError, match="(?i)manual"):
            _submit(db_path, attachments_dir, reading_value=blank, reading_date="2026-01-15",
                    image={"filename": "bill.png", "content_type": "image/png", "data": PNG_BYTES})
    # nothing persisted
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []
    assert list(attachments_dir.iterdir()) == []


def test_image_attached_but_reading_date_blank_rejected_prompt_manual(db_path, attachments_dir):
    _make_cycle(db_path)
    for blank in ["", None]:
        with pytest.raises(ValueError, match="(?i)manual"):
            _submit(db_path, attachments_dir, reading_value=1085, reading_date=blank,
                    image={"filename": "bill.png", "content_type": "image/png", "data": PNG_BYTES})
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []
    assert list(attachments_dir.iterdir()) == []


def test_image_cannot_substitute_missing_reading_and_dates(db_path, attachments_dir):
    _make_cycle(db_path)
    # no reading fields at all + image -> rejected
    with pytest.raises(ValueError):
        _submit(db_path, attachments_dir, reading_value=None, reading_date=None,
                image={"filename": "bill.png", "content_type": "image/png", "data": PNG_BYTES})
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []


# ---------- reject unsupported types + size (EP/BVA) ----------

@pytest.mark.parametrize("filename,content_type", [
    ("virus.exe", "application/octet-stream"),
    ("virus.exe", "image/png"),
    ("doc.pdf", "application/pdf"),
    ("doc.pdf", "image/png"),
    ("img.gif", "image/gif"),
    ("img.bmp", "image/bmp"),
    ("archive.zip", "application/zip"),
    ("noext", "image/png"),
    ("img.png.exe", "image/png"),
])
def test_reject_unsupported_file_types(db_path, attachments_dir, filename, content_type):
    _make_cycle(db_path)
    with pytest.raises(ValueError):
        _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": filename, "content_type": content_type, "data": PNG_BYTES})
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []


def test_reject_content_type_mismatch_and_disallowed(db_path, attachments_dir):
    _make_cycle(db_path)
    with pytest.raises(ValueError):
        _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "bill.png", "content_type": "image/jpeg", "data": PNG_BYTES})
    with pytest.raises(ValueError):
        _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "bill.png", "content_type": "application/octet-stream", "data": PNG_BYTES})


def test_reject_oversize_and_empty(db_path, attachments_dir):
    _make_cycle(db_path)
    # > 5 MB rejected
    with pytest.raises(ValueError):
        _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "big.png", "content_type": "image/png", "data": b"\x89PNG" + b"x" * (MAX_BYTES + 1)})
    # empty file rejected
    with pytest.raises(ValueError):
        _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "empty.png", "content_type": "image/png", "data": b""})
    assert workflows.get_reading_history(db_path, cycle_id="c1") == []


def test_boundary_exactly_5mb_accepted(db_path, attachments_dir):
    _make_cycle(db_path)
    data = b"\x89PNG\r\n\x1a\n" + b"x" * (MAX_BYTES - 8)  # exactly 5 MB total
    assert len(data) == MAX_BYTES
    r = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "five.png", "content_type": "image/png", "data": data})
    assert r["attachments"][0]["byte_size"] == MAX_BYTES


def test_path_traversal_safe_storage(db_path, attachments_dir):
    _make_cycle(db_path)
    r = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "../../evil.png", "content_type": "image/png", "data": PNG_BYTES})
    a = r["attachments"][0]
    stored = Path(a["storage_path"])
    assert stored.parent == attachments_dir  # not escaped
    assert ".." not in stored.name
    assert a["original_filename"] == "evil.png"  # sanitized


# ---------- BR-07(a)/BR-21 reading integrity preserved; reference-only ----------

def test_invalid_image_does_not_overwrite_or_insert_reading(db_path, attachments_dir):
    _make_cycle(db_path)
    good = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15")
    before = workflows.get_reading_history(db_path, cycle_id="c1")
    with pytest.raises(ValueError):
        _submit(db_path, attachments_dir, reading_value=1200, reading_date="2026-01-16",
                image={"filename": "x.exe", "content_type": "image/png", "data": PNG_BYTES})
    assert workflows.get_reading_history(db_path, cycle_id="c1") == before
    assert workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")["consumed_to_date"] == 85.0


def test_attachment_metadata_persisted_and_listed(db_path, attachments_dir):
    _make_cycle(db_path)
    r = _submit(db_path, attachments_dir, reading_value=1085, reading_date="2026-01-15",
                image={"filename": "bill.png", "content_type": "image/png", "data": PNG_BYTES})
    atts = workflows.get_reading_attachments(db_path, reading_id=r["reading_id"])
    assert len(atts) == 1 and atts[0]["reference_only"] is True
    cyc = workflows.get_reading_attachments(db_path, cycle_id="c1")
    assert len(cyc) == 1
    conn = sqlite3.connect(str(db_path))
    try:
        # reference metadata linked; no FK cross-module; no OCR/extraction fields
        cols = [c[1] for c in conn.execute("PRAGMA table_info(reading_attachment)").fetchall()]
        assert not any("ocr" in c or "extracted" in c or "text" in c for c in cols)
        assert conn.execute("PRAGMA foreign_key_list(reading_attachment)").fetchall() == []
        assert conn.execute("SELECT reference_only FROM reading_attachment").fetchone()[0] == 1
    finally:
        conn.close()


# ---------- strict vertical slice UI -> workflows -> published -> SQLite + file ----------

def test_ui_optional_bill_image(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": "2026-01-01", "end_date": "2026-01-31",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01"}, follow_redirects=False)
    page = client.get("/readings").text
    assert 'name="bill_image"' in page and 'type="file"' in page
    assert "no OCR" in page or "No OCR" in page or "no OCR/extraction" in page.lower()
    # submit reading WITH optional image (multipart)
    r = client.post("/readings",
                    data={"reading_value": "1085", "reading_date": "2026-01-15", "meter_id": "MTR-1", "note": ""},
                    files={"bill_image": ("bill.png", PNG_BYTES, "image/png")}, follow_redirects=False)
    assert r.status_code == 303
    page = client.get("/readings").text
    assert "1085" in page and "85.0" in page
    assert "view reference" in page  # attachment saved + viewable as reference
    assert "no OCR" in page.lower() or "no ocr" in page.lower()
    # reading value not auto-filled by image; entered shown
    assert "reference-only" in page.lower()


def test_ui_reading_without_image_succeeds(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": "2026-01-01", "end_date": "2026-01-31",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01"}, follow_redirects=False)
    r = client.post("/readings", data={"reading_value": "1085", "reading_date": "2026-01-15", "meter_id": "MTR-1"},
                    follow_redirects=False)
    assert r.status_code == 303
    assert "1085" in client.get("/readings").text


def test_ui_image_attached_but_reading_blank_rejected_400(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": "2026-01-01", "end_date": "2026-01-31",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01"}, follow_redirects=False)
    r = client.post("/readings",
                    data={"reading_value": "", "reading_date": "2026-01-15", "meter_id": "MTR-1"},
                    files={"bill_image": ("bill.png", PNG_BYTES, "image/png")}, follow_redirects=False)
    assert r.status_code == 400  # EC-11 prompt manual; nothing persisted
    assert "manual" in r.text.lower()


def test_ui_reject_unsupported_and_oversize_400(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": "2026-01-01", "end_date": "2026-01-31",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01"}, follow_redirects=False)
    bad_type = client.post("/readings",
                           data={"reading_value": "1085", "reading_date": "2026-01-15", "meter_id": "MTR-1"},
                           files={"bill_image": ("x.exe", b"MZ" + b"x" * 10, "application/octet-stream")}, follow_redirects=False)
    assert bad_type.status_code == 400
    big = client.post("/readings",
                      data={"reading_value": "1085", "reading_date": "2026-01-15", "meter_id": "MTR-1"},
                      files={"bill_image": ("big.png", b"\x89PNG" + b"x" * (MAX_BYTES + 1), "image/png")}, follow_redirects=False)
    assert big.status_code == 400


def test_ui_serves_attachment_reference(client: TestClient):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": "2026-01-01", "end_date": "2026-01-31",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "1085", "reading_date": "2026-01-15", "meter_id": "MTR-1"},
                files={"bill_image": ("bill.png", PNG_BYTES, "image/png")}, follow_redirects=False)
    # find stored filename + GET it
    page = client.get("/readings").text
    import re
    m = re.search(r'/attachments/([^"\s]+)', page)
    assert m, page
    fname = m.group(1)
    resp = client.get("/attachments/" + fname)
    assert resp.status_code == 200 and resp.content == PNG_BYTES
