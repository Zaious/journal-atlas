# Lineage

> Moved here from the [README](../README.md) on 2026-12-18; the text is unchanged apart from heading levels and relative links.


Journal Atlas stands on a 20-year tradition of journal recommenders. We acknowledge the work that came before, and situate ourselves within it rather than against it.

| Year | System | Approach | Status |
|------|--------|----------|--------|
| 2007 | [JANE](https://jane.biosemantics.org/) (Schuemie & Kors, *Bioinformatics*) | PubMed text similarity | Operational, biomedical-only |
| 2007 | [eTBLAST](https://pubmed.ncbi.nlm.nih.gov/17452348/) (Errami et al., *Nucleic Acids Research*) | Three-in-one: reviewer + journal + duplicate detection | Server offline |
| 2015 | [Elsevier Journal Finder](https://journalfinder.elsevier.com/) (Kang et al., *RecSys*) | NLP + Okapi BM25 over Elsevier's catalog | Operational, vendor-locked |
| 2018 | [Maglet](https://ieeexplore.ieee.org/document/8660987/) (Mohtaj & Tavakkoli, *IST*) | Persian-language regional recommender | Academic publication |
| 2022 | [Open Journal Matcher](https://github.com/MarkEEaton/open-journal-matcher) (Eaton, CUNY) | spaCy word vectors over DOAJ; "[pervious technology](https://academicworks.cuny.edu/kb_pubs/261)" framing | Service offline 2022/07 |
| 2021– | [B!SON](https://service.tib.eu/bison/) (TIB + SLUB Dresden, BMBF-funded) | Elasticsearch + BM25 + OpenCitations + ML semantic | **Currently state of the art** for OA recommendation |

## Honoring Open Journal Matcher (OJM)

This project owes particular intellectual debt to **Mark E. Eaton's Open Journal Matcher** *(2020-2022)*. In July 2022, Eaton took OJM offline, writing:

> *"My hope is that someone will pick up where I left off, and build something similar, or perhaps adapt the code for the OJM. There's a place for a tool like the OJM; and we shouldn't leave this space entirely to the big journal publishing companies."*
> — Eaton (2022), [The last days of the Open Journal Matcher](https://kingsboroughlibtech.commons.gc.cuny.edu/2022/07/29/the-last-days-of-the-open-journal-matcher/)

**Journal Atlas is one response to that invitation.**

Eaton's companion paper [*On the ethics of working with library technology*](https://academicworks.cuny.edu/kb_pubs/261) introduced the concept of **"pervious technology"** — tools that users can reach into, tinker with, and adapt. Journal Atlas extends this idea: where OJM was pervious at the code layer, Journal Atlas is pervious at the data layer. The knowledge itself is the product, not a service that can be turned off when one maintainer burns out.

## What Journal Atlas Adds

The corpus is the visible part, but it is not the contribution. Two of these
three are **methods**, and a method transfers to fields this project will never
cover.

**1. A method for judging fit** — [`fit_score.py`](../skills/journal-atlas/scripts/fit_score.py)
plus [CONSUMPTION_CONTRACT.md](../skills/journal-atlas/CONSUMPTION_CONTRACT.md).
Hard constraints eliminate; six weighted dimensions rank what survives. The
discipline that makes it usable is what it does with ignorance: an unevidenced
dimension returns *unknown* rather than a midpoint, the remaining weights
renormalise, and the result shrinks toward neutral in proportion to how little
is known. So a score arrives with an evidence-coverage figure attached, and
`62.5/100 · 45% evidence` is legible as a weaker claim than `73.0/100 · 75%
evidence`. None of that is specific to journals.

**2. A method for building the corpus with AI without inventing it** —
[WO2_SOFT_METADATA_BATCH.md](workorders/WO2_SOFT_METADATA_BATCH.md). Three
layers per venue (policy, positioning, experiential), cross-language sources
mandatory rather than optional, and one rule that decides everything: **a fact
with a source URL, or a blank with a recorded reason.** `review_time: SciRev
returned 0 reviews` is a correct output. This is what took the corpus from 163
to 399 entries in a day, and it is what a contributor points at their own field.

**3. Standards you can fork instead of argue about.** Two kinds of disagreement
get two mechanisms. If a *claim* is wrong, the [dispute
process](GOVERNANCE.md) corrects it in place. If you think the *standard*
is wrong — that Estimated is too generous, that AI-Researched entries should not
ship at all, that the weights are miscalibrated — you fork, change the rules,
and run your own. That is cheap here specifically because there is no service to
duplicate: clone the repository, edit Markdown, done. Two corpora with different
bars can both be right for different readers, which is not true of a tool with
one hosted answer.

We are complementary to B!SON, not competing. Use B!SON to discover candidate OA journals, then read their Journal Atlas pages to understand what submission *actually* involves. See [INSPIRATION.md](../INSPIRATION.md) for the full data sources and reference materials.
