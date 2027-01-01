<!-- schema: v1.3 -->
<!-- AI-researched entry — Journal Atlas v2 coverage pipeline. See docs/ATLAS_V2_DESIGN.md for methodology. -->
<!-- Written without import_openalex.py (no OpenAlex request in this pass); Identity and Metrics come from the local spine and Crossref, then filled by an AI deep research pass (maintainer-directed) on 2026-11-23. -->

# Games and Culture

> **Last verified**: 2026-11-23
> **Metrics refreshed**: 2027-01-01
> **Maintainer**: @Zaious
> **Venue type**: Journal
> **Evidence basis**: Sourced under the written rule (SEED_DATA_QUALITY.md): deeper per-journal research by an AI model, directed by the maintainer, 2026-11-23; overall signal_quality **2/5**. Claims cite source URLs or counts; blanks are recorded with reasons. Independent spot-check on 2026-11-23: 5 supported and 1 partial of 6 sampled pairs; the board and SciRev rows corrected afterwards, board figures read in a real browser. No first-hand human reports; not human-verified.

---

## Identity

| Field | Value |
|-------|-------|
| **Abbreviation** | Blank. No short title on the pages read; SAGE's DOI prefix for the journal is 10.1177/15554120 (for example https://doi.org/10.1177/15554120231158625) |
| **Venue type** | Journal |
| **Publisher** | SAGE Publications (Crossref publisher string, https://api.crossref.org/journals/1555-4120, retrieved 2026-11-23) |
| **ISSN (Print)** | 1555-4120 |
| **ISSN (Online)** | 1555-4139 (both ISSNs listed for one journal "Games and Culture" at https://api.crossref.org/journals/1555-4120, retrieved 2026-11-23) |
| **Founded** | 2006 as the earliest DOI year in Crossref (37 DOIs issued in 2006; https://api.crossref.org/journals/1555-4120, retrieved 2026-11-23); the pages read do not print a founding statement |
| **URL** | https://journals.sagepub.com/home/gac |
| **Author Guidelines** | https://journals.sagepub.com/author-instructions/GAC (read live in a real browser 2026-11-23; curl got HTTP 403 on 3 tries; the live page matched the Wayback copy of 2025-08-02 on word limit, anonymisation, preprints and AI authorship, https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC ) |
| **Society / Association** | None stated on the journal home page copy of 2026-10-16 (https://web.archive.org/web/20261016153334id_/https://journals.sagepub.com/home/gac ); it names COPE membership only |
| **Editorial Board Location** | Live board page, read in a real browser 2026-11-23 (https://journals.sagepub.com/editorial-board/GAC ): 84 listed entries, 83 distinct people (the Editor is also listed under Editorial Board); per-country recount in Reviewer Pool Characteristics. The Wayback copy of 2023-01-14 (https://web.archive.org/web/20230114id_/https://journals.sagepub.com/editorial-board/GAC) had 78 entries, with Douglas Brown, Falmouth University, UK as Book Review Editor and Tanya Krzywinska listed twice (as Editor and under Editorial Board); the 84 / 83 figures come from the real-browser pass and could not be recounted by curl on 2026-11-24 (HTTP 403) |
| **OpenAlex ID** | Blank. The spine row has no OpenAlex ID and no OpenAlex request was made in this pass |
| **Other lists** | JUFO (Finland) record 56456 gives level 3 for 2023-2026 and level 2 for 2012-2022; Norwegian register level 2 and Danish level 2 as copied in the same record (https://jufo-rest.csc.fi/v1.1/kanava/56456, retrieved 2026-11-23) |

---

## Metrics

> Source: local spine, an OpenAlex snapshot dated 2026-07-13 (`scripts/query_spine.py --issn 1555-4120`, run 2026-11-23). JCR impact factor and quartile are paywalled and deliberately not stated; the publisher pages print impact-factor figures and they are not recorded here by policy. The 2-year mean citedness below is an OpenAlex proxy, not a JCR figure.

| Metric | Value | Date |
|--------|-------|------|
| **Impact Factor** | Not stated (JCR is paywalled) | |
| **5-Year IF** | Not stated (JCR is paywalled) | |
| **h-index** | 105 (OpenAlex, all years) | 2027-01-01 |
| **CiteScore** | Not stated (Scopus, not read) | |
| **Acceptance Rate** | 4.5% ([source](https://journals.sagepub.com/description/GAC), read 2026-12-22) | 2026-12-22 |
| **Desk Rejection Rate** | Blank. No journal figure; SciRev gives no immediate-rejection time (n/a) | 2026-11-23 |
| **Quartile (by field)** | Not stated (SJR quartile not read) | |
| **2-yr Mean Citedness (OpenAlex IF proxy)** | 4.93 (OpenAlex; proxy, not JCR) | 2027-01-01 |
| **i10-index** | 620 | 2027-01-01|
| **Total Works** | 877 (OpenAlex, all years and work types); 860 DOIs in Crossref | 2027-01-01 |

### Review Cycle Time

| Stage | Typical Time | Notes |
|-------|-------------|-------|
| **Time to first decision** | 2 days, median, as printed by the publisher; this must include quick editorial decisions ([source](https://journals.sagepub.com/description/GAC), read 2026-12-22). Publisher target: "initial review within three months of receipt" (instructions copy 2025-08-02, https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC ). Self-reported SciRev, n = 3 reviews: mean first review round 4.2 months; the three entries show first rounds of 7.3, 21.7 and 26.0 weeks (https://scirev.org/journal/games-and-culture/ and https://scirev.org/reviews/games-and-culture/, retrieved 2026-11-23) | Publisher figure; SciRev is self-reported with n = 3 |
| **Time to first review** | Blank. No separate figure found | |
| **Time to acceptance (total)** | SciRev, n = 3: mean total handling time of accepted manuscripts 5.1 months; individual entries 15.1, 23.7 and 28.0 weeks, all three accepted (https://scirev.org/reviews/games-and-culture/, retrieved 2026-11-23) | n = 3, self-reported |
| **Time to publication (after acceptance)** | Blank. No source read | |

### Publication Frequency

| Aspect | Detail |
|--------|--------|
| **Schedule** | "published quarterly" per the journal home page copy of 2026-10-16 (https://web.archive.org/web/20261016153334id_/https://journals.sagepub.com/home/gac ); the home page lists online-first articles dated up to Oct 2026 |
| **Articles per year (approx.)** | Crossref journal-article records by issued year, 2021-11-23 to 2026-11-23: 2021 = 5, 2022 = 59, 2023 = 103, 2024 = 69, 2025 = 46, 2026 = 41 (323 records in all; https://api.crossref.org/works?filter=issn:1555-4120,from-pub-date:2021-11-23); all are typed journal-article, so book reviews and editorials are included |
| **Special issues?** | The instructions invite "special issues proposals" sent to the editor (instructions copy 2025-08-02); no list of current special issues was read |

---

## Policies

### Peer Review

| Aspect | Detail |
|--------|--------|
| **Type** | Double-anonymised: "double-anonymized reviewing policy" in which author and reviewer identities are concealed; the manuscript must be fully anonymised and identifying information goes on a separate Title Page (instructions copy 2025-08-02, https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC ) |
| **Transferable / Cascade?** | Blank. No source read |
| **Reviewer reports published?** | Blank. The instructions copy says nothing about publishing reports |
| **Typical R+R rounds** | SciRev, n = 3: "Average number of review rounds 2.0 rounds" and average 2.0 review reports per manuscript (https://scirev.org/journal/games-and-culture/, retrieved 2026-11-24); the instructions say two independent reviews are required for a Revise or Accept decision |
| **Reviewer recommendations** | Reviewers send comments to the author and recommendations to the Editor, who makes the final decision; authors cannot recommend reviewers (instructions copy 2025-08-02) |

### AI Policy

| Aspect | Detail |
|--------|--------|
| **Has journal-specific AI policy?** | No journal-specific text. The live instructions say chatbots such as ChatGPT should not be listed as authors and link to SAGE's publisher-wide AI policy (https://www.sagepub.com/journals/publication-ethics-policies/artificial-intelligence-policy), read in a real browser 2026-11-23 |
| **Explicit permission gate?** | No permission gate. SAGE sorts AI use into assistive (language, grammar or structure suggestions; no disclosure), generative (content that affects methods, analysis, results or conclusions; disclosure on submission) and prohibited. Disclosed use alone is not a ground for rejection; undisclosed inappropriate use lets the editor reject at any stage |
| **Leniency (1-5)** | 3 (author judgement from the SAGE page: assistive use is free, generative use needs disclosure, and listed prohibited uses include AI standing in for interview participants, AI theme analysis and fabricated references) |
| **Summary** | Publisher-wide SAGE rule applied here; disclosure goes in the methods or acknowledgements for generative uses such as literature compilation, translation, code, visualisation and reference compilation. Facts paraphrased, read in a real browser 2026-11-23 |
| **Source URL** | https://www.sagepub.com/journals/publication-ethics-policies/artificial-intelligence-policy |

### Preprint Policy

> Source: journal instructions, Wayback copy 2025-08-02 (https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC). Policies may have changed since.

| Stage | Allowed? | Notes |
|-------|----------|-------|
| Pre-submission | Yes | "Accepts preprints? Yes"; authors enter the preprint DOI in the submission form and are advised to tell the editorial office |
| Under review | No for updated versions | The live instructions say authors "should not post an updated version" of the manuscript on a preprint server while it is being peer reviewed (read in a real browser 2026-11-23; curl gets HTTP 403, so not re-read by curl on 2026-11-24); the original preprint posted before submission is allowed (see Pre-submission) |
| Post-acceptance (AAM) | Yes | SAGE's archiving guidelines (https://www.sagepub.com/author-archiving-and-re-use-msg, read in a real browser 2026-11-23) let authors share the original submission or accepted manuscript at any time after acceptance, on any website or repository or social channel; no embargo wording found on that page |
| Version of Record | Restricted | The same page says the final published PDF may not go on an unrestricted website or repository without SAGE's permission; it may be used for own teaching, individual sharing with colleagues, a thesis or an authored book |

### Open Access

| Aspect | Detail |
|--------|--------|
| **Model** | Hybrid: subscription journal ("Access: Subscription") with optional open access via SAGE Choice and agreements (instructions copy 2025-08-02) |
| **APC (if OA chosen)** | USD 3,910 ([source](https://www.sagepub.com/docs/default-source/rp-pages/info-for-authors/hybrid-oa-sage-choice/sage-choice-price-list-2026---external.xlsx), read 2026-12-22). No fee to submit or publish on the subscription route |
| **Gold OA offered?** | Optional (see Model) |
| **Read & Publish agreements** | SAGE open access agreements exist and eligibility is decided by the corresponding author's affiliation at acceptance (instructions copy); the participating-institution list was not read |

---

## Format

> Source for the rules below: the author instructions, Wayback copy 2025-08-02 (https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC), called "instructions copy".

| Aspect | Detail |
|--------|--------|
| **Article types accepted** | Articles, reviews and special-issue proposals from "academics, designers and developers, and researchers" in game studies; reviews and special issues are named in the same sentence (instructions copy). The Crossref feed also carries review articles (e.g. https://doi.org/10.1177/15554120231158625) |
| **Word limit** | 8000 words "including tables, figures, abstract and references", with a 10% leeway; double-spaced, 12-point Times New Roman; non-conforming papers "will be returned" (instructions copy) |
| **Word limit negotiability** | 10% leeway is stated; no other exception found |
| **Abstract limit** | Unstructured, at most 150 words; 4 to 5 keywords on the Article types paragraph and "a minimum of 4 keywords" under Keywords; a brief biographical statement for each author |
| **Reference limit** | No cap found; references count inside the 8000 words. APA style, every in-text citation matched to a reference |
| **Supplementary material** | Not addressed on the copy read |
| **Figure/Table limits** | No count limit found; figures and tables at the end of the manuscript, high-resolution files separate; colour figures print in colour at no charge |
| **Style / submission format** | Word preferred, no template needed; fully anonymised main file plus Title Page (names, affiliations, acknowledgments, declarations, ethics and consent statements, data availability statement); submission through https://mc.manuscriptcentral.com/games |

---

## Subject Density

> There is no OpenAlex scaffold for this entry. The table below counts keyword themes in Crossref title-plus-abstract text (search patterns in AI-Research Notes), not OpenAlex topics; one record can carry several themes.

### Top Topics (last 5 years)

| Topic | Article Count |
|-------|--------------|
| Players or player experience | 133 |
| Design, designers or mechanics | 95 |
| Politics, ideology, labour | 56 |
| History, archives, preservation, nostalgia | 56 |
| Gender, women, sexuality | 41 |
| Learning, education, gamification | 38 |
| Violence, toxicity, harassment, extremism | 29 |
| Esports and streaming | 21 |

### Orientation

> Counts below are word-boundary regex matches (case-insensitive) over title plus abstract of Crossref records dated 2021-11-23 to 2026-11-23: 323 journal-article records, 319 with an abstract (98.8%). Denominator for shares: 319. The search patterns are in AI-Research Notes. Retrieved 2026-11-23.

| Dimension | Assessment |
|-----------|------------|
| **Empirical vs. Theoretical** | Both appear: quantitative, survey or statistical wording 26 of 319 (8.2%); interview or qualitative wording 63 (19.7%); theoretical, conceptual or philosophical wording 63 (19.7%). The scope text names "socio-cultural, political, and economic dimensions of gaming" and "theoretical and empirical research" (home page copy 2026-10-16, https://web.archive.org/web/20261016153334id_/https://journals.sagepub.com/home/gac ) |
| **Quantitative vs. Qualitative** | Qualitative wording is more frequent than quantitative: interview or qualitative wording 63 (19.7%) against quantitative or survey wording 26 (8.2%) and experiment or user-study wording 9 (2.8%); mixed methods 3 (0.9%) |
| **Cross-disciplinary openness** | The instructions name Communication, Anthropology, Computer Science, English, Sociology, Media Studies, Cinema/Television Studies, Education, Art History and Visual Arts (instructions copy). SciRev lists the journal under Anthropology, Communication, Cultural studies and Humanities (https://scirev.org/journal/games-and-culture/) |

---

## Soft Metadata

### Epistemological & Political Leanings

> Evidence layers: Crossref records 2021-11-23 to 2026-11-23 (323 records, 319 with an abstract, regexes in AI-Research Notes); Crossref citation counts as of 2026-11-23; Wayback copies of the journal's pages. Retrieved 2026-11-23.

| Dimension | Assessment |
|-----------|------------|
| **Cross-cultural friendliness** | Author countries were not counted: Crossref records carry no country field and OpenAlex was not used. The scope text calls the journal "an international journal" (home page copy 2026-10-16, https://web.archive.org/web/20261016153334id_/https://journals.sagepub.com/home/gac ); board geography below |
| **Editorial-board geography** | Live board read in a real browser 2026-11-23 (https://journals.sagepub.com/editorial-board/GAC ): 83 distinct people; USA 48, UK 12, Denmark 4, Australia 3, China 3, Canada 2, Netherlands 2, Finland 1, Germany 1, Hong Kong 1, Italy 1, Malaysia 1, New Zealand 1, South Korea 1, one National Taiwan University entry with no country printed, one entry with no affiliation (sum 83). The older Wayback copy of 2023-01-14 had 78 entries with USA 46 and UK 11 |
| **Non-Western epistemology openness** | Indigenous, colonial or decolonial wording in 14 of 319 abstract-records (4.4%); no editorial statement on the topic was found on the pages read (https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC ) |
| **Diversity topic receptiveness** | Gender, women, feminist or queer wording 41 of 319 (12.9%) and 22 record titles; race or ethnicity wording 14 (4.4%); SAGE's diversity and inclusion pledge is linked from the instructions copy |
| **Dominant theoretical tradition** | No single school. Most-cited records of the window in Crossref (citation counts as of 2026-11-23): Gamification in Education: Why, Where, When, and How? A Systematic Review (182; https://doi.org/10.1177/15554120231158625), Gamification is not Working: Why? (62; https://doi.org/10.1177/15554120241228125), a study of psychological mechanisms of toxic behaviour (52; https://doi.org/10.1177/15554120221115397), Families Playing Animal Crossing Together (50; https://doi.org/10.1177/15554120211056125), The Proteus Effect: Overview, Reflection, and Recommendations (40; https://doi.org/10.1177/15554120231202175), Right-Wing Extremism in Mainstream Games: A Review of the Literature (40; https://doi.org/10.1177/15554120231167214). The journal states no political position on the pages read |

### Framing Requirements

- **Mandatory framing?** Scope rule: the journal "promotes innovative theoretical and empirical research about games and culture within interactive media" and invites "ground-breaking work in the field of game studies" (home page copy 2026-10-16, https://web.archive.org/web/20261016153334id_/https://journals.sagepub.com/home/gac ). The instructions say a manuscript outside scope "will not be reviewed" (instructions copy 2025-08-02, https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC).
- **What kind of engagement?** Interdisciplinary: the instructions list 10 named fields and invite "designers and developers" alongside academics (instructions copy); 133 of 319 abstract-records (41.7%) mention players or player experience.
- **Article type and length**: articles up to 8000 words including references, abstract of at most 150 words (see Format).
- **Special-issue framing seen**: special-issue proposals are invited; no current special-issue call was read (home page copy 2026-10-16).
- **Consequences of ignoring it**: papers not conforming to the formatting guidelines "will be returned"; out-of-scope papers are not reviewed (instructions copy). SciRev n = 3 has no rejection entry (https://scirev.org/reviews/games-and-culture/).

### Methodological Preferences

> Counts: regex matches over title plus abstract of Crossref records dated 2021-11-23 to 2026-11-23; 319 of 323 records have an abstract; shares use 319 as the denominator. Scoring convention of this research pass (its own, not an external standard): share 0 = 0; under 1% = 1; 1-5% = 2; over 5% = 3; 4-5 only with a cited editorial statement or a clearly dominant count. Scores measure how often a method appears in abstracts, not how a reviewer would judge it. The schema's rows fit a humanities-social-science games journal only partly; added rows say so. The search patterns are in AI-Research Notes.

| Method | Receptiveness (0-5) | Evidence |
|--------|---------------------|----------|
| Quantitative experimental | 3 | Quantitative, survey or statistical wording 26 of 319 (8.2%); experiment, intervention or user-study wording 9 (2.8%, which alone would score 2) |
| Qualitative interviews | 3 | Interview, focus-group, thematic, grounded-theory or "qualitative" wording 63 (19.7%) |
| Autoethnography | 1 | 2 of 319 (0.6%); no editorial statement |
| Theoretical / Conceptual | 3 | Theoretical, conceptual, philosophical or ontological wording 63 (19.7%); the home page copy names "theoretical and empirical research" |
| Mixed methods | 1 | 3 of 319 (0.9%) |
| Meta-analysis | 3 | Review, scoping or meta-analysis wording 18 (5.6%); 13 record titles contain one of the terms |
| Ethnography (added row) | 2 | Ethnography, participant observation or fieldwork wording 12 (3.8%) |
| Textual, discourse and content analysis (added row) | 3 | Close reading, textual, discourse, content or rhetorical analysis wording 31 (9.7%) |

### Voice & Style

| Aspect | Detail |
|--------|--------|
| **First-person voice acceptance (0-5)** | Not scored. 141 of 319 abstracts (44.2%) contain I, we, our or my (regex FP, case-sensitive); among the 20 most recent abstracts (dated 2026-07-02 to 2026-11-18), 4 do (Crossref, retrieved 2026-11-23). The instructions require anonymised files but say nothing on first person (instructions copy 2025-08-02) |
| **Expected density** | 8000 words including references and abstract, with a 10% leeway (instructions copy, https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC) |
| **Abstract and keywords** | Unstructured abstract of at most 150 words and 4 to 5 keywords (same instructions copy) |
| **Writing style notes** | APA reference style; Word file, no template; 8.5 x 11 inch paper with 1 inch margins, double-spaced 12-point Times New Roman (instructions copy) |
| **Authorship pattern** | Crossref author-list counts for the 320 records that have one (3 have none): 1 author 167, 2 authors 83, 3 authors 38, 4 or more 32 (retrieved 2026-11-23) |

### Reviewer Pool Characteristics

Reviewer behaviour itself is not observable from public pages; what follows is what public pages do show.

| Aspect | Detail | Evidence |
|--------|--------|----------|
| **Dominant tradition** | Live board, read in a real browser 2026-11-23: 84 entries = 1 Editor, 1 Associate Editor, 1 Book Review Editor and 81 Editorial Board entries (1+1+1+81 = 84), counts from the real-browser pass, not recounted by curl (HTTP 403); the Editor is repeated under Editorial Board, so 83 distinct people. In the 2023-01-14 copy the Book Review Editor is named (Douglas Brown, Falmouth University, UK). The page prints institutions but no discipline labels, so a discipline count is not possible | https://journals.sagepub.com/editorial-board/GAC |
| **Reviewer list size** | Blank. No public reviewer list was found on the pages read | https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC |
| **Review model** | Double-anonymised; two independent reviews required for Revise or Accept (instructions copy 2025-08-02) | https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC |
| **Reviewer competence variance** | Blank as a judgement. Self-reported SciRev, n = 3: quality of review reports 3.7 of 5, difficulty of reviewer comments 3.7 of 5, 2.0 reports per manuscript, overall rating 4.3 of 5 | https://scirev.org/journal/games-and-culture/ |
| **Quantitative mindset bias on qualitative work?** | Blank. No source on reviewer attitudes; qualitative wording appears in 63 of 319 abstract-records, so qualitative work is common here, which cannot show how reviewers treat it | Crossref counts, see Methodological Preferences |
| **Discourse community signals (editorial board)** | Live board, 83 distinct people by last printed country: USA 48, UK 12 (one Berkeley entry is printed as "UK"), Denmark 4, Australia 3, China 3, Canada 2, Netherlands 2, Finland 1, Germany 1, Hong Kong 1, Italy 1, Malaysia 1, New Zealand 1, South Korea 1, one National Taiwan University entry with no country printed, one entry with no affiliation printed (48+12+4+3+3+2+2+1+1+1+1+1+1+1+1+1 = 83) | https://journals.sagepub.com/editorial-board/GAC |

### Sensitive Topics

> Counts are regex matches (G-labels in AI-Research Notes) over title plus abstract of 319 Crossref records with an abstract, 2021-11-23 to 2026-11-23; lower bounds. "Receptiveness" gives frequency; High is used only where the journal states a position, runs a section or features the topic in a curated collection, which the pages read do not show for any row.

| Topic Category | Receptiveness | Evidence |
|----------------|---------------|----------|
| Gender, sexuality and harassment | Regularly published | 41 of 319 (12.9%); 22 record titles; window records include a toxic-behaviour study (52 citations, https://doi.org/10.1177/15554120221115397) and a study of gender and competence in gaming (31 citations, https://doi.org/10.1177/15554120221077730) |
| Race, ethnicity and colonialism | Present | 14 (4.4%) |
| Violence, toxicity and extremism | Regularly published | 29 (9.1%); 15 titles; https://doi.org/10.1177/15554120231167214 (review on right-wing extremism in games, 40 citations) |
| Politics, ideology and labour | Regularly published | 56 (17.6%) |
| Gambling, loot boxes and monetisation | Rare | 4 (1.3%) |
| Addiction, well-being and mental health | Present | 13 (4.1%) |
| Esports and streaming | Present | 21 (6.6%); 17 titles |

### Practical Concerns

| Concern | Detail |
|---------|--------|
| **IRB requirement strictness** | All papers reporting human participants, data or tissue must state that an ethics committee or IRB approved or waived the study, giving the committee's full name, institution and approval number; a consent-to-participate statement is also required, in the Statements and Declarations section of the Title Page (instructions copy 2025-08-02, https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC) |
| **Single-author acceptance** | Single-author records are 167 of 320 with an author list (52.2%; Crossref, retrieved 2026-11-23) |
| **Independent scholar friendliness** | The instructions ask for the affiliation "where the research was conducted"; no independent-scholar rule found (instructions copy 2025-08-02, https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC) |
| **Data transparency requirement** | A data availability statement is required on the Title Page; authors who cannot share data say why (instructions copy) |
| **OPSEC compatibility** | Double-anonymised: names, funders, committees and acknowledgments on the Title Page only; no author names in file names or headers; preprints accepted and the preprint DOI entered at submission (instructions copy 2025-08-02, https://web.archive.org/web/20250802191833id_/https://journals.sagepub.com/author-instructions/GAC) |
| **AI use** | Chatbots may not be listed as authors; the disclosure rules sit on the unread SAGE policy page (see AI Policy) |
| **Open access and cost** | No fees to submit or publish; optional open access for USD 3,910 (see Open Access) |
| **Funding and permissions** | A funding statement is required even if none, a declaration of conflicting interest is required, and permissions for reproduced material must be supplied (instructions copy 2025-08-02) |
| **Prior and parallel publication** | The manuscript must be original work; SAGE's prior-publication guidance is linked from the preprint paragraph (instructions copy) |

### AI-Research Notes (sources, blanks, and cross-language checks)

**signal_quality (0-5)**: overall 2. Per layer: Crossref counts (methods, topics by wording, authors) 3 (abstract coverage 98.8%; no country data); journal-specific policies and guidelines 3 (live pages read in a real browser 2026-11-23); editorial board 3 (live page read 2026-11-23); experiential layer 1 (SciRev n = 3).

**Sources cited across this entry:**
- Wayback copies of journals.sagepub.com pages fetched with `curl --compressed` and the `id_` route: home (2026-10-16), author instructions (2025-08-02), editorial board (2023-01-14); each URL given where used. Live requests to the same pages returned HTTP 403 (3 tries each, browser User-Agent and cookie jar, 2026-11-23).
- https://api.crossref.org/journals/1555-4120 ; Crossref works for the window (323 records, 319 with abstract); Crossref citation counts sorted for the window
- Local spine (OpenAlex snapshot 2026-07-13): works 850, h-index 81, 2-year mean citedness 2.01, JUFO 3, Norwegian register 2
- https://jufo-rest.csc.fi/v1.1/kanava/56456 ; https://scirev.org/journal/games-and-culture/ ; https://scirev.org/reviews/games-and-culture/

**Method notes:** Crossref abstracts were stripped of JATS markup and counted locally with the regexes below (Python re, IGNORECASE except FP). Share = hits / 319; hits count records, not occurrences. Broad patterns over-count: G19 matches "player" in any sense, G20 matches "design" and "designers", G10 matches the word "AI" in any case, G14 matches "labour" and "politic-" stems.

**Keyword regexes (exact):**
- G1 `\b(quantitative|statistical(ly)?|regression|ANOVA|surveys?|questionnaires?|structural equation|Likert)\b` ; G2 `\b(experiments?|experimental|quasi-experimental|randomi[sz]ed|control group|controlled trial|user study|user studies)\b`
- G3 `\b(interviews?|focus groups?|thematic analysis|grounded theory|qualitative|semi-structured)\b` ; G4 `\b(ethnograph\w*|netnograph\w*|participant observation|fieldwork)\b` ; G5 `\bautoethnograph\w*\b`
- G6 `\b(theoretical(ly)?|conceptual(ly)?|theori[sz](e|es|ed|ing)|philosoph\w*|ontolog\w*|phenomenolog\w*)\b` ; G7 `\bmixed[- ]methods?\b` ; G8 `\b(meta-analys[ei]s|systematic review|scoping review|literature review|systematic literature)\b`
- G9 `\b(close reading|close play|textual analysis|discourse analysis|content analysis|game analysis|critical analysis|rhetoric\w*|semiotic\w*)\b` ; G10 `\b(artificial intelligence|generative AI|ChatGPT|large language models?|LLMs?|AI|machine learning|reinforcement learning|neural|procedural content generation|deep learning)\b`
- G11 `\b(gender(ed)?|women|sexis\w*|feminis\w*|queer|LGBT\w*|transgender|non-?binary|sexuality|misogyn\w*)\b` ; G12 `\b(raci(al|alized|st|sm)|racio\w*|whiteness|antiracis\w*|ethnic(ity|ities)?|colonial\w*|decoloni\w*|indigenous)\b`
- G13 `\b(violen\w*|toxic\w*|harass\w*|extremis\w*|hate|abus\w*)\b` ; G14 `\b(politic\w*|ideolog\w*|fascis\w*|propaganda|censorship|labou?r|capitalis\w*)\b` ; G15 `\b(gambling|loot ?boxes?|monetization|monetisation|microtransactions?|gacha)\b`
- G16 `\b(esports?|e-sports?|streamers?|streaming|twitch)\b` ; G17 `\b(learning|education\w*|gamification|serious games?|pedagog\w*|students?|training)\b` ; G18 `\b(addict\w*|gaming disorder|well-?being|mental health|depress\w*|anxiety|loneliness)\b`
- G19 `\b(players?|player experience|playe?rs?hip)\b` ; G20 `\b(game design|designers?|mechanics|level design|design)\b` ; G21 `\bsimulat\w*\b` ; G22 `\b(histor(y|ies|ical)|archiv\w*|preservation|nostalgia|retro)\b`
- FP (case-sensitive) `\b(I|[Ww]e|[Oo]ur|[Mm]y)\b`

**Unreadable pages (never filled from memory):**
- Read in a real browser 2026-11-23 (curl got 403): https://journals.sagepub.com/author-instructions/GAC , https://journals.sagepub.com/editorial-board/GAC , https://journals.sagepub.com/aims-scope/GAC , https://www.sagepub.com/journals/publication-ethics-policies/artificial-intelligence-policy , https://www.sagepub.com/author-archiving-and-re-use-msg
- Still not read: https://www.sagepub.com/open-access-agreements-msg (institution list)
- The OpenAlex scaffold was not used (no OpenAlex request in this pass); OpenAlex ID, i10-index and OpenAlex topic counts are therefore not recorded.

**Fields deliberately left blank, and why:**
- Desk rejection rate, abbreviation, time to first review, transfer and cascade, reviewer reports published, reviewer list: no source on the pages read.
- Reviewer culture, competence variance, quantitative mindset bias: only SciRev n = 3 exists.
- Author countries: Crossref has no country field.
- Impact factor and quartile: paywalled, not stated by policy.

**Cross-language and forum checks performed:**
- SciRev (English): journal page and reviews page exist, 3 reviews (figures used above); both pages read live on 2026-11-23.
- Chinese search (2026-11-23) "Games and Culture journal submission review time experience Muchong OR Zhihu OR Fabiaoji" returned no Muchong (小木虫) or Zhihu (知乎) thread. It returned third-party listing pages (editage.cn, eshukan.com, apps.lib.whu.edu.cn); the search summary mentions two anecdotal author comments on eshukan.com, which was not fetched, so they are secondary and unverified and are not used.
- Reddit: no Reddit-specific search was run for this journal in this pass; the one English-and-Chinese combined search for the Game Studies entry returned no Reddit thread, and that says nothing about this journal.
- LetPub and fabiaoji: not checked.

---

## Strategic Notes

> Each statement below follows from a fact recorded above and names it. Where the evidence does not support a statement, the field says so.

### Hard Blockers

- **Length**: 8000 words including tables, figures, abstract and references, with a 10% leeway; abstract at most 150 words; non-conforming papers "will be returned" (Format).
- **Anonymisation**: manuscripts must be fully anonymised with identifying information on a separate Title Page (Peer Review).
- **Ethics statement**: human-participant work needs a named committee, institution and approval number, or a stated waiver (Practical Concerns).
- **Scope**: out-of-scope papers are not reviewed (Framing Requirements).

### Soft Tax

- **Time**: a three-month initial-review target against SciRev's 4.2-month first-round mean with n = 3 (Review Cycle Time); the two are not reconciled.
- **Cost**: no submission or publication fee; optional open access costs USD 3,910 (Open Access).
- **Reference budget**: references count inside the 8000 words, which cuts the room for a long literature section (Format).

### Best Suited For

- Qualitative, theoretical and textual or discourse-based studies of games and play culture: G3 and G6 each reach 19.7% of abstract-records and G9 9.7% (Methodological Preferences).
- Work on players, game design, gender, politics and harassment, the largest wording themes in the window (Top Topics, Sensitive Topics).
- Authors from outside game studies departments, since the instructions name ten fields (Framing Requirements).

### Not Recommended For

- Papers needing more than about 8800 words including references: the limit counts references (Format).
- Technical game-AI or engineering papers: AI or machine-learning wording is 6 of 319 abstract-records (1.9%, G10), so the evidence base here is thin (Orientation).
- Authors who need a fixed decision time: only a median of 2 days to first decision is published, and none for reviewed papers (Review Cycle Time).

### Rejection Fallback Chain

> No source states where rejected authors usually go. The rows below are topical neighbours that exist in this corpus or in this directory, listed because they share subject area; they are not claims about acceptance odds.

| Rank | Journal | Why this fallback works |
|------|---------|------------------------|
| 1 | [Game Studies](game-studies.md) | Humanities and social-science games journal; see that entry (it recorded closed submissions in late 2025) |
| 2 | [Eludamos](eludamos.md) | Open-access critical games journal that publishes two issues a year (see that entry) |
| 3 | [Entertainment Computing](../hci/entertainment-computing.md) | HCI-leaning neighbour already in the corpus; no fit evidence collected here |

---

## Changelog

| Date | Change | By |
|------|--------|----|
| 2026-11-23 | Initial entry (written from the local spine and Crossref; no import_openalex scaffold) | import_openalex.py |
| 2026-11-23 | AI deep research pass; no first-hand human reports | AI-assisted (maintainer-directed) |
| 2026-11-24 | Pages unreadable by curl re-read in a real browser (author instructions, editorial board, SAGE AI and archiving policies) | @Zaious |
| 2026-11-24 | Corrections after independent verification (third SciRev review and review-round average added; Book Review Editor and board-count provenance; under-review preprint wording) | @Zaious |
| 2026-11-23 | Promoted to Tier 1 under the written rule: tier1_gate passes; independent spot-check 5 supported and 1 partial of 6 sampled pairs; the board and SciRev rows corrected afterwards, board figures read in a real browser; banner removed; no first-hand human reports | AI-assisted (maintainer-authorised, not human-verified) |
| 2026-12-15 | Refreshed metrics from OpenAlex (h_index, two_yr_citedness, i10_index, works_count) | @bot |
| 2026-12-22 | Data audit: internal codes of the search patterns removed. | @Zaious (AI-assisted) |
| 2026-12-22 | Open access price from the publisher's page or price list; open access model put first in its row; the old price replaced where the entry repeats it; acceptance rate and median time to first decision added; "amount not read" replaced by the price in the summary lines. | @Zaious (AI-assisted) |
| 2027-01-01 | Refreshed metrics from OpenAlex (h_index, two_yr_citedness, i10_index, works_count) | @bot |
