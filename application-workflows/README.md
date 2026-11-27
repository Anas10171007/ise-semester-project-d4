# application-workflows/

Supporting area (ADR-006) — **not** a domain module.

- Coordinates multi-module use cases through `modules/<name>/published-interface/interface.py` only.
- Owns no domain data; contains **no domain business rules**.
- Never imports another module's `internal/`; never queries another module's tables directly.
- May coordinate transaction scope where an atomic outcome is required (e.g., ADR-008 forecast-history handoff, Slice 07).
- Slice 01 scaffold: only root-dashboard assembly + SQLite schema initialization coordination.
