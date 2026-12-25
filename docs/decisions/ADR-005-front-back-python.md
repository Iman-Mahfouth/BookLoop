# ADR-005: Python website with ready HTML pages

Date: 2026-12-25  .  Status: Accepted  .  Decided by: Iman

## Context
The owner, the borrower and the admin use the same rental data. Our time is short.

## Decision
- We build a front end, a back end and a SQLite database.
- The back end uses Python and FastAPI. It sends ready HTML pages to the browser using Jinja2 templates.
- The MVP has no login. The user picks a ready-made user.

## Why
- A back end and a database keep the data saved and shared between the three users.
- Ready pages are simpler to run and connect.
- Python is easier for us and fits this project.
- SQLite is one file and needs no separate server.

## Options we rejected
- A separate front end with a JSON API: more work to build and connect.
- One page with no back end: the users cannot share the same data.
- JavaScript for the back end: it can work, but Python is easier for us.
- Login in the MVP: it takes time, and the demo does not need it.

## Consequences
- Anyone can pick any user, so the MVP is only for a demo with invented data.
- If we need a mobile app later, we will need an API and a new ADR.
