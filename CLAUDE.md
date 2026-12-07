# Agency Workspace

> Claude Code reads this file at the start of every session in this repo.
> Replace the [PLACEHOLDERS] in "Agency" with your own; keep the rest unless you mean to change how the workspace runs.

## Agency
- **Name:** [Your Agency] · **Website:** [yourdomain.com]
- **What we do:** [e.g. GTM systems, outbound and content operations for B2B companies]
- **Team:** see `agency/profile.md`

## Repo structure
```
accounts/
  _template/            copy for every new client (or run /client-onboarding)
  <client>/             one folder per client, lowercase-hyphenated
    CLAUDE.md           brand voice, ICP, key messages, Hard Rules (READ FIRST)
    status.md           in-flight deliverables and campaigns
    loop-state.yaml     outreach state: campaigns, experiments, lead ledger, approvals
    context/            profile, insights (what works), framework, icp, copy_rules
    content/            drafts by channel, DRAFT → REVIEW → APPROVED → PUBLISHED
    campaigns/          sequences, copy-bank (approved copy), client-review packages
    data/               raw → enriched → campaign-ready (gitignored CSVs)
    workflows/          step-by-step recipes (reply handling, lead screening, content batch)
    reports/            daily briefs, meeting notes, weekly updates
agency/                 profile, AI playbook, deliverables tracker, SOPs, templates
automations/            outreach-harness, meeting-actions, hiring-signals, search-autopilot, run-tracker
.claude/skills/         this workspace's skills (auto-loaded)
docs/                   architecture, skills catalog, scheduling, routines, writing a skill
```

## Before any client task, load context in this order
1. `accounts/<client>/CLAUDE.md`
2. `accounts/<client>/context/profile.md`
3. `accounts/<client>/context/insights.md`
4. `accounts/<client>/context/framework.md` (if strategy matters for the task)
5. `accounts/<client>/status.md`
6. `accounts/<client>/workflows/<task>.md` (the recipe, if one exists)

Outreach tasks also load `context/copy_rules.md` and `context/icp.md`.

## Rules for every client
- **Human gate.** Never send, publish, upload leads, start/pause/edit a campaign, or message
  anyone without an explicit yes for that exact action in this session. Draft and hand over.
- **Client approval.** If a client's Hard Rules (or `client_approval_required` in
  `automations/outreach-harness/clients.yaml`) say the client signs off, prepare a review
  package in `campaigns/client-review/` and stop.
- **Paid credits.** Never spend enrichment, scraping or API credits without an estimated cost
  and an explicit yes. Offer free paths first (existing files in `data/`, cached results).
- **No cross-client leakage.** Each client's keys live in `accounts/<client>/.env` and are used
  only for that client. Never mention one client's data, results or names in another's work.
- **Never invent facts.** No made-up customers, numbers, quotes or contacts. Mark gaps `[NEED: ...]`.
- **Verify before targeting.** Confirm titles, employers and tech-stack claims with a second source.

## Content rules
- Tag drafts `[DRAFT]` → `[REVIEW]` → `[APPROVED]` → `[PUBLISHED]`.
- House style: no em dashes in any client copy. (Change this line if your agency differs.)
- Cold email: run copy through `/cold-email-review` (checklist in `agency/templates/cold-email.md`);
  the client's `context/copy_rules.md` wins where stricter.
- After a content batch or campaign week, propose an update to `context/insights.md`.
- When you launch a campaign, log it in the client's `status.md`.

## Team norms
- Client data files go in `accounts/<client>/data/`, never in shared folders.
- Secrets only in `.env` files (gitignored). Never commit keys, never paste them in markdown.
- Commit messages: `<client>: what changed` (or `agency:` / `automation:`).

## Skills in this repo
| Skill | Use |
|-------|-----|
| `/client-onboarding` | New client folder from the template, filled through a short interview |
| `/outreach-brief <client>` | Analyst notes on the morning brief (also runs headless) |
| `/outreach-actions <client>` | Work today's outreach items one by one, with approval |
| `/meeting-actions` | Work action items from recorded meetings, with approval |
| `/cold-email-review <client>` | Grade and rewrite outreach copy |
| `/content-batch <client> <channel> <n>` | A batch of LinkedIn or X drafts |
| `/weekly-report <client>` | Client update + proposed insights.md changes |
| `/search-autopilot-setup <client> <site repo>` | Install the daily SEO + AEO agent team on a client website |
| `/proposal-writer` | Proposals and cover letters from `agency/profile.md` |

More open-source skills: `docs/skills-catalog.md` (install with `scripts/install-skill-packs.sh`).
