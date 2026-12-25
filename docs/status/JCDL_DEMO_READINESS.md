# JCDL Demo Readiness

> Note (2026-11-24): this status document keeps the original names. Tier 1 is now called Sourced and Tier 2 is now called Estimated; the names do not mean a person verified anything. The JCDL 2026 paper (tag jcdl2026) uses the old names.

What the JCDL 2026 Posters & Demos track asks for, and what Journal Atlas had
at that point. Scoped to that one goal, not to the project being finished (see
[PROJECT_COMPLETION.md](PROJECT_COMPLETION.md) for that, which is a much
larger and different target).

Status of this document: assessment written 2026-07-27 against the state of
`main` at that date. Track-requirement facts were read from the official
JCDL 2026 CFP; everything else is measured from the repo.

---

## 1. What the track actually requires

From the JCDL 2026 Call for Posters and Demos:

| Requirement | Detail |
|---|---|
| Length | 2–4 pages excluding references (1 page for non-archival fast abstracts) |
| Format | ACM two-column, PDF |
| Review | **Single-blind** — author names and affiliations included |
| Demo-specific | **A working link is mandatory**: either a video of up to 5 minutes, or a live online interface |
| Deadline | 2026-08-14 AoE (notification 08-31, camera-ready 09-10) |
| Sessions | Hybrid; poster/demo sessions run in Gather.Town, with a 1-minute "Minute Madness" pitch |
| Awards | Best Poster / Best Demo |

The CFP explicitly invites emerging AI/LLM topics and work from academic,
industry, and cultural-heritage sectors.

## 2. What a demo has to show

1. **The artifact exists and works**, which is the point of the mandatory link.
2. **It is relevant to digital libraries.** Scholarly metadata infrastructure is
   in scope.
3. **The approach is new.**

## 3. The two claims

**Claim 1 — the metadata gap.** Existing journal-matching tools (JANE,
publisher-side finders, and the open-source Open Journal Matcher this project
credits in its README) match on **topic similarity**. None of them model
reviewer culture, framing requirements, sensitive-topic tolerance, AI-use
policy, first-person voice acceptance, or rejection-fallback paths. Those are
the things that actually decide whether a non-mainstream manuscript survives
review, and they are exactly what an author cannot recover from an abstract
similarity score.

**Claim 2 — contestable, confidence-labelled subjective metadata.** The
knowledge base makes subjective claims about real, named journals, and it
carries machinery for being honest and answerable about them:

- a tier system separating evidence-backed from community-estimate from
  AI-researched, surfaced in the data and to every consumer
- per-field `signal_quality` and deliberate blanks instead of plausible
  filler
- a written consumption contract that every consumer (skill, chat package,
  demo backend) points at rather than restating
- an adopted dispute mechanism with a `Disputed` marker that is orthogonal
  to tier, so a contested claim never renders as confidently as a settled one

Provenance, trust, and contestability in curated metadata is a digital
libraries problem.

## 4. Required

### 4.1 The demo must actually run end to end

**Status: DONE (2026-07-30).** The three-stage pipeline now completes real
requests on Gemini (`LLM_PROVIDER` selects Gemini or Anthropic; see
`demo/providers.py`). Verified in the browser: staged progress, tier-badged
evidence cards, and a streamed recommendation that cites per-row evidence and
flags tiers correctly.

The first real run exposed four defects that only surface under real traffic:
blank env vars overriding model defaults, page counts and years parsed as word
limits across 13 entries, field narrowing that starved the candidate set, and
tier being left to inference, which produced a self-contradiction. All fixed.

### 4.2 The repository must be public

**Status on 2026-07-27: not done.** `main` already carried the full 399-entry
corpus. **Done 2026-07-31:** the repository is public.

### 4.3 A recorded demo video

**Status: not started**, and now unblocked (4.1 is done). Up to 5 minutes. The natural
structure follows the pipeline: paste a paper description → watch the stages
resolve → open an evidence card to show the tier badge and the actual cited
article counts → show a `Disputed` marker → show an honest blank.

The evidence cards show that the recommendation is built from checkable records
rather than model recall.

## 5. Recommended, not required

### 5.1 A small retrospective evaluation

**Status: partly done (2026-07-30).** A 4-case skill eval now exists at
`skills/journal-atlas/evals/`, run against a no-skill baseline: 18/18 vs
11/18. In the JCR case, asked about a journal absent from the corpus, the
baseline produced a section headed "Who your reviewers will actually be", while
the skill declined and said so.

What it is not is an accuracy measurement. The assertions were written by
the skill's own author, one passes vacuously for the baseline, and n=4.
`fit_score.py`'s weights remain unvalidated against real submission
outcomes, which is still the larger gap.

A demo does not require an evaluation. The next step would be n=10–20
retrospective cases: manuscripts with known submission outcomes, checking
whether the ranking is sane and whether hard-constraint eliminations were
correct.

The cheapest version: take entries whose Rejection Fallback Chains were
hand-authored by a human with real experience, and check whether the
similarity/scoring machinery independently surfaces the same venues.

### 5.2 State how thin the evidence is

On 2026-07-27, 312 high-confidence scores rested on contentless justifications,
and 236 of 399 entries were AI-Researched with `signal_quality` mostly at 2/5.
This was documented, baselined, and guarded in CI. The tier system exists
because coverage was bought at the cost of depth, so the evidence behind each
tier is stated as part of the second claim; see
[SEED_DATA_QUALITY.md](../../SEED_DATA_QUALITY.md).

## 6. Not required for the demo

- Clearing the 312 baselined lint violations
- Filling the remaining conference entries' Top Topics
- Resolving the 8 human-judgment items in `EXISTING_ENTRY_CONFLICTS.md`
- Any community-contribution volume
- The full breadth-vs-depth roadmap in `PROJECT_COMPLETION.md`

## 7. Current state, measured

Measured 2026-07-27 on `main`.

| Dimension | State |
|---|---|
| Corpus | 399 entries (379 journals + 20 conferences) |
| Tier distribution | 11 Tier 1 · 152 Tier 2 · 236 AI-Researched · 0 Skeleton |
| Schema conformance | 399/399 pass `validate_structure.py` |
| Spine | 166,821 ISSN-keyed journals joining OpenAlex + DOAJ + JUFO + CAS + Norwegian Register + Retraction Watch |
| Automated tests | 46, covering parsing/scoring regressions and API call shapes |
| CI | schema validation + tests + content lint + frontend typecheck on every push/PR |
| Content lint | 312 known violations, baselined; CI blocks new ones |
| Governance | Adopted; `Disputed` marker implemented and surfaced in the demo |
| Data hygiene | 12 ceased journals flagged with named successors; 2 entries corrected off wrong OpenAlex sources. Evals showed the banners matter for the deterministic scorer, not the model — a strong model already knows these cessations |
| Skill evaluation | 4 cases, with-skill vs baseline. 18/18 vs 11/18. The discriminating cases are soft-metadata ones; bibliographic facts do not discriminate |
| Demo | Built, browser-verified up to the API boundary, never run with a real key |
| Repository | Private; `main` merged and current |
