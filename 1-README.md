# Meeting to Actions

Paste your meeting notes. Get a clean summary, a list of decisions, and an action table with owners and due dates.

No API keys. No paid services. One Python file, standard library only.

![Sample card](samples/product-sync.card.svg)

## How it works

1. Write notes in plain text or Markdown (see `notes/product-sync.md`).
2. Run the script, or push the file to GitHub and let the included workflow do it.
3. Read the results in `output/`.

```bash
python meeting_to_actions.py notes/product-sync.md -o output
```

Each notes file produces:

| File | What it is |
|---|---|
| `*.summary.md` | Readable summary with decisions, actions, risks |
| `*.report.html` | Styled report you can open in a browser |
| `*.card.svg` | Shareable card image |
| `*.actions.csv` | Action items for a spreadsheet or tracker |
| `*.actions.json` | Same data for other tools |

## What it recognizes

- `Omar will fix the bug by Friday` (owner, task, due date)
- `- [ ] Karim: send the survey results by Monday`
- `Action: Layla to book the room`, `TODO: ...`, `@sofia draft the email by end of week`
- `Decision: ...`, `Agreed: ...`
- `Risk: ...`, `Blocker: ...`
- `## Headings` become topics, `Date:` and `Attendees:` lines fill the header

Items with no clear owner show up as `Unassigned` so nothing slips through.

## Free automation

`.github/workflows/meeting-to-actions.yml` runs on every push that touches `notes/`. It builds the outputs and commits them to `output/`. GitHub Actions is free for public repositories.

## Sample output

See [`samples/product-sync.summary.md`](samples/product-sync.summary.md) and [`samples/product-sync.report.html`](samples/product-sync.report.html). The sample meeting is made up for the demo.

## Limits

The parser is rule-based. It is fast, private, and predictable, but it reads structure, not meaning. Notes that follow the patterns above work best.

---
Built by Khaled Dawod. MIT license.
