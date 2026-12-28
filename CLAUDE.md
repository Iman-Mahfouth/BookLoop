# BookLoop

BookLoop is a website where people rent used books from their owners, and the platform holds a deposit to protect both sides.

## Rules
1. Read the spec before you start. If something is missing or not clear, ask Iman. Do not guess.
2. Show a short plan and wait for Iman's approval before you change a file.
3. Follow the approved ADRs and specs. Never change a business rule without Iman's approval. If a request goes against them or "Not our goal" in docs/PRODUCT.md, stop, name the file and ask Iman.
4. Never build a feature without an approved spec and its tests.
5. Write each fact in one file only. In other files, point to it.
6. If two files disagree, or the code and a spec disagree, tell Iman. Do not choose alone.
7. Use invented data only. Never write passwords, keys or real personal data.
8. Work is done when its tests pass and STATUS.md is up to date. An important decision with rejected options needs a new ADR. A small change goes in the spec.

## Where to find things
| Question | File |
|---|---|
| Why does it exist, who uses it, and what do the words mean? | docs/PRODUCT.md |
| Why does the platform hold the deposit? | docs/decisions/ADR-001-platform-holds-deposit.md |
| When is the owner paid? | docs/decisions/ADR-003-pay-owner-at-end-of-period.md (it replaced docs/decisions/ADR-002-pay-owner-after-return.md) |
| What if one side does not answer? | docs/decisions/ADR-004-silence-is-not-proof.md |
| Why Python, and why no login? | docs/decisions/ADR-005-front-back-python.md |
| When does the rental start, and what if the pickup does not happen? | docs/decisions/ADR-006-rental-starts-at-pickup.md |
| Why does a complaint not close the rental, and when does the deposit move? | docs/decisions/ADR-007-complaints-do-not-close-the-rental.md |
| What if the borrower has the book but does not agree with its description? | docs/decisions/ADR-008-having-the-book-is-not-agreeing.md |
| Who can see a complaint? | docs/decisions/ADR-009-complaints-are-private.md |
| What are the rules for renting and returning? | specs/001-rent-and-return.md |
| What are the rules for complaints and reviews? | specs/002-complaints-and-review.md |
| How do we test them? | tests/tests-001.md and tests/tests-002.md |
| How is it built, and how do we add a feature? | docs/ARCHITECTURE.md |
| How do the pages look? | docs/DESIGN.md |
| What do the rules say about one rental case? | .claude/skills/check-rental-rules/SKILL.md |
| Did we test this brain? | EVIDENCE.md |
| What is done and what is next? | STATUS.md, loaded below |

@STATUS.md
