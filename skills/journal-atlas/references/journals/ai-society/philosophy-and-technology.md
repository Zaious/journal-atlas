<!-- schema: v1.3 -->
<!-- AI-researched entry — Journal Atlas v2 coverage pipeline. See docs/ATLAS_V2_DESIGN.md for methodology. -->
<!-- Scaffold hand-built on the section structure of a finished entry, from the OpenAlex-derived spine snapshot (2026-07-13) and Crossref, because the live OpenAlex daily budget was exhausted on 2026-11-23; policy and count evidence added by hand on 2026-11-23. -->

# Philosophy & Technology

> **Last verified**: 2026-12-16
> **Maintainer**: @Zaious
> **Venue type**: Journal
> **Evidence basis**: Sourced under the written rule (SEED_DATA_QUALITY.md): deeper per-journal research by an AI model, directed by the maintainer, 2026-11-23; overall signal_quality **3/5**. Claims cite source URLs or counts; blanks are recorded with reasons. Independent spot-check on 2026-11-23: 11 of 11 sampled pairs supported over two independent rounds. First-hand reports: see First-hand reports section; not human-verified.

---

## Identity

| Field | Value |
|-------|-------|
| **Abbreviation** | "Philos. Technol." is the form used by Crossref's short title (https://api.crossref.org/journals/2210-5441/works?rows=1&select=short-container-title, retrieved 2026-11-23); the journal's own pages use "Philosophy & Technology". |
| **Venue type** | Journal |
| **Publisher** | Springer Nature; spine publisher field: Springer Nature (Netherlands). The journal page lists "Publishing model: Hybrid" (https://web.archive.org/web/20251110153713/https://link.springer.com/journal/13347/aims-and-scope, archive 2025-11-10). |
| **ISSN (Print)** | 2210-5433 (Crossref: https://api.crossref.org/journals/2210-5433, retrieved 2026-11-23) |
| **ISSN (Online)** | 2210-5441 (same Crossref record) |
| **Founded** | not stated on the journal pages read; Crossref records show articles of volume 34 in 2021 (see Publication Frequency). A founding year was not verified. |
| **URL** | https://link.springer.com/journal/13347 |
| **Author / Submission Guidelines** | https://link.springer.com/journal/13347/submission-guidelines (the live page redirects through a cookie handshake; a cookie-aware client (curl -sL with a cookie jar) reads it. Re-read live on 2026-11-23: the abstract (150 to 250 words), keyword (4 to 6), APA 7 author-count, LLM-documentation, copy-editing-exemption and double-anonymised statements recorded in this entry still hold. The live aims page differs from the archive of 2025-11-10 (see Format). Facts below that are not marked otherwise were first read in the archived copy of 2026-02-28) |
| **Society / Association** | none named on the journal pages read |
| **Editorial Board Location** | NL (OpenAlex country code in spine, which reflects the publisher record); the Editor-in-Chief is listed at the University of Oxford, UK (editors page, archive 2024-01-06: https://web.archive.org/web/20240106122028/https://link.springer.com/journal/13347/editors) |
| **OpenAlex ID** | not recorded (live OpenAlex lookup unavailable on 2026-11-23) |

---

## Metrics

> Source: OpenAlex-derived spine snapshot 2026-07-13 (h-index, 2-yr mean citedness, works count) + JUFO + Norwegian Register via the spine; the journal's own speed figures (archived pages); Crossref (counts and publication-history dates, retrieved 2026-11-23). JCR impact factor and quartile are paywalled and not stated here. The spine holds no CAS zone for this journal.

| Metric | Value | Date |
|--------|-------|------|
| **Impact Factor** | not stated (JCR is subscription-only) | |
| **5-Year IF** | not stated (JCR is subscription-only) | |
| **h-index** | 105 | 2026-12-15 (OpenAlex) |
| **2-Year Mean Citedness (OpenAlex IF proxy)** | 4.42 — an OpenAlex proxy, not comparable to a JCR impact factor | 2026-07-13 (OpenAlex, via spine) |
| **Total Works** | 1234 (cited by 30,149 in OpenAlex) | 2026-12-16 (OpenAlex) |
| **CiteScore** | not stated (Scopus not read) | |
| **Acceptance Rate** | The journal publishes no acceptance rate on the pages read. | 2026-11-23 |
| **Desk Rejection Rate** | no percentage published; the journal page reports a median of 9 days from submission to first decision (archive 2025-09-21: https://web.archive.org/web/20250921103155/https://link.springer.com/journal/13347) | archive 2025-09-21 |
| **Quality-tier facts (not JCR/SJR quartile)** | JUFO (Finland): level 2; Norwegian Register: level 1; not listed in DOAJ | 2026-07-13 (spine) |

### Review Cycle Time

> Three kinds of figure are given and they differ: the journal's own statements, publisher-deposited dates measured from Crossref (accepted papers only, so a lower bound on a typical submitter's wait), and user-reported experience (none found).

| Stage | Typical Time | Notes |
|-------|-------------|-------|
| **Time to first decision** | Journal's own median: 9 days (journal page, archive 2025-09-21: https://web.archive.org/web/20250921103155/https://link.springer.com/journal/13347). A search-engine summary quoted 14, 9 and 11 days for different dates of the page; those were not read directly and are secondary, unverified. | Self-reported; the page does not define the measure and a short median is consistent with quick editorial decisions |
| **Time to first review** | The journal states "the average peer review time is 3 months" (aims and scope, archive 2025-11-10: https://web.archive.org/web/20251110153713/https://link.springer.com/journal/13347/aims-and-scope). SciRev: page exists at https://scirev.org/journal/philosophy-and-technology/ (correct slug; the earlier guessed address /journal/philosophy-technology/ returned 404); 0 reviews displayed as read 2026-12-16. APA Journal Survey (accessed 2026-12-16): listed, n=6 surveys; overall acceptance 66.67% (survey respondents, survey-defined, not the publisher's rate); avg response 3.4 months; avg publication 4.3 months; avg 1.7 reviewers; comment quality / editor experience not scored. Source: https://apasurvey.philx.org/journals/3132 | No user-reported figure found |
| **Time to acceptance (total)** | Crossref publication-history dates, n=757 accepted articles with both dates (published 2021-01 to 2026-11-23): received to accepted median 112 days (interquartile range 9 to 191; range 0 to 894). The low first quartile means a quarter of records were accepted within 9 days of receipt, which is consistent with invited or editorial items (the journal says commentary is by invitation, see Peer Review) but this is an inference. By publication year: 2021 median 164 (n=53); 2022 150 (n=102); 2023 110 (n=81); 2024 105 (n=135); 2025 99 (n=175); 2026 99 (n=211). | https://api.crossref.org/journals/2210-5441 |
| **Time to publication (after acceptance)** | Crossref dates, n=778: accepted to first online median 15 days (interquartile range 10 to 27). | Online publication date |

### Publication Frequency

| Aspect | Detail |
|--------|--------|
| **Schedule** | Four issues per volume year with an occasional supplement: deposited volume and issue numbers show volume 39 issues 1 to 4 in 2026 and volume 38 issues 1 to 4 in 2025 (Crossref, retrieved 2026-11-23: https://api.crossref.org/journals/2210-5441). Articles carry running article numbers; the journal page of archive 2025-09-21 lists numbers 127 to 130 published between 17 and 20 September 2025. Wikipedia (secondary, via search result) calls it quarterly. |
| **Articles per year (approx.)** | Crossref journal-article records by publication year after excluding 13 correction notices from the 797 deposited: 2021 54; 2022 103; 2023 84; 2024 139; 2025 180; 2026 to 23 Nov 224 (total 784). Output has risen steeply across the window. |
| **Special issues?** | Yes: the aims page lists special issues with guest editors and "focused debates"; the collections page (archive 2026-08-25: https://web.archive.org/web/20260825002659/https://link.springer.com/journal/13347/collections) lists open collections with deadlines of 30 September 2026 and 1 December 2026 and an ongoing "Editorial Critical Perspectives" section, plus eight closed collections. |

---

## Policies

### Peer Review

| Aspect | Detail |
|--------|--------|
| **Type** | Double anonymised: the journal's NISO/STM peer-review taxonomy summary reads "Identity transparency: Double anonymized; Reviewer interacts with: Editor; Review information published: None" (submission guidelines, archive 2026-02-28: https://web.archive.org/web/20260228022158/https://link.springer.com/journal/13347/submission-guidelines). The aims page also says all submissions are subject to double-blind review. |
| **Transferable / Cascade?** | not stated on the pages read |
| **Reviewer reports published?** | No: "Review information published: None" (same page). |
| **Typical R+R rounds** | not stated on the pages read |
| **Reviewer recommendations** | Original research within scope is sent for double-blind review; commentary "should only be submitted upon invitation" and is reviewed by the Editor-in-Chief, possibly with Executive Editors; the Editor-in-Chief publishes no original research in the journal, and submissions by Executive Editors or board members go to double-blind review and are not handled by the submitting author (updates page, archive 2026-02-28: https://web.archive.org/web/20260228003456/https://link.springer.com/journal/13347/updates). Authors may suggest or exclude reviewers (guidelines, archive 2026-02-28). |

### AI Policy

| Aspect | Detail |
|--------|--------|
| **Has journal-specific AI policy?** | No (journal page carries only the publisher's template text) |
| **Explicit permission gate?** | conditional — use is allowed but must be documented, except copy editing. |
| **Leniency (1-5)** | 3 |
| **Summary** | Journal page (https://link.springer.com/journal/13347/submission-guidelines, read 2026-12-16; archive copy 2026-02-28): LLMs cannot be authors; LLM use should be documented in the Methods section (or a suitable alternative part); AI-assisted copy editing does NOT need to be declared; human accountability for the final text is always required. Publisher, Springer Nature (https://www.springernature.com/gp/policies/editorial-policies/ai-manuscript-preparation and https://group.springernature.com/gp/group/guidance-for-researchers-on-use-of-ai-in-publishing/27826144, both current as of 2026-12-16, undated): Green/Amber/Red framework; AI-assisted copy editing MUST be declared, with an AI Use Declaration at the end of the paper; substitutive AI writing not permitted. Journal page and publisher guidance disagree on copy-editing disclosure — conflict, unresolved. |
| **Source URL** | Journal: https://link.springer.com/journal/13347/submission-guidelines (read 2026-12-16; archive 2026-02-28: https://web.archive.org/web/20260228022158/https://link.springer.com/journal/13347/submission-guidelines). Publisher: https://www.springernature.com/gp/policies/editorial-policies/ai-manuscript-preparation and https://group.springernature.com/gp/group/guidance-for-researchers-on-use-of-ai-in-publishing/27826144, both current as of 2026-12-16, undated. |

### Preprint Policy

> Source: Springer Nature's journal policies page (retrieved 2026-11-23: https://www.springer.com/gp/editorial-policies/preprint-sharing), which says the publisher encourages posting preprints on servers of the author's choice, that preprints may be posted at any time during peer review, that posting is not prior publication, and that authors should disclose the preprint's DOI and licence on submission. No journal-specific preprint paragraph was found on the guideline pages read.

| Stage | Allowed? | Notes |
|-------|----------|-------|
| Pre-submission | Yes (publisher policy) | Springer Nature encourages preprint posting. |
| Under review | Yes per publisher policy | The journal reviews double-anonymised; a public preprint can reveal the author (inference, not a journal statement). |
| Post-acceptance (AAM) | not stated on the pages read | |
| Version of Record | Yes | Open access on publication when the Open Choice route is taken; otherwise subscription (journal page: "Publishing model: Hybrid"). |

### Open Access

| Aspect | Detail |
|--------|--------|
| **Model** | Hybrid: "Publishing model: Hybrid" (journal pages, archives 2025-11-10 and 2026-08-25), with Open Choice in which authors keep copyright and publish under a Creative Commons licence (submission guidelines, archive 2026-02-28). Crossref records for the window show a Creative Commons licence URL on 487 of 784 article records. |
| **APC (if OA chosen)** | GBP 2490 / USD 3390 / EUR 2790, as stated on the journal's own page; the subscription route carries no APC (https://link.springer.com/journal/13347/how-to-publish-with-us, read 2026-12-15). Earlier note, kept as older: The Springer fee page for this journal was not read (the guidelines say charges "vary by journal" and point to a list). OpenAlex snapshot 2026-07-13 via spine records 2990 USD; this figure was not checked against Springer and is unverified. |
| **Read & Publish agreements** | not stated on the pages read; no agreement list was read |

---

## Format

> Sources: archived submission-guidelines page (https://web.archive.org/web/20260228022158/https://link.springer.com/journal/13347/submission-guidelines, archive 2026-02-28) and aims-and-scope page (https://web.archive.org/web/20251110153713/https://link.springer.com/journal/13347/aims-and-scope, archive 2025-11-10). Pages change; check the live guidelines before submitting.

| Aspect | Detail |
|--------|--------|
| **Article types accepted** | Aims page (archive 2025-11-10): research articles; target articles with invited short commentaries (chosen by the editorial board among accepted research articles); review articles; commentaries on previously published articles; book symposia; special issues; focused debates. Reply articles and proposals for review articles, symposia, special issues or focused debates are arranged by contacting the journal's managing or assistant editor first. Per the updates page, commentary is by invitation only. |
| **Word limit** | Research articles and review articles "usually no longer than 10,000 words"; commentaries "maximum 2,000 words"; book symposia usually no longer than 10,000 words in total (aims page). Whether references count toward these limits is not stated. Live re-read of the aims page on 2026-11-23: it now lists only "Original article" and commentaries (invited only, maximum 2,000 words, on articles previously published in the journal) and no longer shows the 10,000-word statement or the symposium type, so the 10,000-word figure is archive-only (2025-11-10) and not confirmed as current. |
| **Word limit negotiability** | The limits are phrased as "usually"; no exception procedure is described. |
| **Abstract limit** | 150 to 250 words, no undefined abbreviations or unspecified references. Keywords: 4 to 6. |
| **Reference limit** | No numeric limit stated; author-year citation in the text and an alphabetised reference list following APA 7th edition author-count rules; DOIs as full links where available. Headings use the decimal system with no more than three levels. |
| **Supplementary material** | Allowed as electronic supplementary files; editable source files (.docx or LaTeX) are required at every submission and revision. |
| **Figure/Table limits** | Not numerically limited on the page read beyond figure width guidance (84 mm or 174 mm). A "Statements and Declarations" section after the References is required, and submissions lacking required statements "will be returned as incomplete". |

---

## Subject Density

> Source: OpenAlex per-source topics (spine snapshot 2026-07-13, all-time topic-assignment counts for the source, not a 5-year window; a work can carry several topics, so counts are not a partition of the 1111 works).

### Top Topics

| Topic | Article Count |
|-------|--------------|
| Ethics and Social Impacts of AI | 409 |
| Neuroethics, Human Enhancement, Biomedical Innovations | 261 |
| Psychology of Moral and Emotional Judgment | 133 |
| Embodied and Extended Cognition | 92 |
| Artificial Intelligence in Healthcare and Education | 66 |
| Privacy, Security, and Data Protection | 62 |
| Explainable Artificial Intelligence (XAI) | 57 |
| Computability, Logic, AI Algorithms | 48 |
| Blockchain Technology Applications and Security | 45 |
| Space Science and Extraterrestrial Life | 44 |

### Orientation

> Counts below come from keyword searches over title plus abstract of Crossref-deposited journal articles published 2021-01-01 to 2026-11-23 (window total 784 records after excluding 13 correction notices; 430 carry an abstract, 54.8% coverage, so every count is a lower bound and percentages use the 430 as denominator). Hits are not mutually exclusive.

| Dimension | Assessment |
|-----------|------------|
| **Empirical vs. Theoretical** | Argument-driven wording is the largest family: 183 of 430 abstract-bearing records (42.6%) match the case-insensitive word-boundary regex `\b(conceptual (analysis\|engineering\|framework)\|philosophical (analysis\|argument\|account)\|we argue\|I argue\|this (paper\|article) argues\|argue that)\b` over title plus abstract (regex stated and recomputed 2026-11-23, second verifier pass; an earlier figure of 186, 43.3%, came from an unrecorded substring pattern and is withdrawn; the narrower regex limited to "we argue", "argues that", "conceptual analysis/framework" and "philosophical analysis/argument/account" gives 137, 31.9%, and also scores 3); survey, experiment, interview, user-study or "empirical" wording in 49 (11.4%, which includes philosophical uses of "empirical"); formal or logic-and-probability wording in 13 (3.0%); systematic, scoping or literature-review wording in 2 (0.5%). |
| **Quantitative vs. Qualitative** | Neither is common: qualitative, ethnographic or thematic-analysis wording appears in 6 of 430 (1.4%), case-study wording in 9 (2.1%), and survey/experiment/interview wording in 49 (11.4%). |
| **Cross-disciplinary openness** | The aims page welcomes "high-quality submissions, regardless of the tradition, school of thought or disciplinary background" and says the board composition reflects this; the 11 Executive Editors on the archived editors page each carry an area, among them ethics and policy, philosophy of technology, continental philosophy and media studies, environmental philosophy, politics and technology, philosophy of engineering, philosophy of computer science, epistemology, and AI and data science (editors page, archive 2024-01-06). |

**Current positioning (what the journal accepts now):** The aims page says the journal addresses the "conceptual nature and practical consequences of technologies" and aims "to publish the best research produced in all areas where philosophy and technology meet" (archive 2025-11-10). Open calls on the collections page of archive 2026-08-25 concern AI and persuasion in politics, and trust and adoption of AI in healthcare.

**Methods noted as welcome (qualitative, see Methodological Preferences for counts):** the aims page names no method; it names article formats (target articles with commentaries, review articles, book symposia, focused debates).

---

## Soft Metadata

### Epistemological & Political Leanings

- Aims statement (archive 2025-11-10): welcomes submissions "regardless of the tradition, school of thought or disciplinary background" and frames technology as raising "pressing challenges" that the journal addresses to supply "conceptual foundations" for sustainable development. https://web.archive.org/web/20251110153713/https://link.springer.com/journal/13347/aims-and-scope
- Theory vocabulary in 430 Crossref records with abstracts (2021-2026, title plus abstract): philosophy-of-science, epistemology, explainability or interpretability 45 (10.5%); phenomenology 25 (5.8%); sociotechnical, value-sensitive or science-and-technology-studies wording 18 (4.2%); pragmatism 16 (3.7%); embodied, extended or enactive cognition 16 (3.7%); virtue 13 (3.0%); critical-theory, Marxist or decolonial wording 7 (1.6%); care-ethics or feminist wording 5 (1.2%); Kant or deontology 4 (0.9%); Wittgenstein 4 (0.9%); consequentialism 2 (0.5%). No single tradition dominates; phenomenological and analytic philosophy-of-science vocabulary are the most frequent, and critical and feminist vocabulary appears at low but non-zero rates.
- Most-cited records of the window by Crossref citation count (retrieved 2026-11-23): 10.1007/s13347-021-00477-0 (777, transparency and trust in AI), 10.1007/s13347-021-00450-x (493, responsibility gaps), 10.1007/s13347-023-00621-y (350, ChatGPT and agency), 10.1007/s13347-021-00476-1 (195, online exam supervision), 10.1007/s13347-024-00744-w (164, postmortem avatars), 10.1007/s13347-021-00459-2 (159, deepfakes).
- Large-language-model and generative-AI vocabulary appears in 56 of 430 records with abstracts (13.0%); title-only hits 52 of 784 (6.6%).
- Board breadth: the editors page of archive 2024-01-06 lists the Editor-in-Chief (Oxford), 11 Executive Editors and 45 editorial board members; the 45 are listed with affiliations in the USA (15), the UK (10), the Netherlands (7), Denmark (3), Canada, Sweden and China (2 each), and Italy, Japan, India and Belgium (1 each). https://web.archive.org/web/20240106122028/https://link.springer.com/journal/13347/editors

### Framing Requirements

- **Mandatory framing?** The aims frame the journal as covering "all areas where philosophy and technology meet"; no required framing beyond that is stated (aims and scope, archive 2025-11-10: https://web.archive.org/web/20251110153713/https://link.springer.com/journal/13347/aims-and-scope).
- **Article-type framing:** research articles "presenting original results"; review articles that "comprehensively synthesise and critically assess" recent works in philosophy of technology; target articles that direct attention to "new theoretical ideas"; commentaries on previously published articles of at most 2,000 words (aims page).
- **Declarations:** a "Statements and Declarations" section placed after the References is required, with funding, competing interests and, for human or animal subjects, ethics-committee approval; submissions without required statements "will be returned as incomplete" (guidelines, archive 2026-02-28: https://web.archive.org/web/20260228022158/https://link.springer.com/journal/13347/submission-guidelines).
- **Topics of interest named:** the associate-editor areas on the editors page (ethics, policy and technology; philosophy of technology; continental philosophy and media studies; environmental philosophy; politics; philosophy of engineering; philosophy of computer science; epistemology; computation and cognition; AI, data science and machine learning), archive 2024-01-06; open calls in 2026 on AI persuasion and democracy and on trust in medical AI (collections page, archive 2026-08-25).
- **Consequences of ignoring it**: only "articles that are within scope" are sent for review per the updates page (archive 2026-02-28), which implies out-of-scope submissions are not; no desk-rejection rate is published.

### Methodological Preferences

> Scoring rule applied (this pass's own convention, not a published rubric): share of the 430 Crossref records with abstracts (2021-01-01 to 2026-11-23, keyword in title or abstract) = 0 gives 0; under 1% gives 1; 1% to 5% gives 2; over 5% gives 3. Scores of 4 or 5 need a cited editorial statement; the aims page names no preferred method, so no score above 3 is given. Counts show how often wording appears, not how reviewers treat a method, and the abstract coverage is 54.8%.

| Method | Receptiveness (0-5) | Evidence |
|--------|---------------------|----------|
| Conceptual / philosophical argument | 3 | 183 of 430 records (42.6%) match the argument-wording regex given in Subject Density > Orientation (the narrower description-only regex gives 137, 31.9%; over 5% scores 3 either way); the aims page speaks of "conceptual foundations". |
| Quantitative / empirical (survey, experiment, interview, user study) | 3 | 49 of 430 (11.4%); includes philosophical uses of "empirical". |
| Qualitative (interviews, ethnography, thematic analysis) | 2 | 6 of 430 (1.4%). |
| Formal / logic / probabilistic | 2 | 13 of 430 (3.0%). |
| Thought experiments / intuition-based argument | 2 | 6 of 430 (1.4%). |
| Case study | 2 | 9 of 430 (2.1%). |
| Systematic / scoping / literature review | 1 | 2 of 430 (0.5%); review articles are a listed type on the aims page. |
| Phenomenological | 3 | 25 of 430 (5.8%). |
| Philosophy of science / explanation | 3 | 45 of 430 (10.5%). |
| Sociotechnical / values-in-design | 2 | 18 of 430 (4.2%). |
| Critical-theory / decolonial / Marxist | 2 | 7 of 430 (1.6%). |
| Care ethics / feminist | 2 | 5 of 430 (1.2%). |

### Voice & Style

- Guidelines (archive 2026-02-28): English text with decimal-system headings of no more than three levels; author-year citations; APA 7 author-count rules in the reference list; abstract of 150 to 250 words; 4 to 6 keywords; footnotes not endnotes. https://web.archive.org/web/20260228022158/https://link.springer.com/journal/13347/submission-guidelines
- Abstract length: measured median of 180.5 words over 430 Crossref abstracts, range 23 to 338 (the deposited text includes the leading word "Abstract"); the guideline range is 150 to 250.
- First person: 334 of 430 deposited abstracts (77.7%) contain I, my, we or our (Crossref, 2021-2026; case-sensitive pattern, so an approximation); none begins with a first-person pronoun. Of the 12 most recent abstracts retrieved (published 2026-10-30 to 2026-11-20, for example 10.1007/s13347-026-01238-7, 10.1007/s13347-026-01204-3, 10.1007/s13347-026-01218-x), 7 contain first person and 5 do not (for example 10.1007/s13347-026-01240-z, 10.1007/s13347-026-01232-z).
- Length norm for articles: research and review articles "usually no longer than 10,000 words", commentaries at most 2,000 (aims page, archive 2025-11-10).

### Reviewer Pool Characteristics

- Review model: double anonymised, reviewer interacts with the editor, reports not published (guidelines, archive 2026-02-28: https://web.archive.org/web/20260228022158/https://link.springer.com/journal/13347/submission-guidelines); the aims page states an "average peer review time" of 3 months.
- Editors page of archive 2024-01-06: one Editor-in-Chief at Oxford, 11 Executive Editors (about 4 in the USA, 2 in the UK and one each in the Netherlands, Sweden, Italy, Germany and Italy/France, as listed) and 45 editorial board members from 11 countries (USA 15, UK 10, Netherlands 7). https://web.archive.org/web/20240106122028/https://link.springer.com/journal/13347/editors
- The page does not say how many reviewers read a manuscript or whether the board members act as reviewers. Submissions by editors are double-blind reviewed and handled by someone other than the author (updates page, archive 2026-02-28).
- Observed output (OpenAlex-derived spine, 2026-07-13): top topics are ethics of AI, neuroethics and human enhancement, moral psychology, embodied cognition and privacy, which indicates the subject areas reviewers are drawn from.
- Reviewer behaviour itself (tone, competence variance, quantitative bias) is not observable from public pages; SciRev shows 0 reviews as read 2026-12-16 (https://scirev.org/journal/philosophy-and-technology/) and the APA Journal Survey lists the journal with n=6 surveys (see Review Cycle Time).

### Sensitive Topics

> Counts are keyword hits in title or abstract over the 430 Crossref records with abstracts (2021-2026). Receptiveness is "Medium" for 1% or more of the window and "Low" under 1%; "High" is given only where an open call or the aims page names the topic.

| Topic Category | Receptiveness | Evidence |
|----------------|---------------|----------|
| Democracy / politics / power | High | An open collection on AI, persuasion and democratic backsliding (deadline 30 September 2026, collections page archive 2026-08-25) and a "politics and technology" associate-editor area; 92 of 430 records (21.4%) use democracy, political or power wording. |
| Healthcare / medicine | High | An open collection on trust and adoption of medical AI (deadline 1 December 2026, same page); 48 of 430 (11.2%). |
| Responsibility / accountability / moral agency | Medium | 59 of 430 (13.7%). |
| Algorithmic bias / fairness / discrimination | Medium | 34 of 430 (7.9%). |
| Privacy / surveillance | Medium | 27 of 430 (6.3%). |
| Military / war / weapons | Medium | 24 of 430 (5.6%). |
| Moral status / consciousness / personhood | Medium | 23 of 430 (5.3%). |
| Disability / vulnerability | Medium | 21 of 430 (4.9%). |
| Gender / sexuality | Medium | 13 of 430 (3.0%). |
| Race / ethnicity / colonial | Medium | 13 of 430 (3.0%). |
| Labour / work / economy | Medium | 50 of 430 (11.6%). |
| Religion / theology | Low | 3 of 430 (0.7%). |
| Generative AI / large language models | Medium | 56 of 430 (13.0%). |

### Practical Concerns

| Concern | Detail |
|---------|--------|
| **IRB requirement strictness** | Research with human or animal subjects must state approval or exemption by the appropriate ethics committee, including its name and reference number where available (guidelines, archive 2026-02-28: https://web.archive.org/web/20260228022158/https://link.springer.com/journal/13347/submission-guidelines). The journal follows COPE guidance and may screen for plagiarism (same page). |
| **Single-author acceptance** | No restriction stated; authorship changes after acceptance are not permitted and authorship disputes are left to the authors (guidelines, archive 2026-02-28). |
| **Independent scholar friendliness** | The title-page rules say that for "(temporarily) unaffiliated" authors only city and country of residence are captured (guidelines, archive 2026-02-28); no affiliation requirement appears. |
| **Data transparency requirement** | The journal "operates a type 1 research data policy": depositing supporting data in a public repository is encouraged, not required (guidelines, archive 2026-02-28). |
| **OPSEC compatibility** | Double-anonymised review; the guideline copy read describes the review taxonomy but not file-by-file anonymisation steps. Springer Nature allows preprints during review (https://www.springer.com/gp/editorial-policies/preprint-sharing), which can reveal authorship. |
| **Fees and OA** | Hybrid; open access under Open Choice with a Creative Commons licence and author-retained copyright (guidelines, archive 2026-02-28); the journal's APC page was not read. |
| **Competing interests** | A competing-interests declaration is required in the Statements and Declarations section (guidelines, archive 2026-02-28). |

### Editorial Statements

> *Optional — leave the section out when there is nothing.* What the editors
> have said in public: editorials, interviews, the journal's own guidelines,
> special-issue calls. It records what was **said**, never what the journal
> is inferred to **do**; restate, do not quote at length.

**signal_quality (0-4)**: 4/4 — 0 no public statement; 1 scope page only;
2 one dated statement; 3 several, or one long interview; 4 the editor's
statements plus other corroboration. This score is its own; it does not
raise the experiential score.

| Date | Who (role) | Type | What it says (restated) | Source (URL, read date) | Status |
|------|-----------|------|-------------------------|-------------------------|--------|
| 2013–2026 | Luciano Floridi (Editor-in-Chief) | Editorial (series) | Standing "Editor Letters" series: 61 pieces by Floridi as EIC, an unusually thick editorial-voice corpus for a philosophy journal | https://link.springer.com/collections/fdcghadcai (read 2026-12-16) | Current |
| 2026-02-19 | Luciano Floridi (Editor-in-Chief) | Editorial (Editor Letter) | Most recent Editor Letter in the series, on seeing intelligent consciousness where there is none | https://link.springer.com/collections/fdcghadcai (read 2026-12-16) | Current |
| 2026-09-01 | Luciano Floridi (Editor-in-Chief) | Editorial | "AI and the Future of Publishing: Not Detection, but Answerability" (39:129): publishing's real test is who can answer for a text's claims, not who or what produced it; detection, declaration and watermarking are unreliable as authorship tests and risk penalising non-native English writers; editorial LLMs should sit in the workflow only as recommenders, subject to audit, appeal and override, with editors themselves answerable (stated stance only) | https://link.springer.com/article/10.1007/s13347-026-01148-8 (read 2026-12-16) | Current |
| 2026-10-14 | Luciano Floridi (Editor-in-Chief) | Editorial (Editor Letter) | "Everything but the Signature: A Proposal for AI-Born Journals": proposes a new class of journals where AI absorbs delegable infrastructure labour while a named editor's answerability for what is published remains irreducible; offers Philosophy & Technology itself as a candidate for a controlled experiment, results to be reported in the journal (stated stance only) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6992158 (read 2026-12-16) | Current |
| Undated | Editor-in-Chief (per peer-review procedures) | Guidelines | The Editor-in-Chief does not publish original research articles in the journal; board-member submissions go to double-blind review and are not handled by the submitting author | https://link.springer.com/journal/13347 (read 2026-12-16) | Current |
| Undated | Editors (aims and scope) | Guidelines | Welcomes high-quality submissions regardless of tradition, school or disciplinary background; aims to publish the best research wherever philosophy and technology meet, presented free of unnecessary technicality but faithful to technical content, identifying problems and proposing constructive solutions (stated stance only) | https://link.springer.com/journal/13347 (read 2026-12-16) | Current |
| Ongoing | Editors | Special issue CFP (deadline ongoing) | Open collection "Digital Ethics Symposium 2026": papers from the Digital Ethics Center Symposium, 16 Oct 2026 | https://link.springer.com/journal/13347/collections (read 2026-12-16) | Current |
| Ongoing | Editors | Special issue CFP (deadline ongoing) | Open collection "Editorial Critical Perspectives": invitation-only forum for rapid interventions on emerging digital-society issues, from the editorial board and leading scholars; replies welcome; authors may contact the EIC | https://link.springer.com/journal/13347/collections (read 2026-12-16) | Current |

### First-hand reports

> *Optional — leave the section out when there is nothing.* One line per
> person who submitted to or reviewed for this venue and reported it,
> with the year. One reporter is one line: several submissions go in
> `submissions: N`. `via` is `contributor` when the reporter writes it
> here, or `public log <URL>` when it is quoted from a submission log the
> author keeps in public. More detail goes in further `| key: value`
> fields on the same line.

- year: 2026 | role: author | outcome: rejected | reporter: Frank C. Gahl | via: public log https://frankgahl.com/research_portfolio/07_verification_architecture_of_institutions.html | public: yes | submissions: 4 | verified: no | also: https://frankgahl.com/research_portfolio/13_verification_preservation_infrastructure.html; https://frankgahl.com/research_portfolio/16_loss_of_external_evaluability.html; https://frankgahl.com/research_portfolio/index.html | decisions: Paper 13 submitted 2026-03-29 (PHTE-D-26-00496), desk rejected 2026-04-23; Paper 07 submitted 2026-03-14 (PHTE-D-26-00403), desk rejected 2026-03-27; Paper 27 desk rejected, index-only, no ID or dates (became the foundation for Paper 33); Paper 16 submitted 2026-05-24 (PHTE-D-26-00892), rejected 2026-05-28

### AI-Research Notes (sources, blanks, and cross-language checks)

**Overall signal_quality: 3/5.** Layer scores: policy and format 4/5 (guidelines copy dated 2026-02-28, aims 2025-11-10, editors page copy 2024-01-06 and so possibly outdated); soft-metadata counts 3/5 (Crossref counts, keyword-based, 54.8% abstract coverage over 784 records, so counts are lower bounds); experiential 3/5 (APA Journal Survey n=6, accessed 2026-12-16; one first-hand reporter, 4 submissions; SciRev 0 reviews displayed; no desk-reject rate published).

**Method note:** the live OpenAlex API was out of budget on 2026-11-23 (HTTP 429, daily budget used). All keyword counts therefore use Crossref-deposited records, not OpenAlex. The spine snapshot of 2026-07-13 supplies the OpenAlex-derived metrics. Counts come from regex matching on title plus abstract; some families are broad (for example the "environment" and "power" patterns were noisy and are not used in the tables).

**Sources cited across this entry:**
- https://web.archive.org/web/20250921103155/https://link.springer.com/journal/13347
- https://web.archive.org/web/20260228022158/https://link.springer.com/journal/13347/submission-guidelines
- https://web.archive.org/web/20251110153713/https://link.springer.com/journal/13347/aims-and-scope
- https://web.archive.org/web/20240106122028/https://link.springer.com/journal/13347/editors
- https://web.archive.org/web/20260228003456/https://link.springer.com/journal/13347/updates
- https://web.archive.org/web/20260825002659/https://link.springer.com/journal/13347/collections
- https://www.springernature.com/gp/policies/editorial-policies/ai-manuscript-preparation
- https://www.springer.com/gp/editorial-policies/preprint-sharing
- https://api.crossref.org/journals/2210-5441
- https://api.crossref.org/journals/2210-5433
- https://apasurvey.philx.org/journals/3132

**Fields deliberately left blank, and why:**
- **Founding year:** not stated on the pages read; not taken from memory.
- **APC amount:** the Springer fee page was not read; the OpenAlex figure is recorded as unverified.
- **Transferable or cascade, R+R rounds, number of reviewers, whether references count toward word limits, file-by-file anonymisation instructions, post-acceptance preprint rule:** not stated on the pages read.
- **Impact factor, CiteScore, quartile:** paywalled.

**Unreadable pages:** cookie-gated pages: https://link.springer.com/journal/13347/submission-guidelines and https://link.springer.com/journal/13347/aims-and-scope (re-read live on 2026-11-23 with a cookie-aware client; archived copies of 2026-02-28 and 2025-11-10 used for the facts) and the journal home (live page redirects through a cookie handshake; not re-read live); the archive copy of the journal home dated 2026-08-05 was a "Client Challenge" page and the 2025-09-21 copy was used instead; the ethics-and-disclosures page had no archived copy; the editors page is a 2024 copy and the current board may differ.

**Cross-language and experiential checks performed:**
- SciRev: page exists at https://scirev.org/journal/philosophy-and-technology/; 0 reviews displayed as read 2026-12-16 (the earlier guessed address /journal/philosophy-technology/ returned 404).
- APA Journal Survey: listed, n=6, avg response 3.4 months, overall acceptance 66.67% (survey respondents, n=6 — see caveat in Review Cycle Time); the earlier note that the list "appears to include only journals with at least 10 survey rows" was incorrect and is struck. Source: https://apasurvey.philx.org/journals/3132 (accessed 2026-12-16).
- LetPub (letpub.com, accessed 2026-12-16): page exists at https://www.letpub.com/journal-selector/journal/23630; 0 Review(s) shown; no Average Peer Review or Competitiveness value displayed; comments show "No more data".
- 小木虫 (muchong) and 知乎: a search for the journal name with 投稿, 审稿周期, 经验 returned 0 posts about this journal.
- fabiaoji: not reached by the searches run; 0 results.
- Reddit: one search for submission, review and desk-reject experience at this journal or Ethics and Information Technology returned 0 relevant threads.

---

## Strategic Notes

> Each statement below follows from a fact recorded above; the source row is named in brackets.

### Hard Blockers

- Double-anonymised review: manuscript and files must not identify the author (Peer Review > Type).
- A "Statements and Declarations" section is required; submissions without it are returned as incomplete (Format > Figure/Table limits).
- Commentaries are by invitation only, and reply articles, review-article proposals, symposia and special issues require contacting the journal first (Format > Article types accepted; Peer Review > Reviewer recommendations).
- Editable source files (.docx or LaTeX) are required at each submission and revision (Format > Supplementary material).

### Soft Tax

- Time: the journal states an average peer review time of 3 months; publisher dates for accepted papers show a median of 112 days from received to accepted (interquartile range 9 to 191, partly reflecting invited items) and 15 more days to first online publication (Review Cycle Time).
- Documentation of LLM use in the Methods other than copy editing (AI Policy).
- Length: research and review articles usually up to 10,000 words (Format > Word limit).
- Competition: output has risen from 54 records in 2021 to 224 in 2026 to date (Publication Frequency), and 13.0% of abstract-bearing records concern generative AI (Epistemological & Political Leanings).

### Best Suited For

- Philosophy-of-technology articles of any tradition, since the aims welcome "any tradition, school of thought or disciplinary background" and no theory vocabulary dominates (Epistemological & Political Leanings).
- Long-form arguments up to about 10,000 words (Format > Word limit).
- Work on AI and politics, healthcare, responsibility or moral status, which have open calls or the highest keyword shares (Sensitive Topics).
- Authors without an institutional affiliation: the guidelines describe how unaffiliated authors are recorded (Practical Concerns).

### Not Recommended For

- Short opinion or reply pieces that are not invited (Hard Blockers).
- Papers with no philosophical or conceptual argument, such as purely technical reports (aims: "conceptual nature and practical consequences"; Subject Density > Current positioning).
- Work needing a verified low-cost open access route: the APC was not confirmed here (Open Access).

### Rejection Fallback Chain

| Rank | Journal | Why this fallback works |
|------|---------|------------------------|
| 1 | [Ethics and Information Technology](ethics-and-information-technology.md) | 9 shared top-15 topics in the OpenAlex spine snapshot (ethics of AI, privacy, social media, moral psychology, free will); same publisher; double-blind. |
| 2 | [AI & Society](../hci/ai-and-society.md) | 9 shared top-15 topics (spine snapshot) including AI in healthcare and education and embodied cognition. |
| 3 | [AI and Ethics](ai-and-ethics.md) | 8 shared top-15 topics (spine snapshot) including blockchain and AI in healthcare. |
| 4 | [Minds and Machines](minds-and-machines.md) | 8 shared top-15 topics (spine snapshot); more analytic and logic-oriented; same publisher. |

---

## Changelog

| Date | Change | By |
|------|--------|----|
| 2026-11-23 | Initial entry: structural fields from OpenAlex-derived spine snapshot (2026-07-13) and Crossref (live OpenAlex unavailable); policies from archived journal pages; counts from Crossref | @Zaious |
| 2026-11-23 | AI deep research pass; no first-hand human reports | AI-assisted (maintainer-directed) |
| 2026-11-23 | Verifier corrections: Springer cookie redirect reworded (a cookie-aware client reads the live page); live aims page no longer shows the 10,000-word statement, noted as archive-only | AI-assisted (maintainer-directed) |
| 2026-11-23 | Second verifier corrections: the argument-driven-wording share recomputed from Crossref with a stated word-boundary regex (186 of 430 to 183 of 430, 43.3% to 42.6%; the narrower description-only regex gives 137, 31.9%); score 3 unchanged | AI-assisted (maintainer-directed) |
| 2026-11-23 | Promoted to Tier 1 under the written rule: tier1_gate passes; independent spot-check 11 of 11 sampled pairs supported over two independent rounds; banner removed; no first-hand human reports | AI-assisted (maintainer-authorised, not human-verified) |
| 2026-12-15 | APC row: amount read from the journal's how-to-publish page; earlier OpenAlex-based note kept as older | AI-assisted (maintainer-directed) |
| 2026-12-15 | Refreshed metrics from OpenAlex (h_index, works_count) | @bot |
| 2026-12-16 | Refreshed metrics from OpenAlex (works_count) | @bot |
| 2026-12-16 | Pilot batch 1 bake-in: APA Journal Survey aggregates (n=6) accessed 2026-12-16; SciRev page found at correct slug, 0 reviews displayed; LetPub direct check 2026-12-16, 0 reviews; experiential signal_quality 1/5 → 3/5 (re-scored 2026-12-16 against the repo signal_quality table in docs/ATLAS_V2_DESIGN.md; score confirmed — APA n=6 plus one first-hand timeline) | Muse (Meta), AI-assisted (maintainer-directed) |
| 2026-12-16 | Added Editorial Statements (4/4), AI policy split journal/publisher, first-hand report via public log | Muse (Meta), AI-assisted (maintainer-directed) |
| 2026-12-16 | Revision per Claude review on PR #24: Has-policy label set to No (journal page carries only the publisher's template text); template wording and copy-editing conflict kept in the Summary | Muse (Meta), AI-assisted (maintainer-directed) |
| 2026-12-17 | Revision per Claude review on PR #26: first-hand line corrected to 4 submissions (Paper 13 added, PHTE-D-26-00496, desk rejected 2026-04-23; Paper 27 added, index-only, desk rejected, became the foundation for Paper 33; the previously unattributed PHTE-D-26-00892 is identified as Paper 16, submitted 2026-05-24, rejected 2026-05-28); stale 'no first-hand' text in the header now points to First-hand reports | Muse (Meta), AI-assisted (maintainer-directed) |
