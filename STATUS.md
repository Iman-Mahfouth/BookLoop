# STATUS: BookLoop

Date: 2026-12-29

## Done
- Product page: docs/PRODUCT.md
- Decisions: ADR-001 to ADR-009. ADR-003 replaced ADR-002. ADR-007 and ADR-008 changed small parts of ADR-001, ADR-004 and ADR-006.
- Specs 001 and 002. Their tests are in tests/.
- Architecture plan, with the file map: docs/ARCHITECTURE.md
- Design of the pages: docs/DESIGN.md
- Skill: .claude/skills/check-rental-rules/SKILL.md, tried once in a new session
- Front page: CLAUDE.md. /memory shows that it loads with STATUS.md.
- Before the changes of 2026-12-28: website code and page for spec 001. All the tests in tests/tests-001.md passed on Iman's computer, and Iman tried the website.
- Before the changes of 2026-12-28: website code and admin page for spec 002. All the tests in tests/tests-002.md passed on Iman's computer, and the tests of spec 001 passed again. Iman tried the admin page and found two problems. Both are fixed: the admin can share the deposit for the type Other, and everyone sees what the admin wrote.
- Brain tests: the stranger test before and after, two trap tests, the AC3 trace and the brain review. After ADR-006 we repeated all of them except the test before. After the website was finished, we repeated them a third time. After ADR-007 to ADR-009 we repeated them a fourth time. The first three brain reviews of this round found 5 small differences between files, and they are fixed. The last review found no problems. The results are in EVIDENCE.md.
- New rules of 2026-12-28 (ADR-007 to ADR-009, and AC50 to AC80), approved by Iman: the brain, the tests, the code and the pages. This includes Iman's condition on R24: no decision while a question from the admin is open. All 171 tests passed on Iman's computer. Iman tried the website before this last condition. The version before these rules is commit 9e8cd67.

## In progress
- Nothing now.

## Next
1. Spec 003: listing a book and rental requests. Not before Iman approves it.

## Blocked / waiting
- Nothing now.

## Open questions
- None now.
