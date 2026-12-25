# Contributing to Journal Atlas

Thank you for helping build a knowledge base that saves researchers from blind submissions and wasted months.

## What We Need Most

**Soft Metadata.** The unwritten rules. The stuff you only know if you've published there or reviewed there.

Examples of high-value contributions:
- "This journal desk-rejects anything without a cultural framing"
- "Reviewers here are mostly phenomenologists — expect Husserl references"
- "They say they accept autoethnography but the last 5 years show only 2 articles"
- "AI policy says 'follow publisher guidelines' but the editor told me they want explicit disclosure emails"

### Frameworks That Help You Write Soft Metadata

You don't need to invent assessments from scratch. Several existing frameworks can help you describe a journal's culture systematically:

- **Reviewer culture** — Herber et al. (2020), *"What feedback do reviewers give when reviewing qualitative manuscripts?"* ([BMC Medical Research Methodology](https://doi.org/10.1186/s12874-020-01005-y)) analysed open reviewer comments on 107 qualitative manuscripts submitted to nine BMC journals and reported the 30 most frequent themes. If you've reviewed for or been reviewed by a journal, these themes can structure what you observed.
- **Discourse community framing** — Pat Thomson's [Patter blog](https://patthomson.net/2023/12/04/publishing-in-top-ranked-journals/) frames journal choice as "choosing a community of researchers, writers and readers." Useful for filling in *Editorial Board Discourse Community Signals*.
- **Editor decision-making** — Achilleas Kostoulas's [How to avoid desk rejections](https://achilleaskostoulas.com/2014/02/13/how-to-avoid-desk-rejections/) gives editor-side perspective on what triggers desk rejection. Useful for filling in *Hard Blockers* and *Desk Rejection Rate*.
- **Submission ladder** — Terence Tao's [Submit to an appropriate journal](https://terrytao.wordpress.com/advice-on-writing-papers/submit-to-an-appropriate-journal/) frames journal choice as a tiered strategy. Useful for filling in *Best Suited For* / *Not Recommended For*.

Cite these in your `Evidence` columns when relevant. They give your contribution academic grounding.

## How to Contribute

### Without GitHub

Use the [form on the website](https://journal-atlas.chroniclecore.com/contribute/). It takes a submission or review experience, a correction, or a venue that is missing, and needs no account. What you send goes to a review queue; nothing is published automatically.

The rest of this page is for contributions through GitHub.

### Adding a New Journal

1. Copy [`skills/journal-atlas/TEMPLATE.md`](skills/journal-atlas/TEMPLATE.md) to `skills/journal-atlas/references/journals/<field>/<journal-name>.md`
2. Fill in what you know. **Partial entries are welcome** — leave unknown fields blank rather than guessing
3. Open a PR

**Naming convention:**
- Lowercase kebab-case: `theory-and-psychology.md`
- Use full name, not abbreviation: `phenomenology-and-the-cognitive-sciences.md` not `pcs.md`
- Drop leading articles: `journal-of-personality.md` not `the-journal-of-personality.md`
- Ampersand → "and": `culture-and-psychology.md`

**Field directories:** the folders under `skills/journal-atlas/references/journals/` (20 as of 2026-12, plus `conferences/`). README's coverage table lists them with their sizes.

If none fits, open an issue to discuss adding a new field directory.

### Updating an Existing Journal

1. Edit the relevant `.md` file
2. Add a row to the **Changelog** at the bottom
3. Update `Last verified` date in the header if you re-checked official sources
4. Open a PR

### Reporting Outdated Information

If you notice something wrong but don't have time to fix it, [open an issue](../../issues/new?template=update-journal.md).

## Quality Standards

### Required for All Contributions

- [ ] `Last verified` date is present and accurate
- [ ] Changelog has an entry for your change
- [ ] Factual claims cite a source (URL, official document, or "personal communication YYYY-MM")
- [ ] Each Soft Metadata assessment says what it rests on: a source with counts, or your own experience as a first-hand report. Without either, leave the field `(pending)`

### Sources We Trust

| Source Type | Trust Level | Example |
|-------------|-------------|---------|
| Journal's official author guidelines page | High | "Word limit: 8,000" |
| Publisher policy page (Sage, Springer, etc.) | High | "Sage AI policy tier 2" |
| OpenAlex / Scimago data | High (for metrics) | "h-index: 90" |
| Published articles in the journal | Medium-High | "3 BDSM articles 2015-2025" |
| Personal publishing experience | Medium | "Reviewer asked for cultural framing" |
| Second-hand reports | Low — mark as (unverified) | "A colleague said..." |

### What We Don't Accept

- Guesses presented as facts
- Metrics without retrieval dates
- Soft Metadata without any evidence (even "personal experience" counts as evidence — just label it)
- AI-drafted entries that break the one rule (a fact without a source, or a blank without a recorded reason). AI-drafted entries that follow it are accepted and carry their tier label

## Review Process

1. **Automated check**: on every pull request CI runs `skills/journal-atlas/scripts/validate_structure.py` to ensure template compliance, `skills/journal-atlas/scripts/lint_content.py` for content rules, and `skills/journal-atlas/scripts/check_docs.py` for links, counts and the Traditional Chinese versions of the documents. The content rules catch the most common slips:
   - An experiential `signal_quality` of 3 or more needs the counts behind it written next to it, as `<Source> n=<count>` (for example `SciRev n=7`). The bands follow the table in [`docs/ATLAS_V2_DESIGN.md`](docs/ATLAS_V2_DESIGN.md#confidence-labeling-replaces-the-tier-gate): 5 needs first-hand reports (SciRev or APA Journal Survey n≥5, or submission reports); 3–4 needs that, or two named sources with n≥2 each. Your own submission experience counts: add it under `### First-hand reports`. If a score is right for a reason the check cannot see, add `<!-- lint-exception: experiential-score: <reason> -->` and explain it in the PR.
   - A cell that says it has no value ("pending", "blank", "not a … figure") must not contain a number the scorer would read as the value. Put the figure in the notes column instead.
   - `### First-hand reports` takes one line per reporter: `- year: 2026 | role: author | outcome: desk rejection | reporter: @handle | via: contributor | public: yes`. Someone who submitted several times is still one line, with `| submissions: 3`; the experiential score counts reporters, not submissions. A public submission log that an author keeps about their own papers counts as first-hand. Do not name the author, because a paper beside a name can be identified while its review is still anonymous: write `reporter: an author's public submission log` and `via: public log <URL of the log>`, leave out manuscript numbers and paper titles, leave out any paper that has no decision yet, and add `| verified: no` when there is no editor's letter to check it against. Write a report only if it can inform the choice of venue (a decision and its reason, timing, reviewers, rounds, tone, APC handling); a bare publication announcement or a paper the author withdrew is left out, and CI flags it.
   - `### Editorial Statements` (optional) records what the editors said in public: editorials, interviews, guidelines and special-issue calls, each with date, who, a restatement and its source. It has its own score, written `N/4` (0 no public statement; 1 scope page only; 2 one dated statement; 3 several, or one long interview; 4 the editor's statements plus other corroboration). A statement is a declaration, not evidence of what the journal does, so it never raises the experiential score. Mark statements older than five years `Older`, a former editor's `Superseded`, and a call whose deadline has passed `Expired`.
   - `**Submission Languages**` in the Identity table (optional) lists the languages in which the venue accepts **full manuscripts**, as comma-separated English names with a source: `Chinese (Traditional), English ([source](URL), read YYYY-MM-DD)`. An English abstract requirement does not make English an accepted language. Leave the row out when you have not checked. Every label and filter is derived from this row, so do not write "English only" or similar anywhere else. Three more optional rows: `**English Share of Research Articles**` (counted from the journal's own contents pages and full texts, not from OpenAlex; see [TEMPLATE.md](skills/journal-atlas/TEMPLATE.md)), `**Regional Indexes**` ([TSSCI, THCI and equivalents](skills/journal-atlas/references/glossary.md#national-and-regional-lists)) and `**Stated Regional Focus**`, only when the venue itself states one. For a venue whose title is not in Latin script, name the file after its official English title.
   - In `### AI Policy`, keep the journal's own rules apart from the publisher's. Where the journal page is silent, say so and name the page you checked; where the two disagree, list both with sources and write "conflict, unresolved".
2. **Maintainer review**: A field maintainer checks factual accuracy
3. **Merge**: Once approved, your contribution is live

**What the checks can and cannot catch.** They catch what an entry or a call shows by itself: a missing section, a date that does not exist, an open call that was over when its page was read, a status or a unit no reader understands, a deadline that none of the call's sources gives. For a changed entry, CI also lists in the run's summary what the tools now return in place of what they returned before (whether a paper can be recommended there, status, fees, AI rule, length limit, deadlines), and fails if such a result changed and the Changelog has no new row. No check opens the source page. A wrong value that is well-formed and consistent passes, such as a deadline one month late or a fee that the publisher has changed since the read date; so does a link that works but does not say what the entry claims. Only reading the page again shows these, so please do that for every value you change, and for every row of that table when you review.

We aim to review PRs within 7 days. If yours is stale, ping in the PR comments.

## Maintainer Roles

| Role | Responsibility |
|------|---------------|
| **Field Maintainer** | Reviews PRs for journals in their field. Must have published in or reviewed for journals in that field. |
| **Core Maintainer** | Reviews cross-cutting changes (template, scripts, infrastructure). |

Interested in becoming a Field Maintainer? Open an issue or reach out.

## Code of Conduct

This is an academic knowledge base. We expect:
- Factual accuracy over opinion
- Respectful disagreement (if you think a Soft Metadata assessment is wrong, provide counter-evidence)
- No promotional content for or against any journal
- Sensitivity when discussing editorial biases — describe, don't judge

## License

Journal Atlas uses a **dual libre/open-license** model:

- **Content** (your journal entries, documentation contributions) — **CC BY-SA 4.0**. Attribution required; derivatives must share alike (same license). Use for any purpose, including commercial, is permitted under copyleft terms.
- **Code** (`skills/journal-atlas/scripts/` and `demo/`) — **MIT License**.

By submitting a contribution, you agree to license it under these terms. You retain copyright to your contribution; the license grants Journal Atlas and downstream users the rights described above.

**Attribution is preserved across all use cases.** Your contribution will be credited in the journal file's `Maintainer` field, in git history, and (for substantive contributions) in [AUTHORS.md](AUTHORS.md).

**ShareAlike (copyleft) protects the commons.** Anyone who builds on your contribution must release the derivative under CC BY-SA 4.0 as well, preventing proprietary absorption. See [LICENSE](LICENSE) for full terms.
