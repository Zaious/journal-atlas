# Work order: key submission facts, batch 8 (10 ML / NLP / data-mining conferences + 15 biology journals)

Issued 2026-12-19. Facts only, from public pages, for Claude to write into the entries.
Same deliverable, format and rules as batches 1–7 (see the earlier `muse/key-facts-batch-*`
work orders). Two parts: Part A is conferences, Part B journals.

## Deliver

On this branch (`muse/key-facts-batch-8`), add `research-inbox/key-facts-batch-8.md`.
Do not edit entries, do not open a PR. Chat: one line, "pushed muse/key-facts-batch-8".

## What the batch 7 check found (311 rows)

245 right, 50 partly right, 14 wrong, 2 unchecked. The earlier rules still hold (real page, not a
search-engine copy; no staging hosts; "not found" only after the venue's own metrics and
guidelines pages; no aggregator default ranges; status = newest issue or edition; no mention of
our own accounts, logins or tools). New this time:

1. **ACM DL "Acceptance Rates" boxes have two kinds of figure.** "Overall Acceptance Rate
   992 of 3,602, 28%" is the running total over all years, not one edition. Use only the
   per-edition line ("IUI '26 Paper Acceptance Rate …"); if that says "Not Available", write that.
2. **When figures conflict, the venue's own current page wins** and is the only one cited
   (Cognition's own page said USD 3,750 while the delivery used 3,710 from elsewhere).
3. **Do not carry a fact across sister journals.** Cognitive Psychology's word limits were in fact
   Cognition's. Cell Press titles (Cell, Cell Reports, Developmental Cell, Immunity, Molecular
   Cell, Neuron) and the two PLOS titles share templates; quote each journal's own page.
4. **Open calls:** four rows said "none" while the journal's call page listed one with a future
   deadline. Check the journal's call-for-papers or special-issues page before writing "none".
5. **Newer figures replace older reports.** An APA About page gave 46 days and 60.2% while the
   delivery used a 2023 report. Prefer the current page; give the older figure only as history.
6. **Label computed figures** ("computed from 80 of 276").

## Part A: 10 ML, NLP and data-mining conferences

For each, the most recent completed cycle (give the year) and the upcoming one if announced:
review model (anonymity, number of reviewers, area chairs, rounds), page limit (main text and
what does not count), submission deadline pattern, rebuttal or author-response period,
acceptance rate (accepted / submitted with the year; the conference's own figure first, e.g.
the program chairs' report or opening-session slides; OpenReview counts are fine if labelled),
AI / LLM policy, proceedings publisher and ISSN/ISBN if shown, and status (dates and location of
the next edition). ACL, EMNLP and NAACL review through ACL Rolling Review (ARR): say which ARR
cycle feeds which conference, and cite ARR's own pages for review rules.

| # | Entry file | Conference | URL in the entry now |
|---|---|---|---|
| 1 | `conferences/ml/aaai.md` | AAAI Conference on Artificial Intelligence | https://aaai.org/conference/ |
| 2 | `conferences/ml/cvpr.md` | CVPR (Conference on Computer Vision and Pattern Recognition) | https://cvpr.thecvf.com/ |
| 3 | `conferences/ml/iclr.md` | ICLR (International Conference on Learning Representations) | https://iclr.cc/ |
| 4 | `conferences/ml/icml.md` | ICML (International Conference on Machine Learning) | https://icml.cc/ |
| 5 | `conferences/ml/neurips.md` | NeurIPS (Neural Information Processing Systems) | https://neurips.cc/ |
| 6 | `conferences/nlp/acl.md` | ACL (Annual Meeting of the Association for Computational Linguistics) | https://www.aclweb.org/ |
| 7 | `conferences/nlp/emnlp.md` | EMNLP (Empirical Methods in Natural Language Processing) | https://2026.emnlp.org/ |
| 8 | `conferences/nlp/naacl.md` | NAACL (North American Chapter of the ACL) | https://2026.naacl.org/ |
| 9 | `conferences/data-mining/kdd.md` | ACM KDD (Knowledge Discovery and Data Mining) | https://kdd.org/ |
| 10 | `conferences/data-mining/www.md` | ACM TheWebConf / WWW (International World Wide Web Conference) | https://www2026.thewebconf.org/ |

## Part B: 15 biology journals

Same fields as the journal batches: status, word limit, abstract limit, access model, APC (with
currency and year), peer review (anonymity; eLife's reviewed-preprint model and any
transparent or published review), time to first decision, acceptance rate, AI policy, open calls.
"Facts missing" lists what the entry lacks now; fill those first, but give every field.
#8 Immunity's entry URL is a ScienceDirect topic page, not the journal; find the journal's own
page. Several URLs are old `http://` or `journals.elsevier.com` addresses; cite the current page.

| # | Entry file | Journal | URL in the entry now | Facts missing |
|---|---|---|---|---|
| 1 | `biology/bioinformatics.md` | Bioinformatics | https://academic.oup.com/bioinformatics | First decision, Acceptance rate |
| 2 | `biology/briefings-in-bioinformatics.md` | Briefings in Bioinformatics | https://academic.oup.com/bib | First decision, Acceptance rate |
| 3 | `biology/cell-reports.md` | Cell Reports | https://www.cell.com/cell-reports/home | First decision, Acceptance rate |
| 4 | `biology/cell.md` | Cell | https://www.sciencedirect.com/journal/cell | Peer review, First decision, Acceptance rate |
| 5 | `biology/developmental-cell.md` | Developmental Cell | https://www.journals.elsevier.com/developmental-cell | Word limit, Abstract, Peer review, First decision, Acceptance rate |
| 6 | `biology/elife.md` | eLife | https://elifesciences.org/ | First decision, Acceptance rate |
| 7 | `biology/genome-research.md` | Genome Research | https://genome.cshlp.org/ | First decision, Acceptance rate |
| 8 | `biology/immunity.md` | Immunity | https://www.sciencedirect.com/topics/immunology-and-microbiology/immunity | Word limit, Abstract, Peer review, First decision, Acceptance rate |
| 9 | `biology/molecular-cell.md` | Molecular Cell | https://www.sciencedirect.com/journal/molecular-cell | Word limit, Abstract, Peer review, First decision, Acceptance rate |
| 10 | `biology/nature-biotechnology.md` | Nature Biotechnology | http://www.nature.com/nbt | Word limit, Abstract, Peer review, First decision, Acceptance rate |
| 11 | `biology/nature-methods.md` | Nature Methods | https://www.nature.com/nmeth/ | Word limit, Abstract, Peer review, First decision, Acceptance rate |
| 12 | `biology/neuron.md` | Neuron | https://www.sciencedirect.com/journal/neuron | Word limit, Abstract, Peer review, First decision, Acceptance rate |
| 13 | `biology/nucleic-acids-research.md` | Nucleic Acids Research | https://academic.oup.com/nar | First decision, Acceptance rate |
| 14 | `biology/plos-biology.md` | PLoS Biology | http://www.plosbiology.org/ | Word limit, Abstract, Peer review, First decision, Acceptance rate |
| 15 | `biology/plos-computational-biology.md` | PLoS Computational Biology | http://journals.plos.org/ploscompbiol/ | Word limit, Abstract, Peer review, First decision, Acceptance rate |
