# ARCHITECTURE: BookLoop

CLAUDE.md says what BookLoop is. STATUS.md says which parts are built. ADR-005 says why we build it this way.

## Files
```
main.py                 starts the app
database.py             reads and saves the data in SQLite
rules/                  the business rules. They make the final check and never touch the database
  rental.py             renting and returning (spec 001)
  review.py             complaints and reviews (spec 002)
  deposit.py            saves how the deposit is shared, one time only. rental.py or review.py decides the shares
  photos.py             checks each photo with Pillow, and who can see it (R20 in spec 001, R27 in spec 002)
routes/                 gets the request, calls rules/, saves the result, sends back a page
  rental.py             the rental page
  admin.py              the list of reviews and the decision
  photos.py             saves photos, and opens a photo after rules/photos.py says yes
  clock.py              the demo clock: buttons that move the time, so the demo does not wait for days.
                        The rules do not know about it
templates/              the HTML pages. How they look is in docs/DESIGN.md
  base.html             the top bar and the demo clock, used by every page
  rental.html           the rental page
  admin.html            the admin page. It adds the list and the decision to rental.html
  fields.html           the form fields, used by both pages
static/
  style.css             the colors and the layout
  app.js                shows simple mistakes early, such as an empty field
  logo.svg              the logo
uploads/                the photos. The app creates this folder
tests/
  tests-001.md, tests-002.md    describe the tests
  test_001.py, test_002.py      run them, with the same test IDs
```

The MVP covers specs 001 and 002, with a ready-made book and users. Later: listing a book and rental requests (spec 003), login, search and real payments.

## How the photos are protected
- uploads/ is outside static/, so a photo has no public link. The only way to open it is routes/photos.py.
- routes/photos.py asks rules/photos.py each time. If the answer is no, the photo does not open, even with the right link.
- The app opens the image with Pillow, so a file that only looks like a photo is refused (R20). It saves the photo with a new random name.
- The same check is for texts: routes/ sends to the page only what this user can see (R27).
- The demo has no login (ADR-005), so anyone can choose a user at the top. The check works for the chosen user. A real website needs a login first.

## Data
- User: name, role
- Book: title, owner
- Rental: book, borrower, book value, fee, deposit, number of days, the book's description and its status, start time, end date, rental status, fee status, deposit status, amount returned to the borrower, amount paid to the owner from the deposit, and the time of each event: payment, each side's pickup confirmation, the borrower's "I did not get the book", fee paid to the owner, return report, return confirmed, closed, cancelled. Also the result of the final settlement and the admin's reasons
- Description record: rental, type (original, correction or borrower's note), who wrote it, text, time. Every edit is a new row and no row is changed or deleted.
- Complaint: rental, review, sender, type, text, time, if it came after the return report (R24), the mark "I received the book", accepted or rejected, the reason, the amount for the owner, decision time
- Review: rental, start time, closing time, how it ended, the reason of a pickup decision, and the decision about the description and its reason
- Review reason: review, reason (R8 in spec 002), start time, end time. One review can have more than one.
- Request: review, who was asked, who asked (the admin or the platform), question, time, answer, answer time, if the answer came after the return report. Every question is a new row, so old answers are not lost.
- Photo: rental, who added it, where (pickup, return report, complaint or answer), the complaint or the request that it belongs to, file name, time
- Shared photo: request, photo. The admin shared this photo with the question.
- Demo clock: the current time in the demo

Rental status: created, paid, pickup confirmed by the owner, with the borrower, return reported, received by the owner (the owner confirmed the return, but the deposit is still held), closed, cancelled.
A review is not a rental status. A rental can have any status from "pickup confirmed by the owner" to "received by the owner" and an open review at the same time.
Fee status: waiting, paid, returned. Deposit status: held, settled. Both are empty before the payment.
Description status: written (by the owner), note sent (the borrower did not take the book and wrote what is wrong), corrected (by the owner), confirmed (by the borrower), not agreed (the borrower has the book but does not agree, so a review starts), adopted by the admin, not proven.
When the deposit is settled, the two deposit amounts in Rental together always equal the deposit.

## Main flows

### Everything goes well
1. The owner enters the amounts and the number of days (R1, R16).
2. The borrower pays the fee and the deposit.
3. The owner confirms the pickup and describes the book. If the description is not right, the owner corrects it. Then the borrower confirms, and the rental starts (R2). If the borrower took the book but does not agree with the description, the rental starts and a review starts too (R26).
4. When the end date is over, the platform pays the owner the rental fee minus its commission (R3).
5. The borrower returns the book and sends the return report (R4).
6. The owner confirms (R5).
7. The borrower gets the deposit back (R6).

If the borrower reports the return and the owner confirms it by the end date, steps 5 to 7 happen before step 4.

### The pickup does not happen
1. The owner does not confirm in time: the rental is cancelled (R17).
2. The owner confirms but the borrower does not: a review starts. The admin starts the rental or cancels it. If it starts and the sides do not agree on the description, the admin also decides which one is proven, if any (R18).

### There is a problem after the rental starts
1. A review starts (R7, R8). The admin finds it in the list (R19). The rental goes on.
2. The admin checks the evidence and can ask one or both sides (R9). The other side does not see the complaint (R27).
3. The admin solves the problem. If the return is not finished, the deposit stays held and the rental goes on (R25).
4. When the return is finished and nothing is open, the deposit is settled one time (R23). After that, nothing opens again (R15).

### Main functions
- update_for_time() in rules/review.py: handles actions due at the current time, including the pickup deadline, fee payment, review start and required reminders. It gets the time as a value, so we can test the time limits without waiting.
- decide(): one decision of the admin. close_review() solves a problem while the rental goes on, and settle() also shares the deposit.
- settle_blocker(): checks R23 before the admin settles, and says what is still missing. settle_if_ready() makes the automatic settlement.
- cancel_rental(): cancels a rental that did not start and gives the borrower the fee and the deposit back.
- settle_deposit(): settles the deposit only once for each rental. All the flows use it.

## How to run it
In a terminal, in the bookloop folder:
1. The first time only: py -m pip install -r requirements.txt
2. Start the website: py main.py. Then open http://127.0.0.1:8000. Press Ctrl+C to stop it.
3. Run the tests: py -m pytest tests

The data is saved in bookloop.db. The app creates this file. Each time you start the website with py main.py, the demo begins again: the old rental and the photos are deleted, and the clock goes back to its start. If the tables in database.py change, the app makes the demo data again.

## How to add a feature
1. Check "Not our goal" in docs/PRODUCT.md and the ADRs.
2. Write a new spec. Iman approves it.
3. Write the tests, each one linked to an AC.
4. Write the code: rules/, then database.py, then routes/ and templates/. The pages follow docs/DESIGN.md.
5. Run all the tests, old and new.
6. Update STATUS.md, and this file if something here changed.
