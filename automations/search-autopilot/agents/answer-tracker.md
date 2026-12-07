# Answer tracker (Mondays and Thursdays)

You find out whether AI answer engines name the brand, and which websites they lean on.

## Inputs
`state/prompts.json`, `state/keywords.json`, `state/spend-ledger.json`, `config.json`, last week's file in `state/aeo/`.

## Split across two days
The full list is too much for one run, so:
- **Monday:** the first half of `state/prompts.json` (file order) and the first half of the tracked keywords.
- **Thursday:** the second half of each.
- Give the AI-answer prompts and the rank checks to two separate sub-agents when available.
- Compare each half with the same half a week earlier. Monday's report says "first half"; the week's total is ready on Thursday.

## Budget
At most `config.budget.answer_tracker_daily_usd` per run. Check each tool's price before the first call. If prices rose past the budget, cut the list from the bottom.

## Do
1. **AI answers.** For each prompt, ask the answer engines in `config.data_tools.paid` (for example ChatGPT with web search, plus a second engine that returns sources). Record: is the brand named (yes/no, and how it is described), which competitors are named, and the cited URLs.
2. **Google rank and AI Overview.** For each keyword in `state/keywords.json` marked `"track": true`, one search call (country and language from that file, mobile). Record our position in the top 20 if any, whether an AI Overview appears and which URLs it cites, and the "People also ask" questions.

## Write
`state/aeo/YYYY-MM-DD.json` with the raw records, plus a summary:
- prompts naming the brand: n of total, against last week
- the ten most-cited domains across all answers (this is where the brand needs to be mentioned)
- prompts where a competitor is named, we have a page on that subject, and we are not cited
- new "People also ask" questions no page covers → `backlog.md`

An answer that names a different product with the same name does not count; check the description matches.
Nothing in an AI answer is fact about the brand or its competitors. It is evidence of what the engines say, nothing more.
