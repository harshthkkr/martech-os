# SOP: Daily Operations

The unattended jobs do the checking; people do the deciding.

## Every morning (automatic)
| Time | Job | Output |
|------|-----|--------|
| 08:00 | Meeting actions (`automations/meeting-actions/main.py`) | New action items from yesterday's recorded calls, per client; overdue nudge in Slack |
| 08:15 | Outreach harness (`automations/outreach-harness/run_all.sh`) | Per-client brief + action items in `reports/daily/`, Slack digest |
| 08:45 | Hiring signals (`automations/hiring-signals/main.py`) | New-business leads: companies hiring GTM/content roles |

Schedules are examples; see `docs/scheduling.md`.

## Every morning (you, 20-30 minutes)
1. Read the Slack digest. Replies first, always.
2. For each client with items: `/outreach-actions <client>` in Claude Code. Approve, edit, skip or dismiss each item.
3. `/meeting-actions` for anything due today.
4. Anything that needs the client goes out as a review package, never as a direct change.

## Fridays
- The harness adds a LEARN item: run the learn pass in `/outreach-actions`, approve the insights diff.
- `/weekly-report <client>` for each active client.

## When something breaks
- A failed fetch shows up as a BLOCKED item in the brief and the digest.
- Scheduled jobs that use `automations/run-tracker/` keep `accounts/<client>/runs/STATUS.md` current and alert in Slack on a new failure or a recovery.
