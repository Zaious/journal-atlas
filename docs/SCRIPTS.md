# Automation Scripts

The scripts are in `skills/journal-atlas/scripts/`. They need Python 3.10 or
newer and are MIT-licensed. They find the entries by themselves, so you can call
them from any folder. The commands on this page are written for the root folder
of a clone of the repository.

## For choosing a venue

These need nothing but Python. Only `related_papers.py` and
`topic_trend_scan.py` use the network.

| Script | Purpose | Example arguments |
|--------|---------|-------------|
| `query_journals.py` | Filter by publisher, open-access model, fee, h-index, quartile, AI permission gate, embargo, accepted methods, submission language, word limit or limit in Chinese characters | `--field psychology --publisher Sage --min-word-limit 10000` |
| `fit_score.py` | Rank venues for one paper: hard constraints first, then a weighted score. A topic gets full marks at a tenth of the venue's articles, and 90 of 100 at 500 articles; small tables stay near neutral. Three eighths of the topic score is how near the rest of what the venue publishes is to the paper's topics ([how it was set](status/SCORING_2027-01-01b.md)). Venues that match at least one topic are listed first ([how it was set](status/TOPIC_SHARE_2026-12.md)) | `--topics "Mobile Health and mHealth Applications,Innovative Human-Technology Interaction" --methodology "qualitative interviews" --word-count 7000` |
| `similar_journals.py` | Venues similar to one venue, over eight dimensions | `--target behaviour-and-information-technology --top-n 5` |
| `query_calls.py` | Open calls for papers by topic and deadline: first the special issues and conference deadlines that the entries record, one per line with fee (usually free, an amount or unknown), length limit and AI rule, then the calls that aggregators list, with the source of each and what shows who is behind it. `--outcome journal` keeps the conferences whose accepted papers are published in a journal (also `proceedings`, `selected`, `abstracts`, `none`) | `--words "generative AI,human-AI" --within-days 90` |
| `related_papers.py` | Papers in one venue that match your keywords, from OpenAlex | `--journal JMIR --keywords "nurses,scheduling"` |
| `topic_trend_scan.py` | How many papers a venue published per OpenAlex topic; do given keywords occur? | `--issn 0144-929X --keywords "nurses"` |

```bash
python skills/journal-atlas/scripts/query_journals.py --publisher Sage --min-word-limit 10000
python skills/journal-atlas/scripts/fit_score.py --topics "Mobile Health and mHealth Applications,Innovative Human-Technology Interaction" --word-count 7000 --apc-budget 0 --ai-usage editing
python skills/journal-atlas/scripts/related_papers.py --journal JMIR --keywords "nurses,scheduling"
```

- **Topics**: ordinary words work. The entries use OpenAlex's topic names, and
  `fit_score.py` prints how it read each word. If it warns that a topic matches no
  venue, use one of the names it suggests or one from
  `skills/journal-atlas/references/topic_words.json`.
- **Lines that start with WARNING come first.** They say when the entries do not
  cover the subject well, when a topic finds nothing or too much, and when nobody
  has checked whether a venue takes the paper's language. The first places are
  then leads and not recommendations. A separate line says when the subject is
  covered but your own limits ruled out the venues on it, and which limits did.
- **Order**: venues on the subject come first; among them, those known to take the
  paper's language, then those that fit the budget. With several
  topics, a venue that matches little of them comes after those that match more.
  The strengths of the matches are added up, not counted:
  one strong match, or two weak ones, count for less than two good ones.
- **AI use**: `--ai-usage` takes `none` (the default), `editing` (AI only polished
  the author's own wording) or `drafting` (AI wrote some of the text).
- **Read what `fit_score.py` prints under each venue.** Hard blockers are not
  scored, with one exception: a venue that says it does not take the paper's subject
  comes after the others on it (`--subjects` gives the subject in your own words). A fee note that names an agreement or a waiver means: check that you
  are covered. Such venues come after those that fit your budget. The cost line
  includes submission fees and page charges that the entry records. A length note says when references do not count.
- **Venues that are no longer published or not open to submissions** are
  eliminated by `fit_score.py` and left out by the other two. To see them, add
  `--include-ceased` to `query_journals.py`. A venue that is paused until a date,
  or may be dormant, stays with a warning.
- **Folders**: `hci` means journals only. Use `conferences` for all conferences
  and `conferences/hci` for one area. The option is
  `query_journals.py --field` and
  `fit_score.py --fields`.
- **Unknown values**: `query_journals.py` prints how many venues it left out only
  because their entry does not state a value. They may fit.
- **OpenAlex without a key**: the network scripts work without one, within a small
  daily allowance that is shared by everyone on the same network. If
  `OPENALEX_API_KEY` is set, they use it (free, from
  [openalex.org/settings/api](https://openalex.org/settings/api)). They never
  send an email address.

## For taking the entries elsewhere

| Script | Purpose | Example arguments |
|--------|---------|-------------|
| `package_for_claude_ai.py` | Build the zip for claude.ai's Skills upload | `--out-dir dist` |
| `bundle_for_upload.py` | Pack all entries into at most 20 files for a ChatGPT project, with an index and a short text for the instructions field | `--out-dir dist/chatgpt` |

The number of files ChatGPT accepts in a project depends on the plan. For the
Free plan use `--max-files 5` with `bundle_for_upload.py`.

## For maintaining the entries

| Script | Purpose | Example arguments |
|--------|---------|-------------|
| `import_openalex.py` | Draft a new entry from OpenAlex. Needs `pyalex` and the network | `--issn 0144-929X --field hci --dry-run` |
| `update_metrics.py` | Refresh h-index, 2-year citedness, i10-index and works count from OpenAlex; shows the changes unless told to write them. Dates the refresh in "Metrics refreshed" and never changes "Last verified". Needs `pyalex` and the network | `--field psychology --apply` |
| `validate_structure.py` | Check that entries follow the template; fails when there is nothing to check. Runs in CI | (none: checks everything) |
| `compare_entries.py` | Show what your changes to entries change for an author: whether a paper can be recommended there, publication status, languages, fees, AI rule, length limit and deadlines, before and after. It does not say which version is right. Fails when a result changed and the entry's Changelog has no new row. Compares with the point where your branch left `origin/main`, uncommitted edits included. Runs in CI | `--base HEAD` |
| `lint_content.py` | Checks beyond structure: high scores without a citation, placeholders in Sourced entries, missing `signal_quality`, text that the rendered page hides; and, in every tracked file, paths on somebody's own drive. Runs in CI against a known list | (none) |
| `sync_counts.py` | Write the current numbers of entries into the documents | `--check` |
| `check_docs.py` | Check the documentation: links, headings, counts, and that the English and Chinese versions match. `--expired-calls` lists calls for papers whose deadline has passed; `--monthly-report` adds old entries and dead links. Runs in CI | (none) |
| `build_topic_words.py` | Rebuild `references/topic_words.json`, which turns ordinary words into topic names. Run it after adding entries. Needs the network, or a saved list of topics as its argument | (none) |
| `collect_calls.py` | Read the calls for papers from every site in use and update `data/calls-for-papers/`: one record per call, expired calls marked, calls linked to their entry, journals without an entry listed as candidates, and for every record what could be checked about its venue (an entry, or signals from the ISSN spine and the institution list where they are built locally). A call that rests on none of the [four grounds](../data/calls-for-papers/README.md#what-gets-in) is not written. Never writes to an entry. Waits between requests, obeys `robots.txt`, and skips a site that refuses automated reading ([format and rules](../data/calls-for-papers/README.md)). Needs the network | `--dry-run` |
| `check_call_pages.py` | Read the own page of each new call from Springer's and Taylor & Francis' lists and print what the lists do not say: an abstract that is due first, or a closed circle of authors. Decides nothing; corrections go in `overrides.json` |
| `validate_calls.py` | Check `data/calls-for-papers/`: known fields only, no people, no text of an announcement, links to entries that exist, every record resting on one of the four grounds. Runs in CI | (none) |
| `weekly.py` | Write what one week brought to `data/weekly/`, which the site shows at `/weekly/`: new calls, calls that close within two weeks, new venues, and fees, length limits and AI rules that changed on record. Compares the repository at the start of the week (Monday, UTC) with the working copy, so it needs the git history. Runs every Monday in CI, which opens a pull request | `--day 2027-01-03` |
| `query_spine.py` | Facts about journals beyond the entries. Needs a database that must be built first ([how](../skills/journal-atlas/scripts/spine/README.md)) | `--cas-zone 1,2 --uncurated-only` |

```bash
pip install -r skills/journal-atlas/scripts/requirements.txt
python skills/journal-atlas/scripts/validate_structure.py
```

The website keeps its own list of method names. After changing entries, rebuild it
as well:

```bash
python demo/backend/build_method_vocabulary.py
```

The scripts in `scripts/spine/` build that database and support maintenance; they
need `pyalex`. `build_institutions.py`, in the same folder, needs nothing: it cuts
the list of institutions that `collect_calls.py` checks addresses against from a
Registry (ROR) data dump already on disk. One of them, `detect_defunct.py`, looks for journals that have
stopped publishing. It **reports and does not change entries**: in its first full
run at least 6 of the 20 titles it called ceased were still publishing, because
OpenAlex covers small, humanities and non-English venues poorly. So a banner is
written only after a separate check.

More examples: [scripts/README.md](../skills/journal-atlas/scripts/README.md).
