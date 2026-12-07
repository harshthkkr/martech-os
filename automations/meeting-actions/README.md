# Meeting Actions

Turns recorded meetings into a queue of action items, filed under the right client, that you
work through in Claude Code with `/meeting-actions`.

```
Fathom (new recordings) → match client (invitee domain, then title) → summary + transcript
  → claude -p extraction (JSON schema, no tools) → queue (state/queue.json, file-locked)
  → meeting note in accounts/<client>/reports/meetings/ → Slack nudge for overdue items
```

If the Claude CLI is unavailable, items fall back to the "Next Steps" list from Fathom's summary.

## Setup

1. `FATHOM_API_KEY` in the repo-root `.env` (optional for Slack: `SLACK_BOT_TOKEN`, `SLACK_TODO_CHANNEL_ID`).
2. Edit `config.yaml`: `agency_name`, your `team` (names and aliases, so "ours" vs "waiting"
   is right), and each client's email `domains` and `title_keywords`.
3. First run, without writing anything:
   ```bash
   python3 main.py --dry-run
   ```
4. Then `python3 main.py` (daily via cron, see `docs/scheduling.md`).

## Flags

```
python3 main.py                      new recordings since the last run (first run: lookback_days)
  --since YYYY-MM-DD                 override the start date
  --reprocess <recording_id>         extract one meeting again
  --no-claude                        use Fathom's Next Steps only
  --no-slack                         skip the overdue nudge
  --dry-run                          print items, write nothing
```

## Working the queue

In Claude Code: `/meeting-actions` (or `/meeting-actions <client>`). Under the hood the skill uses:

```
python3 automations/meeting-actions/queue_cli.py list [--client <slug>] [--waiting] [--all]
python3 automations/meeting-actions/queue_cli.py show <id>
python3 automations/meeting-actions/queue_cli.py set <id> done "what was produced"
python3 automations/meeting-actions/queue_cli.py add <client> <owner> "<task>"
```

Statuses: `open`, `in_progress`, `done`, `skipped`, `dismissed`, `waiting` (owned by someone outside the team).

`state/` (queue, transcripts, run marker) is gitignored: it can hold client conversation content.
