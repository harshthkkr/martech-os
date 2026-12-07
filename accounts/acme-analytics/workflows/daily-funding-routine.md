# Acme Analytics: recently funded accounts (routine)

Runs unattended every morning as a scheduled Claude Code session. It finds B2B SaaS companies
in the ICP that announced a funding round since the last run, finds up to three decision makers
at each, and appends them to the review sheet. **Nothing is sent to any prospect and nothing is
uploaded to a campaign.** The account owner reviews the sheet and approves uploads.

Fictional example client: the pattern is real, the names and IDs are placeholders.

| | |
|---|---|
| Schedule | daily 08:30 US Central |
| Output | Google Sheet "Acme: recently funded" (id in the routine's env), one tab per week (`Dec 7 - Dec 13`) |
| Run state | `accounts/acme-analytics/runs/` (run tracker) |
| Alerts | Slack, automatic via the run tracker |
| Env | `FUNDING_SHEET_ID`, data-provider keys, `SLACK_BOT_TOKEN`, `ROUTINE_ALERTS_CHANNEL_ID` |

Also catches up the weekly job `weekly_signals` when it is due (see step 7).

## Every run

1. `git pull --rebase`, then
   `python3 automations/run-tracker/run_tracker.py status --client acme-analytics`.
   Copy any FAILING / PARTIAL / STALE line into this run's notes.
2. **Window:** the day after the last `ok` run's window end, through today. If that is more than
   30 days, cap it at 30 and say so in the notes.
3. **Find rounds** announced in the window: B2B SaaS, US or Canada, 50-500 employees, seed to
   Series C, $2M-$60M (ICP in `../CLAUDE.md` and `../context/framework.md`). Use the free source
   first; one paid search at most per run.
4. **Judge each company** against the ICP. Keep product companies only; drop agencies, services
   firms, hardware and anything already a customer or in an open deal. List borderline ones in the
   notes with one line on why.
5. **Find decision makers:** Head of Product, VP Product, CPO, VP Data, Head of Analytics. At most
   three per company. Confirm each person's current employer from a live profile; drop anyone
   whose current role is elsewhere. If none is verified, add the company row with the person
   columns blank and note "no DM found"; retry those rows on later runs for 7 days.
6. **Dedupe and append.** Read every tab of the sheet; skip a company already present (cleaned
   domain, or normalized name). Create this week's tab by duplicating the latest weekly tab and
   clearing the rows below the header if it does not exist. Never edit or delete older tabs.
7. **Weekly catch-up:**
   `python3 automations/run-tracker/run_tracker.py due --client acme-analytics --job weekly_signals --every-days 7`.
   If it prints `DUE`, run the weekly signals job as its own runbook describes, and record it separately.
8. **Record the run**, ok or not:
   ```
   python3 automations/run-tracker/run_tracker.py record --client acme-analytics --job daily_funding --status ok --window <start> <end> --rows <n> --notes "<n> companies, <m> people added to <tab>" --push
   python3 automations/run-tracker/run_tracker.py record --client acme-analytics --job daily_funding --status error --window <start> <end> --error "<what failed>" --push
   ```
   Use `--status partial` when part of the job was skipped (for example, decision makers not finished).
9. `python3 automations/run-tracker/run_tracker.py check-stale --client acme-analytics`

## Rules

- Never invent a person, company, round or amount. Every row comes from a tool result opened today.
- Never print secrets or write them to a file or the sheet.
- No em dashes in anything you write.
- If a tool fails twice, record `partial` or `error` with the reason, and stop.
