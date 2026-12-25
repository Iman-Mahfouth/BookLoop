# DESIGN: BookLoop

This file says how the pages look. The rules and the messages (M1, M2...) are in specs/. The meaning of each status is in docs/ARCHITECTURE.md.

## Pages
- Rental page: one page for the owner and the borrower. Each one sees only their own buttons.
- Admin page: the list of open reviews on top. Opening one shows the same rental page, with the evidence and the decision form.

The names at the top change the user. The demo clock is in a thin bar under them, away from the rental.

## The rental page, from top to bottom
1. The book's title and the return date, with the status next to them.
2. The stages: Amounts, Payment, Pickup, With the borrower, Return, Closed. Finished stages are green. The current one has the color of the status.
3. The turn box: whose turn it is, what to do, and until when. The message from the spec is under it.
4. The action card: only what this user can do now, with the text and photos they need for it.
5. Money: Book value, Rental fee, Owner receives, Platform commission, Deposit. The fee and deposit status is next to the amount.
6. What happened: a list of events with their times. It shows an event only after it is saved.

On a computer, 5 and 6 are beside 4. On a phone, everything is in one column, in this order.

## The return date
It is the end date (R16 in spec 001), and it is always under the title:
- Before the rental starts: "7 days. The return date is set when the rental starts."
- After it starts: "Due back by the end of 2027-01-10."
- After the return report: the same, and "Return reported on 2027-01-09."
- If the end date passes with no report: "Late. It was due back by the end of 2027-01-10." in red.

## The reason for a review
The status shows the reason, such as "In review: Complaint". The turn box says why in one sentence. R8 in spec 002 explains the reasons.

| Reason | Sentence in the turn box |
|---|---|
| Complaint | The owner (or the borrower) sent a complaint. |
| Not confirmed | The owner did not answer the return report in time. |
| Not reported | The borrower did not send a return report in time. |
| Pickup not confirmed | The borrower did not confirm the pickup in time, or said that they did not get the book. |

The page shows only the part that happened, with its date. Everyone sees the same reason.

## Status, color and turn
| Status | Color | Stage | Whose turn |
|---|---|---|---|
| created, no amounts yet | grey | Amounts | Owner: enter the amounts and the number of days |
| created, with amounts | grey | Payment | Borrower: pay |
| paid | blue | Pickup | Owner: confirm the pickup |
| pickup confirmed by the owner | blue | Pickup | Borrower: confirm the pickup. After a note about the description, the owner: correct it |
| with the borrower | green | With the borrower | Borrower: return the book by the end date, then send the return report |
| return reported | amber | Return | Owner: answer the return report |
| in review | red | Pickup for Pickup not confirmed, Return for the other reasons | The side that was asked or reminded (R9, R13 and R14 in spec 002). If nobody has to answer now, the admin |
| closed | grey | Closed | Nobody |
| cancelled | grey | Pickup | Nobody |

The user whose turn it is sees "Your turn: ...". The other users see "Waiting for the owner to ...", "Waiting for the borrower to ..." or "Waiting for the admin to ...".

## Buttons and messages
- A button says what happens, such as "I received the book". Never only "OK" or "Submit".
- The main action is a full green button. Any other action has a white background.
- A user never sees a button that they cannot use now.
- The borrower has three choices at the pickup: confirm, say what is wrong with the description, or say that they did not get the book.
- The complaint form has the list of types (R21 in spec 001), the text and the photos.
- In a Pickup not confirmed review, the decision form asks: did the pickup happen? If yes and there is a note about the description, it also asks: which description does the evidence support? The answers are the owner's, the borrower's, or not proven. Each question has its own reason field.
- When a point about the description is not proven, the page shows the owner's description and the borrower's note together, with the words "Not proven".
- An error is in red next to the field with the problem, and the text that the user wrote stays there.
- Color is never the only sign. The status is always written too.
- All the texts are in simple English.
