# ADR-001: Modular Monolith Architecture

- **Status:** Accepted
- **Decision authority:** Human/team decision

## Context
The product has ten distinct domain responsibilities and requires clear boundaries, but the project has no approved need for independently deployed services. The architecture must remain understandable and manageable for an initial implementation.

## Alternatives considered
1. Layered architecture.
2. Modular monolith.
3. Microservices.

## Decision
Adopt a **Modular Monolith** with ten cohesive domain modules.

## Rationale
A layered design may concentrate business responsibilities in broad layers and weaken domain boundaries. Microservices would add network communication, deployment and distributed consistency complexity without a documented need. A modular monolith preserves modularity while keeping the initial system operationally simpler.

## Trade-offs / consequences
- Modules must enforce boundaries within one application.
- Independent deployment/scaling is not provided.
- Future extraction of a module would require a separate approved decision.
- No language, framework or deployment technology is selected.
