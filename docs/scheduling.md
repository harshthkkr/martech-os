# Scheduling

Every job is a plain command, so any scheduler works. Times below are examples.

## cron (macOS / Linux)

`crontab -e`, then (replace `/path/to/martech-os`):

```cron
# Meeting action items from yesterday's recordings
0 8 * * *   cd /path/to/martech-os/automations/meeting-actions && python3 main.py >> run.log 2>&1
# Morning outreach brief for every enabled client
15 8 * * *  /path/to/martech-os/automations/outreach-harness/run_all.sh >> /path/to/martech-os/automations/outreach-harness/run.log 2>&1
# Agency lead gen: companies hiring GTM / content roles
45 8 * * *  cd /path/to/martech-os/automations/hiring-signals && python3 main.py >> run.log 2>&1
```

cron runs with a minimal `PATH`. `run_all.sh` adds Homebrew and `~/.local/bin`; for the
other jobs use full paths (`which python3`) if needed.

## Headless Claude in scheduled jobs

Two jobs call `claude -p` (the outreach brief's Stage B, and meeting extraction). Both are
best-effort: if the CLI is missing or not signed in, the brief is still written and meeting
items fall back to the raw "Next Steps" list.

Check it works from a non-interactive shell before relying on it:

```bash
env -i HOME="$HOME" PATH="/usr/bin:/bin:/opt/homebrew/bin:$HOME/.local/bin" claude -p "say ok"
```

## Laptop asleep?

cron does not run while the machine sleeps. Options: a small always-on box (any Linux VM),
`launchd` with `StartCalendarInterval` on macOS (runs at the next wake), or a cloud scheduler
that checks out the repo. If you run in the cloud, wrap jobs with `automations/run-tracker/`
so run history and failures are committed back to the repo and alerted in Slack.

## Tracking unattended runs

```python
import sys; sys.path.insert(0, "automations/run-tracker")
from run_tracker import Run

with Run("acme-analytics", "weekly_signals", window=("2026-12-01", "2026-12-07")) as run:
    rows = do_the_work()
    run.rows = len(rows)
```

Failures are classified (auth, quota, config, transient) and alerted once, on change, and
on recovery. Add each job's cadence to `automations/run-tracker/cadence.json` so
`check-stale` notices when a job silently stops.
