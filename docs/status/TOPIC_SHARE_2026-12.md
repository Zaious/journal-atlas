# Scoring fix: topic share instead of topic count (2026-12-22)

## What was wrong

A matched topic scored `min(100, count x 2)`, so 50 articles gave full marks
whatever the venue's size. 85% of all topic rows had full marks, minor topics of
large journals included, while 16 small venues whose largest topic has under 50
articles could never reach them.

## The rule

**A topic gets full marks when it makes up a tenth of the venue's articles, or
reaches 500 articles; less in proportion; and the fewer articles the table
covers, the closer the score stays to a neutral 50.**

- Articles in total: M where a row says "N of M", otherwise the sum of the
  table's counts. Total Works is not used: it is missing for 274 of the 510
  counted entries, it covers all years while at least 33 tables cover about
  five, and it did worse on the development sample. The sum is close to it in
  the typical entry (median 0.99 of Total Works).
- A table with 50 articles weighs as much as the neutral score: 5 of 10 scores
  58, 250 of 500 scores 95, a table of six topics with one article each 55.
- A name without any number still scores 50; a topic that is not listed 0.

## How the numbers were set

On a development sample of published papers from OpenAlex (105 venues, and
1,196 papers drawn by venue output; seed 20261222):

- **A tenth.** 3% to 10% did equally well within the noise; 15% was worse than
  the old rule on papers drawn by output. The largest of the equal ones was
  taken because it separates topics best.
- **50 articles.** Any value from 10 to 100 did equally well. 50 was chosen by
  judgement: it was the old rule's "enough".
- **500 articles.** Added after a first test showed that share alone scored
  1,283 *NeuroImage* articles on memory at 34. 500 was the best of 500, 1,000
  and 2,000 on the development sample. Because a test had been seen by then, the
  final rule was judged on a new sample.

## Does the venue that published a paper rank higher?

New sample: 120 venues not used before (up to 3 papers each, every venue
weighing the same) and 991 papers drawn by venue output. Papers whose topics the
venue's own table does not list (28% and 66%) cannot be helped by any topic rule
and are left out of the table; with them the changes are smaller.

| Sample | Papers | Typical rank (geometric mean) | In top 10 | Better / same / worse |
|---|---|---|---|---|
| By venue | 253 | 6.6 to 6.4 (not significant) | 64.5% to 64.9% | 119 / 49 / 85 |
| By output | 336 | 5.2 to 4.6 | 71.1% to 75.6% | 171 / 124 / 41 |
| 12 of the 16 small venues, 25 papers each | 223 | median 66 to 6 | 31% to 61% | 209 / 12 / 2 |

The other four small venues have no paper whose topics their tables list. In the
first test sample (not counted, see above) the by-venue gain was larger: 6.7 to
5.9 on 408 papers.

So the gain is large for small venues, modest for papers in general, and not
shown for venues of ordinary size. Venues with 1,000 to 3,000 works did slightly
worse in the by-venue sample (7.2 to 7.9, not significant).

The papers' topics come from the same classifier as the tables, and some of the
papers are in the counts; both hold for the old rule too. Venue rank says where
a paper appeared, not where it should have been sent.

## What got worse

A venue that matches weakly (one topic of three, a small share of a mid-sized
venue) now more often falls below venues that match nothing: 949 of 5,016
matches in 180 constructed papers, 346 before. Venues without any match can
reach 50 on the other dimensions (see the ceiling in
[SCORING_2026-11.md](SCORING_2026-11.md)), and a weak match can end below that.
They hold 140 of 1,800 top-ten places, 122 before. The remedy belongs in
`compute_score()`, not in the topic score, and is open.
