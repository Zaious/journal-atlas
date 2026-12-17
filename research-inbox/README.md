# Research inbox

Raw findings from research passes, before they are written into journal
entries. A research pass (a person or an agent) that finds a source
recording submissions, such as an author's public submission log, opens a
pull request that adds a ledger here. It does not edit the entries. A
maintainer checks each row against the source, then writes or updates the
`### First-hand reports` lines in the entries in a separate change.

`skills/journal-atlas/scripts/check_inbox.py` runs in CI and keeps the
ledgers and the entries consistent.

## Ledger format

One CSV file per source, named `YYYY-MM-DD-<reporter-or-source>.csv`
(UTF-8, comma-separated, quote a field that contains a comma). One row per
submission, including submissions to journals that are not in the Atlas.
Copy what the source says. Do not summarise, rate or infer.

Header, exactly:

```
reporter,source_url,paper,journal_name,entry,submission_id,submitted,outcome,decided,notes
```

| Column | What goes in it |
|---|---|
| `reporter` | The author as the source names them, e.g. `Frank C. Gahl`. Must match the `reporter:` field the entry line will use. |
| `source_url` | The `https://` page this row was read from (the paper's own page if there is one, else the index). |
| `paper` | The source's own label for the manuscript, e.g. `Paper 15`. |
| `journal_name` | The journal as the source writes it. |
| `entry` | The Atlas entry path under `skills/journal-atlas/references/journals/` without `.md`, e.g. `ai-society/technology-in-society`. Blank if the journal is not in the Atlas. |
| `submission_id` | The manuscript ID if the source gives one, else blank. |
| `submitted` | `YYYY-MM-DD`, or blank if the source gives no date. |
| `outcome` | The decision in the source's words: `desk rejected`, `rejected after review`, `under consideration`, `transferred to <journal>`, … |
| `decided` | `YYYY-MM-DD` of that decision, or blank. A date the source gives for something else (a submission, a later step) does not go here. |
| `notes` | Anything the source says that a reader needs, e.g. `index row only, no paper page`. |

## What the check enforces

* Every row has a reporter, an https source, a journal name and an outcome;
  dates are ISO or blank; `entry` names an existing file or is blank.
* For a reporter with a ledger, an entry carrying a report line from that
  reporter must have ledger rows, and its `submissions:` must equal the
  number of rows for that entry.
* Rows whose entry has no line yet are listed as pending. They do not fail
  CI, so a ledger can be merged before the entries are written;
  `check_inbox.py --strict` makes them fail.
