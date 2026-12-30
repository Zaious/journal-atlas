<!-- schema: v1.3 -->

# {Journal / Conference Full Name}

> **Last verified**: YYYY-MM-DD
> **Maintainer**: @github-handle
> **Venue type**: Journal / Conference / Proceedings-Journal

> **Last verified** is the date on which the venue's own pages (scope, policies,
> author guidelines) were last read. Change it only after reading them.
> `update_metrics.py` adds one more line under it, `> **Metrics refreshed**:
> YYYY-MM-DD`, when it updates the OpenAlex figures; do not write that by hand.
> If the venue takes no submissions, put a banner here:
> `> **Publication status:** Appears to have ceased publication — ...` (without
> "Appears to have" when the venue itself says so),
> `> **Publication status:** Not open to submissions — ...`,
> `> **Publication status:** Paused until YYYY-MM-DD — ...` or, when nobody
> could confirm either way, `> **Publication status:** Dormant or uncertain — ...`.

---

## Identity

| Field | Value |
|-------|-------|
| **Abbreviation** | |
| **Venue type** | Journal / Conference / Proceedings-Journal *(required since v1.3)* |
| **Publisher** | |
| **ISSN (Print)** | *(journals; conferences use Series ID)* |
| **ISSN (Online)** | |
| **Series ID** | *(conferences: ISSN of proceedings series, or ACM/IEEE catalog ID)* |
| **Founded** | |
| **URL** | |
| **Author / Submission Guidelines** | |
| **Society / Association** | *(if any)* |
| **Editorial Board Location** | *(country, institution)* |
| **Submission Languages** | *(optional; languages full manuscripts are accepted in, e.g. "Chinese (Traditional), English ([source](URL), read YYYY-MM-DD)")* |
| **English Share of Research Articles** | *(optional; e.g. "20 of 47 (43%), 2021–2025, counted from the journal's own contents pages ([source](URL), read YYYY-MM-DD)")* |
| **Regional Indexes** | *(optional; national or regional lists that include the venue, e.g. TSSCI, THCI, with source)* |
| **Stated Regional Focus** | *(optional; only when the venue itself states one, with source)* |

> **Submission Languages** lists the languages in which the venue accepts
> **full manuscripts**, as comma-separated English names. A journal that takes
> Chinese manuscripts and asks for an English abstract accepts Chinese, not
> English. Put any remark inside the source parenthesis. Leave the row out, or
> write `*(pending)*`, when nobody has checked. Do not write a class such as
> "non-English": `fit_score.language_class()` derives it from this row.
> **English Share of Research Articles** tells a reader how often a venue that
> takes several languages publishes in English. Count research articles from
> the journal's own contents pages, and take each one's language from its full
> text; give the count, the years and the source. Do not use OpenAlex's
> `language` field: tested on 10 journals (2026-12-21), 23 of the 25 works it
> labelled English were Chinese, and four of the journals were absent. The row
> is information only and is never scored.
> The lists named under Regional Indexes are explained in the
> [glossary](references/glossary.md#national-and-regional-lists).

---

## Metrics

> Source: OpenAlex / Scimago / JCR. Include retrieval date.

| Metric | Value | Date |
|--------|-------|------|
| **Impact Factor** | | |
| **5-Year IF** | | |
| **h-index** | | |
| **CiteScore** | | |
| **Acceptance Rate** | *(if known)* | |
| **Desk Rejection Rate** | *(if known, %)* | |
| **Quartile (by field)** | e.g. Q1 History & Philosophy of Science | |

### Review Cycle Time

| Stage | Typical Time | Notes |
|-------|-------------|-------|
| **Time to first decision** | *(days/weeks, editorial screen)* | |
| **Time to first review** | *(weeks/months, peer review returned)* | |
| **Time to acceptance (total)** | *(months)* | |
| **Time to publication (after acceptance)** | *(weeks/months)* | |

### Publication Frequency

| Aspect | Detail |
|--------|--------|
| **Schedule** | Continuous (rolling) / Weekly / Monthly / Bimonthly / Quarterly / Triannual / Semiannual / Annual / Irregular / Special issues only |
| **Articles per year (approx.)** | |
| **Special issues?** | Yes / No / Occasionally |

---

## Policies

### Peer Review

| Aspect | Detail |
|--------|--------|
| **Type** | Single-blind / Double-blind / Triple-blind / Open / Transparent / Post-publication / Editor-only / Hybrid (author choice) |
| **Transferable / Cascade?** | Yes / No — *(can review be transferred to sister journals upon rejection?)* |
| **Reviewer reports published?** | Yes / No — *(does the journal publish review reports alongside the article?)* |
| **Typical R+R rounds** | 0 / 1 / 2 / 3+ |
| **Reviewer recommendations** | Required / Optional / Not accepted — *(can authors suggest or oppose reviewers?)* |

### AI Policy

| Aspect | Detail |
|--------|--------|
| **Has journal-specific AI policy?** | Yes / No (follows publisher default) |
| **Explicit permission gate?** | Yes / No / Conditional |
| **Leniency (1-5)** | 1 = ban, 5 = fully open |
| **Summary** | *(one-paragraph plain-language summary. Keep the journal's own rules and the publisher's apart. If the journal page says nothing, write "journal page silent; publisher policy only" and name the page and the date you checked. If the two disagree, give both with their URLs and dates and write "conflict, unresolved"; do not pick one.)* |
| **Source URL** | |

### Preprint Policy

| Stage | Allowed? | Notes |
|-------|----------|-------|
| Pre-submission | | |
| Under review | | |
| Post-acceptance (AAM) | | Embargo: __ months |
| Version of Record | | |

### Open Access

| Aspect | Detail |
|--------|--------|
| **Model** | Subscription / Hybrid / Full OA |
| **APC (if OA chosen)** | $ |
| **Read & Publish agreements** | *(if any)* |

---

## Format

| Aspect | Detail |
|--------|--------|
| **Article types accepted** | e.g. Research, Theoretical, Methodological, Commentary, Review |
| **Word limit** | *(per article type if different; keep the unit: a limit in Chinese characters is "20,000 characters (字)", never "words")* |
| **Word limit negotiability** | Hard limit / Soft (extensions possible) / Flexible (case-by-case) |
| **Abstract limit** | words |
| **Reference limit** | *(if any)* |
| **Supplementary material** | Accepted / Not accepted |
| **Figure/Table limits** | *(if any)* |

---

## Subject Density

> Based on OpenAlex topic analysis. Use OpenAlex's topic names exactly: `fit_score.py` compares the user's topics with them. Include retrieval date. If the articles were counted another way, write `n/a (name only)` in the count column and "15 of 47" (articles with the topic, of articles read) in a third column.

### Top Topics (last 5 years)

| Topic | Article Count (2020-2025) |
|-------|--------------------------|
| | |
| | |
| | |
| | |
| | |

### Orientation

| Dimension | Assessment |
|-----------|------------|
| **Empirical vs. Theoretical** | e.g. "70/30 empirical-leaning" |
| **Quantitative vs. Qualitative** | e.g. "Primarily qualitative" |
| **Cross-disciplinary openness** | Low / Medium / High |

---

## Soft Metadata

> **This is the core value of this project.** Every claim here needs a source: a
> count, a link with the date read, or the contributor's own experience with its
> year, `(personal experience YYYY, contributed by @handle)`. If there is no
> source, leave the field `*(pending)*` or write why it is blank.

### Epistemological & Political Leanings

| Dimension | Assessment |
|-----------|------------|
| **Cross-cultural friendliness** | Low / Medium / High |
| **Non-Western epistemology openness** | Low / Medium / High |
| **Diversity topic receptiveness** | Low / Medium / High |
| **Dominant theoretical tradition** | e.g. "Phenomenology, 4E cognition" |

### Framing Requirements

Does this journal enforce or strongly prefer a specific framing?

- **Mandatory framing?** Yes / No
- **If yes, what kind?** *(e.g. cultural framing, critical/decolonial, cognitive)*
- **Consequences of ignoring it**: *(desk reject? reviewer pushback?)*

### Methodological Preferences

| Method | Receptiveness (0-5) | Evidence |
|--------|---------------------|----------|
| Quantitative experimental | | |
| Qualitative interviews | | |
| Autoethnography | | |
| Theoretical / Conceptual | | |
| Mixed methods | | |
| Meta-analysis | | |

### Voice & Style

| Aspect | Detail |
|--------|--------|
| **First-person voice acceptance (0-5)** | |
| **Expected density** | e.g. "Occasional, grounding sections only" |
| **Writing style notes** | *(formal academic? accessible? jargon-heavy?)* |

### Reviewer Pool Characteristics

What intellectual tradition do reviewers typically come from?

*(e.g. "Heavily phenomenological; expect Husserl/Merleau-Ponty literacy.
Cognitive science reviewers less common but present.")*

| Aspect | Detail | Evidence |
|--------|--------|----------|
| **Dominant tradition** | *(e.g. phenomenology, cognitive psychology, critical theory)* | |
| **Reviewer competence variance** | Low / Medium / High — *(do reviewers self-acknowledge expertise gaps?)* | |
| **Quantitative mindset bias on qualitative work?** | Yes / No / Mixed | e.g. *"Reviewers requested 'representative sample' on purposive sampling — Birmingham 2020 pattern"* |
| **Discourse community signals (editorial board)** | *(narrative)* | URL to editorial board page |

### Sensitive Topics

| Topic Category | Receptiveness | Evidence |
|----------------|---------------|----------|
| BDSM / Kink | Untested / Low / Medium / High | e.g. "3 articles 2015-2025" |
| Drug use | | |
| Sex work | | |
| Suicide / Self-harm | | |
| Political extremism | | |
| Other: _______ | | |

### Practical Concerns

| Concern | Detail |
|---------|--------|
| **IRB requirement strictness** | Hard gate / Soft expectation / Flexible |
| **Single-author acceptance** | Common / Uncommon / Rare |
| **Independent scholar friendliness** | Low / Medium / High |
| **Data transparency requirement** | Full / Partial / Flexible |
| **OPSEC compatibility** | *(does it require exposing raw data?)* |

### Editorial Statements

> *Optional — leave the section out when there is nothing.* What the editors
> have said in public: editorials, interviews, the journal's own guidelines,
> special-issue calls. It records what was **said**, never what the journal
> is inferred to **do**; restate, do not quote at length. A statement belongs
> to the person who made it: give their name, role and date, and when the
> editor changes, set the status of that editor's rows to "Superseded".

**signal_quality (0-4)**: N/4 — 0 no public statement; 1 scope page only;
2 one dated statement; 3 several, or one long interview; 4 the editor's
statements plus other corroboration. This score is its own; it does not
raise the experiential score.

| Date | Who (role) | Type | What it says (restated) | Source (URL, read date) | Status |
|------|-----------|------|-------------------------|-------------------------|--------|
| | | Editorial / Interview / Guidelines / Special issue CFP (deadline YYYY-MM-DD) | | | Current / Older (5+ years) / Superseded (editor changed) / Expired (CFP deadline passed) |

### First-hand reports

> *Optional — leave the section out when there is nothing.* One line per
> person who submitted to or reviewed for this venue and reported it,
> with the year. One reporter is one line: several submissions go in
> `submissions: N`. `via` is `contributor` when the reporter writes it
> here, or `public log <URL>` when it is quoted from a submission log the
> author keeps in public; then `reporter` is `an author's public submission
> log`, never the name, with no manuscript number and no paper still
> under review. `outcome` is `reviewed` for a reviewer; a reporter who
> gives no name is `anonymous` with the date. More detail goes in further `| key: value`
> fields on the same line.

- year: 2026 | role: author | outcome: desk rejection | reporter: @handle | via: contributor | public: yes

---

## Conference Specifics

> **Required for conferences (Venue type: Conference or Proceedings-Journal).**
> Skip this entire H2 section for traditional Journal venues.

### Submission Cycle

| Aspect | Detail |
|--------|--------|
| **Submission deadline pattern** | e.g., "Annual September abstracts + October full papers" / "Biannual May + November" |
| **Where accepted papers appear** | For papers of the main round, not posters or workshops. One or more of `Journal: <name>` (every accepted paper of that route is an article of a journal), `Proceedings: <publisher or series>`, `Abstracts: <where>` (only abstracts are published), `Selected papers: <journal or volume>` (some papers are invited afterwards and reviewed again), separated by `; `, or alone `Not published` or `Not stated` (you read the page and it does not say). Then the source and the date read. E.g. `Proceedings: Springer LNCS; Selected papers: Journal X, special issue ([source](URL), read YYYY-MM-DD)`. `*(pending)*` when nobody has looked |
| **Acceptance rate (recent year)** | % (cite year) |
| **Notification timeline** | Weeks from submission to first decision |
| **Camera-ready deadline** | Weeks after notification |
| **Rebuttal allowed?** | Yes / No (and word/page limit if yes) |

### Program Committee

| Aspect | Detail |
|--------|--------|
| **PC Structure** | Single-tier PC / SAC + AC + PC / 3-tier hierarchical / etc. |
| **Track / Subcommittee structure** | e.g., "CHI: 11 subcommittees by topic" |
| **Reviewer count per paper** | Typical N (e.g., 3-4) |
| **Meta-review process** | Brief description |

### Submission Format

| Aspect | Detail |
|--------|--------|
| **Page limit (submission)** | e.g., "10 pages + unlimited references" |
| **Page limit (camera-ready)** | If different from submission |
| **Format requirements** | LaTeX template / ACM Class / IEEE / etc. |
| **Supplementary material** | Allowed / Not allowed; size limit |
| **Code / data sharing requirement** | Required / Encouraged / Optional |
| **Anonymous submission** | Yes / No / Optional |

### Review Format

| Aspect | Detail |
|--------|--------|
| **Anonymization** | Single-blind / Double-blind / Open |
| **Author response (rebuttal)** | Allowed / Not allowed; format / word limit |
| **Discussion phase** | Reviewer-only discussion before decision? |
| **Re-submission policy** | New submission required / Revise-and-resubmit cycle? |
| **Multiple rounds** | Single decision / Two-round (e.g., R&R cycles) |

### Conference Calendar (recent + upcoming)

| Year | Submission deadline | Notification | Conference dates | Location |
|------|---------------------|--------------|------------------|----------|
| 2025 | | | | |
| 2026 | | | | |

---

## Strategic Notes

### Hard Blockers

*(List any absolute deal-breakers for certain paper types)*

*(When the journal itself says that it does not take a whole subject, whatever the paper does with it, add this line. The ranking reads it and puts the journal after the others on that subject. Give the journal's own words and, after "also", other names for the same thing. An exclusion with a condition ("case studies without theory") stays an ordinary line.)*

*(`- **Subjects not taken:** English as a foreign language (also EFL); translation ([source](URL), read YYYY-MM-DD)`)*

### Soft Tax

*(Estimated adaptation effort — e.g. "~2 sessions to add cultural framing")*

### Best Suited For

*(What kind of paper thrives here?)*

### Not Recommended For

*(What kind of paper should avoid this journal?)*

### Rejection Fallback Chain

If your paper is rejected here, these journals are reasonable next-step targets. List in priority order with a short reason for each fallback link.

| Rank | Journal | Why this fallback works |
|------|---------|------------------------|
| 1 | *(link to its .md file or full name)* | *(e.g. "similar scope but more flexible word limit", "lower acceptance bar", "accepts the same methodology")* |
| 2 | | |
| 3 | | |

**Reverse direction** *(optional)*: If your paper was rejected from a more selective journal, this one may be a better fit because: *(brief reason)*

> 💡 **Why this matters**: Most journal recommender tools stop at "best match." Real submission workflows are tiered — top pick + 2-3 fallbacks. Filling this section is a high-leverage contribution because the AI skill uses these links to build rejection-recovery strategies.

---

## Changelog

| Date | Change | By |
|------|--------|----|
| YYYY-MM-DD | Initial entry | @handle |
