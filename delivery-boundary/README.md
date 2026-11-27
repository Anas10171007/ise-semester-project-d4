# delivery-boundary/

Supporting area (ADR-007) — **not** a domain module.

- User interaction + presentation / view composition only.
- **No domain business rules**; **no direct module data access**; **no direct DB queries**.
- Cross-module workflows are coordinated by `application-workflows/`, not here (ADR-006).
- Slice 01 scaffold: semantic HTML + plain CSS + vanilla JS allowed; server-rendered Jinja2; `GET /` root dashboard.
