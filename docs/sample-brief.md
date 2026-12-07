# Sample morning brief

This is a real run of the outreach harness on the built-in demo data for the fictional
client `acme-analytics`:

```bash
cd automations/outreach-harness
python3 -m harness.run --client acme-analytics --no-claude --no-slack
```

Everything down to "Action items" is deterministic Python: no model is involved in any
number or item. The "Analysis & Recommendations" section at the end is an example of what
`/outreach-brief` adds when the harness runs with Claude available. In a real run the
harness writes that section into the brief file each morning.

---

# acme-analytics: Morning Outreach Brief, 2026-12-07

> Demo data. Set `demo: false` in clients.yaml and add API keys to go live.

**KPI pace:** 0 unverified lead(s) this week vs target 3.5/wk (⚠️ behind; source: platform tags)

## LinkedIn (HeyReach)

**Seat:** 0 invites yesterday · accept 40% (14d) · 5/7 active days · queue 76 uncontacted (~6.3 days) · 65 mid-sequence

| Window | Invites | Accepts | Replies | Interested |
|---|---|---|---|---|
| Yesterday | 0 | 1 | 2 | 0 |
| 7d | 60 | 25 | 5 | 2 |
| 14d | 121 | 49 | 9 | 4 |

| Campaign | Queue | In flight | Invites | Acceptance | Reply rate | Interested |
|---|---|---|---|---|---|---|
| Founders - Series A SaaS | 42 | 18 | 160 | 39% | 26% | 5 |
| Heads of Product - Fintech | 4 | 22 | 120 | 22% | 21% | 1 |
| VP Data - Mid-market | 30 | 25 | 90 | 42% | 9% | 0 |

## Email (Instantly)

**Sending:** 0 emails yesterday · 5/7 active days · 100 leads not yet contacted (~3.3 days)

| Window | Sent | Replies |
|---|---|---|
| Yesterday | 0 | 1 |
| 7d | 320 | 3 |
| 14d | 640 | 4 |

| Campaign | Left to contact | Contacted | Sent | Reply rate | Bounce rate |
|---|---|---|---|---|---|
| Ops leaders - ROI calculator | 90 | 310 | 820 | 2.9% | 0.7% |
| RevOps - Teardown offer | 10 | 240 | 610 | 0.4% | 3.6% |

## Action items

- 🔴 **[HARVEST]** LinkedIn: 2 replies yesterday (SLA per workflows/reply-handling.md)
  - Proposal: Open the HeyReach inbox, classify each reply, respond within SLA; log real leads in the ledger
  - Gate: you · Execute: `/outreach-actions`
- 🔴 **[SEAT-SAFETY]** 1 live campaign(s) have every dedup/exclude flag off: VP Data - Mid-market
  - Proposal: Enable excludeInOtherCampaigns + blacklist checks (settings change only); a finite market must never be double-contacted
  - Gate: you
- 🔴 **[REFILL]** 'Heads of Product - Fintech' is nearly out of queue (4 uncontacted, 22 mid-sequence)
  - Proposal: Prepare the next screened batch now; it will run dry before a new list clears approval
  - Gate: you
- 🔴 **[LEAD-QUALITY]** 'Heads of Product - Fintech' acceptance 22% on 120 invites: low acceptance usually means list quality or targeting, not messaging
  - Proposal: Re-screen the remaining list against the ICP (geo, vertical, size, title) and review the connection note; hold further invites until reviewed
  - Gate: you
- 🔴 **[AUDIT]** 'VP Data - Mid-market' copy contains a banned phrase: em dash
  - Proposal: Fix the copy in HeyReach (approve the exact revised text)
  - Gate: you
- 🔴 **[AUDIT]** 'VP Data - Mid-market': {RECENT_POST} is empty on 3 of 40 leads (Dana Reyes, Omar Haddad, Lena Fischer); they get the generic fallback
  - Proposal: Fill the field or remove those leads before they reach that step
  - Gate: you
- 🔴 **[HARVEST]** Email: 1 reply yesterday (SLA per workflows/reply-handling.md)
  - Proposal: Open the Instantly Unibox, classify each reply, respond within SLA; log real leads in the ledger
  - Gate: you · Execute: `/outreach-actions`
- 🔴 **[DELIVERABILITY]** 'RevOps - Teardown offer' bounce rate 3.6% (22/610) is over 3%
  - Proposal: Pause new sends to this list and re-verify it; check the list source
  - Gate: you
- 🔴 **[AUDIT]** 'RevOps - Teardown offer' copy contains a banned phrase: em dash
  - Proposal: Fix the copy in Instantly (approve the exact revised text)
  - Gate: you
- 🟠 **[REFILL]** LinkedIn: 76 uncontacted leads ~ 6.3 days at the planned 12/day pace (floor 7 days; 65 more are mid-sequence)
  - Proposal: Propose a sourcing run. Free sources first (cached enrichments, existing data/ files); any paid credits need an estimate and an explicit yes
  - Gate: you · Execute: `/outreach-actions`
- 🟠 **[MESSAGING]** 'VP Data - Mid-market' reply rate 9% (3/35 conversations) despite 42% acceptance
  - Proposal: The list is fine, the opener after connect is not landing. Draft 2 variants from campaigns/copy-bank/ for approval; change one variable only
  - Gate: you
- 🟠 **[REFILL]** Email: 100 leads not yet contacted ~ 3.3 days at 30 new leads/day
  - Proposal: Propose a sourcing run; verify every email before upload; paid credits need an explicit yes
  - Gate: you · Execute: `/outreach-actions`
- 🟠 **[REFILL]** 'RevOps - Teardown offer' has 10 leads left to contact
  - Proposal: Queue the next verified batch for approval
  - Gate: you
- 🟠 **[MESSAGING]** 'RevOps - Teardown offer' reply rate 0.4% (1/240 leads contacted)
  - Proposal: Rework the offer or first line with /cold-email-review; test one variable at a time
  - Gate: you

## Analysis & Recommendations

**[DRAFT]** Demo data: all numbers are synthetic.

**Read of the funnel.** LinkedIn carries the account: 49 accepts and 9 replies in 14 days,
mostly from *Founders - Series A SaaS* (39% acceptance, 26% reply rate, 5 interested).
*Heads of Product - Fintech* has a list problem, not a copy problem: 22% acceptance, but a
healthy 21% reply rate once connected. *VP Data* is the reverse: 42% accept, 9% answer the
opener. Email is weak: 4 replies on 640 sends, nearly all from the ROI calculator (2.9%).
The teardown offer is at 0.4% replies and 3.6% bounces. The KPI reads 0 on a Monday, so no
pacing alarm yet, but the lead ledger is empty, so platform tags are the only signal.

**Action items.** Agree with 12 of 14. Two changes: do not refill the Fintech campaign
from the same source until the re-screen is done, and skip new *VP Data* variants for now.
EXP-002 in `loop-state.yaml` already tests that opener, and a second change would break the
one-variable rule. Fix the dedup flags and both em dashes today; they take minutes.

**Highest-leverage move today.** Point the next LinkedIn sourcing run at lookalikes of the
Founders segment, the only campaign converting at both steps, and pause the teardown list
until it is re-verified.

**Experiments (Monday).**
1. Let EXP-002 (hiring-signal opener on VP Data) reach its 50-conversation verdict first.
2. Email: send the re-verified teardown list the ROI calculator offer instead. One variable
   (the offer), capped at 100 sends.
