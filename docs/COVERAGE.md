# Coverage and Inclusion Status: the details

> Moved here from the [README](../README.md) on 2026-12-18; revised 2026-12-22.
The headline numbers and the per-field table stay in the [README](../README.md#coverage-and-inclusion-status).

## What is thin or absent

On 2026-07-30 the corpus held **zero** entries for library and information
science, sociology and anthropology. Library and information science now has
<!--n:entries_library_science-->35<!--/n--> journals. Other fields grew a lot in December 2026, and still have gaps
that matter when you read a recommendation:

- **Organization and management: <!--n:entries_management-->84<!--/n-->.** Organization studies and information systems
  first; several leading journals each in marketing, accounting, operations and international business, a few in strategy and tourism, and little below them.
- **Communication: <!--n:entries_communication-->25<!--/n-->.** Good first answers, few alternatives after a rejection.
- **Economics: <!--n:entries_economics-->100<!--/n-->.** General and field journals at the top of the ranking, with seventeen in finance; few mid-tier ones.
- **Linguistics: <!--n:entries_linguistics-->80<!--/n-->.** Applied linguistics, language teaching and assessment, bilingualism and
  language disorders have the most; general and theoretical linguistics have a few leading journals.
- **Environment: <!--n:entries_environment-->7<!--/n-->.** New in December 2026: water, climate and sustainability journals at the top of the
  ranking, and nothing below them.
- **Game studies: <!--n:entries_game_studies-->6<!--/n-->. Sociology: <!--n:entries_sociology-->24<!--/n-->. Political science: <!--n:entries_political_science-->26<!--/n-->.
  Anthropology: <!--n:entries_anthropology-->26<!--/n-->**, mostly general journals; anthropology has three medical ones
  and no visual anthropology journal.

The older small fields are landmarks only: biology (<!--n:entries_biology-->17<!--/n-->) is cell and molecular biology
and bioinformatics, medicine (<!--n:entries_medical-->57<!--/n-->) is general medicine, public health,
psychiatry, nursing, digital health, medical informatics and radiology, with one or two
journals each in a few other specialties, and physics has
<!--n:entries_physics-->3<!--/n-->. A handful of entries cannot say what a field's mid-tier looks like, and a
recommendation drawn from them is a lead to check, not a ranking.

Still at **zero**: **chemistry, the earth sciences (apart from *Nature Geoscience*), and mathematics beyond mathematics education**, law
(apart from two journals on law and technology), and engineering outside robotics
and industrial engineering. **Software engineering is at zero too**: no journal and
no conference of that field has an entry. A few entries list it as a side topic, such
as *ACM Transactions on Computing Education*, so the topic gives results, but they
are not a ranking of the field.

**If your field is at zero, this tool has nothing to offer you yet, and it
will say so.** It is built to answer "I don't have data on this" rather than to
produce a plausible-looking ranking of the nearest journals it happens to hold —
a wrong recommendation costs an author months. Point `/journal-atlas:ja-contribute` at a
journal you know and it becomes the first entry in a new field.

## Why the distribution looks like this

It is not a principled sampling frame. It reflects where the project started —
one researcher's own submission problem in qualitative psychology and philosophy
of mind — and then grew outward along the paths that mattered to its
maintainer. The corpus is honest about being a convenience sample. The fields
above are the highest-value places to grow it — see
[Contributing](../README.md#contributing--the-two-things-that-actually-move-this) for the
two paths that do that.

## How complete is an individual entry

Separately from *which* journals exist, entries differ in how much of each one
is filled in. Every scoring dimension returns "unknown" rather than a midpoint
when the evidence is missing, so a recommendation carries an **evidence
coverage** percentage alongside its score:

Measured 2026-12-30 with `python skills/journal-atlas/scripts/coverage_by_tier.py` (median over entries, range in brackets):

- **<!--n:sourced-->114<!--/n--> Sourced entries: 45% (25–70).** It was 60% until
  2026-12-30, when the list of papers a venue suits stopped counting unless it names the paper's topic
  ([why](status/SCORING_2026-12-30.md)). Their claims cite sources; where no source was found
  the field stays blank.
- **<!--n:ai-->959<!--/n--> AI-Researched entries: 25% (0–60).** Most are missing the same four
  things — methodology fit, reviewer-pool character, voice compatibility, and
  strategic notes — because the AI-research pipeline was built never to estimate
  them without a source. They need lived submission or review experience. See
  [SEED_DATA_QUALITY.md](../SEED_DATA_QUALITY.md).
- **<!--n:skeleton-->9<!--/n--> Skeleton entries: 25%.** Structure only: they say nothing about reviewers.

So `62.5/100 · 45% evidence` and `73.0/100 · 75% evidence` are different claims,
and the interface shows you which one you got. A high score on thin evidence is
a shrunken score by construction — scores are pulled toward the neutral 50 in
proportion to how little is known — but it is still worth less than the same
number backed by more.

Topical relevance also caps the score: a venue with no evidence that it publishes
on your topic (its topics are unknown, or none of them is yours) stays at or
below 50 ([how and why](status/SCORING_2026-11.md)). Since 2026-12-22 the order of
the results follows the same idea: every venue whose topics match at least one of
yours is listed before every venue without a match, whatever their scores, and a
topic counts for more the larger its share of what the venue publishes
([the rules and how they were tested](status/TOPIC_SHARE_2026-12.md)).

Since 2026-12-25 three more rules decide the order among the venues that match, again
whatever their scores, and in this order. For a paper that is not in English, venues
known to take its language come before those whose languages nobody has checked. A
venue that fits the budget only with an agreement or a waiver comes after those that
fit it anyway. With several topics, a venue that matches little of the subject comes
after those that match more of it. The strengths of its matches are added up, not
counted: one strong match, or two weak ones, weigh less than two good ones
([the test](status/TOPIC_SHARE_2026-12.md#papers-with-several-topics-2026-12-25)). Since 2026-12-31 a venue
whose own pages say that it does not take the paper's subject comes after all the others
that match ([why and how it was tested](status/SCORING_2026-12-31.md)). Since 2027-01-01 a venue that matches
a topic can score at most 20 points more than its topics alone give it, so that a method it
likes cannot make up for the subject ([the test](status/SCORING_2027-01-01.md)). Since the same day the topic
score also counts how near the rest of what the venue publishes is to the paper's topics
([why and how it was tested](status/SCORING_2027-01-01b.md)). And when few venues publish much on a topic, the script prints a
warning before the list: the first places are then leads, not recommendations.

**Philosophy as an example: <!--n:philosophy-->145<!--/n--> entries, none human-verified.** It is the
second-largest field in the corpus, and <!--n:philosophy_ai-->121<!--/n--> of its entries are still AI-Researched.
Treat the recommendations as leads to check, not as findings.
