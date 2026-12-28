# DESIGN: BookLoop

This file says how the pages look. The rules and the messages (M1, M2...) are in specs/. The meaning of each status is in docs/ARCHITECTURE.md.

## Pages
- Rental page: one page for the owner and the borrower. Each one sees only their own buttons.
- Admin page: a short list on top (R19 in spec 002). The long texts are not in the list. Opening one rental shows the same rental page, with all the evidence and the decision form.

Who can see each text and photo is in R20 (spec 001) and R27 (spec 002). The pages never show more than that.

The names at the top change the user. The demo clock is in a thin bar under them, away from the rental.

## The rental page, from top to bottom
1. The book's title and the return date, with the status of the rental next to them. If there is an open review, it has its own label beside it. The deposit has a label too: Held or Settled.
2. The stages: Amounts, Payment, Pickup, With the borrower, Return, Closed. Finished stages are green. The current one has the color of the status. A review does not change the stage.
3. The turn box: whose turn it is, what to do, and until when. The message from the spec is under it.
4. The action card: only what this user can do now, with the text and photos they need for it.
5. The review, if there is one, in cards with these names. A card with nothing in it is not shown:
   - Your complaints: the type, the text, the time, the photos and the result.
   - Admin requests and your answers: each question with its answer, its photos and the time when the 48 hours end.
   - Pickup and return: the description, the notes, the return report and their photos.
   - Decision: the result, the reason and the money.
6. Money: Book value, Rental fee, Owner receives, Platform commission, Deposit. The fee and deposit status is next to the amount.
7. What happened: a list of events with their times. It is closed, and opens with one click. It shows an event only after it is saved, and only to the people who can see it.

On a computer, 6 and 7 are beside 4 and 5. On a phone, everything is in one column, in this order.

## The return date
It is the end date (R16 in spec 001), and it is always under the title:
- Before the rental starts: "7 days. The return date is set when the rental starts."
- After it starts: "Due back by the end of 2027-01-10."
- After the return report: the same, and "Return reported on 2027-01-09."
- When the rental is late (R28 in spec 001): "Late. It was due back by the end of 2027-01-10." in red, also during a review.
- After a late return report: "Return reported on 2027-01-12, 2 days late."
- After the rental is closed: the same dates, with no red text.

## The reason for a review
The review label shows the reason, such as "In review: Not reported". The turn box says why in one sentence. R8 in spec 002 explains the reasons. If a review has more than one reason, the page shows each one that the user can see. For a complaint, the side that did not send it sees only "In review".

| Reason | Sentence in the turn box |
|---|---|
| Complaint | You sent a complaint. The admin sees: The owner (or the borrower) sent a complaint. |
| Not confirmed | The owner did not answer the return report in time. |
| Not reported | The borrower did not send a return report in time. |
| Description | The borrower has the book, but does not agree with its description. |
| Pickup not confirmed | The borrower did not confirm the pickup in time, or said that they did not get the book. |

The page shows only the part that happened, with its date.

## Status, color and turn
| Status | Color | Stage | Whose turn |
|---|---|---|---|
| created, no amounts yet | grey | Amounts | Owner: enter the amounts and the number of days |
| created, with amounts | grey | Payment | Borrower: pay |
| paid | blue | Pickup | Owner: confirm the pickup |
| pickup confirmed by the owner | blue | Pickup | Borrower: answer about the pickup. If they did not take the book because of the description, the owner: correct it |
| with the borrower | green | With the borrower | Borrower: return the book by the end date, then send the return report |
| return reported | amber | Return | Owner: answer the return report |
| received by the owner | amber | Return | Borrower: send the return report by the end of day 14. If they already sent it, the admin |
| closed | grey | Closed | Nobody |
| cancelled | grey | Pickup | Nobody |

An open review has a red label and does not change the stage. In a review, it is the turn of the side that was asked or reminded (R9, R13 and R14 in spec 002). If nobody has to answer now, it is the admin's turn. The borrower still sees when to return the book.

The user whose turn it is sees "Your turn: ...". The other users see "Waiting for the owner to ...", "Waiting for the borrower to ..." or "Waiting for the admin to ...". When the admin asked one side a question, the other side sees only "Waiting for the admin to finish the review" (R27 in spec 002).

## Buttons and messages
- A button says what happens, such as "I received the book". Never only "OK" or "Submit".
- The main action is a full green button. Any other action has a white background.
- A user never sees a button that they cannot use now.
- The borrower has four choices at the pickup: "I have the book and the description is right", "I have the book, but the description is not right", "I did not take the book, because the description is not right" and "I did not get the book".
- The admin has three actions that look different: "Ask for evidence", "Solve the complaint, the rental goes on" and "Solve and settle the deposit". If the settlement is not possible now, the page says why. If this is the last open problem and the return is over, the page shows only "Solve and settle the deposit". Before the settlement, the page shows how much each side gets.
- While a side still has time to answer a question from the admin, the page shows no decision form. It says who has to answer and until when (R9 in spec 002).
- Next to the reason of a decision, the page tells the admin who will see it (R27 in spec 002).
- The complaint form has the list of types (R21 in spec 001), the text and the photos. For the owner, the types Damage and Other also have the mark "I received the book". It is empty at the start.
- In a Pickup not confirmed review, the decision form asks: did the pickup happen? If yes and there is a note about the description, it also asks: which description does the evidence support? The answers are the owner's, the borrower's, or not proven. Each question has its own reason field.
- In a Description review, the decision form asks only the second question.
- When a point about the description is not proven, the page shows the owner's description and the borrower's note together, with the words "Not proven".
- An error is in red next to the field with the problem, and the text that the user wrote stays there.
- Color is never the only sign. The status is always written too.
- All the texts are in simple English.
