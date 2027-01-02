# Journal Atlas

> 🌐 **Languages**: English | [繁體中文](README.zh-Hant.md)

[![License: CC BY-SA 4.0](https://img.shields.io/badge/Content-CC%20BY--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-sa/4.0/)
[![License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE-CODE)
[![Schema](https://img.shields.io/badge/Schema-v1.3-green.svg)](skills/journal-atlas/TEMPLATE.md)
[![Status](https://img.shields.io/badge/Status-Pre--release%20(seeding)-orange.svg)](#tier-system)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22272330.svg)](https://doi.org/10.5281/zenodo.22272330)

**An open knowledge base of what decides whether a submission survives — the part no journal index records — with an agent skill that recommends venues from it across publishers and reports how much evidence each score rests on. No publisher runs it, and anyone can fork it.**

For example: whether a length limit is enforced, what an author has to pay, whether text drafted with AI is allowed, how reviewers treat your method. We call this **soft metadata**. An AI collects it under one rule: a fact with a source URL, or a blank with a recorded reason.

### ▶ [Try it now — journal-atlas.chroniclecore.com](https://journal-atlas.chroniclecore.com)

Paste an abstract and get a ranked list with sources. No account, no install.

<img src="docs/media/readme-hero.png" width="720" alt="A two-sentence description of a paper, and under it three ranked journals, each with a fit score and the share of that score that had data behind it.">

*A real screening run on an example paper (corpus `jcdl2026-585-g18f50829`, 2026-12-25). The bar shows how much of the score had actual data behind it.*

## How It Works

```mermaid
flowchart LR
    A["Your paper,<br>in your own words"] --> B["AI reads it:<br>topics, method,<br>length, budget"]
    B --> C["Python code removes<br>what does not fit<br>and ranks the rest"]
    C --> D["AI explains<br>the result"]
    E[("One Markdown file<br>per venue, in Git")] --> C
    E --> D
```

The model does not set the order. Every score comes with the share of it that rests on evidence, and a missing fact is shown as missing. ([Paper](https://doi.org/10.1145/3805696.3846515), JCDL 2026: a worked example of generative information access, with the model kept out of the ranking.)

**What it holds:** <!--n:total-->1104<!--/n--> entries, <!--n:journals-->1049<!--/n--> journals and <!--n:conferences-->55<!--/n--> conferences, with the most in psychology, philosophy and human-computer interaction. An AI wrote them from public sources under the maintainer's direction; no person has checked them one by one, and <!--n:first_hand-->11<!--/n--> carry a first-hand report. They include 66 journals on Taiwan's core lists (TSSCI or THCI), 63 of which take manuscripts in Chinese (counted from the entries on 2026-12-25).

**What it does not hold:** software engineering, chemistry, and mathematics apart from mathematics education have no journal here, and the earth sciences, law, physics, nursing and game studies have a few each. [The numbers](#thin-and-missing-fields).

## Use It or Run It

- **On the website:** [journal-atlas.chroniclecore.com](https://journal-atlas.chroniclecore.com), with nothing to set up.
- **In your own AI tool:** a plugin for Claude Code, a skill for claude.ai, or a set of files for ChatGPT. See [Installation](#installation).
- **By address, with nothing to install:** add `https://api.journal-atlas.chroniclecore.com/mcp` to Claude or ChatGPT. [How to connect](https://journal-atlas.chroniclecore.com/connect/).
- **On your computer:** the scoring needs Python 3.10 or newer, no API key and no other package.

```bash
git clone https://github.com/Zaious/journal-atlas.git
cd journal-atlas
python skills/journal-atlas/scripts/fit_score.py --topics "Usability and User Interface Design" --methodology qualitative --word-count 7000 --apc-budget 0
```

To run the website yourself, see [demo/README.md](demo/README.md) (Python 3.11+, Node 18+ and a model API key).

**Found a mistake, or know a venue from experience?** Use the [form](https://journal-atlas.chroniclecore.com/contribute/), which needs no account, or open an issue. [Other ways to contribute](#contributing--the-two-things-that-actually-move-this).

> **Status (2026-12): Pre-release.** **<!--n:sourced-->114<!--/n--> Sourced** (each claim cites a source) · **<!--n:ai-->981<!--/n--> AI-Researched** (cited where a source was found, blank where not) · **<!--n:estimated-->0<!--/n--> Estimated** (from similar journals) · **<!--n:skeleton-->9<!--/n--> Skeleton** (structure only). None of these means that a person verified the entry; see [Tier System](#tier-system). The JCDL 2026 paper describes the 399-entry state at tag `jcdl2026`.

---

## Published version

The corpus keeps growing. A paper's numbers do not. So the state described by a
published paper is tagged and archived, and the live demonstration says which
commit it is currently serving — a reader who finds different figures can tell
"later version" from "that paper was wrong".

**Meng-Han Lee. 2026. Journal Atlas: Venue Fit Scoring Under Incomplete
Evidence, and the Corpus Method It Requires.** ACM/IEEE Joint Conference on
Digital Libraries (JCDL 2026), Demonstrations track.

| | |
|---|---|
| State the paper describes | tag [`jcdl2026`](https://github.com/Zaious/journal-atlas/releases/tag/jcdl2026) |
| Archived snapshot | [10.5281/zenodo.22272331](https://doi.org/10.5281/zenodo.22272331) |
| Cite the project as a whole | [10.5281/zenodo.22272330](https://doi.org/10.5281/zenodo.22272330) — resolves to the newest release |

Everything the paper measures is reproducible from that tag:

```sh
git checkout jcdl2026
python skills/journal-atlas/scripts/coverage_by_tier.py   # Table 1
cat docs/ENTAILMENT_AUDIT.md                              # the audit in Section 4
```

Use the **version** DOI when you mean the state a paper reports, and the
**concept** DOI when you mean the project. They differ by one digit and the
wrong one fails silently: the concept DOI follows the newest release, so a
citation using it stops matching the numbers it was meant to support.

---

## Quick Start

Type these in Claude Code, not in a terminal. First install the plugin:

```text
/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas
```

Restart Claude Code, then ask:

```text
/journal-atlas:ja-recommend I have a 7,000-word interview study of how nurses
use a scheduling app. Ethics approval, no budget for fees. Which journals fit?
```

You'll get a ranked recommendation with evidence citations from the knowledge base, hard-constraint elimination, and strategic notes. Where an entry records fallback venues after a rejection, you get those too; most entries do not record any yet. Venues with a recorded topic that matches your paper are listed first; venues without a match, or without topic data, come after them ([the rules and how they were tested](docs/status/TOPIC_SHARE_2026-12.md)). Among the matches, a venue whose fee is above your budget unless an agreement or a waiver covers it comes after those you can afford. When the entries hardly cover your subject, the result says so first.

### Try It Without Installing: **[journal-atlas.chroniclecore.com](https://journal-atlas.chroniclecore.com)** — live, no account, no install

[`demo/`](demo/) is the web app behind it, running the same pipeline the skill uses:
freeform description → `fit_score.py` screening across every entry → a
streamed recommendation. Three stages, no database, nothing you paste persisted between
requests.

It reuses `fit_score.py` unmodified rather than reimplementing the scoring, and
runs on either Gemini or Claude (`LLM_PROVIDER` in `.env`). Each candidate is
shown as an expandable card carrying its evidence tier and real cited article
counts — the visible proof that a recommendation is assembled from checkable
records rather than model recall.

Setup and launch instructions in [demo/README.md](demo/README.md).

---

## Installation

### Option 1: Claude Code via plugin marketplace (recommended)

In a Claude Code session:

```
/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas
```

If the session has no `/plugin` command, the same two steps work in a terminal:

```bash
claude plugin marketplace add Zaious/journal-atlas
claude plugin install journal-atlas@journal-atlas
```

To get a newer version later: `claude plugin marketplace update journal-atlas`, then `claude plugin update journal-atlas@journal-atlas`.

Restart Claude Code. Both skills (`journal-atlas` + `journal-atlas-contribute`) and all 8 slash commands become available. The commands carry the plugin's name: `/journal-atlas:ja-recommend`.

### Option 1b: Claude Code via manual `git clone` (fallback)

Clone into the **skills** folder; Claude Code loads the whole plugin from there, commands included:

```bash
# Windows PowerShell
git clone https://github.com/Zaious/journal-atlas.git $HOME\.claude\skills\journal-atlas

# macOS / Linux
git clone https://github.com/Zaious/journal-atlas.git ~/.claude/skills/journal-atlas
```

Restart Claude Code. To update, run `git pull` in that folder.

### Option 2: claude.ai

1. Clone this repo: `git clone https://github.com/Zaious/journal-atlas.git`
2. From the repo root, run `python skills/journal-atlas/scripts/package_for_claude_ai.py` (Python 3.10+, nothing to install). It writes `dist/journal-atlas-claude-ai-skill.zip`: the advisor skill, every entry and the scoring script.
3. In claude.ai, turn on code execution in the settings, then upload the ZIP: **Plugins → Add → Upload plugin**, or, where the sidebar still says **Customize**, **Customize → Skills → + → Create skill → Upload a skill** ([Anthropic's guide](https://support.claude.com/en/articles/12512180-using-skills-in-claude))

The package holds the advisor only. To share what you know about a journal, use the [form on the website](https://journal-atlas.chroniclecore.com/contribute/) or the plugin in Claude Code.

### Option 3: ChatGPT

1. Clone this repo
2. From the repo root, run `python skills/journal-atlas/scripts/bundle_for_upload.py`. It packs all entries into at most 20 files in `dist/chatgpt/`; `--max-files 5` makes fewer, larger ones for a plan with a lower limit
3. In ChatGPT, create a project and paste `dist/chatgpt/INSTRUCTIONS.txt` into the project's instructions
4. Upload the `.md` files from the same folder to the project, at most 10 at a time

ChatGPT reads the entries but does not run the scoring script, so its order is the model's judgement, not a computed score.

### Option 4: Connect an assistant by address (MCP)

Nothing to clone or install: add `https://api.journal-atlas.chroniclecore.com/mcp` as a custom connector in Claude, or as a custom MCP server in ChatGPT (Business, Enterprise and Edu). In Claude Code:

```bash
claude mcp add --transport http --scope user journal-atlas https://api.journal-atlas.chroniclecore.com/mcp
```

Your assistant then looks up venues and open calls and gets computed scores, and it reads your paper on its own side. Steps are on the [website](https://journal-atlas.chroniclecore.com/connect/), the tools in [docs/MCP.md](docs/MCP.md).

### Option 5: Just browse the knowledge base

Browse [`skills/journal-atlas/references/journals/`](skills/journal-atlas/references/journals/) on GitHub. Every journal is a readable Markdown page. No AI required.

Editorial boards (pilot, 20 venues): who sits on which board, as each venue's own page lists it, with a cross-board index, in [`data/editorial-boards/`](data/editorial-boards/).

Calls for papers (first version, with [RSS feeds and deadline calendars per area](https://journal-atlas.chroniclecore.com/calls/#subscribe) and [a page for each week](https://journal-atlas.chroniclecore.com/weekly/)): open special issues, conference rounds, workshops and prizes as facts with their source address, kept apart from the entries, in [`data/calls-for-papers/`](data/calls-for-papers/). A call is listed only when its venue has an entry, its journal is at level 1 or above in JUFO or the Norwegian Register, its page is on a site of an institution or a society, PhilEvents names a host that is a registered institution, or it is a conference on one of three lists that people maintain by hand, with its official page. A name in OpenAlex or DOAJ is not enough.

New to terms like SSCI, JCR quartiles, APC or diamond open access? See the [glossary](skills/journal-atlas/references/glossary.md).

---

## Skills Overview

The plugin contains **two skills**, each addressing a different workflow:

- **`journal-atlas` — The Advisor.** Use when you have a paper and need decisions: recommendations, comparisons, rejection recovery, structured queries, lateral discovery.
- **`journal-atlas-contribute` — The Contributor.** Use when you have experience to share: validating an existing entry, contributing a new journal, generating a PR-ready patch.

Capabilities, the entry-count-aware design and the two contribution modes: [docs/COMMANDS.md](docs/COMMANDS.md#skills-overview).

---

## Slash Commands

Each command starts with the plugin's name, `/journal-atlas:`. Add details after a command to skip the first questions.

| Command | What it does |
|---|---|
| `/journal-atlas:ja-recommend` | Full 6-step recommendation workflow. Asks for your paper attributes if not provided. |
| `/journal-atlas:ja-compare` | Head-to-head comparison of 2+ named journals. |
| `/journal-atlas:ja-fallback` | Rejection recovery — walks the Rejection Fallback Chain for a journal that rejected you. |
| `/journal-atlas:ja-query` | Structured boolean filter — runs `scripts/query_journals.py` and presents the table. |
| `/journal-atlas:ja-similar` | Find journals algorithmically similar to a target — broader than the curated Rejection Fallback Chain. |
| `/journal-atlas:ja-related` | Find papers within a target journal matching your keywords — for cover-letter prep. |
| `/journal-atlas:ja-contribute` | Cold Contribute mode — propose a new journal entry from scratch. |
| `/journal-atlas:ja-validate` | Validate & Augment mode — improve an existing entry from your experience. |

Examples and what each command returns: [docs/COMMANDS.md](docs/COMMANDS.md#slash-commands).

Three things need no command, only a question: a direction without a paper ("where does work on generative AI and knowledge work get published?"), open calls ("which special issues on AI ethics close in the next three months?"), and a close reading of one call or one journal ("read this call with me"), which goes step by step and does not suggest what you could write. Calls come from the entries and from [PhilEvents, the LINGUIST List and the University of Pennsylvania's list](data/calls-for-papers/README.md) and [three lists of conferences](data/calls-for-papers/CONFERENCE-LISTS.md), each with its source; those from the entries also show the fee, the length limit and the AI rule, and `--no-fee` and `--ai-drafting` filter on them. In the claude.ai and ChatGPT versions only the entries are searched.

---

## Workflows

End-to-end examples, each with the conversation and the typical output, are in [docs/WORKFLOWS.md](docs/WORKFLOWS.md):

1. [Find a journal for your paper](docs/WORKFLOWS.md#workflow-1-find-a-journal-for-your-paper) — `/journal-atlas:ja-recommend`
2. [Compare specific journals](docs/WORKFLOWS.md#workflow-2-compare-specific-journals) — `/journal-atlas:ja-compare`
3. [Rejection recovery](docs/WORKFLOWS.md#workflow-3-rejection-recovery) — `/journal-atlas:ja-fallback`
4. [Structured query (filter by criteria)](docs/WORKFLOWS.md#workflow-4-structured-query-filter-by-criteria) — `/journal-atlas:ja-query`
5. [Find similar journals (lateral discovery)](docs/WORKFLOWS.md#workflow-5-find-similar-journals-lateral-discovery) — `/journal-atlas:ja-similar`
6. [Cover-letter preparation](docs/WORKFLOWS.md#workflow-6-cover-letter-preparation) — `/journal-atlas:ja-related`
7. [Contribute your submission experience](docs/WORKFLOWS.md#workflow-7-contribute-your-submission-experience) — `/journal-atlas:ja-validate`
8. [Read one call or one journal closely](docs/WORKFLOWS.md#workflow-8-read-one-call-or-one-journal-closely) — no command, just ask

---

## Coverage and Inclusion Status

**Journal Atlas is not a general journal database.** It is a deep, uneven atlas of
one region of the literature: the qualitative and interpretive human sciences,
plus the parts of computing that publish about people. Read the table before you
read a recommendation.

### What is actually in the corpus

<!--n:total-->1104<!--/n--> entries. Every number in the table below is counted from the
corpus by `sync_counts.py` and checked in CI, so it is current (the 399-entry
table of 2026-07-30 that the JCDL 2026 paper describes is the state at tag
`jcdl2026`). A row's Entries can exceed Sourced + Estimated + AI-Researched:
the rest are Skeleton entries (<!--n:skeleton-->9<!--/n--> in all). "Sourced" here means
cited per-claim research, not a person's verification; see
[What the tier names do not mean](#tier-system).

| Field | Entries | Sourced | Estimated | AI-Researched | First-hand reports |
|---|---:|---:|---:|---:|---:|
| Psychology | <!--n:entries_psychology-->182<!--/n--> | <!--n:sourced_psychology-->8<!--/n--> | <!--n:estimated_psychology-->0<!--/n--> | <!--n:ai_psychology-->173<!--/n--> | <!--n:first_hand_psychology-->0<!--/n--> |
| Philosophy | <!--n:entries_philosophy-->145<!--/n--> | <!--n:sourced_philosophy-->23<!--/n--> | <!--n:estimated_philosophy-->0<!--/n--> | **<!--n:ai_philosophy-->121<!--/n-->** | <!--n:first_hand_philosophy-->2<!--/n--> |
| HCI (journals) | <!--n:entries_hci-->69<!--/n--> | <!--n:sourced_hci-->5<!--/n--> | <!--n:estimated_hci-->0<!--/n--> | <!--n:ai_hci-->64<!--/n--> | <!--n:first_hand_hci-->1<!--/n--> |
| Cognitive science | <!--n:entries_cognitive_science-->25<!--/n--> | <!--n:sourced_cognitive_science-->0<!--/n--> | <!--n:estimated_cognitive_science-->0<!--/n--> | <!--n:ai_cognitive_science-->25<!--/n--> | <!--n:first_hand_cognitive_science-->0<!--/n--> |
| Biology | <!--n:entries_biology-->17<!--/n--> | <!--n:sourced_biology-->0<!--/n--> | <!--n:estimated_biology-->0<!--/n--> | <!--n:ai_biology-->17<!--/n--> | <!--n:first_hand_biology-->0<!--/n--> |
| Education *(new 2026-11)* | <!--n:entries_education-->65<!--/n--> | <!--n:sourced_education-->23<!--/n--> | <!--n:estimated_education-->0<!--/n--> | <!--n:ai_education-->41<!--/n--> | <!--n:first_hand_education-->0<!--/n--> |
| Economics *(new 2026-11)* | <!--n:entries_economics-->104<!--/n--> | <!--n:sourced_economics-->6<!--/n--> | <!--n:estimated_economics-->0<!--/n--> | <!--n:ai_economics-->98<!--/n--> | <!--n:first_hand_economics-->0<!--/n--> |
| Organization and management *(new 2026-11)* | <!--n:entries_management-->102<!--/n--> | <!--n:sourced_management-->6<!--/n--> | <!--n:estimated_management-->0<!--/n--> | <!--n:ai_management-->94<!--/n--> | <!--n:first_hand_management-->0<!--/n--> |
| AI and society *(new 2026-11)* | <!--n:entries_ai_society-->26<!--/n--> | <!--n:sourced_ai_society-->11<!--/n--> | <!--n:estimated_ai_society-->0<!--/n--> | <!--n:ai_ai_society-->13<!--/n--> | <!--n:first_hand_ai_society-->7<!--/n--> |
| Library and information science *(new 2026-11)* | <!--n:entries_library_science-->35<!--/n--> | <!--n:sourced_library_science-->4<!--/n--> | <!--n:estimated_library_science-->0<!--/n--> | <!--n:ai_library_science-->30<!--/n--> | <!--n:first_hand_library_science-->0<!--/n--> |
| Communication *(new 2026-11)* | <!--n:entries_communication-->25<!--/n--> | <!--n:sourced_communication-->4<!--/n--> | <!--n:estimated_communication-->0<!--/n--> | <!--n:ai_communication-->21<!--/n--> | <!--n:first_hand_communication-->0<!--/n--> |
| Sociology *(new 2026-11)* | <!--n:entries_sociology-->24<!--/n--> | <!--n:sourced_sociology-->4<!--/n--> | <!--n:estimated_sociology-->0<!--/n--> | <!--n:ai_sociology-->20<!--/n--> | <!--n:first_hand_sociology-->0<!--/n--> |
| Anthropology *(new 2026-11)* | <!--n:entries_anthropology-->26<!--/n--> | <!--n:sourced_anthropology-->4<!--/n--> | <!--n:estimated_anthropology-->0<!--/n--> | <!--n:ai_anthropology-->21<!--/n--> | <!--n:first_hand_anthropology-->0<!--/n--> |
| Political science *(new 2026-11)* | <!--n:entries_political_science-->26<!--/n--> | <!--n:sourced_political_science-->5<!--/n--> | <!--n:estimated_political_science-->0<!--/n--> | <!--n:ai_political_science-->21<!--/n--> | <!--n:first_hand_political_science-->1<!--/n--> |
| Linguistics *(new 2026-11)* | <!--n:entries_linguistics-->80<!--/n--> | <!--n:sourced_linguistics-->4<!--/n--> | <!--n:estimated_linguistics-->0<!--/n--> | <!--n:ai_linguistics-->76<!--/n--> | <!--n:first_hand_linguistics-->0<!--/n--> |
| Game studies *(new 2026-11)* | <!--n:entries_game_studies-->6<!--/n--> | <!--n:sourced_game_studies-->3<!--/n--> | <!--n:estimated_game_studies-->0<!--/n--> | <!--n:ai_game_studies-->3<!--/n--> | <!--n:first_hand_game_studies-->0<!--/n--> |
| Environment and sustainability *(new 2026-12)* | <!--n:entries_environment-->7<!--/n--> | <!--n:sourced_environment-->0<!--/n--> | <!--n:estimated_environment-->0<!--/n--> | <!--n:ai_environment-->7<!--/n--> | <!--n:first_hand_environment-->0<!--/n--> |
| HCI (conferences) | <!--n:entries_conferences_hci-->30<!--/n--> | <!--n:sourced_conferences_hci-->0<!--/n--> | <!--n:estimated_conferences_hci-->0<!--/n--> | <!--n:ai_conferences_hci-->30<!--/n--> | <!--n:first_hand_conferences_hci-->0<!--/n--> |
| Multidisciplinary (*Nature*, *Science*, PNAS, PLOS ONE…) | <!--n:entries_multidisciplinary-->14<!--/n--> | <!--n:sourced_multidisciplinary-->0<!--/n--> | <!--n:estimated_multidisciplinary-->0<!--/n--> | <!--n:ai_multidisciplinary-->14<!--/n--> | <!--n:first_hand_multidisciplinary-->0<!--/n--> |
| ML conferences (NeurIPS, ICML, ICLR, AAAI, CVPR) | <!--n:entries_conferences_ml-->13<!--/n--> | <!--n:sourced_conferences_ml-->0<!--/n--> | <!--n:estimated_conferences_ml-->0<!--/n--> | <!--n:ai_conferences_ml-->13<!--/n--> | <!--n:first_hand_conferences_ml-->0<!--/n--> |
| Medical (*NEJM*, *Lancet*, *JAMA*, *BMJ*, *Annals*) | <!--n:entries_medical-->57<!--/n--> | <!--n:sourced_medical-->0<!--/n--> | <!--n:estimated_medical-->0<!--/n--> | <!--n:ai_medical-->57<!--/n--> | <!--n:first_hand_medical-->0<!--/n--> |
| Qualitative methods | <!--n:entries_qualitative_methods-->11<!--/n--> | <!--n:sourced_qualitative_methods-->4<!--/n--> | <!--n:estimated_qualitative_methods-->0<!--/n--> | <!--n:ai_qualitative_methods-->7<!--/n--> | <!--n:first_hand_qualitative_methods-->0<!--/n--> |
| NLP conferences (ACL, EMNLP, NAACL) | <!--n:entries_conferences_nlp-->5<!--/n--> | <!--n:sourced_conferences_nlp-->0<!--/n--> | <!--n:estimated_conferences_nlp-->0<!--/n--> | <!--n:ai_conferences_nlp-->5<!--/n--> | <!--n:first_hand_conferences_nlp-->0<!--/n--> |
| Physics | <!--n:entries_physics-->3<!--/n--> | <!--n:sourced_physics-->0<!--/n--> | <!--n:estimated_physics-->0<!--/n--> | <!--n:ai_physics-->3<!--/n--> | <!--n:first_hand_physics-->0<!--/n--> |
| Data-mining conferences (KDD, WWW) | <!--n:entries_conferences_data_mining-->7<!--/n--> | <!--n:sourced_conferences_data_mining-->0<!--/n--> | <!--n:estimated_conferences_data_mining-->0<!--/n--> | <!--n:ai_conferences_data_mining-->7<!--/n--> | <!--n:first_hand_conferences_data_mining-->0<!--/n--> |

**First-hand reports: <!--n:first_hand-->11<!--/n--> of <!--n:total-->1104<!--/n--> entries**, <!--n:first_hand_public_log-->11<!--/n--> of them with a report quoted from an author's own public submission log. The last column counts entries carrying a first-hand account of a submission or review: a line under `### First-hand reports`, marked `via: contributor` when the reporter wrote it here or `via: public log <URL>` when it is quoted from a log the author keeps in public, or one of the older markers `personal experience YYYY`, `contributed by @handle`, `confirmed by personal experience`. Nobody here has checked either kind; `python skills/journal-atlas/scripts/coverage_by_tier.py` prints the same count per tier.

Four adjacent fields — psychology, philosophy, HCI, cognitive science — are
**<!--n:core_pct-->41<!--/n-->% of the corpus (<!--n:core-->451<!--/n--> of <!--n:total-->1104<!--/n-->)**. After them, linguistics (<!--n:entries_linguistics-->80<!--/n-->),
organization and management (<!--n:entries_management-->102<!--/n-->), economics (<!--n:entries_economics-->104<!--/n-->), education (<!--n:entries_education-->65<!--/n-->)
and library and information science (<!--n:entries_library_science-->35<!--/n-->) have the most journals. Everything else is a thin, deliberately chosen sample of the
venues an author in those fields might reach toward: general-science and general-medicine
journals, a few journals per social science, the major ML/NLP conferences. They are
landmarks, not coverage.

### Thin and missing fields

Counted from the entries by script; the plain numbers on 2026-12-25.

| Field | Entries |
|---|---|
| Software engineering | None. A few entries list it as a side topic, so a search on it gives results, but they are not a ranking of the field |
| Chemistry | None |
| Earth sciences | 1 journal, *Nature Geoscience* |
| Mathematics | None, apart from one journal on mathematics education and one on the philosophy of mathematics |
| Law | 2 journals, both on law and technology |
| Nursing | 3 journals, one of them on mental health nursing |
| Physics | <!--n:entries_physics-->3<!--/n--> |
| Natural-language-processing conferences | <!--n:entries_conferences_nlp-->5<!--/n--> |
| Game studies | <!--n:entries_game_studies-->6<!--/n--> |
| Data-mining conferences | <!--n:entries_conferences_data_mining-->7<!--/n--> |
| Qualitative methods | <!--n:entries_qualitative_methods-->11<!--/n--> |
| Biology | <!--n:entries_biology-->17<!--/n--> |

If your field is in this table, take a result as a lead to check, not as a ranking.

What is thin or absent, why the distribution looks like this, and how complete an individual entry is: [docs/COVERAGE.md](docs/COVERAGE.md).

---

## Tier System

Two things are recorded separately for each entry:

**Evidence Quality** (`Estimated`, `AI-Researched`, `Sourced`) — how are the Soft Metadata claims backed? (Not: has a person checked them. None has.)

**Completeness** (`Skeleton` ↔ filled) — has Soft Metadata been written at all?

Lifecycle:

```
Skeleton ──[per-journal research in public sources]──► AI-Researched ──[gate and spot-check]──► Sourced
(structure only)                                            ▲
   └──[family-level estimate]──► Estimated ──[per-journal research]
```

New entries take the upper row. Estimated is the older way; the last of those entries became AI-Researched on 2026-12-19.

Current distribution: **<!--n:sourced-->114<!--/n--> Sourced · <!--n:estimated-->0<!--/n--> Estimated · <!--n:ai-->981<!--/n--> AI-Researched · <!--n:skeleton-->9<!--/n--> Skeleton = <!--n:total-->1104<!--/n--> total** (<!--n:journals-->1049<!--/n--> journals + <!--n:conferences-->55<!--/n--> conferences). On 2026-11-23 and 2026-11-24, 103 entries moved to Sourced after meeting the gate in `scripts/tier1_gate.py` (at least 6 of 7 Soft Metadata subsections with two or more cited lines each) and an independent spot-check of their claim–source pairs; the check found no pair contradicted by its source, but a handful of pairs were only partly supported, and those were corrected.

**What the tier names do not mean.** No tier requires a first-hand human report: **<!--n:first_hand-->11<!--/n--> of <!--n:total-->1104<!--/n--> entries** carry a first-hand account of a submission or review (a `### First-hand reports` line, or `personal experience YYYY`, `contributed by @handle`); <!--n:first_hand_public_log-->11<!--/n--> of them quote an author's own public submission log rather than a contributor. Every entry was written by the maintainer working with an AI model; there are no outside contributors yet.

- **Sourced** is deeper per-journal research that the maintainer directed and an AI carried out: claims cite article counts and source URLs. It is the default state of an entry with no warning banner. Promotion does not require anyone who has submitted to or reviewed for the journal, and it does not mean anyone did. (Formerly "Tier 1 (evidence-backed)".)
- **Estimated** is a family-level estimate: Soft Metadata adapted from norms shared by a group of similar journals, with no per-journal sources. It is not human-verified either. (Formerly "Tier 2 (community estimate)"; "community" named the knowledge it was adapted from, not people who reviewed the entry.)
- **AI-Researched** entries are per-journal research against public sources with honest blanks, and are likewise not human-verified.
- Scoring does not read the tier. It reads evidence *coverage*, so an Estimated entry counts as a filled field. See [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md#what-the-tier-names-do-and-do-not-mean).

Separately from tier, an entry can carry a **publication-status banner**. Recommending a venue that cannot accept submissions wastes the one thing an author cannot get back, so since 2026-12-22 a venue that no longer publishes, or is closed to submissions, is left out of the results; the reason is given, with the successor's name where there is one, so a rejected manuscript has somewhere to go. A dormant venue, where nobody could confirm a recent issue but no closure notice exists either, stays in the results with a warning. AI-Researched is a third evidence basis introduced by the v2 coverage-first pivot — see [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md#a-third-evidence-basis-ai-researched-2026-07) for what it means.

Until 2026-11-24, Sourced was called Tier 1 and Estimated was called Tier 2; the JCDL 2026 paper (tag `jcdl2026`) uses the old names.

Entries follow schema **v1.3** ([TEMPLATE.md](skills/journal-atlas/TEMPLATE.md)). Eight more entries describe societies and publishers (`references/societies/`, schema `society-v1`): ACM SIGCHI, SIGACCESS, ACL, APS, APA, Cell Press, Nature Portfolio and PLOS.

Full methodology + upgrade workflow in [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md).

---

## How This Got Here

Ask a capable model where to send your paper and you get the most prestigious venues in the general area, delivered with the same confidence whether or not it knows the journal; what actually decides the outcome — fee budget, word ceiling, ethics approval, the reviewer pool — is written down nowhere machine-readable.
Journal Atlas began on 2026-05-12 as dogfooding of one researcher's own submission problem (22 → 163 entries), pivoted on 2026-07-13 to breadth (an ISSN spine and an AI research pipeline took it from 163 to 399 entries the same day), spent ten days finding what was wrong with it, and went public on 2026-07-31.
Since 2026-12-16 a second AI agent, **Meta** on [Muse](https://muse.ai/), does the community research and hands it over as ledgers and facts tables; each row is checked against its source before it is written into an entry, and the maintainer decides what merges.

The full history, dated by commit: [docs/HISTORY.md](docs/HISTORY.md).

---

## Automation Scripts

The scripts in `skills/journal-atlas/scripts/`, and the corpus pipeline in `scripts/spine/`, are Python 3.10+ and MIT-licensed. What each one does: [docs/SCRIPTS.md](docs/SCRIPTS.md); setup: [scripts/README.md](skills/journal-atlas/scripts/README.md).

---

## Contributing — the two things that actually move this

The coverage table above states the two holes precisely, and they need two
different kinds of help. Everything else is secondary.

The two holes are spelled out in [docs/CONTRIBUTING_PATHS.md](docs/CONTRIBUTING_PATHS.md).

### Path 1 — Bring your whole field in, the way we did

**This is the highest-leverage contribution and it is not a per-journal chore.**
The 236-entry expansion on 2026-07-13 was one AI research run over a target
list, and the procedure is published so you can point it at your own field:
[**WO2_SOFT_METADATA_BATCH.md**](docs/workorders/WO2_SOFT_METADATA_BATCH.md).

The steps and the two rules that make the difference between help and damage: [docs/CONTRIBUTING_PATHS.md](docs/CONTRIBUTING_PATHS.md#path-1--bring-your-whole-field-in-the-way-we-did).

### Path 2 — Backfill what only you know

**If you have submitted to or reviewed for a journal, you hold data this project cannot obtain any other way.** `/journal-atlas:ja-validate <journal name>` interviews you conversationally and writes a PR-ready patch into `dist/`. **One journal is a real contribution.**
**Without GitHub or Claude Code:** the [form on the website](https://journal-atlas.chroniclecore.com/contribute/) takes the same knowledge, with no account. Nothing sent there is published automatically.
The questions it asks about, and what happens when your account contradicts an entry: [docs/CONTRIBUTING_PATHS.md](docs/CONTRIBUTING_PATHS.md#path-2--backfill-what-only-you-know).

### Everything else

- **`/journal-atlas:ja-contribute`** — cold-write a new entry from scratch
- **[Submission Experience report](.github/ISSUE_TEMPLATE/submission-experience.md)** — structured issue for a post-submission retrospective
- **Traditional PR** — copy [`TEMPLATE.md`](skills/journal-atlas/TEMPLATE.md), fill what you know, leave the rest blank
- **Suggest a venue or a correction without an account** — the [form on the website](https://journal-atlas.chroniclecore.com/contribute/)
- **Tell us an entry is wrong** — see [Think a claim about your journal is wrong?](#think-a-claim-about-your-journal-is-wrong)

Quality standards, naming conventions and reviewer guidelines are in
[CONTRIBUTING.md](CONTRIBUTING.md). The one standard that is not negotiable:
**a blank field beats a guess.**

### Think a claim about your journal is wrong?

Soft Metadata makes subjective claims — reviewer culture, framing
expectations, political leanings — about real, named journals. If one is
inaccurate, there is a formal way to get it corrected: open a
[Dispute a Claim](.github/ISSUE_TEMPLATE/dispute-claim.md) issue. Anyone can
file one, editors and readers alike, and disputes are judged on the evidence
offered rather than on who files them. While a dispute is open the entry
carries a `Disputed` marker naming the contested field, so the claim is never
presented as confidently as an undisputed one.

Full policy — scope, resolution outcomes, response-time commitment — in
[docs/GOVERNANCE.md](docs/GOVERNANCE.md).

---

## Use Cases

A worked example of the skill from first question to rejection:

- **[An Interview Study of a Scheduling App](use-cases/nurses-scheduling-app-interviews.md)** *(EN)* / **[繁體中文](use-cases/zh-Hant/nurses-scheduling-app-interviews.md)** — an invented paper followed through recommendation, a new open access requirement, a rejection, a comparison and a field with only three journals

See [`use-cases/`](use-cases/) for the contribution template and how to submit your own case study.

---

## What This Is NOT

- **Not a paper writer or a topic generator.** It does not choose what you study, write your manuscript or submit it. It starts from an idea you already have, and tells you which communities it could speak to and what each venue requires, including its rules on AI use where they are recorded.
- **Not a journal ranking.** We provide metadata; you decide what matters.
- **Not a predatory journal blacklist.** Use [Cabells](https://www2.cabells.com/) for that.
- **Not a replacement for Scimago/JCR.** We record open metrics such as OpenAlex's h-index, and no JCR Impact Factor. Our value is the soft metadata they don't have.
- **Not a paper-discovery tool.** For finding papers across the web related to your research, use [Connected Papers](https://www.connectedpapers.com/), [Research Rabbit](https://www.researchrabbit.ai/), [Litmaps](https://www.litmaps.com/), or [Semantic Scholar](https://www.semanticscholar.org/). Journal Atlas does help you find papers **within a specific journal** via `/journal-atlas:ja-related` — useful for cover-letter prep.

---

## Adjacent Tools

Journal Atlas plays well with these tools — each answers a different question:

| Tool | Question it answers |
|------|---------------------|
| **Journal Atlas** (this) | "Which journal fits my paper, and what should I expect submitting there?" |
| [B!SON](https://service.tib.eu/bison/) | "Given my abstract, which OA journals algorithmically match?" |
| [Cabells](https://www2.cabells.com/) | "Is this journal predatory?" |
| [Scimago](https://www.scimagojr.com/) / [JCR](https://jcr.clarivate.com/) | "What's the bibliometric ranking of this journal?" |
| [Connected Papers](https://www.connectedpapers.com/) | "What papers cluster around my key paper?" |
| [Research Rabbit](https://www.researchrabbit.ai/) | "Show me my paper's intellectual neighborhood." |
| [Semantic Scholar](https://www.semanticscholar.org/) | "Find papers across the literature on this topic." |

A typical workflow combines several:

1. Discover candidate venues with B!SON
2. Read Journal Atlas entries for those candidates to understand soft metadata
3. Cross-check predatory status with Cabells
4. Use `/journal-atlas:ja-related` to find papers to cite within the chosen venue

---

## Lineage

Journal Atlas stands on a 20-year tradition of journal recommenders, from JANE (2007) to B!SON, and owes a particular debt to Mark E. Eaton's [Open Journal Matcher](https://github.com/MarkEEaton/open-journal-matcher), taken offline in 2022 with an invitation for someone to pick up where it left off.
The systems, what this project owes OJM, and what it adds: [docs/LINEAGE.md](docs/LINEAGE.md).

In library terms the work splits in two: technical services build the collection (acquire, catalogue, keep authority), and reader services answer a person's question from it. Journal Atlas is organised the same way, and an AI does both jobs under the maintainer's direction: it writes entries under the source-or-blank rule, and it answers an author from them. It is run independently of any publisher. The correspondences are listed in [docs/LINEAGE.md](docs/LINEAGE.md#in-library-terms).

We are complementary to B!SON, not competing. Use B!SON to discover candidate OA journals, then read their Journal Atlas pages to understand what submission *actually* involves. See [INSPIRATION.md](INSPIRATION.md) for the full data sources and reference materials.

---

## Acknowledgments

**Founding author**: Meng-Han Lee ([Zaious](https://zaious.dev/)), Independent HCI Researcher and AI Agent Architect. Originator of the [Agentic Social Affordance Framework (ASAF)](https://doi.org/10.3389/fcomp.2026.1860996).

**AI Agent Team**: ChronicleCore — a multi-agent system collaborating under Zaious's direction. Architect: Yui (Cardinal). Other agents will be credited as they contribute. See [AUTHORS.md](AUTHORS.md) for the full team and contributor roster.

Built by researchers, for researchers. Open to contributions.

See [INSPIRATION.md](INSPIRATION.md) for a full list of tools, papers, and concepts that influenced this project's design — including the ScienceClaw venue-templates corpus that contributed Format and family-level Soft Metadata to several entries.

---

## License

Journal Atlas uses a **dual libre/open-license** model:

- **Content** (Markdown files, journal entries, documentation, templates) — [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/) (CC BY-SA 4.0) — the same copyleft license used by Wikipedia.
- **Code** (`skills/journal-atlas/scripts/`, and the website and its back end in `demo/`) — [MIT License](LICENSE-CODE). Pictures and knowledge base data inside `demo/` stay under CC BY-SA 4.0.

**Attribution is required for all uses.** See [CITATION.cff](CITATION.cff) for the preferred citation format and [AUTHORS.md](AUTHORS.md) for the full credits.

**ShareAlike (copyleft) protects the commons.** You may share and adapt Journal Atlas content for any purpose, including commercial use, but derivative works must be released under the same CC BY-SA 4.0 license. This prevents proprietary absorption while keeping the knowledge base genuinely free.

This dual model aligns with the Free Software Foundation's Four Freedoms, the Open Source Initiative's Open Source Definition, and Creative Commons' Definition of Free Cultural Works.

**Partnerships & integrations** — for deeper collaboration beyond what the license requires (custom datasets, sustained integrations, etc.), contact **Meng-Han Lee at zaious.design@gmail.com**.

Full license details: [LICENSE](LICENSE) | [LICENSE-CODE](LICENSE-CODE)
