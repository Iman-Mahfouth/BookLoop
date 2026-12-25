# Spec 002: Complaints and review

Decisions: ADR-001, ADR-004, ADR-006
This spec starts where R7 and R17 in spec 001 stop. The IDs continue from spec 001.

## North Star
100% of deposits are settled by a confirmed return, a review or a cancelled pickup (R17 in spec 001), never by a complaint alone.

## User stories
- As an owner, I want fair compensation if my book is damaged or lost.
- As a borrower, I want a fair decision when the owner does not answer or sends a wrong complaint.
- As a platform admin, I want to check a problem before the deposit goes to anyone.

## Business rules

### The review
- R8: The deposit does not move during a review. Days are counted as full days after the end date. Every review has one reason:
  - Complaint: the borrower sent a complaint after the rental started, or the owner sent one in the times in R22. Before the start, the only possible review is Pickup not confirmed. If a complaint arrives during another review, the reason becomes Complaint.
  - Not confirmed: the owner did not answer the return report in time (R5).
  - Not reported: the borrower sent no return report within 2 days after the end date.
  - Pickup not confirmed: the owner confirmed the pickup, but the borrower did not confirm it in time or said that they did not get the book (R17 in spec 001).
- R9: The admin checks the available evidence, texts and photos (R20 in spec 001), and may ask one or both sides for more. Each side that is asked has 48 hours to respond, counted from the admin's request. Before a decision that could harm a side, that side must get a chance to respond to the claim. The admin does not have to ask for more evidence in every review. Then the admin accepts or rejects any complaint, decides who gets the deposit, and records the decision and the reason. The type Other has no fixed rule for the deposit: the admin enters how much of it the owner gets, a whole number from 0 to the deposit, and the borrower gets the rest. ADR-004 explains why silence alone is not enough.

### When there is a complaint
- R10 (type Damage): Normal wear needs no compensation. For other damage, the admin sets a fair amount from the deposit for the owner, in whole shekels and greater than 0, and the borrower gets the rest. The deposit is the maximum.
- R11 (type Book not returned): The owner can send this complaint in two cases. The owner gets the full deposit only if the admin accepts the complaint.
  - Case 1: there is no return report, and a Not reported review has started (R8).
  - Case 2: the borrower sent a return report, but the owner did not receive the book. The owner complains in time (R22).
- R22 (when the owner can complain): This is the same for every type of complaint.
  - There is a return report: in the owner's time to answer it (R5).
  - The owner did not answer it and a Not confirmed review started: in the new time that starts with the platform's request (R13). This is the last chance.
  - There is no return report: from the start of the Not reported review to the end of day 14 after the end date. If a late report arrives in this review, the time in R13 applies instead.
  - A complaint before these times is refused with M12, and after them with M28.

### When there is no complaint
- R12 (the owner confirms the return during a review): If there is no open complaint, the review closes and the borrower gets the full deposit.
- R13 (the owner does not answer the return report): When a Not confirmed review starts, or when a return report arrives during a Not reported review, the platform automatically asks the owner in the admin's name (M10), and the time in R9 starts then. If the owner does not confirm the return or send a complaint in that time, and there is no open complaint, the admin closes the review and the borrower gets the full deposit (ADR-004).
- R14 (no return report): When the review starts, the platform reminds the borrower that the deposit can go to the owner. If there is no return report and no complaint by the end of day 14 after the end date, the admin closes the review and the owner gets the full deposit (ADR-004). If the borrower sends a return report before the review closes, day 14 no longer applies and R13 applies instead.

### After the review
- R15: A closed review is final. If the rental starts after a pickup review (R18), a later problem starts a new review.

### When the pickup is not confirmed
- R18: The admin asks for evidence of the pickup, and the times in R9 apply. If the borrower confirms the pickup before the review closes, the review closes and the rental starts, with no decision from the admin. If not, the admin decides and writes the reason:
  - The evidence shows that the pickup happened: the rental starts at the time of the decision, and the deposit stays held. If the borrower wrote a note about the description (R2 in spec 001), the admin makes a second decision, with its own reason: which description the evidence supports, if any.
    - The evidence supports the owner's description or the borrower's note: the admin adopts that one.
    - The evidence does not show which one is right: the owner's description and the borrower's note both stay, and the point they disagree on is Not proven. The owner's description is not taken as true. The owner cannot prove damage with this point alone (ADR-004), but can bring other evidence.
    - In every case, the original description, each correction and the borrower's note stay saved.
  - In every other case: the rental is cancelled and the borrower gets the full fee and deposit back. The borrower's silence is not evidence (ADR-004).

### The admin's list
- R19: The admin sees a list of all open reviews. Each one shows its reason, the complaints with their types, the answers, the borrower's note about the description (R2 in spec 001), all the photos of the rental and the deposit status.

## Messages
- M7: "This rental is in review. The deposit stays with BookLoop until the review ends."
- M8: "The compensation cannot be more than the deposit."
- M9: "The review is closed. Owner gets {amount}. Borrower gets {amount}."
- M10 (to a side that the admin asks): "We need your answer about this rental within 48 hours. After that, the admin decides from the available evidence."
- M11 (to the borrower): "You did not report the return. If you gave the book back, send a return report now. If there is no report by the end of day 14 after the end date, the deposit can go to the owner."
- M12 (to the owner): "It is too early for a complaint. You can send it after the borrower sends the return report. If there is no report, you can send it when 2 full days have passed after the end date."
- M13 (to the admin): "You cannot close this review yet. Give the other side a chance to respond, and write the reason for each decision."
- M14 (to the owner): "The borrower did not report the return. Confirm if you received the book, or send a complaint if you did not."
- M28 (to the owner): "The time to send a complaint about this rental is over."
- M29 (to the admin): "Please enter a whole number from 0 to the deposit."

## Acceptance criteria

### Starting a review
- AC9 (R8): Given a rental that has started and a held deposit, when the borrower sends a complaint, or the owner sends one in the times in R22, then a review starts with the reason Complaint, both sides see M7, and the deposit does not move. If the rental has not started, no Complaint review starts.
- AC10 (R8, R13): Given a return report, when 48 hours pass and the owner has not answered, then a review starts with the reason Not confirmed, both sides see M7, the owner sees M10, and the deposit does not move.
- AC11 (R8, R14): Given a rental with no return report, when 2 days have passed after the end date, then a review starts with the reason Not reported, both sides see M7, the borrower sees M11, the owner sees M14, and the deposit does not move.
- AC12 (R8, R22): Given a Not confirmed or Not reported review, when a complaint arrives in time, then the reason becomes Complaint and the deposit does not move.

### The admin's decision
- AC13 (R9): Given a review with a complaint or a pickup that is not confirmed, when the admin tries to close it before the side that could be harmed had a chance to respond, or without writing a reason, then the review stays open and the admin sees M13.
- AC14 (R9): Given a complaint in review and a side that was asked and did not respond within 48 hours, when the admin decides from the available evidence and writes the reason, then the review closes, the deposit follows the decision, and both sides see M9.
- AC15 (R10): Given a return reported by the end date and a damage complaint sent within 48 hours of the report, when the admin rejects the complaint as normal wear, then the borrower gets the full deposit, both sides see M9, and the rental counts as a Successful rental, in the month when the review closes.
- AC16 (R10): Given a damage complaint in review, when the admin accepts it and enters a compensation, then the owner gets that amount, the borrower gets the rest, and both sides see M9. An amount above the deposit is refused with M8.
- AC17 (R11): Given an owner's complaint of the type Book not returned, when the admin accepts it, then the owner gets the full deposit and both sides see M9.
- AC18 (R11): Given an owner's complaint of the type Book not returned, when the admin rejects it, then the borrower gets the full deposit and both sides see M9.
- AC19 (R22): Given a rental with no return report, when the owner sends a complaint of any type before 2 days have passed after the end date, then it is refused with M12 and no review starts.
- AC44 (R13, R22): Given a Not confirmed review, or a Not reported review with a late return report, when the owner sends a complaint within 48 hours of the platform's request, even after day 14, then the reason becomes Complaint and the deposit does not move.
- AC45 (R22): Given a review with no complaint, when the owner sends a complaint after their last time in R22, then it is refused with M28, the reason does not change, and the deposit does not move.
- AC46 (R10): Given a complaint in review, when the admin enters a compensation that is not a whole number greater than 0, then it is refused with M2 (spec 001) and the review stays open.
- AC49 (R9): Given a complaint of the type Other and both sides had a chance to respond, when the admin enters how much of the deposit the owner gets and writes the reason, then the owner gets that amount, the borrower gets the rest, and both sides see M9. An amount that is not a whole number from 0 to the deposit is refused, with M8 if it is above the deposit and M29 if not, and the review stays open.

### Closing a review with no complaint
- AC20 (R12): Given a Not confirmed or Not reported review with no open complaint, when the owner confirms that they received the book, then the review closes, the borrower gets the full deposit, and both sides see M9.
- AC21 (R13): Given a Not confirmed review with no open complaint, when 48 hours have passed since the admin's request and the owner has not confirmed the return or sent a complaint, then the admin closes the review, the borrower gets the full deposit, and both sides see M9. If the owner has not answered and fewer than 48 hours have passed since the admin's request, the review stays open, even if more than 48 hours have passed since the return report.
- AC22 (R14): Given a Not reported review, when 14 days have passed after the end date with no return report and no complaint, then the admin closes the review, the owner gets the full deposit, and both sides see M9.
- AC23 (R13, R14): Given a Not reported review, when the borrower sends a return report on day 13 after the end date, then the owner sees M10 and the 48 hours start from that request. If the owner has not answered, the review stays open until the 48 hours end, even after day 14.
- AC24 (R13, R14): Given the late return report in AC23 and no open complaint, when the 48 hours end and the owner has not answered, then the admin closes the review, the borrower gets the full deposit, and both sides see M9.

### After the review
- AC25 (R15): Given a closed review that settled the deposit, when either side sends a new complaint about the same rental, then it is refused with M6 (spec 001) and the decision does not change.

### When the pickup is not confirmed
- AC32 (R8, R18): Given a pickup that only the owner confirmed, when the borrower says that they did not get the book, or 48 hours have passed since the owner's first confirmation with no confirmation from the borrower, even if the description was corrected, then a review starts with the reason Pickup not confirmed, both sides see M7, and no money moves.
- AC33 (R18): Given a Pickup not confirmed review, when the borrower confirms the pickup, then the review closes, the rental starts at that moment, both sides see M23 (spec 001), and the deposit stays held.
- AC34 (R9, R18): Given a Pickup not confirmed review, when the evidence shows that the pickup happened and the admin decides this with a reason, then the review closes, the rental starts at the time of the decision, both sides see M23, and the deposit stays held.
- AC35 (R9, R18): Given a Pickup not confirmed review, when the evidence does not show that the pickup happened and the admin closes the review with a reason, then the rental is cancelled, the borrower gets the full fee and deposit back, and both sides see M21 (spec 001).
- AC47 (R9, R18): Given a Pickup not confirmed review where the borrower wrote a note about the description, when the admin decides that the pickup happened and adopts the description that the evidence supports, with a reason for each decision, then the rental starts at the time of the decision, both sides see M23 and the adopted description, and the original description and the note stay saved. If the decision about the description or its reason is missing, the review stays open and the admin sees M13.
- AC48 (R18): Given a Pickup not confirmed review where the borrower wrote a note about the description, when the admin decides that the pickup happened but the evidence does not show which description is right, then the rental starts, both texts stay, and the point they disagree on is Not proven. In a later Damage complaint, the admin sees both texts, and this point alone is not enough to accept the complaint.

### The admin's list
- AC36 (R19): Given an open review, when the admin opens the list, then the admin sees the review with its reason, complaints and their types, answers, note about the description, photos and deposit status.
- AC39 (R9, R19): Given photos from the pickup or the return report, when a side adds a photo to a complaint or an answer in a review, then the admin sees the old and the new photos together.

## Out of scope
- Everything before the review: amounts, pickup, rental fee and return report (spec 001)
- Real payment details (see spec 001)
- Opening a closed review again
- Evidence other than texts and photos
