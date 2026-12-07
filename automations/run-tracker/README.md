# Run Tracker

Scheduled jobs fail quietly: an expired key, an exhausted quota, a scraper that returns zero
rows for a week. The run tracker gives any job a history, a status page and alerts, all stored
in git next to the client.

- `accounts/<client>/runs/history.jsonl`: one line per run (status, window, rows, cost, error)
- `accounts/<client>/runs/STATUS.md`: last run per job, last success, streaks, stale jobs
- Slack alert on a new failure, a change in failure, and recovery (not on every failure)
- Error classes with a fix hint: `auth`, `quota`, `config`, `transient`

## Use from Python

```python
import sys; sys.path.insert(0, "automations/run-tracker")
from run_tracker import Run

with Run("acme-analytics", "weekly_signals", window=("2026-12-01", "2026-12-07")) as run:
    rows = do_the_work()
    run.rows = len(rows)
    run.cost_usd = 0.42
# an exception inside the block is classified, recorded and alerted, then re-raised
```

## Use from the shell

```bash
python3 run_tracker.py status --client acme-analytics
python3 run_tracker.py due --client acme-analytics --job weekly_signals --every-days 7
python3 run_tracker.py record --client acme-analytics --job weekly_signals --status ok --rows 120
python3 run_tracker.py check-stale --client acme-analytics
python3 run_tracker.py preflight-apify --client acme-analytics --job weekly_signals --est-usd 1.50
```

`--push` commits and pushes the run files (for cloud runners). Locally, runs are written but
never pushed automatically.

## Config

- `cadence.json`: expected cadence per `client/job` (in days), used by `check-stale`.
- `ROUTINE_ALERTS_CHANNEL_ID` + `SLACK_BOT_TOKEN` in `.env` for alerts. Without them, alerts print.
- `RUN_TRACKER_NO_GIT=1` disables git operations (tests, CI).
