---
name: content-batch
description: Produce a batch of LinkedIn or X posts for one client from their brand file and what insights.md says is working, saved as DRAFT files in the client folder. Usage - /content-batch <client-slug> <linkedin|x> <count> [topic or source material]. Use for weekly or monthly content production.
---

# Content Batch

## Load (in order)
1. `accounts/<client>/CLAUDE.md`: voice, POV, hook style, CTA style, topics to cover and avoid
2. `accounts/<client>/context/insights.md`: what is working (hooks, topics, formats) and what is not
3. `accounts/<client>/context/framework.md`: content pillars
4. The last 10 files in `accounts/<client>/content/<channel>/`: avoid repeating topics or hooks
5. Templates: `agency/templates/linkedin-post.md` or `agency/templates/x-thread.md`
6. Any source material the user gave (call notes, a blog post, a customer story)

If the user did not give topics, propose a mix across the pillars, weighted toward what
`insights.md` says works, and confirm before writing.

## Write
- One file per post: `accounts/<client>/content/<channel>/YYYY-MM-DD_<topic-slug>_DRAFT.md`
  with the template's frontmatter (`status: DRAFT`, suggested publish date, author).
- Spread suggested publish dates over the client's posting days.
- Each post: a hook that stands alone, one idea, a CTA in the client's style.
- Self-check every post against the client's banned words and Hard Rules before saving.
- Never invent customer names, numbers or quotes. Use `[NEED: ...]` for missing proof.
- No em dashes (unless the client's copy rules say otherwise).

## Output
A table: date, topic, hook (first line), pillar, file path. Note which posts reuse a
proven pattern from `insights.md` and which test something new. Remind the user of the
pipeline: DRAFT → REVIEW → APPROVED → PUBLISHED (`agency/sops/content-creation-workflow.md`).
