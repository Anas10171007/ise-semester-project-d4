# ADR-002: Module Responsibilities and Boundaries

- **Status:** Accepted
- **Decision authority:** Human/team decision

## Context
The application needs explicit ownership for household, reading, baseline, forecast, threshold, appliance, scenario, billing, history and guidance responsibilities.

## Alternatives considered
1. Approve the proposed ten-module decomposition.
2. Use fewer, broader modules.
3. Use a different decomposition.

## Decision
Approve ten domain modules: Household Management, Reading Management, Baseline Management, Forecasting Engine, Threshold Management, Appliance Management, Scenario Management, Billing Information, History Management and Guidance Management. Their responsibilities and exclusions are defined in `architecture.md`.

## Rationale
The decomposition gives each major domain responsibility a clear owner and supports the approved modular-monolith style.

## Trade-offs / consequences
- Cross-module workflows require explicit published interfaces.
- Module boundaries must be maintained; the exact folder layout is a separate structural decision (D-14).
- The list does not imply every module must persist data or expose a user screen.
