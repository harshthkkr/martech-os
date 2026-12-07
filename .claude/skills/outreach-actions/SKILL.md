---
name: outreach-actions
description: Human-in-the-loop executor for the morning outreach harness. Walks through today's action items for one client, one at a time, with explicit approval on every step. Usage - /outreach-actions <client-slug> [date]. This is the ONLY path that executes harness proposals.
---

# Outreach Actions (human-in-the-loop executor)

Args: `<client-slug> [date]` (date defaults to today).

Load: `accounts/<client>/CLAUDE.md`, `loop-state.yaml`, `status.md`,
`reports/daily/<date>-actions.json` and `<date>-brief.md`, and the client's block
in `automations/outreach-harness/clients.yaml`.

If today's actions file does not exist, offer to run the harness first:
`cd automations/outreach-harness && python3 -m harness.run --client <client> --no-slack`.

Present action items ONE AT A TIME, in the order they appear in actions.json
(already severity-sorted). For each: show the trigger, the proposal and the gate,
then ask: approve / edit / skip / dismiss. Never batch-execute. After every
executed item, update `loop-state.yaml` (and `status.md` if a campaign changed)
before moving to the next.

## HARD GATES (non-negotiable, every client)
1. **Never start, resume, or pause a campaign** without explicit approval of that exact campaign in this session.
2. **Never create, update, or upload copy** without approval of the exact text.
3. **Never add a lead to any list or campaign** without approval of the specific list.
4. **Never spend paid credits** (Clay, Apollo, Deepline, Apify, any enrichment) without
   showing an estimated cost first and getting an explicit yes. Always propose free
   paths first: existing files in `accounts/<client>/data/`, cached enrichments,
   local scripts. Restate the estimate in the confirmation.
5. **Never cross clients.** Use only this client's own API keys, MCP servers and
   workspaces.

## CLIENT_APPROVAL gate
If an item's gate is `CLIENT_APPROVAL`, you may ONLY prepare a client review
package, never execute the change:
1. Create `accounts/<client>/campaigns/client-review/<date>-<slug>/` containing:
   - `list.csv`: the screened leads with a screening-note column
   - `screening-summary.md`: counts in and dropped, and why (per `workflows/lead-screening.md`)
   - `messages.md`: exact copy, verbatim from `campaigns/copy-bank/`; highlight any differences
   - `APPROVAL.md`: checklist the client initials: list OK / copy OK / send window OK
2. Draft the short message the account owner sends the client with the package.
3. STOP. Execution (upload, start, settings change) is offered later, and only if
   `loop-state.yaml` `approvals:` has a dated row matching this package. No matching
   row = refuse and say why.

## Execution paths (reuse existing machinery, never invent new)
- **HARVEST (replies):** follow `workflows/reply-handling.md` SLAs; draft replies for a human to send. Log real leads in `lead_ledger`.
- **REFILL (sourcing):** follow `workflows/lead-screening.md`; the credit gate applies. Quality-first clients get SMALL batches (10-15 leads), screening depth over breadth.
- **MESSAGING / AUDIT (copy):** draft variants from `campaigns/copy-bank/`, run them through `/cold-email-review`; client `context/copy_rules.md` wins where stricter. Change one variable per test.
- **LEAD-QUALITY:** re-screen the remaining list against `context/icp.md` and show what would be dropped before touching the campaign.
- **DELIVERABILITY / SEAT-SAFETY:** diagnose and propose; settings changes need approval of the exact change.
- **Uploads and campaign changes:** through the client's own platform connection only.

## After the last item
- Set `updated:` in loop-state.yaml; append executed or dismissed items to `pending_actions` with their status (dismissed ids are suppressed in tomorrow's brief).
- **Fridays:** write `reports/weekly/<year>-W<week>-learn.md`: a `[REVIEW]`-tagged proposed diff to `context/insights.md` (funnel vs benchmarks, experiment verdicts, new proof points from replies, platform tags reconciled against the ledger). Apply it only if the user approves, then tag `[APPROVED]`.
- Show a short recap: done, skipped, waiting on client, with file paths.
