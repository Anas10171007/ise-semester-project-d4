# plan-v05.md — Snapshot after Slice 05

**Project:** Household Electricity Consumption Forecasting Application (Pakistan)
**Slice completed:** Slice 05 — Optional Reference-Only Bill Image Attachment (`FR-01.3`, `BR-19`, `CON-05`, `EC-11`, `EC-42`, `G-04`)
**Date:** 2026-11-27
**Mode:** AFK execution of a single slice; human review required before Slice 06. Slice 01–04 accepted; ADR-009 ratified; Slice-04 D-19 + BR-07(b) deferral confirmed.
**Architecture:** Modular Monolith (ADR-001); 10 domain modules (ADR-002); in-process published interfaces (ADR-004); one shared SQLite DB + logical ownership + ACID (ADR-003); `application-workflows/` (ADR-006); `delivery-boundary/` (ADR-007); ADR-009 accepted. No new domain module; **no new technology** (stdlib `email` multipart parsing; **no `python-multipart` added**; no attachment-storage service). PRD source unchanged; PRD not human/team-validated; PRD OQs remain open in PRD; ADR-009 working decisions used only as ratified.

## Slice 05 implemented (vertical slice: UI → workflows → published-interface → internal → SQLite + local file → tests)

**Reading Management** — extended `reading` + new `reading_attachment` (`modules/reading_management/internal/attachments.py` + published-interface).
- `reading_attachment(attachment_id, reading_id, cycle_id, original_filename, stored_filename, storage_path, media_type, content_type, byte_size, reference_only=1, created_at)`. Reference metadata linked to reading + cycle; **no cross-module FK**; **no OCR/extraction/extracted-text columns**; reference-only. 
- `submit_reading_with_optional_image(reading_value, reading_date, meter_id?, note?, cycle_id?, image?, attachments_dir?)`:
  - **image OPTIONAL**; reading without image succeeds normally (AC-01.3);
  - **FR-01.3/BR-19/CON-05: reference only; zero OCR; zero text extraction; zero auto-fill/auto-population; zero image-based validation**; image content NOT inspected; reading value NOT taken from image; no billing data extracted; no scanner/parser; no billing claims;
  - **EC-11/EC-42: reading value + billing date STILL required manually; attaching image does NOT satisfy them; reject + prompt manual; nothing persisted**; reading validity unchanged (BR-07(a), BR-21; slice-4 reading still applies); no forecast update;
  - image TYPE+SIZE validation only (not image-based): **PNG/JPG/JPEG/WEBP**; **max 5 MB** (exactly 5MB ok, +1 rejected); non-empty; unsupported (`.exe`,`.pdf`,`.gif`,`.bmp`,`.zip`, no-ext, trailing-`.exe`) rejected; content-type image + matching; safe extension; **sanitized original name; generated safe storage name; no path traversal**;
  - **file stored LOCALLY under `data/attachments/`**; no service; atomic insert (reading + attachment in one transaction; nothing partial; nothing overwritten);
  - `validate_bill_image`, `list_attachments`, `reading_attachment`; `initialize_schema` creates both.
- `reading` value/date still required; **CON-03 entered reading**; no OCR.
- **OQ-12 working values (PNG/JPG/JPEG/WEBP, max 5 MB) per checklist + ratified ADR-009; PRD OQ-12 remains open; retention (OQ-10) open; nothing invented.**

**application-workflows/** — `submit_reading_with_optional_image` (one transaction; no rules; passes attachments_dir), `get_reading_attachments`; published-only; no domain rules; no image handling rules here.

**delivery-boundary/** — reading form extended: optional `<input type=file name=bill_image>`, `enctype=multipart/form-data`, `accept` image; honesty; `POST /readings` supports **urlencoded (no image)** + **multipart (optional image)**; **stdlib `email` multipart parse; no `python-multipart`; no new dep**; optional image field; **reading value + reading date required**; EC-11/EC-42; ValueError→400; PRG 303; no domain rules; no DB/SQL; **read-only `/attachments/<name>` StaticFiles for viewable reference**; reading history shows reference link; no OCR. `data/attachments/`. No auth.
- reading value + date manual; image can't auto-fill; no OCR.

**SQLite + filesystem** — `reading_attachment` table (module-prefixed reading-owned); one shared DB; ACID; no invented schema; local file storage under `data/attachments/`; no service.

## Requirements / ADR coverage (Slice 05)

- **FR-01.3** optional bill image reference only; **FR-01.2** request missing manual info (reading value + billing date still required; EC-11); no auto-populate. **FR-01.1/FR-01.4** reading + billing (slice-3/4 retained).
- **BR-19** bill image optional reference only; no OCR/extraction; required reading + billing-date info manual. **CON-05** no OCR/extraction.
- **BR-07(a)/BR-21** reading integrity; invalid image doesn't overwrite; nothing inserted; prior untouched; no forecast update.
- **EC-11** image attached + reading value/billing date blank → reject + prompt manual. **EC-42** reference-only; no OCR/extraction/validation/auto-populate. **G-04** execution evidence (tests + uvicorn) — not claimed complete for PRD beyond slice.
- **AC-01.3** reading without image succeeds; image optional reference; no field populated/extracted/validated from image.
- **OQ-12** working per checklist + ratified ADR-009; PRD OQ-12 open; no attachment-service; OQ-10 retention open; nothing invented. **no image-based validation; no OCR; no extraction.**
- ADR-001/002/003/004/005(no external)/006/007/009; no auth; no scheduler; no appliance control; no unverified claims; no new module/tech; no NFR claimed.

## Quality gates — actual results (executed; output retained)

- `python -m pytest -v` → **156 passed, 1 warning** (Python 3.14.0, pytest 9.2.0). 8 conformance + 13 slice-01 + 23 slice-02 + 43 slice-03 + 38 slice-04 + 31 slice-05. Warning = third-party `StarletteDeprecationWarning` (httpx2).
  - Functional: reading without image (AC-01.3); reading with valid PNG; allowed PNG/JPG/JPEG/WEBP; reference saved + viewable (`/attachments/<name>`); reference-only; reading value/date NOT auto-filled; D-19 still 85.0; metadata persisted + listed; UI optional file + multipart + PRG + honesty + view reference; `reference_only=1`; served bytes.
  - No OCR/extraction/auto-fill/image-based validation; garbage-but-PNG-ext stored as reference; nothing extracted; reading value entered independently.
  - EC-11/EC-42 negative: image + reading value blank rejected + "manual" + nothing persisted; image + reading date blank rejected; image can't substitute; no reading at all + image rejected.
  - EP/BVA negative: unsupported `.exe/.pdf/.gif/.bmp/.zip`, no-ext, `img.png.exe`, content-type mismatch + disallowed; **empty rejected; >5MB rejected; exactly 5MB accepted**; path traversal safe; unsupported rejected + nothing inserted; invalid image no reading insert; BR-07a/BR-21.
  - Architecture conformance green incl. no forbidden libs (no OCR lib); no cross-module internal; no DB in delivery; no new tech.
- Real uvicorn boot + httpx + sqlite3 (clean DB; repo `data/attachments` + tmp; cleaned): `SERVER_READY=True`, `WITH_IMAGE_303=True`, `READING_1085=True`, `CONSUMPTION_85=True`, `VIEW_REF=True`, `ATTACHMENT_SERVED=True`, `NO_OCR_WORDS=True`, `WITHOUT_IMAGE_303=True`, `EC11_400=True`, `UNSUPPORTED_400=True`, `READING_ROWS=2`, `ATTACHMENT_ROWS=1`, `REF_ONLY=1`, `ROOT_200=True`; clean uvicorn. PASS.
- Not run / not claimed: no forecasting/threshold/lower-reading; no NFR; no acceptance-test execution; no human usability test; G-04 not claimed closed beyond slice evidence; PRD OQs open.

## Conflict / honesty flagged (not silently resolved)

- AGENTS says no **image-based validation**; checklist requires reject unsupported types + >5MB. Resolved: validate only **file type (safe extension + declared content-type + size + non-empty)**, NOT image content; no OCR; no extraction; no reading-data validation from image. (PNG-ext garbage still stored as reference; reading value still required separately.)
- `python-multipart` would be FastAPI's usual upload lib but is **not added** (no new technology); multipart parsed with stdlib `email`. 

## Assumptions / provisional

- attachment dir `data/attachments/` (gitignored; `.gitkeep`); safe generated name; local; no service; no retention claim (OQ-10).
- OQ-12 working values per checklist + ADR-009; PRD open.
- reading value + billing date always manual.

## Next checkmark (after human approval)

Slice 06 — Lower-Reading Flagging & Confirmed Meter Replacement Flow (`FR-05.3`, `FR-06.2`, `BR-07(b)`, `BR-10`, `EC-37`, `EC-48`, `G-11`). **Not started.**
