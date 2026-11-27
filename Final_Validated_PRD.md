# Household Electricity Consumption Forecasting Application — Final PRD Artifact

> **Document status (26 October 2026):** Final PRD *artifact prepared for the requested Deliverable 2 filename*, based on Revision 20; **not yet human/team-final-validated**. Recorded working decisions and the Revision 18 acceptance of NFR targets are reflected, but the independent critique’s verbatim source and individual/formal team approval evidence are unavailable. All OQ-01–OQ-24 and G-01–G-12 remain open. No application, acceptance, performance, or usability tests were executed or passed. See Section 13 and the companion `Final_PRD_Validation_Report.md`.
>
> **Evidence hierarchy:** `Deliverable-2 (1).pdf` sets assignment requirements; `AI-Assisted_RE_Process_Evidence_Corrected.pdf` supplies the corrected process and scope evidence; `PRD_Critique_Human_Validation_Log_Revision_8.docx` records review dispositions and their approval limits; `PRD_Revision_20_Submission_Candidate.md` is the preserved editing baseline; `PRD_Revision_20_Audit_Report.md` is an audit aid whose assertions were checked. `INTRO TO SOFTWARE ENGINEERING (SE-1001).pdf` (historical D2 source) and `Draft PRD.md` inform provenance only. The original independent critique was not supplied.
>
> **Note:** This is a product specification, not an implementation plan. Existing NFR targets were **recorded as accepted in Revision 18**, but their achievement remains untested. The document owner reports 25 independent-critique findings approved for follow-up; their verbatim independent source was not supplied. Approval of follow-up work is not approval of every revised sentence. AI document checks do not constitute formal human/team sign-off or software test results.

> **Revision 21 addendum (15 November 2026) — TA-provided additions:** Three requirements supplied by the Teaching Assistant (TA) have been added as **FR-16, FR-17 and FR-18** (Section 4.3), with draft acceptance criteria AC-16–AC-18 and gaps G-13–G-15 (Section 10.2), open questions **OQ-25–OQ-36** (Section 11) and provenance in Appendix D. These additions are additive only: every statement above and every baseline section (FR-01–FR-14, BR-01–BR-21, NFR-01–NFR-04, CON-01–CON-10, FL-01–FL-07, EC-01–EC-48, AC-01–AC-14, AC-X1–AC-X8, OQ-01–OQ-24, G-01–G-12) is unchanged. The baseline status statements in this header (including "OQ-01–OQ-24 and G-01–G-12 remain open") describe the original baseline only and do **not** extend to the TA additions, whose wording was confirmed by the team (Section 12.11.1). No implementation or test is claimed.

## 1. Product Overview and Problem

### 1.1 Overview

The proposed product is a household electricity-consumption forecasting application for residential household bill-payers in Pakistan. It helps users understand manually entered meter readings, estimate end-of-cycle electricity consumption, understand forecast uncertainty, and make informed consumption decisions before the next bill arrives.

Forecasting uses available meter readings, appliance information, and remaining billing-cycle days. The product compares projected end-of-cycle consumption with the mandatory 200-unit monitoring threshold and any configured thresholds. It preserves relevant history when a new billing cycle or meter replacement requires a new baseline.

Billing implications may be explained only when applicable provider-specific tariff and eligibility information is verified. Provider coverage at launch and the verification/update process remain unresolved (OQ-01, OQ-02, OQ-13).

### 1.2 Problem Statement

A household bill-payer may not know how much electricity the household has consumed during the current billing cycle or how likely consumption is to reach or exceed 200 units before the cycle ends. This uncertainty can make it difficult to make informed decisions before receiving the next bill. The product provides a transparent, revisable estimate and communicates its limitations without presenting a forecast as a measured fact or making unsupported billing claims.

### 1.3 Intended User

A person responsible for understanding or paying a residential household electricity bill in Pakistan, whether or not they are the registered account holder. Supporting every Pakistani residential electricity provider at launch is not a confirmed commitment.

### 1.4 Product Intent

Help residential household bill-payers make informed electricity-consumption decisions during a billing cycle through transparent, revisable projections based on manually entered meter readings, available appliance information, and remaining billing-cycle days.

### 1.5 User Need

A household bill-payer needs a clear and timely understanding of household electricity consumption and projected end-of-cycle usage to understand proximity to the 200-unit threshold, recognize forecast uncertainty, and make informed consumption decisions during the billing cycle.

### 1.6 Rationale for the 200-Unit Threshold

Supported as the project's user/problem framing:

- The 200-unit level is the consumption level the intended user wants to monitor during the billing cycle. It is confirmed as a monitoring target (D2 §4.2, glossary entry "200-Unit Threshold").
- Deliverable 1 frames the problem around households whose monthly consumption is close to 200 units and states that users may discover an overshoot only after the bill arrives. Its problem statement also reports a protected-status effect and a six-month recovery period. These are claims recorded in the project/client problem framing, not independently verified tariff or regulatory facts (Deliverable 1, "Problem Statement" and "Client's POV").

Evidence limitation:

- The supplied project materials do not provide an official source independently verifying the billing, tariff, protected-status, or recovery-period consequences. The application must not present those consequences as verified fact unless applicable official evidence is identified and checked (FR-08, BR-05, BR-11).
- OQ-08 remains open for official evidence and for any further rationale needed to justify the mandatory 200-unit warning level. The 200-unit level is retained as the agreed monitoring target; this PRD does not independently validate the underlying tariff policy.

### 1.7 Document Conventions

- **Requirement language.** "Shall" marks a mandatory requirement. "Should" marks a recommendation that is not mandatory. "May" marks a permitted option.
- **Quality-target status.** The team's Revision 18 decision record accepts the existing NFR-01–NFR-04 targets as targets; acceptance is not proof that the application meets them. Earlier *Proposed* labels in historical revision notes describe their status before that recorded decision. Numeric targets and test conditions must still be measured and evidenced before any verification or pass claim.
- **One authoritative location per rule.** Each normative rule has one authoritative location, listed in Section 5.4. Other sections cross-reference it, summarize it, or verify it. If a summary and its authoritative location disagree, the authoritative location governs and the summary is a defect to be corrected. Acceptance criteria verify requirements; they do not define them.
- **"Preserve" and "retain".** These words mean that records are not overwritten, merged, or lost by the operations named in the requirement. They do not specify a retention period, deletion behavior, or export behavior (OQ-10).
- **"Forecast" without a qualifier** means the typical-use forecast (UL-15)†. The what-if forecast (UL-16) is always named explicitly.
- **Provisional.** An item marked "Provisional (OQ-nn)" depends on an unresolved open question. It cannot be fully verified as written until that question is decided, and no correctness claim is made for it.
- **† (clarified in Revision 2).** A † marks wording that was clarified in response to critique findings. The clarification is derived from the existing decisions cited next to it (business rules, flows, edge cases, or D2 text). The document owner reports that the team confirmed these clarifications on 2026-10-25 (D-02, Sections 12.2 and 12.4); separate meeting minutes or named approvals were not supplied with this revision.
- **TBD.** The information has not been assigned or decided in this review.

## 2. Goals and Non-Goals

### 2.1 Goals

The product has four primary user goals:

- **UG-01 — Understand threshold risk:** Know whether household electricity consumption is on track relative to the billing threshold.
- **UG-02 — Understand uncertainty and act:** Understand forecast uncertainty and receive guidance for making informed consumption decisions.
- **UG-03 — Preserve history across baselines:** Track a new billing cycle or meter replacement without losing relevant history.
- **UG-04 — Get an early estimate:** Receive a useful estimate using available information even when meter-reading history is limited.

The product supports these goals by distinguishing readings from projections, displaying confidence and data limitations, evaluating configured and mandatory thresholds, accepting valid reading updates, supporting appliance scenarios, preserving separate baselines, handling invalid and missed readings safely, and using only verified billing information for billing explanations. The mapping from each goal to the functional requirements and acceptance criteria is in Section 5.1.

### 2.2 Non-Goals

The product will not:

- Guarantee forecast accuracy, a specific bill amount, savings, protected status, or a financial outcome.
- Provide real-time monitoring or automatically read the physical meter.
- Require daily readings.
- Send SMS, email, push notifications, or other external notifications.
- Inspect bill images or perform OCR, extraction, validation, or automatic population of billing fields. Images are optional reference attachments only; reading and billing-date information must be entered manually.
- Automatically control appliances or verify adherence to planned usage limits.
- Include shared-flat bill splitting unless its scope and allocation rules are confirmed.
- Guarantee six-month recovery tracking or financial consequences without verified rules.
- Claim that all providers are supported or that all provider-specific billing data is verified at launch.
- Specify an unconfirmed technology stack, authentication approach, integration, or official data source.

## 3. Ubiquitous Language

### 3.1 Glossary

| ID | Term | Definition |
|---|---|---|
| UL-01 | Household bill-payer | Person responsible for understanding or paying the household electricity bill; need not be the registered account holder. |
| UL-02 | Residential connection | Electricity connection used for residential household consumption. |
| UL-03 | Meter reading | Value manually entered from the physical meter or electricity bill. |
| UL-04 | Billing cycle | Period to which current billing details and the consumption forecast apply. |
| UL-05 | Billing dates | Manually entered date information needed to establish the billing period; exact fields remain open (OQ-03). |
| UL-06 | Electricity consumption | Usage represented by meter-reading differences within a valid meter and cycle baseline. |
| UL-07 | Forecast | Estimate of projected end-of-cycle consumption, not a measured value or guarantee. |
| UL-08 | Forecast confidence | Low, Medium, or High label communicating uncertainty; the exact classification formula remains open (OQ-04). |
| UL-09 | 200-unit threshold | Mandatory forecast-warning level; billing consequences require separate verification (see Section 1.6). |
| UL-10 | Configured warning threshold | User-configured projected-consumption level that can trigger an in-app warning. |
| UL-11 | Protected status | Billing/eligibility concept requiring official verification before being represented as fact. |
| UL-12 | Tariff information | Provider-specific electricity rates or billing rules used only when verified and applicable. |
| UL-13 | Appliance information | User-entered household appliance and typical-usage information used to inform forecasts. |
| UL-14 | Planned usage limit | Intended appliance-usage limit; not proof of actual usage or physical control. |
| UL-15 | Typical-use forecast | Projection based on available readings and typical appliance usage. |
| UL-16 | What-if forecast | Separate scenario projection based on planned limits or changed assumptions. |
| UL-17 | Bill image | Optional reference attachment; the application does not inspect or extract information from it. |
| UL-18 | In-app warning | Warning displayed inside the application; no external notification is sent. |
| UL-19 | Outdated forecast | Forecast that may be less reliable because a reading is old or an expected update is missing; the exact conditions and timing remain open (OQ-16). |
| UL-20 | Forecast baseline | Starting reading and relevant billing-cycle or meter context used to calculate consumption. |
| UL-21 | Forecast history | Retained readings and forecasts associated with their relevant cycles and meter baselines; retention period, deletion, and export remain open (OQ-10). |
| UL-22 | Verified billing information | Applicable provider or eligibility information whose source and current applicability have been checked; update process remains open (OQ-01, OQ-02). |

D2 §5.3 provides the working vocabulary, while D2 §4.6 originally left team review pending. The later Revision 18 section of the human-validation log **records a team decision to confirm the proposed working definitions where consistent**; separate named approvals or meeting minutes have not been supplied to verify that report independently. This is the current documented working glossary, not proof of formal unanimous approval. Undefined candidate terms remain separately identified in Section 3.2.

### 3.2 Terms Used in This PRD That Are Not Yet Agreed Glossary Entries

These terms appear in requirements or rules but have no agreed definition. The working meaning shown is only an aid to reading this document and must be agreed by the team before it is treated as a definition.

| Term | Used in | Working meaning (not agreed) | Related open question |
|---|---|---|---|
| Valid / invalid reading | FR-05, BR-07 | A reading that passes or fails the validity rules. The rules are not defined. | OQ-14 |
| Potentially inconsistent reading | FR-05 | A reading that may be wrong but is not clearly invalid. Not defined. | OQ-14 |
| Threshold is "met" | BR-02 | The forecast is greater than or equal to the threshold value†. | OQ-18 |
| Armed / triggered threshold | BR-02, BR-03, BR-15, BR-18 | Armed: a qualifying upward crossing would trigger its warning. Triggered: its warning was raised and the forecast has not since fallen below it†. | OQ-19, OQ-20 |
| Missed reading | FR-05, BR-08 | An expected reading that has not been entered. What is "expected" is not defined. | OQ-16 |

## 4. Functional Requirements

Active functional requirements are FR-01 to FR-08 and FR-11 to FR-14 (12 requirements). FR-09, FR-10, and FR-15 are retired aliases consolidated into FR-01, FR-02, and FR-08 respectively (Section 12.3). Clause IDs (FR-nn.m) make each obligation individually referenceable and testable; they are parts of the core requirement, not separate core requirements. Where a clause cites a business rule, the business rule is the authoritative location (Section 5.4).

### 4.1 Data Elements Referenced by the Requirements

This table records which data elements the requirements refer to and which are still undefined. It is not a data schema.

| Data element | Defined in the sources | Still unresolved | Open question |
|---|---|---|---|
| Meter reading | Manually entered value from the meter or bill (UL-03) | Validity rules | OQ-14 |
| Billing-date information | Manually entered; needed to establish the billing period (UL-05) | Which date fields are required; partial and irregular cycles | OQ-03 |
| Bill image | Optional reference attachment only (BR-19) | File types, size limits, storage, retention | OQ-12 |
| Common household details | Saved and reused across cycles (FR-07) | Which fields are included | OQ-22 |
| Provider details | Saved and reused; used to decide whether provider-specific information applies (FR-07, FR-08) | Which fields are included; how a provider is identified or selected; provider changes | OQ-22, OQ-11, OQ-13 |
| Appliance information | Appliance entries with available typical-usage details (UL-13) | Which fields are included | OQ-22 |
| Planned usage limit | User-entered intended limit for an appliance (UL-14) | Unit, period, and whether it applies per appliance | OQ-22 |
| Custom threshold | User-configured projected-consumption level (UL-10) | Supported range and precision | OQ-06 |
| Tariff and eligibility information | Provider-specific, used only when verified (UL-12, UL-22) | Official sources; update frequency and responsibility | OQ-01, OQ-02 |

### 4.2 Requirements

**FR-01 — Manual Billing Entry**
- **FR-01.1** The system shall allow users to manually enter the meter reading and the billing-date information required for a billing cycle. The required date fields and the representation of partial or irregular cycles are open (OQ-03).
- **FR-01.2** The system shall request any required manual information that is missing, including when a bill image has been attached.
- **FR-01.3** The system shall allow users to optionally attach a bill image as a reference only, as specified in BR-19.
- **FR-01.4** The system shall provide a billing-entry screen. A single-screen layout is not required.
- **FR-01.5** Saving and reuse of common household and provider details is specified in FR-07.

**FR-02 — Appliance Management and Usage Scenarios**
- **FR-02.1** The system shall allow users to add, edit, and remove appliance information.
- **FR-02.2** The system shall allow users to enter available typical-usage details and planned usage limits (fields: OQ-22).
- **FR-02.3** The system shall present the typical-use forecast and the what-if forecast separately, as specified in BR-16.
- **FR-02.4** Planned usage limits shall affect only the what-if forecast. The system shall not treat a planned limit as actual consumption, assume the plan is followed, or imply physical appliance control (BR-16, CON-07).
- **FR-02.5** The system shall disclose incomplete or missing appliance information as a forecast limitation and shall continue to forecast where a forecast is otherwise possible (BR-17).

**FR-03 — Threshold Warnings**
- **FR-03.1** The system shall evaluate the forecast against the mandatory 200-unit threshold and all configured thresholds after each valid forecast recalculation and after any change to threshold settings.
- **FR-03.2** The system shall display threshold warnings inside the application only (BR-20).
- **FR-03.3** Triggering, repetition, dismissal, re-arming, and the presentation of several warnings at once shall follow BR-02, BR-03, BR-04, BR-14, BR-15, and BR-18.
- **FR-03.4** The system shall evaluate the mandatory 200-unit threshold after each valid forecast recalculation and raise one warning when that threshold is armed and the forecast meets or exceeds 200 units, including for initial and low-confidence forecasts, independently of any configured threshold. Repetition and re-arming follow BR-02, BR-03, and BR-05.
- **FR-03.5** The system shall display the default thresholds of 150, 170, and 190 units and shall allow users to add, edit, and remove custom thresholds, validating the values entered (BR-01, BR-13). Whether the default thresholds themselves may be removed is open (OQ-19).

**FR-04 — Forecast Confidence and Distinction**
- **FR-04.1** The system shall display a Low, Medium, or High confidence label for each displayed forecast.
- **FR-04.2** The system shall visually distinguish manually entered meter readings from projected consumption (CON-03).
- **FR-04.3** The system shall communicate uncertainty when limited or outdated information affects forecast reliability. What counts as limited information is open (OQ-17); what counts as outdated is open (OQ-16).
- **FR-04.4** Provisional (OQ-04): the rule that assigns a label is not decided. No classification formula is specified in this PRD.

**FR-05 — Invalid and Missed Reading Handling**
- **FR-05.1** The system shall validate each entered reading and request correction or confirmation when a reading is invalid or potentially inconsistent. The validity rules are open (OQ-14).
- **FR-05.2** An invalid reading shall not replace valid inputs or update the forecast. The previous valid forecast shall remain (BR-07, BR-21).
- **FR-05.3** A reading lower than the previous accepted reading for the same meter and billing cycle shall be flagged and held pending the user's response. The user shall either correct the entry or confirm a meter replacement. The system shall not decide between the two on the user's behalf (BR-07†).
- **FR-05.4** When an expected reading is missed, the system shall keep the previous forecast visible, mark it as potentially outdated, and not invent actual consumption (BR-08). What counts as a missed reading is open (OQ-16).

**FR-06 — New Billing-Cycle and Meter Baselines**
- **FR-06.1** The system shall establish a fresh baseline for each new billing cycle and shall not carry the previous cycle's consumption total into the new cycle (BR-09).
- **FR-06.2** When the user confirms a meter replacement, the system shall establish a separate baseline, shall not treat the new meter's reading as a continuation of the old meter, and shall preserve the old meter's history (BR-10†). How a replacement is declared and what the user must supply are open (OQ-15).
- **FR-06.3** The system shall keep readings and forecasts associated with the correct billing cycle and meter baseline (BR-21).
- **FR-06.4** The system shall reset cycle-specific warning states for a new billing cycle while retaining configured threshold values (BR-18).

**FR-07 — Saving and Reusing Household Details**
- **FR-07.1** The system shall retain common household and provider details for reuse and allow users to edit them. The fields included are open (OQ-22).
- **FR-07.2** The system shall pre-populate the saved common details in a subsequent billing cycle.
- **FR-07.3** The user shall enter a new meter reading and new billing dates for each billing cycle; these are not carried over from the previous cycle.
- **FR-07.4** Appliance information shall remain available until the user changes or removes it and shall not be treated as evidence of actual consumption.

**FR-08 — Verified Billing Explanations**
- **FR-08.1** The system shall explain billing implications only when applicable provider tariff and eligibility information is verified (BR-11).
- **FR-08.2** The system shall disclose when applicable provider-specific information is missing, outdated, unavailable, or unverified, including when provider coverage has not been verified.
- **FR-08.3** The system shall continue forecasting where possible when tariff information is unavailable (BR-11).
- **FR-08.4** The system shall not guarantee a bill amount, protected status, or financial outcome.
- **FR-08.5** The system shall not represent launch coverage as universal or confirmed for every residential electricity provider in Pakistan (CON-10, OQ-13).
- Dependencies: official sources (OQ-01), update responsibility (OQ-02), provider coverage (OQ-13).

**FR-11 — Valid Reading Submission and Forecast Recalculation**
- **FR-11.1** The system shall accept a valid meter reading at any point during the active billing cycle (CON-04).
- **FR-11.2** The system shall recalculate the remaining-cycle forecast using the valid reading and available cycle information. The remaining-day calculation depends on the billing-date fields (OQ-03); the calculation method is not specified (OQ-17).
- **FR-11.3** When reading history is limited, including when a user starts partway through a billing cycle, the system shall provide an initial forecast when the available inputs support a defensible calculation, rather than requiring extensive history (BR-06, BR-12, CON-02). It shall not invent a numeric rate or total when no defensible baseline/rate exists; it shall request the missing reading or baseline and explain the limitation. Two readings can establish an observed daily rate, but a total for the full billing cycle also requires a defensible cycle-to-date consumption basis. (Working decision; see Section 14 and OQ-17.)
- **FR-11.4** The system shall preserve previous readings and forecast history (BR-21).
- **FR-11.5** An invalid reading shall not be treated as a valid input (FR-05).

**FR-12 — Forecast Status and Threshold Proximity**
- **FR-12.1** The system shall display the latest entered reading, the projected end-of-cycle consumption, the relationship of the projection to the 200-unit threshold, the forecast confidence, and the outdated-data status where applicable.
- **FR-12.2** The latest reading shall be labeled as an entered reading and the projection as a forecast†. The relationship to the 200-unit threshold shall be based on projected end-of-cycle consumption, not on consumption entered so far. If a "units remaining" figure is shown, it shall state whether it is based on entered consumption or on projected consumption. The presentation form and wording are open (OQ-18).
- **FR-12.3** The display shall not imply real-time monitoring.

**FR-13 — Forecast Change Explanation and History**
- **FR-13.1** The system shall make a revised forecast distinguishable from the previous forecast when history exists.
- **FR-13.2** The system shall explain relevant changes in inputs or remaining cycle days when that information is available.
- **FR-13.3** The system shall not present a change in the forecast as an equivalent change in actual consumption.

**FR-14 — Actionable Consumption Guidance**
- **FR-14.1** When a threshold warning is triggered, the system shall provide consumption guidance where the information needed for guidance is available. What guidance contains and what counts as enough information are open (OQ-24).
- **FR-14.2** If the information is insufficient, the system shall disclose the limitation.
- **FR-14.3** Guidance shall not guarantee threshold avoidance, assume planned usage limits are followed, or imply physical appliance control.
- **FR-14.4** Warning triggers follow FR-03.

### 4.3 TA-Provided Additions (Revision 21 — team-confirmed)

**Status and provenance.** FR-16, FR-17 and FR-18 reproduce three requirements provided by the Teaching Assistant (TA) as Req#1, Req#2 and Req#3. They are **not** part of the validated-baseline wording above and are **not** AI-generated suggestions; the TA source statements are quoted verbatim below and the clause splits (FR-nn.m) only make the TA's wording individually referenceable. Clauses marked *(derived)* restate a constraint that already exists elsewhere in this PRD; their disposition is recorded in Section 12.11. The wording was reviewed and confirmed by the team (Section 12.11.1). Identifiers continue after FR-14; FR-15 is a retired alias (Section 12.3) and is not reused. With these additions the PRD would have 15 active FRs (12 baseline + 3 TA-provided); that count is provisional until the TA validates the additions.

**FR-16 — Historical Data CSV Export** *(TA Req#1)*
- **Source statement (verbatim):** "The system shall allow users to export their historical meter readings and consumption forecasts as a CSV file containing the reading dates, recorded values, forecast values, and associated billing cycles, without modifying the stored records."
- **FR-16.1** The system shall allow users to export their historical meter readings and consumption forecasts as a CSV file.
- **FR-16.2** The exported CSV file shall contain the reading dates, recorded values, forecast values, and associated billing cycles.
- **FR-16.3** The export shall not modify the stored records.
- Dependencies: row structure, unavailable values and scope were decided on 15 November 2026 (OQ-25–OQ-27 → D-20–D-22, Section 12.14); file naming, encoding and delimiter are implementation details; the relationship to the open history-retention question (OQ-10) is unchanged.

**FR-17 — Monthly Electricity Consumption Target** *(TA Req#2)*
- **Source statement (verbatim):** "The system shall allow users to create a monthly electricity consumption target below the mandatory 200-unit threshold and display their progress toward that target using actual consumption recorded during the current billing cycle."
- **FR-17.1** The system shall allow users to create a monthly electricity consumption target below the mandatory 200-unit threshold.
- **FR-17.2** The system shall display the user's progress toward that target using actual consumption recorded during the current billing cycle.
- **FR-17.3** *(derived from FR-17.2, CON-03 and BR-05)* Progress shall be based on recorded (actual) consumption, not on forecast values. The target is distinct from the mandatory 200-unit threshold and shall not remove, disable or alter it or its warning (BR-05, BR-13).
- Dependencies: all decided on 15 November 2026 (OQ-28–OQ-32 → D-16–D-18, D-28, D-29; Sections 12.12 and 12.15).

**FR-18 — Printable Monthly Electricity Consumption Report** *(TA Req#3)*
- **Source statement (verbatim):** "The system shall allow users to generate a printable monthly electricity consumption report containing the billing-cycle dates, recorded consumption, final forecast, and a comparison with the previous billing cycle, clearly distinguishing actual readings from forecasted values."
- **FR-18.1** The system shall allow users to generate a printable monthly electricity consumption report.
- **FR-18.2** The report shall contain the billing-cycle dates, recorded consumption, final forecast, and a comparison with the previous billing cycle.
- **FR-18.3** The report shall clearly distinguish actual readings from forecasted values (consistent with CON-03 and FR-04.2).
- Dependencies: all decided on 15 November 2026 (OQ-33–OQ-36 → D-23–D-25, D-30; Sections 12.14 and 12.15).

**Working meanings (not agreed; for reading only).** These terms appear in FR-16–FR-18 and are not defined in the TA statements or in Section 3.1. They are listed as undefined, like Section 3.2 terms, and must be agreed with the TA/team before being treated as definitions.

| Term | Used in | Status |
|---|---|---|
| Monthly consumption target | FR-17 | Not defined; lifecycle in OQ-28–OQ-30 |
| Recorded consumption / recorded values | FR-16, FR-17, FR-18 | Related to UL-03 and UL-06; measure decided in D-19, D-23 and D-28 |
| Final forecast | FR-18 | Not defined (OQ-35) |
| Previous billing cycle | FR-18 | Relates to UL-04; comparison basis not defined (OQ-33, OQ-34) |
| Printable report | FR-18 | Print-ready view printed through the user's device (D-30) |

**Not added by this revision:** no new business rule, flow, edge case, NFR, constraint or glossary entry has been authored for FR-16–FR-18, and no formula, CSV row structure, comparison method, missing-data behavior or target lifecycle has been invented. Flows and edge cases should be drafted only after the TA/team answers the related open questions.

## 5. Traceability

Traceability links record where a requirement is covered by flows, edge cases, and acceptance criteria. A link is not evidence that anything has been implemented or tested.

### 5.1 User-Goal Mapping

P = primary, S = supporting.

| User goal | Functional requirements | Acceptance criteria |
|---|---|---|
| UG-01 — Understand threshold risk | P: FR-03, FR-11, FR-12. S: FR-02, FR-04, FR-08 | AC-03, AC-11, AC-12, AC-X1, AC-X2; AC-02, AC-04, AC-08 |
| UG-02 — Understand uncertainty and act | P: FR-04, FR-13, FR-14. S: FR-02, FR-05, FR-08, FR-12 | AC-04, AC-13, AC-14; AC-02, AC-05, AC-08, AC-12 |
| UG-03 — Preserve history across baselines | P: FR-06, FR-11. S: FR-05, FR-07, FR-13 | AC-06, AC-11, AC-X3, AC-X8; AC-05, AC-07, AC-13 |
| UG-04 — Get an early estimate | P: FR-01, FR-04, FR-11. S: FR-02, FR-12, FR-13 | AC-01, AC-04, AC-11; AC-02, AC-12, AC-13 |

Every active functional requirement maps to at least one user goal. The product goals in D2 §3.4 and §5.2.4 are unnumbered bullets; they are not added here as separate IDs.

### 5.2 Functional-Requirement Traceability Matrix

| Requirement | Business rules | Constraints / NFRs | Acceptance criteria | Flows | Edge cases | Open questions |
|---|---|---|---|---|---|---|
| FR-01 | BR-19 | CON-05, NFR-02 | AC-01, AC-X4 | FL-01, FL-02, FL-07 | EC-02, EC-11, EC-42 | OQ-03, OQ-12 |
| FR-02 | BR-16, BR-17 | CON-07 | AC-02 | FL-01, FL-04, FL-05 | EC-04, EC-19, EC-20, EC-21, EC-22, EC-23, EC-24, EC-40 | OQ-21, OQ-22 |
| FR-03 | BR-01–BR-05, BR-13–BR-15, BR-18, BR-20 | CON-06 | AC-03, AC-X1, AC-X2, AC-X4 | FL-01–FL-05 | EC-05, EC-08, EC-09, EC-10, EC-13–EC-18, EC-23, EC-28, EC-43 | OQ-06, OQ-18–OQ-21 |
| FR-04 | BR-06, BR-08, BR-17 | CON-03, NFR-03 | AC-04, AC-X7 | FL-01, FL-02, FL-04, FL-05, FL-07 | EC-01, EC-07, EC-19, EC-27 | OQ-04, OQ-16, OQ-17 |
| FR-05 | BR-07, BR-08, BR-21 | — | AC-05, AC-X3 | FL-01, FL-02, FL-07 | EC-03, EC-06, EC-07, EC-37 | OQ-14, OQ-15, OQ-16 |
| FR-06 | BR-09, BR-10, BR-18, BR-21 | CON-09, NFR-04 | AC-06, AC-X3, AC-X8 | FL-02, FL-07 | EC-12, EC-36, EC-37, EC-38, EC-39, EC-47, EC-48 | OQ-03, OQ-15 |
| FR-07 | — | NFR-04 | AC-07 | FL-01, FL-02, FL-07 | EC-44, EC-45 | OQ-10, OQ-11, OQ-22 |
| FR-08 | BR-11 | CON-08, CON-10 | AC-08, AC-X4 | FL-01, FL-06 | EC-31, EC-32, EC-33, EC-34, EC-35, EC-45 | OQ-01, OQ-02, OQ-08, OQ-11, OQ-13 |
| FR-11 | BR-06, BR-12, BR-21 | CON-01, CON-02, CON-04, NFR-01, NFR-04 | AC-11, AC-X5, AC-X8 | FL-01, FL-02, FL-07 | EC-01, EC-03, EC-06, EC-41, EC-47 | OQ-03, OQ-05, OQ-17 |
| FR-12 | BR-05, BR-08 | CON-03, NFR-03 | AC-12 | FL-01, FL-02, FL-05 | EC-07, EC-10, EC-26 | OQ-16, OQ-18 |
| FR-13 | — | NFR-04 | AC-13 | FL-02, FL-05, FL-07 | EC-25, EC-26 | OQ-10 |
| FR-14 | BR-05, BR-06, BR-16 | CON-07 | AC-14 | FL-05 | EC-27, EC-28, EC-29, EC-30, EC-46 | OQ-24 |

### 5.3 Business-Rule Traceability Matrix

| Rule | Specified by FR clause(s) | Acceptance criteria | Edge cases | Flows | Coverage note |
|---|---|---|---|---|---|
| BR-01 | FR-03.5 | AC-X1 | EC-16 | FL-03 | — |
| BR-02 | FR-03.3 | AC-X2 | EC-05, EC-09 | FL-01, FL-02 | Equality and precision provisional (OQ-18) |
| BR-03 | FR-03.3 | AC-X2 | EC-08, EC-09 | FL-02 | — |
| BR-04 | FR-03.3 | AC-X1 | EC-17, EC-18 | FL-03 | Edited-threshold state provisional (OQ-19) |
| BR-05 | FR-03.4 | AC-03, AC-X1, AC-X2 | EC-05, EC-10, EC-28 | FL-01, FL-02, FL-05 | Dismissal provisional (OQ-20) |
| BR-06 | FR-11.3, FR-04.3 | AC-11 | EC-01, EC-10, EC-27 | FL-01, FL-05 | Inputs and method open (OQ-17) |
| BR-07 | FR-05.1–FR-05.3 | AC-05, AC-X3 | EC-03, EC-06, EC-37 | FL-01, FL-02, FL-07 | Validity rules open (OQ-14) |
| BR-08 | FR-05.4 | AC-05 | EC-07 | FL-02 | Conditions open (OQ-16) |
| BR-09 | FR-06.1 | AC-06.1, AC-X3 | EC-12, EC-38, EC-39, EC-47 | FL-02, FL-07 | EC-47 is the first-forecast case for a fresh cycle baseline; numeric forecast output remains provisional (OQ-17; G-07). |
| BR-10 | FR-06.2 | AC-06.2, AC-X3 | EC-37, EC-48 | FL-07 | EC-37 covers a lower reading requiring correction/confirmation; EC-48 covers a confirmed replacement with a non-lower new reading. Details remain open (OQ-15; G-11). |
| BR-11 | FR-08.1–FR-08.3, FR-08.5 | AC-08, AC-X4.3 | EC-31–EC-35, EC-45 | FL-06, FL-07 | EC-45 requires re-checking the applicability of old-provider information after a provider change (OQ-11, OQ-13). |
| BR-12 | FR-11.3 | AC-11.2 | EC-01, EC-41 | FL-01, FL-07 | EC-41 covers joining near the end of an active cycle; minimum inputs and numeric expected result remain provisional (OQ-17), and G-03 remains open. |
| BR-13 | FR-03.5 | AC-X1 | EC-13 | FL-03 | Range provisional (OQ-06) |
| BR-14 | FR-03.3 | AC-X2 | EC-14 | FL-03 | — |
| BR-15 | FR-03.3 | AC-X2 | EC-15 | FL-03 | — |
| BR-16 | FR-02.3, FR-02.4 | AC-02 | EC-21, EC-22, EC-23, EC-29 | FL-04, FL-05 | Scenario alerts open (OQ-21) |
| BR-17 | FR-02.5 | AC-02 | EC-04, EC-19, EC-24, EC-40 | FL-01, FL-04, FL-07 | — |
| BR-18 | FR-06.4 | AC-06, AC-X2 | EC-12, EC-39 | FL-02, FL-07 | — |
| BR-19 | FR-01.3 | AC-01.3, AC-X4.1 | EC-11, EC-42 | FL-02, FL-07 | EC-42 confirms reference-only scope; execution evidence remains outstanding (G-04). |
| BR-20 | FR-03.2 | AC-X4.2 | EC-43 | FL-01–FL-05 | EC-43 covers in-app-only warnings; execution evidence remains outstanding (gap G-04) |
| BR-21 | FR-05.2, FR-06.3, FR-11.4 | AC-X3 | EC-38 | FL-02, FL-07 | — |

### 5.4 Normative Source Map

| Topic | Authoritative location | Cross-references only |
|---|---|---|
| Thresholds: defaults, custom management, validation | BR-01, BR-13 | FR-03.5, FL-03, AC-X1, UL-10 |
| Warning triggering, equality, first forecast | BR-02 | FR-03.3, EC-05, AC-X2 |
| Warning re-arming, dismissal, repetition | BR-03, BR-15 | FR-03.3, EC-08, EC-09, EC-15, AC-X2 |
| Changes to threshold settings | BR-04 | FR-03.3, EC-17, EC-18, AC-X1 |
| Mandatory 200-unit warning | BR-05 | FR-03.4, EC-10, EC-28, AC-03 |
| Several warnings at once | BR-14 | FR-03.3, EC-14, AC-X2 |
| Initial estimate and joining mid-cycle | BR-06, BR-12 | CON-02, FR-11.3, EC-01, EC-41, AC-11.2 |
| Invalid readings and lower readings | BR-07 | FR-05, EC-03, EC-06, EC-37, AC-05 |
| Missed readings and outdated forecasts | BR-08 | FR-05.4, EC-07, UL-19, AC-05 |
| New-cycle baseline and warning reset | BR-09, BR-18 | FR-06.1, FR-06.4, CON-09, EC-12, EC-39, EC-47, AC-06.1 |
| Meter replacement | BR-10 | FR-06.2, CON-09, EC-37, EC-48, AC-06.2 |
| Verified billing information | BR-11 | FR-08, CON-08, EC-31–EC-35, EC-45, AC-08, AC-X4.3 |
| Planned limits and what-if separation | BR-16 | FR-02.3, FR-02.4, CON-07, EC-21–EC-23 |
| Incomplete appliance information | BR-17 | FR-02.5, EC-04, EC-19, EC-24 |
| Bill images | BR-19 | FR-01.3, CON-05, UL-17, EC-11, EC-42, AC-01.3, AC-X4.1 |
| In-app-only warnings | BR-20 | FR-03.2, CON-06, UL-18, EC-43, AC-03.2, AC-X4.2 |
| History and reading integrity | BR-21 | FR-06.3, FR-11.4, NFR-04, EC-38, AC-X3 |


### 5.5 Edge-Case-to-Acceptance-Criteria Crosswalk

This crosswalk makes the acceptance-criteria links for the newly added edge cases explicit. A mapped criterion is coverage linkage only; it does not establish that the behavior has been tested. Where an acceptance criterion depends on an unresolved open question, that dependency remains in force.

| Edge case | Primary acceptance criteria | Coverage status / dependency |
|---|---|---|
| EC-41 — Joining near cycle end | AC-11.2, AC-12.1–AC-12.2 | Partial/provisional: minimum inputs and numeric output depend on OQ-17; confidence label correctness depends on OQ-04. |
| EC-42 — Bill image is reference-only | AC-01.3, AC-X4.1 | Criteria directly cover no extraction/population and optional attachment. Execution evidence remains outstanding (G-04). |
| EC-43 — Warnings are in-app only | AC-03.2, AC-X4.2 | Criteria directly cover in-app display and no external notification. Execution evidence remains outstanding (G-04). |
| EC-44 — Editing saved household details | AC-07.1–AC-07.2 | Partial: common details remain editable/reusable; exact field set depends on OQ-22. |
| EC-45 — Provider change | AC-07.1, AC-08.1–AC-08.5 | Partial: old provider information must not be treated as applicable without verification; provider coverage/source decisions depend on OQ-01, OQ-02, OQ-11, OQ-13, and OQ-22 as applicable. |
| EC-46 — Guidance alongside warning | AC-14.1–AC-14.4 | Partial/provisional: content and sufficiency depend on OQ-24. |
| EC-47 — First forecast in new cycle | AC-06.1, AC-11.2, AC-12.1–AC-12.2 | Partial/provisional: new baseline and no previous-cycle total are covered; minimum inputs and numeric output depend on OQ-17. |
| EC-48 — Confirmed meter replacement with non-lower reading | AC-05.4, AC-06.2, AC-X8 | Partial/provisional: separate baseline and history preservation are covered; confirmation details depend on OQ-15. |


### 5.6 Traceability for TA-Provided Additions (Revision 21 — team-confirmed)

Links below are proposed mappings to **existing** baseline items; they do not modify Sections 5.1–5.5. A link is not evidence of implementation or testing.

| Requirement | Proposed user goal | Related existing items (not modified) | New acceptance criteria | Open questions |
|---|---|---|---|---|
| FR-16 | UG-03 (supporting) | BR-21, NFR-04, UL-21, UL-03 | AC-16 | OQ-25, OQ-26, OQ-27 (related: OQ-10) |
| FR-17 | UG-01 (supporting) | BR-05, BR-13, UL-06, UL-09, CON-03 | AC-17 | OQ-28–OQ-32 |
| FR-18 | UG-01, UG-03 (supporting) | CON-03, FR-04.2, FR-13, BR-21, UL-07, UL-04 | AC-18 | OQ-33–OQ-36 (related: OQ-04) |

The new requirements have no assigned flow (FL) or edge case (EC) yet; see Section 4.3.

## 6. Non-Functional Requirements

The Revision 18 decision record and Revision 8 validation log **report that the team accepted the existing NFR targets**. This is recorded target acceptance, not independent evidence of each member’s approval or evidence that the system meets the targets: no NFR has been tested, and test setup details remain TBD. Each NFR states the intended obligation and its verification approach (Section 1.7).

**NFR-01 — Forecast Performance**
- **Requirement:** The system shall display the recalculated forecast within 5 seconds for at least 95% of valid reading submissions under defined normal test conditions.
- **Verification:** Measure the elapsed time from acceptance of a valid reading to display of the updated forecast. The test environment and workload are TBD and must be defined before testing.
- **Status:** Target accepted by the team during the Revision 18 validation discussion; not tested. Test environment and workload remain TBD. Linked: FR-11, AC-X5.

**NFR-02 — Usability**
- **Requirement:** The system shall allow at least 90% of representative first-time test users to enter the required meter reading and billing date within 2 minutes without assistance, under defined usability-test conditions.
- **Verification:** Conduct a usability test and record task completion, elapsed time, and whether assistance was needed. Participant selection and test conditions are TBD and must be defined before testing. The task depends on the required billing-date fields (OQ-03).
- **Status:** Target accepted by the team during the Revision 18 validation discussion; not tested. Participant selection and test conditions remain TBD. Linked: FR-01, AC-X6.

**NFR-03 — Forecast Transparency**
- **Requirement:** 100% of displayed forecasts shall be identified as estimates, show a Low, Medium, or High confidence label, and be visually distinguishable from entered meter readings.
- **Verification:** Inspect every forecast display state: initial, updated, outdated, low-confidence, and what-if. The inspection checks that a label is present; it does not check that the label is the correct one (OQ-04).
- **Status:** Target accepted by the team during the Revision 18 validation discussion; not tested. Confidence-label correctness remains unverified (OQ-04). Linked: FR-04, FR-12, AC-X7.

**NFR-04 — Data Integrity and History Preservation**
- **Requirement:** The system shall preserve accepted meter readings and retained forecast-history records across forecast recalculations, billing-cycle changes, meter replacement, and invalid-reading submissions, without mixing consumption totals from separate cycles or meter baselines. "Preserve" has the meaning given in Section 1.7; the retention period, deletion, and export are open (OQ-10).
- **Verification:** Test repeated reading updates, new billing cycles, meter replacement, and invalid-reading submissions. Compare the retained records and their cycle and meter associations before and after each operation.
- **Status:** Target accepted by the team during the Revision 18 validation discussion; not tested. History-retention details remain open (OQ-10). Linked: FR-06, FR-11, AC-X8. This NFR does not define an authentication or access-control architecture (OQ-23).

## 7. Business Rules

Business rules are the authoritative location for the threshold, warning, reading-validity, baseline, and billing-information rules (Section 5.4). Rules marked † were clarified in Revision 2 (Section 1.7). The approval status of the rules is recorded in Section 12.2.

**BR-01 — Default and custom thresholds†**
Default projected-consumption thresholds are 150, 170, and 190 units. Users may add, edit, or remove custom thresholds. Whether the default thresholds themselves may be removed is open (OQ-19).

**BR-02 — Threshold triggering†**
- (a) A threshold is *met* when the forecast is greater than or equal to the threshold value. The precision at which the comparison is made is open (OQ-18).
- (b) Each threshold, including the mandatory 200-unit threshold, is either *armed* or *triggered*. An armed threshold raises a warning when it becomes met. A triggered threshold has raised its warning and has not since been re-armed.
- (c) When a valid forecast meets an armed threshold, the system shall raise one warning for that threshold, and the threshold becomes triggered. At the start of a billing cycle every threshold is armed (BR-18), so a first forecast that already meets a threshold raises its warning (EC-05).
- (d) While a threshold is triggered, later valid forecasts and screen refreshes that still meet it shall not raise a new warning for it.
- (e) Warnings are based on the forecast, not solely on units consumed so far.

**BR-03 — Re-arming†**
When a valid forecast falls below a triggered threshold, the system shall silently re-arm that threshold, with no notification. A later valid forecast that meets it raises a warning again under BR-02(c). An invalid reading or a forecast that cannot be calculated shall not re-arm a threshold.

**BR-04 — Warning-setting changes†**
If a newly added threshold is already met by the current forecast, the system shall show one warning for it, and it becomes triggered. Editing one threshold shall not reset the trigger state of unrelated thresholds. The trigger state of the edited threshold itself, including when its new value is already met, is open (OQ-19). Removing a custom threshold stops its warnings.

**BR-05 — Mandatory 200-unit warning†**
- After each valid forecast recalculation, the system shall evaluate the mandatory 200-unit threshold and raise one in-app warning when the threshold is armed and the forecast meets or exceeds 200 units.
- The warning is mandatory and cannot be removed or disabled. It applies to initial and low-confidence forecasts and is evaluated even if the 190-unit threshold has been removed.
- It uses the same trigger and re-arming rules as configured thresholds (BR-02, BR-03). It is not repeated on every refresh or recalculation while it remains triggered.
- The warning shall label the value as a forecast and shall make no unverified billing, tariff, or protected-status claim.
- Whether the user may dismiss this warning, and what stays visible afterward, is open (OQ-20). FR-12 continues to display the relationship to 200 units.

**BR-06 — Forecast uncertainty and initial estimate**
The system shall provide an initial estimate when history is limited, label its confidence, communicate uncertainty, and avoid presenting it as guaranteed. If a low-confidence forecast meets or exceeds 200 units, the mandatory warning still appears. That warning shall explain the uncertainty and encourage a physical meter check and entry of a current reading where appropriate. When "appropriate" applies depends on the confidence classification (OQ-04). The minimum inputs for an initial estimate are open (OQ-17).

**BR-07 — Invalid readings and lower readings†**
- (a) An invalid reading shall not update the forecast. The system asks for correction and retains the previous valid forecast.
- (b) A reading lower than the previous accepted reading for the same meter and billing cycle shall be flagged and not silently accepted. It remains pending until the user either (i) corrects the entered reading, which is then validated like any new reading, or (ii) confirms a meter replacement, in which case BR-10 applies. While the reading is pending, it is not accepted as a valid reading and the previous valid forecast remains. The system shall not choose between (i) and (ii) for the user.
- (c) New billing cycles and meter replacements follow the separate-baseline rules (BR-09, BR-10).
- Validity rules are open (OQ-14). Replacement details are open (OQ-15).

**BR-08 — Missed readings**
Keep the last forecast visible, mark it as potentially outdated, lower confidence where appropriate, and do not invent actual consumption or imply real-time monitoring. What counts as an expected or missed reading, and as outdated data, is open (OQ-16). The change in confidence depends on OQ-04.

**BR-09 — New-cycle baseline**
Start a fresh baseline. Do not carry the previous cycle's consumption total into the new cycle. Preserve history, reset cycle-specific warning states (BR-18), and retain threshold settings.

**BR-10 — Meter replacement†**
When the user confirms a meter replacement, whether following a lower-reading flag (BR-07(b), EC-37) or when the replacement meter's reading is not lower (EC-48), establish a separate baseline. Do not treat the new meter's reading as a continuation of the old meter. Preserve the old meter's history. How replacement is declared, what the user supplies, and the effect on warning states and the remaining-cycle forecast are open (OQ-15).

**BR-11 — Unverified tariffs**
Use only verified, applicable tariff and eligibility information in billing explanations. Disclose missing, outdated, or unverified information. Continue forecasting where possible without tariff data.

**BR-12 — Joining mid-cycle**
Allow a user to start partway through a billing cycle. Use the available information and remaining days (OQ-03, OQ-17), label uncertainty, and do not invent past consumption.

**BR-13 — Custom-threshold validation**
Validate numeric values and duplicates. The supported range and precision are open (OQ-06). The mandatory 200-unit warning is not removable.

**BR-14 — Warning clarity†**
If one evaluation triggers several thresholds, the system shall show one warning that identifies each triggered threshold by value. It shall not stack identical messages. The source rule title mentions "priority", but no priority order is defined.

**BR-15 — Dismissal and repetition†**
Dismissing a warning hides its current display. Dismissal alone does not re-arm the threshold, and the warning is not shown again on later refreshes or recalculations while the threshold remains triggered. A threshold is re-armed only under BR-03. Dismissal of the mandatory warning: OQ-20.

**BR-16 — Planned appliance limits and what-if separation†**
- A planned limit changes the what-if forecast, not an entered reading.
- Typical-use and what-if forecasts remain separate, and the plan is not assumed to be followed.
- If a threshold comparison is shown for a what-if forecast, it shall be labeled as a scenario result. It shall not change the trigger, dismissal, or re-arming state of the typical-use forecast's warnings.
- Whether a what-if forecast raises its own in-app alert is open (OQ-21).

**BR-17 — Incomplete appliance information**
Forecast where possible, communicate uncertainty, and do not invent appliance data or guarantee savings.

**BR-18 — Cycle-specific reset†**
A new billing cycle resets cycle-specific forecast and warning trigger states, so that every threshold is armed, while retaining user-configured thresholds. This rule complements BR-09.

**BR-19 — Bill images**
A bill image is an optional reference attachment only. There is no OCR or automatic extraction. Required reading and billing-date information must be entered manually.

**BR-20 — In-app-only warnings**
Display warnings inside the application. Do not send external notifications.

**BR-21 — Reading and history integrity**
Accepted readings and retained forecasts remain associated with the correct billing cycle and meter baseline. Invalid submissions do not overwrite valid records.

## 8. Constraints

Where a constraint restates a rule, the business rule named in brackets is authoritative.

- **CON-01 — Forecast inputs:** Forecasting uses manually entered readings, available appliance information, and remaining billing-cycle days.
- **CON-02 — Initial estimate:** An estimate shall be provided even when history is limited, where the minimum required inputs are available (OQ-17), with uncertainty communicated (BR-06).
- **CON-03 — Value distinction:** Actual entered readings and projected consumption must remain distinguishable.
- **CON-04 — Reading frequency:** Monthly readings are the normal workflow. Daily readings are not mandatory. A valid reading may be entered at any time during the cycle.
- **CON-05 — Bill-image scope:** Images are optional reference attachments; OCR and extraction are out of scope (BR-19).
- **CON-06 — Notifications:** Warnings are in-app only; external notifications are out of scope (BR-20).
- **CON-07 — Appliance control:** Planned limits are scenario inputs and do not control physical appliances (BR-16).
- **CON-08 — Billing verification:** Billing explanations depend on applicable, verified tariff and eligibility information (BR-11).
- **CON-09 — Separate baselines:** A new cycle or a meter replacement requires a separate baseline while preserving relevant history (BR-09, BR-10).
- **CON-10 — Audience and provider coverage:** The intended audience is residential bill-payers in Pakistan. Verified coverage of every provider at launch remains a feasibility question (OQ-13).

## 9. Main User Flows and Edge Cases

Edge cases state the required behavior; the authoritative rule is cited in Section 5.3. Listing an edge case here does not mean it has been tested.

### FL-01 — Initial Setup and First Forecast

- **Trigger/actor:** First application use; household bill-payer.
- **Flow:** Enter available household and provider details (fields: OQ-22); manually enter the reading and billing dates (fields: OQ-03); add available appliance information; save common details for reuse; calculate an initial estimate from the available information and remaining days (minimum inputs: OQ-17); display projected end-of-cycle consumption, threshold proximity, and confidence; evaluate warnings.
- **Success:** Where sufficient defensible inputs exist (OQ-17), an initial estimate is available without extensive historical readings; otherwise the missing information is identified.
- **Edge cases:**
  - EC-01: Limited history → provide an initial estimate where the available inputs support a defensible calculation; otherwise request the missing reading/baseline and explain the limitation, rather than inventing a numeric total (FR-11.3, AC-11.2; minimum inputs/method provisional under OQ-17). Show Low confidence where the unresolved classification rule so indicates (OQ-04).
  - EC-02: Required cycle information is missing → request it.
  - EC-03: Invalid reading → request correction and do not update the forecast.
  - EC-04: Incomplete appliance data → forecast where possible and communicate uncertainty.
  - EC-05: The initial forecast already meets one or more thresholds → at the start of a cycle thresholds are armed, so one warning is raised for each threshold met, presented under BR-14, including the mandatory 200-unit warning (BR-02(c), BR-05)†.

### FL-02 — Monthly Reading and Forecast Recalculation

- **Trigger/actor:** User receives a bill or wants to update a reading; household bill-payer.
- **Flow:** Display saved details; the user manually enters reading and date information and may attach an image; validate the reading; if valid, recalculate the forecast using the new reading and remaining cycle days; display the revised forecast and confidence; preserve history; evaluate warnings.
- **Success:** A valid new reading updates the current-cycle forecast without losing history.
- **Edge cases:**
  - EC-06: Invalid reading → request correction and retain the previous valid forecast.
  - EC-07: Missed update → keep the forecast visible, mark it potentially outdated, and lower confidence where appropriate (conditions: OQ-16; label: OQ-04).
  - EC-08: A valid forecast falls below a triggered threshold → silently re-arm it.
  - EC-09: A later valid forecast meets the same threshold again → warn once.
  - EC-10: Projected consumption reaches or exceeds 200 → mandatory in-app warning even at Low confidence.
  - EC-11: Image uploaded but required manual fields are missing → request the fields; do not extract.
  - EC-12: New billing cycle → new baseline, preserve history, reset cycle-specific warning states.

### FL-03 — Custom Warning Setup

- **Trigger/actor:** User opens warning settings; household bill-payer.
- **Flow:** Display the default thresholds of 150, 170, and 190 units; the user adds, edits, or removes custom thresholds; validate and save valid settings; evaluate the current forecast; maintain independent trigger states; retain the mandatory 200-unit warning.
- **Success:** Settings apply without changing readings or forecast inputs.
- **Edge cases:**
  - EC-13: Invalid or duplicate threshold → explain and request correction (range: OQ-06).
  - EC-14: Several thresholds are triggered by one evaluation → one warning that identifies each triggered threshold; no stacked identical messages.
  - EC-15: The user dismisses a warning → hide its current display; do not repeat it on every refresh; do not re-arm it merely because it was dismissed.
  - EC-16: The user removes a custom threshold → stop that threshold's warnings; keep the mandatory 200-unit warning (default thresholds: OQ-19).
  - EC-17: The user edits one threshold → do not reset the trigger state of unrelated thresholds.
  - EC-18: A newly added threshold is already met by the forecast → show one warning for it.

### FL-04 — Appliance Management and What-If Forecasting

- **Trigger/actor:** Appliance information or a planned limit changes; household bill-payer.
- **Flow:** Update appliance information or limits; update the typical-use forecast; separately update the what-if forecast; display both distinctly; communicate uncertainty for incomplete inputs; evaluate warnings for the typical-use forecast under the normal warning rules; label any threshold result shown for the what-if forecast as a scenario result, without changing the typical-use forecast's warning states (BR-16†; scenario alerts: OQ-21).
- **Success:** The user compares projections without confusing a plan with actual use.
- **Edge cases:**
  - EC-19: Incomplete appliance details → disclose uncertainty; do not invent data.
  - EC-20: An appliance is removed → recalculate from the remaining information.
  - EC-21: A planned limit changes → update the what-if forecast only.
  - EC-22: Substantial difference between the two forecasts → show it without guaranteeing savings.
  - EC-23: The what-if forecast meets a threshold → identify the result as a scenario result and leave the typical-use forecast's warning states unchanged; whether a scenario alert is raised is open (OQ-21)†.
  - EC-24: No appliance data → meter-based estimate where possible and disclose the limitation.

### FL-05 — Forecast Changes and Actionable Guidance

- **Trigger/actor:** Reading, appliance data, or remaining days change; household bill-payer.
- **Flow:** Calculate the revised forecast; distinguish the projection from entered readings; display confidence and freshness; retain previous forecasts; apply warning rules; provide supported guidance where possible (content: OQ-24); the user decides whether to change consumption.
- **Success:** The user understands the revised projection and its uncertainty and can make an informed decision.
- **Edge cases:**
  - EC-25: Substantial change → show the revised estimate and retain history.
  - EC-26: Fewer remaining days → explain the projection change without implying an equivalent change in actual use.
  - EC-27: Low confidence → communicate uncertainty and suggest entering a current reading where appropriate (provisional, OQ-04).
  - EC-28: The projection reaches 200 → mandatory warning and next steps without any guarantee.
  - EC-29: A planned limit exists → do not assume it was followed.
  - EC-30: Insufficient information for guidance → disclose the limitation; do not invent savings or figures.

### FL-06 — Billing Information and Tariff Explanations

- **Trigger/actor:** User views billing implications; household bill-payer.
- **Flow:** Check whether applicable provider tariff and eligibility information is verified; explain implications only when verified; disclose missing, outdated, or unverified information; continue forecasting where possible; avoid guaranteed bills, protected-status claims, and unsupported outcomes.
- **Success:** Transparent billing context without unsupported claims.
- **Edge cases:**
  - EC-31: Tariff unavailable → disclose and continue forecasting.
  - EC-32: Billing data may be outdated → identify the limitation.
  - EC-33: Eligibility unverified → do not assert protected status.
  - EC-34: Exact bill requested but inputs are insufficient → do not present an unsupported figure as guaranteed.
  - EC-35: Incomplete provider coverage → disclose the limitation.

### FL-07 — New Billing Cycle or Meter Replacement

- **Trigger/actor:** New billing cycle or meter replacement; household bill-payer.
- **Flow:** For a new billing cycle, the user manually enters the new reading and billing dates; establish a fresh cycle baseline, preserve earlier history, do not carry the previous cycle's total forward, and reset cycle-specific warning states while retaining thresholds (BR-09, BR-18). For a user-confirmed meter replacement, establish a separate meter baseline without treating the new reading as a continuation, and preserve the old meter's history (BR-10). Replacement-specific warning-state treatment and the remaining-cycle forecast are not specified (OQ-15). Produce a forecast only where sufficient defensible inputs exist (OQ-17) and communicate uncertainty.
- **Success:** Consumption from separate cycles or meters is not mixed.
- **Edge cases:**
  - EC-36: Baseline information is missing → request it.
  - EC-37: A new reading is lower than the previous reading → treat it as a possible meter replacement or a data error; do not automatically reject it, and do not silently accept it. Apply BR-07(b): the user corrects the entry or confirms the replacement†.
  - EC-38: Previous-cycle history exists → retain it separately.
  - EC-39: A warning was active in the previous cycle → reset the cycle-specific trigger state but retain configured thresholds.
  - EC-40: Incomplete appliance data → estimate where possible and communicate confidence.

  - EC-41: A user begins forecasting near the end of an active billing cycle → use the available valid reading and cycle information to provide an initial estimate where the defined minimum inputs are met; disclose uncertainty. If minimum-input rules do not permit a forecast, request the missing required information. The exact minimum inputs and numeric result remain provisional (OQ-17).
  - EC-42: A bill image is attached → treat it only as a reference attachment; do not run OCR, extract values, validate entries from the image, or populate fields from it (BR-19).
  - EC-43: A threshold is reached or exceeded → show the warning inside the application only; do not send an email, SMS, push notification, or other external alert (BR-20).
  - EC-44: The user edits saved household details → save the revised common details for subsequent reuse, while requiring the user to enter the new reading and billing dates for each cycle. The exact field set remains open (FR-07, OQ-22).
  - EC-45: The user changes electricity provider → allow the saved provider detail to be edited; do not carry forward or present old-provider tariff/eligibility information as applicable to the new provider unless it is verified for that provider. Continue forecasting without verified tariff data (FR-07, FR-08, OQ-11, OQ-13).
  - EC-46: A threshold warning is triggered and sufficient information for guidance is available → provide supported consumption guidance alongside the relevant warning; do not guarantee savings or threshold avoidance. The exact content and sufficiency conditions remain provisional (FR-14, OQ-24).
  - EC-47: The first forecast is created for a new billing cycle → use the new cycle's baseline and available current-cycle information; do not include the previous cycle's consumption total in the new-cycle projection. The expected numeric output remains provisional until OQ-17 is resolved (FR-06.1, FR-11.3, BR-06, BR-12, OQ-17).
  - EC-48: The user confirms a meter replacement and the new meter's reading is not lower than the old meter's reading → establish a separate meter baseline and preserve the old meter's readings and forecasts separately; do not assume the new reading is a continuation of the old meter. The required replacement-confirmation fields remain open (FR-06.2, OQ-15).

## 10. Acceptance Criteria

Acceptance criteria are observable draft conditions, not evidence that any implementation has passed testing. They verify the requirements and rules cited; they do not define them. Criteria marked "Provisional (OQ-nn)" cannot be fully verified until that question is decided. No criterion defines a correct numeric forecast value (gap G-01). Retired identifiers AC-09 and AC-10 are recorded in Section 12.3.

**AC-01 → FR-01 (includes former AC-09)**
- AC-01.1: Given the billing-entry screen, when the user enters a meter reading and the billing-date information, then the entries are accepted for validation. The required date fields are provisional (OQ-03).
- AC-01.2: Given required manual information is missing, when the user submits, then the system requests the missing items, including when a bill image was attached.
- AC-01.3: Given the user attaches a bill image, then the image is attached as a reference only, no billing field is populated, extracted, or validated from it, and the user can complete entry without attaching an image (BR-19).
- AC-01.4: A billing-entry screen exists. The test does not require a single-screen layout.

**AC-02 → FR-02 (includes former AC-10)**
- AC-02.1: Given appliance information, the user can add, edit, and remove an appliance, and the typical-use forecast inputs reflect the change.
- AC-02.2: Given the user changes a planned usage limit, then the what-if forecast changes while the typical-use forecast and every entered meter reading remain unchanged.
- AC-02.3: The typical-use and what-if forecasts are displayed separately and labeled as such.
- AC-02.4: Given incomplete or missing appliance information, then the limitation is disclosed, no appliance data is invented, and a forecast is still produced where one is possible.
- AC-02.5: Inspection finds no text that states or implies physical appliance control or guaranteed savings.
- AC-02.6: Given a what-if forecast meets a threshold, then the result is labeled as a scenario result and the typical-use forecast's warning states are unchanged. Whether a scenario alert appears is provisional (OQ-21).

**AC-03 → FR-03**
- AC-03.1: Given a valid forecast recalculation or a change to threshold settings, then the forecast is evaluated against the 200-unit threshold and all configured thresholds.
- AC-03.2: Warnings appear inside the application only and identify the value as a forecast.
- AC-03.3: Given the mandatory 200-unit threshold is armed, when an initial or recalculated forecast meets or exceeds 200 units (including a Low-confidence forecast), then one mandatory warning is raised, including when the 190-unit threshold is not configured. If the threshold is already triggered, no duplicate warning is raised.
- AC-03.4: Trigger, repetition, dismissal, and re-arming behavior is verified under AC-X2. Custom-threshold management is verified under AC-X1.

**AC-04 → FR-04**
- AC-04.1: Every displayed forecast (initial, updated, outdated, what-if) carries a Low, Medium, or High label.
- AC-04.2: Entered readings and projections are visually distinguishable.
- AC-04.3: When limited or outdated information affects reliability, an uncertainty notice is displayed with the forecast. The trigger conditions are provisional (OQ-16, OQ-17).
- AC-04.4: Provisional (OQ-04): whether the label shown is the correct one cannot be verified until the classification rule is decided. This PRD claims no correctness for any label.

**AC-05 → FR-05**
- AC-05.1: Given an invalid reading, then it is not accepted, correction or confirmation is requested, the previous valid forecast remains, and no valid record is overwritten. The validity rules are provisional (OQ-14).
- AC-05.2: Given a reading lower than the previous accepted reading for the same meter and cycle, then the system flags it, asks the user to correct it or confirm a meter replacement, and neither accepts it nor updates the forecast until the user responds.
- AC-05.3: Given the user corrects the value, then the corrected value is validated like any new reading.
- AC-05.4: Given the user confirms a meter replacement, then AC-06.2 applies. Details are provisional (OQ-15).
- AC-05.5: Given an expected reading is missed, then the previous forecast remains visible and is marked potentially outdated, no actual consumption is invented, and nothing implies real-time monitoring. What counts as missed is provisional (OQ-16).

**AC-06 → FR-06**
- AC-06.1: Given a new billing cycle, then a fresh baseline starts, the previous cycle's total is not carried forward, and earlier history remains associated with the earlier cycle.
- AC-06.2: Given a confirmed meter replacement, then a separate baseline starts, the new reading is not treated as a continuation of the old meter, and the old meter's history is preserved. Details are provisional (OQ-15).
- AC-06.3: Given thresholds were triggered in the previous cycle, when a new cycle begins, then trigger states are reset to armed and configured threshold values remain.
- AC-06.4: Given required baseline information is missing, then the system requests it. The required fields are provisional (OQ-03).

**AC-07 → FR-07**
- AC-07.1: Saved common household and provider details persist, remain editable, and are pre-populated for the next billing cycle. Which fields are included is provisional (OQ-22).
- AC-07.2: A new reading and new billing dates are entered for each cycle and are not carried over.
- AC-07.3: Appliance information remains until changed or removed and is not treated as evidence of actual consumption.

**AC-08 → FR-08**
- AC-08.1: Billing explanations appear only when applicable provider information is verified.
- AC-08.2: Missing, outdated, unavailable, or unverified provider-specific information is disclosed, including when provider coverage has not been verified.
- AC-08.3: Forecasting continues where possible without tariff information.
- AC-08.4: No guaranteed bill amount, protected status, or financial outcome is claimed.
- AC-08.5: The system does not represent provider coverage at launch as universal or confirmed for all residential electricity providers in Pakistan (OQ-13).

**AC-11 → FR-11**
- AC-11.1: Given an active cycle, when the user enters a valid reading at any point in it, then the forecast is recalculated using the new reading and remaining-cycle information, and the new reading remains distinguishable from the projection. The remaining-day calculation is provisional (OQ-03).
- AC-11.2: Given a new cycle, or a user joining partway through a cycle, when the user submits a valid reading, then the system uses available information to provide a numeric forecast only if a defensible rate and cycle-to-date basis exist; otherwise it requests the missing reading/baseline and explains why it cannot yet calculate a defensible total. Any numeric forecast is labeled as an estimate with a confidence label and uncertainty notice; the system does not refuse solely because history is limited. Confidence assignment remains provisional (OQ-04), and exact supported input combinations require verification (OQ-17).
- AC-11.3: Given an initial low-confidence forecast exists, when an additional valid reading is entered, then the forecast is recalculated using the added reading, the earlier forecast remains in history and distinguishable (FR-13), and the confidence label is re-evaluated. Whether accuracy or confidence improves cannot be verified until OQ-04 and OQ-05 are decided.
- AC-11.4: Previous readings and forecast history are preserved after recalculation.
- AC-11.5: Invalid submissions are not accepted as valid.

**AC-12 → FR-12**
- AC-12.1: The display shows the latest entered reading, the projected end-of-cycle consumption, the relationship to 200 units, the forecast confidence, and the outdated-data status where applicable.
- AC-12.2: The reading is labeled as entered and the projection as a forecast, and the relationship to 200 units is based on the projection. Presentation form is provisional (OQ-18).
- AC-12.3: Potentially outdated projections are identified as such. Provisional (OQ-16).
- AC-12.4: Inspection finds no wording or indicator that presents the projection as a live reading.

**AC-13 → FR-13**
- AC-13.1: Given history exists, a revised forecast is distinguishable from the previous forecast.
- AC-13.2: When changes in inputs or remaining days are known, they are explained.
- AC-13.3: Given the remaining days change without a new reading (EC-26), then the explanation does not state or imply that actual consumption changed.

**AC-14 → FR-14**
- AC-14.1: Given a threshold warning is triggered and the needed information is available, then guidance is provided. Provisional (OQ-24).
- AC-14.2: Given the information is insufficient, then the limitation is disclosed.
- AC-14.3: Guidance does not guarantee threshold avoidance, assume planned limits are followed, or imply physical appliance control.
- AC-14.4: Warning triggers follow FR-03.

**AC-X1 → BR-01, BR-04, BR-05, BR-13 (threshold configuration)**
- AC-X1.1: The default thresholds are displayed as 150, 170, and 190 units.
- AC-X1.2: Users can add, edit, and remove custom thresholds. Removal of the defaults is provisional (OQ-19).
- AC-X1.3: The mandatory 200-unit warning cannot be removed or disabled.
- AC-X1.4: Given a newly added threshold is already met, then one warning is shown for it. Editing one threshold does not change the trigger state of the others. The edited threshold's own state is provisional (OQ-19).
- AC-X1.5: Invalid or duplicate values are rejected with an explanation. The supported range and precision are provisional (OQ-06).

**AC-X2 → BR-02, BR-03, BR-05, BR-14, BR-15 (warning lifecycle)**
- AC-X2.1: Given an armed threshold and a forecast below it, when a valid recalculation yields a forecast that meets it, then one warning identifying the threshold is shown.
- AC-X2.2: Given an armed threshold and a forecast exactly equal to its value, then the threshold is treated as met and one warning is raised. The precision used for comparison remains open (OQ-18).
- AC-X2.3: Given the threshold is triggered, then later valid forecasts and screen refreshes that still meet it raise no new warning.
- AC-X2.4: Given a triggered threshold, when a valid forecast falls below it, then it is re-armed without a notification; when a later valid forecast meets it, one warning is shown again.
- AC-X2.5: Given the user dismisses a configured-threshold warning and the forecast remains at or above that threshold, then the warning is hidden, does not reappear on refresh or recalculation, and the threshold is not re-armed. Dismissal behavior for the mandatory 200-unit warning remains open (OQ-20).
- AC-X2.6: Given the first forecast of a cycle already meets a threshold, then one warning is shown for it, for the 200-unit threshold even at Low confidence.
- AC-X2.7: Given one evaluation triggers several thresholds, then one warning identifying each triggered threshold by value is shown, with no stacked identical messages.
- AC-X2.8: Dismissal of the mandatory warning and what stays visible afterward are provisional (OQ-20).

**AC-X3 → BR-07 to BR-10, BR-18, BR-21 (reading and baseline integrity)**
- AC-X3.1: Invalid readings do not overwrite valid inputs.
- AC-X3.2: A new cycle or a confirmed meter replacement creates a separate baseline.
- AC-X3.3: History stays associated with the correct cycle and meter.

**AC-X4 → BR-11, BR-19, BR-20 (scope)**
- AC-X4.1: No data is extracted from bill images.
- AC-X4.2: No external notification is sent.
- AC-X4.3: Unverified tariff or eligibility data is not stated as fact.

**AC-X5 → NFR-01:** Under defined normal test conditions, at least 95% of valid reading submissions display an updated forecast within 5 seconds. Target accepted in Revision 18; test conditions TBD; not tested.

**AC-X6 → NFR-02:** In a defined usability test, at least 90% of representative first-time users enter the reading and billing date within 2 minutes unaided. Target accepted in Revision 18; test conditions TBD; not tested.

**AC-X7 → NFR-03:** All tested forecast states identify estimates, display a confidence label, and distinguish entered readings from projections. Label correctness is provisional (OQ-04).

**AC-X8 → NFR-04:** Tested reading updates, cycle changes, meter replacement, and invalid submissions preserve accepted records and keep baselines separate, by comparing records before and after each operation.

### 10.1 Verification Coverage and Gaps

These gaps are recorded rather than filled by assumption. No requirement, rule, or edge case in this PRD has been tested.

| Gap | Affects | Reason | Linked action |
|---|---|---|---|
| G-01 | FR-11, FR-12 | No criterion defines a correct numeric forecast value; the calculation method and accuracy target are undecided | OQ-17, OQ-05 |
| G-02 | FR-04, NFR-03 | Whether a displayed label is the correct one cannot be verified | OQ-04 |
| G-03 | BR-12 | EC-41 added for joining near cycle end; linked to AC-11.2 and AC-12.1–AC-12.2; numeric expected result remains provisional | EC-41, AC-11.2, AC-12.1–AC-12.2; OQ-17, OQ-04 |
| G-04 | BR-19, BR-20 | EC-42 and EC-43 linked to AC-01.3, AC-03.2, and AC-X4.1–AC-X4.2; dedicated execution evidence is still missing | EC-42, EC-43; AC-01.3, AC-03.2, AC-X4.1–AC-X4.2 |
| G-05 | FR-07 | EC-44 and EC-45 linked to AC-07.1–AC-07.2; exact saved fields and provider-change handling remain partly open | EC-44, EC-45; AC-07.1–AC-07.2; OQ-11, OQ-22 |
| G-06 | FR-14 | EC-46 linked to AC-14.1–AC-14.4; guidance content and sufficiency conditions remain open | EC-46; AC-14.1–AC-14.4; OQ-24 |
| G-07 | FR-11.3, BR-06, BR-12 | EC-47 linked to AC-06.1, AC-11.2, and AC-12.1–AC-12.2; numeric expected output depends on the unresolved forecast method | EC-47; AC-06.1, AC-11.2, AC-12.1–AC-12.2; OQ-17 |
| G-08 | FR-08 | Criteria verify disclosure and no-universal-coverage statement; provider coverage and sources undecided | OQ-01, OQ-02, OQ-13 |
| G-09 | FR-05 | Validity and outdated rules undecided; AC-05 is partly provisional | OQ-14, OQ-16 |
| G-10 | NFR-01, NFR-02 | Test environment, workload, and participants are TBD, so AC-X5 and AC-X6 cannot be run | Define before testing |
| G-11 | FR-06 | EC-48 linked to AC-05.4, AC-06.2, and AC-X8; replacement details remain open | EC-48; AC-05.4, AC-06.2, AC-X8; OQ-15 |
| G-12 | FR-02.3–FR-02.4, BR-16 | What-if scenario alert behavior is undecided; scenario outputs must remain distinct from the normal forecast | OQ-21 |

### 10.2 Draft Acceptance Criteria for TA-Provided Additions (Revision 21 — team-confirmed)

These criteria are **draft** observable conditions for FR-16–FR-18. They are not evidence of testing, and any criterion marked "Provisional (OQ-nn)" cannot be fully verified until that question is decided. Clauses marked *(derived)* correspond to derived clauses in Section 4.3.

**AC-16 → FR-16**
- AC-16.1: Given historical meter readings and forecast records exist, when the user exports, then a CSV file is produced containing reading dates, recorded values, forecast values, and associated billing cycles. Row structure per D-20: one row per reading or historical forecast record, with columns reading date, recorded value, forecast date, forecast value, billing cycle.
- AC-16.2: Given an export is performed, then the stored meter readings and forecast history are identical before and after the export (comparison of retained records).
- AC-16.4 (D-22): The export contains all accepted readings and all historical forecast records, with no range filter, and does not include the current forecast.
- AC-16.3: Given a value is unavailable for a row, then that field is empty (D-21) and the export does not invent a value.

**AC-17 → FR-17**
- AC-17.1: Given a target value below 200 units, when the user creates a monthly target, then the target is accepted. Valid values are greater than 0 and strictly below 200, up to one decimal place (D-29).
- AC-17.2: Given a target value at or above 200 units, or zero or negative, or with more than one decimal place, then it is not accepted and the reason is explained (D-29).
- AC-17.3: Given a target exists and actual consumption has been recorded in the current billing cycle, then progress toward the target is displayed using that recorded consumption. The display follows D-28.
- AC-17.4 *(derived)*: Given the forecast changes without a change in recorded consumption, then the displayed progress is unchanged.
- AC-17.5 *(derived)*: Given a target is created, then the mandatory 200-unit warning, the configured thresholds and their trigger states are unchanged (BR-05, BR-13).
- AC-17.9 (D-28): The progress display shows consumed to date, the target, remaining (target minus consumed) and the percentage used, labeled "recorded to date". At or past the target, remaining shows 0 and the display says the target is reached or exceeded, with no alert. With no recorded consumption in the cycle it shows "no recorded consumption yet". With no target, no progress is shown. It does not imply real-time monitoring.
- AC-17.6 (D-18): Given a target exists and a new billing cycle begins, then the same target applies to the new active cycle until the user changes or removes it.
- AC-17.7 (D-17): Given a target exists, when the user edits or removes it during an active billing cycle, then progress is shown against the new value, or no target progress is shown after removal; stored readings and forecasts are unchanged. An edited value must satisfy AC-17.1–AC-17.2 (provisional, OQ-32).
- AC-17.8 (D-16): The target is held as household-level data separate from threshold configuration and warning states (see `architecture.md`); creating, editing or removing it does not change them (AC-17.5).
- Still not specified: whether past targets are kept as history (depends on OQ-10); no history of past targets is stored under D-18. These criteria depend on decisions D-16–D-18, which are team decisions.

**AC-18 → FR-18**
- AC-18.1: Given a billing cycle with recorded readings, when the user generates the report, then it contains the billing-cycle dates, recorded consumption, final forecast, and a comparison with the previous billing cycle. The comparison is actual consumption against the previous cycle's actual consumption (D-23), the final forecast is the current forecast at generation (D-25); the report is a print-ready view (D-30).
- AC-18.2: The report clearly distinguishes actual readings from forecasted values, and forecasts are labeled as estimates (FR-18.3, CON-03).
- AC-18.3: Given previous-cycle data is unavailable, then the report is still generated and the comparison section shows "not available" with a reason (D-24), and no comparison figure is invented *(derived from the existing no-invented-values principle in BR-08 and BR-12)*.
- AC-18.5 (D-23, D-25): The comparison shows the difference in units between actual consumption figures only; the forecast appears separately, labeled as an estimate with its confidence label and generation date; a still-active cycle's figure is labeled "to date".
- AC-18.7 (D-30): The report is a print-ready view that can be printed through the user's own device and is not produced as a separate file format.
- AC-18.6 (D-27): The export and the report are generated on demand and are not stored.
- AC-18.4 *(derived)*: Generating the report does not modify stored records (BR-21, NFR-04).

| Gap | Affects | Reason | Linked action |
|---|---|---|---|
| G-13 | FR-16 | Row structure, unavailable values and scope decided (D-20–D-22); no execution evidence | OQ-10 (related) |
| G-14 | FR-17 | Ownership, editing, carry-forward, progress display and valid values decided (D-16–D-18, D-28, D-29); no execution evidence | — |
| G-15 | FR-18 | Comparison, missing-data behavior, final forecast and print mechanism decided (D-23–D-25, D-30); no execution evidence | — |

G-13–G-15 are open. They extend, and do not change, the baseline ledger G-01–G-12.

## 11. Open Questions and Tracking

> **Status note:** This section preserves the earlier open-question register as a historical baseline. The later Appendix C is the active proposal ledger for proposed first-release decisions; proposed decisions do not change an OQ status from Open unless the responsible reviewer explicitly accepts the decision and the status is updated.

These questions remain unresolved and must not be silently answered through assumptions. `TBD` means the information has not been assigned or decided in this review; status `Open` records that the question remains unresolved. The "Blocking assessment" column is a proposed judgment for the owner to confirm. OQ-01 to OQ-13 keep their identifiers; OQ-08 was widened (F-23). OQ-14 to OQ-24 are new in Revision 2.

| ID | Question | Affected requirements | Impact if unresolved | Blocking assessment (proposed) | Approved triage classification | Owner | Status | Next action | Target date |
|---|---|---|---|---|---|---|---|---|
| OQ-01 | **Official sources.** Which official sources establish each provider's tariff and protected-status/eligibility rules? | FR-08, BR-11 | Billing explanations cannot be verified | Blocks FR-08 billing content; does not block forecasting | Conditional blocker | TBD | Open | TBD | TBD |
| OQ-02 | **Update responsibility.** How often must billing information be checked or updated, and who is responsible? | FR-08, BR-11 | Billing information may become outdated | Blocks the FR-08 maintenance process | Conditional blocker | TBD | Open | TBD | TBD |
| OQ-03 | **Billing dates.** Which exact date fields are required, and how are partial or irregular cycles represented? | FR-01, FR-06, FR-11, UL-05, AC-01.1, AC-06.4, AC-11.1, NFR-02, EC-02, EC-36 | Remaining-cycle days and cycle boundaries cannot be calculated consistently | Blocks implementation of date entry and cycle handling | Core blocker | TBD | Open | TBD | TBD |
| OQ-04 | **Confidence.** What formula maps reading freshness and appliance-data completeness to Low, Medium, or High? | FR-04, BR-06, BR-08, AC-04.4, AC-11.2, AC-X7, EC-01, EC-07, EC-27 | Label correctness cannot be verified | Blocks verification of label assignment | Core behavior blocker | TBD | Open | TBD | TBD |
| OQ-05 | **Accuracy.** What forecast-accuracy target is realistic, and how will accuracy be measured against later readings? | FR-11, AC-11.3 | No accuracy claim can be made or tested | Blocks accuracy claims; does not block display | Deferrable for basic forecast display | TBD | Open | TBD | TBD |
| OQ-06 | **Custom thresholds.** What range and precision are supported, and how are invalid or duplicate values handled? | FR-03.5, BR-13, AC-X1.5, EC-13 | Threshold validation cannot be specified fully | Blocks threshold-validation details | Feature-specific blocker; custom thresholds stay in scope | TBD | Open | TBD | TBD |
| OQ-07 | **Threshold date.** Should the application project a date for reaching 200 units? If so, what formula and confidence conditions apply? | None (feature not committed) | None while the feature is not committed | Does not block current scope | Safely deferred | TBD | Open | TBD | TBD |
| OQ-08 | **Protected status, recovery, and rationale for 200 units.** What official evidence supports the claimed protected-status effect or six-month recovery period in Deliverable 1, and what explicit rationale supports using 200 units as the mandatory warning level? | FR-08, BR-05, Section 1.6 | Consequences of crossing 200 units cannot be stated | Blocks any protected-status or recovery claim | Conditional blocker | TBD | Open | TBD | TBD |
| OQ-09 | **Shared-flat splitting.** Is shared-flat bill splitting in scope? If yes, what allocation rules apply? | None (non-goal) | None while out of scope | Does not block current scope | Safely deferred | TBD | Open | TBD | TBD |
| OQ-10 | **History retention.** How long are readings and forecasts retained, and can users delete or export them? | FR-07, FR-11.4, FR-13, NFR-04, UL-21 | "Preserve" wording has no retention period; deletion and export are unspecified | Blocks history-storage design | Core design blocker; some behavior may be deferred | TBD | Open | TBD | TBD |
| OQ-11 | **Provider changes.** How is a provider change handled within or between cycles? | FR-07, FR-08, BR-11, EC-45 | Saved provider details may be wrong after a change | Blocks provider-change handling | Feature-specific blocker | TBD | Open | TBD | TBD |
| OQ-12 | **Attachment limits.** If applicable, what file types, size limits, storage, and retention rules apply to optional bill images? This does not reopen image inspection or extraction, which are out of scope. | FR-01.3, BR-19, EC-42 | Attachment behavior is unspecified | Blocks attachment handling details | Feature-specific blocker; attachments may be deferred | TBD | Open | TBD | TBD |
| OQ-13 | **Provider coverage.** Which providers can feasibly be supported at launch with verified applicable information? Supporting all providers is not confirmed. | FR-08, CON-10, EC-35 | Launch scope cannot be stated | Blocks launch-coverage statements | Conditional blocker | TBD | Open | TBD | TBD |
| OQ-14 | **Reading validity.** What rules make a reading invalid or potentially inconsistent? The answer must stay within the agreed scope that excludes extensive repeated verification (D2 §3.5, IC-06). | FR-05.1, FR-05.2, BR-07, AC-05.1, EC-03, EC-06 | Invalid readings cannot be detected consistently | Blocks implementation of validation | Core behavior blocker | TBD | Open | TBD | TBD |
| OQ-15 | **Meter replacement.** How is a replacement declared or confirmed (including when the new reading is not lower), what must the user supply, and what is the effect on warning states and on the forecast for the rest of the cycle? | FR-05.3, FR-06.2, BR-07, BR-10, AC-05.4, AC-06.2, EC-37, EC-48 | Replacement handling cannot be implemented unambiguously | Blocks FR-06.2 details | Feature-specific blocker | TBD | Open | TBD | TBD |
| OQ-16 | **Outdated data.** What makes an expected reading missed and a forecast outdated, and how does that change confidence? No time limit is recorded in the sources. | FR-04.3, FR-05.4, FR-12.1, BR-08, UL-19, AC-04.3, AC-05.5, AC-12.3, EC-07 | Outdated status cannot be shown consistently | Blocks outdated-status behavior | Core status-behavior blocker | TBD | Open | TBD | TBD |
| OQ-17 | **Forecast inputs and method.** What is the minimum information needed for an initial forecast (including a user joining near the end of a cycle), and what calculation method produces the initial and recalculated forecasts? | FR-04.3, FR-11.2, FR-11.3, BR-06, BR-12, CON-02, AC-11.2, EC-01, EC-41, EC-47 | Forecasts cannot be produced or verified | Blocks implementation of forecasting | Core implementation blocker | TBD | Open | TBD | TBD |
| OQ-18 | **Threshold comparison and display.** At what numeric precision is the forecast compared with a threshold, how is the relationship to 200 units presented, and which basis (entered or projected consumption) does any "units remaining" figure use? | FR-12.2, BR-02, AC-X2.2, AC-12.2 | Boundary cases and displayed wording are inconsistent | Blocks threshold-evaluation details | Core display and threshold-behavior blocker | TBD | Open | TBD | TBD |
| OQ-19 | **Threshold management.** (a) May the default thresholds of 150, 170, and 190 be removed? Existing wording about removing the 190-unit threshold (FR-03, BR-05) and BR-01's limit to custom thresholds do not settle it. (b) What is the trigger state of a threshold after it is edited, including when the new value is already met? | FR-03.5, BR-01, BR-04, AC-X1.2, AC-X1.4, EC-16, EC-17 | Threshold-management behavior is ambiguous | Blocks threshold-management details | Core threshold-management blocker | TBD | Open | TBD | TBD |
| OQ-20 | **Mandatory-warning dismissal.** May the user dismiss the mandatory 200-unit warning, and what indication remains while the forecast stays at or above 200 units? | FR-03.4, BR-05, BR-15, AC-X2.8 | Conflict between "always show" and dismissal | Blocks mandatory-warning behavior | Core warning-behavior blocker | TBD | Open | TBD | TBD |
| OQ-21 | **What-if alerts.** Should a what-if forecast that meets a threshold raise its own in-app alert, or only a labeled result? Until decided, no scenario alert is specified. | FR-02.3, BR-16, AC-02.6, EC-23 | Scenario warning behavior is unspecified | Blocks scenario-alert behavior | Safely deferred for core forecasting | TBD | Open | TBD | TBD |
| OQ-22 | **Household, provider, and appliance fields.** Which fields make up the common household details, provider details, appliance information, and planned usage limits, and how is a provider identified or selected? | FR-02.2, FR-07.1, AC-07.1, Section 4.1 | Data entry and storage cannot be specified | Blocks entry screens and storage design | Core data-design blocker | TBD | Open | TBD | TBD |
| OQ-23 | **Privacy, access, platform, language.** Are user accounts or login required, who may access saved household data and attached bill images, which platforms or browsers are targeted, and which interface languages must be supported? The assignment brief lists security and privacy and compatibility as NFR categories "where relevant"; the project evidence states no expectation. | NFR-04, FR-07 | NFR coverage and platform scope are undefined | Blocks platform and access decisions | Conditional design blocker | TBD | Open | TBD | TBD |
| OQ-24 | **Guidance.** What does consumption guidance contain, and what counts as sufficient information for it? D2 also lists daily usage guidance as unresolved. | FR-14, AC-14.1, EC-30, EC-46 | Guidance cannot be specified or tested | Blocks FR-14 content | Feature-specific blocker | TBD | Open | TBD | TBD |
| OQ-25 | **CSV row structure.** What is the row structure of the export, in particular how are records represented when reading dates and forecast dates do not align (for example, one row per date, per reading, per forecast, or per billing cycle)? | FR-16.1, FR-16.2, AC-16.1 | The file layout cannot be specified or verified | Blocks CSV layout details | Not triaged (TA addition) | TBD | Decided — D-20 (§12.14); not yet a validated requirement | Recorded in §12.14 | TBD |
| OQ-26 | **CSV unavailable values.** How is a value represented when no reading or no forecast exists for a row (for example, blank or a marker)? | FR-16.2, AC-16.3 | Consumers of the file cannot interpret missing data consistently | Blocks CSV content details | Not triaged (TA addition) | TBD | Decided — D-21 (§12.14); not yet a validated requirement | Recorded in §12.14 | TBD |
| OQ-27 | **CSV scope and file details.** Which records are exported (all history or a user-chosen range; whether the current forecast is included alongside historical forecasts), and what file naming, encoding and delimiter conventions apply? Retention, deletion and the broader export question remain with OQ-10. | FR-16.1, OQ-10 | Export contents and file details are ambiguous | Blocks CSV scope details | Not triaged (TA addition) | TBD | Decided — D-22 (§12.14); not yet a validated requirement | Recorded in §12.14 | TBD |
| OQ-28 | **Target ownership, persistence and lifecycle.** Which module owns the monthly consumption target and how is it persisted? Household Management has been noted only as a candidate to investigate; no ownership has been decided. | FR-17.1, FR-17.2 | Target storage and responsibility cannot be designed | Blocks target architecture and data design | Not triaged (TA addition) | TBD | Decided — D-16 (§12.12); not yet a validated requirement | Recorded in §12.12 | TBD |
| OQ-29 | **Target editing.** Can users edit (or remove) their target during an active billing cycle, and what happens to displayed progress if they do? | FR-17.1, FR-17.2 | Target lifecycle behavior is unspecified | Blocks target lifecycle details | Not triaged (TA addition) | TBD | Decided — D-17 (§12.12); not yet a validated requirement | Recorded in §12.12 | TBD |
| OQ-30 | **Target carry-forward.** Does the target carry forward into the next billing cycle, or must it be created again each cycle? | FR-17.1, FR-17.2, FR-06 | Next-cycle behavior is unspecified | Blocks target lifecycle details | Not triaged (TA addition) | TBD | Decided — D-18 (§12.12); not yet a validated requirement | Recorded in §12.12 | TBD |
| OQ-31 | **Progress display.** How exactly is progress toward the target displayed (units consumed, units remaining, percentage, behavior at or beyond the target, behavior before any recorded consumption), and which recorded-consumption measure is used? | FR-17.2, AC-17.3 | Displayed progress cannot be specified or verified | Blocks progress presentation details | Not triaged (TA addition) | TBD | Decided — D-28 (§12.15); not yet a validated requirement | Recorded in §12.15 | TBD |
| OQ-32 | **Target value constraints.** What range and precision are valid for a target below 200 units (for example, minimum value, whether zero or decimals are allowed)? | FR-17.1, AC-17.1, AC-17.2 | Target validation cannot be specified | Blocks target validation details | Not triaged (TA addition) | TBD | Decided — D-29 (§12.15); not yet a validated requirement | Recorded in §12.15 | TBD |
| OQ-33 | **Report comparison measure.** What exact consumption measure is compared with the previous billing cycle (for example, total recorded consumption to date or at cycle end), and in what form is the comparison shown? No comparison formula is defined. | FR-18.2, AC-18.1 | The comparison cannot be specified or verified | Blocks report comparison details | Not triaged (TA addition) | TBD | Decided — D-23 (§12.14); not yet a validated requirement | Recorded in §12.14 | TBD |
| OQ-34 | **Previous-cycle data unavailable.** What does the report show when previous-billing-cycle data is unavailable (for example, a user's first cycle)? Related general missing-data behavior of the report is also unspecified. | FR-18.2, AC-18.3 | Report behavior for missing data is undefined | Blocks report missing-data behavior | Not triaged (TA addition) | TBD | Decided — D-24 (§12.14); not yet a validated requirement | Recorded in §12.14 | TBD |
| OQ-35 | **Final forecast.** What exactly qualifies as the "final forecast" in the report (for example, the latest forecast at generation time or the last forecast for a completed cycle), and how is it presented when the cycle is still active? | FR-18.2, AC-18.1 | The forecast value to report cannot be identified | Blocks report forecast details | Not triaged (TA addition) | TBD | Decided — D-25 (§12.14); not yet a validated requirement | Recorded in §12.14 | TBD |
| OQ-36 | **Printing mechanism and report content.** What does "printable" require (print-ready layout versus a specific file format), whether a generated report is stored or produced on demand, and what additional report content or layout is expected? Neither a file format nor a stored report is assumed. | FR-18.1, AC-18.1 | Report delivery and layout cannot be specified | Blocks report delivery details | Not triaged (TA addition) | TBD | Decided — D-30 (§12.15); not yet a validated requirement | Recorded in §12.15 | TBD |

OQ-28–OQ-36 were all decided on 15 November 2026 (D-16–D-18, D-20–D-25 and D-28–D-30; Sections 12.12, 12.14 and 12.15), each on the project lead's reported team acceptance. OQ-25–OQ-36 were added in Revision 21 for the TA-provided requirements FR-16–FR-18. They are outside the Task 7 triage in Section 12.6 and have no triage classification. Decided questions are not yet validated requirements. The baseline register OQ-01–OQ-24 is unchanged and no other question has been answered.

## 12. Review Decision Record

### 12.1 Review Batches in the Corrected Draft

The following review batches were recorded as approved in the project conversation and incorporated into the corrected draft: (1) FR-01 to FR-05; (2) FR-06 to FR-12; (3) FR-13 to FR-14 and retention of NFR-01/NFR-02 targets; (4) NFR-03/NFR-04 and CON-01 to CON-03; (5) CON-04 to CON-08; (6) CON-09/CON-10 and FL-01 to FL-03; (7) FL-04 to FL-07 and warning acceptance criteria; and (8) requirement IDs, goal traceability, open-question tracking, approval-status wording, and validation readiness. The project-conversation record is not part of the supplied files, so these batch approvals could not be independently verified. They are review decisions, not evidence of implementation, testing, or approval by every team member.

### 12.2 Business-Rule Approval Status

The corrected draft recorded that all 21 business rules (BR-01 to BR-21) were reviewed and approved by the team leader, who holds decision-making authority for requirements validation under the team's agreed arrangement, and that team members partially reviewed the rules.

Evidence check against D2:
- D2 §5.7 states that the rules were reviewed and accepted by "the person responsible for requirements validation under the authority delegated by the team".
- D2 §5.13 lists BR-01 to BR-11 as retained working rules and BR-12 to BR-21 as marked for team confirmation where not previously agreed.
- D2 §5.7 and §5.14 state that acceptance does not imply implementation, testing, or approval by every group member.
- Naming that person as the team leader, and the statement that team members partially reviewed the rules, come from the document owner's decision record and are not stated in the supplied D2 text.

This PRD therefore claims only that the rules were accepted as the working baseline under delegated authority. It does not claim unanimous or individual approval by each member, and it does not claim implementation, testing, or independent review of the rules. The earlier request for confirmation of BR-12 to BR-21 remains part of the review history; the later delegated acceptance is the current baseline status. Rules marked † (Section 7) were clarified after the earlier delegated acceptance. The document owner reports that the team subsequently confirmed these clarifications on 2026-10-25 (D-02); separate meeting minutes or named approvals were not supplied with this revision.

### 12.3 Retired Identifiers

Retired identifiers are kept for historical traceability and must not be used as active references.

| Retired ID | Merged into | D2 decision | Review decision recorded here | Note |
|---|---|---|---|---|
| FR-09 | FR-01 | Accept (D2 §5.5) | Modify: consolidated into FR-01 | Its content is covered by FR-01.1, FR-01.3, FR-01.4 and AC-01 |
| FR-10 | FR-02 | Accept (D2 §5.5) | Modify: consolidated into FR-02 | Its content is covered by FR-02.1 to FR-02.4 and AC-02 |
| FR-15 | FR-08 / CON-10 | Accept (D2 §5.5 FR-15; D-01) | Modify: retired and consolidated into FR-08.2, FR-08.5, and existing audience scope | Provider disclosure is covered by FR-08; intended non-account-holder audience remains in Section 1.3 and scope constraints |
| AC-09 | AC-01 | Retained for consistency review (D2 §5.13) | Consolidated with FR-09 | — |
| AC-10 | AC-02 | Retained for consistency review (D2 §5.13) | Consolidated with FR-10 | — |
| AC-15 | AC-08 | Retained for consistency review (D2 §5.13) | Modify: consolidated into AC-08.2 and AC-08.5 | Historical AC-15 numbering retained only in the reconciliation record |

### 12.4 Cross-Document Reconciliation

Historical evidence in D2 is not rewritten. The differences below are recorded so that readers do not conflate them.

**Counts**

| Item | D2 §5.12 | PRD Revision 2 snapshot (historical) | Note |
|---|---|---|---|
| Functional requirements | 15 (FR-01 to FR-15) | 12 active (FR-01 to FR-08, FR-11 to FR-14) plus 3 retired aliases | Within the brief's range of approximately 10 to 15 |
| Non-functional requirements | 4 | 4 | — |
| Business rules | 21 | 21 | — |
| Constraints | 10 | 10 | — |
| Glossary terms | 22 | 22 agreed-vocabulary entries plus 5 candidate terms (Section 3.2) | — |
| Open questions | 11 (OQ-01 to OQ-11) | 24 (OQ-01 to OQ-24) | OQ-12 and OQ-13 were added in the corrected draft; OQ-14 to OQ-24 in Revision 2 |
| Flows | 7 | 7 | — |
| Edge cases | 40 | 40 | — |
| Acceptance criteria | 23 (AC-01 to AC-15, AC-X1 to AC-X8) | 20 active parent criteria plus 3 retired | Revision 2 adds numbered sub-criteria |

**Identifier collisions inside D2.** D2 uses some identifiers for different things in different sections. This PRD follows D2 §5 numbering.

| Identifier | D2 §4 (Stage 4) | D2 §5 and this PRD |
|---|---|---|
| UL | UL01 to UL22, a different term set (for example UL04 = Appliance Information) | UL-01 to UL-22 (for example UL-04 = Billing cycle) |
| OQ | OQ01 to OQ12 (OQ05 and OQ06 closed) | OQ-01 to OQ-11, extended here |
| AC | AC01 to AC10 = ambiguous terms | AC-01 to AC-15 = acceptance criteria |

**Mapping of D2 §4.5 open questions to this PRD**

| D2 §4.5 | This PRD |
|---|---|
| OQ01, OQ02, OQ03, OQ04 | OQ-01, OQ-02, OQ-03, OQ-04 |
| OQ05, OQ06 (closed; bill-image scope) | Closed in D2; attachment limits tracked separately as OQ-12 |
| OQ07 (actual versus forecast versus units remaining) | OQ-18 |
| OQ08 (shared-flat bill division) | OQ-09 |
| OQ09 (threshold date) | OQ-07 |
| OQ10 (joining near the end of a cycle) | OQ-17 |
| OQ11 (forecast history) | OQ-10 |
| OQ12 (official evidence for protected status or recovery) | OQ-08 |

### 12.5 Critique Follow-Up Disposition (F-01 to F-25)

All 25 findings were approved for follow-up by the document owner. "Changed" means this PRD text was edited; it does not mean the finding is verified or approved. The critique text itself was not supplied; dispositions are based on each finding's title and approved recommendation, checked against this PRD and the supplied evidence. The full finding-by-finding log required by the assignment (finding text, team decision, reason, PRD change) belongs in the separate critique and validation log.

| Finding | Status | Where changed | Remaining |
|---|---|---|---|
| F-01 Provenance | Changed | Appendix A; Section 5 matrices | Project-conversation approvals unverified |
| F-02 Meter replacement / lower readings | Changed | FR-05.3, FR-06.2, BR-07, BR-10, EC-37, AC-05.2–05.4, AC-06.2 | OQ-14, OQ-15 |
| F-03 Initial forecast | Changed | FR-11.3, BR-06, CON-02, AC-11.2–11.3 | OQ-17 |
| F-04 Mandatory 200 warning | Changed | FR-03.4, BR-02 to BR-05, BR-15, EC-05, AC-03, AC-X2 | † wording team-confirmed (reported 2026-10-25); OQ-20 (dismissal) remains open |
| F-05 Threshold boundaries | Changed | BR-02, BR-04, AC-X2.2, AC-X1 | OQ-06, OQ-18 (comparison precision), OQ-19 |
| F-06 Invalid/outdated readings | Changed | FR-05, BR-07, BR-08, UL-19, Section 3.2 | OQ-14, OQ-16 |
| F-07 Billing-date fields | Changed | FR-01.1, FR-11.2, AC-01.1, AC-06.4, AC-11.1, NFR-02, FL-01 | OQ-03 |
| F-08 Goal traceability | Changed | Section 5.1 | Product goals not added as IDs |
| F-09 Default and custom thresholds | Changed | FR-03.5, BR-01, AC-X1 | OQ-19 |
| F-10 What-if and warnings | Changed | BR-16, FR-02.3–02.4, FL-04, EC-23, AC-02.6 | OQ-21 |
| F-11 Data fields | Changed | Section 4.1 | OQ-22 |
| F-12 Forecast/threshold interpretation | Changed | FR-12.2, AC-12.2 | OQ-18 |
| F-13 Acceptance-criteria correctness | Changed | Section 10 (sub-criteria, Provisional flags) | G-01, G-02 |
| F-14 Vague wording | Partially addressed | BR-14, FR-07.2, EC-01, EC-05, FR-14 | Guidance wording depends on OQ-24; "where appropriate" depends on OQ-04 |
| F-15 Traceability and coverage | Changed | Sections 5.2, 5.3, 10.1 | Gaps G-01 to G-12 |
| F-16 Duplicated rules | Partially addressed | Section 5.4; FR clauses cite BRs | Summaries remain in flows and criteria by design |
| F-17 Granularity and FR-15 | Changed | Section 4.2; Section 12.3 | D-01 resolved by document-owner decision; traceability updated |
| F-18 Privacy, access, platform | Open decision | OQ-23 | No evidence for any expectation |
| F-19 NFR wording | Changed | Section 6; BR-06; Section 1.7 | NFR targets remain proposed |
| F-20 Provider dependency | Consolidated / updated | FR-08, BR-11, OQ-01, OQ-02, OQ-13; links updated in Section 5 | Provider coverage remains unresolved (OQ-13) |
| F-21 Open-question tracking | Changed | Section 11 | Owners, actions, dates TBD |
| F-22 Approval evidence | Partially addressed | Section 12.2 | "Team leader" and "partially reviewed" not in supplied D2 |
| F-23 Rationale for 200 units | Partially addressed | Section 1.6; OQ-08 | Deliverable 1 supports the user/problem framing, including the reported protected-status and six-month recovery concern; official tariff/regulatory evidence remains unverified under OQ-08 |
| F-24 Formatting and process text | Changed | Headings, lists, tables; process text moved to Section 12 | — |
| F-25 Cross-document consistency | Changed | Sections 12.3, 12.4 | — |

**Open document decisions**

- **D-01 — FR-15 classification (resolved by document-owner decision).** The document owner selected Option B in the project conversation: retire FR-15 as an active requirement; preserve the intended non-account-holder audience in the existing product-intent/scope statements; consolidate provider-information disclosure into FR-08.2 and the no-universal-coverage rule into FR-08.5; update acceptance criteria, traceability, open-question references, and counts. This records the document owner's decision, not a claim of team-level approval.
- **D-02 — Team-level confirmation of † clarifications.** The document owner approved the recommendations for follow-up, and the current wording implements them: equality counts as meeting a threshold (BR-02(a)); a first forecast that meets an armed threshold triggers a warning (BR-02(c)); a flagged lower reading remains pending without updating the forecast (BR-07(b)); and the mandatory warning follows the same trigger/re-arming lifecycle as configured thresholds (BR-05). This individual review decision does not establish team-level approval. **Team-level confirmation recorded (reported by the document owner on 2026-10-25):** the team has confirmed the † clarifications. This records the user's report of the team decision; meeting minutes or named approvals were not supplied as separate evidence. Dismissal behavior for the mandatory warning and numeric comparison precision remain open under OQ-20 and OQ-18 respectively.

## 12.6 Task 7 — Open-Question Triage Decision Record

**Decision attribution:** The user approved the triage classifications for OQ-01–OQ-18. For OQ-19–OQ-24, the user explicitly delegated selection of the best defensible classification to the assistant and asked that the decision be recorded under the user's authority. The assistant selected the classifications under that delegation. This record does not imply that the user independently assessed every classification or that every team member approved them.

**Status rule:** Triage classification is not resolution. All OQ-01 to OQ-24 remain **Open** unless supported by project evidence or a separate decision. Existing owners, next actions, and target dates remain TBD unless separately assigned. The existing question wording and affected-requirement references are retained.

| Group | Questions | Recorded decision |
|---|---|---|
| 1 | OQ-01–OQ-06 | Approved. Custom thresholds remain in scope. Verified billing explanations may be deferred if necessary; forecasting remains available without tariff information. |
| 2 | OQ-07–OQ-12 | Approved. Preserve reading/forecast history in scope; retention duration, deletion, and export remain open and may be deferred. Optional reference-only bill-image attachments may be deferred; manual entry remains available. OCR and automatic extraction remain out of scope. |
| 3 | OQ-13–OQ-18 | Approved. Provider coverage does not block core forecasting; reading validity, forecast method/minimum inputs, and status/display rules remain core blockers as classified in the register. |
| 4 | OQ-19–OQ-24 | Approved under the user's explicit delegation. Separate what-if alerts may be deferred; scenario outputs must remain labeled and distinct from the normal forecast. |

The "Approved triage classification" column records the impact classification, not a decision to resolve or close the underlying question. No formula, validation range, provider coverage, tariff consequence, retention period, privacy requirement, field schema, owner, or target date has been invented by this triage.

**Consistency check performed:** The Revision 4 open-question register contained 24 unique IDs, OQ-01 through OQ-24, and all 24 had status `Open`. Revision 5 preserves all 24 IDs and statuses and adds only the approved triage classifications and this decision record. This is a triage update, not final requirements validation, implementation, or testing.



### 12.6A Revision 18 Team Review — Traceability and Acceptance Criteria

**Team decision:** Fix clear traceability and acceptance-criteria defects now; document anything requiring a new product decision as unresolved.

**Review disposition:** The PRD contains a functional-requirement traceability matrix for the 12 active functional requirements (FR-01 to FR-08 and FR-11 to FR-14), corresponding acceptance-criteria groups (AC-01 to AC-08 and AC-11 to AC-14), business-rule traceability, and an edge-case-to-acceptance-criteria crosswalk. These links document intended coverage; they are not proof of implementation or test execution.

**Known remaining gaps:** The existing G-01 to G-12 ledger remains active. In particular, numeric forecast correctness remains blocked by OQ-17/OQ-05; confidence-label correctness remains blocked by OQ-04; and execution evidence remains outstanding for documented edge cases. These are not marked fixed by this review. Any further defect discovered during a line-by-line team check must be logged with its ID, decision, rationale, and resulting change before final validation.

**NFR status correction:** The team accepts the existing NFR targets as written. This acceptance does not mean any target has passed verification. NFR-01 and NFR-02 test environments/workloads/participants remain TBD, and no implementation test results are claimed.


### 12.6B Revision 19 Traceability Audit — Confirmed Correction

**Finding T-01 — BR-20 edge-case cross-reference inconsistency (corrected).** In the BR traceability matrix (Section 5.3), BR-20 previously listed no edge case, even though EC-43 explicitly covers in-app-only warnings and Sections 5.5 and 10.1 link EC-43 to AC-03.2 and AC-X4.2. The matrix now links BR-20 to EC-43 and AC-X4.2. This is a documentation/traceability correction only; execution evidence remains outstanding under G-04.

**Audit boundary.** This pass confirms the cross-reference inconsistency above and checks that each of the 12 active FRs has a row in Section 5.2 and a parent acceptance-criteria group in Section 10. It does not claim that every acceptance criterion is fully testable: unresolved dependencies remain, including the forecast formula/expected numeric result (G-01), confidence classification (G-02), and other documented gaps. No implementation or test execution is claimed.

### 12.6C Revision 20 Evidence-Grounded Documentation Corrections (26 October 2026)

The document audit verified existing EC-41/EC-48 and AC-X4.2 and corrected the BR-12/BR-10/normative-source-map cross-references (T-02–T-04). T-01 was already correctly reflected in the BR-20 traceability row and was retained unchanged. The audit also linked existing EC-23 to FR-02, EC-42 to BR-19, EC-47 to BR-09, and EC-45 to BR-11; reconciled current NFR target-acceptance wording; and aligned EC-01 and FL-07 summaries with OQ-17 and OQ-15. These are documentation-only changes. The companion Revision 8 validation log and Revision 20 audit report record detailed before/after evidence and human-validation limits.

No open question or traceability gap is closed by this revision; no implementation, execution test, formal approval by all team members, or final validation is claimed.

## 12.7 Traceability Review — G-01 to G-04

**Decision attribution:** The user asked the assistant to select the best defensible dispositions and record them as approved under the user's authority. The assistant selected the dispositions below under that explicit delegation. This records the user's delegated approval; it does not imply that each decision was independently evaluated by the user or approved by every team member.

**Status rule:** These are approved review dispositions, not evidence that the gaps are fixed or that any test has passed. G-01 to G-04 remain open until the linked criteria, test cases, and verification evidence are complete. Open questions remain open unless separately resolved.

| Gap | Approved disposition | Required follow-up / dependency | Status |
|---|---|---|---|
| G-01 | Keep open; numeric forecast correctness remains blocked by OQ-17 (forecast method/minimum inputs) and OQ-05 (accuracy target/measurement). Do not invent expected numeric outputs or an accuracy target. | Once OQ-17 is resolved, define test inputs and expected outputs from the agreed method. Resolve OQ-05 separately before making or verifying an accuracy claim. | Open — blocked |
| G-02 | Keep open; correctness of Low/Medium/High confidence labels remains blocked by OQ-04. | Once the confidence mapping is agreed, define tests for each label and relevant limited/outdated-input conditions. | Open — blocked |
| G-03 | Dedicated near-end-of-cycle case EC-41 and its AC links are now documented. Its expected result remains provisional until OQ-17 is resolved. EC-01's limited-history coverage is not sufficient evidence of this distinct case. | Execute EC-41 after OQ-17 is resolved; finalize expected behavior only after minimum-input and forecast rules are agreed. | Open — execution evidence pending; expected result provisional |
| G-04 | Dedicated cases EC-42 (reference-only bill images) and EC-43 (in-app-only warnings), with AC links, are now documented. Bill images remain optional reference attachments only; no inspection or extraction. Warnings remain in-app; no external notifications. | Execute the linked checks and retain evidence; verify against existing requirements without expanding scope. | Open — execution evidence pending |

These dispositions were approved under the user's explicit delegation on 2026-10-25. No gap is marked fixed, passed, or closed by this decision. The approved disposition does not resolve OQ-04, OQ-05, or OQ-17.


## 12.8 Traceability Review — G-05 to G-08

**Decision attribution:** The user accepted all four proposed dispositions after explicitly asking the assistant to select the best defensible decisions and record approval under the user's authority. The assistant selected the dispositions under that delegation. This does not imply independent evaluation of each disposition by the user or approval by every team member.

**Status rule:** These are approved review dispositions, not evidence that the gaps are fixed or that any test has passed. G-05 to G-08 remain open until the linked edge cases, criteria, and verification evidence are complete. The related OQs remain open unless separately resolved.

| Gap | Approved disposition | Required follow-up / dependency | Status |
|---|---|---|---|
| G-05 | Dedicated cases EC-44 (saved-detail edits) and EC-45 (provider change), with AC links, are now documented. Do not invent required fields or provider-identification behavior. | Resolve applicable field/provider details under OQ-11 and OQ-22, then execute the linked checks and retain evidence. | Open — execution evidence pending; details partly open |
| G-06 | Keep open; add coverage for guidance when sufficient information exists and for disclosing insufficiency when it does not. Do not invent guidance content or sufficiency rules. | Link cases to OQ-24; finalize expected results after guidance content and sufficiency conditions are decided. | Open — partly blocked |
| G-07 | Dedicated first-forecast-of-a-cycle case EC-47 is now documented; do not carry the prior cycle's consumption total into the new cycle baseline. Expected forecast output remains provisional until the forecast method/minimum-input rules are settled. | Link to FR-11.3, BR-06, BR-12, AC-11, and OQ-17; resolve OQ-17, then execute and retain evidence. | Open — execution evidence pending; expected result provisional |
| G-08 | Keep open; verify disclosure when provider information is unavailable, outdated, or unverified and avoid implying universal provider coverage. Forecasting remains available without tariff information. | Link to OQ-01, OQ-02, and OQ-13; do not make provider-specific billing claims without verified applicable information. | Open — conditional blocker |

These dispositions were accepted under the user's delegated authority on 2026-10-25. No gap is marked fixed, passed, or closed by this decision. The dispositions do not resolve OQ-01, OQ-02, OQ-11, OQ-13, OQ-17, OQ-22, or OQ-24.


## 12.9 Traceability Review — G-09 to G-12

**Decision attribution:** The user previously explicitly delegated selection of the best defensible traceability dispositions to the assistant and asked that they be recorded under the user's authority. The assistant selected the dispositions below under that delegation. This does not imply independent evaluation of each disposition by the user or approval by every team member.

**Status rule:** These are approved review dispositions, not evidence that gaps are fixed or tests have passed. G-09 to G-12 remain open until applicable rules, edge cases, and verification evidence are complete. The related OQs remain open unless separately resolved.

| Gap | Approved disposition | Required follow-up / dependency | Status |
|---|---|---|---|
| G-09 | Keep open and blocked for final validation because reading-validity and outdated-data rules remain undecided. Preserve the already documented behavior that a potentially missed reading may leave the prior forecast visible with an outdated-data indication; do not invent a timeout or validity rule. | Link verification to OQ-14 and OQ-16. After those questions are resolved, define cases for invalid readings, lower readings requiring confirmation/correction, and outdated readings, with expected results grounded in the decisions. | Open — blocked |
| G-10 | Keep open as a verification-readiness gap. Do not claim NFR-01/NFR-02 have passed while the environment, workload, and participant details remain TBD. | Define and record the test environment, workload, and participants before running the relevant performance/usability checks; use existing proposed targets as proposed targets, not achieved results. | Open — test setup required |
| G-11 | Dedicated case EC-48 now covers confirmed meter replacement where the new reading is not lower than the previous meter's reading. A confirmed replacement establishes a separate baseline and history is retained; confirmation workflow and warning/remaining-cycle details remain open under OQ-15. | Link the case to FR-06 and OQ-15. Resolve replacement details, then execute and retain evidence. | Open — execution evidence pending; partly blocked |
| G-12 | Separate what-if alerts may be deferred. Keep scenario results clearly labeled and distinct from the normal forecast; do not let a what-if result silently change the normal forecast or its warning state. | Link to FR-02.3–FR-02.4, BR-16, AC-02.6, EC-23, and OQ-21. Add an explicit test for result labeling/separation; do not test a separate what-if alert unless that feature is later approved. | Open — test coverage to add |

These dispositions were recorded under the user's delegated authority on 2026-10-25. No gap is marked fixed, passed, or closed. The decisions do not resolve OQ-14, OQ-15, OQ-16, or OQ-21, and they do not supply the missing test setup for G-10.

## 12.10 Delegated Decision Record — Edge-Case Coverage

**Decision date:** 25 October 2026  
**Decision attribution:** Approved under the user's explicit delegation to select the best defensible disposition and record it under the user's authority. The assistant selected the specific documentation approach; this entry does not imply that every team member separately reviewed or approved it.

The following edge-case additions are accepted for inclusion:
- EC-41 — joining near the end of an active cycle.
- EC-42 — bill images are reference-only; no OCR or automatic extraction.
- EC-43 — warnings remain in-app only.
- EC-44 — editing saved household details.
- EC-45 — provider change and verification of provider-specific billing information.
- EC-46 — guidance when sufficient information exists, with details still open under OQ-24.
- EC-47 — first forecast for a new cycle using a fresh baseline.
- EC-48 — confirmed meter replacement when the new reading is not lower than the old reading.

**Status boundary:** Acceptance of these documentation changes does not resolve their linked open questions, close G-01–G-12, or indicate that any test has been executed or passed. Where expected outcomes depend on unresolved questions, they remain provisional.

## 12.11 TA-Provided Additions — Integration Record (Revision 21, 15 November 2026)

**Decision attribution:** The team supplied three requirements provided by the Teaching Assistant and asked that they be integrated as an incremental refinement. The assistant drafted the integration under that instruction. **No team-member approval is recorded for the resulting wording** at the time of integration.

**What changed:** Added FR-16–FR-18 (Section 4.3), proposed traceability (Section 5.6), draft acceptance criteria and gaps (Section 10.2), OQ-25–OQ-36 (Section 11) and Appendix D. Nothing in the baseline was edited, removed or renumbered. Retired identifiers (FR-09, FR-10, FR-15, AC-09, AC-10, AC-15) were not reused.

**Status rule:** FR-16–FR-18 were provided by the TA and added by the team. No separate TA sign-off record for the integrated wording is included in this package. Their wording was subsequently confirmed under the project lead's decision below. No open question or gap is resolved or closed, and no implementation, execution test or acceptance result is claimed.

### 12.11.1 Delegated Self-Validation of TA-Provided Wording (15 November 2026)

**Decision attribution:** The project lead instructed that the items to be checked be resolved by the team itself. The assistant reviewed them under that instruction and records the dispositions below under the project lead's delegated authority. This does not imply that each member individually reviewed or approved them, and it is a team confirmation, not a TA sign-off.

| Item | Check performed | Disposition |
|---|---|---|
| FR-16.1–FR-16.3, FR-17.1–FR-17.2, FR-18.1–FR-18.3 | Compared word-for-word with the verbatim TA statements; clause splits add no meaning | Confirmed as faithful to the TA statements |
| FR-17.3 (derived) | Restates BR-05/BR-13 (the mandatory 200-unit warning is not removable) and CON-03 (actual and projected values stay distinguishable); the TA wording already says progress uses actual recorded consumption | Accepted as a restatement; no new product rule |
| AC-17.4 (derived) | Follows from FR-17.3 | Accepted |
| AC-17.5 (derived) | Follows from BR-05 and BR-13 | Accepted |
| AC-18.3 (derived) | Applies the existing no-invented-values principle (BR-08, BR-12); it does not decide what the report shows (OQ-34) | Accepted |
| AC-18.4 (derived) | Applies BR-21 and NFR-04 (history integrity); the TA statement is silent on it | Accepted as a restatement |
| OQ-25–OQ-36 | Not answered; the TA statements do not answer them and no approved decision does | **Remain open** |

Result: the wording of FR-16–FR-18 and the derived clauses is confirmed by the team for use as the working baseline. This confirms wording only; it does not resolve any open question, close G-13–G-15, validate the requirements with the TA, or establish that any behavior is implemented or tested.

## 12.12 Decision Record — Monthly Target Ownership and Lifecycle (D-16 to D-18, 15 November 2026)

**Decision attribution:** The assistant presented options with a recommendation for each; the project lead replied "Accept all recommendations". The decisions are therefore **accepted by the project lead on 15 November 2026 ("Accept all recommendations"); individual member approval is not evidenced**. No ADR was created; they refine, and do not contradict, ADR-002 and ADR-003.

| Decision | Question | Selected option | Consequence |
|---|---|---|---|
| D-16 | OQ-28 owner | Household Management owns the monthly consumption target value | Stored as household-level data under logical module ownership; not owned by Threshold Management; no new module. Progress is composed by Application Workflows from reading and billing-cycle data. Which module derives cycle-to-date consumption remains open (OAQ-02). |
| D-17 | OQ-29 editing | The user may edit or remove the target at any time, including during an active cycle | Progress is calculated when shown, against the current target; an edited value must still satisfy the "below 200" rule (OQ-32 open). |
| D-18 | OQ-30 carry-forward | The target persists across cycles until changed or removed | One current target applies to each active cycle. No history of past targets is stored; history depends on OQ-10 (open). |

**Status boundary:** OQ-31–OQ-36 and OQ-25–OQ-27 remain open. G-14 remains open. No implementation or test is claimed.

## 12.13 Decision Record — Actual Consumption Derivation (D-19, 15 November 2026)

**Attribution:** reported by the project lead as accepted by the team on 15 November 2026 after options and a recommendation were presented; individual member approval is not evidenced. No ADR was created.

**D-19 (architectural question OAQ-02):** Reading Management derives actual cycle-to-date consumption from its accepted readings and exposes it through its published interface, using baseline information it already obtains from Baseline Management; it returns "unavailable" rather than an invented value. Target progress (FR-17) and the report's recorded consumption (FR-18) use this actual consumption; forecast values are never used for it. This decision settles ownership only: the derivation rule, the cycle starting point and the no-defensible-opening-reading case remain under OQ-03 and OQ-17, and progress display (OQ-31) and the report comparison measure (OQ-33) remain open. No implementation or test is claimed.

## 12.14 Decision Record — Export and Report Details (D-20 to D-27, 15 November 2026)

**Attribution:** reported by the project lead as accepted by the team on 15 November 2026 after options and recommendations were presented; individual member approval is not evidenced. No ADR was created. D-20–D-27 refine, and do not change, ADR-002, ADR-003, ADR-006 and ADR-007 and decisions D-06, D-09 and D-19.

| Decision | Question | Selected option | Consequence |
|---|---|---|---|
| D-20 | OQ-25 CSV row structure | One row per record (a reading or a historical forecast) with fixed columns: reading date, recorded value, forecast date, forecast value, associated billing cycle | No pairing of readings with forecasts and no alignment rule. A reading row leaves forecast fields empty and a forecast row leaves reading fields empty. |
| D-21 | OQ-26 unavailable values | Empty field | No marker and no zero. The export never invents a value. |
| D-22 | OQ-27 export scope | All accepted readings and all historical forecast records; no range filter; the current forecast is excluded | Uses only Reading Management and History Management (plus billing-cycle information from Baseline Management); no Forecasting Engine dependency for export. Filename, encoding and delimiter are implementation details. |
| D-23 | OQ-33 report comparison | Recorded (actual) consumption of the report's billing cycle compared with the previous cycle's recorded consumption, shown as a difference in units, actual against actual | Forecasts are not used in the comparison. If the cycle is still active the figure is labeled "to date". |
| D-24 | OQ-34 previous cycle unavailable | The report is still generated and the comparison section shows "not available" with a short reason | Includes the case where the consumption derivation (D-19) returns "unavailable". No figure is invented. |
| D-25 | OQ-35 final forecast | The current forecast for the report's billing cycle at the moment of generation | Labeled as an estimate with its confidence label and generation date. The report covers the current billing cycle against the previous one. |
| D-26 | OAQ-03 comparison rule location | Reading Management returns the cycle-to-cycle consumption difference through its published interface | Application Workflows and Delivery Boundary hold no rule. No CSV alignment rule exists (D-20). |
| D-27 | OAQ-04 stored or generated | Export and report are generated on demand and not stored | No new persistence. |

**Status boundary (superseded for OQ-31, OQ-32 and OQ-36 by Section 12.15):** OQ-10 is unchanged. These decisions complete OQ-25–OQ-27 and OQ-33–OQ-35 only on the project lead's reported acceptance . No implementation or test is claimed.

## 12.15 Decision Record — Target Display, Target Values, Printing and Approvals (D-28 to D-31, 15 November 2026)

**Attribution:** reported by the project lead as accepted by the team on 15 November 2026 after options and recommendations were presented; individual member approval is not evidenced. No ADR was created. D-28–D-31 refine, and do not change, ADR-001–ADR-008 and decisions D-02–D-27.

| Decision | Matter | Selected option | Consequence |
|---|---|---|---|
| D-28 | OQ-31 progress display | Show consumed to date, the target, remaining (target minus consumed) and the percentage of target used, all from actual recorded consumption and labeled "recorded to date" | At or past the target: remaining shows 0 and the display says the target is reached or exceeded, with no alert. No recorded consumption yet: "no recorded consumption yet" instead of 0. No target set: nothing shown. The arithmetic is provided by Reading Management through its published interface; Delivery Boundary only formats it. |
| D-29 | OQ-32 target values | A number greater than 0 and strictly below 200, up to one decimal place | Other values are rejected with an explanation. Existing threshold validation (OQ-06) is unaffected. |
| D-30 | OQ-36 printing | A print-ready view printed through the user's own device; no PDF or other file format | No new format, library or storage. Content as the TA listed: billing-cycle dates, recorded consumption, final forecast and comparison, with actual and forecast clearly distinguished. Presented by Delivery Boundary. |
| D-31 | Approvals | PM-01, PM-02 and PM-03 approved as the architectural mappings (as refined by D-16–D-30); ASR-12 accepted into the ASR register | ASR-12: target ownership and separation from the mandatory 200-unit threshold. No new module, technology or ADR. |

**Status boundary:** With this record OQ-25–OQ-36 are all decided on the project lead's reported team acceptance. They are team decisions; no individual member approval is separately recorded. OQ-10 and OQ-01–OQ-24 are unchanged. G-13–G-15 remain open because no implementation or test exists; no implementation or test is claimed.

## 13. Deliverable Readiness and Validation Status

**Current deliverable status:** This is the complete final-named Markdown PRD artifact derived from the Revision 20 submission candidate, **not an assertion that the human-validation gate is complete**. The working PRD incorporates documented follow-up responses to F-01–F-25 and the document-owner's D-01 decision to consolidate FR-15. The Revision 20 baseline and historical `Draft PRD.md` were left unchanged. The separate Revision 8 validation log documents review decisions and unresolved approval/evidence limitations.

Status of the validation steps:

1. **Independent critique by a different AI tool.** Reported as performed by the document owner (25 findings). The original `Draft PRD.md` is now available for historical comparison, but the independent critique’s verbatim artifact and tool/session evidence were not provided; it could not be checked that the reviewer received only the draft PRD.
2. **Recording each finding, the recorded human disposition, the reason, and the PRD change.** Section 12.5 summarizes the 25 findings; `PRD_Critique_Human_Validation_Log_Revision_8.docx` is the separate finding-by-finding record, including the Revision 20 follow-up. These records do not independently prove that the different AI tool generated the cited findings or that every member approved the final PRD.
3. **Confirming that final wording reflects the team's actual decisions and delegated authority.** The document owner reports that the team confirmed the † clarifications (D-02) on 2026-10-25. No meeting minutes or named approval record were supplied in this review. The FR-15 consolidation is a document-owner decision recorded in D-01, not evidence of team-level approval. The individual document-owner review is recorded separately and is not represented as team approval.
4. **Resolving critical questions.** 24 questions remain open (Section 11).
5. **Reviewing traceability and consistency.** Document-level checks of the 12 active FRs, 21 BRs, linked acceptance criteria, relevant edge cases, T-01–T-04, and A-01–A-07 were completed; their cross-reference corrections are retained from Revision 20. Final team confirmation of the current wording and any unresolved product choices is still pending.
6. **NFR targets and software tests.** NFR-01–NFR-04 targets are reported as accepted in the Revision 18 decision record (Section 6; Section 12.6A; Revision 8 validation log); none has been tested or demonstrated as achieved. **Zero implementation, acceptance, NFR, performance or usability tests were executed during this document audit.** Test conditions, product decisions and evidence remain outstanding.

**Final-file review boundary (26 October 2026):** T-01–T-04 and A-01–A-07 are retained and were checked against their relevant source sections; any new edits in this final artifact are documentation-only clarifications. No open product question is resolved and no gap is marked closed. The complete list of final-file checks, evidence gaps, and missing rubric items is in `Final_PRD_Validation_Report.md`.

**Historical document-level validation note (Revision 3):** At Revision 3, the file was checked against the available Deliverable 1, Deliverable 2/assignment brief, the recorded 25-finding summary, and the PRD structure then current. Section 1.6 was corrected to acknowledge that Deliverable 1 contains the protected-status and six-month recovery claim as part of the problem framing, while preserving the distinction between client/project framing and independently verified official policy evidence. F-23's disposition was updated accordingly. The separate human-validation log remains a distinct deliverable; the critique text itself was not supplied for independent comparison.

**Historical status at Revision 8:** Task 7 triage classifications were recorded for OQ-01–OQ-24, and dispositions were recorded for G-01–G-12. This is a historical status note; see the later revision status and traceability updates for subsequent edge-case additions. All 24 open questions and all 12 traceability gaps remain open unless separately resolved by evidence or decision. D-02 team confirmation is reported by the document owner. Final human validation remains pending. Implementation and testing are not claimed.


**Status of the Revision 21 TA-provided additions (15 November 2026):** FR-16–FR-18 and their draft criteria, gaps and open questions are additive. No separate TA sign-off record for the integrated wording is included in this package; their wording was confirmed by the team under delegated authority (Section 12.11.1). The six validation steps above describe the baseline only. OQ-01–OQ-24 remain open and OQ-25–OQ-36 are newly open. No test of any kind has been executed.

## 14. Historical Consistency Audit — Revision 13

This pass checked the document's revision status, edge-case inventory, traceability-gap follow-up wording, and historical audit notes. It corrected stale revision/status text, updated the edge-case provenance range to EC-01–EC-48, and marked the earlier G-03/G-04/G-05/G-07/G-11 coverage-addition actions as documented in Revision 12 while preserving their open execution/dependency status.

**Checked at Revision 13 (historical record):** the document at that time identified itself as Revision 13; EC-41–EC-48 remain explicitly cross-referenced to acceptance criteria; the historical Revision 10 audit findings for G-04 and G-05 now point to the later additions; open questions and traceability gaps remain open; no test pass or final approval is claimed.

**Still pending at that historical checkpoint:** resolving relevant OQs, executing tests and retaining evidence, deciding NFR targets and test conditions, checking final wording with source/approval records, and completing human/team validation. The later Revision 18 record reports acceptance of the NFR *targets*, but they remain untested. This is a historical document audit, not a substitute for those activities.

## Appendix A. Requirement Provenance

This appendix records, for each item, the decision status found in the supplied D2 evidence and any difference between the D2 text and this PRD. Where a change came from the corrected draft or from the project conversation and no decision record was supplied, it is marked unverified.

| Item | D2 reference | Decision status in D2 | Provenance note |
|---|---|---|---|
| UG-01 to UG-04 | D2 §3.2, §5.2.2 | User-level goals listed; no four-goal grouping in D2 | Four-goal consolidation recorded in review batch (8), Section 12.1; unverified |
| UL-01 to UL-22 | D2 §5.3 | Proposed shared vocabulary (D2 §4.6) | Team review of definitions not evidenced |
| FR-01 | D2 §5.5 FR-01, FR-09 | Accept | Consolidation recorded as Modify (12.3); single-screen title of FR-09 not carried over; unverified |
| FR-02 | D2 §5.5 FR-02, FR-10 | Accept | Consolidation recorded as Modify (12.3) |
| FR-03 | D2 §5.5 FR-03 | Accept (warnings and recalculation combined) | Recalculation sits in FR-11 here; FR-03.5 added to expose BR-01 and BR-13 as a capability; clarifications † |
| FR-04 | D2 §5.5 FR-04 | Accept; formula open | — |
| FR-05 | D2 §5.5 FR-05 | Accept | Lower-reading wording draws on D2 BR-07 and EC-37; FR-05.3 clarified † |
| FR-06, FR-07, FR-08 | D2 §5.5 | Accept | FR-07.2 restores "pre-populate" from D2 FR-07 |
| FR-11 | D2 §5.5 FR-11 | Accept | FR-11.3 added to cover the initial forecast (D2 BR-06, BR-12, CON-02); clarification, not separately approved |
| FR-12 | D2 §5.5 FR-12 | Accept | "Proximity" became "relationship"; unverified |
| FR-13 | D2 §5.5 FR-13 | Accept | — |
| FR-14 | D2 §5.5 FR-14 | Accept | Guidance limited to triggered warnings; D2 AC-14 also covers approaching a threshold; unverified |
| FR-15 | D2 §5.5 FR-15 | Historical source requirement | Retired in this PRD by D-01; consolidated into FR-08 and existing audience scope |
| NFR-01 to NFR-03 | D2 §5.6 | Accept as a proposed target | NFR-02 uses "shall" as in D2 |
| NFR-04 | D2 §5.6 | Modified and accepted for the working draft | — |
| BR-01 to BR-11 | D2 §5.7 | Accepted for the current working baseline | D2 §5.13: retained as documented working rules |
| BR-12 to BR-21 | D2 §5.7 | Accepted for the current working baseline | D2 §5.13: marked for team confirmation; see 12.2. BR-06 uses "shall explain" as in D2 |
| CON-01 to CON-10 | D2 §5.8 | Retained as project constraints (D2 §5.13) | — |
| OQ-01 to OQ-11 | D2 §5.9 | Open | — |
| OQ-12, OQ-13 | Not in D2 §5.9 | — | Support in D2 §4.2 (attachment restrictions) and §3.6 IC-01 (provider coverage) |
| OQ-14 to OQ-24 | New | — | Raised from findings F-02 to F-06, F-09 to F-12, F-18; owners TBD |
| FL-01 to FL-07, EC-01 to EC-48 | D2 §5.10 for source ECs; EC-41 to EC-48 added during review | Retained for traceability and review (D2 §5.13) | Wording of EC-01, EC-05, EC-23, EC-37 revised †; EC-41 to EC-48 added as review coverage |
| AC-01 to AC-15, AC-X1 to AC-X8 | D2 §5.11 | Historical source set retained for reconciliation | AC-15 retired and consolidated into AC-08 by D-01; sub-criteria are new wording. D2 AC-01's "no separate Save button" bullet is not carried into this PRD and no decision record for dropping it was supplied |

Other differences from D2 with no supplied decision record: BR-03 refers to a valid forecast (D2: valid new reading); BR-14 omits "Priority" from its D2 title, and no priority rule exists in the source.


## Appendix B. Requirements-to-Acceptance-Criteria Audit — Revision 10

Audit scope: structural and traceability consistency between active functional requirements, the functional-requirement traceability matrix, acceptance-criteria parent mappings, and the recorded traceability gaps. This is a document audit, not implementation testing or final human validation.

### Checks completed
- All 12 active functional requirements (FR-01–FR-08 and FR-11–FR-14) have a corresponding row in the Functional-Requirement Traceability Matrix.
- Each active functional requirement has a corresponding parent acceptance-criteria group (AC-01–AC-08 and AC-11–AC-14).
- NFR acceptance-criteria groups AC-X5–AC-X8 reference NFR-01–NFR-04 respectively.
- Existing unresolved dependencies remain visible in the acceptance criteria and Open Questions register.
- The 12 traceability gaps G-01–G-12 remain open; the presence of a link is not evidence of implementation or test success.

### Findings requiring follow-up
- **AUD-01 — G-03 and G-07 scenario distinction:** Keep both gaps, but make the scenarios explicit when adding edge cases: G-03 covers a user entering an already-active cycle near its end; G-07 covers the first forecast for a new cycle with a fresh baseline and no previous-cycle consumption carried forward. Do not duplicate one test and claim it covers both.
- **AUD-02 — G-04 dedicated edge-case coverage (addressed in Revision 12):** EC-42 and EC-43 now provide dedicated edge-case identifiers and acceptance-criteria links for bill-image reference-only behavior and in-app-only warnings. G-04 remains open until the linked checks are executed and evidence is retained.
- **AUD-03 — G-05 saved-detail/provider-change coverage (addressed in Revision 12):** EC-44 and EC-45 now provide dedicated cases and acceptance-criteria links. Required fields and provider-change details remain open under OQ-11/OQ-22; G-05 remains open pending decisions and execution evidence.
- **AUD-04 — G-01/G-02/G-06/G-08/G-09/G-10/G-11/G-12 remain evidence-dependent:** Their recorded blockers and missing coverage must remain visible. This audit does not close them.
- **AUD-05 — Open-question and target status (historical Revision 10 observation):** OQ-01–OQ-24 were open. At Revision 10 NFR targets and dependent criteria were described as proposed/provisional where indicated; the subsequent recorded Revision 18 decision accepted the NFR targets, **not** their test results. No execution or pass status is claimed.

### Audit conclusion
Structural mapping is present for all active functional requirements and their parent acceptance-criteria groups. Revision 12 added EC-41–EC-48 and the explicit edge-case-to-acceptance-criteria crosswalk. G-01–G-12 remain open; some cases still require unresolved decisions and execution evidence, and unresolved OQs prevent full verification of dependent criteria. Final human/team validation is still required.


## Appendix C. Priority Open-Question Resolution Proposals — Revision 14 (proposal status)

**Purpose and authority.** This appendix converts the existing open-question triage into concrete implementation proposals under the user's previously delegated instruction to choose the best practical decisions. These are recorded as **proposed project decisions pending human/team validation**, not as evidence of regulatory truth, independent team approval, or completed testing. The source PRD's OQ rows remain Open until the responsible reviewer accepts these proposals and the PRD's status/traceability is updated.

### C.1 Core forecast behavior

**OQ-17 — Forecast inputs and method (proposed).** Use the current billing cycle's start/end dates, meter identity/baseline, and dated valid readings. Where two valid readings exist for the same meter and cycle, calculate observed daily consumption as the difference in cumulative meter readings divided by elapsed days. Estimate end-of-cycle consumption as defensible cycle-to-date consumption plus observed daily consumption multiplied by remaining cycle days. Two readings that do not establish cycle-to-date consumption may establish a rate but are not, by themselves, sufficient to determine the full-cycle total; request an opening/cycle-to-date baseline or use an explicitly supported, clearly labeled prior-cycle basis. Do not calculate a rate across a meter replacement or billing-cycle boundary. Prefer current-cycle readings; if not enough data exist, use a usable prior-cycle daily rate if available and clearly label the estimate low confidence. If no defensible consumption rate/baseline exists, ask for the missing reading or baseline rather than inventing a numeric rate. The product must not wait for extensive history: two dated readings or a valid opening baseline plus one subsequent reading are sufficient to start a basic rate-based forecast. **Remaining blocker:** exact fallback if no usable rate exists needs a human product decision because the available evidence does not define a defensible numeric fallback.

**OQ-04 — Confidence (proposed).** The interface vocabulary remains Low, Medium, and High, but this PRD does not yet define a defensible classification rule. For the first release, label forecasts Low by default; do not assign Medium or High until the team defines objective input/freshness criteria and verifies them. Do not claim that labels are statistically calibrated until back-testing against actual subsequent readings has been completed. Confidence must not suppress the mandatory 200-unit warning. OQ-04 remains Open until the rule is approved.

**OQ-05 — Accuracy target (proposed).** Defer a numeric accuracy guarantee. Record forecasts and later observed cycle totals so the team can evaluate error retrospectively. Do not claim accuracy until a representative evaluation set, error metric, and target are approved.

**OQ-03 — Billing dates (proposed).** Require cycle start date and cycle end date, plus each meter reading's date and value. Treat the cycle end date as the last date of the cycle; calculate remaining days consistently from the current local date and documented cycle boundaries. Reject impossible date orderings and request correction. Do not support irregular cycles beyond user-entered explicit start/end dates in the first release unless the team validates additional rules.

### C.2 Reading validity, cycle changes, and stale data

**OQ-14 — Reading validity (proposed).** Reject missing/non-numeric values, negative values, invalid dates, and readings outside the declared cycle where the workflow requires a current-cycle reading. On the same meter and cycle, a reading lower than the previous accepted reading is a potential inconsistency: do not overwrite the accepted reading or silently calculate from it; ask the user to correct or confirm whether a meter change/reset occurred. Avoid repeated verification loops. A confirmed meter replacement follows OQ-15.

**OQ-15 — Meter replacement (proposed).** Provide an explicit “meter replaced” confirmation path. Require the replacement date and first reading on the new meter; retain the old meter's readings/history and create a separate baseline. Never subtract the old meter's last reading from the new meter's reading. Recalculate using only the new meter's usable readings and remaining cycle dates. Re-evaluate current-cycle warnings from the resulting forecast while preserving user threshold settings. If the replacement date or new baseline is missing, request it before producing a numeric post-replacement projection.

**OQ-16 — Outdated data (proposed).** Do not invent a fixed number of days as an official rule. Mark a forecast “potentially outdated” when the system knows an expected reading was missed or the user has not updated it at the next entered/expected checkpoint. If no schedule/checkpoint exists, show the date of the latest reading and disclose that freshness cannot be assessed. Keep the last forecast visible, lower confidence conservatively where inputs are stale, and never represent projected usage as an actual reading. The exact missed-reading interval remains a product-owner choice.

**OQ-10 — History retention (proposed).** Preserve prior readings and forecasts across cycle/meter changes for the user's continued reference, but do not claim indefinite retention. Defer export and deletion UX if necessary; before implementation, define a retention period and deletion/access policy based on platform and privacy requirements. Until then, storage design and privacy claims remain conditional.

### C.3 Thresholds and warning behavior

**OQ-18 — Comparison and display (proposed).** Compare the unrounded numeric projected cycle total against the threshold; round only for display. Show projected cycle consumption, threshold value, and whether the projection is below, at, or above the threshold. If showing “units remaining,” define it as threshold minus projected cycle total and allow negative values to indicate the projection exceeds the threshold; label the basis explicitly. Always evaluate the mandatory 200-unit rule against the unrounded projection.

**OQ-19 — Threshold management (proposed).** Keep the default thresholds of 150, 170, and 190 available; allow users to add custom thresholds but do not allow removal of defaults in the first release. When a threshold is edited, evaluate the new value immediately: if the forecast already meets/exceeds it, show one warning at save time, then follow existing re-arming/non-spam rules. Do not generate duplicate alerts for the same unchanged state.

**OQ-20 — Mandatory warning (proposed).** The mandatory 200-unit warning cannot be permanently dismissed while the forecast remains at or above 200. A user may close the detailed message for the current view, but a persistent in-app indicator remains and the warning is shown again on a meaningful forecast update or when the relevant warning view is reopened. Low confidence does not suppress it.

**OQ-21 — What-if alerts (proposed).** Defer independent alerts for what-if scenarios. Show a clearly labeled scenario result only; do not change normal forecast status, normal warning state, or persistent warning indicators based solely on a hypothetical scenario.

### C.4 Data fields, privacy, guidance, and externally verified claims

**OQ-22 — Core fields (proposed).** Keep required data minimal: household label (optional), provider name/identifier (optional for forecasting), billing-cycle start/end dates, dated meter reading values, and meter identity/change confirmation. Appliance entries should capture a user-defined name, optional estimated usage/power and duration fields only where needed for a what-if calculation, and optional planned usage limits. Do not make provider details or appliance inventory mandatory for the basic meter-based forecast. Final field schema and what-if formula require product validation before implementation.

**OQ-23 — Platform, access, and language (proposed).** Do not assume account/login, supported browsers, or languages without a project decision. For the first release, document the intended deployment platform and supported language(s), restrict saved household data to the household user who created it unless shared access is explicitly designed, and specify a privacy/data-retention policy before collecting attachments or persistent household data. If platform, authentication, or security expectations remain unspecified in the assignment, flag them for instructor/team confirmation rather than inventing compliance claims.

**OQ-24 — Guidance (proposed).** Provide concise, non-prescriptive usage guidance alongside a relevant warning when enough information exists to make the guidance useful. Guidance may suggest checking high-use appliances, reducing discretionary usage, and submitting a current reading; it must not imply remote appliance control or guaranteed savings. If appliance information is absent, provide general guidance and explicitly state the limits of personalization. Keep what-if outputs separate from the normal forecast and warnings.

**OQ-01, OQ-02, OQ-08, OQ-13 — External facts/ownership.** Keep these open until official applicable sources, a named update owner/process, evidence for protected-status/recovery claims and the rationale for 200 units, and a verified launch provider list are supplied. Do not invent regulatory evidence or promise universal provider coverage. Until then, omit unverified protected-status/recovery claims and disclose provider-information coverage limits.

**OQ-06 — Custom thresholds (proposed).** Accept positive numeric values at a documented precision; reject blank, non-numeric, zero, negative, and duplicate thresholds. Use a consistent display precision and compare unrounded values. Exact maximum/minimum bounds should be set after the team confirms plausible usage and interface constraints.

**OQ-07 and OQ-09 — Defer.** Do not add a date-of-threshold forecast or shared-flat bill splitting to the first release. Preserve both as out of scope unless explicitly approved later.

**OQ-11 — Provider changes (proposed).** Store provider details as editable reusable profile data. When changed, apply the new provider to future explanations; do not silently rewrite historical explanations or claim a historical tariff was valid without evidence. If a change occurs mid-cycle, show a clear effective-date choice or defer provider-specific explanations for that cycle. Core forecasting continues independently.

**OQ-12 — Attachments (proposed).** Keep bill images optional reference attachments only. No OCR, extraction, validation, or auto-population. If attachment storage limits/privacy rules cannot be specified, defer image upload without blocking manual entry and forecasting.

### C.5 Implementation order and acceptance gate

1. Validate OQ-03, OQ-14, OQ-17, and OQ-18 before implementing/verifying core numeric forecasts.
2. Validate OQ-04 and OQ-16 before claiming confidence-label correctness or deterministic stale-data behavior.
3. Validate OQ-15 and OQ-22 before finalizing meter-change and data-entry/storage designs.
4. Validate OQ-19 and OQ-20 before finalizing threshold editing and mandatory-warning interactions.
5. Obtain source evidence for OQ-01/OQ-02/OQ-08/OQ-13 before any provider coverage, tariff, protected-status, or recovery claims.
6. Execute and record acceptance tests for all active criteria, including EC-41–EC-48. Do not mark any gap closed based solely on this appendix.

**Status after this appendix:** The proposals remain proposals pending explicit human/team validation and any required source evidence. The OQ status values in the register remain Open; this appendix does not claim final approval or test completion.


## Appendix D. TA-Provided Requirement Provenance — Revision 21

| Item | Source | Provenance note |
|---|---|---|
| FR-16 | TA Req#1 (provided by the TA to the team) | Statement preserved verbatim in Section 4.3; clause split only; no separate TA sign-off record is included; wording confirmed by the team under delegated authority, Section 12.11.1 |
| FR-17 | TA Req#2 (provided by the TA to the team) | Statement preserved verbatim; FR-17.3 is a derived clause (from CON-03, BR-05), accepted under Section 12.11.1 |
| FR-18 | TA Req#3 (provided by the TA to the team) | Statement preserved verbatim; clause split only |
| AC-16–AC-18 | Drafted during Revision 21 integration | Draft; derived criteria are marked; not validated |
| G-13–G-15 | Revision 21 | New gaps for the added requirements |
| OQ-25–OQ-36 | Revision 21 | Raised from missing details in the TA statements; owners TBD; not triaged |
| Identifier choice | Revision 21 | FR-16 onward chosen because FR-15 is retired; no baseline or retired identifier reused |

The baseline requirement provenance remains in Appendix A and is unchanged.
