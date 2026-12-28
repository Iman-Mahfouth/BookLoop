# ADR-004: Silence is not proof

Date: 2026-12-23  .  Status: Accepted, changed in two points by ADR-007  .  Decided by: Iman

## Context
After a rental, one side may not answer, or the two sides may say different things. The platform holds the deposit (ADR-001) and needs a fair way to decide who gets it.

## Decision
- Silence is not proof, and one side's word is not proof.
- Each side has one step to do. The borrower reports the return. The owner confirms it or sends a complaint.
- If a side does not do its step after a reminder, and there is no complaint, the deposit goes to the other side.

## Why
- One side's silence does not prove that the book was not returned.
- The borrower's report alone does not prove that the book was returned.
- The deposit cannot wait forever. A side that got a clear reminder had a fair chance to act. It loses the deposit because it missed its step, not because time proves something about the book.

## Options we rejected
- Give the deposit to the owner when time passes, with no reminder: time passing does not prove that the book is lost.
- Give the deposit back to a borrower who never reports the return: the borrower had the book and did not do their step.
- Give the deposit back on the borrower's report alone: the borrower could report a return that did not happen.

## Consequences
- An admin must review every return that is not confirmed.
- A borrower who returned the book but forgot to report it can lose the deposit, so the reminder must say this clearly.
- The exact steps and time limits are in spec 001 (R4, R5) and spec 002 (R13, R14).
