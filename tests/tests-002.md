# Tests for spec 002: Complaints and review

Spec: specs/002-complaints-and-review.md. The messages M7 to M14, M28, M29 and M32 to M39 are written there. The other messages are in spec 001. The test IDs continue from tests/tests-001.md.

Data for every test, unless the input says something else:
- Book value 60₪, rental fee 10₪, deposit 40₪.
- Both sides confirmed the pickup and the condition "good, no marks" on 2027-01-03 at 10:00.
- The end date is 2027-01-10. So day 2 after the end date is 2027-01-12, and day 14 is 2027-01-24 (R8).

All data is invented. The results are from the run of tests/test_002.py on 2026-12-25, in Claude's workspace. Iman ran them again on the same day on their own computer, and all of them passed. T87 changed after that, and Iman ran all the tests again: all passed.

On 2026-12-28 the rules changed (ADR-007 to ADR-009). The rows with "As expected" are new or have a new expected result. They were written before the code, and passed on the same day in Claude's workspace, after the code changed. All the other tests passed again too. Iman ran them on their own computer on the same day, before T130 and T131 were added, and all of them passed. On 2026-12-29 Iman ran all the tests with T130 and T131, and all of them passed. T132 to T135 came after that, for Iman's condition on R24. They failed on the code before it, and all the tests passed after it, in Claude's workspace and on Iman's computer. T136 came last, for a missing button on the admin page. It failed before the fix, and after it all 172 test runs passed in Claude's workspace. The old rows are at the end of this file.

"With the mark" means that the owner marked "I received the book" in the complaint. "Responds" means that the admin asked first.

## Starting a review

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T14 | AC9 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "10 pages are torn" (Damage) with the mark at 15:00 | Review with the reason Complaint. Both see M7. Only the owner and the admin see the reason. The 40₪ deposit is still held | As expected | Pass |
| T15 | AC9 | The borrower sends the return report on 2027-01-09 at 10:00. The borrower sends the complaint "The owner has the book but does not confirm" (Other) on 2027-01-10 at 10:00 | Review with the reason Complaint. Both see M7. Only the borrower and the admin see the reason. The 40₪ deposit is still held | As expected | Pass |
| T16 | AC10 | The borrower sends the return report on 2027-01-09 at 10:00. The owner does not answer. Now it is 2027-01-11 at 10:00 | Review with the reason Not confirmed. Both see M7. Owner sees M10. The 40₪ deposit is still held | In review: Not confirmed. Both saw M7, the owner saw M10. Deposit held | Pass |
| T17 | AC11 | No return report. Check on 2027-01-12, then on 2027-01-13 | 2027-01-12: no review yet. 2027-01-13: review with the reason Not reported. Both see M7. Borrower sees M11. Owner sees M14. The 40₪ deposit is still held | 2027-01-12: no review. 2027-01-13: Not reported. M7, M11 and M14 shown. Deposit held | Pass |
| T18 | AC12 | After T17, the owner sends the complaint "The book was not returned" (Book not returned) on 2027-01-14 at 10:00 | One review with two reasons: Complaint and Not reported. The 40₪ deposit is still held | As expected | Pass |

## The admin's decision

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T19 | AC13 | After T18, the admin accepts the complaint at 10:05 and writes a reason. The borrower had no chance to respond | The review stays open. Admin sees M13. The 40₪ deposit is still held | Refused with M13. Still in review. Deposit held | Pass |
| T20 (nasty input) | AC13 | After T18, the borrower responds. The admin accepts the complaint and writes only spaces as the reason | The complaint stays open. Admin sees M13. The 40₪ deposit is still held | As expected | Pass |
| T21 | AC14, AC77 | After T18, the admin asks the borrower on 2027-01-14 at 12:00. The borrower does not respond. On 2027-01-16 at 12:00 the admin accepts the complaint with the reason "In a message on 2027-01-12, the borrower wrote that the book is still with them", first with the settlement and then without it. The borrower never sends a report. The admin settles on 2027-01-24 at 23:00, then on 2027-01-25 at 00:00 | 2027-01-16: with the settlement it is refused with M36. Without it, the result is saved and no money moves. 2027-01-24: refused. 2027-01-25: closed. Owner gets 40₪. Borrower gets 0₪. Both see M9 | As expected | Pass |
| T22 | AC15 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "The cover corner is slightly bent" (Damage) with the mark at 15:00. The borrower responds. The admin rejects the complaint with the reason "Normal wear" | Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9. Counted as a Successful rental | As expected | Pass |
| T23 | AC16 | After T14, the borrower responds. The admin accepts the complaint, enters 15 and writes a reason | Owner gets 15₪. Borrower gets 25₪. Both see M9. Not counted as a Successful rental | Owner got 15₪, borrower 25₪. Both saw M9. Not successful | Pass |
| T24 | AC16 | After T14, the borrower responds. The admin decides that the book is unusable, enters 40 and writes a reason | Owner gets 40₪. Borrower gets 0₪. Both see M9 | Owner got 40₪, borrower 0₪. Both saw M9 | Pass |
| T25 (nasty input) | AC16 | After T14, the borrower responds. The admin accepts the complaint, enters 41 and writes a reason | Refused with M8. The review stays open. The 40₪ deposit is still held | Refused with M8. Still in review. Deposit held | Pass |
| T26 | AC17 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "I did not receive the book" (Book not returned) at 15:00. Both sides respond. The admin accepts the complaint, writes a reason and settles | Owner gets 40₪. Borrower gets 0₪. Both see M9 | As expected | Pass |
| T27 | AC18 | Same as T26, but the borrower answers with handover.jpg, a photo of the owner with the book. The admin rejects the complaint and settles, first without deciding if the book came back, then with the decision that it came back and a reason | First: refused with M37. Then: borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9. Counted as a Successful rental | As expected | Pass |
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
| T36 | AC63, AC65 | After T17, the borrower sends no return report. The owner confirms that they received the book on 2027-01-15 at 10:00. Now it is 2027-01-25 at 00:00 | 2027-01-15: the review is closed. The 40₪ deposit is still held. 2027-01-25: the borrower gets 40₪ automatically. Not counted as a Successful rental | As expected | Pass |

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
| T52 | AC36 | After T14, the admin asks the borrower "Were the pages torn?" on 2027-01-09 at 16:00 and opens the list | The list has one review: the book, the reason Complaint, waiting for the borrower until 2027-01-11 at 16:00, and the deposit is held. The texts are not in the list. Under it, the admin sees "10 pages are torn", the type Damage and the question | As expected | Pass |
| T57 | AC39 | The borrower sends the return report on 2027-01-09 at 10:00 with return.jpg. The owner sends the complaint "10 pages are torn" (Damage) with torn.jpg at 15:00. The admin opens the review | The admin sees return.jpg and torn.jpg | The admin saw both photos | Pass |

## A complaint before the rental starts

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T58 (nasty input) | AC9 | Only the owner confirmed the pickup, on 2027-01-03 at 09:30. The owner sends the complaint "10 pages are torn" (Damage) at 09:40 | No Complaint review starts. Still waiting for the borrower to confirm the pickup | No review. Still waiting for the borrower | Pass |

## Photos in a review

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T59 | AC37, AC69 | After T14, the borrower responds "The pages were already torn" with old1.jpg and old2.png (1 MB each) | Accepted. The borrower and the admin can open the two photos. The owner cannot | As expected | Pass |
| T60 (nasty input) | AC38 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "10 pages are torn" (Damage) with notes.pdf at 15:00 | Refused with M24. No review starts and nothing is saved | Refused with M24. No review. Nothing saved | Pass |
| T61 (nasty input) | AC38 | After T14, the borrower answers with four small JPG photos | Refused with M24. No answer and no photo is saved | Refused with M24. No answer and no photo saved | Pass |
| T62 | AC40 | After T57, four people open the link of return.jpg: the owner, the borrower, the admin and another borrower | It opens for the owner, the borrower and the admin. It does not open for the other borrower | Opened for the owner, the borrower and the admin. Not for the other borrower | Pass |

## The owner's time to complain

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T72 | AC44 | After T16, the owner sends the complaint "10 pages are torn" (Damage) on 2027-01-13 at 09:00 (47 hours after the request) | The complaint joins the review, and the reason is Complaint. The 40₪ deposit is still held | As expected | Pass |
| T73 | AC45 | After T16, the owner sends the complaint "10 pages are torn" (Damage) on 2027-01-13 at 10:00 (48 hours after the request) | Refused with M28. The reason is still Not confirmed. The 40₪ deposit is still held | Refused with M28. Still Not confirmed. Deposit held | Pass |
| T74 | AC45 | After T17, no return report. Day 14 ended on 2027-01-24, but the admin has not closed the review yet. The owner sends the complaint "The book was not returned" (Book not returned) on 2027-01-25 at 09:00 | Refused with M28. The review is still open with the reason Not reported. The 40₪ deposit is still held | Refused with M28. Still Not reported. Deposit held | Pass |
| T75 | AC45 | After T17, the borrower sends the return report on 2027-01-23 at 10:00. The owner sends the complaint "I did not receive the book" (Book not returned) on 2027-01-25 at 10:00 (48 hours after the request) | Refused with M28. The 40₪ deposit is still held | Refused with M28. Deposit held | Pass |
| T76 | AC19 | No return report. The owner sends the complaint "10 pages are torn" (Damage) on 2027-01-08 | Refused with M12. No review starts | Refused with M12. No review | Pass |
| T80 | AC44 | After T17, the rental is in a Not reported review. The borrower sends a late return report on 2027-01-23 at 10:00. The admin tries to close the review on 2027-01-25 at 08:00, after day 14. The owner sends the complaint "I did not receive the book" (Book not returned) at 09:00 | 2027-01-23 at 10:00: owner sees M10, and the owner's new time ends on 2027-01-25 at 10:00. 08:00: the review stays open. 09:00: the complaint joins the review, and the reason is Complaint. The 40₪ deposit is still held | As expected | Pass |

## Other cases

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T77 | AC32 | The borrower paid on 2027-01-03 at 09:00. The owner confirmed the pickup at 09:30. The borrower writes "The cover is torn" on 2027-01-04 at 10:00. The owner corrects the description on 2027-01-05 at 09:00. The borrower does not confirm. Now it is 09:30 | Review with the reason Pickup not confirmed. Both see M7. The 50₪ are still held | In review: Pickup not confirmed. Both saw M7. The 50₪ held | Pass |
| T78 (nasty input) | AC46 | After T14, the borrower responds. The admin accepts the complaint, writes a reason and tries three amounts: 15.5, 0, -5 | Each one is refused with M2. The review stays open. The 40₪ deposit is still held | All three refused with M2. Still in review. Deposit held | Pass |
| T79 | AC15 | Both sides confirm the pickup on 2027-01-23, so the end date is 2027-01-30. The borrower sends the return report on 2027-01-30 at 10:00. The owner sends the complaint "The cover corner is slightly bent" (Damage) with the mark at 15:00. The borrower responds. The admin rejects it with the reason "Normal wear" on 2027-02-03 | Borrower gets 40₪. Counted as a Successful rental in February 2027, not January | As expected | Pass |
| T87 | AC49 | After T15, the owner confirms the return at 10:30. The admin asks both sides and both respond. The admin accepts the complaint, writes a reason and tries these amounts for the owner: empty, -5, 15.5, 41. Then three separate cases: 0, 15, 40 | Empty, -5 and 15.5: refused with M29. 41: refused with M8. The review stays open and the 40₪ deposit is still held. 0: borrower gets 40₪. 15: owner gets 15₪, borrower 25₪. 40: owner gets 40₪. Both see M9 | As expected | Pass |

## The sides do not agree on the description

In these tests, the borrower paid on 2027-01-03 at 09:00. The owner confirmed the pickup at 09:30 with "good, no marks". At 10:00 the borrower said that they did not take the book and wrote "The cover is torn". Nobody did anything else, so a Pickup not confirmed review started on 2027-01-05 at 09:30. The admin asked both sides at 10:00.

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T82 | AC47 | The borrower answers with a message from 2027-01-03 where the owner wrote "Sorry, I forgot about the torn cover". The owner does not answer. On 2027-01-07 at 10:00, when the 48 hours are over, the admin decides that the pickup happened and adopts "The cover is torn", with a reason for each decision | The rental starts on 2027-01-07 at 10:00. The end date is 2027-01-14. Both see M23 and "The cover is torn". "good, no marks" stays saved. The 40₪ deposit is still held | Started 2027-01-07 at 10:00. End date 2027-01-14. M23 and the borrower's description shown. Both texts saved. Deposit held | Pass |
| T83 (nasty input) | AC47 | Same as T82, but the admin writes a reason only for the pickup and only spaces for the description | The review stays open. Admin sees M13. The rental did not start | Refused with M13. Still in review. Not started | Pass |
| T84 | AC48 | The borrower answers "I have the book, but the cover is torn". The owner answers "It was not torn". There is no other evidence. On 2027-01-07 at 10:00 the admin decides that the pickup happened and that neither description is proven, with a reason for each decision | The rental starts on 2027-01-07 at 10:00. Everyone sees "good, no marks" and "The cover is torn" together, and the cover is Not proven. Both texts stay saved | Started 2027-01-07 at 10:00. Both texts and Not proven shown to everyone. Both saved | Pass |
| T85 | AC48 | After T84, the borrower sends the return report on 2027-01-13 at 10:00. The owner sends the complaint "The cover is torn" (Damage) with the mark at 15:00 with only "good, no marks" as evidence. The borrower responds. The admin rejects the complaint with the reason "The cover at the pickup was not proven" | The admin sees both texts and Not proven. Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9 | As expected | Pass |
| T86 | AC48 | Same as T85, but the owner adds new evidence, before.jpg: a message that the owner sent to the borrower on 2027-01-03 at 09:35, with a photo of the borrower holding the book at the pickup. The cover is whole. The admin accepts the complaint, enters 10 and writes the reason "The photo shows a whole cover at the pickup" | Owner gets 10₪. Borrower gets 30₪. Both see M9 | Owner got 10₪, borrower 30₪. Both saw M9 | Pass |

## The new rules of 2026-12-28

### A complaint while the rental goes on

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T95 | AC52 | The borrower sends the complaint "Some pages are missing" (Other) on 2027-01-05 at 10:00. No return report. Now it is 2027-01-13 at 00:00 | One review with the reasons Complaint and Not reported. Borrower sees M11. Owner sees M14. The end date is still 2027-01-10. The 40₪ deposit is still held | As expected | Pass |
| T96 | AC53 | After the complaint in T95, the admin rejects it on 2027-01-05 at 12:00 with a reason, and the rental goes on | The review is closed. Both see M32. The book is still with the borrower and the end date is 2027-01-10. The 40₪ deposit is still held | As expected | Pass |
| T97 | AC54 | After the complaint in T95, the owner responds. On the same day the admin accepts it with 0 for the owner and tries to settle | Refused with M36. The review stays open. The 40₪ deposit is still held | As expected | Pass |
| T98 | AC55 | After T96, the owner sends the complaint "The book was not returned" (Book not returned) on 2027-01-14 at 10:00. The admin tries to decide again about the old complaint | A second review starts. The old complaint and the first review do not change. No money moves | As expected | Pass |
| T99 | AC54, AC76 | After T17, the owner sends the complaint "10 pages are torn" (Damage) without the mark on 2027-01-14 at 10:00. The borrower responds. The admin accepts it with 15 and the rental goes on. The borrower sends the return report on 2027-01-15 at 10:00 and the owner confirms at 12:00. On 2027-01-26 the admin settles, first with only spaces as the reason, then with a reason | No money moves until the admin settles, and the rental is in the admin's list. Spaces: refused with M13. Then: owner gets 15₪, borrower 25₪ | As expected | Pass |
| T100 (nasty input) | AC16 | After the saved 15₪ in T99, before the report, the owner sends a second Damage complaint. The borrower responds. The admin tries 26, then 25 | 26: refused with M8 (15 + 26 is more than 40). 25: saved. No money moves | As expected | Pass |
| T101 | AC56 | The borrower sends a complaint on 2027-01-05 and the return report on 2027-01-09 at 10:00. The owner sends a Damage complaint with the mark at 15:00. The borrower responds. The admin accepts only the owner's complaint with 15, first with the settlement and then without it | With it: refused with M36. Without it: saved. The borrower's complaint is still open. The 40₪ deposit is still held | As expected | Pass |
| T102 | AC57 | After T14, the borrower responds. The admin asks the borrower again on 2027-01-09 at 18:00. No answer. The admin accepts the complaint with 15 on 2027-01-11 at 17:00, then at 18:00 | 17:00: refused with M13. 18:00: owner gets 15₪, borrower 25₪ | As expected | Pass |
| T103 (nasty input) | AC58 | After T14, the admin sends a question with only spaces | Refused with M35. Nobody was asked | As expected | Pass |
| T104 | AC59 | After the complaint in T26, the admin asks both sides on 2027-01-09 at 16:00. Only the borrower answers. The admin accepts the complaint and settles on 2027-01-10 at 16:00 | Refused with M13. The 40₪ deposit is still held | As expected | Pass |
| T105 | AC60 | After T17, the owner sends a Damage complaint, and the admin rejects it with the reason "Only normal wear". Two separate cases: the owner, or the borrower, sends a complaint of the type Other. Both sides respond. The admin accepts it with 10: with only spaces as the reason, with a reason but no answer about the same harm, with a reason and "the same harm", then with a reason and "another harm" | The admin sees the rejected Damage complaint and "Only normal wear" in the decision form. Spaces: refused with M13. No answer and "the same harm": refused with M38, even with a reason, and nothing is saved. "Another harm": 10₪ is saved. The 40₪ deposit is still held | As expected | Pass |
| T132 | AC57 | Two separate cases: on 2027-01-14 at 10:00 the owner, or the borrower, sends a complaint. The admin asks the other side at 11:00. No answer. The admin rejects the complaint on 2027-01-16 at 10:59, then at 11:00 | 10:59: refused with M13, and the page shows no decision form. 11:00: the complaint is rejected. The 40₪ deposit is still held | As expected | Pass |
| T133 | AC57 | After T46, both sides respond. Two separate cases: the admin asks the owner again and decides that the pickup happened, or asks the borrower again and decides that it did not. The admin tries before the answer and after it | Before: refused with M13, and the 50₪ are still held. After: the rental starts, or it is cancelled | As expected | Pass |
| T134 | AC57 | The borrower has the book but does not agree with the description. Both sides respond. The admin asks the owner, or the borrower, again and adopts the text of this same side, before the answer and after it | Before: refused with M13, and the review stays open. After: the description is adopted. The 40₪ deposit is still held | As expected | Pass |
| T135 | AC57 | The borrower has two open complaints in one review. The admin asks the owner one question and rejects a complaint before the answer. After the answer, the admin rejects both | Before: refused with M13, and both complaints stay open. After: both are rejected. The 40₪ deposit is still held | As expected | Pass |
| T136 | AC56 | After a return report on 2027-01-09, the owner sends a Damage complaint without the mark at 15:00, and the borrower sends a complaint at 16:00. Both sides respond. The admin opens the page, solves the borrower's complaint, and opens the page again | First: the page shows "Solve the complaint, the rental goes on" for each complaint, and no settlement button. The 40₪ deposit is still held after the first one. Then: the page shows only "Solve and settle the deposit" | As expected | Pass |

### The book can come back after an accepted complaint

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T106 | AC78 | After the accepted complaint in T21, the borrower sends the return report on 2027-01-23 at 10:00. The owner confirms on 2027-01-24 at 10:00 | Owner sees M10 after the report. Then the borrower gets 40₪. Both see M9 | As expected | Pass |
| T107 | AC78 | Same as T106, but the owner does not answer and there is no new evidence after the report. The admin settles on 2027-01-25 at 09:00. At 10:00 the admin decides that the book did not come back, with the old decision as the reason, then settles without this decision | 09:00: refused with M13. 10:00: refused with M39, and the deposit is still held. Then: borrower gets 40₪ | As expected | Pass |
| T129 | AC78 | Same as T107, but after the report the admin asks the borrower, who answers "I sent the report by mistake. The book is still here". On 2027-01-25 at 10:00 the admin decides that the book did not come back, first with only spaces as the reason, then with a reason | Spaces: refused with M37. Then: owner gets 40₪ | As expected | Pass |
| T130 | AC53, AC77 | After T17, the owner sends a Book not returned complaint on 2027-01-14. Both sides respond. The admin rejects it, first with the settlement, then without it. It is the only complaint. Check again on 2027-01-24 at 23:59 | With the settlement: refused with M36. Without it: the result is saved, the review stays open for Not reported, and the 40₪ deposit is still held, also on 2027-01-24 | As expected | Pass |
| T131 | AC18, AC57, AC79 | After a return report, the owner sends a Damage complaint without the mark. Both sides respond, and the admin asks the borrower again. The admin rejects the complaint, without and with the settlement. Then the borrower answers with handover.jpg, and the admin tries both again and decides that the book came back | Before the answer: both refused with M36. After it: without the settlement it is refused with M37 and the complaint stays open. With it: borrower gets 40₪ | As expected | Pass |
| T108 | AC78, AC44 | After the accepted complaint in T21, the borrower sends the return report on 2027-01-24 at 23:59. The owner sends the complaint "I did not receive the book" (Book not returned) on 2027-01-26 at 23:00 | The new complaint is open. The old one is still accepted and does not decide. The 40₪ deposit is still held | As expected | Pass |
| T109 | AC79 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends a Damage complaint without the mark at 15:00. Both sides respond. The admin rejects it and settles without deciding if the book came back | Refused with M37. The 40₪ deposit is still held | As expected | Pass |
| T110 | AC80 | After T17, the owner sends the complaint "10 pages are torn" (Damage) without the mark on 2027-01-14 at 10:00. The borrower responds. The admin accepts it with 15 and the rental goes on. No return report. The admin settles on 2027-01-25 at 00:00 | Owner gets 40₪, not 55₪. Borrower gets 0₪ | As expected | Pass |

### The last day for the return report

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T111 | AC61 | After T17, the borrower sends the return report on 2027-01-24 at 23:59. The owner does not answer. The admin closes the review on 2027-01-26 at 23:58, then at 23:59 | The report is accepted. 23:58: refused with M13. 23:59: borrower gets 40₪ | As expected | Pass |
| T112 (nasty input) | AC61 | After T17, the borrower sends the return report on 2027-01-25 at 00:00 | Refused with M31. The review is still open with the reason Not reported. The 40₪ deposit is still held | As expected | Pass |
| T113 | AC62 | The borrower sends a complaint on 2027-01-05 and the owner responds. The borrower sends the return report on 2027-01-09 at 10:00. The admin rejects the complaint and settles on 2027-01-10 at 10:00. Then it is 2027-01-11 at 10:00 | 2027-01-10: refused with M36. 2027-01-11: the reasons are Complaint and Not confirmed. Owner sees M10, and the new time ends on 2027-01-13 at 10:00 | As expected | Pass |

### The owner confirms with no return report

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T114 | AC63 | No return report. The owner confirms that they received the book on 2027-01-08 at 10:00. Check on 2027-01-13. Then the owner sends a complaint | Borrower sees M33. Owner sees M34. The 40₪ deposit is still held. 2027-01-13: no review and no "Late". The complaint is refused with M28 | As expected | Pass |
| T115 | AC64 | After the confirmation in T114, the borrower sends the return report on 2027-01-09 at 10:00 | At 10:00 the borrower gets 40₪ and sees M3 | As expected | Pass |
| T116 | AC65 | After the confirmation in T114, no return report. Check on 2027-01-24 at 23:59, then on 2027-01-25 at 00:00 | 2027-01-24: the 40₪ are still held. 2027-01-25: the borrower gets 40₪ automatically | As expected | Pass |
| T117 | AC66 | After the confirmation in T114, the borrower sends a complaint on 2027-01-24 at 10:00. The admin rejects it on 2027-01-25 at 10:00 | 2027-01-25 at 00:00: the 40₪ are still held. 10:00: borrower gets 40₪ | As expected | Pass |
| T118 | AC66 | The borrower sends a complaint on 2027-01-05 and the return report on 2027-01-09 at 10:00. The owner confirms at 12:00. The admin rejects the complaint | 12:00: the 40₪ are still held. After the decision: borrower gets 40₪ at once | As expected | Pass |
| T119 | AC66, AC76 | After T17, the owner sends the complaint "10 pages are torn" (Damage) without the mark on 2027-01-14 at 10:00. The borrower responds. The admin accepts it with 15 and the rental goes on. The borrower sends a complaint on 2027-01-15 at 09:00 and the return report at 10:00. The owner confirms at 12:00. The admin rejects the borrower's complaint, then settles | After the complaint: no money moves automatically. After the settlement: owner gets 15₪, borrower 25₪ | As expected | Pass |
| T120 | AC67 | After T17, no return report. The borrower responds "I gave it back on 2027-01-10" with handover.jpg, and the owner responds. On 2027-01-25 at 00:00 the admin decides that the book came back, first with only spaces as the reason, then with a reason | Spaces: refused with M37. Then: borrower gets 40₪ | As expected | Pass |
| T121 | AC68 | After T17, the borrower sends a complaint on 2027-01-25 at 00:00 | Refused with M28. Nothing is saved | As expected | Pass |

### The description review

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T122 | AC70 | After T88, the admin adopts a description on 2027-01-03 at 11:00 before anybody was asked. Then both sides respond and the admin decides again, in two separate cases: the borrower's, the owner's | 11:00: refused with M13. Then: the review is closed, the rental goes on with the adopted description, and both texts stay saved. The 40₪ deposit is still held | As expected | Pass |
| T123 (nasty input) | AC71 | After T88, the admin asks both sides and chooses Not proven after only the owner answered. Then the borrower answers, and the admin writes only spaces as the reason, then a real one | The first two: refused with M13. Then: both sides see both texts and Not proven | As expected | Pass |
| T124 | AC72, AC66 | After T88, the borrower sends the return report on 2027-01-09 at 10:00 and the owner confirms at 12:00. Then both sides respond and the admin adopts the borrower's description | 12:00: the review is still open and the 40₪ are still held. After the decision: borrower gets 40₪ | As expected | Pass |

### Who sees what

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T125 | AC69 | After T57, four people open the link of torn.jpg: the owner, the admin, the borrower and another borrower. Then the admin asks the borrower and shares torn.jpg | First it opens only for the owner and the admin. After the question it opens for the borrower too. Never for the other borrower | As expected | Pass |
| T126 | AC73 | After T14, the borrower opens the rental page | Borrower sees M7 and "In review", but not the reason, the type, the text or who sent a complaint | As expected | Pass |
| T127 (nasty input) | AC74 | After T14, the borrower sends an answer before the admin asked. Then the admin asks only the borrower "Were the pages torn at the pickup?" on 2027-01-09 at 16:00, and the borrower answers | The first answer is not saved. Borrower sees the question, M10 and 2027-01-11 at 16:00. The owner does not see the question, the answer, or that somebody was asked | As expected | Pass |
| T128 | AC75 | After T14, the borrower responds. The admin accepts the complaint with 15 and the reason "The pages were fine before" | Both see M9 and the reason. The owner does not see the borrower's answer. The borrower does not see the complaint | As expected | Pass |

## Old results, replaced

These are from the run on 2026-12-25, before the rules of 2026-12-28. They are kept as history only. They do not show that the new rules work.

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T14 | AC9 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "10 pages are torn" (Damage) at 15:00 | Review with the reason Complaint. Both see M7. The 40₪ deposit is still held | In review: Complaint. Both saw M7. Deposit held | Pass |
| T15 | AC9 | The borrower sends the return report on 2027-01-09 at 10:00. The borrower sends the complaint "The owner has the book but does not confirm" (Other) on 2027-01-10 at 10:00 | Review with the reason Complaint. Both see M7. The 40₪ deposit is still held | In review: Complaint. Both saw M7. Deposit held | Pass |
| T18 | AC12 | After T17, the owner sends the complaint "The book was not returned" (Book not returned) on 2027-01-14 at 10:00 | The reason becomes Complaint. The 40₪ deposit is still held | Reason changed to Complaint. Deposit held | Pass |
| T20 (nasty input) | AC13 | After T18, the borrower responds. The admin accepts the complaint and writes only spaces as the reason | The review stays open. Admin sees M13. The 40₪ deposit is still held | Refused with M13. Still in review. Deposit held | Pass |
| T21 | AC14 | After T18, the admin asks the borrower on 2027-01-14 at 12:00. The borrower does not respond. On 2027-01-16 at 12:00 the admin accepts the complaint with the reason "In a message on 2027-01-12, the borrower wrote that the book is still with them" | The review is closed. Owner gets 40₪. Borrower gets 0₪. Both see M9 | Closed. Owner got 40₪, borrower 0₪. Both saw M9 | Pass |
| T22 | AC15 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "The cover corner is slightly bent" (Damage) at 15:00. The borrower responds. The admin rejects the complaint with the reason "Normal wear" | Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9. Counted as a Successful rental | Borrower got 40₪, owner 0₪. Both saw M9. Successful | Pass |
| T26 | AC17 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "I did not receive the book" (Book not returned) at 15:00. The borrower responds. The admin accepts the complaint and writes a reason | Owner gets 40₪. Borrower gets 0₪. Both see M9 | Owner got 40₪, borrower 0₪. Both saw M9 | Pass |
| T27 | AC18 | Same as T26, but the borrower answers with handover.jpg, a photo of the owner with the book, and the admin rejects the complaint and writes a reason | Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9. Counted as a Successful rental | Borrower got 40₪, owner 0₪. Both saw M9. Successful | Pass |
| T36 | AC20 | After T17, the borrower sends no return report. The owner confirms that they received the book on 2027-01-15 | The review is closed. Borrower gets 40₪. Both see M9. Not counted as a Successful rental | Closed. Borrower got 40₪. Both saw M9. Not successful | Pass |
| T52 | AC36 | After T14, the admin opens the list | One review: the reason Complaint, "10 pages are torn" with the type Damage, no answers yet, and the deposit is held | One review with the reason, the complaint, the type, no answers yet and the deposit held | Pass |
| T59 | AC37 | After T14, the borrower answers "The pages were already torn" with old1.jpg and old2.png (1 MB each) | Accepted. The owner, the borrower and the admin see the two photos | Accepted. All three opened both photos | Pass |
| T72 | AC44 | After T16, the owner sends the complaint "10 pages are torn" (Damage) on 2027-01-13 at 09:00 (47 hours after the request) | The reason becomes Complaint. The 40₪ deposit is still held | Reason changed to Complaint. Deposit held | Pass |
| T80 | AC44 | After T17, the rental is in a Not reported review. The borrower sends a late return report on 2027-01-23 at 10:00. The admin tries to close the review on 2027-01-25 at 08:00, after day 14. The owner sends the complaint "I did not receive the book" (Book not returned) at 09:00 | 2027-01-23 at 10:00: owner sees M10, and the owner's new time ends on 2027-01-25 at 10:00. 08:00: the review stays open. 09:00: the complaint is accepted and the reason becomes Complaint. The 40₪ deposit is still held | M10 shown, time ends 2027-01-25 at 10:00. 08:00: still in review. 09:00: Complaint. Deposit held | Pass |
| T79 | AC15 | Both sides confirm the pickup on 2027-01-23, so the end date is 2027-01-30. The borrower sends the return report on 2027-01-30 at 10:00. The owner sends the complaint "The cover corner is slightly bent" (Damage) at 15:00. The borrower responds. The admin rejects it with the reason "Normal wear" on 2027-02-03 | Borrower gets 40₪. Counted as a Successful rental in February 2027, not January | Borrower got 40₪. Successful, closed in February 2027 | Pass |
| T87 | AC49 | After T15, the admin asks both sides and both respond. The admin accepts the complaint, writes a reason and tries these amounts for the owner: empty, -5, 15.5, 41. Then three separate cases: 0, 15, 40 | Empty, -5 and 15.5: refused with M29. 41: refused with M8. The review stays open and the 40₪ deposit is still held. 0: borrower gets 40₪. 15: owner gets 15₪, borrower 25₪. 40: owner gets 40₪. Both see M9 | Empty, -5 and 15.5 refused with M29, 41 with M8. Deposit held. 0: borrower got 40₪. 15: owner got 15₪, borrower 25₪. 40: owner got 40₪. Both saw M9 | Pass |
| T85 | AC48 | After T84, the borrower sends the return report on 2027-01-13 at 10:00. The owner sends the complaint "The cover is torn" (Damage) at 15:00 with only "good, no marks" as evidence. The borrower responds. The admin rejects the complaint with the reason "The cover at the pickup was not proven" | The admin sees both texts and Not proven. Borrower gets 40₪. Owner gets 0₪ from the deposit. Both see M9 | The admin saw both texts and Not proven. Borrower got 40₪, owner 0₪. Both saw M9 | Pass |
