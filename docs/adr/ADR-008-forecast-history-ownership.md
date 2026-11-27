# ADR-008: Forecast History Ownership

- **Status:** Accepted
- **Decision authority:** Human/team decision

## Context
The application must maintain a current forecast and preserve relevant prior forecasts without mixing calculation ownership and history storage.

## Alternatives considered
1. Forecasting Engine owns current forecast; History Management owns historical forecast records.
2. History Management owns all forecast calculations and current state.
3. Forecasting Engine owns all current and historical forecast records.

## Decision
Forecasting Engine owns forecast calculations and current forecast results. History Management owns preservation and retrieval of historical forecast records.

## Rationale
This keeps calculation responsibility with Forecasting Engine while giving historical record management a distinct owner.

## Trade-offs / consequences
- Application Workflows coordinates handoff.
- D-07 specifies that only superseded current forecasts are preserved and that preservation/replacement has an atomic outcome.
- Exact transaction implementation remains open.
