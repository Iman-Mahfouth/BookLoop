# PRODUCT: BookLoop

## Why it exists (the problem)
Students and readers often need a book for a limited time, to study from it or to read it once. Buying every book is expensive, so many of them use digital copies, even though they prefer to read on paper. At the same time, many people own books they have finished, and those books stay unused and earn them nothing.

## Users
- Borrower: a student or reader who needs a book for a limited time and prefers to read on paper.
- Owner: a person who has books they finished and wants to earn a small amount by renting them out.

## North Star
BookLoop aims to complete 30 successful book rentals per month, making books more affordable for readers and helping owners earn from their unused books.

## Glossary (use these words everywhere)
- Owner: the person who rents out the book (see Users).
- Borrower: the person who rents the book (see Users).
- Admin: the person at BookLoop who checks problems and closes reviews.
- Rental fee: the price the owner sets for renting the book.
- Commission: the part of the rental fee that the platform takes.
- Deposit: money the borrower pays as a guarantee for the book. ADR-001 says who holds it and until when.
- Pickup: the owner gives the book to the borrower, and both confirm it.
- End date: the last day of the rental. R16 in spec 001 says how it is counted.
- Return report: the borrower tells the platform that they gave the book back to the owner.
- Return confirmed: the owner confirms that they received the book. It can be late, and in a review it can happen without a return report (R12 in spec 002).
- Review: the time when the admin checks a problem before the deposit moves.
- Successful rental: a rental where the borrower sends the return report by the end date, the owner answers in time (R5 in spec 001), the book has no damage beyond normal wear, and no complaint is accepted after review. It counts in the month when the rental is closed, because only then we know that it was successful.

## Not our goal
- Selling books, new or used
- E-books (PDF)
- Delivering books