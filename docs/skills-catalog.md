# Skills Catalog

## In this repo (`.claude/skills/`)

| Skill | Use it for |
|-------|------------|
| `client-onboarding` | New client folder from the template, filled from their site and a short interview |
| `outreach-brief` | Analyst notes on the morning outreach brief (also runs headless from the harness) |
| `outreach-actions` | Acting on harness items with approval per step; client review packages |
| `meeting-actions` | Working action items from recorded meetings |
| `cold-email-review` | Grading and rewriting cold email or LinkedIn copy |
| `content-batch` | LinkedIn or X post drafts for one client |
| `weekly-report` | Client weekly update + proposed `insights.md` changes |
| `search-autopilot-setup` | Install the daily SEO + AEO agent team (`automations/search-autopilot/`) in a client website repo |
| `proposal-writer` | Upwork / RFP proposals from `agency/profile.md` |

## Open-source packs (install with `scripts/install-skill-packs.sh`)

Not copied into this repo. The script clones each pack from its authors and symlinks the
skills into `~/.claude/skills/`, so you get their updates and they keep the credit.

| Key | Repo | License | Skills | Best for |
|-----|------|---------|--------|----------|
| `cold` | [growthenginenowoslawski/coldoutboundskills](https://github.com/growthenginenowoslawski/coldoutboundskills) | MIT | ~50 | Cold email operations: campaign strategy and copy, list building (Prospeo, Google Maps, lookalikes), deliverability audits and incident response, Smartlead, positive-reply scoring, GTM playbooks (hiring surge, new in role, tech on website) |
| `marketing` | [OpenClaudia/openclaudia-skills](https://github.com/OpenClaudia/openclaudia-skills) | MIT | ~78 | Broad marketing: SEO audits, keyword research, blog and landing copy, email sequences, ads (Google, Meta, LinkedIn), CRO, social, analytics, competitor analysis |
| `seo` | [RomeoSEO/seo-skills](https://github.com/RomeoSEO/seo-skills) | MIT | ~50 | Technical and on-page SEO, AI-search visibility (AEO/GEO), content QA, topic clusters, migrations |
| `research` | [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill) | MIT | 1 | What people said about a topic in the last 30 days across Reddit, X, YouTube, HN and more |

Name collisions: if two packs ship a skill with the same name, the first one installed wins
and the script reports the skip. Remove the symlink in `~/.claude/skills/` to switch.

## Plugins and vendor skills (install from the vendor)

| Source | What | How |
|--------|------|-----|
| [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) (Apache-2.0) | Marketing and data plugins (campaign plans, performance reports, SQL, dashboards) | Claude Code plugin marketplace |
| [upwork/upwork-agent-plugin](https://github.com/upwork/upwork-agent-plugin) (Apache-2.0) | Upwork job search and proposal workflows | Claude Code plugin marketplace |
| [Clay](https://www.clay.com) | Clay CLI skills: searches, tables, workflows, enrichment functions | Clay's Claude Code plugin |
| [Deepline](https://deepline.com) | GTM enrichment, waterfalls, scoring, plays | Deepline's installer |

Vendor skills need an account with that vendor and may spend its credits. The workspace rule
still applies: estimate the cost and get a yes before any paid run.
