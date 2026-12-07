---
name: proposal-writer
description: Write a tailored proposal or cover letter (Upwork, RFP reply, inbound lead) from a job description, matched to your agency's real case studies in agency/profile.md. Usage - /proposal-writer then paste the job post or a link. Use when the user says "proposal", "cover letter", "apply to this job", or pastes a job description.
---

# Proposal Writer

Source of truth: `agency/profile.md` (team, services, case studies with real metrics,
portfolio links, which proof points are public vs verbal-only). Never claim anything
that is not in that file or in the user's message. If the profile is still the
template, say so and ask the user to fill it first (or offer to interview them).

## 1. Read the job, then scan for disqualifiers
Before writing, list a **Before submitting** checklist:
- **Magic words**: any "start your proposal with X", "include the word Y". If found, X is the
  very first line of the proposal. Missing it usually means auto-rejection.
- **Screening questions**: each one, answered separately (they go in separate fields on Upwork).
- **Attachments / links** requested (portfolio, repo, Loom, CV).
- **Rate / availability / timezone** if asked.
- Signs the job is already filled (hires made, interviews closed) if that data is available.

## 2. Match
- Core deliverable, industry, tools named, and the client's situation (first hire, scaling, rescue).
- Pick the team member who would do the work (from the profile) and write in their voice ("I").
- Pick 2 case studies with the closest match (industry, channel, or problem). Prefer ones with
  numbers. Use verbal-only proof points in the text but never link them.
- Pick at most 1-2 links: one case study page OR one portfolio page, not both.

## 3. Write (plain text, ready to paste)
```
[Magic word, if required]

[Hi there, / Hello there, / Hey there,  matched to the job's tone]

[1 sentence: years + domain + the industries that matter for THIS job.
 Or open with a sharp insight about their problem.]

Recent relevant experience:

[Client] ([Location] - [Industry]): [what we ran]
- [metric-first outcome]
- [metric-first outcome]
- [metric-first outcome]
Case Study: [URL]

[Client 2 ...same shape]

Details:            (only if the job asked for specifics)
- [Question]: [answer]

[One open question about their current setup AND their most urgent priority]

Best regards,
[Name]
```

## Rules
- 180-300 words for cold applies; under 100 words when the client invited you (warm, prose, no bullets).
- Specific over generic: every sentence should only make sense for this job.
- No buzzwords ("passionate", "synergy", "leverage", "holistic", "game-changer").
- No em dashes. No markdown in the final text (Upwork shows it raw).
- Never open with "I am writing to apply" or by repeating their title back.
- Never pitch services they did not ask for.

## Output
1. The proposal. 2. Screening answers (one block each). 3. Match notes: why these case
studies, what to emphasise in the interview, any gap to address. 4. The checklist.
Offer one variation (more technical or more concise).
