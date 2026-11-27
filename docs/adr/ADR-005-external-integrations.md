# ADR-005: External Services and Integrations

- **Status:** Accepted
- **Decision authority:** Human/team decision

## Context
Potential integrations include smart meters, OCR, external notifications, tariff/provider information and other external services. No initial integration requirement has been approved as a dependency.

## Alternatives considered
1. Introduce relevant external services in the initial architecture.
2. Do not introduce external service dependencies without a documented requirement and team approval.

## Decision
Do not introduce external service dependencies as part of the initial architecture without a documented requirement and team approval.

## Rationale
This avoids unsupported scope, cost, security and operational dependencies.

## Trade-offs / consequences
- Meter readings remain manual.
- Bill images are optional reference attachments only; OCR/extraction is out of scope.
- Warnings remain in-app only.
- Verified tariff/provider information may be needed for billing explanations, but its source and update process remain open; this ADR does not approve a particular integration.
