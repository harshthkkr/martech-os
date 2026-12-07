# Hiring Signals (agency lead gen)

A company posting "we're hiring a founding marketer" or "looking for a GTM engineer" has a
budget and a problem today. This job finds those posts on LinkedIn and X every morning and
sends the new ones to Slack.

```
Apify: LinkedIn post search + X search (last ~24h)
  → role patterns (GTM engineer, growth, content, demand gen, founding marketer, ...)
  → hiring-intent patterns ("we're hiring", "looking for", "join our team")
  → drop job seekers (#opentowork) and on-site roles outside your home region
  → keep B2B companies only (optional filter)
  → dedupe against previous runs (seen_posts.json) → Slack digest
```

## Setup

1. `.env` in this folder (copy `.env.example`): `APIFY_API_TOKEN`, and for Slack `SLACK_BOT_TOKEN`
   and `HIRING_SIGNALS_CHANNEL_ID`. Without Slack settings, leads print to the terminal.
2. Edit `config.yaml`: the roles you sell into, search queries, exclusion patterns, and your
   home region (on-site roles there are kept, and get a pin in the digest).
3. Try it: `python3 main.py --dry-run --max-posts 5 --max-tweets 20`

## Flags

```
--dry-run          print, do not post or save state
--skip-linkedin    X only
--skip-x           LinkedIn only
--max-posts N      LinkedIn posts per query (default 10)
--max-tweets N     tweets per run (default 100)
--posted-limit     LinkedIn recency window (default 24h)
--hours N          X recency window in hours (default 26)
--no-b2b-filter    keep B2C companies too
```

## Cost

Apify bills per result. Keep queries few and plain (single keywords beat long boolean strings),
start with small `--max-*` values, and check the run cost in the Apify console before raising them.
