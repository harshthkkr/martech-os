# Writing a Skill

A skill is a folder in `.claude/skills/<name>/` with a `SKILL.md`. Claude Code loads every
skill in the repo automatically; the `description` decides when Claude reaches for it.

```markdown
---
name: landing-page-update
description: Update a client's landing page copy from an approved brief, as a reviewable diff. Usage - /landing-page-update <client> <page>. Use when the user asks to change, refresh or A/B a landing page.
---

# Landing Page Update
...
```

## The conventions that make skills in this repo work together

1. **Say what to load, in order.** Start from `accounts/<client>/CLAUDE.md`, then only the
   context files the task needs. Name exact paths.
2. **Say where output goes.** A fixed path and filename pattern
   (`accounts/<client>/content/linkedin/YYYY-MM-DD_<slug>_DRAFT.md`). Outputs are drafts.
3. **Write the gates down.** List what the skill must never do without an explicit yes:
   send, publish, upload, change a live campaign, spend credits. If the client approves
   everything, the skill prepares a package in `campaigns/client-review/` and stops.
4. **Separate numbers from judgment.** If the task needs metrics, get them from a script or
   an API response, not from the model. The skill interprets.
5. **Never invent.** Customers, numbers, quotes, contacts: if it is not in a file or the
   user's message, mark it `[NEED: ...]`.
6. **Close the loop.** End with what to update: `status.md` when something shipped, a
   proposed `insights.md` change when something was learned.
7. **Keep it short.** A skill is a checklist for a capable colleague, not a tutorial.
   Most skills here are under 80 lines.

## When to add code instead

If a step is the same every time and produces numbers (fetch metrics, dedupe a list, verify a
domain), write a script in `automations/` or `accounts/<client>/automations/` and have the
skill call it. Scripts are testable and cheap; the model is better spent on judgment.

## Testing a skill

- Run it on `acme-analytics` first. The example client exists for this.
- Check the output against the skill's own rules (paths, tags, gates, banned phrases).
- For skills that run headless (`claude -p "/<skill> ..."`), restrict tools with
  `--allowedTools` to what the skill needs.
