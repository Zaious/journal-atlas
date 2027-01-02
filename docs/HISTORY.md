# How This Got Here

> Moved here from the [README](../README.md) on 2026-12-18.


Every date below is a commit date, recoverable with `git log --reverse`. The
shape of the history is the argument, so it is given rather than summarized.

## The problem nobody was solving

Ask any capable model where to send your paper and you get a list of the most
prestigious venues in the general area. That answer is not wrong so much as
useless: it is the answer you would have guessed yourself, it ignores every
constraint that actually decides the outcome — fee budget, word ceiling, ethics
approval, whether your method will survive the reviewer pool — and it is
delivered with the same confidence whether the model knows the journal or is
reconstructing it from the shape of its name.

Plenty of tools answer neighbouring questions well: B!SON matches abstracts to
OA journals, Cabells flags predatory venues, Scimago ranks. What none of them
hold is the part authors actually ask each other about in private — how a
reviewer pool treats qualitative work, whether a "no strict word limit" is real,
what a desk rejection there means. That knowledge exists, distributed across
people who have submitted and reviewed, and nowhere machine-readable.

So the question this project started from was narrow: **can that soft knowledge
be written down in a form an AI agent can read, without inventing the parts
nobody knows?**

## 2026-05-12 → 05-18: dogfooding, 22 → 163 entries

Built to solve one researcher's own submission problem, in their own fields.
The first day's second commit already widened the scope from those fields to all
disciplines — the narrowness was visible immediately.

The decision that shaped everything came on **05-14, at 22 entries**: Estimated
(then called Tier 2) warning banners and [SEED_DATA_QUALITY.md](../SEED_DATA_QUALITY.md), written
before there was any corpus worth defending. Marking your own data as
low-confidence while you have almost none of it is cheap; it is expensive later,
once the number is something you would rather quote. Doing it at 22 entries is
why the tier system is load-bearing rather than decorative.

By **05-17** the corpus reached 163 through absorbing an adjacent venue-template
project and writing conference entries. On **05-18** the content licence moved
from CC BY-NC-SA to **CC BY-SA** — dropping NonCommercial, because a knowledge
base that a commercial tool may not read is a knowledge base arguing with its
own purpose.

Then **eight weeks of nothing.** 05-18 to 07-13, no commits.

## 2026-07-13: the pivot — breadth, because depth alone cannot be evaluated

163 hand-written entries is a demo. The problem is that nobody can tell whether
a demo is right. Ask it about a journal it holds and it looks impressive; ask it
about the journal you actually care about and it has nothing, and you cannot
distinguish "this project is a careful instrument with a narrow corpus" from
"this project is thin."

So v2 went coverage-first, in one day:

- A **166,821-row ISSN spine** joining OpenAlex, DOAJ, JUFO, CAS, the Norwegian
  Register and Retraction Watch — enough to answer *does this journal exist,
  is it indexed, is it alive* for essentially any ISSN, without pretending to
  soft metadata.
- An **AI research pipeline** ([WO2](workorders/WO2_SOFT_METADATA_BATCH.md))
  that took the corpus from 163 to **399** the same day.

The pipeline's rule is the whole point, and it is why the [coverage table](../README.md#coverage-and-inclusion-status)
reads the way it does: **facts with a source URL, or a blank with a recorded
reason.** Not a plausible sentence. `review_time: SciRev returned 0 reviews` is
a correct output. Chinese-language sources (小木虫, 知乎) were mandatory rather
than optional, because for many journals they carry the only first-hand signal
that exists.

That rule is exactly why the 236 AI-researched entries sat at ~40% evidence
coverage then, instead of 100%. The four dimensions they were missing — methodology
fit, reviewer pool, voice, strategic notes — are the ones that need someone who
has actually submitted. A pipeline that filled them would have produced a
better-looking corpus and a worse one.

## 2026-07-20 → 07-30: finding out what was wrong with it

**Ten days of commits. Zero entries added.** The last third of the project was
spent breaking its own work:

| What was found | Why it mattered |
|---|---|
| AI-permission-gate matched the template's own row label | **399 of 399** journals falsely gated — any paper disclosing AI use was eliminated corpus-wide, silently |
| Page counts and years parsed as word limits | One venue rejected anything over "30 words" |
| Unstated IRB and fee budget read as *no* IRB and *zero* budget | 33 journals eliminated for a theoretical paper, invisibly |
| Word-limit ranges read as the floor | "Up to 10,000 permitted" scored as 5,000 — caught by evals, after a test had asserted the wrong behaviour |
| Two of six scoring dimensions were never implemented | Capped every entry in the corpus at 70% evidence coverage |
| 61 high scores with no citation behind them | Given real OpenAlex counts; one was contradicted and downgraded |
| Defunct-journal screening | ~30% false-positive rate measured, so `--write` was gated behind human verification rather than shipped |

The pattern in every one of those: a hard constraint that eliminates a candidate
is **invisible to the user**. A wrong recommendation can be argued with. A
journal that silently never appears cannot. So ambiguity now resolves
permissively, and unknown propagates as unknown rather than as a midpoint.

Also in this window: a [dispute mechanism](GOVERNANCE.md) with a stated
response time, a `Disputed` marker, a content linter, CI, 12 verified-ceased
journals flagged with their successors named, and the first real end-to-end run
on a live model — which immediately exposed four more defects.

## 2026-07-31: public

Not because it is finished. Because the honest statement of what it holds, what
it does not, and how wrong it has been is now written down and checkable — and
that statement is more useful to a stranger than another two hundred entries
would be.

What it can do: rank real venues against real constraints, cite article counts
per topic, tell you the evidence behind each score, and say "I don't have data
on this." What it cannot do: cover most of the academy, tell you anything
trustworthy about reviewer culture at most of its <!--n:total-->1104<!--/n--> entries (none carried a
first-hand report then; <!--n:first_hand-->11<!--/n--> do now), or replace one
colleague who has published there. See
[Coverage and Inclusion Status](../README.md#coverage-and-inclusion-status) for the numbers,
and [PROJECT_COMPLETION.md](status/PROJECT_COMPLETION.md) for what finished would
look like.

## 2026-12-16 → 12-17: a second agent doing the legwork

The dimensions the pipeline left blank need what people say about a journal,
and that is scattered across survey sites, forums and the public logs some
authors keep of their own submissions. From 12-16 that search went to a second
AI agent: **Meta**, the maintainer's agent on [Muse](https://muse.ai/), which
opens pull requests here like any contributor. Each one is reviewed by another
AI agent against its sources and against the parsers that read the entries; the
review is posted on the PR, Meta revises, and the maintainer decides what
merges. The first three rounds:

| PR | What Meta brought | What review found | What changed in the repo |
|---|---|---|---|
| [#17](https://github.com/Zaious/journal-atlas/pull/17) | APA Journal Survey, LetPub and SciRev findings for 10 entries | a claim contradicting another line of the same entry; experiential scores with no consistent rule behind them; text the scorer would read as a figure, written into cells that hold no figure | [#20](https://github.com/Zaious/journal-atlas/pull/20): the linter caps experiential scores by the counts written beside them and rejects numbers in no-value cells |
| [#24](https://github.com/Zaious/journal-atlas/pull/24) | the same 10 journals from another direction: editorial stance, the AI-policy split, and first-hand reports quoted from an author's public submission log | six content fixes, among them a pass that had not opened a page overwriting an earlier direct read, and publisher template text counted as the journal's own wording | [#22](https://github.com/Zaious/journal-atlas/pull/22), [#23](https://github.com/Zaious/journal-atlas/pull/23): an `Editorial Statements` section, and `First-hand reports` with one line per reporter, marked `via: contributor` or `via: public log <URL>` and counted apart |
| [#26](https://github.com/Zaious/journal-atlas/pull/26) | 3 new entries, and public-log lines in 6 more | eleven points: submissions undercounted against the author's log (one in an entry merged with #24, which that review had missed too), a reviewer-culture rating resting on one author, a method score of 0 inferred from absence, a fee the parser could not read, a submission date recorded as a transfer date | [#27](https://github.com/Zaious/journal-atlas/pull/27): research arrives as a ledger, below |

The undercounts are the lesson. Each line read correctly on its own and was
wrong only against the full list of the author's submissions, which neither the
agent nor the review had built. So from #27 a research pass adds a ledger to
[`research-inbox/`](../research-inbox/README.md), one row per submission copied
from the source with no ratings, and does not edit entries. The entry lines are
written from the ledger in a separate change, and CI fails when an entry states
a different number of submissions for a reporter than the ledger has rows.

New entries and missing journal facts follow the same split. Meta finds the
pages and hands over a table of facts, each row with the exact quote, its URL
and the date it was read, and "not found" where a page says nothing; the entry
is written from that table by the reviewing agent, which checks each row against
its source first. The first table ([#33](https://github.com/Zaious/journal-atlas/pull/33))
became the entries for three new journals.

## 2026-12-18 → 12-25: facts from the venues' own pages, 502 → 917 entries

Between 07-31 and 12-17 the knowledge base grew from 399 to 502 entries, most of
them in new fields added on 11-23. The eight days after that changed it more:

| Date | What changed | Entries after it |
|---|---|---:|
| 12-18 → 12-19 | Submission facts for 229 existing venues in nine tables: length limits, fees, review type, AI rules. The last Estimated entries became AI-Researched | 502 |
| 12-19 | 25 library and information science journals and 10 HCI conferences; a pilot of editorial boards for 20 venues | 537 |
| 12-21 | 10 Taiwanese core journals; submission languages and length limits in Chinese characters are read and compared | 547 |
| 12-22 | 19 venues in information systems and communication, then 305 more in psychology, philosophy, health, management, economics, linguistics, the social sciences and Taiwanese core journals, then one more | 872 |
| 12-22 | Fees, rules, links and closed venues corrected across the older entries; topic scores follow the share of a venue's articles ([how it was set](status/TOPIC_SHARE_2026-12.md)) | 872 |
| 12-22 → 12-23 | A separate list of open calls for papers, each with its source; calls with nothing to show who is behind them are left out | 872 |
| 12-24 | AI rules read again for 37 journals, and for the 50 entries that said nothing on AI | 872 |
| 12-25 | The skill asks what a publication is for, and can keep a record of the choice | 872 |
| 12-25 | 21 education journals; AI rules, fees, length limits, calls and deadlines read again, and more than 400 older entries corrected or brought up to date | 893 |
| 12-25 | The ranking reads the forms of a word as one, counts submission fees and page charges, and among venues on the subject puts those that fit the budget first; it warns when the entries hardly cover a subject | 893 |
| 12-25 | 24 medical journals. Which journals to add was taken from the journal profiles of [MedSci Skills](https://github.com/Aperivue/medsci-skills) (MIT); the facts come from the pages each entry cites | 917 |
| 12-25 | The website and its back end (`demo/`) are released under the MIT licence, like the scripts; entries stay under CC BY-SA 4.0 | 917 |
| 12-30 | A fourth list of conference dates, [Venue Radar](https://github.com/gon-uri/venue-radar) (CC BY 4.0): 34 more conferences in the open calls, and acceptance rates for 7 conferences that had none ([details](../data/calls-for-papers/CONFERENCE-LISTS.md)) | 928 |
| 12-30 | 45 journals in applied linguistics, language teaching and language disorders, and a new field, environment, with 7 journals. Which journals to add was taken from the lists of [applied-linguistics-paper-writing](https://github.com/11station/applied-linguistics-paper-writing) and [env-journal-review](https://github.com/Mudi12138/env-journal-review) (both MIT); the facts come from the pages each entry cites | 980 |
| 12-31 | 32 journals in business and economics: marketing, accounting, operations, information systems, finance, labour, growth, experimental economics and economic history. Which journals to add was taken from the list of [academic_writing_skills](https://github.com/iik1/academic_writing_skills) (MIT); the facts come from the pages each entry cites | 1013 |
| 12-31 | 24 more journals from the same list: accounting, human resources, forecasting, information systems, business history, finance, macroeconomics, public finance, inequality, social choice, cultural and ecological economics | 1037 |
| 2027-01-01 | 20 more journals from the same list: law and economics, finance, econometrics, economic history, agricultural, environmental, health and development economics, human capital, productivity, and work and aging | 1057 |
| 2027-01-01 | Other people's AI assistants can connect by address and search venues and calls and get fit scores, with no account and nothing stored ([how](MCP.md)) | 1057 |
| 2027-01-01 | New calls can be followed by address, per area, as RSS or as a calendar of deadlines; a page every week lists new calls, calls about to close, and changed fees, limits and AI rules | 1057 |
| 2027-01-03 | 25 more journals from the same list, all at Wiley: general, applied, health, agricultural and industrial economics, econometrics, economic history and finance; management reviews, accounting, human resources, industrial relations, gender and work, strategy, entrepreneurship, governance and decision sciences | 1082 |
| 2027-01-03 | 22 more journals from the same list, at associations and at Taylor & Francis: operations research, transportation, computing and strategy (INFORMS); management reviews, education and practice (Academy of Management); accounting and auditing; human resources, econometrics, quantitative finance, business and economic history, advertising, entrepreneurship and electronic commerce | 1104 |

The new entries were written the same way as before: an AI reads the venue's own
pages and cites them, and what it cannot find stays blank. No person has checked
them one by one. How often such facts are wrong was measured on samples:

- **Before entry.** Of 2,473 rows in the nine tables, 1,952 were right, 362 partly
  right, 85 wrong and 74 not counted either way. The entries hold the corrected
  values ([the tables and results](../research-inbox/facts-tables/README.md)).
- **After entry.** Of 299 facts drawn from the new entries of 12-22, 4 were wrong or
  unsupported. The health entries had 2 wrong of 108, and the Taiwanese ones none of
  162; reading seven points in all 56 Taiwanese entries then found 11 more. All of
  these were corrected.

Topic matches, fees and rules also change after the date they were read. Each fact
carries that date, so check the page it links to before you submit.
