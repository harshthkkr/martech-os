---
name: weekly-report
description: Write a client-ready weekly update from the week's outreach briefs, content files and status.md, then propose updates to insights.md (the learning flywheel). Usage - /weekly-report <client-slug> [week, e.g. 2026-W49]. Use at the end of each week or when the user asks for a client update.
---

# Weekly Report

## Load
1. `accounts/<client>/CLAUDE.md`, `status.md`, `loop-state.yaml` (lead ledger, experiments)
2. This week's `accounts/<client>/reports/daily/*-brief.md` and `*-metrics.json` (if the harness runs for this client)
3. Content published this week: `content/**/*_PUBLISHED.md` (and any engagement noted in them)
4. `context/insights.md` (to compare against)
5. Template: "Weekly Update Template" in `accounts/<client>/reports/README.md`

## Write `accounts/<client>/reports/YYYY-WW_weekly-update.md`
- **Headline:** one sentence on the week (KPI vs target, from the lead ledger, not platform tags).
- **Published:** content and campaigns that went live.
- **Performance:** the numbers that matter for this client, week over week. Only numbers from the files you loaded.
- **What worked / what to improve:** 2-3 bullets each, with the evidence.
- **Experiments:** status and verdicts (one variable each).
- **Next week:** 3-5 concrete actions.
- Tag `[DRAFT]`. Client-facing tone: plain, specific, no internal jargon (no "HARVEST", "gate").

## Then propose the flywheel update
Write a `[REVIEW]` block at the end of the report: the exact lines you would add or change
in `context/insights.md` (new proven angle, dead angle, ICP refinement, new objection).
Apply it to `insights.md` only after the user approves.

## Rules
- Never invent or round up numbers. If data is missing, say what is missing.
- No em dashes. Nothing is sent to the client by you: the user sends it.
