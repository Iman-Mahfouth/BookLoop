# Tests for spec 001: Rent and return a book

Spec: specs/001-rent-and-return.md. The messages M1 to M6, M15 to M27, M30 and M31 are written there.

Data for every test, unless the input says something else:
- Book value 60₪, rental fee 10₪, deposit 40₪. The rental length is 7 days.
- The borrower paid 50₪ (simulated) on 2027-01-03 at 09:00.
- On the same day, the owner confirmed the pickup at 09:30 with the condition "good, no marks", and the borrower confirmed at 10:00.
- So the end date is 2027-01-10.

All data is invented. The results are from the run of tests/test_001.py on the new code on 2026-12-25, in Claude's workspace. Iman ran them again on the same day on their own computer, and all of them passed. The results from before the rules changed are at the end of this file.

On 2026-12-28 the rules changed (ADR-007 to ADR-009). The rows with "As expected" are new or have a new expected result. They were written before the code, and passed on the same day in Claude's workspace, after the code changed. All the other tests passed again too. Iman ran them on their own computer on the same day, and all of them passed. The photos in all the tests are now real images. The old rows are at the end of this file.

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T01 | AC1 | Book value 60, fee 10, deposit 50 | Accepted (the total is exactly 60) | Accepted. Deposit saved: 50₪ | Pass |
| T02 | AC1 | Book value 60, fee 10, deposit 51 | Refused with M1 | Refused with M1. Nothing saved | Pass |
| T03 (nasty input) | AC1 | Four tries in the deposit field: empty, 0, -40, abc | Each one is refused with M2 | All four refused with M2. Nothing saved | Pass |
| T04 | AC2 | Only the owner confirms the pickup, on 2027-01-03 at 09:30. Now it is 10:00 | The rental did not start. The owner gets 0₪ | Not started. The fee is still waiting | Pass |
| T05 | AC2 | After the payment, the borrower tries to confirm the pickup before the owner | Nothing changes. The rental did not start | Nothing changed. Not started | Pass |
| T06 (nasty input) | AC2 | The owner confirms the pickup and writes only spaces as the condition | Refused with M15. The pickup is not confirmed | Refused with M15. Pickup not confirmed | Pass |
| T07 | AC3 | No return report. Check on 2027-01-10 at 23:00, then on 2027-01-11 at 00:00 | 2027-01-10: the owner has 0₪. 2027-01-11: the owner gets 9₪ and the platform keeps 1₪. The 40₪ deposit is still held | 23:00: fee waiting. 00:00: owner got 9₪, commission 1₪. Deposit held | Pass |
| T08 | AC4 | The borrower sends the return report on 2027-01-09 at 10:00. The owner does not answer. Now it is 2027-01-10 at 09:00 | The 40₪ deposit is still held. Borrower sees M4. Owner sees M5. The owner's time ends on 2027-01-11 at 10:00 | Deposit held. M4 and M5 shown. Time ends 2027-01-11 at 10:00 | Pass |
| T09 | AC5 | The borrower sends the return report on 2027-01-09 at 10:00. The owner confirms at 15:00. No complaint | At 15:00 the borrower gets 40₪ and sees M3. Counted as a Successful rental | Borrower got 40₪ at 15:00 and saw M3. Successful | Pass |
| T10 (nasty input) | AC5 | Same as T09, then the owner presses Confirm again | The borrower gets 40₪ in total, not 80₪ | Nothing changed. 40₪ in total | Pass |
| T11 | AC6 | The borrower sends the return report on 2027-01-11 at 10:00. The owner confirms at 18:00. No complaint | Borrower gets 40₪. Owner got 9₪ on 2027-01-11 at 00:00. Not counted as a Successful rental | Borrower got 40₪. Fee of 9₪ paid 2027-01-11 at 00:00. Not successful | Pass |
| T12 | AC7 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends the complaint "10 pages are torn" (Damage) at 15:00 | The 40₪ deposit is still held. The rental is in review | Deposit held. In review | Pass |
| T13 | AC8 | Same as T09, then the owner sends the complaint "10 pages are torn" (Damage) at 16:00 | Refused with M6. The borrower keeps the 40₪ | Refused with M6. Borrower keeps 40₪ | Pass |
| T38 | AC26 | The owner confirms the pickup on 2027-01-04 at 20:00. The borrower confirms on 2027-01-06 at 10:00 | The rental starts on 2027-01-06 at 10:00. The end date is 2027-01-13. Both see M23 | Started 2027-01-06 at 10:00. End date 2027-01-13. Both saw M23 | Pass |
| T39 (nasty input) | AC27 | Four tries in the days field: empty, 0, 2.5, abc | Each one is refused with M16 | All four refused with M16 | Pass |
| T40 | AC28 | The owner does not confirm the pickup. Check on 2027-01-05 at 08:00, then at 09:00 | 08:00: still waiting for the owner. 09:00: cancelled. Borrower gets 50₪ back. Owner gets 0₪. Both see M21 | 08:00: waiting. 09:00: cancelled, 50₪ back to the borrower, 0₪ to the owner. Both saw M21 | Pass |
| T41 (nasty input) | AC28 | After T40, the owner confirms the pickup | Nothing changes. The borrower has 50₪ back in total | Nothing changed | Pass |
| T42 | AC29 | The borrower pays on 2027-01-03 at 09:00 | Owner sees M17. Borrower sees M18. The owner's time ends on 2027-01-05 at 09:00 | M17 and M18 shown. Time ends 2027-01-05 at 09:00 | Pass |
| T43 | AC30 | The owner confirms the pickup on 2027-01-03 at 09:30 with the condition "good, no marks" | Borrower sees M19 and "good, no marks". Owner sees M20. The borrower's time ends on 2027-01-05 at 09:30. The 50₪ are still held | M19, the description and M20 shown. Time ends 2027-01-05 at 09:30. Money held | Pass |
| T44 (nasty input) | AC31 | The borrower sends the return report on 2027-01-09 at 10:00. The owner sends a complaint of the type Damage with only spaces at 15:00 | Refused with M22. No review starts. The 40₪ deposit is still held | Refused with M22. No review. Deposit held | Pass |
| T53 | AC37 | The owner confirms the pickup with the condition "good, no marks" and two photos: front.jpg (2 MB) and back.png (1 MB) | Accepted. Both sides see the two photos | Accepted. Both saw the two photos | Pass |
| T54 | AC37 | The borrower sends the return report on 2027-01-09 at 10:00 with no photo | Accepted. Borrower sees M4 | Accepted. M4 shown | Pass |
| T55 | AC37 | The borrower sends the return report on 2027-01-09 at 10:00 with return.jpg (1 MB) | Accepted. Both sides see the photo | Accepted. Both saw the photo | Pass |
| T56 (nasty input) | AC38 | The owner confirms the pickup. Four tries: notes.pdf, a text file renamed to photo.jpg, a JPG of 6 MB, four small JPG photos | Each one is refused with M24. The pickup is not confirmed and no photo is saved | All four refused with M24. Nothing saved | Pass |
| T63 | AC40 | After T53, four people open the link of front.jpg: the owner, the borrower, the admin and another borrower. The rental has no review | It opens for the owner and the borrower. It does not open for the admin or the other borrower | Opened for the owner and the borrower only | Pass |
| T64 (nasty input) | AC1 | Three tries in the fee field: 10.5, 0.5, 9.99 | Each one is refused with M2. Nothing is saved | All three refused with M2. Nothing saved | Pass |
| T65 | AC41 | Rental fee 15₪. No return report. Now it is 2027-01-11 at 00:00 | The commission is 1₪. The owner gets 14₪ | Commission 1₪. Owner got 14₪ | Pass |
| T66 | AC41 | Rental fee 5₪. No return report. Now it is 2027-01-11 at 00:00 | The commission is 0₪. The owner gets 5₪ | Commission 0₪. Owner got 5₪ | Pass |
| T67 | AC42 | The owner confirms the pickup on 2027-01-03 at 09:30 with "good, no marks". At 10:00 the borrower says that they did not take the book and writes "The cover is torn" | The rental did not start. Owner sees M25 and "The cover is torn". The borrower's time still ends on 2027-01-05 at 09:30 | As expected | Pass |
| T68 | AC42 | After T67, the owner changes the description to "good, the cover is torn" at 12:00. The borrower confirms at 13:00 | 12:00: borrower sees the new description and M26, and the rental did not start. 13:00: the rental starts. The end date is 2027-01-10 | 12:00: new description and M26 shown, not started. 13:00: started. End date 2027-01-10 | Pass |
| T69 (nasty input) | AC42 | The owner confirms the pickup. The borrower says that they did not take the book and sends a note with only spaces | Refused with M22. The owner sees no note. The rental did not start | As expected | Pass |
| T70 (nasty input) | AC43 | The borrower sends the return report on 2027-01-09 at 10:00. The owner writes "10 pages are torn" at 15:00 and does not choose a type | Refused with M27. No review starts. The 40₪ deposit is still held | Refused with M27. No review. Deposit held | Pass |
| T71 (nasty input) | AC43 | On 2027-01-05 the borrower sends the complaint "The book was not returned" with the type Book not returned | Refused with M27. No review starts | Refused with M27. No review | Pass |
| T81 | AC42 | After T67, the owner does not correct the description and the borrower does not confirm. Now it is 2027-01-05 at 09:30 | The rental did not start. Review with the reason Pickup not confirmed. The 50₪ are still held | Not started. In review: Pickup not confirmed. 50₪ held | Pass |

## The new rules of 2026-12-28

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T88 | AC50 | The owner confirms the pickup on 2027-01-03 at 09:30. At 10:00 the borrower says that they have the book and writes "The cover is torn" | The rental starts on 2027-01-03 at 10:00. The end date is 2027-01-10. Review with the reason Description. Both see M30. The 40₪ deposit is still held | As expected | Pass |
| T89 (nasty input) | AC50 | Same as T88, but the note has only spaces | Refused with M22. The rental did not start, no review starts and no note is saved | As expected | Pass |
| T90 | AC51 | No return report. Check on 2027-01-10 at 23:00, on 2027-01-11 at 00:00 and on 2027-01-13 at 00:00 | 2027-01-10: not late. 2027-01-11: both see "Late". 2027-01-13: a review is open and both still see "Late" | As expected | Pass |
| T91 | AC51 | The borrower sends the return report on 2027-01-12 at 10:00. The owner confirms at 12:00 | 10:00: no "Late", and the page says "Return reported on 2027-01-12, 2 days late." 12:00: closed, no "Late", and the date of the report is still there | As expected | Pass |
| T92 (nasty input) | AC38 | Four tries in the return report: a fake JPG of 5 bytes, a real JPG cut in the middle, a PNG with only its first bytes, a real PNG that is cut | Each one is refused with M24. The return is not reported and no photo is saved | As expected | Pass |
| T93 (nasty input) | AC38 | A real PNG of 8000 x 7000 pixels (56 million) in a small file | Refused with M24. Nothing is saved | As expected | Pass |
| T94 (nasty input) | AC38 | Two photos together: a real JPG and a fake JPG | Refused with M24. The real photo is not saved either | As expected | Pass |

## Old results, replaced

These are from the run of tests/test_001.py on 2026-12-25, before R1 changed to whole shekels. They are kept as history only. They do not show that the new rules work. T04 to T13 passed in that run too, but their details were not kept.

| ID | AC | Exact input | Expected result then | Actual then | Result then |
|---|---|---|---|---|---|
| T01 | AC1 | Book value 60, fee 10, deposit 50 | Accepted (the total is exactly 60) | Accepted. Deposit saved: 50₪ | Pass (old rules) |
| T02 | AC1 | Book value 60, fee 10, deposit 51 | Refused with M1 | Refused with M1. Nothing saved | Pass (old rules) |
| T03 (nasty input) | AC1 | Four tries in the deposit field: empty, 0, -40, abc | Each one is refused with M2 | All four refused with M2. Nothing saved | Pass (old rules) |

These are from the run on 2026-12-25, before the rules of 2026-12-28. They are history only.

| ID | AC | Exact input | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| T67 | AC42 | The owner confirms the pickup on 2027-01-03 at 09:30 with "good, no marks". At 10:00 the borrower writes "The cover is torn" | The rental did not start. Owner sees M25 and "The cover is torn". The borrower's time still ends on 2027-01-05 at 09:30 | Not started. M25 and the note shown. Time still ends 2027-01-05 at 09:30 | Pass |
| T69 (nasty input) | AC42 | The owner confirms the pickup. The borrower sends a note about the description with only spaces | Refused with M22. The owner sees no note. The rental did not start | Refused with M22. No note saved. Not started | Pass |
