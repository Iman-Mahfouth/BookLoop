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
  photos.py             checks each photo and who can see it (R20 in spec 001)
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
uploads/                the photos. The app creates this folder
tests/
  tests-001.md, tests-002.md    describe the tests
  test_001.py, test_002.py      run them, with the same test IDs
```

The MVP covers specs 001 and 002, with a ready-made book and users. Later: listing a book and rental requests (spec 003), login, search and real payments.

## How the photos are protected
- uploads/ is outside static/, so a photo has no public link. The only way to open it is routes/photos.py.
- routes/photos.py asks rules/photos.py each time. If the answer is no, the photo does not open, even with the right link.
- The app checks what is inside the file, not only its name, and saves it with a new random name.
- The demo has no login (ADR-005), so anyone can choose a user at the top. The check works for the chosen user. A real website needs a login first.

## Data
- User: name, role
- Book: title, owner
- Rental: book, borrower, book value, fee, deposit, number of days, the book's description and its status (confirmed by the borrower, adopted by the admin, or not proven), start time, end date, rental status, fee status, deposit status, amount returned to the borrower, amount paid to the owner from the deposit, and the time of each event: payment, each side's pickup confirmation, the borrower's "I did not get the book", fee paid to the owner, return report, return confirmed, closed, cancelled
- Description record: rental, type (original, correction or borrower's note), who wrote it, text, time. Every edit is a new row and no row is changed or deleted.
- Complaint: rental, sender, type, text, time, accepted or rejected
- Review: rental, reason, start time, closing time, decision, reason for the decision, and in a pickup review the decision about the description and its reason
- Request: review, who was asked, who asked (the admin, the platform, or nobody if a side answers a complaint first), question, time, answer, answer time. Every question is a new row, so old answers are not lost.
- Photo: rental, who added it, where (pickup, return report, complaint or answer), file name, time
- Demo clock: the current time in the demo

Rental status: created, paid, pickup confirmed by the owner, with the borrower, return reported, in review, closed, cancelled.
Fee status: waiting, paid, returned. Deposit status: held, settled.
When the deposit is settled, the two deposit amounts in Rental together always equal the deposit.

## Main flows

### Everything goes well
1. The owner enters the amounts and the number of days (R1, R16).
2. The borrower pays the fee and the deposit.
3. The owner confirms the pickup and describes the book. If the description is not right, the owner corrects it. Then the borrower confirms, and the rental starts (R2).
4. When the end date is over, the platform pays the owner the rental fee minus its commission (R3).
5. The borrower returns the book and sends the return report (R4).
6. The owner confirms (R5).
7. The borrower gets the deposit back (R6).

If the owner confirms the return by the end date, steps 5 to 7 happen before step 4.

### The pickup does not happen
1. The owner does not confirm in time: the rental is cancelled (R17).
2. The owner confirms but the borrower does not: a review starts. The admin starts the rental or cancels it. If it starts and the sides do not agree on the description, the admin also decides which one is proven, if any (R18).

### There is a problem after the rental starts
1. A review starts (R7, R8). The admin finds it in the list (R19).
2. The admin checks the evidence and can ask one or both sides (R9).
3. The admin closes the review when the rules allow it (R9-R14).
4. The platform settles the deposit based on the result. The review cannot be opened again (R15).

### Main functions
- update_for_time(): handles actions due at the current time, including the pickup deadline, fee payment, review start and required reminders. It gets the time as a value, so we can test the time limits without waiting.
- close_review(): checks that the review can be closed, then saves the decision and its reason.
- cancel_rental(): cancels a rental that did not start and gives the borrower the fee and the deposit back.
- settle_deposit(): settles the deposit only once for each rental. All the flows use it.

## How to run it
In a terminal, in the bookloop folder:
1. The first time only: py -m pip install -r requirements.txt
2. Start the website: py main.py. Then open http://127.0.0.1:8000. Press Ctrl+C to stop it.
3. Run the tests: py -m pytest tests

The data is saved in bookloop.db. The app creates this file. If the tables in database.py change, the app makes the demo data again.

## How to add a feature
1. Check "Not our goal" in docs/PRODUCT.md and the ADRs.
2. Write a new spec. Iman approves it.
3. Write the tests, each one linked to an AC.
4. Write the code: rules/, then database.py, then routes/ and templates/. The pages follow docs/DESIGN.md.
5. Run all the tests, old and new.
6. Update STATUS.md, and this file if something here changed.
