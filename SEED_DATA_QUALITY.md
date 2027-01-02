# Seed Data Quality & Confidence Tiers

> 🌐 **Languages**: English | *(Traditional Chinese version welcome via PR)*

This document explains how the seed journal entries were authored, the differences in evidentiary backing between them, and how the community can help upgrade lower-confidence entries.

We believe a community-maintained knowledge base only earns trust if it is honest about what it doesn't yet know. This page is that honesty.

## What the tier names do and do not mean

Until 2026-11-24 these were called Tier 1 and Tier 2; the JCDL 2026 paper (tag `jcdl2026`) uses the old names. The names do not mean a person verified anything.

Written 2026-11-22, because the names suggest more than the entries contain (the counts are kept current by `sync_counts.py`):

- **First-hand human reports: <!--n:first_hand-->11<!--/n--> of <!--n:total-->1104<!--/n--> entries** (Sourced <!--n:sourced-->114<!--/n-->, Estimated <!--n:estimated-->0<!--/n-->, AI-Researched <!--n:ai-->981<!--/n-->; <!--n:first_hand_public_log-->11<!--/n--> of them with a report quoted from an author's own public submission log), counted from the lines under `### First-hand reports` (`via: contributor` or `via: public log <URL>`) and the exact markers the contribution skill writes: `personal experience YYYY`, `contributed by @handle`, `confirmed by personal experience`. A first-hand account typed into free text without a marker would not be found by this count.
- **Who wrote the entries.** The maintainer, working with an AI model, for all three tiers. There are no outside contributors yet. "Sourced" is not "a human checked it"; it is "the claims cite specific counts and sources". The promotion rule below asks for cited evidence, and accepts OpenAlex publication patterns in place of personal experience.
- **"Estimated" (called "Community estimate" until 2026-11-24).** Family-level Soft Metadata adapted from norms shared by similar journals. The word *community* names where the knowledge comes from, not people who reviewed this entry.
- **Second-hand human data does exist in places**, mainly SciRev review-time statistics with a stated sample size (about 74 entries, found by text match, so possibly more). Review culture, desk-reject behaviour and attitude to methods have no first-hand source in any entry.
- **Scoring does not read the tier.** It reads evidence coverage: the share of the six scoring dimensions that have a value. An Estimated entry has a value in nearly every dimension and so scores as fully covered; an AI-Researched entry leaves unsupported dimensions blank and is scored on about 40%. In a test of 2026-11, across three in-domain profiles, journals only, Estimated held 49 of the 60 top-20 slots and AI-Researched held 1, although AI-Researched was 59% of the corpus. That is one reason the family-level estimates were removed in December (below). `fit_score.py` does not downweight a tier; the recommendation workflow must say the tier aloud.
- **Table 1 of the JCDL 2026 paper** uses the same coverage measure; its Estimated row is "100%" for that reason. The paper's numbers belong to tag `jcdl2026`.

**Update 2026-11-23.** 94 entries were added (23 in `education/`, 11 in `ai-society/`, 13 in `philosophy/`, 6 each in `economics/`, `management/` and the new `game-studies/`, 3 in `hci/`, 5 each in `library-science/` and `political-science/`, and 4 each in `communication/`, `sociology/`, `anthropology/` and `linguistics/`) and 103 entries moved to Sourced, giving 493 entries: **114 Sourced · 149 Estimated · 230 AI-Researched**. First-hand human reports: still **0 of 493**. A move to Sourced required, per entry: `scripts/tier1_gate.py` passing with at least 6 of 7 Soft Metadata subsections carrying two or more cited lines (a line that records a gap, such as an unreadable page or "0 reviews", does not count); and an independent spot-check of 8 to 12 claim–source pairs in which the verifier fetched each source and found no pair contradicted. Verifiers did find defects (a template comment read as policy, an inflated keyword share, board counts that did not add up, claims attributed to the wrong page); each was corrected before promotion and is named in the entry's changelog. Entries whose key facts rested only on search-engine summaries of unreadable pages, or that passed the gate by only 5 of 7, stayed where they were until their pages were read in a real browser (Educational Philosophy and Theory, Educational Theory, Learning, Media and Technology, Information, Communication & Society and Technology in Society were then re-checked there and promoted on 2026-11-23). A second batch of 16 entries (8 education, 8 philosophy) went through the same gate and one independent spot-check before promotion. A third batch of 12 (comparative philosophy, economics, organisation and management, AI) followed the same path, with one more check of what the corrections added for the three entries that were rewritten from newly readable live pages. A fourth batch of 27 entries (library and information science, communication, sociology, anthropology, political science, linguistics, and more education, economics and management) was written from regional and national journal registers and recent field lists, independently spot-checked (6 pairs per entry, sources re-fetched and Crossref counts re-run), corrected, and promoted when the gate and the check both passed; Applied Linguistics was promoted after its pages were re-read in a real browser. Where a live page answered only in a real browser, the maintainer's own browser was used to read public pages; nothing was logged into or downloaded. Figures that depend on OpenAlex are marked "not independently re-run" where the daily request budget ran out. A fifth batch of 10 (information science, communication, sociology, anthropology, international relations, science and technology studies, philosophy of science, linguistics) and a sixth of 6 video-game and game-studies journals went through the same pipeline. Pages that curl could not read were re-read in the maintainer's own browser for about 30 existing entries; those recovered rows were read directly from the pages and have not had a separate independent spot-check. Held back as AI-Researched: Quantitative Science Studies, Game Studies, Simulation & Gaming and IEEE Transactions on Games, whose key pages are readable only from archived copies or only in a real browser without a second check. The 11 entries that were already Sourced were re-researched the same way; none passed the gate before (8 reached 4 of 7, 2 reached 3, 1 reached 1) and all now do. Median evidence coverage across the three Table 1 profiles is now Sourced 75% (range 50–100), Estimated 100%, AI-Researched 40%: Sourced sits below Estimated because it leaves blank the dimensions it could not source, while Estimated holds an estimate in every field and is scored as covered.

**Update 2026-12-18 and 2026-12-19.** Every remaining Estimated entry moved to AI-Researched in six batches: 52 psychology entries (two batches of 26), 28 HCI journals, 27 HCI conferences and cognitive-science journals, 25 conferences in machine learning, language processing and data mining and biology journals, and the last 17 (multidisciplinary, medical, physics and one in writing studies), after their key submission facts (peer review, word and abstract limits, open access model, APC, time to first decision, acceptance rate, AI policy) were gathered and each checked against its page; facts that could not be checked (pages behind a security check or that would not render) were left out. The family-level estimates in their Soft Metadata and Strategic Notes were removed: what has a per-journal source stays, the rest is left pending. Methodological Preferences and Sensitive Topics scores that stayed were capped to what their OpenAlex keyword count supports, by the same rule as the other AI-Researched entries; scores resting only on a topic count were left pending. Current distribution: **<!--n:sourced-->114<!--/n--> Sourced · <!--n:estimated-->0<!--/n--> Estimated · <!--n:ai-->981<!--/n--> AI-Researched** of <!--n:total-->1104<!--/n--> entries.

A tier is therefore a statement about how an entry's claims are sourced, never about who has verified them. The way to change that is a first-hand report: `/journal-atlas:ja-validate` in Claude Code, or the [form on the website](https://journal-atlas.chroniclecore.com/contribute/), which needs no account.

## Two orthogonal dimensions

To avoid confusion, we track entry quality across **two independent axes**:

1. **Evidence Quality** (`Sourced` vs `Estimated` vs `AI-Researched`) — how trustworthy are the Soft Metadata claims that have been written?
2. **Completeness** (`Skeleton` vs filled) — has Soft Metadata been written at all, or is the entry still a structural scaffold?

A Skeleton entry has **no Tier assignment yet** because there's nothing to evaluate. Sourced / Estimated / AI-Researched only apply once Soft Metadata has been authored.

### A third evidence basis: AI-Researched (2026-07)

Starting with the v2 "coverage-first" pivot (see [docs/ATLAS_V2_DESIGN.md](docs/ATLAS_V2_DESIGN.md)), a new batch of entries was added via a different process than either Sourced or Estimated: **per-journal AI research** against live public sources (publisher policy pages, recent publications, SciRev, and mandatory cross-language checks against 小木虫/fabiaoji/知乎), with a per-field `signal_quality` (0–5) score and honest blanks where no public evidence existed — never generic family-level filler.

This is neither Sourced (deeper per-journal research, directed by the maintainer and carried out with an AI) nor Estimated (family-level estimate adapted across many journals at once): it sits in between, with real per-journal citations but often thinner coverage than Sourced, especially on the long tail where no public discussion exists. Rather than force these into the existing two-tier vocabulary, they carry their own banner:

> [!NOTE]
> **AI-Researched (YYYY-MM-DD)** — per-journal sourced facts with an explicit `signal_quality` score; see the entry's "AI-Research Notes" subsection for exactly what was checked and why any field is blank.

**What AI-Researched entries have**: Identity/Metrics/Subject Density from the spine (OpenAlex + JUFO + CAS 中科院分区 + Norwegian Register + DOAJ — all deterministic, sourced facts, no LLM involved); Policies (AI policy, peer review type, preprint) and Positioning (current acceptance focus) from cited per-journal research; Experiential facts (review time, desk-reject notes, reviewer culture) where a public source existed.

**What they intentionally leave `(pending)`**: the deeply subjective Sourced/Estimated subsections — Epistemological & Political Leanings, scored (0–5) Methodological Preferences, Voice & Style, the Sensitive Topics table, and all of Strategic Notes (Hard Blockers / Soft Tax / Best-vs-Not-Recommended-For / Rejection Fallback Chain). These require either lived submission/review experience or a maintainer's deliberate judgment call — AI-research's pipeline was designed to never estimate them without a source, so they're honest gaps, not oversights. Community contributions via `/journal-atlas:ja-validate` or the [website form](https://journal-atlas.chroniclecore.com/contribute/) are exactly how these get filled.

## Lifecycle

```
            ┌─────────────┐
            │  Skeleton   │  Auto-generated from OpenAlex.
            │  (no Tier)  │  Soft Metadata = placeholders.
            └──────┬──────┘  Banner: > [!NOTE]
                   │
       /ja-validate │ /ja-contribute / direct PR
                   │
                   ▼
            ┌─────────────┐
            │  Estimated  │  Soft Metadata adapted from family-level
            │ (not per-   │  norms; no per-claim evidence cited.
            │  journal)   │  Banner: > [!WARNING]
            └──────┬──────┘
                   │
       evidence    │ accumulates (article counts, source URLs,
                   │ first-hand submission/review experience)
                   ▼
            ┌─────────────┐
            │   Sourced   │  Soft Metadata claims have specific
            │ (cites      │  cited evidence (article counts,
            │  sources)   │  source URLs, publication patterns).
            └─────────────┘  No banner (default state).
```

## Current distribution

| State | Count | Banner | Where |
|-------|-------|--------|-------|
| **Skeleton** | <!--n:skeleton-->9<!--/n--> | `> [!NOTE]` | New entries that hold structure only; the earlier ones were filled in 2026-05. |
| **Estimated** | <!--n:estimated-->0<!--/n--> | `> [!WARNING]` | <!--n:estimated_journals-->0<!--/n--> journals + <!--n:estimated_conferences-->0<!--/n--> conferences. Family-level claims without per-journal evidence. The tier is kept for reading older versions; no entry uses it now. |
| **Sourced** | <!--n:sourced-->114<!--/n--> | none | Across most field directories. Claims cite specific sources; promoted through `scripts/tier1_gate.py` (at least 6 of 7 Soft Metadata subsections with two or more cited lines) and a spot-check of claim–source pairs. The first 11 (8 psychology, 3 qualitative methods) date from 2026-05. |
| **AI-Researched** | <!--n:ai-->981<!--/n--> | `> [!NOTE]` | In most field directories. Per-journal AI research with cited `signal_quality` (0–5); see above. |
| **Total** | **<!--n:total-->1104<!--/n-->** | | |

The first AI-Researched entries (236 when they were added; some have since moved to Sourced) came from the v2 coverage-first pivot (2026-07-13): three demand-ranked target lists (psychology 185, philosophy 107, hci 64 — 100% covered, zero gaps) minus 114 journals that already had an existing entry (those are candidates for a future patch pass, not yet merged in). `overall_signal_quality` distribution across all 350 researched journals: 0 (4), 1 (50), 2 (219), 3 (71), 4 (6) — the bulk sitting at 2/5 (policy + positioning facts, thin-to-no experiential signal) is the expected shape of the long-tail cliff documented in `docs/ATLAS_V2_DESIGN.md` §2. See `references/_soft_metadata_drafts/GAPS_AND_NOTES.md` for the full merge/dedup log, including 4 defunct-ISSN entries flagged for cleanup.

### Field-directory breakdown

| Field | Count | Notes |
|-------|-------|-------|
| `psychology/` | <!--n:entries_psychology-->182<!--/n--> | The 8 oldest Sourced entries are here |
| `philosophy/` | <!--n:entries_philosophy-->145<!--/n--> | New field directory in 2026-07 |
| `hci/` | <!--n:entries_hci-->69<!--/n--> | Journals; the conferences are listed below |
| `library-science/` | <!--n:entries_library_science-->35<!--/n--> | New in 2026-11 |
| `education/` | <!--n:entries_education-->65<!--/n--> | New in 2026-11 |
| `ai-society/` | <!--n:entries_ai_society-->26<!--/n--> | New in 2026-11 |
| `cognitive-science/` | <!--n:entries_cognitive_science-->25<!--/n--> | Includes neuroscience journals and TACL |
| `biology/` | <!--n:entries_biology-->17<!--/n--> | Cell and molecular biology, bioinformatics |
| `management/` | <!--n:entries_management-->102<!--/n--> | New in 2026-11; organization studies and information systems; marketing, accounting, operations and international business added in 2026-12 |
| `communication/` | <!--n:entries_communication-->25<!--/n--> | New in 2026-11 |
| `multidisciplinary/` | <!--n:entries_multidisciplinary-->14<!--/n--> | Nature, Science, PNAS, PLOS ONE and others |
| `medical/` | <!--n:entries_medical-->57<!--/n--> | General medicine and digital health |
| `economics/` | <!--n:entries_economics-->104<!--/n--> | New in 2026-11; more field and finance journals added in 2026-12 |
| `game-studies/` | <!--n:entries_game_studies-->6<!--/n--> | New in 2026-11 |
| `qualitative-methods/` | <!--n:entries_qualitative_methods-->11<!--/n--> | 3 of the oldest Sourced entries are here |
| `political-science/` | <!--n:entries_political_science-->26<!--/n--> | New in 2026-11 |
| `sociology/` | <!--n:entries_sociology-->24<!--/n--> | New in 2026-11 |
| `anthropology/` | <!--n:entries_anthropology-->26<!--/n--> | New in 2026-11 |
| `linguistics/` | <!--n:entries_linguistics-->80<!--/n--> | New in 2026-11; applied linguistics and language teaching added in 2026-12 |
| `environment/` | <!--n:entries_environment-->7<!--/n--> | New in 2026-12 |
| `physics/` | <!--n:entries_physics-->3<!--/n--> | Physical Review Letters, Physical Review Research, Nature Physics |
| `conferences/hci/` | <!--n:entries_conferences_hci-->30<!--/n--> | CHI, CSCW, UIST, DIS and others |
| `conferences/ml/` | <!--n:entries_conferences_ml-->13<!--/n--> | NeurIPS, ICML, ICLR, CVPR, AAAI |
| `conferences/nlp/` | <!--n:entries_conferences_nlp-->5<!--/n--> | ACL, EMNLP, NAACL |
| `conferences/data-mining/` | <!--n:entries_conferences_data_mining-->7<!--/n--> | KDD, WWW |
| **Total** | **<!--n:total-->1104<!--/n-->** | Every entry passes `scripts/validate_structure.py` (CI) |

### Fallback-chain coverage (P3-2 + P3-4 ledger, as of 2026-05-17)

P3-2 + P3-4 systematically swept the entries containing `community contribution welcome` markers across three passes:

- **P3-2 Pass 1 (linker)**: replaced 17 venue mentions with relative-path links to existing Atlas entries
- **P3-2 Pass 2 (build + relink)**: added 10 high-leverage new entries + 6 more venues linked
- **P3-4 (build + relink)**: added 21 niche entries (19 journals + 2 conferences) + 21 more venues linked

After all three passes, 44 venue mentions have been resolved across 51 originally-marked entries.

**Remaining**: 25 markers / 29 venue mentions across 22 entries — these are deeper-niche venues (Briefings in Functional Genomics, Genome Biology, Journal of Neuroscience, Heliyon, Imaging Neuroscience, Career Development Quarterly, Sustainability Science, Educational Researcher, etc.) or generic-tag references ("other educational-research journals" / "Specialty IEEE Transactions in relevant subfield" / "Specialty Physical Review journal" / "other topics") that cannot be resolved to a single entry. These intentionally stay as community-contribution markers and represent the entry points for future contributors.

### Schema version

All entries conform to **schema v1.3**, checked in CI by `validate_structure.py`. It introduced:
- **`Venue type`** required field in Identity (`Journal` / `Conference` / `Proceedings-Journal`)
- **`Conference Specifics`** required H2 section for `conferences/` subtree (4 sub-tables: Submission Cycle, Program Committee, Submission Format, Review Format) + Conference Calendar
- Path-aware validation: `validate_structure.py` enforces Conference Specifics only on `conferences/` entries.

### Society Registry (P3-3, schema `society-v1`)

A separate Society Registry under `references/societies/` provides reverse-index metadata: for each major society / publisher in the Atlas, the registry lists all owned venues, society-wide policies (AI / Authorship / OA / Ethics), editorial culture norms, and cross-venue submission strategy (rejection cascade paths).

| Society | Type | Atlas venues | Path |
|---------|------|-------------|------|
| ACM SIGCHI | Society | 8 conferences + 5 journals | [→](skills/journal-atlas/references/societies/acm-sigchi.md) |
| ACM SIGACCESS | Society | 1 conference + 1 journal | [→](skills/journal-atlas/references/societies/acm-sigaccess.md) |
| ACL | Society | 3 conferences + 2 journals | [→](skills/journal-atlas/references/societies/acl.md) |
| APS | Society | 2 journals | [→](skills/journal-atlas/references/societies/aps.md) |
| APA | Society | 12 journals | [→](skills/journal-atlas/references/societies/apa.md) |
| Cell Press | Publisher | 6 journals | [→](skills/journal-atlas/references/societies/cell-press.md) |
| Nature Portfolio | Publisher | 8 journals | [→](skills/journal-atlas/references/societies/nature-portfolio.md) |
| PLOS | Publisher | 3 journals | [→](skills/journal-atlas/references/societies/plos.md) |

The registry has its own lightweight validator (`scripts/validate_societies.py`) checking schema marker + required H2 sections. Society entries are not subject to the journal/conference Venue type or Conference Specifics validation.

## Confidence tiers

Each journal entry under `skills/journal-atlas/references/journals/` was authored through a structured process. The depth of evidentiary backing varies by source:

### Skeleton — Auto-generated scaffold (<!--n:skeleton-->9<!--/n--> entries)

**Backing**: Identity / Metrics / Subject Density / Open Access fields populated automatically via `scripts/import_openalex.py` from the OpenAlex API. Soft Metadata sections (Reviewer Pool Characteristics, Framing Requirements, Methodological Preferences, Voice & Style, Sensitive Topics, Practical Concerns) and Strategic Notes are placeholder text awaiting contributor input.

**What Skeleton means in practice**:
- Structural data is reliable (Identity, h-index, OA model, etc.)
- Soft Metadata sections display `*(pending)*` or `*(fill manually)*` placeholders: markers that nothing has been written yet
- The recommendation workflow's `Step 5: Check Before You Conclude` requires AI agents to flag Skeleton entries to the user
- These entries should not be ranked or recommended as if their Soft Metadata existed
- Estimated subjective-judgment uncertainty: **N/A — no judgment yet recorded**

**How to upgrade a Skeleton entry**: research its policies, format, positioning and reviewer culture, cite a source for each fact and leave the rest blank with a reason; it then becomes AI-Researched. Estimates without a source are no longer accepted. This can be done conversationally via `/journal-atlas:ja-validate <journal>` or `/journal-atlas:ja-contribute`.

### Sourced (<!--n:sourced-->114<!--/n--> entries)

**Backing**: Per-journal research in public sources, directed by the maintainer and carried out by an AI: targeted OpenAlex topic queries, recent publications, and the publisher's own policy pages. It is not first-hand experience of submitting to or reviewing for the journal.

**The first 11 entries (2026-05)**; the others were promoted from 2026-11-23 on:

| Field | Journals |
|-------|----------|
| psychology (8) | Collabra: Psychology, Culture & Psychology, Frontiers in Psychology, New Ideas in Psychology, Phenomenology and the Cognitive Sciences, Review of General Psychology, Self and Identity, Theory & Psychology |
| qualitative-methods (3) | Cultural Studies ↔ Critical Methodologies, Qualitative Inquiry, Qualitative Research in Psychology |

**What Sourced means in practice**:
- Soft Metadata claims often include specific article counts ("48 articles on self-state ecosystem 2020–2025") with source attribution
- AI Policy, Word Limit, Embargo, OA APC pricing all sourced from publisher author guidelines (with retrieval dates)
- Reviewer pool characteristics and framing requirements informed by recent publication patterns and (where available) published reviewer reports
- Estimated subjective-judgment uncertainty: ~15%

### Estimated (<!--n:estimated-->0<!--/n--> entries)

> No entry has been Estimated since 2026-12-19. This section describes the tier as it was, for readers of older versions and of the JCDL 2026 paper.

**Backing**: Identity / Metrics / Policies / Format / Subject Density populated from OpenAlex API and publisher author guidelines (high reliability). Soft Metadata authored from community / family-level knowledge rather than per-entry evidence harvesting.

**Composition** as of 2026-07 (152 entries; all have since moved to Sourced or AI-Researched):
- **Journals (132)**: 11 original HCI journals + 17 ScienceClaw-adapted entries (multidisciplinary / biology / medical) + 75 Phase 4 promotions (across all field directories) + 10 P3-2 high-leverage additions (Bioinformatics / NAR / Cell Reports / Nature Physics / PRR / 4 ACM HCI journals / TACL) + 19 P3-4 niche additions (3 biology / 1 multidisciplinary / 4 neuroscience / 7 psychology / 3 hci / 1 qual-methods)
- **Conferences (20)**: 8 HCI (ACM SIGCHI family) + 5 ML (NeurIPS-style) + 3 NLP (ACL family + ARR rolling review) + 2 Data Mining (KDD / WWW) + 2 P3-4 (ACM ASSETS / ACII)

**What Estimated means in practice**:
- Identity / Metrics / Policies are reliable (OpenAlex + publisher / conference CFP)
- Subject Density top topics are reliable (OpenAlex output for journals; CFP topic areas for conferences)
- **Reviewer Pool Characteristics, Framing Requirements, sensitive-topic receptiveness without article counts, and methodology receptiveness scores without numbered evidence are family-level estimates**
- Each Estimated entry includes a visible warning banner in its Soft Metadata section
- Conference entries additionally use family-level (HCI / ML / NLP / Data Mining) Soft Metadata templates adapted from ScienceClaw `cs_conference_style.md`, `ml_conference_style.md`, `reviewer_expectations.md` (MIT)
- Estimated subjective-judgment uncertainty: ~40-50%

A representative example of Estimated calibration limits: a `topic_trend_scan.py` audit of TOCHI's last 5 years (374 publications) found 0 articles tagged `autoethnography`, even though the Estimated entry rated autoethnography receptiveness at 3/5 based on third-wave HCI generalizations. Gaps of this kind are why the estimates were replaced by sourced facts or blanks.

## Why the distinction matters

Sourced entries cite a source for each claim, so a recommendation built on them can be traced and checked; none has been verified by a person who has submitted there. AI-Researched entries cite sources too, but leave much of the reviewer culture blank, so a recommendation built on them rests on less. Cross-check either kind before committing to a submission decision.

`fit_score.py` does not downweight a tier. It lowers the weight of missing evidence instead, and shows how much of each score had data behind it.

## Upgrading an entry

Contributions that move an AI-Researched entry towards Sourced, or fill what research cannot find:

1. **Tell us what happened when you submitted or reviewed.** A first-hand report goes under `### First-hand reports`, one line per reporter ([format](CONTRIBUTING.md#review-process)). Without GitHub, use the [form on the website](https://journal-atlas.chroniclecore.com/contribute/).
2. **Run `scripts/topic_trend_scan.py`** against the journal with field-specific keywords; add the resulting evidence to Subject Density / Sensitive Topics / Methodological Preferences with cited article counts.
3. **Fill a `(pending)` field from a page you can cite**, with the URL and the date you read it.

Workflow (from `skills/journal-atlas/`):

```bash
# 1. Pick an AI-Researched entry and run a topic scan with field-relevant keywords
python scripts/topic_trend_scan.py --issn <issn> --years 5 \
    --keywords "semi-structured interviews,nurses,scheduling,mobile app"

# 2. Open the journal .md and replace pending values with evidence
#    (cite article counts or a URL and the date you read it)

# 3. Validate the entry, and see whether it meets the Sourced gate
python scripts/validate_structure.py references/journals/hci/<your-entry>.md
python scripts/tier1_gate.py references/journals/hci/<your-entry>.md

# 4. Open a PR; for a promotion, give the reasons in the description
```

An entry becomes Sourced when:

- `scripts/tier1_gate.py` passes: at least 6 of the 7 Soft Metadata subsections carry two or more cited lines each
- an independent spot-check of its claim–source pairs finds none contradicted by its source, and what it finds is corrected
- its banner has been removed and the maintainer has approved the promotion

## What's not in this document (yet)

- Per-entry confidence breakdown beyond the tier and `signal_quality`
- Automated tier-promotion detection (planned for a future `scripts/audit_tiers.py`)
- Cross-entry consistency checks (e.g. journals from the same publisher should share embargo policy unless one of them explicitly overrides)

## Metrics freshness

All quantitative metrics in the original 22 seed entries were sourced from OpenAlex on 2026-05-13 / 2026-05-14. Subsequent batches (Q1 expansion, ScienceClaw absorption, Phase 4 family-promotion, P3-1 conferences) were captured 2026-05-15 through 2026-05-17. Conference acceptance rates / submission cycle details for the 18 P3-1 entries are drawn from public CFP / conference websites (last verified 2026-05-17), not OpenAlex. `scripts/update_metrics.py` runs monthly via [.github/workflows/refresh-metrics.yml](.github/workflows/refresh-metrics.yml), which opens a PR with the proposed metric changes rather than committing them directly. A refresh is dated in the entry's `Metrics refreshed` line; `Last verified` stays the date on which the entry was last checked against its sources.

## Acknowledgments

This honest-disclosure framing was developed in dialogue with the founding author and the ChronicleCore expert system during pre-release quality review. See [AUTHORS.md](AUTHORS.md) for the full team.
