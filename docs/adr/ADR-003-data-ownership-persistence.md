# ADR-003: Data Ownership and Persistence

- **Status:** Accepted
- **Decision authority:** Human/team decision

## Context
Modules need persistent information while preventing uncontrolled cross-module data changes. Coordinated updates must preserve integrity.

## Alternatives considered
1. One shared database with logical module ownership.
2. Separate databases per module.

## Decision
Use one shared database with logical module ownership. Each module owns its data. Other modules must access it through the owner's published interface. Transactions may be used where coordinated updates require them.

## Rationale
This supports the modular monolith and avoids distributed persistence complexity while preserving ownership boundaries.

## Trade-offs / consequences
- Logical boundaries must be enforced even though storage is shared.
- Database product, schema, ORM and exact transaction mechanism are not selected.
- D-12 confirms that consistency outcomes are binding while implementation details remain open.
