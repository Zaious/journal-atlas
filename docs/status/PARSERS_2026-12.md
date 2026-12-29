# Reader and scorer fixes (2026-12-22)

An audit found that the command-line tools read some fields wrongly or not at
all. The readers now live once, in `scripts/fit_score.py`; `query_journals.py`
and `similar_journals.py` had their own copies and use these instead. All
figures below are counts over the 566 entries, before and after.

## Entries with a value

| Field | Before | After | Note |
|---|---|---|---|
| Open access model | 322 | 387 | full OA 47 to 110; 166 of the 179 unknown cells are pending |
| Fee in US dollars (scorer) | 98 | 313 | 24 are $0 |
| Fee in US dollars (query tool) | 0 | 313 | |
| Fee in another currency | 0 | 15 | shown, never converted |
| Impact Factor (query tool) | 250 | 0 | all 250 were false; no entry states one |
| 2-year citedness | 258 | 492 | |
| h-index | 524 | 522 | 2 were years |
| Quartile | 30 | 7 | 23 came from cells that say "not stated" |
| Accepted version without embargo | 49 yes, 517 no | 19 yes, 111 no, 436 unknown | |
| Time to acceptance | 147 | 135 | 42 cells changed; the total counts, not the first round |
| Ethics approval required | 6 (false) | 45 | |
| Rule on AI-written text | 0 | 22 refuse it, 56 on conditions | |
| Reviewer bias | 79 (false) | 1 | the dimension stays and is empty |
| Topics (similar journals) | 276 | 533 | |

## Rules

**Fees.** A submission, page, excess-length, colour, member or superseded figure
is not the fee. A fee that is not known, or not in US dollars, never removes a
venue and is always announced. Nor does a fully open access venue leave when
its entry states an agreement or a waiver that may pay the fee, or when ACM
publishes it (ACM Open covers all its journals): it stays with "fee USD 1,000
unless your institution has an ACM Open agreement; your budget is $0". The
template's "publisher-level; check institutional library" does not count as a
statement. This keeps 20 venues, 8 of them from ACM. Live venues removed, of 554:

| Budget | Before this rule | With it | Open access required: before | with it |
|---|---|---|---|---|
| $0 | 59 | 39 | 291 | 271 |
| $1,000 | 52 | 34 | 282 | 264 |
| $2,500 | 28 | 20 | 252 | 244 |

At $0, 214 more pass with a warning and 301 because no fee is due. A subscription journal is removed from
an open-access search only when its entry says that it has no such route (2 do).

**Ethics approval.** A strict rule and no approval gives a warning. Only a cell
saying that work without approval is not considered would remove the venue; no
entry says so today.

**AI-written text.** `ai_usage` takes `none`, `editing` (AI only polished the
author's own wording) or `drafting`; true still works and means `drafting`. A
drafted paper is removed at the 22 venues that refuse such text and the 2 with a
permission gate (23 venues in all). An edited one is removed only at the 6 whose
entry rules out editing too (American Catholic Philosophical Quarterly, Ancient
Philosophy, Environmental Ethics, Kennedy Institute of Ethics Journal, Nova
Religio, The Thomist) and warned at the other 17. Conditions give a warning.
The first version of the rule found 15 refusals; seven more philosophy journals
state one in other words.

**Hard Blockers** are printed for the reader and no longer searched for words.
**Not Recommended For** counts only what an item turns away: the words before its
colon, and before "without".

**Sensitive topics.** Labels in use, on the scale the scorer already had:

| Score | Labels (cells) |
|---|---|
| 100 | regularly published (80), high (45), frequently published (40), frequent (21), others (8) |
| 60 | present (286), medium (226), occasionally published (7), in the stated scope (3), others (13) |
| 30 | untested (36), not observed (34), not seen (16), not found (13), none in the sample (7), others (3) |
| 20 | low (552), rare (268), present with small, few, low, rare or once, and others (126) |
| 0 | not accepted (1) |
| unknown | pending (794), not counted (1) |

**Evidence.** A paper without a sensitive topic no longer gets a constant 100
there, so scores are lower by about 7 to 15 points than before. The output says
how many of the six dimensions had data. For a qualitative paper the median is 3
of 6 for Sourced entries and 1 of 6 for AI-Researched ones.

**Stray topics.** A row does not count when it has under 30 articles *and* under
1.5% of a table of at least 1,000 articles. This touches 4 of 5,190 rows:

| Venue | Row | Articles |
|---|---|---|
| Phronesis | Organic Chemistry Synthesis Methods | 28 of 2,234 |
| Phronesis | Historical and Literary Studies | 27 of 2,234 |
| Journal of Nietzsche Studies | Theology and Philosophy of Evil | 21 of 1,860 |
| Journal of Information Literacy | Information Retrieval and Search Behavior | 23 of 1,539 |

Only the first is foreign; the others are real but marginal. No row of the 109
tables under 1,000 articles is touched. Rejected: "a topic from another field
than the rest" (286 rows are alone in their field and most are right, such as
HIV in Sexualities).

**Ordinary topic words (command line only).** `references/topic_words.json`
holds the OpenAlex keywords of the 1,025 topics in the entries and a short
hand-written list of synonyms. "embodied cognition" is read as "Embodied and
Extended Cognition", and the output says so; words that match no venue are named
with the three nearest topic names. Only whole words match. The file is built by
`scripts/build_topic_words.py`, and a test fails when it is out of date. On the
website it serves the words that the language model leaves.

## Effect on rankings

Thirty invented papers, top 10 before and after. Changes come from four causes:

- Fees now read: with a budget of $2,500, Bioinformatics ($3,989) and PLOS
  Computational Biology ($3,165) leave a genomics paper's list. With open access
  required and $0, AI & Society and New Ideas in Psychology leave.
- Topic words: for "embodied cognition", Phenomenology and the Cognitive Sciences
  goes from place 40 to 1. For "large language models, deep learning",
  Computational Linguistics and TACL go from 103 and 111 to 1 and 2.
- The 19 conferences with a made-up "$700" are no longer removed at $0.
- The constant 100 is gone, so topic and method weigh more.

Similar journals: a venue that shares a topic with the target now comes before
every one that shares none. With the topics read but without this rule,
neighbours that share a topic rose from 1.86 to 3.76 of 5. Checked for 12 targets
with topics: all five neighbours share one, and Personality and Individual
Differences no longer follows Computers & Education.

## Known to be wrong or worse

- **Worse for papers whose topics match nothing.** Conferences have no topic
  tables, and those with no data at all have the neutral 50, so they now fill
  the places after the real matches (before, the $700 removed 19 of them at $0).
  Journals with some data can stand below them at 45. Topic data for the 31
  conferences is the remedy.
- "consciousness", "organic chemistry" and similar words are read widely:
  "consciousness" gives 90 venues, "organic chemistry" the two on the history of
  chemistry.
- One shared topic counts the same whether it is the main one or the tenth, so
  Cultural Anthropology still gets two political-science journals first, before
  the Journal of the Royal Anthropological Institute. Weighing topics by their
  articles would be the next step.
- Misassigned OpenAlex topics at 3 to 7% of a journal still count ("Human
  auditory perception and evaluation", "Metallurgy and Material Science" at
  Kantian Review).
- Compulsory charges on the subscription route are not modelled (Journal of
  Cognitive Neuroscience $1,500; submission fees of ASR and JEBO).
- About six entries word an approval rule in a way that is not recognised.
- Ethics reads 18 months from a discussion thread quoted in its cell; Healthcare
  1.2 and American Journal of Primatology 2.1 come from mixed sources.
