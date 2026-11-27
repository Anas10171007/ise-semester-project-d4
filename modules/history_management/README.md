# History Management

**Status:** Slice 07 implemented (was scaffold).

## Responsibility (architecture.md §5, ADR-002, ADR-008)
Preservation and retrieval of historical forecast records.

## Slice 07 implemented
- `internal/` repository + `published-interface/`; owns `history_forecast`.
- `archive_forecast(current)` preserve superseded CURRENT; `list_history`, `get_history_entry`; read-only retrieval.
- **ADR-008 atomic:** only superseded current preserved; **no intermediate/failed calculations**; nothing deleted; no reading history (Reading Management owns); no calculation. **Application Workflows coordinates preserve-previous + replace-current in ONE SQLite transaction; all-or-nothing; rollback.**
- no retention-period claim (OQ-10); `history_*` prefix; `initialize_schema`.
- no scenario; no scheduler; no new tech.

## Boundary
Cross-module access only via `published-interface/`; `internal/` private. Does not calculate forecasts or own meter readings. Called by `application-workflows/recalculate_forecast`, not by Forecasting Engine directly.

## Open questions preserved
OQ-10 retention; no invented. PRD not rewritten.
