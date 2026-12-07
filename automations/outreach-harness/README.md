# Outreach Harness

Every morning, for every enabled client: pull LinkedIn (HeyReach) and email (Instantly)
numbers, run fixed rules, write a brief with typed action items, add a short Claude analysis,
and post one Slack digest. Read-only: it proposes; `/outreach-actions` executes with approval.

## Try it (no keys)

```bash
python3 -m pip install -r requirements.txt
python3 -m harness.run --client acme-analytics --no-claude --no-slack
cat ../../accounts/acme-analytics/reports/daily/*-brief.md
```

`acme-analytics` has `demo: true`, so it runs on built-in sample data (`harness/demo.py`) with
problems planted in it: a campaign nearly out of leads, a list with 22% acceptance, an opener
with a 9% reply rate, an em dash in live copy, empty personalization variables, dedup flags
off, a bouncing email list. Use `--demo` to force sample data for any client.

## Outputs (per client, per day)

| File | What |
|------|------|
| `accounts/<client>/reports/daily/<date>-metrics.json` | Raw platform numbers + derived metrics |
| `accounts/<client>/reports/daily/<date>-actions.json` | Typed action items (type, severity, gate, trigger, proposal) |
| `accounts/<client>/reports/daily/<date>-brief.md` | The readable brief; Stage B analysis appended at the end |

Re-running the same day is a no-op unless you pass `--force`. The Slack digest is sent once a
day (`--force-slack` to resend).

## Flags

```
python3 -m harness.run --all                 every enabled client in clients.yaml
python3 -m harness.run --client <slug>       one client
  --no-claude     skip the Stage B analysis (claude -p "/outreach-brief ...")
  --no-slack      do not post the digest
  --force         rebuild today's files
  --force-slack   resend today's digest
  --demo          sample data, no API calls
```

`run_all.sh` is the cron entry point (`--all`, with PATH set for cron).

## Add a real client

1. Keys in `accounts/<slug>/.env`:
   ```
   HEYREACH_API_KEY=...
   INSTANTLY_API_KEY=...
   ```
2. A block in `clients.yaml` (copy the commented example): `channels`, `motion`
   (`volume` or `quality_first`), and any guardrail or KPI overrides. Leave `demo` off.
3. Run once with `--client <slug> --no-claude --no-slack` and compare the brief to the platform UI.
4. Set `enabled: true`. Slack: `SLACK_BOT_TOKEN` and `SLACK_OUTREACH_CHANNEL_ID` in the repo-root `.env`.

## Rules (what can fire)

| Type | Fires when |
|------|-----------|
| `HARVEST` | Replies came in yesterday |
| `PACING` | Leads this week below the midweek / Friday floor (KPI from `loop-state.yaml` ledger) |
| `REFILL` | Runway under `min_days_of_approved_leads` at the planned pace, or a campaign is low or empty |
| `LEAD-QUALITY` | LinkedIn: enough invites but acceptance under the floor |
| `MESSAGING` | LinkedIn: good acceptance, low replies. Email: reply rate under `min_email_reply_rate` after `min_sends_for_verdict` sends |
| `AUDIT` | Banned phrases in live copy, empty custom variables, steps with no fallback |
| `SEAT-SAFETY` | Nothing sent on a weekday with live campaigns (3 weekdays for quality-first clients), invite cap breached, accept-rate floor, dedup flags off |
| `DELIVERABILITY` | Bounce rate over `max_bounce_rate`, or a campaign stopped by the platform |
| `LEARN` | Fridays: weekly learn pass |
| `BLOCKED` | A fetch failed, or a proposal has sat open 7+ days |

Thresholds live in `clients.yaml` `defaults` and can be overridden per client.
Every item carries a gate: `OPERATOR`, `CLIENT_APPROVAL` (when `client_approval_required: true`)
or `INFO`.

## Layout

```
harness/
  run.py            entry point
  config.py         clients.yaml + per-client .env loading
  adapters/         heyreach.py, instantly.py (read-only API clients)
  fetch_metrics.py  platform data → snapshot
  compute.py        derived metrics (pure functions)
  rules.py          snapshot + loop-state → action items
  brief.py          Stage A markdown
  brief_runner.py   Stage B: claude -p "/outreach-brief", best-effort
  slack_digest.py   one message per morning, built from actions.json
  demo.py           deterministic sample data
```

Adding a channel (Smartlead, lemlist, a CRM): see "Adding a channel adapter" in
[docs/architecture.md](../../docs/architecture.md).
