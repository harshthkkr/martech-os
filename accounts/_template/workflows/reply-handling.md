# Workflow: Reply Handling

**Trigger:** any reply to outreach (HARVEST items in the morning brief).
**Inputs:** `CLAUDE.md`, `context/copy_rules.md`, `loop-state.yaml`.

## SLAs
| Reply type | Respond within | Owner |
|------------|----------------|-------|
| Hot (wants a call, asks price) | 4 business hours | [name] |
| Warm (curious, asks a question) | 12 business hours | [name] |
| Referral ("talk to X") | 24 hours | [name] |
| Not now ("next quarter") | 48 hours, then set a reminder | [name] |
| Opt-out / unsubscribe | 1 hour: remove everywhere, no reply | [name] |
| Negative | No reply unless asked a question | |

## Steps
1. Classify each reply with one of the types above.
2. Draft the response in the client's voice (Claude drafts, a human sends).
3. Hot/warm: log in `loop-state.yaml` `lead_ledger` (date, campaign, lead, type). The ledger, not the platform's "interested" tag, is the KPI source of truth.
4. Opt-out: add to the platform blocklist and every other campaign's exclusion list.
5. Note any new objection or proof point for the Friday learn pass.

## Never
- Send a reply without a human reading it.
- Argue with a negative reply.
