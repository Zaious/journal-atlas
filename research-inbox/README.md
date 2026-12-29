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
Copy what the source says. Do not summarise, rate or infer; the one
exception is marking two rows as one submission, under the rules below.

Header, exactly:

```
reporter,source_url,paper,journal_name,entry,submission_id,submitted,outcome,decided,notes
```

| Column | What goes in it |
|---|---|
| `reporter` | The author as the source names them, e.g. `Ann Lee`. The entry line does not repeat it: it says `an author's public submission log`, and the check matches the two by the host of the link. |
| `source_url` | The `https://` page this row was read from (the paper's own page if there is one, else the index). |
| `paper` | The source's own label for the manuscript, e.g. `Paper 15`. |
| `journal_name` | The journal as the source writes it. |
| `entry` | The Atlas entry path under `skills/journal-atlas/references/journals/` without `.md`, e.g. `ai-society/technology-in-society`. Blank if the journal is not in the Atlas. |
| `submission_id` | The manuscript ID if the source gives one, else blank. |
| `submitted` | `YYYY-MM-DD`, or blank if the source gives no date. |
| `outcome` | The decision in the source's words: `desk rejected`, `rejected after review`, `under consideration`, `transferred to <journal>`, … |
| `decided` | `YYYY-MM-DD` of that decision, or blank. A date the source gives for something else (a submission, a later step) does not go here. |
| `notes` | Anything the source says that a reader needs, e.g. `index row only, no paper page`. |

## Two rows, one submission

A source sometimes lists the same submission twice, for example under an
early label and again under a later, longer title. Both rows stay in the
ledger, because both are what the source says. The later one is marked so
it is not counted twice. This marker is the only inference a ledger may
record, and it has rules.

**Form.** The `notes` cell of the row not to be counted starts with
`same submission as <paper>: ` followed by the evidence, e.g.
`same submission as Paper 06: same journal; title extends Paper 06's; no paper page or submission ID of its own; index lists Paper 06 as "Developmental Submission - Summary Archived"`.
Anything the cell held before goes after the evidence.

**When it may be used.** All of these hold:

1. Same reporter and same journal as the row it points to.
2. The source gives the marked row no submission ID, or the same one. Two
   different IDs are two submissions, whatever the titles say.
3. The evidence names what in the source links the two: a shared or
   extended title, a missing paper page or ID, the source's own label for
   one of them. "Probably the same" without a reason is not evidence.
4. It points to the row that is counted. A marked row never points to
   another marked row.

**Who decides.** A research pass may propose a marker; the pull request
that adds it says so in its description, and the maintainer accepts or
rejects it at review. Where the evidence is weaker than the rules above,
leave both rows counted and say in the PR description why they might be one.

**In the entry.** The report line counts the submission once. Its `notes`
names both labels, so a reader can find either row in the source.

## Rows not used

A report goes into an entry only if it can inform the choice of venue: a
decision and what led to it, the time a step took, the number of reviewers
or rounds, the reviewers' tone, the reason for a desk rejection, how an APC
was handled. A bare publication or acceptance announcement, or a paper the
author withdrew or retired, tells a reader nothing about the venue. Such a row
stays in the ledger, because it is what the source says, and its `notes` cell
starts `not used: <reason>`, e.g. `not used: publication announcement only`.

A row whose `outcome` is still open (`under review`, `under consideration`,
`submitted`) needs no mark. It is not counted, and the entry does not mention
it, because the paper may still be in anonymous review.
It is not counted and no report line is expected for it.

## What the check enforces

* Every row has a reporter, an https source, a journal name and an outcome;
  dates are ISO or blank; `entry` names an existing file or is blank.
* For a reporter with a ledger, an entry carrying a report line from that
  reporter must have ledger rows, and its `submissions:` must equal the
  number of rows for that entry.
* Rows whose entry has no line yet are listed as pending. They do not fail
  CI, so a ledger can be merged before the entries are written;
  `check_inbox.py --strict` makes them fail.
* A `same submission as <paper>:` row is not counted. CI fails when the
  marker matches no row or more than one row of the same reporter and
  journal, points to a marked row, joins two different submission IDs, or
  has nothing after the colon.

## Facts tables

A research pass can also hand over a table of facts with a quote and a URL
for each row, instead of a ledger of submissions. The nine tables delivered
in December 2026 are kept in [`facts-tables/`](facts-tables/README.md) as
delivered, with the result of the row-by-row check that came before they
were written into the entries. `check_inbox.py` does not read them.

## Accounts of submission and review

A research pass can also hand over what authors and editors have said in
public about a journal: one row per account, with the link, the date, the
role of the speaker, a restatement and a few words of the original. The file
stays as delivered. The first one is
[`soft-traces-20.md`](soft-traces-20.md), a trial on 20 journals delivered on
2026-12-28 to see how much of this can be found at all.

Before anything was written into an entry, another AI agent opened the page
of each row and compared the row with it:

| Result | Rows |
|---|---|
| The page says what the row says | 18 |
| Partly right | 4 |
| Page could not be read by the checking agent | 7 |
| All | 29 |

* **Partly right.** *Philosophia Mathematica*: the page has no question about
  why a revision was offered. *eLife*, row of 2023-08-31: three of the four
  rounds were at another journal and one at eLife. *Journal of Librarianship
  and Information Science*: the seven papers answered an invitation after a
  conference, which the row leaves out. 問題與研究, row of 2023-04-24: the page
  does not say that both quantitative and qualitative methods are accepted,
  and the remark on scope was made by an editor of another journal.
* **Could not be read.** *Academy of Management Journal*, *Surveillance &
  Society* and *Discourse Studies*, one row each; the second row of *TESOL
  Quarterly*; the third row of *American Ethnologist*; the two Facebook rows
  of 問題與研究. None of them was used at first; see "Pages the checking
  agent could not read" below.
* **Used in the entries.** 19 rows, in 11 entries: what editors said is under
  `### Editorial Statements`, what authors said is under `### Reviewer Pool
  Characteristics`. An account the journal chose and published itself is
  labelled so.
* **Read and not used.** Three rows that cannot inform the choice of a venue:
  a testimonial on the *PLOS ONE* site, an account in *TESOL Quarterly* that
  was already old in 2005, and the row on the seven invited papers.
* 問題與研究 (*Wenti yu Yanjiu*) and *Issues & Studies* are two journals of one
  institute. The file gives them as one name; the rows are about the first.

### Second file: 40 journals

[`soft-traces-40.md`](soft-traces-40.md), delivered on 2026-12-28, covers 40
journals in ten fields. It stays as delivered except for one link, which now
goes to the DOI of the article. The rows were checked the same way:

| Result | Rows |
|---|---|
| The page says what the row says | 63 |
| Partly right | 3 |
| Page could not be read by the checking agent | 27 |
| All | 93 |

* **Partly right.** 台灣政治學刊: the page describes how the editors check review
  reports, but not reports of four to five pages, nor that the board settles
  disputes. *Journal of International Business Studies*, the figures by round:
  they are for the first, second and third revision, not for the first review
  of a new paper. *Journal of Informetrics*: the page confirms the resignation
  of the board, but not that the editor-in-chief stayed on for papers under
  review.
* **Could not be read.** *Management Science*, four rows; *MIS Quarterly*,
  *Sociological Theory*, *Communication Theory*, 臺灣傳播學刊, *Journal of
  Research in Science Teaching* and *Journal of Teacher Education*, two rows
  each; *Comparative Political Studies*, *Journal of Political Economy*,
  *Strategic Management Journal*, *Journal of Management*, *Journal of
  International Business Studies*, *Political Communication*, 新聞學研究,
  *Educational Evaluation and Policy Analysis*, *Journal of Informetrics*,
  *Mind* and *Hypatia*, one row each. None of them was used at first; see
  the next section.
* **Used in the entries.** 50 rows, in 26 entries, in the same two sections as
  before. Of the rows that are partly right, only what the page says was used.
  Statements by editors who have left are marked "Superseded", other
  statements older than five years "Older".
* **Read and not used.** 16 rows: the entry already had the same or a newer
  fact, or the row does not help an author to choose a venue.

### Pages the checking agent could not read

Some pages refuse the checking agent but open for the collecting agent. For
these the collecting agent copies the passage that a row rests on, two to five
sentences, into a separate file. The checking agent then compares the row with
the passage instead of the page. The file with the passages is not published
here: this repository holds facts and links, not other people's text.

This is a weaker check than opening the page, so it is named wherever it was
used: the source in the entry reads "read 2026-12-28, from a transcribed
passage", and the changelog says that the page was not opened again.

The first such file came on 2026-12-28, for the 34 rows of the two files above
that could not be read:

| Result | Rows |
|---|---|
| The passage supports the row, and it was used | 25 |
| Passage delivered, not used | 5 |
| No passage: the page did not open, or the text is not on it | 4 |
| All | 34 |

* **How far the copying can be trusted.** Two rows whose pages the checking
  agent can open were mixed in, without saying which. Both passages match the
  page word for word.
* **Used.** 25 rows, in 19 entries. Only what the passage itself says was
  used, also where the row says more.
* **Not used.** *Discourse Studies*: the passage is about a rejection by
  another journal. *Journal of Informetrics*: the entry already had the
  resignation of the board, and the passage does not confirm the rest of the
  row. *Communication Theory* (interview with the first editor), *Journal of
  Teacher Education* (2011) and *Hypatia* (2013): nothing that helps an author
  to choose a venue.
* **No passage.** The two Facebook rows of 問題與研究, the Facebook video of
  *Journal of Research in Science Teaching*, and *Educational Evaluation and
  Policy Analysis*.

Later files come with a passage for every row, so that no row waits for a
second delivery.

### Third file: pages of Springer Nature

[`springer-pages.md`](springer-pages.md) (2026-12-29) holds 218 rows from 35
pages for authors of nine journals and of their publisher. The pages had not
opened for the checking agent since 2026-12-25, so every row was checked
against its passage, and the entries say so.

| Result | Rows |
|---|---|
| Used, in 8 entries | 76 |
| The entry already had it from another page | 5 |
| About the former publisher's page, not used | 10 |
| Not used for another reason | 31 |
| "Not stated" on the page | 96 |
| All | 218 |

* **How far the copying can be trusted.** For 14 rows an archived copy of the
  page from November or December 2026 could be read. All 14 passages match it
  word for word.
* **Former publisher.** *International Journal of Artificial Intelligence in
  Education* left Springer for Elsevier on 1 January 2026, and became fully
  open access. The old guidelines are still online, and rows 23 to 43 describe
  them. Its entry was written from the present publisher's pages instead.
* **"Not stated" does not hold for nine rows.** The box with a journal's
  figures did not load for the collecting agent. Archived copies of the home
  pages show the days to a first decision for eight of the journals, and an
  acceptance rate for one; the entries cite those copies.
* **One deadline added.** Row 132 found none for the open collection of
  *Journal of Medical Case Reports*; an archived copy of 23 December 2026
  shows 5 August 2027.
* **Not used for another reason.** A call whose deadline had passed, rows from
  pages that only list other pages, and general statements of the publisher.

### Fourth file: editors' statements and authors' accounts for 40 journals

[`soft-traces-40b.md`](soft-traces-40b.md) (2026-12-29) holds 99 rows about 37
journals; nothing was found for three (*American Journal of Education*,
*Journal of Personality*, *Journalism Studies*).

| Result | Rows |
|---|---|
| Used, in 30 entries | 74 |
| The entry already had it | 8 |
| Not used | 17 |
| All | 99 |

* **How it was checked.** The page itself, or an archived copy, was opened and
  read again for most of the used rows. For 16 used rows the page did not open
  for the checking agent (*Ethics*, *Psychological Bulletin*, *Communications of
  the ACM* and others). They were checked against the transcribed passage, the
  entries say so, and details that the passage does not show were left out.
* **One error found.** Row 95 said that both editors joined the board in 2023;
  the page says it of one, and the other had been on the board for four years.
  The row is corrected.
* **Not used.** Row 47 is a private decision letter that someone put on a site
  for homework. Row 89 is a general talk on how to publish, not about *The
  Library Quarterly*. The rest is old and replaced by newer figures, or does
  not help an author to choose a venue.
* **Surveys among authors.** Figures of the APA Journal Surveys are given with
  the association's own warning that most acceptance rates in them are widely
  believed to be too high.
