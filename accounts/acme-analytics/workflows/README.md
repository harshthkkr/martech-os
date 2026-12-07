# Workflows: Acme Analytics

Execution recipes for recurring AI-assisted tasks. Any team member (or AI agent) can follow these to run a workflow end-to-end without hand-holding.

## Standard Recipes
Copy and customize these for the client:

| Recipe | File | When to Use |
|--------|------|-------------|
| LinkedIn content batch | `linkedin-content-batch.md` | Weekly/monthly content production |
| Reply handling | `reply-handling.md` | Every reply to outreach: SLAs, classification, next step |
| Lead screening | `lead-screening.md` | Before any list goes into a campaign |

## Recipe Format
Each recipe should include:
- **Trigger**: what kicks this off (scheduled, ad-hoc, event-based)
- **Inputs**: what files/data to load first
- **Steps**: numbered, with Claude skill commands where applicable
- **Outputs**: what files get created/updated
- **Post-run**: what to update (status.md, insights.md, agency/deliverables.md)
