# ADR-004: Inter-Module Communication

- **Status:** Accepted
- **Decision authority:** Human/team decision

## Context
The modular monolith requires predictable communication without exposing internal implementation or adding unnecessary infrastructure.

## Alternatives considered
1. In-process published interfaces.
2. Internal remote APIs.
3. Message broker/event-driven communication.
4. Direct access to another module's internal data/code.

## Decision
Modules communicate through published in-process interfaces only. Direct cross-module access to internal code or data is prohibited.

## Rationale
This enforces module boundaries and avoids network, broker and distributed-system complexity in the initial architecture.

## Trade-offs / consequences
- Interface contracts must be maintained.
- All cross-module calls occur in-process.
- No broker, internal HTTP API or direct database bypass is approved.
