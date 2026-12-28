# ADR-008: Having the book is not the same as agreeing with its description

Date: 2026-12-28  .  Status: Accepted  .  Decided by: Iman

## Context
In the first rules, a borrower who took the book but did not agree with the description could not start the rental. The book was already with them, but the rental had no end date.

## Decision
- At the pickup, the borrower answers two things: do they have the book, and is the description right?
- If they have the book, the rental starts, even if they do not agree with the description. The admin checks the description in a review, and the deposit stays held.
- If they did not take the book, the rental does not start. The owner can correct the description in the same 48 hours.
- The admin must decide about the description before the deposit moves. The return of the book does not cancel this review.
- Not proven is only for evidence that is not enough after the admin checked it.

## Why
- The days of the rental should count from the day when the borrower has the book (ADR-006).
- The description at the pickup is needed to judge damage later, so a disagreement cannot be forgotten.
- One side's word is not proof (ADR-004).

## Options we rejected
- The rental waits until both sides agree on the description: the borrower has the book, but no end date.
- The borrower's confirmation means that they accept the description: they could pay for damage that was there before.
- Close the review as Not proven when the book comes back: nobody checked the evidence.

## Consequences
- It adds one case to ADR-006. The rest of ADR-006 stays.
- A deposit can wait for the admin's decision about the description, even after a good return.
- The exact rules are in spec 001 (R2, R17) and spec 002 (R18, R26).
