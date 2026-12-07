# Client routines (unattended Claude runs)

A routine is a scheduled, headless Claude Code session that does one client job end to end:
it checks out this repo fresh, follows a runbook, writes its output where a human reviews it,
records the run in git, and alerts Slack only when something needs attention. Run them as
Claude Code cloud routines (scheduled cloud agents, no laptop needed) or from cron with
`claude -p` (see `scheduling.md`).

Examples in this repo:

| Routine | Runbook | Cadence |
|---------|---------|---------|
| Search autopilot (SEO + AEO team for a client website) | `automations/search-autopilot/RUN.md` (lives in the website repo as `seo/`) | daily |
| Recently-funded accounts for a client | `accounts/acme-analytics/workflows/daily-funding-routine.md` | daily, with a weekly job caught up when due |
| Morning outreach brief | `automations/outreach-harness/` | weekdays |

## The five rules that make a routine safe to leave alone

1. **The runbook is the only memory.** Each run starts with no context. Everything it needs is
   in the runbook, the client's `CLAUDE.md`, and state committed by earlier runs. Put rulings
   the client gave ("keep mixed-location founders, drop the excluded-country ones") in the
   runbook with the date, so the next run applies them.
2. **State lives in git (or the output sheet), never on disk.** The run tracker writes
   `accounts/<client>/runs/` (`history.jsonl`, `state.json`, `STATUS.md`) and pushes it with
   `--push`. The next run reads its window from the last `ok` run, so a failed day is
   re-covered automatically.
3. **Output goes to a review surface, never to prospects.** A sheet tab, a PR, a draft
   campaign. A human approves before anything is sent, uploaded or published. Write that
   rule into the runbook in plain words.
4. **Spend has a ceiling and a free preflight.** Check keys and remaining quota before the
   first paid call (`run_tracker.py preflight-apify`). A revoked key or exhausted plan should
   cost nothing and alert once, not burn a day's budget on failures.
5. **Failures are loud, success is quiet.** `run_tracker.py record --status error|partial`
   alerts on the first failure, a change of error type, every third failure in a row, and
   recovery. `check-stale` alerts when a job stops running at all. Nobody reads a daily
   "all good" message for long.

## Runbook template

Copy into `accounts/<client>/workflows/<job>-routine.md`:

```markdown
# <Client>: <job> (routine)

Runs unattended as a scheduled Claude Code session. <One sentence on what it finds and
where it puts it.> **Nothing is sent to any prospect.** <Who> reviews and approves.

| | |
|---|---|
| Schedule | daily 09:00 <timezone> (`0 9 * * *` UTC-adjusted) |
| Output | <sheet / tab naming / PR / draft campaign> |
| Run state | `accounts/<client>/runs/` (written by the run tracker) |
| Alerts | Slack, automatic via the run tracker |
| Env | <KEY_NAMES only, never values> |

## Every run
1. `git pull --rebase`, then `python3 automations/run-tracker/run_tracker.py status --client <client>`;
   copy any FAILING / PARTIAL / STALE line into this run's notes.
2. Window = day after the last `ok` run's window end, through today (cap at 30 days and say so).
3. <The job, step by step, with exact commands and the filters / rulings to apply.>
4. Dedupe against everything already in the output (all tabs), by cleaned domain and normalized name.
5. Write the output. Never edit or delete earlier tabs or rows.
6. Record the run, ok or not:
   `python3 automations/run-tracker/run_tracker.py record --client <client> --job <job> --status ok --window <start> <end> --rows <n> --notes "<summary>" --push`
7. `python3 automations/run-tracker/run_tracker.py check-stale --client <client>`

## Rules
- Never invent a person, company or fact. Every row comes from a tool result.
- Never print or store secrets.
- No em dashes in anything you write.
- If a tool fails twice, record `--status partial` or `error` with the reason and stop.
```

## Scheduling a routine

- **Cloud:** create a scheduled task in Claude Code (`/schedule`), point it at this repo, and
  give it the prompt `Read accounts/<client>/workflows/<job>-routine.md and do today's run.`
  Add the env vars the runbook lists to the cloud environment, and allow it to push.
- **cron:** `cd /path/to/martech-os && claude -p "Read accounts/<client>/workflows/<job>-routine.md and do today's run."`
- Add `"<client>/<job>": <days>` to `automations/run-tracker/cadence.json` so `check-stale` knows
  when the job is late.

## Self-healing patterns worth copying

- **Catch up weekly jobs from the daily routine.** After its own job, the daily routine runs
  `run_tracker.py due --client <c> --job <weekly_job> --every-days 7` and does the weekly job if
  it prints `DUE` (7 days since the last ok run, or the last run failed or was partial). A
  failed weekly run is retried the next morning instead of a week later.
- **Resume, don't restart.** Long jobs commit progress per batch; exit code 3 means partial,
  and the next run picks up the unfinished batches.
- **Queue before you buy.** For engagement data (reactions, comments), queue items and buy
  them once they have matured (for example, two days old), oldest first, within a daily budget.
- **Rotate inputs.** When a daily budget cap means the job cannot cover every keyword, shift
  the starting keyword each day so none is starved.
- **Retry blanks.** Rows that came back without a decision maker are retried on later runs
  for a fixed number of days; new profiles and press appear after an announcement.
