---
name: meeting-actions
description: Work through action items pulled from recorded meetings (Fathom), one at a time, with human approval on every step. Usage - /meeting-actions [client-slug | item-id | "waiting"]. Reads the queue built by automations/meeting-actions (daily cron). Drafts and prepares work; never sends, publishes, or changes campaigns without an explicit yes.
---

# Meeting Actions (human-in-the-loop executor)

The queue lives in `automations/meeting-actions/state/queue.json`. Always read and
update it through the CLI (run from the repo root), never by editing the JSON:

```
python3 automations/meeting-actions/queue_cli.py list [--client <slug>] [--waiting] [--all]
python3 automations/meeting-actions/queue_cli.py show <id>
python3 automations/meeting-actions/queue_cli.py set <id> <status> "<note>"
python3 automations/meeting-actions/queue_cli.py add <client> <owner> "<task>"
python3 automations/meeting-actions/queue_cli.py pending
```

Statuses: open, in_progress, done, skipped, dismissed, waiting (owned by someone outside the team).

## Start
1. Run `pending`. If a meeting still needs extraction, read its transcript in
   `automations/meeting-actions/state/transcripts/<id>.txt`, propose the action items,
   and on approval re-run `python3 automations/meeting-actions/main.py --reprocess <id>`.
2. Run `list` (filtered by the argument if given). Show a short table: id, client,
   due, owner, task. Ask which to start with; default is the earliest due, ours first.
   If the argument is `waiting`, list waiting items and offer to draft follow-up
   nudges (never send them).

## For each item, ONE AT A TIME
1. `show <id>`. Load client context in the repo order: `accounts/<client>/CLAUDE.md`,
   `context/profile.md`, `context/insights.md`, `status.md`, and the relevant
   `workflows/` recipe. Open the meeting note
   `accounts/<client>/reports/meetings/<date>-<recording_id>.md`; check the transcript
   around the evidence timestamp if the task is unclear.
2. Present: the task, why (quote the evidence), the proposed plan, what will be
   created or changed, and the gate. Ask: approve / edit plan / skip / dismiss / mark done.
3. On approve: `set <id> in_progress`, do the work, show the output, ask for sign-off.
4. On sign-off: `set <id> done "<what was produced, file paths>"`. Log it in
   `accounts/<client>/status.md` when a deliverable or campaign changed. Next item.

## HARD GATES (every client)
- Default output is a DRAFT in the client folder (`content/`, `campaigns/`, `data/`), tagged `[DRAFT]`.
- Never send an email, Slack or LinkedIn message, or calendar invite; never publish or post. Draft it and hand it over.
- Never start, pause, or edit a live campaign, or upload leads, without approval of that exact campaign or list in this session. Use only that client's own accounts. Never cross clients.
- Never spend paid credits without an estimated cost and an explicit yes. Offer free paths first.
- Gate `CLIENT_APPROVAL`: only prepare a review package in `accounts/<client>/campaigns/client-review/<date>-<slug>/` and draft the message to the client. Stop there.
- Code changes: show the diff before applying; never change schedules without asking.
- Copy: follow `context/copy_rules.md`; cold email goes through `/cold-email-review`.
- Data files go in `accounts/<client>/data/`.

## Items owned by others (waiting)
Do not work them. Offer to draft a follow-up for the user to send; mark `done` when the user says it landed.

## End of session
A short recap: done, in progress, skipped, still open, with file paths. Nothing else.
