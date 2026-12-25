# Tests for spec 002: Complaints and review

Spec: specs/002-complaints-and-review.md. The messages M7 to M14, M28 and M29 are written there. The other messages are in spec 001. The test IDs continue from tests/tests-001.md.

Data for every test, unless the input says something else:
- Book value 60₪, rental fee 10₪, deposit 40₪.
- Both sides confirmed the pickup and the condition "good, no marks" on 2027-01-03 at 10:00.
- The end date is 2027-01-10. So day 2 after the end date is 2027-01-12, and day 14 is 2027-01-24 (R8).

All data is invented. The results are from the run of tests/test_002.py on 2026-12-25, in Claude's workspace. Iman ran them again on the same day on their own computer, and all of them passed. T87 changed after that, and Iman ran all the tests again: all passed.

## Starting a review

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T14 | AC9 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "10 pages are torn" (Damage) at 15:00 | Review with the reason Complaint. Both see M7. The 40₪ deposit is still held | In review: Complaint. Both saw M7. Deposit held | Pass |
| T15 | AC9 | The borrower sends the return report on 2027-01-09 at 10:00. The borrower sends the complaint "The owner has the book but does not confirm" (Other) on 2027-01-10 at 10:00 | Review with the reason Complaint. Both see M7. The 40₪ deposit is still held | In review: Complaint. Both saw M7. Deposit held | Pass |
| T16 | AC10 | The borrower sends the return report on 2027-01-09 at 10:00. The owner does not answer. Now it is 2027-01-11 at 10:00 | Review with the reason Not confirmed. Both see M7. Owner sees M10. The 40₪ deposit is still held | In review: Not confirmed. Both saw M7, the owner saw M10. Deposit held | Pass |
| T17 | AC11 | No return report. Check on 2027-01-12, then on 2027-01-13 | 2027-01-12: no review yet. 2027-01-13: review with the reason Not reported. Both see M7. Borrower sees M11. Owner sees M14. The 40₪ deposit is still held | 2027-01-12: no review. 2027-01-13: Not reported. M7, M11 and M14 shown. Deposit held | Pass |
| T18 | AC12 | After T17, the owner sends the complaint "The book was not returned" (Book not returned) on 2027-01-14 at 10:00 | The reason becomes Complaint. The 40₪ deposit is still held | Reason changed to Complaint. Deposit held | Pass |

## The admin's decision

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T19 | AC13 | After T18, the admin accepts the complaint at 10:05 and writes a reason. The borrower had no chance to respond | The review stays open. Admin sees M13. The 40₪ deposit is still held | Refused with M13. Still in review. Deposit held | Pass |
| T20 (nasty input) | AC13 | After T18, the borrower responds. The admin accepts the complaint and writes only spaces as the reason | The review stays open. Admin sees M13. The 40₪ deposit is still held | Refused with M13. Still in review. Deposit held | Pass |
| T21 | AC14 | After T18, the admin asks the borrower on 2027-01-14 at 12:00. The borrower does not respond. On 2027-01-16 at 12:00 the admin accepts the complaint with the reason "In a message on 2027-01-12, the borrower wrote that the book is still with them" | The review is closed. Owner gets 40₪. Borrower gets 0₪. Both see M9 | Closed. Owner got 40₪, borrower 0₪. Both saw M9 | Pass |
| T22 | AC15 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "The cover corner is slightly bent" (Damage) at 15:00. The borrower responds. The admin rejects the complaint with the reason "Normal wear" | Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9. Counted as a Successful rental | Borrower got 40₪, owner 0₪. Both saw M9. Successful | Pass |
| T23 | AC16 | After T14, the borrower responds. The admin accepts the complaint, enters 15 and writes a reason | Owner gets 15₪. Borrower gets 25₪. Both see M9. Not counted as a Successful rental | Owner got 15₪, borrower 25₪. Both saw M9. Not successful | Pass |
| T24 | AC16 | After T14, the borrower responds. The admin decides that the book is unusable, enters 40 and writes a reason | Owner gets 40₪. Borrower gets 0₪. Both see M9 | Owner got 40₪, borrower 0₪. Both saw M9 | Pass |
| T25 (nasty input) | AC16 | After T14, the borrower responds. The admin accepts the complaint, enters 41 and writes a reason | Refused with M8. The review stays open. The 40₪ deposit is still held | Refused with M8. Still in review. Deposit held | Pass |
| T26 | AC17 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "I did not receive the book" (Book not returned) at 15:00. The borrower responds. The admin accepts the complaint and writes a reason | Owner gets 40₪. Borrower gets 0₪. Both see M9 | Owner got 40₪, borrower 0₪. Both saw M9 | Pass |
| T27 | AC18 | Same as T26, but the borrower answers with handover.jpg, a photo of the owner with the book, and the admin rejects the complaint and writes a reason | Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9. Counted as a Successful rental | Borrower got 40₪, owner 0₪. Both saw M9. Successful | Pass |
| T28 | AC19 | No return report. The owner sends the complaint "The book was not returned" (Book not returned) on 2027-01-12 | Refused with M12. No review starts. The 40₪ deposit is still held | Refused with M12. No review. Deposit held | Pass |

## Closing a review with no complaint

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T29 | AC20 | After T16, the owner confirms that they received the book on 2027-01-12 at 09:00 | The review is closed. Borrower gets 40₪. Both see M9. Not counted as a Successful rental | Closed. Borrower got 40₪. Both saw M9. Not successful | Pass |
| T30 | AC21 | After T16, the owner does not answer. The admin tries to close the review on 2027-01-12 at 10:00 (72 hours after the return report, 24 hours after the admin's request) | The review stays open. The 40₪ deposit is still held | Refused with M13. Still in review. Deposit held | Pass |
| T31 | AC21 | After T16, the owner does not answer. The admin closes the review on 2027-01-13 at 10:00 (48 hours after the admin's request) | The review is closed. Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9 | Closed. Borrower got 40₪, owner 0₪. Both saw M9 | Pass |
| T32 | AC22 | After T17, no return report and no complaint. The admin tries to close the review on 2027-01-24, then on 2027-01-25 | 2027-01-24: the review stays open. 2027-01-25: the review is closed. Owner gets 40₪. Borrower gets 0₪. Both see M9 | 2027-01-24: still in review. 2027-01-25: closed. Owner got 40₪, borrower 0₪. Both saw M9 | Pass |
| T33 | AC23 | After T17, the borrower sends the return report on 2027-01-23 at 10:00 (day 13). The owner does not answer. The admin tries to close the review on 2027-01-25 at 09:00 | 2027-01-23 at 10:00: owner sees M10. 2027-01-25 at 09:00: the review stays open and the 40₪ deposit is still held. The owner's time ends at 10:00 | Owner saw M10. 2027-01-25 at 09:00: still in review. Deposit held | Pass |
| T34 | AC24 | Same as T33, but the admin closes the review on 2027-01-25 at 10:00 (48 hours after the request) | The review is closed. Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9 | Closed. Borrower got 40₪, owner 0₪. Both saw M9 | Pass |
| T35 | AC12 | After T17, the borrower sends the return report on 2027-01-23 at 10:00. The owner sends the complaint "I did not receive the book" (Book not returned) on 2027-01-24 at 10:00. Now it is 2027-01-25 at 10:00 | The reason is Complaint. The review stays open. The 40₪ deposit is still held | In review: Complaint. Deposit held | Pass |
| T36 | AC20 | After T17, the borrower sends no return report. The owner confirms that they received the book on 2027-01-15 | The review is closed. Borrower gets 40₪. Both see M9. Not counted as a Successful rental | Closed. Borrower got 40₪. Both saw M9. Not successful | Pass |

## After the review

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T37 (nasty input) | AC25 | After T31, the owner sends the complaint "10 pages are torn" (Damage) | Refused with M6. The decision does not change. The borrower keeps the 40₪ | Refused with M6. Borrower keeps 40₪ | Pass |

## When the pickup is not confirmed

In these tests, the borrower paid 50₪ on 2027-01-03 at 09:00, and only the owner confirmed the pickup, at 09:30. The rental length is 7 days.

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T45 | AC32 | The borrower does not answer. Now it is 2027-01-05 at 09:30 | Review with the reason Pickup not confirmed. Both see M7. The 50₪ are still held | In review: Pickup not confirmed. Both saw M7. The 50₪ held | Pass |
| T46 | AC32 | The borrower says that they did not get the book on 2027-01-03 at 20:00 | Review with the reason Pickup not confirmed. Both see M7. The 50₪ are still held | In review: Pickup not confirmed. Both saw M7. The 50₪ held | Pass |
| T47 | AC33 | After T45, the borrower confirms the pickup on 2027-01-06 at 10:00 | The review is closed. The rental starts on 2027-01-06 at 10:00. The end date is 2027-01-13. Both see M23. The 40₪ deposit is still held | Started 2027-01-06 at 10:00. End date 2027-01-13. Both saw M23. Deposit held | Pass |
| T48 | AC34 | After T46, the admin asks both sides on 2027-01-04 at 10:00. The owner answers "On 2027-01-03 at 11:00 the borrower wrote to me: thank you for the book". The borrower does not answer. On 2027-01-06 at 10:00 the admin decides that the pickup happened, with the reason "The borrower's message shows it" | The review is closed. The rental starts on 2027-01-06 at 10:00. The end date is 2027-01-13. Both see M23. The 40₪ deposit is still held | Started 2027-01-06 at 10:00. End date 2027-01-13. Both saw M23. Deposit held | Pass |
| T49 | AC35 | After T45, the admin asks both sides on 2027-01-05 at 10:00. Nobody answers. On 2027-01-07 at 10:00 the admin closes the review with the reason "No evidence of the pickup" | The rental is cancelled. Borrower gets 50₪ back. Owner gets 0₪. Both see M21 | Cancelled. 50₪ back to the borrower, 0₪ to the owner. Both saw M21 | Pass |
| T50 | AC13 | After T46, the admin asks both sides on 2027-01-04 at 10:00. Nobody answers. The admin tries to close the review at 11:00 | The review stays open. Admin sees M13. The 50₪ are still held | Refused with M13 for both decisions, yes and no. The 50₪ held | Pass |
| T51 | AC9 | After T47, the borrower sends the return report on 2027-01-12 at 10:00. The owner sends the complaint "10 pages are torn" (Damage) at 15:00 | A new review with the reason Complaint. Both see M7. The 40₪ deposit is still held | New review: Complaint. Both saw M7. Deposit held | Pass |

## The admin's list

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T52 | AC36 | After T14, the admin opens the list | One review: the reason Complaint, "10 pages are torn" with the type Damage, no answers yet, and the deposit is held | One review with the reason, the complaint, the type, no answers yet and the deposit held | Pass |
| T57 | AC39 | The borrower sends the return report on 2027-01-09 at 10:00 with return.jpg. The owner sends the complaint "10 pages are torn" (Damage) with torn.jpg at 15:00. The admin opens the review | The admin sees return.jpg and torn.jpg | The admin saw both photos | Pass |

## A complaint before the rental starts

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T58 (nasty input) | AC9 | Only the owner confirmed the pickup, on 2027-01-03 at 09:30. The owner sends the complaint "10 pages are torn" (Damage) at 09:40 | No Complaint review starts. Still waiting for the borrower to confirm the pickup | No review. Still waiting for the borrower | Pass |

## Photos in a review

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T59 | AC37 | After T14, the borrower answers "The pages were already torn" with old1.jpg and old2.png (1 MB each) | Accepted. The owner, the borrower and the admin see the two photos | Accepted. All three opened both photos | Pass |
| T60 (nasty input) | AC38 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "10 pages are torn" (Damage) with notes.pdf at 15:00 | Refused with M24. No review starts and nothing is saved | Refused with M24. No review. Nothing saved | Pass |
| T61 (nasty input) | AC38 | After T14, the borrower answers with four small JPG photos | Refused with M24. No answer and no photo is saved | Refused with M24. No answer and no photo saved | Pass |
| T62 | AC40 | After T57, four people open the link of return.jpg: the owner, the borrower, the admin and another borrower | It opens for the owner, the borrower and the admin. It does not open for the other borrower | Opened for the owner, the borrower and the admin. Not for the other borrower | Pass |

## The owner's time to complain

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T72 | AC44 | After T16, the owner sends the complaint "10 pages are torn" (Damage) on 2027-01-13 at 09:00 (47 hours after the request) | The reason becomes Complaint. The 40₪ deposit is still held | Reason changed to Complaint. Deposit held | Pass |
| T73 | AC45 | After T16, the owner sends the complaint "10 pages are torn" (Damage) on 2027-01-13 at 10:00 (48 hours after the request) | Refused with M28. The reason is still Not confirmed. The 40₪ deposit is still held | Refused with M28. Still Not confirmed. Deposit held | Pass |
| T74 | AC45 | After T17, no return report. Day 14 ended on 2027-01-24, but the admin has not closed the review yet. The owner sends the complaint "The book was not returned" (Book not returned) on 2027-01-25 at 09:00 | Refused with M28. The review is still open with the reason Not reported. The 40₪ deposit is still held | Refused with M28. Still Not reported. Deposit held | Pass |
| T75 | AC45 | After T17, the borrower sends the return report on 2027-01-23 at 10:00. The owner sends the complaint "I did not receive the book" (Book not returned) on 2027-01-25 at 10:00 (48 hours after the request) | Refused with M28. The 40₪ deposit is still held | Refused with M28. Deposit held | Pass |
| T76 | AC19 | No return report. The owner sends the complaint "10 pages are torn" (Damage) on 2027-01-08 | Refused with M12. No review starts | Refused with M12. No review | Pass |
| T80 | AC44 | After T17, the rental is in a Not reported review. The borrower sends a late return report on 2027-01-23 at 10:00. The admin tries to close the review on 2027-01-25 at 08:00, after day 14. The owner sends the complaint "I did not receive the book" (Book not returned) at 09:00 | 2027-01-23 at 10:00: owner sees M10, and the owner's new time ends on 2027-01-25 at 10:00. 08:00: the review stays open. 09:00: the complaint is accepted and the reason becomes Complaint. The 40₪ deposit is still held | M10 shown, time ends 2027-01-25 at 10:00. 08:00: still in review. 09:00: Complaint. Deposit held | Pass |

## Other cases

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T77 | AC32 | The borrower paid on 2027-01-03 at 09:00. The owner confirmed the pickup at 09:30. The borrower writes "The cover is torn" on 2027-01-04 at 10:00. The owner corrects the description on 2027-01-05 at 09:00. The borrower does not confirm. Now it is 09:30 | Review with the reason Pickup not confirmed. Both see M7. The 50₪ are still held | In review: Pickup not confirmed. Both saw M7. The 50₪ held | Pass |
| T78 (nasty input) | AC46 | After T14, the borrower responds. The admin accepts the complaint, writes a reason and tries three amounts: 15.5, 0, -5 | Each one is refused with M2. The review stays open. The 40₪ deposit is still held | All three refused with M2. Still in review. Deposit held | Pass |
| T79 | AC15 | Both sides confirm the pickup on 2027-01-23, so the end date is 2027-01-30. The borrower sends the return report on 2027-01-30 at 10:00. The owner sends the complaint "The cover corner is slightly bent" (Damage) at 15:00. The borrower responds. The admin rejects it with the reason "Normal wear" on 2027-02-03 | Borrower gets 40₪. Counted as a Successful rental in February 2027, not January | Borrower got 40₪. Successful, closed in February 2027 | Pass |
| T87 | AC49 | After T15, the admin asks both sides and both respond. The admin accepts the complaint, writes a reason and tries these amounts for the owner: empty, -5, 15.5, 41. Then three separate cases: 0, 15, 40 | Empty, -5 and 15.5: refused with M29. 41: refused with M8. The review stays open and the 40₪ deposit is still held. 0: borrower gets 40₪. 15: owner gets 15₪, borrower 25₪. 40: owner gets 40₪. Both see M9 | Empty, -5 and 15.5 refused with M29, 41 with M8. Deposit held. 0: borrower got 40₪. 15: owner got 15₪, borrower 25₪. 40: owner got 40₪. Both saw M9 | Pass |

## The sides do not agree on the description

In these tests, the borrower paid on 2027-01-03 at 09:00. The owner confirmed the pickup at 09:30 with "good, no marks". At 10:00 the borrower wrote "The cover is torn". Nobody did anything else, so a Pickup not confirmed review started on 2027-01-05 at 09:30. The admin asked both sides at 10:00.

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T82 | AC47 | The borrower answers with a message from 2027-01-03 where the owner wrote "Sorry, I forgot about the torn cover". The owner does not answer. On 2027-01-07 at 10:00, when the 48 hours are over, the admin decides that the pickup happened and adopts "The cover is torn", with a reason for each decision | The rental starts on 2027-01-07 at 10:00. The end date is 2027-01-14. Both see M23 and "The cover is torn". "good, no marks" stays saved. The 40₪ deposit is still held | Started 2027-01-07 at 10:00. End date 2027-01-14. M23 and the borrower's description shown. Both texts saved. Deposit held | Pass |
| T83 (nasty input) | AC47 | Same as T82, but the admin writes a reason only for the pickup and only spaces for the description | The review stays open. Admin sees M13. The rental did not start | Refused with M13. Still in review. Not started | Pass |
| T84 | AC48 | The borrower answers "I have the book, but the cover is torn". The owner answers "It was not torn". There is no other evidence. On 2027-01-07 at 10:00 the admin decides that the pickup happened and that neither description is proven, with a reason for each decision | The rental starts on 2027-01-07 at 10:00. Everyone sees "good, no marks" and "The cover is torn" together, and the cover is Not proven. Both texts stay saved | Started 2027-01-07 at 10:00. Both texts and Not proven shown to everyone. Both saved | Pass |
| T85 | AC48 | After T84, the borrower sends the return report on 2027-01-13 at 10:00. The owner sends the complaint "The cover is torn" (Damage) at 15:00 with only "good, no marks" as evidence. The borrower responds. The admin rejects the complaint with the reason "The cover at the pickup was not proven" | The admin sees both texts and Not proven. Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9 | The admin saw both texts and Not proven. Borrower got 40₪, owner 0₪. Both saw M9 | Pass |
| T86 | AC48 | Same as T85, but the owner adds new evidence, before.jpg: a message that the owner sent to the borrower on 2027-01-03 at 09:35, with a photo of the borrower holding the book at the pickup. The cover is whole. The admin accepts the complaint, enters 10 and writes the reason "The photo shows a whole cover at the pickup" | Owner gets 10₪. Borrower gets 30₪. Both see M9 | Owner got 10₪, borrower 30₪. Both saw M9 | Pass |
