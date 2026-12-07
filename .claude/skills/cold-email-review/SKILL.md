---
name: cold-email-review
description: Grade cold email (or LinkedIn outreach) copy against the agency checklist in agency/templates/cold-email.md plus the client's own copy rules, then rewrite it. Usage - /cold-email-review [client-slug] then paste the copy or point to a file. Use before any sequence ships, when reply rates are low, or when the morning brief raises a MESSAGING item.
---

# Cold Email Review

## Load
1. `agency/templates/cold-email.md`: the 6-question checklist, 10 levers, craft rules
2. If a client is given: `accounts/<client>/context/copy_rules.md` (wins where stricter),
   `CLAUDE.md` voice, `context/icp.md`, `context/insights.md` (proven angles)
3. Banned phrases from `automations/outreach-harness/clients.yaml` (`copy_rules.banned_phrases`)

## Grade (per email in the sequence)
| # | Question | Pass / Fail | Evidence (quote the line) |
|---|----------|-------------|---------------------------|
| 1 | Why them? | | |
| 2 | Why now? | | |
| 3 | Relevant social proof? (or rightly omitted) | | |
| 4 | Proof we actually looked? | | |
| 5 | Cost / risk of saying yes handled? | | |
| 6 | CTA worth taking on its own? | | |

Then:
- **Levers pulled:** list them. **Levers available but unused:** list the 1-2 that fit.
- **Mechanics:** word count, reading time, one goal per email, ask on its own line, subject line.
- **Rule breaks:** banned words, em dashes, spam triggers, client hard rules. Each one is a must-fix.
- **Personalization check:** every variable has a source and a fallback; no "I saw your website".

## Rewrite
Give one rewritten version that fixes every must-fix and pulls at most 2 more levers.
Keep the original offer unless the user asks for a new one. Never invent a signal,
customer name or number: mark missing proof as `[NEED: ...]`.

## Output
The grade table, the rewrite, and a one-line "what to test next" (one variable).
Tag the rewrite `[DRAFT]`. If it is for a live campaign, it still needs approval of the
exact text before anyone uploads it.
