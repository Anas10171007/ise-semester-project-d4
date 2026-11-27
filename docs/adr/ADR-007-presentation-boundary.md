# ADR-007: Presentation and View Composition

- **Status:** Accepted
- **Decision authority:** Human/team decision

## Context
User interaction and view composition need a clear boundary separate from domain responsibilities and cross-module workflow coordination.

## Alternatives considered
1. A separate delivery-boundary area.
2. Place presentation code inside domain modules.
3. Let the presentation layer coordinate domain workflows.

## Decision
Create a separate `delivery-boundary/` area outside the ten domain modules. It handles user-facing interaction and presentation/view composition and uses published module interfaces.

## Rationale
This separates presentation from domain logic and from Application Workflows.

## Trade-offs / consequences
- It contains no domain business rules.
- It must not access module data directly.
- It is distinct from the cross-module workflow coordinator.
