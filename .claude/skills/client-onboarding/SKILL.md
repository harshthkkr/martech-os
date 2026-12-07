---
name: client-onboarding
description: Set up a new client account folder from accounts/_template through a short interview, then fill the context files Claude reads before every task (brand voice, ICP, copy rules, framework, status). Usage - /client-onboarding [client name or website]. Use when the user signs a new client, says "add a client", "onboard", or "new account".
---

# Client Onboarding

Goal: in one session, turn `accounts/_template/` into a filled `accounts/<slug>/`
that any skill (or teammate) can work from without asking questions again.

## 1. Gather (ask in plain text, in one message, with your best guesses filled in)
If the user gave a website, read it first (homepage, pricing, about, 2-3 customer
stories) and pre-fill every answer you can. Then ask only for what is missing:
- Client name, website, primary contact (name, role), account owner on our side
- Services in scope (LinkedIn content, outbound, email, ads, SEO, reporting) and monthly deliverables
- Who they sell to: titles, company size, industries, geography; who is OUT
- Top 3 pains their buyers have, and the outcome they promise
- Voice: 3 adjectives, words to avoid, POV for posts (founder or company)
- Hard rules: anything that must never happen (e.g. client approves every list, no UK email)
- Proof they allow us to use publicly (named customers, numbers), and what is off limits
- Channels and tools in use (HeyReach, Instantly, HubSpot, etc.)

Never invent customers, numbers or quotes. Leave a clear `[TODO: ...]` where the user has not said.

## 2. Create
1. Slug: lowercase, hyphenated (`Acme Analytics` → `acme-analytics`). Refuse if the folder exists.
2. Copy the template: `cp -R accounts/_template accounts/<slug>`
3. Fill, in this order (use `accounts/acme-analytics/` as the quality bar):
   - `CLAUDE.md` (quick brief, voice, ICP, key messages, content guidelines, Hard Rules)
   - `context/profile.md`, `context/icp.md`, `context/copy_rules.md`, `context/framework.md`
   - `context/insights.md` (hypotheses to test, marked as hypotheses)
   - `status.md` (this month's deliverables, today's date)
4. Add a row to `agency/deliverables.md`.
5. If outbound is in scope, add a disabled block to `automations/outreach-harness/clients.yaml`
   (copy the commented example; `enabled: false` until API keys are in `accounts/<slug>/.env`),
   and seed `loop-state.yaml` with the client slug and lead definition.
6. If meetings are recorded, add the client's email domain to `automations/meeting-actions/config.yaml`.

## 3. Hand over
Show a checklist of what was filled, every `[TODO]` left, and the next 3 actions
(usually: `/icp-builder` or competitor research if installed, first `/content-batch`,
first list screening). Follow `agency/sops/new-client-onboarding.md` for the rest.

## Rules
- No secrets in any markdown file. API keys go only in `accounts/<slug>/.env` (gitignored).
- No em dashes in anything you write (house style; change it in `CLAUDE.md` if your agency differs).
