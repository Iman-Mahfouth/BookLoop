# ADR-002: The owner is paid after the return

Date: 2026-12-23  .  Status: Superseded by ADR-003  .  Decided by: Iman

## Context
The borrower pays the rental fee at the start, but problems can appear before the book is back.

## Decision
- The platform pays the rental fee, minus the commission, to the owner after the return is confirmed.
- If there is a dispute, the fee waits until the dispute is closed.

## Why
- If the owner is paid at the start and a problem happens, the platform must ask for the money back.
- A confirmed return is one clear moment to settle all the money.

## Options we rejected
- Pay the owner at the start: refunds and disputes become harder.
- Pay the owner only for a successful rental: the owner would lose the fee when the borrower is late, and that is not the owner's fault.

## Consequences
- The owner waits for the money until the book is back.
- The platform must track which fees are waiting and which are paid.