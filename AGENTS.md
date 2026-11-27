# AGENTS.md — Coding Agent Instructions

## Product intent and source of truth

Build the Household Electricity Consumption Forecasting Application only within the scope and decisions documented in `Final_Validated_PRD.md`, `architecture.md`, and `docs/adr/`. The product helps residential household bill-payers in Pakistan understand manually entered readings, transparent end-of-cycle consumption estimates, uncertainty, thresholds and consumption guidance.

**Important:** The supplied PRD explicitly states it is not yet human/team-final-validated; OQ-01–OQ-24 and G-01–G-12 remain open. Do not represent these questions as resolved. Do not turn proposals in PRD Appendix C into requirements. FR-16–FR-18 and OQ-25–OQ-36 are TA-provided additions that are also not validated; see the section below. Where a requirement depends on an open question, preserve the provisional status and ask for human direction before implementing a behavior that requires the answer.

## Architecture to preserve

- Use the approved Modular Monolith architecture.
- Preserve the ten domain modules and their responsibilities in `architecture.md`.
- Keep `application-workflows/` and `delivery-boundary/` outside the ten domain modules; neither is an eleventh domain module.
- Each module exposes cross-module capabilities only through `published-interface/`.
- Keep module implementation and owned data inside its `internal/` boundary.
- Communication is in-process. Do not add internal remote APIs, message brokers or event buses.
- Use one shared database with logical module ownership. No database product or ORM has been selected.

## Dependency and data-access rules

1. Never access another module's internal code, tables, repositories or data structures directly.
2. Use only the owning module's published interface.
3. `application-workflows/` coordinates multi-module use cases through published interfaces. It must not contain domain business rules or own domain data.
4. `delivery-boundary/` handles user interaction and view composition only. It must not contain domain business rules, access module persistence directly, or replace Application Workflows as the cross-module coordinator.
5. Reading Management requests required baseline information through Baseline Management's published interface. This is an approved one-way dependency from Reading Management to Baseline Management. For workflows requiring both modules, Application Workflows coordinates the overall use case and calls through published interfaces. Do not add a reverse Baseline Management-to-Reading Management dependency or create a circular dependency.
6. Scenario Management requests calculations from Forecasting Engine through its published interface. Keep scenario results separate from the normal forecast.
7. Scenario-only threshold comparison must not alter normal warning states.
8. Application Workflows coordinates forecast-history handoff. When a new forecast replaces the current forecast, preserve the previous current forecast and replace the current forecast as one atomic outcome (both succeed or neither takes effect). Do not store intermediate calculations or forecasts that never became current.

## Ownership rules

- Reading Management owns current and historical/superseded meter readings.
- Baseline Management owns billing-cycle and meter-baseline information.
- Forecasting Engine owns calculations, current forecast results, confidence and potentially outdated status.
- History Management owns historical forecast records and their retrieval.
- Threshold Management owns threshold configuration/evaluation and normal warning states.
- Scenario Management owns scenarios, planned usage limits and saved scenario results.
- Billing Information owns selected provider and verified tariff information.
- Household Management owns the monthly consumption target value (D-16, FR-17).
- Reading Management derives actual cycle-to-date consumption from accepted readings via its published interface, using baseline information from Baseline Management (D-19). Never derive it in Application Workflows or Delivery Boundary, and never substitute forecast values; return "unavailable" instead of inventing a value.
- Guidance Management prepares user-facing explanations; it cannot independently change forecast confidence/status. No Guidance Management persistence responsibility has been decided; do not assume or add owned persisted data without human approval.
- Appliance Management owns appliance and typical-use information.

## Product and scope constraints

- Meter readings are entered manually. Do not add smart-meter integration or automatic reading.
- Bill images, if supported, are optional reference attachments only. Do not implement OCR, extraction, image-based validation or auto-population.
- Warnings are in-app only. Do not add SMS, email or push notifications.
- Do not add appliance control or assume a planned usage limit is followed.
- Do not mix actual readings, typical-use forecasts and what-if forecasts.
- Do not let planned usage limits change normal forecasts or normal warning states.
- Do not make billing explanations without verified applicable provider/tariff/eligibility information. Forecasting must continue independently when tariff data is unavailable.
- Do not claim universal provider coverage, protected status, recovery periods, bill amounts, savings or guaranteed forecast accuracy without approved evidence.
- No daily scheduler or time-driven automatic recalculation is approved. Recalculate on relevant input changes; check potentially outdated status when a forecast is requested or displayed.
- The mandatory 200-unit threshold must be evaluated as specified by the PRD; low confidence must not suppress its warning.

## Technology and external dependency restrictions

No programming language, framework, database product, ORM, deployment platform, hosting provider, identity provider, attachment-storage service, external tariff service, CI/CD tool or third-party integration has been approved. Do not select or add one without documenting the need, alternatives, trade-offs and obtaining explicit human/team approval. Do not add authentication, authorization, accounts, multi-user or multi-household support; access-control design is deferred.

## Structure conventions

Follow the approved initial structure in `architecture.md` and D-14 in the architecture process evidence. Domain modules should be located under `modules/`, each with `README.md`, `published-interface/` and `internal/`. Keep cross-module workflow coordination under `application-workflows/` and presentation under `delivery-boundary/`. The proposed `tests/architecture-conformance/` area is reserved for future architecture checks; do not claim tests exist or pass unless actually implemented and run.

## TA-provided requirements FR-16, FR-17 and FR-18 (added 15 November 2026)

These three requirements were provided by the Teaching Assistant and added to the PRD (Section 4.3). They were provided by the TA and added to the PRD by the team, who confirmed their wording (PRD §12.11.1). OQ-25–OQ-36 were decided as D-16–D-18, D-20–D-25 and D-28–D-30, and the mappings and ASR-12 were approved as D-31, all on the project lead's reported team acceptance. Do not go beyond these decisions.

- **FR-16 CSV export:** read-only and generated on demand (D-27). Retrieve readings via Reading Management, historical forecasts via History Management and billing-cycle information via Baseline Management, coordinated by `application-workflows/` and presented through `delivery-boundary/`. One row per reading or historical forecast record with columns reading date, recorded value, forecast date, forecast value, billing cycle; empty fields where not applicable; all history, no range filter; no current forecast (D-20–D-22). Never modify stored records.
- **FR-17 monthly target:** the target must stay distinct from the mandatory 200-unit threshold and must not alter it, configured thresholds or normal warning states. Progress uses actual recorded consumption of the current billing cycle, never forecast values. **Household Management owns the target value (D-16); do not assign it to Threshold Management.** The user may edit or remove it at any time (D-17) and it persists across cycles until changed or removed (D-18); store no history of past targets. Valid values: greater than 0 and strictly below 200, one decimal place (D-29). Progress display: consumed to date, target, remaining and percentage used, from actual recorded consumption, labeled "recorded to date"; at or past the target show remaining 0 with no alert; "no recorded consumption yet" when there is none; nothing without a target (D-28). Reading Management provides the progress figures. Do not add target-based alerts.
- **FR-18 printable report:** generated on demand, not stored (D-27), from existing published interfaces. Compare actual consumption of the report's cycle with the previous cycle's actual consumption, as a difference in units, computed by Reading Management (D-23, D-26); show "not available" when the previous cycle is unavailable (D-24); the forecast is the current forecast at generation, labeled as an estimate (D-25). Clearly distinguish actual from forecast values. Printing is a print-ready view printed through the user's device; add no PDF or other file format (D-30).
- No architectural or product question from the TA additions is open (OAQ-01–OAQ-04 and OQ-25–OQ-36 decided). Do not extend beyond the recorded decisions; ask the human team about anything new. Also:
- These requirements add no module, technology, external service, authentication, scheduler or background process. No new ADR exists for them.

## Handling ambiguity and conflicts

- Follow the validated requirements and accepted ADRs, but respect the PRD's explicit validation-status caveat.
- If a requirement is unclear, contradictory, or blocked by an OQ/G item, stop the affected implementation decision and raise a concise question for the human team.
- Never invent product rules, formulas, confidence thresholds, provider facts, access policies, retention periods, UI behavior or acceptance-test outcomes.
- Do not silently resolve open questions by choosing a proposal from an appendix or by relying on general industry practice.
- If the PRD, architecture and ADRs conflict, identify the conflict and ask the team. Do not silently rewrite an accepted ADR.
- Any architecture change requires a proposed ADR/update and explicit human approval before adoption.

## Actions requiring human approval

Obtain approval before:
- adding/removing/merging domain modules or changing module ownership;
- changing architectural style, dependency direction, communication style or data ownership;
- introducing technologies, external services, authentication or background scheduling;
- changing atomicity/history-preservation requirements;
- resolving a product OQ or G item;
- changing a normative PRD requirement or scope constraint.

## Reporting

When proposing or completing work, state which requirements and ADRs it supports, list any assumptions or open questions, and distinguish implemented behavior from proposed design and tested behavior. Never claim tests passed unless they were executed and results are available.
