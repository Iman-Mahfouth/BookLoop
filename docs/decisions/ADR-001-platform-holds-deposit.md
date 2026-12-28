# ADR-001: The platform holds the deposit

Date: 2026-12-23  .  Status: Accepted, one case added by ADR-006, changed in two points by ADR-007  .  Decided by: Iman

## Context
The borrower takes a book that belongs to someone else. The owner needs protection if the book is damaged or not returned. The borrower needs to know the deposit will come back.

## Decision
- The borrower pays the rental fee and the deposit together, as two separate amounts. The platform holds the deposit until the return is confirmed with no open complaint, or a review is closed and its decision is applied. ADR-006 adds one case: a rental that is cancelled before it starts.

## Why
- The platform holds the deposit to protect both the owner and the borrower until the book's return is confirmed.
- A deposit creates accountability and reduces the risk of books not being returned or being returned damaged.
- The two amounts have different purposes: the fee pays for using the book, and the deposit protects it.

## Options we rejected
- The owner holds the deposit: this protects only one side. The borrower may not get the deposit back easily.
- No deposit, only trust: There is no financial protection for the owner if the book is not returned or is damaged.

## Consequences
- The platform must track every deposit and who receives it.
- Someone must check a damage report before the deposit is paid out.
- The exact rules for damaged or missing books are in spec 002.
