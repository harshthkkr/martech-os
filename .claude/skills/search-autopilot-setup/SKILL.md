---
name: search-autopilot-setup
description: Install the search autopilot (a daily SEO + AEO agent team) into a client's website repo. Interviews the owner, copies automations/search-autopilot into the site repo as seo/, fills config.json, seeds tracked keywords and AI prompts, and does a first dry run. Usage - /search-autopilot-setup <client-slug> <path-to-website-repo>.
---

# Search autopilot setup

## Load
1. `accounts/<client>/CLAUDE.md`, `context/profile.md`, `context/framework.md` (ICP, voice, competitors)
2. `automations/search-autopilot/README.md`, `RUN.md`, `config.example.json`
3. The website repo: its `README.md`, `sitemap.xml`, the page templates, and how it deploys

## Ask (plain text, one message, with your recommended answer for each)
- What action counts as success on the site (demo booked, signup, app-store tap)? Which analytics event records it?
- Which pages may the agents edit on their own? (Recommend: content and guide pages, the guides index, sitemap.xml, llms.txt. Never legal pages, pricing, analytics, robots.txt.)
- Monthly data budget (recommend $5) and who gets tagged in Slack for decisions and asks.
- Does the category have a search season (for example, January for planning tools)?
- Brand terms, and countries where the team itself sits (their clicks are reported separately).

## Do
1. Copy `automations/search-autopilot/` into `<website repo>/seo/`. Add `seo/` to the deploy ignore
   file. Confirm the website repo is private; if it is public, stop and tell the owner.
2. Write `seo/config.json` from `config.example.json` with the answers. Leave `mode` as `dry-run`.
3. Seed `seo/state/keywords.json`: from Search Console if connected (each page's best queries),
   otherwise one to three phrases per content page. At most 40 with `track: true`.
4. Seed `seo/state/prompts.json`: up to 30 questions a buyer in this ICP would ask an AI assistant
   (category, jobs to be done, comparisons, two brand prompts). Never name the brand outside the brand group.
5. Starting principles in `seo/playbook.md` that fit this client's voice and market.
6. Dry run from the website repo: `claude -p "Read seo/RUN.md and do today's run."` Read the log
   and the Slack message with the owner.
7. Schedule it daily (`docs/routines.md`) and log it in `accounts/<client>/status.md`.

## Rules
- Never switch `mode` to `live`. The owner does that after a week of dry-run logs.
- Never put the client's real metrics, property ids or Slack ids in this workspace; they live in the website repo.
- No em dashes.
