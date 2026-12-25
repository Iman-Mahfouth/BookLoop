# Spec 001: Rent and return a book

Decisions: ADR-001, ADR-003, ADR-004, ADR-006
Words like Return report, Return confirmed and Successful rental are defined in docs/PRODUCT.md.

## North Star
When the owner confirms the return in time (R5) and there is no open complaint, the borrower gets the full deposit back automatically, without admin review.

## User stories
- As a borrower, I want my full deposit back when I return the book in good condition.
- As a borrower, I want all my money back if I never get the book.
- As an owner, I want my rental fee on time, even if the borrower is late.

## Business rules
- R1: The deposit is less than the book value, and the rental fee plus the deposit is not more than the book value. All amounts are whole shekels, greater than 0. The borrower sees the book value before paying. Reason: a lost book never earns the owner more than its value.
- R2: The owner confirms the pickup first and writes the book's condition. Then the borrower confirms that they have the book and that the description is right. The description cannot be empty or only spaces. The rental starts when the borrower confirms, or when the admin decides that the pickup happened (R18 in spec 002). ADR-006 says why.
  - If the description is not right, the borrower writes what is wrong. The owner corrects the description, and the borrower checks it again and confirms. A correction does not change the time in R17.
- R3: The commission is 10% of the rental fee, rounded down to a whole shekel. So the platform never takes more than 10%, and a fee under 10₪ has no commission. The 10% is a number we chose for the MVP. The platform pays the rest to the owner automatically when the end date is over, at 00:00 on the next day (ADR-003).
- R4: The borrower sends the return report. The report alone never moves the deposit.
- R5: The owner has 48 hours to answer the return report. The 48 hours start when the borrower sends the report, not at the end of the rental period. In this time, the owner does one of two things: confirms that they received the book, or sends a complaint. After the owner confirms, they cannot complain. R22 in spec 002 lists every time when the owner can complain.
- R6: When the owner confirms and there is no open complaint, the borrower gets the full deposit back. The platform does not wait for the rest of the 48 hours. This is also true when the return is late.
- R7: If the return is not confirmed or there is a complaint, the rental goes to review (spec 002).
- R16 (rental length): The owner sets the number of days together with the amounts. It is a whole number, 1 or more. The end date is the start date plus this number, so the start day is not counted. A return report sent on the end date, at any hour, is on time.
- R17 (time to confirm the pickup): The owner has 48 hours to confirm, counted from the payment. If they do not confirm, the rental is cancelled automatically and the borrower gets the full fee and deposit back. After the owner confirms, the borrower has 48 hours, counted from that moment. If the borrower does not confirm in this time, or says that they did not get the book, the rental goes to review (R18 in spec 002).
- R20 (photos): Photos are always optional. The owner can add them to the book's condition at the pickup, and the borrower can add them to the return report. In a review, both sides can also add photos to a complaint or an answer (R9 in spec 002). Only JPG and PNG images are allowed, up to 3 photos each time and 5 MB for each photo.
  - Who can see them: the owner and the borrower of the rental see all its photos as soon as they are added, also after the rental is closed. The admin sees them when the rental has a review, open or closed. Nobody else can see them.
- R21 (what a complaint has): Every complaint has a type and a text. The text cannot be empty or only spaces. The types are Damage, Book not returned and Other. The first two are for the owner only, because only the owner can lose the book or its value.

## Messages
- M1: "The deposit must be less than the book value, and the fee plus the deposit must not be more than the book value."
- M2: "Please enter a whole number greater than 0."
- M3: "Return confirmed. Your full deposit was returned."
- M4 (to the borrower): "Return report sent. The owner has 48 hours to answer. Keep a photo or a message as proof of the return."
- M5 (to the owner): "The borrower reported the return. Check the book, then confirm or send a complaint within 48 hours. If you do not answer, the rental goes to review."
- M6: "The deposit for this rental is already settled. You cannot send a complaint."
- M15 (to the owner): "Please describe the book's condition."
- M16 (to the owner): "Please enter a whole number of days, 1 or more."
- M17 (to the owner): "The borrower paid. Give them the book and confirm the pickup within 48 hours. If you do not, the rental is cancelled and the borrower gets their money back. Keep a photo or a message as proof of the pickup."
- M18 (to the borrower): "You paid. Waiting for the owner to confirm the pickup. If they do not confirm within 48 hours, you get all your money back."
- M19 (to the borrower): "The owner says that you have the book. Check the book and its description, then confirm within 48 hours. If the description is not right, write what is wrong. If you did not get the book, tell us."
- M20 (to the owner): "Waiting for the borrower to confirm the pickup. They have 48 hours. After that, the rental goes to review."
- M21: "This rental is cancelled. The borrower got the full fee and deposit back."
- M22: "Please describe the problem."
- M23: "The rental started. The end date is {date}. After the book is back, the borrower sends the return report."
- M24: "Please add only JPG or PNG photos, up to 3, and not more than 5 MB each."
- M25 (to the owner): "The borrower says that the description is not right. Read their note and correct the description. The rental has not started yet."
- M26 (to the borrower): "The owner corrected the description. Check it again, then confirm the pickup. The end of your 48 hours did not change."
- M27: "Please choose the type of the problem from the list."

## Acceptance criteria
- AC1 (R1): Given an owner entering the amounts, when they break R1, then the amounts are refused with M1 or M2.
- AC2 (R2): Given a paid rental, when only the owner confirms the pickup, or the borrower tries to confirm before the owner, or the description is empty or only spaces, then the rental does not start.
- AC3 (R3): Given a rental that has started, when the end date is over, then the owner gets the fee minus the commission, even if the book is not back.
- AC4 (R4, R5): Given a rental that has started, when the borrower sends the return report and the owner has not answered yet, then the deposit does not move, the borrower sees M4, the owner sees M5, and the 48 hours start from the report.
- AC5 (R5, R6): Given a return report and no open complaint, when the owner confirms after 5 hours, then the borrower gets the full deposit at once and sees M3.
- AC6 (R3, R6): Given a return report sent 1 day after the end date, when the owner confirms within 48 hours and there is no complaint, then the borrower gets the full deposit, the owner's fee was still paid on time (R3), and the rental is not counted as a Successful rental.
- AC7 (R7): Given a return report, when the owner sends a complaint instead of confirming, then the deposit does not move and the rental goes to review.
- AC8 (R5): Given a return that the owner confirmed and a deposit that was returned, when the owner sends a complaint, then it is refused with M6.
- AC26 (R2, R16): Given a rental of 7 days, when the borrower confirms the pickup, then the rental starts at that moment, the end date is 7 days after that date, and both sides see M23. The dates of the payment and of the owner's confirmation do not change this.
- AC27 (R16): Given an owner entering the number of days, when it is not a whole number of 1 or more, then it is refused with M16.
- AC28 (R17): Given a paid rental, when 48 hours have passed since the payment and the owner has not confirmed the pickup, then the rental is cancelled, the borrower gets the full fee and deposit back, the owner gets nothing, and both sides see M21.
- AC29 (R17): Given saved amounts, when the borrower pays, then the owner sees M17, the borrower sees M18, and the owner's 48 hours start.
- AC30 (R2, R17): Given a paid rental, when the owner confirms the pickup and describes the book, then the borrower sees M19 and the description, the owner sees M20, the borrower's 48 hours start, and no money moves.
- AC31 (R21): Given a return report, when the owner sends a complaint that is empty or only spaces, then it is refused with M22 and no review starts.
- AC37 (R20): Given a pickup confirmation, a return report, or a complaint or answer in a review, when the sender adds no photo or up to 3 allowed photos, then the step is accepted and both sides can see the photos.
- AC38 (R20): Given any step where photos can be added, when a file is not a real JPG or PNG image, is bigger than 5 MB, or there are more than 3 photos, then the step is refused with M24 and nothing is saved.
- AC40 (R20): Given a photo of a rental, when someone opens it, then it opens only for the owner and the borrower of this rental, and for the admin if the rental has a review.
- AC41 (R3): Given a rental fee whose 10% is not a whole number, when the platform pays the owner, then the commission is rounded down and the owner gets the rest.
- AC42 (R2): Given a pickup that only the owner confirmed, when the borrower writes what is wrong with the description, then the rental does not start and the owner sees M25 and the note. When the owner corrects the description, the borrower sees it with M26, and the rental starts only when the borrower confirms. The borrower's 48 hours still count from the owner's first confirmation. If these 48 hours end and the borrower has not confirmed, the rental goes to review with the reason Pickup not confirmed (R18 in spec 002). An empty note is refused with M22.
- AC43 (R21): Given a complaint, when it has no type, or a borrower sends it with a type that is for the owner only, then it is refused with M27 and no review starts.

## Out of scope
- Complaints, reviews and compensation (spec 002)
- Listing a book, rental requests and the owner's approval (later: spec 003). This spec starts with the amounts and a simulated payment.
- Real payment details, such as cards and bank transfers: all money is simulated
- Accounts, login and book search
- Daily late penalty
- Cancelling a rental in any other case than R17 and R18, a partial refund, or a penalty for the owner
- Rental extensions are not supported in the MVP.
