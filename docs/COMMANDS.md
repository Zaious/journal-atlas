# Skills and Slash Commands

> Moved here from the [README](../README.md) on 2026-12-18; the text is unchanged apart from heading levels and relative links.

## Skills Overview

The plugin contains **two skills**, each addressing a different workflow:

### `journal-atlas` — The Advisor

Use when you have a paper and need decisions: recommendations, comparisons, rejection recovery, structured queries, lateral discovery.

**Capabilities**:
- Read the journal knowledge base
- Apply hard constraints (word limit, APC budget, AI policy, IRB, OA requirement)
- Rank candidates by soft fit across 6 dimensions
- Walk Rejection Fallback Chains
- Present recommendations with cited evidence and Tier-aware confidence flags

**Entry-count-aware design** scales from current <!--n:total-->547<!--/n--> entries and beyond:
- ≤20 entries: direct read
- 21–50: `scripts/fit_score.py` pre-ranking
- 50+: mandatory pre-ranking; AI reads top 10–15
- 200+: `scripts/query_journals.py` field-filter first (now the default path at 399)

### `journal-atlas-contribute` — The Contributor

Use when you have experience to share: validating an existing entry, contributing a new journal, generating a PR-ready patch.

**Two modes**:

| Mode | When | What happens |
|------|------|--------------|
| **Mode B — Validate & Augment** *(preferred)* | Entry exists for the journal you mention | AI reads the existing entry, quotes claims back to you one at a time, captures your confirmations / corrections / additions, generates a Markdown patch with evidence-source upgrades (e.g. `(community estimate)` → `(personal experience 2024)`). Highest leverage for Tier 2 → Tier 1 promotion. |
| **Mode A — Cold Contribute** | No entry exists | AI offers OpenAlex-based scaffold, then walks through a 7-section structured interview filling Soft Metadata + Strategic Notes. |

**Output persistence is mandatory** — patches are written to `dist/contributed_<slug>.md` or `dist/patch_<slug>_<date>.md` for portable PR submission.

## Slash Commands

All commands prefixed `ja-` to avoid namespace conflicts. `$ARGUMENTS` passthrough lets you invoke directly with details.

### Advisor commands (route to `journal-atlas`)

#### `/ja-recommend`

Full 6-step recommendation workflow. Asks for your paper attributes if not provided.

**Example**:
```
/ja-recommend
> "12,000-word theoretical paper on embodied cognition. No IRB. $0 APC budget.
>  AI-assisted writing (will disclose). No immediate OA needed."
```

**You get back**: top 3 ranked recommendations with `Why it fits` evidence quotes, `Watch out for` risks, `Key stats`, `Cost` (subscription/OA paths), `If rejected, try next` fallback chain, and a `Journals Considered but Eliminated` transparency table.

#### `/ja-compare`

Head-to-head comparison of 2+ named journals.

**Example**:
```
/ja-compare
> "PCS vs RGP vs T&P — for a 12K theoretical paper, AI-disclosed,
>  immediate OA required, $0 budget"
```

**You get back**: a per-dimension table (Topic / Methodology / AI policy / Word limit / APC / Embargo / Reviewer culture / Sensitive topics) with explicit verdict per journal.

#### `/ja-fallback`

Rejection recovery — walks the Rejection Fallback Chain for a journal that rejected you.

**Example**:
```
/ja-fallback
> "PCS rejected me — reviewer said framing wasn't phenomenological enough.
>  Where should I try next?"
```

**You get back**: the journal's official Fallback Chain, filtered by your rejection reason if provided, plus a "pivot strategy" for adapting your paper to the next target.

#### `/ja-query`

Structured boolean filter — runs `scripts/query_journals.py` and presents the table.

**Example queries**:
```
/ja-query → "Show all Q1 psychology journals without AI permission gates"
/ja-query → "List Sage journals with zero embargo"
/ja-query → "Find journals accepting autoethnography at 3/5 or higher"
/ja-query → "Show me HCI journals sorted by h-index, top 10"
```

**You get back**: a filtered table with the specific data points that match. No AI reasoning over individual journals — pure deterministic filtering, scales to thousands of entries.

#### `/ja-similar`

Find journals algorithmically similar to a target — broader than the curated Rejection Fallback Chain.

**Example**:
```
/ja-similar → "What journals are most like PCS?"
/ja-similar → "Show me 10 closest to Qualitative Inquiry"
```

**You get back**: ranked similar journals with per-dimension contribution breakdown (topic Jaccard, methodology cosine, publisher match, OA model, h-index proximity, word-limit proximity, AI policy, embargo). Often surfaces lateral candidates the human-curated chain misses.

#### `/ja-related`

Find papers within a target journal matching your keywords — for cover-letter prep ("we engage with their recent X, Y, Z").

**Example**:
```
/ja-related → "Recent embodied-cognition papers in PCS, last 5 years"
/ja-related → "Self-state autoethnography papers in QRP, top 3"
```

**You get back**: ranked papers (title, authors, year, citation count, DOI) scored by keyword match + recency + citations. Markdown format ready to paste into a cover letter.

### Contributor commands (route to `journal-atlas-contribute`)

#### `/ja-contribute`

Cold Contribute mode — propose a new journal entry from scratch.

**Example**:
```
/ja-contribute
> "I want to add an entry for Behavioral and Brain Sciences. I've published there."
```

**Flow**: AI offers OpenAlex scaffold → structured interview across 7 Soft Metadata sub-sections (Epistemological Leanings / Framing / Methodological Preferences / Voice & Style / Reviewer Pool / Sensitive Topics / Practical Concerns) + Strategic Notes → generates full TEMPLATE-conformant entry → writes to `dist/contributed_<slug>.md` → guides you through PR submission.

#### `/ja-validate`

Validate & Augment mode — improve an existing entry from your experience.

**Example**:
```
/ja-validate
> "I submitted to PCS last year. Our entry's Reviewer Pool description —
>  is it accurate?"
```

**Flow**: AI reads PCS entry → quotes the Reviewer Pool claim → asks you to confirm/correct/expand → continues through other Soft Metadata sections relevant to your experience → generates a Markdown patch → writes to `dist/patch_pcs_2026-05-16.md` → guides you through PR submission.

**This is the recommended contribution path** — most efficient way to add the first-hand evidence that Estimated entries lack.
