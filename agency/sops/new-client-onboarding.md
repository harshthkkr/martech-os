# SOP: New Client Onboarding

Complete within the first 3 business days after a client signs.

## Day 1: Setup
- [ ] Run `/client-onboarding <client name or website>` (creates `accounts/<slug>/` from the template and fills the context files)
- [ ] Resolve every `[TODO]` it left with the client
- [ ] Confirm the Hard Rules section in `CLAUDE.md` with the client (approvals, channels, claims)
- [ ] Add API keys to `accounts/<slug>/.env` (never in markdown, never committed)
- [ ] Confirm the row in `agency/deliverables.md` (scope, retainer, invoice day)
- [ ] Commit the folder: `git commit -m "<slug>: onboard"`

## Day 2: Strategy
- [ ] Validate the ICP (`context/icp.md`) against 20 real accounts the client would want
- [ ] Competitor scan (top 3) and positioning line in `context/framework.md`
- [ ] Draft the first month's content calendar or outbound plan
- [ ] Confirm deliverables and posting frequency with the client

## Day 3: Systems
- [ ] Outbound in scope: add the client to `automations/outreach-harness/clients.yaml`, run
      `python3 -m harness.run --client <slug> --no-claude --no-slack` and check the numbers match the platform UI, then enable it
- [ ] Meetings recorded: add the client's domain to `automations/meeting-actions/config.yaml`
- [ ] Reporting: decide the weekly update format (`/weekly-report`)

## End of week 1
- [ ] Send the client a summary of what is set up and what is coming
- [ ] Publish or queue the first piece of content
- [ ] First `/weekly-report`
