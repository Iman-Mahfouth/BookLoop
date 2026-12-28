# ADR-007: Solving a complaint does not close the rental

Date: 2026-12-28  .  Status: Accepted  .  Decided by: Iman

## Context
A complaint and the rental were closed together. So if the borrower complained while they still had the book, the admin could close the review and give back the full deposit. After that, the owner could not complain, even if the book never came back.

## Decision
- A complaint has its own result. The admin can solve it while the rental goes on and the deposit stays held.
- The deposit moves one time only, in the final settlement. It never moves while a review or a complaint is open, or while a side still has time to give a needed answer.
- If a complaint is accepted before the return is finished, the amount is saved. It is paid only in the final settlement.
- When the borrower reported the return, the owner confirmed it, nothing is open and no amount is saved, the borrower gets the deposit back at once. If only the owner confirmed, this happens when day 14 after the end date is over.
- The borrower can send a return report until the end of day 14 after the end date, and not later.
- If the admin accepts a Book not returned complaint before this day, and no return report has been sent, it is not final. The borrower can still give the book back and report it, and then the admin looks at the evidence again.
- If the return report is missing, the admin also looks at real evidence that the book came back.

## Why
- An answer to a complaint does not show where the book is.
- The deposit protects the book until the return is settled (ADR-001).
- A last day for the report makes the end of every rental clear.
- An owner who says that they received the book should not get the deposit because the borrower forgot the report.

## Options we rejected
- No review can close before day 14: it holds the deposit even when both sides agree that the book is back.
- Pay the compensation as soon as a complaint is accepted: the deposit could move two times, and less of it would protect the book.
- Give the deposit to the owner as soon as a Book not returned complaint is accepted: the borrower loses the rest of their time, and the book can still come back.
- Give the deposit back when a Book not returned complaint is rejected: a rejected complaint does not prove that the book came back.
- Cancel the open review when the owner confirms the return: a problem could disappear with no decision.

## Consequences
- It changes ADR-001 in two points. Closing a review does not always settle the deposit. A confirmed return with no open complaint does not always give the deposit back at once: if there is no return report, it waits until day 14 is over, and it also waits for an open review about the description or a saved amount.
- It changes ADR-004 in two points. First, a borrower who did not send the report does not lose the deposit if the owner confirmed the return, or if the evidence shows that the book came back. Second, if the owner does not answer the return report in all their time, the borrower still gets the deposit, with one exception: the admin accepted a Book not returned complaint before the report, and new evidence after the report shows that the book did not come back (R24 and AC78 in spec 002). The rest of ADR-004 stays.
- One rental can have more than one review, one after the other.
- The exact rules are in spec 002 (R12 to R15, and R23 to R25).
