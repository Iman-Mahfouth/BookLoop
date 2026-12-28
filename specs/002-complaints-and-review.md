# Spec 002: Complaints and review

Decisions: ADR-001, ADR-004, ADR-006, ADR-007, ADR-008, ADR-009
This spec starts where R7 and R17 in spec 001 stop. The IDs continue from spec 001.

## North Star
100% of deposits are settled by a confirmed return, a review or a cancelled pickup (R17 in spec 001), never by a complaint alone.

## User stories
- As an owner, I want fair compensation if my book is damaged or lost.
- As a borrower, I want a fair decision when the owner does not answer or sends a wrong complaint.
- As a platform admin, I want to check a problem before the deposit goes to anyone.

## Business rules

### The review
- R8: The deposit does not move during a review. Days are counted as full days after the end date. A review does not change the rental: the end date, the return steps, the reminders and the fee go on as before. A rental has only one open review at a time, and a new problem joins it. A review can have more than one complaint, also from the same side. These are the reasons:
  - Complaint: the borrower or the owner sent a complaint in the times in R22. Before the start, the only possible review is Pickup not confirmed.
  - Not confirmed: the owner did not answer the return report in time (R5).
  - Not reported: 2 days have passed after the end date, and there is no return report and no confirmed return. The reminders in R14 are sent even if a complaint is already open. If a report arrives in time, R13 applies, and this reason ends when the owner answers the report.
  - Description: the borrower has the book but does not agree with its description (R26).
  - Pickup not confirmed: the owner confirmed the pickup, but the borrower did not confirm it in time or said that they did not get the book (R17 in spec 001).
  - A review closes when all its reasons are solved. Solving one reason does not solve the others.
- R9: The admin checks the available evidence, texts and photos (R20 in spec 001), and may ask one or both sides for more. Each question is a written text, and it tells the side what they need to know to answer (R27). Each side that is asked has 48 hours to respond, counted from the admin's request. A new question starts its own 48 hours, and an old answer does not count for it. A question does not change the last time for a return report or a complaint. A side answers only when it was asked.
  - Before a decision that could harm a side, that side must get a chance to respond to the claim: they answered, or their 48 hours are over. The admin does not have to ask for more evidence in every review.
  - While a side still has time to answer a question from the admin, the admin cannot decide anything in this review, also not in favor of this side. This holds every complaint in the review, the description and the pickup, until the answer or the end of the 48 hours. The admin sees M13 or M36, and nothing is saved. If the review closes before that without a decision from the admin, because the owner confirmed the return (R12) or the borrower confirmed the pickup (R18), its questions end too.
  - Then the admin accepts or rejects each complaint, and records the decision and the reason. The deposit follows R23 to R25. ADR-004 explains why silence alone is not enough.

### When there is a complaint
- R10 (type Damage): Normal wear needs no compensation. For other damage, the admin sets a fair amount from the deposit for the owner, in whole shekels and greater than 0. The deposit is the maximum for all the amounts together.
- R11 (type Book not returned): The owner can send this complaint when there is no return report, or when there is one but the owner did not receive the book. R22 gives the times. To accept or reject it is not enough to move the deposit: R24 applies. The owner gets the full deposit only when it is final that the book did not come back.
- R29 (type Other): There is no fixed rule for the deposit. The admin enters how much of it the owner gets, a whole number from 0 to the deposit, and writes the reason. If a complaint was rejected, the same harm cannot get money through the type Other. Another harm can, with its own reason. So if the owner has a rejected complaint, the admin has to say if the new amount is for the same harm. This is true for every type and for both sides' complaints. For the same harm the amount is refused with M38, also when the admin wrote a reason.
- R22 (when a side can complain): This is the same for every type of complaint. The times come from what happened with the return, not from the reason of the review.
  - The borrower: from the start of the rental to the end of day 14 after the end date.
  - The owner, with a return report: in the owner's time to answer it (R5). If the owner did not answer, also in the new time that starts with the platform's request (R13). This is the last chance.
  - The owner, with no return report: from 2 full days after the end date to the end of day 14.
  - After the owner confirmed the return, the owner cannot complain (R5). It is refused with M28.
  - An owner's complaint before these times is refused with M12. A complaint after them is refused with M28. After the final settlement, every complaint is refused with M6.

### Solving a complaint, and the final settlement
- R25 (solving a complaint while the rental goes on): If the return is not finished, the admin solves the complaint and the rental goes on. The result and the reason are saved, and the whole deposit stays held. If no other reason is open, the review closes and both sides see M32. If the admin accepted the complaint with an amount for the owner, the amount is saved and paid only in the final settlement.
  - If the admin accepts a Book not returned complaint and there is no return report, this means only that the book is not back yet. No amount is saved, and the borrower can still give the book back and report it until the end of day 14. If a report arrives in time, the owner gets the time in R13, and the admin checks the evidence again (R24). The old result does not decide it.
- R23 (the final settlement): The deposit moves one time only. The owner's part and the borrower's part together are the whole deposit, and the platform keeps nothing from it.
  - It has to wait while a complaint or a review about the description is open, or while a side still has time to answer the return report or a question from the admin.
  - The platform settles it automatically when no review is open, no compensation is saved, and the owner confirmed the return. If there is a return report, this happens at once (R6). If there is no report, it happens when day 14 after the end date is over. The borrower gets the full deposit.
  - In every other case the admin settles it, with a reason: with the decision that closes the review, or later from the admin's list if a compensation was saved. If the book came back, the saved amounts are taken from the deposit first. The owner gets them and the borrower gets the rest. If it is final that the book did not come back, the owner gets the full deposit. The saved amounts are part of it and are not added again.
  - A rental is closed only when its deposit is settled. If the pickup did not happen, the rental is cancelled and the borrower gets the full deposit (R17 in spec 001, and R18).
- R24 (did the book come back?): When the owner did not confirm the return, the admin decides from the evidence if the book came back, and writes the reason. An accepted or rejected complaint, silence or one side's word alone is not evidence. The type of a complaint is not evidence either: a Damage complaint does not show that the owner has the book. When the owner sends a complaint of the type Damage or Other, they can also mark "I received the book". This is a confirmed return, and the complaint stays open.
  - The two sides do not agree: the admin asks both of them, and each one has 48 hours (R9). Then the admin decides. If the book came back, the borrower gets the deposit without the saved amounts. If not, the owner gets the full deposit.
  - The owner did not answer the report: R13 applies. A Book not returned complaint that was accepted before this report shows only where the book was then. It is not evidence about today. After the new report, the admin can decide that the book did not come back only with new evidence: a text or a photo that a side sent after the report. Then the admin writes the reason, and the borrower must get a chance to respond (R9). With no new evidence this decision is refused with M39, and R13 applies: the borrower gets the deposit without the saved amounts.
  - There is no report: R14 applies.
  - Solving the last complaint never settles the deposit by itself. Only the conditions in R23 and R14 do. If they are already met, but the owner did not confirm the return, the decision about the last open problem also has to say if the book came back and settle the deposit. Without this, the admin sees M37 and nothing is saved. If they are not met yet, the complaint can be solved, the rental goes on and the deposit stays held (R25). There is one exception: while a side still has time to answer a question from the admin, no complaint can be solved, and the review and the deposit have to wait (R9).

### When the return is not complete
- R12 (the owner confirms with no return report, or during a review): The owner can confirm the return at any time after the start and before the final settlement, also after day 14. This ends the reasons Not confirmed and Not reported. It does not end a complaint or a review about the description. With no return report, the deposit stays held until the borrower sends the report in time or day 14 is over (R23). Until then the borrower can still complain (R22).
- R13 (the owner does not answer the return report): When the reason Not confirmed starts, or when a return report arrives after the reason Not reported started, the platform automatically asks the owner in the admin's name (M10), and the owner's 48 hours start then. This is also true when a complaint is open. If the owner does not confirm the return or send a complaint in that time, and there is no open complaint and no open review about the description, the admin closes the review and the borrower gets the deposit without the saved amounts (ADR-004). R24 has one case where new evidence can change this.
- R14 (no return report): When 2 days have passed after the end date, the platform reminds the borrower that the deposit can go to the owner (M11), and tells the owner (M14). The borrower can send the return report until the end of day 14 after the end date. After that it is refused with M31, even if the review is still open. A report sent in time still gives the owner their full 48 hours (R13), also after day 14.
  - If there is no return report and no confirmed return when day 14 is over, and nothing else is open, the admin closes the rental with a reason. The owner gets the full deposit, unless real evidence shows that the book came back (R24).

### After the review
- R15: A decision is final. A solved complaint, its questions, its answers and its photos do not change. If the rental goes on, a later problem starts a new review. After the final settlement, nothing opens again.

### When the pickup is not confirmed
- R18: The admin asks for evidence of the pickup, and the times in R9 apply. If the borrower confirms that they have the book before the review closes, this review closes and the rental starts, with no decision from the admin. If they do not agree with the description, a review about it starts (R26). If the borrower does not confirm, the admin decides and writes the reason:
  - The evidence shows that the pickup happened: the rental starts at the time of the decision, and the deposit stays held. If the borrower wrote a note about the description (R2 in spec 001), the admin makes a second decision, with its own reason: which description the evidence supports, if any.
    - The evidence supports the owner's description or the borrower's note: the admin adopts that one.
    - The evidence does not show which one is right: the owner's description and the borrower's note both stay, and the point they disagree on is Not proven. The owner's description is not taken as true. The owner cannot prove damage with this point alone (ADR-004), but can bring other evidence.
    - In every case, the original description, each correction and the borrower's note stay saved.
  - In every other case, also when the borrower did not take the book because of its description: the rental is cancelled and the borrower gets the full fee and deposit back. The borrower's silence is not evidence (ADR-004).

### When the borrower has the book but does not agree with its description
- R26: The rental goes on during this review. The admin can ask one or both sides, and the times in R9 apply. The admin decides which description the evidence supports, writes the reason, and closes this part of the review. No money moves because of this decision alone.
  - The admin adopts the owner's description or the borrower's note, as in R18.
  - The admin can choose Not proven only when both sides had a chance to respond and the evidence is still not enough. Both texts stay, and this point alone does not prove damage later, as in R18.
  - The return of the book does not end this review. The deposit waits for the admin's decision (R23).

### Who sees what
- R27: ADR-009 says why.
  - A complaint, with its type, text, date and photos: the side that sent it and the admin. The other side sees only that the rental is in review, not who sent a complaint.
  - A question from the admin and its answer, with the photos: the side that was asked and the admin. If the admin asks both sides, each one sees the question and only their own answer.
  - The admin can share a chosen photo with a question. Then the side that was asked can open it too.
  - Both sides see the pickup, the description with its notes and corrections, the return report, and the reasons Not confirmed, Not reported, Description and Pickup not confirmed.
  - Both sides see the final result, the admin's reason and how the deposit was shared. The admin does not write private details in the reason. If a complaint is solved and the rental goes on, only the side that sent it and the admin see its result and reason.
  - The admin sees everything.
  - The website checks this before it sends a text or a photo, also when someone opens a link directly.

### The admin's list
- R19: The admin sees a list of all open reviews, and of the rentals that only wait for the admin's final settlement (R23). Each one shows the book, the reasons, who has to answer and until when, and the deposit status. When the admin opens one, they see the complaints with their types, each question with its answer, the borrower's note about the description (R2 in spec 001), all the photos of the rental and the old decisions.

## Messages
- M7: "This rental is in review. The deposit stays with BookLoop during the review."
- M8: "The compensation cannot be more than the deposit."
- M9: "The review is closed. Owner gets {amount}. Borrower gets {amount}."
- M10 (to a side that the admin asks): "We need your answer about this rental within 48 hours. After that, the admin decides from the available evidence."
- M11 (to the borrower): "You did not report the return. If you gave the book back, send a return report now. If there is no report by the end of day 14 after the end date, the deposit can go to the owner."
- M12 (to the owner): "It is too early for a complaint. You can send it after the borrower sends the return report. If there is no report, you can send it when 2 full days have passed after the end date."
- M13 (to the admin): "You cannot close this review yet. Give the other side a chance to respond, and write the reason for each decision."
- M14 (to the owner): "The borrower did not report the return. Confirm if you received the book, or send a complaint if you did not."
- M28: "The time to send a complaint about this rental is over."
- M29 (to the admin): "Please enter a whole number from 0 to the deposit."
- M32: "The review is closed. The rental goes on, and the deposit stays with BookLoop."
- M33 (to the borrower): "The owner confirmed that they received the book. If you gave it back, send your return report too. The deposit stays with BookLoop for now. It can be settled after your report, or after day 14, and only when no review is open."
- M34 (to the owner): "You confirmed that you received the book. The deposit stays with BookLoop for now. It can be settled after the borrower's return report, or after day 14, and only when no review is open."
- M35 (to the admin): "Please write your question."
- M36 (to the admin): "You cannot settle the deposit yet. Something is still open, a side still has time to answer, or the return is not finished."
- M37 (to the admin): "Please decide if the book came back, and write the reason."
- M38 (to the admin): "The owner has a rejected complaint. Say if this amount is for the same harm. The same harm cannot get money."
- M39 (to the admin): "There is no new evidence after the return report. An old decision is not enough, so the borrower gets the deposit back."

## Acceptance criteria

### Starting a review
- AC9 (R8): Given a rental that has started and a held deposit, when the borrower sends a complaint, or the owner sends one in the times in R22, then a review starts with the reason Complaint, both sides see M7, the end date does not change, and the deposit does not move. If the rental has not started, no Complaint review starts.
- AC10 (R8, R13): Given a return report, when 48 hours pass and the owner has not answered, then a review starts with the reason Not confirmed, both sides see M7, the owner sees M10, and the deposit does not move.
- AC11 (R8, R14): Given a rental with no return report and no confirmed return, when 2 days have passed after the end date, then a review starts with the reason Not reported, both sides see M7, the borrower sees M11, the owner sees M14, and the deposit does not move.
- AC12 (R8, R22): Given a Not confirmed or Not reported review, when a complaint arrives in time, then the complaint joins the same review and the deposit does not move. If it is the owner's complaint, the reason Not confirmed ends, because the complaint answers the report. The reason Not reported stays until the owner answers a report, the owner confirms the return, or the deposit is settled.
- AC52 (R8, R14): Given an open complaint and no return report, when 2 days have passed after the end date, then the reason Not reported joins the same review, the borrower sees M11, the owner sees M14, and the end date does not change.

### The admin's decision
- AC13 (R9): Given a review with a complaint or a pickup that is not confirmed, when the admin tries to close it before the side that could be harmed had a chance to respond, or without writing a reason, then the review stays open and the admin sees M13.
- AC14 (R9): Given a complaint in review and a side that was asked and did not respond within 48 hours, when the admin decides from the available evidence and writes the reason, then the decision is saved. If the deposit can be settled (R23), the review closes and both sides see M9. If not, AC54 applies.
- AC15 (R10): Given a return reported by the end date and a damage complaint sent within 48 hours of the report, where the owner marked "I received the book", when the admin rejects the complaint as normal wear and no compensation is saved, then the borrower gets the full deposit, both sides see M9, and the rental counts as a Successful rental, in the month when the review closes.
- AC16 (R10): Given a damage complaint after a return report, where the owner marked "I received the book", when the admin accepts it, enters a compensation and settles the deposit, then the owner gets that amount, the borrower gets the rest, and both sides see M9. An amount above the deposit, alone or together with the saved amounts, is refused with M8.
- AC17 (R11, R24): Given a return report and an owner's complaint of the type Book not returned, when both sides had a chance to respond and the admin accepts the complaint, decides that the book did not come back and settles the deposit, then the owner gets the full deposit and both sides see M9.
- AC18 (R11): Given a return report and an owner's complaint of the type Book not returned, when the admin rejects it and also decides from the evidence that the book came back, with a reason, then the borrower gets the full deposit and both sides see M9. If the admin only rejects it, the deposit is not settled and the admin sees M37.
- AC19 (R22): Given a rental with no return report, when the owner sends a complaint of any type before 2 days have passed after the end date, then it is refused with M12 and no review starts.
- AC44 (R13, R22): Given a Not confirmed review, or a Not reported review with a late return report, when the owner sends a complaint within 48 hours of the platform's request, even after day 14, then the complaint joins the review and the deposit does not move.
- AC45 (R22): Given a review with no complaint, when the owner sends a complaint after their last time in R22, then it is refused with M28, the review does not change, and the deposit does not move.
- AC46 (R10): Given a complaint in review, when the admin enters a compensation that is not a whole number greater than 0, then it is refused with M2 (spec 001) and the review stays open.
- AC49 (R9): Given a complaint of the type Other and both sides had a chance to respond, when the admin enters how much of the deposit the owner gets, writes the reason and settles the deposit, then the owner gets that amount, the borrower gets the rest, and both sides see M9. An amount that is not a whole number from 0 to the deposit is refused, with M8 if it is above the deposit and M29 if not, and the review stays open.
- AC53 (R25): Given a complaint while the borrower has the book, when the admin solves it with a reason and no amount, then the review closes if nothing else is open, both sides see M32, the end date does not change, and the whole deposit stays held.
- AC54 (R25, R23): Given a complaint before the return is finished, when the admin accepts it with an amount, then the amount is saved and no money moves. In the final settlement the owner gets this amount and the borrower gets the rest.
- AC55 (R15, R25): Given a solved complaint in a rental that goes on, when a side sends a new complaint in time, then a new review starts. The old complaint, its answers and its decision do not change, and the admin does not decide about it again.
- AC56 (R8, R23): Given two open complaints, when the admin solves only one, then the review stays open and the deposit cannot be settled. The admin sees M36.
- AC57 (R9): Given a side that answered a question, when the admin asks a new one, then a new 48 hours start. Until the side answers or the time ends, the admin cannot decide about any complaint, the description or the pickup in this review, for or against this side, and cannot settle the deposit. It is refused with M13 or M36, and nothing is saved.
- AC58 (R9): Given an open review, when the admin sends a question that is empty or only spaces, then it is refused with M35 and no time starts.
- AC59 (R24): Given a return report and a Book not returned complaint, when the admin tries to settle the deposit before both sides answered or their 48 hours ended, or without a reason, then it is refused with M13 and the deposit stays held.
- AC60 (R29): Given a rejected complaint from the owner, when the admin enters an amount for another complaint, of any type and from any side, then the admin sees the rejected complaint and its reason next to the amount, and has to write a new reason and say if it is the same harm. An amount above 0 for the same harm, or with no answer about it, is refused with M38, even with a reason. An amount for another harm is saved.
- AC77 (R25, R14): Given no return report and a Book not returned complaint, when the admin accepts it before day 14 is over, then no money moves, no amount is saved, and the borrower can still send the return report. If day 14 ends with no report and no confirmed return, the admin settles and the owner gets the full deposit.
- AC78 (R25, R24): Given the accepted complaint in AC77, when the borrower sends the return report by the end of day 14, then the owner gets the full 48 hours, also after day 14. If the owner confirms the return, the borrower gets the deposit without the saved amounts. If the owner does not answer and there is no new evidence after the report, the borrower also gets the deposit without the saved amounts (R13), and a decision that the book did not come back is refused with M39. With new evidence, the admin can decide that the book did not come back, with a reason, and the owner gets the full deposit.
- AC79 (R24): Given a return report and a Damage complaint where the owner did not mark "I received the book", when the admin tries to settle the deposit without deciding if the book came back, then it is refused with M37 and the deposit stays held.
- AC80 (R23, R24): Given a saved compensation, when it is final that the book did not come back, then the owner gets the full deposit, and not more. When the book came back, the owner gets only the saved amounts.

### Closing a review with no complaint
- AC20 (R12): Given a return report and a review with only the reason Not confirmed or Not reported, when the owner confirms that they received the book, then the review closes, the borrower gets the full deposit, and both sides see M9.
- AC21 (R13): Given a Not confirmed review with no open complaint, when 48 hours have passed since the admin's request and the owner has not confirmed the return or sent a complaint, then the admin closes the review, the borrower gets the full deposit, and both sides see M9. If the owner has not answered and fewer than 48 hours have passed since the admin's request, the review stays open, even if more than 48 hours have passed since the return report.
- AC22 (R14): Given a Not reported review, when 14 days have passed after the end date with no return report, no confirmed return, no complaint and no evidence that the book came back, then the admin closes the review, the owner gets the full deposit, and both sides see M9.
- AC23 (R13, R14): Given a Not reported review, when the borrower sends a return report on day 13 after the end date, then the owner sees M10 and the 48 hours start from that request. If the owner has not answered, the review stays open until the 48 hours end, even after day 14.
- AC24 (R13, R14): Given the late return report in AC23 and no open complaint, when the 48 hours end and the owner has not answered, then the admin closes the review, the borrower gets the full deposit, and both sides see M9.
- AC61 (R14): Given a rental with no return report, when the borrower sends it on day 14 at 23:59, then it is accepted and the owner gets the full 48 hours. When the borrower sends it at 00:00 after day 14, then it is refused with M31, even if the review is still open.
- AC62 (R5, R13): Given an open complaint from the borrower that the owner already answered, when the borrower sends the return report, then the owner gets the full time to answer the report. The old answer does not count, and the deposit cannot be settled in that time.
- AC63 (R12): Given a rental with no return report, when the owner confirms the return, then the deposit stays held, the borrower sees M33, the owner sees M34, and the rental is not shown as late.
- AC64 (R12, R23): Given the confirmed return in AC63 and nothing open, when the borrower sends the return report by the end of day 14, then the borrower gets the full deposit at once.
- AC65 (R12, R23): Given the confirmed return in AC63, nothing open and no saved compensation, when day 14 is over and there is no return report, then the borrower gets the full deposit automatically at that moment.
- AC66 (R12, R23): Given a return report and a confirmed return, when a complaint or a review about the description is still open, then the deposit stays held. When the admin solves the last one with no amount and no compensation is saved, the borrower gets the full deposit at once. If a compensation is saved, nothing moves automatically and AC76 applies. The same is true with no return report, when only the owner confirmed and the last one is solved after day 14 is over.
- AC67 (R14, R24): Given no return report after day 14, when real evidence shows that the book came back and the admin decides this with a reason, then the borrower gets the deposit without the saved amounts.

### After the review
- AC25 (R15): Given a closed review that settled the deposit, when either side sends a new complaint about the same rental, then it is refused with M6 (spec 001) and the decision does not change.
- AC68 (R22): Given a rental that is not settled, when the borrower sends a complaint after day 14, then it is refused with M28 and nothing changes.

### When the pickup is not confirmed
- AC32 (R8, R18): Given a pickup that only the owner confirmed, when the borrower says that they did not get the book, or 48 hours have passed since the owner's first confirmation with no confirmation from the borrower, even if the description was corrected, then a review starts with the reason Pickup not confirmed, both sides see M7, and no money moves.
- AC33 (R18): Given a Pickup not confirmed review, when the borrower confirms the pickup, then the review closes, the rental starts at that moment, both sides see M23 (spec 001), and the deposit stays held.
- AC34 (R9, R18): Given a Pickup not confirmed review, when the evidence shows that the pickup happened and the admin decides this with a reason, then the review closes, the rental starts at the time of the decision, both sides see M23, and the deposit stays held.
- AC35 (R9, R18): Given a Pickup not confirmed review, when the evidence does not show that the pickup happened and the admin closes the review with a reason, then the rental is cancelled, the borrower gets the full fee and deposit back, and both sides see M21 (spec 001).
- AC47 (R9, R18): Given a Pickup not confirmed review where the borrower wrote a note about the description, when the admin decides that the pickup happened and adopts the description that the evidence supports, with a reason for each decision, then the rental starts at the time of the decision, both sides see M23 and the adopted description, and the original description and the note stay saved. If the decision about the description or its reason is missing, the review stays open and the admin sees M13.
- AC48 (R18): Given a Pickup not confirmed review where the borrower wrote a note about the description, when the admin decides that the pickup happened but the evidence does not show which description is right, then the rental starts, both texts stay, and the point they disagree on is Not proven. In a later Damage complaint, the admin sees both texts, and this point alone is not enough to accept the complaint.

### When the borrower does not agree with the description
- AC70 (R26): Given a review with the reason Description, when the admin adopts one description with a reason, after the side that this could harm had a chance to respond, then both sides see this description, all the texts stay saved, and the deposit stays held. The rental goes on.
- AC71 (R26): Given a review with the reason Description, when the admin chooses Not proven before both sides had a chance to respond, or without a reason, then it is refused with M13 and the review stays open.
- AC72 (R26, R23): Given a review with the reason Description, when the borrower reports the return and the owner confirms it, then the review stays open and the deposit stays held until the admin decides.

### Who sees what
- AC69 (R27, R20): Given a photo in a complaint or an answer, when someone opens its link, then it opens only for the side that added it and the admin. If the admin shared it with a question, it also opens for the side that was asked.
- AC73 (R27): Given a complaint in review, when the other side opens the rental page, then they see M7, but not that there is a complaint, who sent it, its type, its text or its photos.
- AC74 (R9, R27): Given a complaint, when the admin asks the other side, then that side sees the question, M10 and the time when their 48 hours end, and can answer with a text and photos. The other side does not see this question or the answer, and not that somebody was asked. A side that was not asked cannot answer.
- AC75 (R27): Given a settled deposit, when each side opens the rental page, then both see the result, the admin's reason and the two amounts, but not the other side's complaint or answers.

### The admin's list
- AC36 (R19): Given an open review, when the admin opens the list, then the admin sees the review with its reasons, who has to answer and until when, and the deposit status. When the admin opens it, they see the complaints and their types, the questions and answers, the note about the description and the photos.
- AC76 (R19, R23): Given a saved compensation and a finished return, when the admin opens the list, then the rental is there. When the admin settles it with a reason, the owner gets the saved amounts and the borrower gets the rest.
- AC39 (R9, R19): Given photos from the pickup or the return report, when a side adds a photo to a complaint or an answer in a review, then the admin sees the old and the new photos together.

## Out of scope
- Everything before the review: amounts, pickup, rental fee and return report (spec 001)
- Real payment details (see spec 001)
- Opening a closed review again
- Evidence other than texts and photos
