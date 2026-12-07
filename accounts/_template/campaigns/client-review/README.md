# Client review packages

For clients with `client_approval_required`, nothing prospect-facing ships without a dated approval.
`/outreach-actions` prepares one folder per change: `<date>-<slug>/`

- `list.csv`: the screened leads with a screening note per row
- `screening-summary.md`: counts in and dropped, and why
- `messages.md`: exact copy, verbatim; differences from approved copy highlighted
- `APPROVAL.md`: the checklist the client signs off: list OK / copy OK / send window OK

Execution is offered only after a matching row exists in `loop-state.yaml` `approvals:`.
