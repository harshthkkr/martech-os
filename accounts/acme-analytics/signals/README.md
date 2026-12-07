# Signals: Acme Analytics

Buying signal definitions and scoring model for trigger-based outreach.

## What Goes Here
- `signal.md`: signal definitions (what to look for), scoring weights, and output format
- Signal output CSVs from your enrichment or scraping tools

## Common Signal Types
- **Hiring signals**: job postings for roles that indicate budget or a new initiative
- **Leadership change**: a new decision-maker joined and is in a buying window
- **Funding**: recent raise, expansion likely
- **Tech stack change**: installed or removed a competing tool (verify it, scanners over-report)
- **Review activity**: left a G2/Capterra review (evaluating solutions)
- **Content engagement**: liked or commented on relevant LinkedIn content

## Workflow
1. Define signals in `signal.md`
2. Run signal detection (Clay, Deepline, Apify, or a custom script)
3. Output to `data/enriched/` with signal scores
4. Route high-score leads into active campaign via `status.md`
