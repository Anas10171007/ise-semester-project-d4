# ADR-006: Cross-Module Workflow Coordination

- **Status:** Accepted
- **Decision authority:** Human/team decision

## Context
Some user workflows require multiple modules to collaborate. Embedding orchestration in a domain module or presentation layer would blur responsibilities.

## Alternatives considered
1. A separate thin application-workflows area.
2. Let one domain module orchestrate all other modules.
3. Let the delivery/presentation layer coordinate domain workflows.

## Decision
Create a separate `application-workflows/` area outside the ten domain modules. It coordinates cross-module operations through published in-process interfaces.

## Rationale
It centralizes orchestration without creating an eleventh domain module or moving domain rules out of their owners.

## Trade-offs / consequences
- It owns no domain data and contains no domain business rules.
- It may coordinate transaction scope where required.
- It must not bypass published interfaces.
