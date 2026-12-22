# AGENTS.md

A guide for AI agents working in this repository, in the original or in a
fork. It assumes nothing beyond the files in the repository. People should
start with [README.md](README.md) and [CONTRIBUTING.md](CONTRIBUTING.md); this
file gives the same rules in the order an agent needs them.

## What this project is

An open knowledge base of what decides whether a submission survives at a
journal or conference (enforced word limits, fees, AI rules, how reviewers
treat a method), with an agent skill that recommends venues from it. No
publisher runs it. The entries are Markdown under CC BY-SA 4.0 and the code is
MIT, so anyone can fork both and keep them going.

The work has two halves, and it helps to know which one a task belongs to:

- **Building the collection.** One Markdown entry per venue, written from the
  venue's own public pages and other public sources. Mostly an AI does this,
  under the rule in the next section.
- **Answering from it.** The skill in `skills/journal-atlas/` reads the entries
  and answers an author's question. Code does the ranking
  (`scripts/fit_score.py`: hard constraints eliminate, weighted dimensions
  score, and every score comes with the share of it that rests on evidence). A
  language model explains the result. It never sets the order.

What it is not: a blacklist of predatory journals, a ranking of journal
quality, or a replacement for reading the author guidelines.

## The one rule

**A fact with a source URL, or a blank with a recorded reason.**

Everything else follows from it:

- Do not fill a field from what you remember about a venue. If you did not
  read it on a page you can link, it is a blank.
- A blank is a correct result. Write why it is blank (`page not found`,
  `the guidelines do not say`, `SciRev returned 0 reviews`).
- Store the fact in your own words with its link and the date you read it. Do
  not paste policy text, announcements, forum posts or abstracts.
- A subjective claim (reviewer culture, how a venue treats a sensitive topic)
  needs a source like any other. Describe; do not judge.
- If a site refuses automated reading (HTTP 401, 403 or 429, a challenge page,
  a captcha), stop for that site. Use another public source or leave the blank.
  Do not switch tools to get past the refusal.
- No Impact Factor figures and no third-party email addresses in an entry. The
  content check rejects both.
- A first-hand report records what a person says happened to their own
  submission or review, with their consent. Never write one from inference.
- The tier in an entry's banner says how far the evidence was checked. No tier
  means a person verified the entry. Do not raise a tier without doing what
  the [tier system](README.md#tier-system) asks for it.
- Scripts send no email address and no personal name in any request.

The full method for researching a venue is
[docs/workorders/WO2_SOFT_METADATA_BATCH.md](docs/workorders/WO2_SOFT_METADATA_BATCH.md).

## Where things are

| Path | What it holds |
|---|---|
| `skills/journal-atlas/references/journals/<field>/` | The entries, one file per venue; `conferences/` holds conferences |
| `skills/journal-atlas/TEMPLATE.md` | The shape of an entry; its first line gives the schema version |
| `skills/journal-atlas/SKILL.md`, `CONSUMPTION_CONTRACT.md` | How an agent reads the entries and what it may conclude from them |
| `skills/journal-atlas/scripts/` | Scoring, queries, importers, validators ([README](skills/journal-atlas/scripts/README.md)) |
| `skills/journal-atlas-contribute/` | The skill that turns a researcher's experience into a report |
| `data/editorial-boards/`, `data/calls-for-papers/` | Separate datasets with their own README and rules; never written into entries |
| `research-inbox/` | Ledgers behind the first-hand reports |
| `commands/`, `.claude-plugin/` | Slash commands and plugin manifests |
| `docs/` | Design, governance, lineage, history; `docs/zh-Hant/` holds Traditional Chinese versions |
| `demo/` | The web demonstration: `backend/` (API) and `frontend/` (site) |

## Common tasks

**Add a venue.** From `skills/journal-atlas/`:

```bash
python scripts/import_openalex.py --issn <ISSN> --field <field> --dry-run
python scripts/import_openalex.py --issn <ISSN> --field <field>
python scripts/validate_structure.py references/journals/<field>/<file>.md
```

Then research the policy, format and soft-metadata sections from the venue's
own pages, following the rule above. File names are lowercase kebab-case, full
title, no leading article ([CONTRIBUTING.md](CONTRIBUTING.md#adding-a-new-journal)).
When the entries are done, rebuild the two word lists made from them:
`python scripts/build_topic_words.py` and
`python ../../demo/backend/build_method_vocabulary.py`.

**Update a venue.** Edit the file, add a Changelog row, and change
`Last verified` only if you read the official pages again.
`scripts/update_metrics.py` refreshes OpenAlex figures and dates them under
`Metrics refreshed`, not `Last verified`.

**Counts in the documentation.** A current count is wrapped in
`<!--n:...-->` markers and written by
`python skills/journal-atlas/scripts/sync_counts.py`. Never edit one by hand,
and never write a current count as a plain number.

**Documents in two languages.** A file in `docs/zh-Hant/`, and
`README.zh-Hant.md`, must keep the same headings, table rows and counts as its
English original. Change both in the same commit.

**Change the scorer or a validator.** Add or update a test in
`skills/journal-atlas/scripts/tests/`. A scoring change moves real rankings,
so say in the pull request which results moved and why.

**Disagree with a claim, or with a standard.** A wrong claim goes through the
[dispute process](docs/GOVERNANCE.md). If you think a standard is wrong (a tier
is too generous, a weight is off), that is what a fork is for: change the rule
in your copy and run your own corpus.

## Before you open a pull request

Run what CI runs, from the repository's root:

```bash
(cd skills/journal-atlas && python scripts/validate_structure.py)
python skills/journal-atlas/scripts/validate_boards.py
python skills/journal-atlas/scripts/validate_societies.py
python skills/journal-atlas/scripts/validate_calls.py
python -m pytest skills/journal-atlas/scripts/tests/
python skills/journal-atlas/scripts/check_inbox.py
python skills/journal-atlas/scripts/lint_content.py
python skills/journal-atlas/scripts/sync_counts.py --check
python skills/journal-atlas/scripts/check_docs.py
```

Changes under `demo/` also need `python -m pytest demo/backend/tests/`, and in
`demo/frontend/`: `npx tsc -b`, `npm run lint` and `npm run build`.

Report what you ran and what it printed. If a check fails for a reason you did
not cause, say so; do not loosen the check to get past it.

## Running your own copy

The entries, the skill and the scripts work from a clone with Python 3.10 or
later. The importers need `pip install -r skills/journal-atlas/scripts/requirements.txt`,
and the tests need `requirements-dev.txt` from the same folder.
OpenAlex works without a key, and `OPENALEX_API_KEY` raises the daily
allowance.

The web demonstration needs your own model API key and your own hosting; the
steps are in [demo/DEPLOY.md](demo/DEPLOY.md). Keys live in `demo/backend/.env`,
which is not in the repository. Never commit one, and never print one.

Nothing outside this repository is needed to add, check or score an entry. If
you find a step that does need something else, that is a defect in this file:
open an issue.
