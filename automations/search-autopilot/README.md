# Search autopilot (SEO + AEO agent team)

A team of Claude agents that works on a website's Google and AI-answer visibility (ChatGPT,
Perplexity, Google AI Overviews) once a day. It measures, picks at most three changes backed by
evidence, drafts them, has an independent checker review every diff, ships small fixes through
pull requests (or only proposes them in test mode), scores every change after 14 and 28 days,
and keeps a playbook of what actually worked on this site.

It lives in the website's own repo, in a `seo/` folder that is never deployed. One run is one
headless Claude session following `RUN.md`.

```
Scout (Search Console, analytics, site health from the repo, index status)
  → Answer tracker (Mon/Thu: do AI answers name us? which sites do they cite?)
  → Strategist (≤3 actions, evidence first, 14-day rule, season deadlines)
  → Editor (small fix) / Writer (new guide, always a PR for a human)
  → Checker (separate sub-agent, sees only the diff: scope, truth, voice, mechanics)
  → publish (live mode: PR + merge for small fixes; dry-run: a patch in proposals/)
  → Outreach (Mon: drafts for a human to post; never posts)
  → Coach (Sun: scores experiments, rewrites the playbook)
  → Reporter (always last: log + one plain-words Slack message)
```

## Why it is safe to leave running

- **Dry-run first.** In `dry-run` nothing touches the live site; every change is a patch in `proposals/`.
- **Two kinds of commit, never mixed.** State commits only touch `seo/`. Website commits go through
  pull requests; new pages and rewrites are never merged by the agents.
- **An allow-list and a deny-list.** Only files in `config.auto_publish_paths` can change automatically;
  `config.never_touch_paths` (legal pages, analytics, robots.txt, ...) can never change.
- **An independent checker.** It never sees the author's reasoning, only the diff. Any failure blocks.
- **No invented facts.** Every claim must already be on the site or have a source opened that day.
- **A data budget.** Paid calls are logged in `state/spend-ledger.json` and capped per call and per month.
- **One change per page, then wait 14 days.** Otherwise nothing can be learned.
- **A kill switch.** An empty `PAUSE` file stops the next run.

## Install on a website

1. Copy this folder into the website repo as `seo/`, and add `seo/` to the deploy ignore file
   (`.vercelignore`, `.netlifyignore`, or your build's exclude list). Keep the repo private: the
   folder holds your metrics.
2. `cp config.example.json config.json` and fill it in (or run `/search-autopilot-setup` from this
   workspace, which interviews you and seeds the files).
3. Seed `state/keywords.json` (the phrases each page should own) and `state/prompts.json` (up to 30
   questions a real person might ask an AI assistant in your category) from the `.example` files.
4. Connect the data: Search Console and analytics (free), plus optional paid SERP and AI-answer
   checks. Any connector works; name the tools in `config.data_tools`.
5. Run it once by hand from the website repo, in dry-run:
   `claude -p "Read seo/RUN.md and do today's run."`
6. Schedule it daily (a Claude Code cloud routine, or cron; see `docs/scheduling.md` and
   `docs/routines.md`). Read the log for a week, then switch `mode` to `live`.

## Owner controls

| I want to... | Do this |
|---|---|
| Stop everything | Add an empty file `seo/PAUSE`. Delete it to resume. |
| Let small fixes go live | `"mode": "live"` in `config.json` |
| Go back to test mode | `"mode": "dry-run"` |
| Undo a change | Revert its pull request |
| Change the data budget | `budget.monthly_cap_usd` in `config.json` |
| See what happened on a day | `log/YYYY-MM-DD.md` |
| See what the team has learned | `playbook.md` |
| Give the team a photo, number or story it asked for | Reply to the ask in Slack, or add it and mark it `received` in `asks.md` |

## Files

| File | What |
|------|------|
| `RUN.md` | The lead's daily script and the hard rules no agent may break |
| `agents/*.md` | One instruction file per role |
| `config.json` | Mode, limits, budget, allowed and forbidden paths, seasons, reporting rules |
| `playbook.md` | Proven lessons (two or more experiments each); only the Coach edits it |
| `backlog.md` | Ideas with their evidence; the Strategist ranks them |
| `experiments.md` | Every change, with its baseline and 14 and 28-day results |
| `asks.md` | Real material only a human can give (photos, numbers, stories, decisions) |
| `state/` | Daily metrics, AI-answer checks, tracked keywords and prompts, spend ledger |
| `proposals/`, `log/`, `outreach/` | Dry-run patches, daily logs, weekly outreach drafts |

The team was first built for a consumer app's marketing site, where it ran daily in a Claude Code
cloud routine: it shipped title, FAQ and internal-link fixes through pull requests, drafted new
guides for approval, and tracked whether ChatGPT named the product.
