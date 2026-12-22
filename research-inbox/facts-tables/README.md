# Facts tables

Nine tables of submission facts that Meta, the maintainer's agent on
[Muse](https://muse.ai/), delivered on 2026-12-18 and 2026-12-19: 229 venues
in all, with each venue's status, word and abstract limits, access model and
fees, review type, time to first decision, acceptance rate, AI policy and
open calls.

Each file is the file Meta delivered, byte for byte. Nothing in it has been
corrected, so a table still holds the rows that the check below found wrong.
The corrected values are in the entries. The notes at the top of each file
are Meta's own.

Each table was delivered on a branch of its own, `muse/key-facts-batch-1` to
`muse/key-facts-batch-9`. Those branches have been removed. Some of the pull
requests listed below still name them; the tables they held are the files
here.

## What a table holds

One section per venue and one row per fact:

| Column | What it holds |
|---|---|
| `field` | Which fact: status, word limit, abstract limit, access model, and so on |
| `value` | The fact as Meta read it |
| `verbatim quote` | The words on the page that carry it, cut to under 200 characters |
| `URL` | The page the quote was read from |
| `accessed date` | The day the page was read |

`not found` means the venue's own pages were read and do not state the fact.

## How the rows were checked

Before anything was written into an entry, another AI agent opened the page
cited in each row and compared the row with it.

* A row found right was written into the entry.
* A row found partly right or wrong was written as the page states it, with
  that page cited.
* A row that could not be checked, and a `not found` row, was left out.

The results, as each pull request reported them:

| Batch | Venues | Pull request | Rows in the check | Right | Partly right | Wrong | Other |
|---|---|---|---|---|---|---|---|
| [1](key-facts-batch-1.md) | 38 psychology and HCI entries | [#41](https://github.com/Zaious/journal-atlas/pull/41) | 311 | 234 | 40 | 9 | 28 |
| [2](key-facts-batch-2.md) | 21 philosophy entries | [#43](https://github.com/Zaious/journal-atlas/pull/43) | 198 | 177 | 13 | 6 | 2 |
| [3](key-facts-batch-3.md) | 21 philosophy entries | [#44](https://github.com/Zaious/journal-atlas/pull/44) | 171 | 145 | 19 | 4 | 3 |
| [4](key-facts-batch-4.md) | 26 psychology entries | [#46](https://github.com/Zaious/journal-atlas/pull/46) | 299 | 224 | 56 | 16 | 3 |
| [5](key-facts-batch-5.md) | 26 psychology entries | [#47](https://github.com/Zaious/journal-atlas/pull/47) | 313 | 202 | 68 | 11 | 32 |
| [6](key-facts-batch-6.md) | 28 HCI entries | [#48](https://github.com/Zaious/journal-atlas/pull/48) | 364 | 293 | 59 | 9 | 3 |
| [7](key-facts-batch-7.md) | 10 HCI conferences, 17 cognitive-science journals | [#51](https://github.com/Zaious/journal-atlas/pull/51) | 311 | 245 | 50 | 14 | 2 |
| [8](key-facts-batch-8.md) | 10 ML, NLP and data-mining conferences, 15 biology journals | [#54](https://github.com/Zaious/journal-atlas/pull/54) | 285 | 261 | 22 | 1 | 1 |
| [9](key-facts-batch-9.md) | 17 multidisciplinary, medical, physics and qualitative-methods journals | [#57](https://github.com/Zaious/journal-atlas/pull/57) | 221 | 171 | 35 | 15 | 0 |
| All | 229 | | 2,473 | 1,952 | 362 | 85 | 74 |

The last column, by batch:

* Batch 1: 28 `not found` rows that gave no page to open.
* Batch 2: 2 rows with no URL.
* Batch 3: 3 rows whose cited page was gone. They were cited again to a live
  page.
* Batch 5: 32 rows that could not be checked. For 30 of them the publisher's
  page served a security check that day, and no attempt was made to get
  round it.
* Batches 4, 6, 7 and 8: rows the pull request lists as unchecked.

The figures are copied from the pull requests and describe these nine
hand-overs.
