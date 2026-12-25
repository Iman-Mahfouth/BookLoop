# ADR-003: The owner is paid at the end of the rental period

Date: 2026-12-23  .  Status: Accepted  .  Decided by: Iman

## Context
In ADR-002, the owner waits for the rental fee until the return is confirmed. If the borrower is late or never returns the book, the owner waits too. This decision replaces ADR-002.

## Decision
- The platform pays the rental fee, minus the commission, to the owner automatically when the agreed rental period ends.
- This payment does not depend on the return of the book.

## Why
- The owner should not suffer from the borrower's delay.
- The fee pays for using the book during the agreed period. Problems with the book are covered by the deposit (ADR-001).

## Options we rejected
- Pay after the return is confirmed (ADR-002): a late borrower also delays the owner's money.
- Pay the owner at the start: the owner could be paid for a book they never handed over.

## Consequences
- The fee and the deposit are settled at different times.
- The platform must know when the rental period starts (R2 in spec 001).
