#!/usr/bin/env bash
# Cron entrypoint for the morning outreach harness.
# Example crontab (8:15 every day):
#   15 8 * * * /path/to/martech-os/automations/outreach-harness/run_all.sh >> /path/to/martech-os/automations/outreach-harness/run.log 2>&1
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
cd "$(dirname "$0")"
echo "=== harness run $(date '+%Y-%m-%d %H:%M:%S') ==="
python3 -m harness.run --all
