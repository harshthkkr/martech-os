# Workflow: LinkedIn Content Batch

**Trigger:** weekly (or monthly) content production.
**Inputs:** `CLAUDE.md`, `context/insights.md`, last 10 posts in `content/linkedin/`, any source material from the client.
**Skill:** `/content-batch <client> linkedin <n>`

## Steps
1. Pick topics from the content pillars in `context/framework.md`, weighted by what `insights.md` says is working.
2. Draft `n` posts into `content/linkedin/YYYY-MM-DD_<topic>_DRAFT.md` using the post template.
3. Self-check each post against `CLAUDE.md` voice rules and `context/copy_rules.md`.
4. Internal review → `REVIEW`, send to client → `APPROVED` → schedule → `PUBLISHED` (add URL + date).
5. After 7 days: record impressions and engagement, then update `insights.md` (what worked, what did not).
