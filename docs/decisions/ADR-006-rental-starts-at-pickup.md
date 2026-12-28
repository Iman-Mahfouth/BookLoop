# ADR-006: The rental starts at the pickup

Date: 2026-12-25  .  Status: Accepted, one case added by ADR-008  .  Decided by: Iman

## Context
The borrower pays before they get the book. When we tried the website, the end date was fixed, so a rental could start after its own end. And if the pickup never happened, the borrower's money stayed with the platform with no end.

## Decision
- The rental starts when the borrower confirms the pickup, or when the admin decides that the pickup happened. The end date is counted from that day.
- The owner confirms the pickup first, then the borrower. Each one has a limited time.
- If the owner does not confirm in time, the rental is cancelled automatically and the borrower gets all their money back.
- If the owner confirms but the borrower does not, the admin checks the evidence. If it does not show that the pickup happened, the rental is cancelled and the borrower gets all their money back.

## Why
- The borrower should pay only for the days when they have the book.
- The borrower's money cannot wait forever for a pickup.
- The borrower's silence does not prove that they got the book, and the owner's word alone does not prove it (ADR-004).

## Options we rejected
- A fixed end date: a late pickup takes days from the borrower.
- An automatic refund when only the borrower does not confirm: the borrower could keep the book and the money.
- Start the rental when the borrower does not answer: they could pay for a book they never got.
- A penalty for the owner or a partial refund: more rules than the MVP needs.

## Consequences
- An owner who gave the book but has no proof can lose it with no compensation. This does not mean that the owner lied. The platform cannot prove the pickup, and we accept this risk in the MVP. A message tells the owner to keep proof.
- The deposit can go back before a rental starts. This adds one case to ADR-001.
- In ADR-004, a side that misses its step can lose the deposit. That is about the return, not the pickup.
- The exact steps and time limits are in spec 001 (R2, R16, R17) and spec 002 (R18).
