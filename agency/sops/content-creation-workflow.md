# SOP: Content Creation Workflow

## The 4-Stage Pipeline
Every piece of content moves through: `DRAFT → REVIEW → APPROVED → PUBLISHED`

Never publish content that hasn't reached `APPROVED`.

---

## Stage 1: DRAFT
**Who:** Content writer (human or Claude)
**What to do:**
1. Read the client's `CLAUDE.md`, especially tone, ICP, topics, and guidelines
2. Use the channel-specific template (see `content/<channel>/README.md` and `agency/templates/`)
3. Name the file: `YYYY-MM-DD_topic-slug_DRAFT.md`
4. Write the post, include a notes section for context

**Claude tip:** in Claude Code, run:
> `/content-batch acme-analytics linkedin 3 [topic or source material]`

---

## Stage 2: REVIEW
**Who:** Account owner or client
**What to do:**
1. Rename file: `..._REVIEW.md`
2. Add review feedback in the `Notes:` section
3. Either return for revision (back to DRAFT) or advance to APPROVED

---

## Stage 3: APPROVED
**Who:** Client sign-off required
**What to do:**
1. Rename file: `..._APPROVED.md`
2. Schedule in Buffer/Hypefury
3. Note scheduled date in file header

---

## Stage 4: PUBLISHED
**What to do:**
1. Rename file: `..._PUBLISHED.md`
2. Add publish date and post URL to file header
3. Log it in the weekly report

---

## Batch Production (Recommended)
Produce content in weekly or monthly batches:
- Monday: Draft batch for the week (Claude can help with all drafts at once)
- Tuesday: Internal review + revisions
- Wednesday: Send to client for approval
- Thursday: Schedule approved posts
- Friday: Publish report of the week's content
