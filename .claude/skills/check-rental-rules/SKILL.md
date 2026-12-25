---
name: check-rental-rules
description: Checks a BookLoop rental case against the project rules and reports which rules apply, what breaks them, and what is missing. Use it when someone describes a rental, a late return, a complaint or a review and asks what the rules say.
---

# Check rental rules

Input: a short story about one rental, for example the amounts, the dates, the return report and any complaint.

## Steps
1. Read specs/001-rent-and-return.md, specs/002-complaints-and-review.md and the glossary in docs/PRODUCT.md. If a rule points to an ADR, read that ADR too.
2. List the facts from the story. Do not add facts that are not there.
3. Find the rules that apply. If the story has dates, count the time from the rules and show the count.
4. Compare the facts with each rule. Note anything that breaks a rule, and any two facts or rules that disagree.
5. Note what is missing: information that the story does not give, or a case that no rule covers.
6. Answer in the format below.

## Output
Use these four headings, in this order. If a part is empty, write "None".
- **Rules that apply:** the rule ID, its file, and why it applies here.
- **Violations or conflicts:** a fact that breaks a rule (violation), or two facts or rules that disagree (conflict). Give the rule ID.
- **Missing information or rules:** what the story does not say and we need to ask for. If no rule covers the case, write "No rule covers this" and the question for Iman.
- **Next step:** what the rules allow now, and who does it.

## Limits
- Never invent a fact or a rule. Never guess a missing date or amount.
- Never decide a review. The admin decides (R9 in spec 002).
- Do not change any file.
