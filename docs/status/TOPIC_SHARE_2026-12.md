# Scoring fixes: topic share, listing order, restrictions (2026-12-22)

## What was wrong

A matched topic scored `min(100, count x 2)`, so 50 articles gave full marks
whatever the venue's size. 85% of all topic rows had full marks, minor topics of
large journals included, while 16 small venues whose largest topic has under 50
articles could never reach them.

Two more faults came up on the way. A venue matching none of the paper's topics
could rank above one with a weak match. And a venue scored higher for stating a
restriction: any text under Hard Blockers that did not name the paper added 85
to the strategic score, and Not Recommended For 80 (201 venues have such text).

## The rules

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

Two rules without a number:

- **A venue whose topic table matches at least one of the paper's topics is
  listed before every venue without a match.** Scores are not changed. Venues
  with no topic table stay among those without a match, ordered by score.
- **A restriction that does not name the paper adds nothing.** If both kinds
  name it, the harsher one counts.

## How each number was set, and what was judgement

Development sample: published papers from OpenAlex, 105 venues and 1,196 papers
drawn by venue output (seed 20261222).

- **A tenth: partly judgement.** 3% to 10% did equally well within the noise;
  15% was worse than the old rule on papers drawn by output. The largest of the
  equal ones was taken because it separates topics best.
- **50 articles: judgement.** Any value from 10 to 100 did equally well. It was
  the old rule's "enough".
- **500 articles: from the development sample,** best of 500, 1,000 and 2,000.
  Added because share alone scored 1,283 *NeuroImage* articles on memory at 34.
- **Matches first: no number.** Halving the score of venues without a match was
  tried too. It filled 45% of the top-ten places with venues that have no topic
  table (17% before), so missing data was rewarded.
- **Tiny counts: nothing added.** Holding matches under 5, 10 or 20 articles at
  neutral, or raising them gradually, did not help. Under 5 changed nothing;
  under 20 moved the small venues' typical rank from 7 to 13.

## Does the venue that published a paper rank higher?

Third sample, new papers (seed 20261228): 125 venues with up to 3 papers each,
every venue weighing the same; 988 papers drawn by venue output; and 11 of the
16 small venues. Development venues were left out of the first group. Typical
rank is the geometric mean. "Matched" papers have at least one topic in their
venue's table; no topic rule can help the others.

| Sample | Papers | Old rule | Share | Share + order | Share + restrictions | All three |
|---|---|---|---|---|---|---|
| By venue, matched | 257 | 6.4 | 5.0 | 4.9 | 4.8 | **4.7** |
| By venue, all | 360 | 17.5 | 14.7 | 14.5 | 14.6 | **14.3** |
| By output, matched | 354 | 4.9 | 4.3 | 4.2 | 3.8 | **3.8** |
| By output, all | 988 | 67 | 64 | 64 | 66 | **65** |
| Small venues, matched | 238 | 40 | 6.9 | 6.6 | 6.8 | **6.5** |
| Small venues, all | 339 | 72 | 21 | 20 | 19 | **18** |

With a method given, as the site always has one:

| Sample, matched papers | Method | Old rule | Share | Share + order | Share + restrictions | All three |
|---|---|---|---|---|---|---|
| By venue | quantitative | 7.4 | 5.6 | 4.9 | 5.6 | **4.7** |
| By venue | qualitative | 7.4 | 6.4 | 5.7 | 6.4 | **5.6** |
| By output | quantitative | 5.4 | 4.9 | 4.5 | 4.5 | **4.1** |
| By output | qualitative | 6.1 | 5.5 | 4.5 | 5.0 | **4.2** |

All three together beat the old rule on matched papers in every row, beyond
chance. Against share alone, the listing order helps beyond chance only when a
method is given. The restriction fix helps beyond chance on papers drawn by
output, not by venue; it is a correction and would stay either way.

An earlier second sample showed no significant gain by venue for share alone
(6.6 to 6.4), so the size of that gain is uncertain. Papers whose topics their
venue does not list are not helped: by output, all papers together show no
significant change with all three rules.

Weak matches below a venue without one, in the 180 constructed papers: 346 of
5,016 under the old rule, 949 with share alone, 0 now.

The papers' topics come from the same classifier as the tables, and some of the
papers are in the counts; both hold for the old rule too. Venue rank says where
a paper appeared, not where it should have been sent.

## What got worse, or stays open

- **Venues with no topic table fill more of the leftover places.** About half
  the test papers match fewer than ten venues. The rest of the top ten used to
  be mostly venues known not to match; those now score lower without the
  undeserved 85 and 80, and the 37 venues without a table (mostly HCI and
  machine-learning conferences) come up at 50: 40% of all top-ten places with
  no method given, 15% before; 35% against 16% for quantitative, unchanged for
  qualitative. The number of leftover places is the same. Showing fewer than ten
  venues in that case would be more honest than filling them. Since the same
  day the results keep all ten but list these under their own heading, each
  with the reason: no topic data, or listed topics that do not match.
- **Without a method, venues with 3,000 to 10,000 works** reach the top ten less
  often than with share alone in the by-venue sample (79% against 83%; 78%
  under the old rule).
- **A small venue can still come first on few articles.** EurAmerica ranks first
  for EU policy with international relations on 18 articles of 67, as the only
  venue matching both topics; third when the method is qualitative.
- **A listed venue can score below an unlisted one.** The order puts matches
  first, so a match at 45 may stand above a venue without one at 50.

**Later on 2026-12-22:** 31 conference entries got their topic tables, so the ties
at 50 described above no longer apply to them. The constants were not fitted again.
One effect to know: at 500 articles a topic of a very large conference has full
marks at a small share. All ten NeurIPS topics do, some at 3.0% of its papers.
