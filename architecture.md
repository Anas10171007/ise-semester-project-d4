# Architecture — Household Electricity Consumption Forecasting Application

**Status:** Team-approved architectural context, 10 November 2026  
**Architecture style:** Modular Monolith  
**Primary requirements source:** `Final_Validated_PRD.md` (source artifact status caveat applies; see below)

> **Requirements-status caveat:** The supplied PRD labels itself a final artifact prepared for Deliverable 2 but explicitly states it is not yet human/team-final-validated. OQ-01–OQ-24 and G-01–G-12 remain open, and no application or NFR tests have been executed. This architecture records the team's architectural decisions; it does not claim PRD validation, resolve product open questions, or establish implementation/test results.

> **TA-requirements update (15 November 2026):** Three requirements provided by the Teaching Assistant were added to the PRD as FR-16 (historical data CSV export), FR-17 (monthly electricity consumption target) and FR-18 (printable monthly consumption report), with OQ-25–OQ-36. They were provided by the TA and added to the PRD by the team; their wording was confirmed by the team (PRD §12.11.1). This update is an incremental documentation refinement: no ADR, no D-02–D-15 decision, no module, ownership, dependency or technology choice was changed. The placements described in §3.1 and §10.1 were approved as mappings (PM-01–PM-03) and ASR-12 was accepted on the project lead's reported team acceptance (D-31, 15 November 2026); details are decided in D-16–D-30. No architectural question from these requirements remains open (the team's Architecture Process Evidence (§11)).

## 1. System overview and intent

The product is intended for residential household bill-payers in Pakistan. It helps users understand manually entered meter readings, estimate end-of-billing-cycle electricity consumption, understand forecast uncertainty, monitor the 200-unit threshold and any configured thresholds, and make informed consumption decisions before the next bill arrives.

Forecasting uses available meter readings, appliance information and remaining billing-cycle days. Actual readings must remain distinguishable from projected consumption. Billing implications may be explained only when applicable provider tariff and eligibility information is verified. Bill images, if supported, are optional reference attachments only; OCR and automatic extraction are out of scope.

## 2. Architectural goals and drivers

- Preserve clear responsibility boundaries across ten domain modules.
- Keep the initial system deployable as one application without the operational complexity of microservices.
- Protect accepted readings, meter/billing baselines and relevant forecast history.
- Recalculate forecasts when relevant inputs change and preserve prior current forecasts when replaced.
- Keep typical-use forecasts, what-if scenario results and normal warning states separate.
- Make forecast uncertainty and potentially outdated data visible without inventing confidence or accuracy rules.
- Evaluate the mandatory 200-unit threshold and configured thresholds while keeping warnings in-app.
- Avoid unapproved external services, technology choices and product features.
- Make the architecture understandable and enforceable by a subsequent AI coding agent.

## 3. Architecture-significant requirements (ASRs)

| ASR | Source requirements / constraints | Architectural significance and concern |
|---|---|---|
| ASR-01 Forecast calculation and recalculation | FR-11, FR-04, BR-06, BR-12, CON-01, CON-02 | Forecast calculation needs a distinct owner and controlled inputs/outputs; calculation method and minimum defensible inputs remain OQ-17. |
| ASR-02 Forecast performance | NFR-01, FR-11 | Reading submission and forecast update have a five-second target under normal test conditions; workload and test environment remain TBD. |
| ASR-03 Separate billing-cycle and meter baselines | FR-06, BR-09, BR-10, CON-09, FR-11.4 | Readings and forecasts must retain correct cycle/meter associations; baseline changes must not silently transfer or rewrite old records. |
| ASR-04 Data integrity and history preservation | NFR-04, FR-05, FR-06, FR-11.4, FR-13, BR-21 | Accepted readings and historical records must survive invalid inputs, recalculation and baseline changes; retention/deletion/export remain OQ-10. |
| ASR-05 Reading validation and safe updates | FR-05, FR-11.5, BR-07, BR-21 | Invalid or inconsistent input must not replace valid state; Reading Management owns validation and accepted-reading records. Exact validity rules remain OQ-14. |
| ASR-06 Threshold evaluation and warning-state management | FR-03, FR-12, BR-01–BR-05, BR-13–BR-15, BR-18, BR-20 | Threshold evaluation and warning state require clear ownership; mandatory 200-unit warning and in-app-only delivery must be preserved. |
| ASR-07 Forecast transparency and uncertainty | NFR-03, FR-04, FR-12, BR-06, BR-08, CON-03 | Actuals and projections must be distinct; confidence and outdated status need explicit ownership, while detailed rules remain open. |
| ASR-08 Appliance scenarios and forecast separation | FR-02, BR-16, BR-17, CON-07 | Scenario inputs/results must not become actual readings or change normal forecasts/warnings; scenario evaluation needs a separate path. |
| ASR-09 Primary data-entry usability | NFR-02, FR-01 | Initial user task has a two-minute/90% target for representative testers; test conditions remain TBD. |
| ASR-10 Verified billing information (conditional) | FR-08, BR-11, CON-08 | Billing explanations depend on verified provider/tariff data; forecasting must remain independent of tariff availability. Official sources and provider coverage remain open. |
| ASR-11 Persistent household data and platform boundaries (conditional) | FR-07, FR-01.3, NFR-04 | These requirements may raise storage, privacy and platform-boundary concerns. They do not establish an authentication or authorization design; retention, attachment handling and platform/access details remain unresolved under OQ-10, OQ-12, OQ-22 and OQ-23. No access-control architecture is approved (D-13). |
| ASR-12 Monthly consumption target ownership and separation from the mandatory threshold (conditional; D-31) | FR-17, BR-05, BR-13, D-16–D-18 | User-defined target data is owned by Household Management and must stay separate from the mandatory 200-unit threshold, configured thresholds and normal warning states. |

### 3.1 Impact assessment of TA-provided requirements FR-16–FR-18 (15 November 2026)

The ASR register above (ASR-01–ASR-11) is unchanged. The three TA requirements were assessed for architecture significance and **not** automatically classified as ASRs.

| Concern | Assessment | Register handling |
|---|---|---|
| Read-only retrieval and export integrity (FR-16; FR-18.4 derived) | Reinforces the existing integrity concern: reading and forecast-history records must not be changed by an export or report. Uses existing owners and published interfaces. | Falls under existing ASR-04 (NFR-04, BR-21); no new ASR. |
| Historical data access and preservation | Reading Management and History Management already own and retrieve history (D-06, ADR-008). Retention, deletion and export policy remain OQ-10. | Existing ASR-04 / ASR-03; no change. |
| Actual-versus-forecast distinction in the report (FR-18.3) | Reinforces the existing requirement that actuals and projections remain distinguishable (CON-03, FR-04.2). | Falls under existing ASR-07; no new ASR. |
| Report data composition and previous-cycle comparison (FR-18) | Composition across Reading Management, Baseline Management and forecast owners is cross-module coordination (ADR-006). The comparison measure, missing-data behavior and final-forecast meaning were decided as D-23–D-25, and the comparison rule is placed in Reading Management (D-26). | No new ASR; printing decided as D-30. |
| Separation of a user target from the mandatory 200-unit threshold (FR-17) | Must not alter normal warning state or the mandatory warning (BR-05); reinforces the intent of ASR-06. | Existing ASR-06; no change. |
| Monthly target ownership and lifecycle (FR-17) | **Decided as D-16–D-18 (15 November 2026; accepted by the project lead):** Household Management owns the target value, which can be edited or removed at any time and persists across cycles until changed or removed. Threshold Management does not own it. | See proposed ASR-12 below (acceptance still pending). |

**ASR-12 — Monthly consumption target ownership and separation from mandatory threshold (conditional; accepted under D-31 on the project lead's reported team acceptance, 15 November 2026).** Source: FR-17, BR-05, BR-13, OQ-28–OQ-32. Concern: a user-defined target introduces new user-owned data (owner: Household Management, D-16) and it must remain separate from the mandatory 200-unit threshold and normal warning states. Added to the ASR register as ASR-12 without changing ASR-01–ASR-11.

**Architectural questions:** OAQ-01 (**resolved: D-16–D-18**), OAQ-02 (**resolved: D-19**), OAQ-03 where a comparison or alignment rule lives (**resolved: D-26 and D-20**) and OAQ-04 whether exports/reports are stored (**resolved: D-27**). No architectural question from the TA additions remains open, and product questions OQ-25–OQ-36 are decided (PRD §12.12, §12.14, §12.15). See the team's Architecture Process Evidence (§11).

## 4. Selected architectural style

### Modular Monolith

The application is one deployable application organized into ten cohesive domain modules. Modules communicate in-process through published interfaces. A shared database is permitted, but each module logically owns its data and other modules must not directly access or modify its internal records.

**Why selected:** The domain has ten distinct responsibilities that benefit from modular boundaries. A conventional layered structure risks concentrating domain logic in broad layers. Microservices would add deployment, network communication and distributed consistency complexity without an approved need for independent deployment or scaling. A modular monolith balances separation of responsibilities with manageable initial complexity.

## 5. Modules and responsibilities

| Module | Responsibility / owns | Boundary and exclusions |
|---|---|---|
| Household Management | Household-level information and context; the monthly consumption target value (D-16) | Does not own readings, baselines, forecasts or tariff rules, and does not compute target progress from readings. |
| Reading Management | Manual meter-reading entry, validation, accepted readings and reading history. Derives actual cycle-to-date consumption and the cycle-to-cycle consumption difference from accepted readings and exposes them through its published interface (D-19, D-26) and the target-progress figures (D-28). | Does not calculate forecasts or own billing-cycle/meter baselines. It has a one-way dependency on Baseline Management's published interface for required baseline information; Baseline Management must not depend back on Reading Management. |
| Baseline Management | Billing-cycle and meter-baseline information; remaining billing-cycle days | Does not own meter readings or validate them. It exposes baseline information through its published interface and has no reverse dependency on Reading Management. Application Workflows coordinates workflows involving both modules; no circular dependency is introduced. |
| Forecasting Engine | Forecast calculations, current forecast results, confidence and potentially outdated forecast status | Does not own historical forecast records, billing tariff information, scenario definitions or normal warning state. |
| Threshold Management | Threshold configuration/evaluation and normal warning states | Normal warning states are separate from scenario-only threshold indications. |
| Appliance Management | Appliance information and typical-use information | Does not control appliances or assert that planned usage is followed. |
| Scenario Management | User-created what-if scenarios, planned usage limits and saved scenario results | Scenario results remain separate from actual readings, normal forecasts and normal warning states. Scenario-only threshold comparison is permitted. |
| Billing Information | Selected electricity provider information and verified tariff information; billing explanations | Billing explanations require applicable verified information. Forecasting must not depend on tariff availability. |
| History Management | Preservation and retrieval of historical forecast records | Does not own meter-reading history; Reading Management owns that history. |
| Guidance Management | User-facing explanations and consumption guidance | Does not independently alter forecast confidence/status, readings, forecasts or warning states. |

### Supporting areas (not domain modules)

- **`application-workflows/`** coordinates operations involving multiple modules through their published interfaces. It owns no domain data and contains no domain business rules. It is not an eleventh domain module.
- **`delivery-boundary/`** handles user-facing interaction, presentation and view composition. It contains no domain business rules and does not access module data directly.

## 6. Interfaces, dependencies and interaction rules

1. A module may expose functionality only through its published interface.
2. Other modules and supporting areas must not access a module's internal code or data directly.
3. Communication is in-process; no internal remote API, message broker or event bus is approved.
4. Cross-module workflows are initiated/coordinated by `application-workflows/` through published interfaces.
5. Delivery Boundary calls published interfaces for presentation needs; it does not coordinate domain workflows or own business rules.
6. Reading Management requests required baseline information through Baseline Management's published interface. This is a one-way dependency from Reading Management to Baseline Management (D-09 Decision 1).
7. For workflows requiring both modules, Application Workflows coordinates the overall use case and the calls through the modules' published interfaces. Preserve the one-way Reading Management-to-Baseline Management dependency; do not introduce a reverse dependency or a circular dependency (D-09 Decision 2).
8. Scenario Management requests calculations from Forecasting Engine through its published interface. Scenario results remain separate from normal forecasts.
9. Scenario-only threshold comparison is separate from normal warning-state evaluation; it must not modify normal warning states.
10. Application Workflows coordinates Forecasting Engine ↔ History Management handoff when a new current forecast replaces the previous current forecast.

## 7. Data responsibilities and persistence

- One shared database with logical module ownership is approved; no database product, schema, ORM or repository technology is selected.
- Each module owns its data and persistence responsibilities. Other modules access that information only through published interfaces.
- Reading Management owns current and superseded meter readings. Old readings retain their original meter/baseline associations.
- Baseline Management owns billing-cycle and meter-baseline information.
- Forecasting Engine owns calculations and the current forecast result.
- History Management owns preservation and retrieval of historical forecast records.
- When a new forecast replaces the current forecast, preservation of the previously current forecast and replacement of the current forecast must behave atomically: both succeed or neither takes effect. Exact transaction implementation remains open.
- Do not store intermediate calculations or forecasts that never became current in forecast history; preserve superseded current forecasts only.
- Scenario Management stores scenarios and associated results separately from actual readings and normal forecasts.
- Billing Information owns provider and verified tariff information.
- No persistence responsibility is assigned to Guidance Management by the current decisions; whether it needs persisted data remains undecided.
- Retention period, deletion/export behavior, attachment storage and privacy policy remain unresolved; do not claim indefinite retention.
- FR-16 export and FR-18 report generation are read-only with respect to module-owned data and are generated on demand; neither the export nor the report is stored (D-27).
- Household Management owns the FR-17 monthly consumption target value (D-16). It persists across billing cycles until changed or removed (D-18); no history of past targets is stored, and any such history depends on OQ-10. Threshold Management does not own it.

## 8. External systems and integrations

No external service dependency is approved for the initial architecture without a documented requirement and explicit team approval. Do not assume smart-meter integration, OCR, external notification services, tariff/provider APIs, cloud services, or identity providers. In-app warnings are the approved warning channel. Bill images are optional reference attachments only; no OCR or automatic extraction is in scope.

## 9. Architectural constraints and explicit non-decisions

- Do not introduce microservices, distributed messaging, remote internal APIs or an API gateway.
- Do not introduce external services without documented requirement and team approval.
- Do not introduce authentication/authorization architecture or assume accounts, multi-user or multi-household support; this is deferred (D-13).
- Do not choose a programming language, framework, database product, ORM, deployment platform, hosting provider, attachment store or CI/CD system without a documented decision.
- Do not introduce schedulers or daily background recalculation. Recalculation is triggered by relevant input changes; freshness is checked when forecast is requested or displayed.
- Do not add OCR, automatic meter reading, appliance control, SMS/email/push notifications or unapproved billing claims.
- Do not treat proposed solutions in PRD Appendix C as accepted product decisions. The PRD's OQs and Gs remain open.
- Atomicity is a required outcome where explicitly decided, but exact transaction mechanism is deliberately deferred.
- The TA-provided capabilities (FR-16–FR-18) introduce no new domain module, database product, framework, language, external service or integration, message broker, authentication or authorization decision, scheduler or background process. CSV is a file format, not a technology selection; no printing technology or report file format is selected (print-ready view, D-30).
- Target progress is evaluated when displayed or requested; no scheduler or time-driven recalculation is introduced.

## 10. Essential workflows

1. **Household setup and baseline configuration:** Delivery Boundary gathers user-provided household/cycle/meter details; Application Workflows coordinates Household Management and Baseline Management through published interfaces. Optional provider details are passed to Billing Information; they are not prerequisites for consumption forecasting.
2. **Manual meter-reading submission and validation:** Delivery Boundary submits reading details; Application Workflows coordinates the use case, and Reading Management requests required baseline information through Baseline Management's published interface before validation/acceptance. Preserve this one-way dependency; do not add a reverse dependency. Invalid readings do not replace valid state. Exact validation rules remain OQ-14.
3. **Forecast calculation and recalculation:** A relevant accepted input change triggers Application Workflows to coordinate Baseline Management and Forecasting Engine. Forecasting Engine calculates and owns the current forecast. No daily scheduler is introduced. If no defensible calculation is possible, the product must not invent a numeric rate/total; detailed calculation inputs remain OQ-17.
4. **Threshold evaluation and in-app warnings:** After a valid forecast recalculation or threshold-setting change, Application Workflows coordinates Threshold Management. Normal warning states use the actual/current forecast path; warnings are in-app only. The mandatory 200-unit warning is not suppressed by low confidence.
5. **What-if scenario creation and evaluation:** Scenario Management stores the scenario and planned usage limits, requests a scenario calculation from Forecasting Engine, and may coordinate a separate scenario-only threshold comparison. Results are labeled and stored separately; normal forecasts and warning states are unchanged.
6. **Historical forecast preservation and retrieval:** When a new forecast replaces the current forecast, Application Workflows coordinates Forecasting Engine and History Management. The previous current forecast is preserved atomically with replacement. History Management retrieves historical forecast records; Reading Management independently retains meter-reading history.

### 10.1 Provisional interaction sketches for TA-provided requirements (not approved workflows)

The six workflows above are the D-15 approved set and are unchanged. The sketches below show how FR-16–FR-18 could fit existing boundaries. They were approved as mappings PM-01–PM-03 under D-31 (on the project lead's reported team acceptance), with details decided in D-16–D-30; they are not additions to the D-15 workflow set and do not alter D-15.

1. **FR-16 CSV export.** Delivery Boundary receives the user's export request; Application Workflows coordinates read-only retrieval through published interfaces: Reading Management (all accepted readings with their original meter/baseline associations), History Management (all historical forecast records) and Baseline Management (billing-cycle information). Delivery Boundary presents one row per reading or forecast record with fixed columns, empty fields where a value does not apply (D-20, D-21, D-22). The current forecast is not exported. No module writes data, and nothing is stored (D-27).
2. **FR-17 monthly target.** Delivery Boundary captures the target and displays progress; Application Workflows coordinates the cross-module parts. Progress uses actual recorded consumption for the current billing cycle (Reading Management data and Baseline Management cycle context), never forecast values. The target is kept distinct from Threshold Management's mandatory 200-unit threshold and normal warning states and must not change them. The target value is owned by Household Management (D-16) and can be edited or removed at any time (D-17); actual cycle-to-date consumption is derived by Reading Management and exposed through its published interface (D-19), then passed on by Application Workflows.
3. **FR-18 printable report.** Delivery Boundary requests and presents the printable view; Application Workflows coordinates retrieval of billing-cycle dates (Baseline Management), the cycle-to-cycle actual consumption difference (Reading Management, D-19/D-26) and the current forecast (Forecasting Engine, D-25). Actual and forecast values are labeled distinctly; the comparison is actual against actual (D-23); if the previous cycle is unavailable the comparison shows "not available" (D-24). The report is generated on demand and not stored (D-27). The report is a print-ready view printed through the user's device, with no separate file format (D-30).

In all three sketches Application Workflows holds no domain rules or data, Delivery Boundary holds no domain rules and accesses no module data directly, and every cross-module access uses published interfaces.

## 11. Architecture diagram

```mermaid
flowchart TB
  User[Household bill-payer] --> UI[Delivery Boundary\ninteraction and view composition]
  UI --> WF[Application Workflows\ncross-module coordination]
  WF --> HM[Household Management]
  WF --> RM[Reading Management]
  WF --> BM[Baseline Management]
  WF --> FE[Forecasting Engine]
  WF --> TM[Threshold Management]
  WF --> AM[Appliance Management]
  WF --> SM[Scenario Management]
  WF --> BI[Billing Information]
  WF -->|coordinates atomic current-forecast/history handoff| HST[History Management]
  WF --> GM[Guidance Management]
  SM -->|published interface: scenario calculation| FE
  RM -->|published interface: requests baseline information| BM
  subgraph DB[One shared database — logical ownership per module]
    D1[(Household-owned data)]
    D2[(Reading-owned data)]
    D3[(Baseline-owned data)]
    D4[(Forecast-owned current result)]
    D5[(Threshold-owned data)]
    D6[(Appliance-owned data)]
    D7[(Scenario-owned data)]
    D8[(Billing-owned data)]
    D9[(History-owned records)]
  end
  HM -. owns .-> D1
  RM -. owns .-> D2
  BM -. owns .-> D3
  FE -. owns .-> D4
  TM -. owns .-> D5
  AM -. owns .-> D6
  SM -. owns .-> D7
  BI -. owns .-> D8
  HST -. owns .-> D9
```

Diagram arrows indicate conceptual published-interface relationships and logical ownership, not finalized method signatures or a fully specified dependency graph. The Reading Management-to-Baseline Management arrow represents the approved one-way dependency; Application Workflows coordinates the combined use case without reversing that dependency. The forecast-history handoff is coordinated by Application Workflows, not a direct Forecasting Engine-to-History Management call. Guidance Management persistence has not been decided and is therefore not shown as owned database data. Exact interfaces and persistence mechanics remain future design work.

The diagram is unchanged by the TA-provided requirements: FR-16–FR-18 use the existing Application Workflows-to-module arrows. The monthly target is held in the existing Household Management-owned data (D-16), so no new diagram element is needed.

## 12. ADR index

- [ADR-001 Modular Monolith Architecture](docs/adr/ADR-001-modular-monolith.md)
- [ADR-002 Module Responsibilities and Boundaries](docs/adr/ADR-002-module-responsibilities.md)
- [ADR-003 Data Ownership and Persistence](docs/adr/ADR-003-data-ownership-persistence.md)
- [ADR-004 Inter-Module Communication](docs/adr/ADR-004-inter-module-communication.md)
- [ADR-005 External Services and Integrations](docs/adr/ADR-005-external-integrations.md)
- [ADR-006 Cross-Module Workflow Coordination](docs/adr/ADR-006-workflow-coordination.md)
- [ADR-007 Presentation and View Composition](docs/adr/ADR-007-presentation-boundary.md)
- [ADR-008 Forecast History Ownership](docs/adr/ADR-008-forecast-history-ownership.md)

Further team-approved refinements D-02 through D-15 are captured in the team's Architecture Process Evidence. They refine responsibilities and workflow rules; they do not imply extra ADRs or unapproved implementation choices.
