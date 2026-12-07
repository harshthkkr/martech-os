# AI Playbook

How this workspace uses AI to run client work: faster execution, consistent quality,
and knowledge that compounds instead of living in someone's head.

## 1. The operating model

```
context files  →  skills  →  drafts  →  human gate  →  platforms
     ↑                                                     │
     └──────────── insights.md (what worked) ←─────────────┘
```

- **Context is code.** Everything Claude needs about a client lives in `accounts/<client>/`
  as plain markdown, versioned in git. A new teammate (human or agent) gets the same briefing.
- **Skills are recipes.** `.claude/skills/<name>/SKILL.md` encodes how we do a task:
  what to load, what to produce, where to save it, what never to do.
- **Machines compute, models interpret.** Numbers and alerts come from deterministic
  scripts (`automations/`). The model reads them and recommends; it never invents a metric.
- **Humans approve anything external.** Sends, uploads, campaign changes, paid credits
  and client-facing copy all pass through an explicit yes.
- **Every batch teaches the next one.** After each content batch or campaign week,
  `insights.md` is updated (as a reviewed diff), and every skill reads it first.

## 2. How to start any client task
Load context in this order:
1. `accounts/<client>/CLAUDE.md`: voice, ICP, key messages, Hard Rules
2. `accounts/<client>/context/profile.md`: business, scope, contacts
3. `accounts/<client>/context/insights.md`: what is working right now
4. `accounts/<client>/context/framework.md`: GTM strategy (when relevant)
5. `accounts/<client>/status.md`: what is in flight, what is blocked
6. `accounts/<client>/workflows/<task>.md`: the recipe

Task-specific: outreach adds `context/copy_rules.md` + `context/icp.md`; content adds the
last posts in `content/<channel>/`; data work adds the stage READMEs in `data/`.

## 3. Skills in this repo
| Task | Skill |
|------|-------|
| Set up a new client | `/client-onboarding` |
| Morning outreach analysis (also runs headless) | `/outreach-brief <client>` |
| Act on today's outreach items, with approval | `/outreach-actions <client>` |
| Work meeting action items, with approval | `/meeting-actions` |
| Grade and rewrite cold email | `/cold-email-review <client>` |
| A batch of LinkedIn or X posts | `/content-batch <client> linkedin 5` |
| Weekly client update + insights diff | `/weekly-report <client>` |
| Proposal or cover letter | `/proposal-writer` |

More open-source skills (SEO, cold email ops, list building, CRO): `docs/skills-catalog.md`.

## 4. Content pipeline
`BRIEF → DRAFT → REVIEW → APPROVED → PUBLISHED`. See `agency/sops/content-creation-workflow.md`.

## 5. Outbound pipeline
`ICP → LIST → ENRICH → SCREEN → COPY → APPROVE → LAUNCH → MONITOR → LEARN`
- ICP and disqualifiers: `context/icp.md`
- Lists by stage: `data/raw/` → `data/enriched/` → `data/campaign-ready/`
- Screening: `workflows/lead-screening.md` (dedupe, company check, person check, signal check, email verify)
- Copy: `/cold-email-review`, approved copy lives in `campaigns/copy-bank/`
- Monitor: the morning harness (`automations/outreach-harness/`) + `/outreach-actions`
- Learn: Friday learn pass → `insights.md`

## 6. Guardrails that apply everywhere
- Per-client secrets in `accounts/<client>/.env`, never shared across clients, never committed.
- Prospect and client data files stay in `accounts/<client>/data/` and are gitignored (`*.csv`).
- Paid credits (enrichment, scraping) need an estimate and an explicit yes; free paths first.
- Verify before you target: tech-stack scanners and job titles go stale; confirm with a second source.
- House style: no em dashes in client copy (change it in `CLAUDE.md` if your agency differs).
