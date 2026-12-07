# martech-os

**Run a marketing agency from a Git repo with Claude Code.**

Client knowledge lives in files. How the work gets done lives in skills. Unattended
jobs check every client's outreach each morning and *propose* what to do. Nothing goes
out until a person says yes.

This is the open-source version of the workspace [hblance.com](https://hblance.com) uses
to run GTM, outbound and content for B2B clients in the US, Europe, the GCC and Australia.
Client names and data have been removed; a fictional client (`acme-analytics`) shows
every file filled in.

---

## What a morning looks like

```mermaid
flowchart LR
  subgraph auto["Every morning (cron, read-only)"]
    M[Recorded meetings<br/>Fathom] --> MA[meeting-actions]
    P[HeyReach + Instantly] --> H[outreach harness<br/>deterministic rules]
    H --> B[Claude: /outreach-brief<br/>analysis]
  end
  MA --> Q[(action queue)]
  H --> R[brief + action items<br/>per client]
  B --> R
  R --> S[Slack digest]
  Q --> S
  S --> U{{You, in Claude Code<br/>/outreach-actions · /meeting-actions}}
  U -- approve each step --> X[Campaigns, CRM, copy]
  U -- Friday learn pass --> I[insights.md]
  I -. read first by every skill .-> B
```

1. **08:00** New meeting recordings become action items, filed under the right client.
2. **08:15** The outreach harness pulls every client's LinkedIn and email numbers, runs
   fixed rules (replies waiting, a campaign about to run dry, a list with low acceptance,
   an opener nobody answers, a bouncing list, banned words in live copy) and writes a brief.
   Claude adds a short analysis. Slack gets a digest.
3. **You** open Claude Code and run `/outreach-actions <client>`. Each item comes up with
   its reason and a proposal: approve, edit, skip or dismiss. Prospect-facing changes for
   clients who sign off on everything become review packages instead.
4. **Fridays** what worked goes back into the client's `insights.md`, which every skill reads first.

## Try it in two minutes (no API keys)

```bash
git clone https://github.com/harshthkkr/martech-os.git && cd martech-os
python3 -m pip install -r requirements.txt

cd automations/outreach-harness
python3 -m harness.run --client acme-analytics --no-claude --no-slack
cat ../../accounts/acme-analytics/reports/daily/*-brief.md
```

The example client runs on built-in sample data with problems planted in it, so you get a
full brief with about 15 action items. [See a sample brief](docs/sample-brief.md).

Then open the repo in Claude Code (`claude`) and try:

```
/outreach-actions acme-analytics      work the items, one approval at a time
/content-batch acme-analytics linkedin 3
/cold-email-review acme-analytics     paste any cold email
/client-onboarding https://example.com
```

## What's inside

| Path | What it is |
|------|------------|
| `CLAUDE.md` | Agency-wide rules Claude follows in every session: context load order, human gates, no cross-client leakage |
| `accounts/_template/` | The client folder: brand voice, ICP, copy rules, framework, insights, workflows, copy bank, review packages |
| `accounts/acme-analytics/` | A fictional client with every file filled in. The quality bar for real ones |
| `.claude/skills/` | 9 skills, auto-loaded when you open the repo in Claude Code |
| `automations/outreach-harness/` | Daily per-client outreach monitor: HeyReach + Instantly adapters (read-only), rule engine, brief, Slack digest |
| `automations/meeting-actions/` | Fathom recordings → action items per client → queue you work with `/meeting-actions` |
| `automations/hiring-signals/` | New business for the agency: companies posting that they are hiring GTM or content roles (LinkedIn + X via Apify) |
| `automations/search-autopilot/` | A daily SEO + AEO agent team for a client website: Scout, Answer tracker, Strategist, Editor, Writer, independent Checker, Coach, Reporter. Dry-run first, PRs only, 14-day experiments |
| `automations/run-tracker/` | Run history, failure classes and Slack alerts for any scheduled job, kept in git |
| `agency/` | Your profile (feeds proposals), AI playbook, deliverables tracker, SOPs, cold email checklist, post templates |
| `docs/` | Architecture, skills catalog, scheduling, client routines (unattended runs), how to write a skill |
| `scripts/install-skill-packs.sh` | Installs ~180 open-source marketing skills from their authors' repos |

## Skills

| Skill | What it does |
|-------|--------------|
| `/client-onboarding` | Reads the client's site, asks only what it could not find, creates and fills `accounts/<slug>/` |
| `/outreach-brief` | Morning analyst notes on top of the harness numbers (runs headless every day) |
| `/outreach-actions` | The only path that acts on harness proposals: one item at a time, hard gates, review packages for clients who approve everything |
| `/meeting-actions` | Works meeting action items with the transcript as evidence; drafts, never sends |
| `/cold-email-review` | Grades copy on 6 questions and 10 levers plus the client's rules, then rewrites it |
| `/content-batch` | LinkedIn or X drafts from the brand file and what `insights.md` says works |
| `/weekly-report` | Client-ready weekly update, plus a proposed diff to `insights.md` |
| `/proposal-writer` | Upwork or RFP proposals matched to real case studies in `agency/profile.md` |
| `/search-autopilot-setup` | Installs the SEO + AEO agent team into a client's website repo and does a first dry run |

## Design principles

- **Context is code.** Everything Claude needs about a client is a markdown file in git, so
  every session (and every teammate) starts from the same briefing.
- **Machines compute, models interpret.** Metrics and alerts come from plain Python with no
  LLM in the loop. Claude reads the numbers and recommends; it never produces a metric.
- **Read-only by construction.** The platform adapters only define read endpoints. The
  headless Claude runs get file tools only. Execution happens interactively, with approval.
- **Gates are explicit.** Every action item carries a gate: `OPERATOR` (you approve),
  `CLIENT_APPROVAL` (prepare a package, never execute), or `INFO`.
- **Clients never mix.** Per-client `.env` files, per-client folders, a rule in `CLAUDE.md`.
- **Spend is opt-in.** Paid enrichment or scraping needs a cost estimate and a yes.
- **It learns.** Every week's results become a reviewed change to `insights.md`.

## Use it for your agency

1. Fill `agency/profile.md` and the "Agency" section of `CLAUDE.md`.
2. `/client-onboarding <client website>` for each client.
3. Put API keys in `accounts/<client>/.env` (copy `.env.example` files; never commit them).
4. Add the client to `automations/outreach-harness/clients.yaml` with `demo: false`, run it
   once with `--no-claude --no-slack`, and check the numbers against the platform UI.
5. Schedule the jobs: [docs/scheduling.md](docs/scheduling.md).
6. Install the open-source skill packs you want: `scripts/install-skill-packs.sh --list`.

Requires Python 3.10+, [Claude Code](https://claude.com/claude-code), and accounts on the
tools you use (HeyReach, Instantly, Fathom, Apify, Slack are each optional).

## Credits

The skill packs installed by `scripts/install-skill-packs.sh` are written and maintained by
their authors: [GrowthEngineX](https://github.com/growthenginenowoslawski/coldoutboundskills),
[OpenClaudia](https://github.com/OpenClaudia/openclaudia-skills),
[RomeoSEO](https://github.com/RomeoSEO/seo-skills) and
[last30days](https://github.com/mvanhorn/last30days-skill) (all MIT). They are not copied
into this repo. See [docs/skills-catalog.md](docs/skills-catalog.md).

## Built by hblance.com

[hblance.com](https://hblance.com) is a B2B marketing and GTM engineering agency. We build
outbound engines, enrichment pipelines, marketing automation and content operations, and we
run them for clients with systems like this one.
[Case studies](https://hblance.com/case-studies) ·
[YouTube](https://www.youtube.com/@hb-lance) ·
[LinkedIn](https://www.linkedin.com/company/hb-lance/)

Want this set up for your team, wired to your own tools? Get in touch through [hblance.com](https://hblance.com).

## License

MIT. See [LICENSE](LICENSE). Issues and pull requests welcome.
