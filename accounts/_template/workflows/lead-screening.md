# Workflow: Lead Screening

**Trigger:** before any list is uploaded to a campaign (REFILL items).
**Inputs:** `context/icp.md`, the raw list in `data/raw/`.
**Output:** `data/campaign-ready/YYYY-MM-DD_<segment>_final.csv` with a `screening_note` column.

## Steps
1. **Dedupe** against every live and past campaign, the platform blocklist and current customers.
2. **Company check** (per row): homepage confirms industry, size and business model; drop competitors and partners.
3. **Person check**: current title and employer confirmed by a second source (job titles go stale fast).
4. **Signal check**: the signal the copy relies on is real and recent. No signal = no personalized first line.
5. **Email check** (email campaigns): verify every address; drop catch-all if bounce rate matters.
6. **Write the summary**: counts in, dropped, and why. If `client_approval_required`, this becomes `campaigns/client-review/<date>-<slug>/screening-summary.md`.

## Paid data
Free sources first (existing `data/` files, cached enrichments). Any paid credit spend needs an estimate and an explicit yes before it runs.
