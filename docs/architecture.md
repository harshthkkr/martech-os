# Architecture

## Three layers

| Layer | Lives in | Written by | Read by |
|-------|----------|------------|---------|
| **Context** (what we know) | `accounts/<client>/`, `agency/`, `CLAUDE.md` | People, reviewed diffs from skills | Every skill, every session |
| **Skills** (how we work) | `.claude/skills/<name>/SKILL.md` | People | Claude Code |
| **Automations** (what happened) | `automations/` | Code | Skills, Slack, you |

The repo is the system of record. There is no database to keep in sync: state that must
survive between runs (loop state, run history, queues) is a file next to the client it belongs to.

## The outreach loop

```
clients.yaml ──┐
.env per client┤
               ▼
     fetch_metrics ──► <date>-metrics.json      raw platform numbers (read-only adapters)
               │
           compute     derived numbers: windows, rates, runway, idle streaks (pure functions)
               │
            rules  ──► <date>-actions.json      typed items, each with a severity and a gate
               │
            brief  ──► <date>-brief.md          Stage A: deterministic, always complete
               │
     brief_runner  ──► brief.md (analysis)      Stage B: claude -p "/outreach-brief", best-effort
               │
     slack_digest  ──► Slack                    built from actions.json only, never from LLM text
                                │
                                ▼
                     /outreach-actions <client>  one item at a time, approval per step
                                │
                                ▼
                     loop-state.yaml             ledger, approvals, experiments, dismissed items
```

### Contracts

**actions.json item**
```json
{
  "id": "2026-12-07-acme-analytics-3",
  "type": "REFILL",
  "severity": "high",
  "gate": "OPERATOR",
  "channel": "linkedin",
  "trigger": "'Heads of Product - Fintech' is nearly out of queue (4 uncontacted, 22 mid-sequence)",
  "proposal": "Prepare the next screened batch now; ...",
  "execute_with": "",
  "campaign": "Heads of Product - Fintech",
  "short": "4 left"
}
```

| Type | Fires when |
|------|-----------|
| `HARVEST` | Replies came in yesterday (per channel) |
| `PACING` | Leads this week are below the Wednesday/Friday floor |
| `REFILL` | Workspace runway below N days at the planned pace, or a campaign is low or empty |
| `LEAD-QUALITY` | A LinkedIn campaign has volume but low acceptance (list problem, not copy) |
| `MESSAGING` | Good acceptance but low replies (LinkedIn), or low email reply rate after enough sends |
| `AUDIT` | Banned phrases in live copy, empty custom variables, messages without a fallback |
| `SEAT-SAFETY` | Idle seat, invite cap breached, accept-rate floor, dedup flags off |
| `DELIVERABILITY` | Email bounce rate over the cap, or a campaign stopped by the platform |
| `LEARN` | Fridays: run the weekly learn pass |
| `BLOCKED` | A fetch failed, or a proposed action has sat open for 7+ days |

**Gates**
- `OPERATOR`: you approve the exact change before it happens.
- `CLIENT_APPROVAL`: the client signs off. `/outreach-actions` prepares a review package and
  stops; execution is offered only once `loop-state.yaml` has a dated approval row.
- `INFO`: context, nothing to approve.

**loop-state.yaml** is written only by `/outreach-actions` (or by hand). The harness reads it for
the lead ledger (the KPI source of truth), dismissed items (suppressed in tomorrow's brief), and
stale proposals.

## Why deterministic rules plus an LLM

Rules are cheap, testable and never hallucinate a number, but they cannot weigh context. The
model is good at context but should never be the source of a metric. So the split is strict:
code produces every number and every item; Claude interprets them (Stage B) and executes them
only interactively. If Stage B fails, the brief is still complete.

## Safety model

- **Adapters are read-only by construction.** `adapters/heyreach.py` and `adapters/instantly.py`
  define only read endpoints. There is no code path that sends, starts or uploads.
- **Headless Claude runs are boxed in.** Stage B runs with `--allowedTools Read,Edit,Write,Glob,Grep`
  and its skill writes only the brief file. Meeting extraction runs with no tools at all and a JSON schema.
- **Secrets are scoped.** Each client's keys load from its own `.env`; the harness never merges them.
- **Slack is built from data, not prose.** The digest uses `actions.json`, so a model error cannot
  put a wrong number in front of the team.

## Adding a channel adapter

1. `harness/adapters/<platform>.py`: a read-only client (GET or read-style POST only).
2. `fetch_metrics.fetch_<platform>()`: return `{"ok": bool, "error": str|None, ...}` in a stable shape.
3. `compute.derive_<channel>()`: pure function over that shape.
4. `rules._<channel>_rules()`: emit items with `channel=`.
5. `brief._<channel>()`: a section for the brief.
6. `demo.<platform>()`: sample data so tests and the demo cover it. Add tests in `tests/`.

## The search autopilot (an agent team, not a script)

`automations/search-autopilot/` has no Python. It is a lead prompt (`RUN.md`), nine role files
and a config, copied into a client's website repo as `seo/` and run once a day by a scheduled
Claude session. The design choices that keep it honest:

- **Separation of duties.** The Checker runs as its own sub-agent and sees only the diff, never
  the author's reasoning, so it cannot be talked into a pass.
- **Hard rules above roles.** `RUN.md` sets rules no role file can loosen (no invented facts,
  never-touch paths, budget, no posting anywhere but the report channel), and agents may not
  edit their own instructions; they suggest changes in the log instead.
- **Experiments, not edits.** Every change is logged with a baseline and scored at 14 and 28
  days; a page is not touched again inside its window. Lessons need two experiments behind them.
- **State vs website commits.** The team's memory (`seo/`) is committed straight to the
  default branch; website changes only travel through pull requests, and new pages are never
  merged by the agents.

`tests/test_search_autopilot.py` checks that every `config.*` key the prompts reference exists
in `config.example.json`, so a renamed setting cannot silently break a run.

## Routines

Unattended client jobs (signal scans, list refreshes) are runbooks executed by a scheduled
Claude session, with state in git via the run tracker. See [routines.md](routines.md).
