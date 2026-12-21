# Automation Scripts

> Moved here from the [README](../README.md) on 2026-12-18; the text is unchanged apart from heading levels and relative links.


13 scripts in `skills/journal-atlas/scripts/` plus 10 pipeline scripts in `scripts/spine/` — all Python 3.10+, MIT-licensed. Run from the skill root: `cd skills/journal-atlas && python scripts/<name>.py`.

Everything in the main table is standard-library only. The `spine/` pipeline scripts need `pyalex` and network access, and are for corpus maintenance rather than day-to-day use.

| Script | Purpose | Typical use |
|--------|---------|-------------|
| `query_journals.py` | Structured boolean filter (publisher, OA model, h-index, quartile, AI policy, embargo, methodology, submission language, word limit or limit in Chinese characters) | `--field psychology --quartile Q1 --no-ai-permission-gate` |
| `fit_score.py` | Weighted soft-fit scoring + hard constraint elimination. A topic gets full marks at a tenth of the venue's articles or at 500 articles; small tables stay near neutral. Venues matching at least one topic are listed first ([how it was set](status/TOPIC_SHARE_2026-12.md)) | `--topics "embodied cognition" --methodology theoretical --word-count 12000` |
| `similar_journals.py` | 8-dimension weighted similarity to a target | `--target phenomenology-and-the-cognitive-sciences --top-n 5` |
| `related_papers.py` | OpenAlex Works API search within a target journal | `--journal pcs --keywords "embodied cognition,self-state"` |
| `import_openalex.py` | Generate a v1.3-conformant entry from OpenAlex | `--issn 1568-7759 --field psychology --dry-run` |
| `validate_structure.py` | Schema validation; runs in CI on every PR | (run without arguments to validate everything) |
| `bundle_for_upload.py` | Merge journal files for ChatGPT GPT (20-file limit) | `--out-dir dist/` |
| `update_metrics.py` | Refresh OpenAlex metrics in existing entries; propose diffs | `--field psychology --apply` |
| `topic_trend_scan.py` | Scan a journal's recent publication topics; keyword presence check | `--issn 0959-3543 --keywords "BDSM,autoethnography"` |
| `query_spine.py` | Breadth query across all 166,821 spine journals, cross-referenced against the curated set | `--issn 0959-3543` / `--cas-zone 1,2 --uncurated-only` |
| `lint_content.py` | Content-semantics checks beyond schema: uncited high scores, Sourced placeholders, missing `signal_quality`. Runs in CI against a frozen baseline | (run without arguments) |
| `package_for_claude_ai.py` | Build the claude.ai chat-mode upload zip | `--out-dir dist/` |

Corpus-maintenance pipelines under `scripts/spine/` (require `pyalex`): building the ISSN spine, enriching methodology evidence from OpenAlex counts, and `detect_defunct.py`, which screens for journals that have stopped publishing. That last one **reports rather than applies** — its first full run called 20 entries ceased and at least 6 turned out to be actively publishing, because OpenAlex indexes small, humanities and non-English venues poorly. Marking a live journal "ceased" is a false claim about a real organisation, so writing a banner requires a human-verified list.

Full setup and example workflows in [scripts/README.md](../skills/journal-atlas/scripts/README.md).
