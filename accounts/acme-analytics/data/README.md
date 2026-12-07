# Data: Acme Analytics

Prospect lists, enriched CSVs, CRM exports, and research outputs.

## Pipeline Stages
Keep data in clearly named stages so AI tools and scripts know where to pick up:

```
data/
├── raw/             ← unprocessed exports (HubSpot, Apollo, etc.)
├── enriched/        ← after enrichment runs (Clay, Deepline, scripts)
├── campaign-ready/  ← verified, segmented, ready to upload to Instantly/HeyReach
└── archive/         ← older iterations
```

## File Naming
- Raw exports: `YYYY-MM-DD_source_description.csv`
- Enriched: `YYYY-MM-DD_description_enriched.csv`
- Campaign-ready: `YYYY-MM-DD_segment-name_final.csv`
