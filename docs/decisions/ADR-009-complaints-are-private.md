# ADR-009: Complaints go to the admin, not to the other side

Date: 2026-12-28  .  Status: Accepted  .  Decided by: Iman

## Context
The owner and the borrower could read each other's complaints, answers and photos, and answer each other directly.

## Decision
- A complaint goes to the admin. The other side sees only that the rental is in review.
- The admin is between the two sides. When an answer is needed, the admin writes a clear question to one side or to both.
- The admin can share a photo with a question when the side needs it to answer.
- Photos and texts from the pickup and the return report stay shared between the two sides.
- Both sides see the final result, its reason and the money.

## Why
- A side can tell the admin about a problem without starting a fight with the other side.
- A side must know the claim against them to answer it (R9 in spec 002), so the admin's question has to explain it.

## Options we rejected
- Everyone sees everything: private texts and photos go to the other side, and the two sides argue on the page.
- Hide everything, also the claim: a side could lose money without knowing why.
- Hide the photos only on the page: anyone with the link could still open them.

## Consequences
- The admin has more work: every answer needs a question first.
- The admin must not write private details in the reason of a decision, because both sides see it.
- The website checks who can see each text and photo before it sends them.
- The exact rules are in spec 001 (R20) and spec 002 (R9, R27).
