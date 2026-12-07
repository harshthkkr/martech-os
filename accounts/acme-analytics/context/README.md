# Context: Acme Analytics

All client knowledge lives here. Load these before any task.

## Standard Files
| File | Purpose |
|------|---------|
| `profile.md` | Business overview, ICP, services, key contacts, billing |
| `insights.md` | AI flywheel: what's working, performance learnings, ICP refinements |
| `framework.md` | GTM / strategic framework for this client |
| `icp.md` | Detailed ICP definition, segmentation, and scoring criteria |
| `copy_rules.md` | Messaging rules, tone guardrails, words to avoid, proven angles |
| `product_context.md` | How to position the product for cold outreach: features, outcomes, objection handling |
| `qualification_questions.md` | Discovery questions for SDR/BDR conversations |

## Usage with Claude
When starting any task, load in this order:
1. `CLAUDE.md`: brand voice and key messages (at account root)
2. `context/profile.md`: business details and ICP
3. `context/insights.md`: what's been working in past campaigns
4. `context/framework.md`: GTM strategy (if relevant)
5. `context/copy_rules.md` + `context/icp.md`: specific outreach guardrails
