# Journal Atlas

> 🌐 **Languages**: English | [繁體中文](README.zh-Hant.md)

[![License: CC BY-SA 4.0](https://img.shields.io/badge/Content-CC%20BY--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-sa/4.0/)
[![License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE-CODE)
[![Schema](https://img.shields.io/badge/Schema-v1.3-green.svg)](skills/journal-atlas/TEMPLATE.md)
[![Status](https://img.shields.io/badge/Status-Pre--release%20(seeding)-orange.svg)](#tier-system)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22272330.svg)](https://doi.org/10.5281/zenodo.22272330)

### ▶ [Try it now — journal-atlas.chroniclecore.com](https://journal-atlas.chroniclecore.com)

Paste an abstract, get a cited recommendation. No account, no install. Runs the
same knowledge base and the same scoring code as the skill below.

<img src="docs/media/readme-hero.png" width="720" alt="A two-sentence description of a paper, and under it three ranked journals, each with a fit score and the share of that score that had data behind it.">

*A real screening run on an example paper (corpus `jcdl2026-59-gcd10978`, 2026-11-25). The bar shows how much of the score had actual data behind it.*

**An open knowledge base of what decides whether a submission survives — the part no journal index records — and the agent skill that reads it.**

Word limits that are actually enforced, fees an author cannot pay, an ethics approval nobody mentions, how a reviewer pool treats your method: the **soft metadata** of academic journals. Topic-matching recommenders cannot see it, and a language model fills the gap with fluent guesses. Here an AI does the first pass under one rule — a fact with a source URL, or a blank with a recorded reason — each entry carries a tier saying how far its evidence has been checked, and people who have submitted or reviewed can confirm, correct or add what only they know (`/ja-validate`). It ships as an agent skill for Claude Code, Claude Desktop and ChatGPT.

*A worked example of generative information access, with the model kept out of the ranking:* AI gathers the evidence into the corpus; plain code applies the hard constraints, scores what survives and reports how much evidence each score rests on; AI then explains the survivors — and compares venues on request. [Paper](https://doi.org/10.1145/3805696.3846515) · [live demonstration](https://journal-atlas.chroniclecore.com)

> **Status (2026-11): Pre-release.** <!--n:total-->566<!--/n--> entries — <!--n:journals-->535<!--/n--> journals across <!--n:journal_fields-->20<!--/n--> field
> directories (including `philosophy/`, `education/` and `ai-society/`) + <!--n:conferences-->31<!--/n--> conferences across 4 sub-domains
> (HCI / ML / NLP / Data Mining). Quality breakdown: **114 Sourced** (AI-researched, each claim cites a source) ·
> **149 Estimated** (family-level estimate, not sourced per journal) · **230 AI-Researched** (per-journal AI research
> with cited `signal_quality`, v2 coverage-first pivot) · **0 Skeleton**. None of the
> tiers means a person verified the entry; **first-hand reports: <!--n:first_hand-->12<!--/n--> of <!--n:total-->566<!--/n-->** (see [Tier System](#tier-system)). The JCDL 2026
> paper describes the 399-entry state at tag `jcdl2026`.
>
> Until 2026-11-24 these were called Tier 1 and Tier 2; the JCDL 2026 paper (tag `jcdl2026`) uses the old names. The names do not mean a person verified anything.
> Schema **v1.3** — adds `Venue type` field + `Conference Specifics` section.
> Plus 8 Society Registry entries (`references/societies/`, schema `society-v1`)
> covering ACM SIGCHI / SIGACCESS / ACL / APS / APA / Cell Press / Nature Portfolio / PLOS.
> See [Tier System](#tier-system) and [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md).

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

```bash
# 1. Install (Claude Code main session)
/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas
# Restart Claude Code

# 2. Ask anything
/ja-recommend
> "I have a 12,000-word theoretical paper on embodied cognition.
>  No IRB, no APC budget. Which journals fit?"
```

You'll get a ranked recommendation with evidence citations from the knowledge base, hard-constraint elimination, rejection-fallback chains, and strategic notes.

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

In a Claude Code **main session** (not a worktree sub-session — those don't expose `/plugin`):

```
/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas
```

Restart Claude Code. Both skills (`journal-atlas` + `journal-atlas-contribute`) and all 8 slash commands become available.

### Option 1b: Claude Code via manual `git clone` (fallback)

If you're in a worktree session or otherwise don't have `/plugin`:

```bash
# Windows PowerShell
git clone https://github.com/Zaious/journal-atlas.git $HOME\.claude\plugins\journal-atlas

# macOS / Linux
git clone https://github.com/Zaious/journal-atlas.git ~/.claude/plugins/journal-atlas
```

Restart Claude Code. The plugin (skills + commands) becomes available.

### Option 2: Claude Desktop

1. Clone this repo: `git clone https://github.com/Zaious/journal-atlas.git`
2. Create a new Project in Claude Desktop
3. Upload the `.md` files from `skills/journal-atlas/references/journals/` as Project Knowledge
4. Copy the contents of `skills/journal-atlas/SKILL.md` into Project Instructions
5. (Optional) Repeat with `skills/journal-atlas-contribute/SKILL.md` if you want the contribution workflow

### Option 3: ChatGPT (GPT Builder)

1. Clone this repo
2. From the repo root, run `cd skills/journal-atlas && python scripts/bundle_for_upload.py` — merges journal files into bundles within ChatGPT's 20-file limit
3. Upload the bundles from `dist/` to your GPT's Knowledge section
4. Copy the contents of `skills/journal-atlas/SKILL.md` into your GPT's Instructions

### Option 4: Just browse the knowledge base

Browse [`skills/journal-atlas/references/journals/`](skills/journal-atlas/references/journals/) on GitHub. Every journal is a readable Markdown page. No AI required.

Editorial boards (pilot, 20 venues): who sits on which board, as each venue's own page lists it, with a cross-board index, in [`data/editorial-boards/`](data/editorial-boards/).

New to terms like SSCI, JCR quartiles, APC or diamond open access? See the [glossary](skills/journal-atlas/references/glossary.md).

---

## Skills Overview

The plugin contains **two skills**, each addressing a different workflow:

- **`journal-atlas` — The Advisor.** Use when you have a paper and need decisions: recommendations, comparisons, rejection recovery, structured queries, lateral discovery.
- **`journal-atlas-contribute` — The Contributor.** Use when you have experience to share: validating an existing entry, contributing a new journal, generating a PR-ready patch.

Capabilities, the entry-count-aware design and the two contribution modes: [docs/COMMANDS.md](docs/COMMANDS.md#skills-overview).

---

## Slash Commands

All commands prefixed `ja-` to avoid namespace conflicts. `$ARGUMENTS` passthrough lets you invoke directly with details.

| Command | What it does |
|---|---|
| `/ja-recommend` | Full 6-step recommendation workflow. Asks for your paper attributes if not provided. |
| `/ja-compare` | Head-to-head comparison of 2+ named journals. |
| `/ja-fallback` | Rejection recovery — walks the Rejection Fallback Chain for a journal that rejected you. |
| `/ja-query` | Structured boolean filter — runs `scripts/query_journals.py` and presents the table. |
| `/ja-similar` | Find journals algorithmically similar to a target — broader than the curated Rejection Fallback Chain. |
| `/ja-related` | Find papers within a target journal matching your keywords — for cover-letter prep. |
| `/ja-contribute` | Cold Contribute mode — propose a new journal entry from scratch. |
| `/ja-validate` | Validate & Augment mode — improve an existing entry from your experience. |

Examples and what each command returns: [docs/COMMANDS.md](docs/COMMANDS.md#slash-commands).

---

## Workflows

End-to-end examples, each with the conversation and the typical output, are in [docs/WORKFLOWS.md](docs/WORKFLOWS.md):

1. [Find a journal for your paper](docs/WORKFLOWS.md#workflow-1-find-a-journal-for-your-paper) — `/ja-recommend`
2. [Compare specific journals](docs/WORKFLOWS.md#workflow-2-compare-specific-journals) — `/ja-compare`
3. [Rejection recovery](docs/WORKFLOWS.md#workflow-3-rejection-recovery) — `/ja-fallback`
4. [Structured query (filter by criteria)](docs/WORKFLOWS.md#workflow-4-structured-query-filter-by-criteria) — `/ja-query`
5. [Find similar journals (lateral discovery)](docs/WORKFLOWS.md#workflow-5-find-similar-journals-lateral-discovery) — `/ja-similar`
6. [Cover-letter preparation](docs/WORKFLOWS.md#workflow-6-cover-letter-preparation) — `/ja-related`
7. [Contribute your submission experience](docs/WORKFLOWS.md#workflow-7-contribute-your-submission-experience) — `/ja-validate`

---

## Coverage and Inclusion Status

**Journal Atlas is not a general journal database.** It is a deep, uneven atlas of
one region of the literature: the qualitative and interpretive human sciences,
plus the parts of computing that publish about people. Read the table before you
read a recommendation.

### What is actually in the corpus

<!--n:total-->566<!--/n--> entries. Every number in the table below is counted from the
corpus by `sync_counts.py` and checked in CI, so it is current (the 399-entry
table of 2026-07-30 that the JCDL 2026 paper describes is the state at tag
`jcdl2026`). A row's Entries can exceed Sourced + Estimated + AI-Researched:
the rest are Skeleton entries (<!--n:skeleton-->4<!--/n--> in all). "Sourced" here means
cited per-claim research, not a person's verification; see
[What the tier names do not mean](#tier-system).

| Field | Entries | Sourced | Estimated | AI-Researched | First-hand reports |
|---|---:|---:|---:|---:|---:|
| Psychology | <!--n:entries_psychology-->161<!--/n--> | <!--n:sourced_psychology-->8<!--/n--> | <!--n:estimated_psychology-->0<!--/n--> | <!--n:ai_psychology-->153<!--/n--> | <!--n:first_hand_psychology-->0<!--/n--> |
| Philosophy | <!--n:entries_philosophy-->123<!--/n--> | <!--n:sourced_philosophy-->23<!--/n--> | <!--n:estimated_philosophy-->0<!--/n--> | **<!--n:ai_philosophy-->99<!--/n-->** | <!--n:first_hand_philosophy-->2<!--/n--> |
| HCI (journals) | <!--n:entries_hci-->65<!--/n--> | <!--n:sourced_hci-->5<!--/n--> | <!--n:estimated_hci-->0<!--/n--> | <!--n:ai_hci-->60<!--/n--> | <!--n:first_hand_hci-->1<!--/n--> |
| Cognitive science | <!--n:entries_cognitive_science-->18<!--/n--> | <!--n:sourced_cognitive_science-->0<!--/n--> | <!--n:estimated_cognitive_science-->0<!--/n--> | <!--n:ai_cognitive_science-->18<!--/n--> | <!--n:first_hand_cognitive_science-->0<!--/n--> |
| Biology | <!--n:entries_biology-->15<!--/n--> | <!--n:sourced_biology-->0<!--/n--> | <!--n:estimated_biology-->0<!--/n--> | <!--n:ai_biology-->15<!--/n--> | <!--n:first_hand_biology-->0<!--/n--> |
| Education *(new 2026-11)* | <!--n:entries_education-->28<!--/n--> | <!--n:sourced_education-->23<!--/n--> | <!--n:estimated_education-->0<!--/n--> | <!--n:ai_education-->4<!--/n--> | <!--n:first_hand_education-->0<!--/n--> |
| Economics *(new 2026-11)* | <!--n:entries_economics-->6<!--/n--> | <!--n:sourced_economics-->6<!--/n--> | <!--n:estimated_economics-->0<!--/n--> | <!--n:ai_economics-->0<!--/n--> | <!--n:first_hand_economics-->0<!--/n--> |
| Organization and management *(new 2026-11)* | <!--n:entries_management-->11<!--/n--> | <!--n:sourced_management-->6<!--/n--> | <!--n:estimated_management-->0<!--/n--> | <!--n:ai_management-->5<!--/n--> | <!--n:first_hand_management-->0<!--/n--> |
| AI and society *(new 2026-11)* | <!--n:entries_ai_society-->19<!--/n--> | <!--n:sourced_ai_society-->11<!--/n--> | <!--n:estimated_ai_society-->0<!--/n--> | <!--n:ai_ai_society-->7<!--/n--> | <!--n:first_hand_ai_society-->8<!--/n--> |
| Library and information science *(new 2026-11)* | <!--n:entries_library_science-->30<!--/n--> | <!--n:sourced_library_science-->4<!--/n--> | <!--n:estimated_library_science-->0<!--/n--> | <!--n:ai_library_science-->25<!--/n--> | <!--n:first_hand_library_science-->0<!--/n--> |
| Communication *(new 2026-11)* | <!--n:entries_communication-->10<!--/n--> | <!--n:sourced_communication-->4<!--/n--> | <!--n:estimated_communication-->0<!--/n--> | <!--n:ai_communication-->6<!--/n--> | <!--n:first_hand_communication-->0<!--/n--> |
| Sociology *(new 2026-11)* | <!--n:entries_sociology-->5<!--/n--> | <!--n:sourced_sociology-->4<!--/n--> | <!--n:estimated_sociology-->0<!--/n--> | <!--n:ai_sociology-->1<!--/n--> | <!--n:first_hand_sociology-->0<!--/n--> |
| Anthropology *(new 2026-11)* | <!--n:entries_anthropology-->4<!--/n--> | <!--n:sourced_anthropology-->4<!--/n--> | <!--n:estimated_anthropology-->0<!--/n--> | <!--n:ai_anthropology-->0<!--/n--> | <!--n:first_hand_anthropology-->0<!--/n--> |
| Political science *(new 2026-11)* | <!--n:entries_political_science-->5<!--/n--> | <!--n:sourced_political_science-->5<!--/n--> | <!--n:estimated_political_science-->0<!--/n--> | <!--n:ai_political_science-->0<!--/n--> | <!--n:first_hand_political_science-->1<!--/n--> |
| Linguistics *(new 2026-11)* | <!--n:entries_linguistics-->4<!--/n--> | <!--n:sourced_linguistics-->4<!--/n--> | <!--n:estimated_linguistics-->0<!--/n--> | <!--n:ai_linguistics-->0<!--/n--> | <!--n:first_hand_linguistics-->0<!--/n--> |
| Game studies *(new 2026-11)* | <!--n:entries_game_studies-->6<!--/n--> | <!--n:sourced_game_studies-->3<!--/n--> | <!--n:estimated_game_studies-->0<!--/n--> | <!--n:ai_game_studies-->3<!--/n--> | <!--n:first_hand_game_studies-->0<!--/n--> |
| HCI (conferences) | <!--n:entries_conferences_hci-->21<!--/n--> | <!--n:sourced_conferences_hci-->0<!--/n--> | <!--n:estimated_conferences_hci-->0<!--/n--> | <!--n:ai_conferences_hci-->21<!--/n--> | <!--n:first_hand_conferences_hci-->0<!--/n--> |
| Multidisciplinary (*Nature*, *Science*, PNAS, PLOS ONE…) | <!--n:entries_multidisciplinary-->9<!--/n--> | <!--n:sourced_multidisciplinary-->0<!--/n--> | <!--n:estimated_multidisciplinary-->0<!--/n--> | <!--n:ai_multidisciplinary-->9<!--/n--> | <!--n:first_hand_multidisciplinary-->0<!--/n--> |
| ML conferences (NeurIPS, ICML, ICLR, AAAI, CVPR) | <!--n:entries_conferences_ml-->5<!--/n--> | <!--n:sourced_conferences_ml-->0<!--/n--> | <!--n:estimated_conferences_ml-->0<!--/n--> | <!--n:ai_conferences_ml-->5<!--/n--> | <!--n:first_hand_conferences_ml-->0<!--/n--> |
| Medical (*NEJM*, *Lancet*, *JAMA*, *BMJ*, *Annals*) | <!--n:entries_medical-->7<!--/n--> | <!--n:sourced_medical-->0<!--/n--> | <!--n:estimated_medical-->0<!--/n--> | <!--n:ai_medical-->7<!--/n--> | <!--n:first_hand_medical-->0<!--/n--> |
| Qualitative methods | <!--n:entries_qualitative_methods-->6<!--/n--> | <!--n:sourced_qualitative_methods-->4<!--/n--> | <!--n:estimated_qualitative_methods-->0<!--/n--> | <!--n:ai_qualitative_methods-->2<!--/n--> | <!--n:first_hand_qualitative_methods-->0<!--/n--> |
| NLP conferences (ACL, EMNLP, NAACL) | <!--n:entries_conferences_nlp-->3<!--/n--> | <!--n:sourced_conferences_nlp-->0<!--/n--> | <!--n:estimated_conferences_nlp-->0<!--/n--> | <!--n:ai_conferences_nlp-->3<!--/n--> | <!--n:first_hand_conferences_nlp-->0<!--/n--> |
| Physics | <!--n:entries_physics-->3<!--/n--> | <!--n:sourced_physics-->0<!--/n--> | <!--n:estimated_physics-->0<!--/n--> | <!--n:ai_physics-->3<!--/n--> | <!--n:first_hand_physics-->0<!--/n--> |
| Data-mining conferences (KDD, WWW) | <!--n:entries_conferences_data_mining-->2<!--/n--> | <!--n:sourced_conferences_data_mining-->0<!--/n--> | <!--n:estimated_conferences_data_mining-->0<!--/n--> | <!--n:ai_conferences_data_mining-->2<!--/n--> | <!--n:first_hand_conferences_data_mining-->0<!--/n--> |

**First-hand reports: <!--n:first_hand-->12<!--/n--> of <!--n:total-->566<!--/n--> entries**, <!--n:first_hand_public_log-->12<!--/n--> of them with a report quoted from an author's own public submission log. The last column counts entries carrying a first-hand account of a submission or review: a line under `### First-hand reports`, marked `via: contributor` when the reporter wrote it here or `via: public log <URL>` when it is quoted from a log the author keeps in public, or one of the older markers `personal experience YYYY`, `contributed by @handle`, `confirmed by personal experience`. Nobody here has checked either kind; `python skills/journal-atlas/scripts/coverage_by_tier.py` prints the same count per tier.

Four adjacent fields — psychology, philosophy, HCI, cognitive science — are
**<!--n:core_pct-->69<!--/n-->% of the corpus (<!--n:core-->388<!--/n--> of <!--n:total-->566<!--/n-->)**. Everything else is a thin, deliberately
chosen sample of the venues an author in those fields might reach toward: the
five general-science megajournals, the five general-medicine journals, the major
ML/NLP conferences. They are landmarks, not coverage.

What is thin or absent, why the distribution looks like this, and how complete an individual entry is: [docs/COVERAGE.md](docs/COVERAGE.md).

---

## Tier System

Each entry has two orthogonal axes:

**Evidence Quality** (`Sourced` ↔ `Estimated`) — how are the Soft Metadata claims backed? (Not: has a person checked them. None has.)

**Completeness** (`Skeleton` ↔ filled) — has Soft Metadata been written at all?

Lifecycle:

```
Skeleton ──[Soft Metadata written from family-level norms]──► Estimated
   (no tier yet, > [!NOTE] banner)                            (> [!WARNING] banner)
                                                                     │
                                              [evidence accumulates: article counts,
                                               source URLs, first-hand experience]
                                                                     ▼
                                                                 Sourced
                                                              (no banner)
```

Current distribution: **<!--n:sourced-->114<!--/n--> Sourced · <!--n:estimated-->0<!--/n--> Estimated · <!--n:ai-->448<!--/n--> AI-Researched · <!--n:skeleton-->4<!--/n--> Skeleton = <!--n:total-->566<!--/n--> total** (<!--n:journals-->535<!--/n--> journals + <!--n:conferences-->31<!--/n--> conferences). On 2026-11-23 and 2026-11-24, 103 entries moved to Sourced after meeting the gate in `scripts/tier1_gate.py` (at least 6 of 7 Soft Metadata subsections with two or more cited lines each) and an independent spot-check of their claim–source pairs; the check found no pair contradicted by its source, but a handful of pairs were only partly supported, and those were corrected.

**What the tier names do not mean.** No tier requires a first-hand human report: **<!--n:first_hand-->12<!--/n--> of <!--n:total-->566<!--/n--> entries** carry a first-hand account of a submission or review (a `### First-hand reports` line, or `personal experience YYYY`, `contributed by @handle`); <!--n:first_hand_public_log-->12<!--/n--> of them quote an author's own public submission log rather than a contributor. Every entry was written by the maintainer working with an AI model; there are no outside contributors yet.

- **Sourced** is deeper per-journal research that the maintainer directed and an AI carried out: claims cite article counts and source URLs. It is the default state of an entry with no warning banner. Promotion does not require anyone who has submitted to or reviewed for the journal, and it does not mean anyone did. (Formerly "Tier 1 (evidence-backed)".)
- **Estimated** is a family-level estimate: Soft Metadata adapted from norms shared by a group of similar journals, with no per-journal sources. It is not human-verified either. (Formerly "Tier 2 (community estimate)"; "community" named the knowledge it was adapted from, not people who reviewed the entry.)
- **AI-Researched** entries are per-journal research against public sources with honest blanks, and are likewise not human-verified.
- Scoring does not read the tier. It reads evidence *coverage*, so an Estimated entry counts as a filled field. See [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md#what-the-tier-names-do-and-do-not-mean).

Separately from tier, 14 entries carry a **publication-status banner**: 12 verified as ceased or renamed (each naming its successor, so a rejected manuscript has somewhere to go) and 2 flagged dormant where no issue could be confirmed for over a decade but no closure notice exists either. Recommending a venue that cannot accept submissions wastes the one thing an author cannot get back, so these are marked rather than silently ranked. AI-Researched is a third evidence basis introduced by the v2 coverage-first pivot — see [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md#a-third-evidence-basis-ai-researched-2026-07) for what it means.

Full methodology + upgrade workflow in [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md).

---

## How This Got Here

Ask a capable model where to send your paper and you get the most prestigious venues in the general area, delivered with the same confidence whether or not it knows the journal; what actually decides the outcome — fee budget, word ceiling, ethics approval, the reviewer pool — is written down nowhere machine-readable.
Journal Atlas began on 2026-05-12 as dogfooding of one researcher's own submission problem (22 → 163 entries), pivoted on 2026-07-13 to breadth (an ISSN spine and an AI research pipeline took it from 163 to 399 entries the same day), spent ten days finding what was wrong with it, and went public on 2026-07-31.
Since 2026-12-16 a second AI agent, **Meta** on [Muse](https://muse.ai/), does the community research and hands it over as ledgers and facts tables; each row is checked against its source before it is written into an entry, and the maintainer decides what merges.

The full history, dated by commit: [docs/HISTORY.md](docs/HISTORY.md).

---

## Automation Scripts

13 scripts in `skills/journal-atlas/scripts/` plus 10 pipeline scripts in `scripts/spine/` — all Python 3.10+, MIT-licensed. What each one does: [docs/SCRIPTS.md](docs/SCRIPTS.md); setup: [scripts/README.md](skills/journal-atlas/scripts/README.md).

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

**If you have submitted to or reviewed for a journal, you hold data this project cannot obtain any other way.** `/ja-validate <journal name>` interviews you conversationally and writes a PR-ready patch into `dist/`. **One journal is a real contribution.**
The questions it asks about, and what happens when your account contradicts an entry: [docs/CONTRIBUTING_PATHS.md](docs/CONTRIBUTING_PATHS.md#path-2--backfill-what-only-you-know).

### Everything else

- **`/ja-contribute`** — cold-write a new entry from scratch
- **[Submission Experience report](.github/ISSUE_TEMPLATE/submission-experience.md)** — structured issue for a post-submission retrospective
- **Traditional PR** — copy [`TEMPLATE.md`](skills/journal-atlas/TEMPLATE.md), fill what you know, leave the rest blank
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

Full multi-turn session transcripts demonstrating the skill end-to-end:

- **[Self-State Dynamics in Altered-State Autoethnography](use-cases/self-state-altered-states-autoethnography.md)** *(EN)* / **[繁體中文](use-cases/zh-Hant/self-state-altered-states-autoethnography.md)** — 8-turn session covering recommendation, constraint changes, rejection recovery, comparison verdict, and out-of-coverage honesty

See [`use-cases/`](use-cases/) for the contribution template and how to submit your own case study.

---

## What This Is NOT

- **Not a journal ranking.** We provide metadata; you decide what matters.
- **Not a predatory journal blacklist.** Use [Cabells](https://www2.cabells.com/) for that.
- **Not a replacement for Scimago/JCR.** We aggregate their quantitative metrics as a convenience. Our value is the soft metadata they don't have.
- **Not a paper-discovery tool.** For finding papers across the web related to your research, use [Connected Papers](https://www.connectedpapers.com/), [Research Rabbit](https://www.researchrabbit.ai/), [Litmaps](https://www.litmaps.com/), or [Semantic Scholar](https://www.semanticscholar.org/). Journal Atlas does help you find papers **within a specific journal** via `/ja-related` — useful for cover-letter prep.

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
4. Use `/ja-related` to find papers to cite within the chosen venue

---

## Lineage

Journal Atlas stands on a 20-year tradition of journal recommenders, from JANE (2007) to B!SON, and owes a particular debt to Mark E. Eaton's [Open Journal Matcher](https://github.com/MarkEEaton/open-journal-matcher), taken offline in 2022 with an invitation for someone to pick up where it left off.
The systems, what this project owes OJM, and what it adds: [docs/LINEAGE.md](docs/LINEAGE.md).

We are complementary to B!SON, not competing. Use B!SON to discover candidate OA journals, then read their Journal Atlas pages to understand what submission *actually* involves. See [INSPIRATION.md](INSPIRATION.md) for the full data sources and reference materials.

---

## Acknowledgments

**Founding author**: Meng-Han Lee ([Zaious](https://zaious.dev/)), Independent HCI Researcher and AI Agent Architect. Originator of the [Agentic Social Affordance Framework (ASAF)](https://doi.org/10.5281/zenodo.19652278).

**AI Agent Team**: ChronicleCore — a multi-agent system collaborating under Zaious's direction. Architect: Cardinal (樞機師 / Yui). Other agents will be credited as they contribute. See [AUTHORS.md](AUTHORS.md) for the full team and contributor roster.

Built by researchers, for researchers. Open to contributions.

See [INSPIRATION.md](INSPIRATION.md) for a full list of tools, papers, and concepts that influenced this project's design — including the ScienceClaw venue-templates corpus that contributed Format and family-level Soft Metadata to several entries.

---

## License

Journal Atlas uses a **dual libre/open-license** model:

- **Content** (Markdown files, journal entries, documentation, templates) — [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/) (CC BY-SA 4.0) — the same copyleft license used by Wikipedia.
- **Code** (everything under `skills/journal-atlas/scripts/`) — [MIT License](LICENSE-CODE)

**Attribution is required for all uses.** See [CITATION.cff](CITATION.cff) for the preferred citation format and [AUTHORS.md](AUTHORS.md) for the full credits.

**ShareAlike (copyleft) protects the commons.** You may share and adapt Journal Atlas content for any purpose, including commercial use, but derivative works must be released under the same CC BY-SA 4.0 license. This prevents proprietary absorption while keeping the knowledge base genuinely free.

This dual model aligns with the Free Software Foundation's Four Freedoms, the Open Source Initiative's Open Source Definition, and Creative Commons' Definition of Free Cultural Works.

**Partnerships & integrations** — for deeper collaboration beyond what the license requires (custom datasets, sustained integrations, etc.), contact **Meng-Han Lee at zaious.design@gmail.com**.

Full license details: [LICENSE](LICENSE) | [LICENSE-CODE](LICENSE-CODE)
