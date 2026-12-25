# Scripts

Automation tools for Journal Atlas. All scripts are Python 3.10+ and licensed under MIT (see [LICENSE-CODE](../../../LICENSE-CODE)).

**Working directory**: any. The scripts find the entries from their own location. The commands below are written for the skill's folder (`skills/journal-atlas/`).

| Script | Purpose | Status |
|--------|---------|--------|
| `query_journals.py` | **Structured boolean queries** over the knowledge base (publisher, OA model, h-index, quartile, AI policy, embargo, methodology). Outputs table/csv/json/markdown. Leaves out venues that take no submissions unless `--include-ceased` is given, and prints how many were left out only because a value is unknown. | ✅ Implemented |
| `fit_score.py` | **Paper-vs-journal fit scoring** with weighted soft-fit dimensions and hard-constraint elimination. Use for full recommendation workflow. | ⚠️ v0.1 — needs validation against backtest data once seed grows |
| `similar_journals.py` | **Find journals most similar to a target** across topics, methodology, publisher, OA model, h-index, word limit, AI policy, embargo. `--target` takes the entry's file name or a part of it. | ✅ Implemented |
| `query_calls.py` | **Open calls for papers** by topic and deadline: special issues and conference deadlines recorded in the entries, then calls listed by aggregator sites, with their source and how far the venue behind each could be checked. | ✅ Implemented |
| `related_papers.py` | **Find papers within a target journal** most relevant to user keywords. Reads OpenAlex; works without a key. `--journal` takes a file name, an abbreviation or a title. | ✅ Implemented |
| `import_openalex.py` | Auto-populate a new journal entry from OpenAlex (Identity / Metrics / Subject Density / OA). Uses pyalex (MIT). | ✅ Implemented |
| `validate_structure.py` | Check journal `.md` files match TEMPLATE schema. Runs in CI on every PR via `.github/workflows/validate.yml`. | ✅ Implemented |
| `bundle_for_upload.py` | Pack all entries, conferences included, into at most 20 files for a ChatGPT project, with an index and a text for the instructions field. For claude.ai use `package_for_claude_ai.py`. | ✅ Implemented |
| `update_metrics.py` | Refresh OpenAlex-derived metrics in existing entries; propose diffs (dry-run by default; `--apply` to write). Writes the date to "Metrics refreshed", never to "Last verified". | ✅ Implemented |
| `check_docs.py` | Check the documentation: links, headings, counts, matching English and Chinese versions. `--expired-calls` and `--monthly-report` only report. Runs in CI. | ✅ Implemented |
| `build_topic_words.py` | Rebuild `references/topic_words.json`, with which `fit_score.py` reads ordinary topic words. Run after adding entries. Needs the network, or a saved list of topics as its argument. | ✅ Implemented |
| `topic_trend_scan.py` | Scan a journal's recent publication topics; optionally check for specific keyword presence. Works without a key. Cached 30 days in `~/.cache/journal-atlas/`. | ✅ Implemented |
| `collect_calls.py` | Read the calls for papers from every site that has a parser (`cfp/sources/`, one module per site) and update `data/calls-for-papers/`. Each record also says what could be checked about its venue: an entry, signals from the ISSN spine and the institution list, or "unverified". Never writes to an entry. See [the dataset's README](../../../data/calls-for-papers/README.md). | ✅ Implemented (PhilEvents, LINGUIST List, University of Pennsylvania and three conference lists; WikiCFP has a parser and is not used) |
| `validate_calls.py` | Check `data/calls-for-papers/` against its schema: no people, no text of an announcement, a verification status on every record. Runs in CI. | ✅ Implemented |

### `spine/` — coverage backbone (v2)

The [`spine/`](spine/) subsystem builds an ISSN-keyed database of *facts* joined
from six license-clean sources (OpenAlex · DOAJ · JUFO · CAS 中科院分区 ·
Retraction Watch · Norwegian Register) — the **breadth** half of the atlas,
scaling toward ~228k journals. The curated `references/journals/**.md` entries
remain the **depth** half. See [spine/README.md](spine/README.md) and the
architecture in [docs/ATLAS_V2_DESIGN.md](../../../docs/ATLAS_V2_DESIGN.md).

```bash
python spine/build_spine.py --sample-issns 0028-0836,1046-1310 --out sample_spine.db
```

### When to use `query_journals.py` vs `fit_score.py`

| You need to... | Use |
|----------------|-----|
| List journals matching criteria (Q1, Sage, h-index > 100, no AI gate, etc.) | `query_journals.py` |
| Rank journals by how well they match a specific paper | `fit_score.py` |
| Both: filter first, then rank survivors | `query_journals.py` → `fit_score.py --fields <filtered>` |

## Setup

```bash
# Only import_openalex.py, update_metrics.py and spine/ need this
pip install -r scripts/requirements.txt
```

If `OPENALEX_API_KEY` is set, the scripts that read OpenAlex use it. A key is free
([openalex.org/settings/api](https://openalex.org/settings/api)) and gives a larger
daily allowance. No script sends an email address, and `OPENALEX_EMAIL` is no
longer read.

## Common Workflows

### Adding a new journal

```bash
# Dry-run first to preview the generated entry
python scripts/import_openalex.py --issn 0144-929X --field hci --dry-run

# When happy, write the file
python scripts/import_openalex.py --issn 0144-929X --field hci

# Validate before committing
python scripts/validate_structure.py references/journals/hci/behaviour-and-information-technology.md

# Then open the file and fill in the *(fill manually)* sections —
# especially Soft Metadata and Strategic Notes (the core value)

# At the end, rebuild the two lists that are made from the entries (topic words, method names)
python scripts/build_topic_words.py
python ../../demo/backend/build_method_vocabulary.py
```

### Validating the whole knowledge base

```bash
# Human-readable output
python scripts/validate_structure.py

# JSON output (for tooling / CI)
python scripts/validate_structure.py --json
```

### Scoring a paper against the knowledge base

```bash
# Quick CLI form
python scripts/fit_score.py \
    --topics "Mobile Health and mHealth Applications,Innovative Human-Technology Interaction" \
    --methodology "qualitative interviews" \
    --word-count 7000 \
    --apc-budget 0 \
    --ai-usage editing \
    --fields hci,medical,conferences/hci

# Or use a JSON paper description
python scripts/fit_score.py --paper-json my-paper.json --top-n 10
```

### Bundling for ChatGPT, packaging for claude.ai

```bash
# At most 20 files, in dist/chatgpt/ under the current folder
python scripts/bundle_for_upload.py

# For ChatGPT's Free plan
python scripts/bundle_for_upload.py --max-files 5

# The zip for claude.ai's Skills upload
python scripts/package_for_claude_ai.py
```

### Refreshing metrics from OpenAlex

```bash
# Dry-run: show diffs for all entries
python scripts/update_metrics.py

# Limit to one field
python scripts/update_metrics.py --field psychology

# Apply changes (rewrites files, dates them in "Metrics refreshed", adds a Changelog row)
python scripts/update_metrics.py --apply

# Then review with git diff before committing
git diff references/journals/
```

### Refreshing the calls for papers

```bash
# From the repository's root. Read every site, print the summary, write nothing
python skills/journal-atlas/scripts/collect_calls.py --dry-run

# Read and rewrite data/calls-for-papers/ (5 seconds between requests; pages are cached)
python skills/journal-atlas/scripts/collect_calls.py

# No network: mark expired calls, link calls to entries added since, redo the candidate list
python skills/journal-atlas/scripts/collect_calls.py --no-read

# The journal lookups need the ISSN spine (spine/README.md); it is found at
# spine/journal_spine.db, or name another one. Without it the signals already written are kept
python skills/journal-atlas/scripts/collect_calls.py --no-read --spine path/to/journal_spine.db

# The address and listed-host lookups need the institution list, cut from a ROR data dump
# that is already on disk; it is written to spine/institutions.json and found there
python skills/journal-atlas/scripts/spine/build_institutions.py path/to/ror-data.zip
python skills/journal-atlas/scripts/collect_calls.py --no-read --institutions path/to/institutions.json

python skills/journal-atlas/scripts/validate_calls.py
```

### Structured queries (no AI needed)

```bash
# All Sage journals
python scripts/query_journals.py --publisher Sage

# HCI journals with h-index >= 100, sorted by h-index
python scripts/query_journals.py --field hci --min-h-index 100 --sort-by h_index

# Psychology journals without AI permission gate
python scripts/query_journals.py --field psychology --no-ai-permission-gate

# HCI conferences ("hci" alone means the journals)
python scripts/query_journals.py --field conferences/hci

# Q1 or Q2 journals (few entries state a quartile; the output says how many do not)
python scripts/query_journals.py --quartile Q1,Q2

# Journals that accept interview studies at 3/5 or higher
python scripts/query_journals.py --methodology "qualitative interviews" --min-methodology-score 3

# Markdown output for embedding in docs
python scripts/query_journals.py --field psychology --format markdown

# JSON for tooling
python scripts/query_journals.py --field psychology --format json
```

### Finding journals similar to a target

```bash
# What journals are most like Behaviour & Information Technology?
python scripts/similar_journals.py --target behaviour-and-information-technology

# Limit search to one field, show top 10
python scripts/similar_journals.py --target teaching-and-teacher-education --field education --top-n 10

# JSON for tooling
python scripts/similar_journals.py --target computers-and-education --format json
```

### Finding related papers within a target journal

```bash
# What has JMIR published on nurses and scheduling recently?
python scripts/related_papers.py \
    --journal JMIR \
    --keywords "nurses,scheduling,shift work"

# Limit to last 3 years, top 5
python scripts/related_papers.py \
    --journal teaching-and-teacher-education \
    --keywords "reading habits,teachers as readers" \
    --years 3 --top-n 5

# Markdown for embedding in a cover-letter draft
python scripts/related_papers.py \
    --journal behaviour-and-information-technology \
    --keywords "nurses,mobile app" \
    --format markdown
```

### Scanning a journal's recent topic distribution

```bash
# Default: last 3 years, top 15 topics
python scripts/topic_trend_scan.py --issn 0144-929X

# Longer window
python scripts/topic_trend_scan.py --issn 0144-929X --years 5

# Specifically check for topic keywords (useful for "is journal X still publishing on Y?")
python scripts/topic_trend_scan.py --issn 0144-929X \
    --keywords "nurses,scheduling,interviews"

# Refresh cache
python scripts/topic_trend_scan.py --issn 0144-929X --refresh
```

## Design Principles

- **Propose, don't overwrite.** Scripts that modify journal data generate diffs for human review. They never auto-commit.
- **Minimal dependencies.** `pyalex` + standard library. No web frameworks.
- **Dry-run by default where applicable.** Destructive or write-heavy operations default to preview mode.
- **CI-friendly.** Every script supports `--json` output (where meaningful) and uses standard exit codes.
