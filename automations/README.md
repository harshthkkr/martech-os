# Automations

Unattended jobs that check, collect and propose. None of them sends, publishes or changes a
campaign: execution happens in Claude Code, with approval, through the skills.

| Job | What it does | Needs | Skill that acts on it |
|-----|--------------|-------|-----------------------|
| [outreach-harness](outreach-harness/) | Per-client LinkedIn + email metrics → rules → morning brief + action items → Slack digest | HeyReach and/or Instantly keys per client (or demo mode) | `/outreach-actions`, `/outreach-brief` |
| [meeting-actions](meeting-actions/) | Recorded meetings → action items per client → queue | Fathom API key | `/meeting-actions` |
| [hiring-signals](hiring-signals/) | Agency new business: companies posting that they are hiring GTM or content roles | Apify token | (you, from the Slack digest) |
| [run-tracker](run-tracker/) | Run history, failure classes and alerts for any scheduled job | nothing (Slack optional) | |

Install everything once from the repo root: `python3 -m pip install -r requirements.txt`.
Schedules: [docs/scheduling.md](../docs/scheduling.md). Design: [docs/architecture.md](../docs/architecture.md).

## Secrets
- Per-client platform keys: `accounts/<client>/.env` (one file per client, never shared).
- Agency-level keys (Slack, Fathom, Apify): the repo-root `.env` (see `.env.example`).
- `.env` files are gitignored. Never put a key in YAML or markdown.
