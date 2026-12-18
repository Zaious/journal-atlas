# Coverage and Inclusion Status: the details

> Moved here from the [README](../README.md) on 2026-12-18; the text is unchanged apart from heading levels and relative links.
The headline numbers and the per-field table stay in the [README](../README.md#coverage-and-inclusion-status).

## What is thin or absent

On 2026-07-30 the corpus held **zero** entries for library and information
science, sociology and anthropology. As of 2026-11-24 each of those, plus
communication, political science, linguistics and game studies, has **four to six**
journals: a foothold, not coverage. A handful of entries cannot say what a field's
mid-tier looks like, and a recommendation drawn from them is a lead to check, not a
ranking.

Still at **zero**: **chemistry, mathematics and the earth sciences**, law,
marketing and consumer research, nursing science, and engineering outside three
robotics venues. Economics and organisation studies stand at six journals each
(three of each from the third batch, three from the fourth).

**If your field is on that list, this tool has nothing to offer you yet, and it
will say so.** It is built to answer "I don't have data on this" rather than to
produce a plausible-looking ranking of the nearest journals it happens to hold —
a wrong recommendation costs an author months. Point `/ja-contribute` at a
journal you know and it becomes the first entry in a new field.

## Why the distribution looks like this

It is not a principled sampling frame. It reflects where the project started —
one researcher's own submission problem in qualitative psychology and philosophy
of mind — and then grew outward along the paths that mattered to its
contributors. The corpus is honest about being a convenience sample. The fields
above are the highest-value places to grow it — see
[Contributing](../README.md#contributing--the-two-things-that-actually-move-this) for the
two paths that do that.

## How complete is an individual entry

Separately from *which* journals exist, entries differ in how much of each one
is filled in. Every scoring dimension returns "unknown" rather than a midpoint
when the evidence is missing, so a recommendation carries an **evidence
coverage** percentage alongside its score:

Measured 2026-11-25 with `python skills/journal-atlas/scripts/coverage_by_tier.py` (median over entries, range in brackets):

- **<!--n:estimated-->123<!--/n--> Estimated entries: 100% (55–100).** A family-level estimate fills nearly every
  dimension, so these look fully covered. The estimate is not per-journal evidence: see *What the tier names
  do not mean* in the [README's Tier System](../README.md#tier-system).
- **<!--n:sourced-->114<!--/n--> Sourced entries: 75% (45–100).** Their claims cite sources; where no source was found
  the field stays blank, so a Sourced entry can be less covered than an Estimated one.
- **<!--n:ai-->262<!--/n--> AI-Researched entries: 40% (40–90).** These are missing the same four
  things — methodology fit, reviewer-pool character, voice compatibility, and
  strategic notes — because the AI-research pipeline was built never to estimate
  them without a source. They need lived submission or review experience. See
  [SEED_DATA_QUALITY.md](../SEED_DATA_QUALITY.md).

So `62.5/100 · 45% evidence` and `73.0/100 · 75% evidence` are different claims,
and the interface shows you which one you got. A high score on thin evidence is
a shrunken score by construction — scores are pulled toward the neutral 50 in
proportion to how little is known — but it is still worth less than the same
number backed by more. Topical relevance also caps the score: a venue with no
evidence that it publishes on your topic (its topics are unknown, or none of
them is yours) stays at or below 50, so it can never outrank one that is shown
to be relevant ([how and why](status/SCORING_2026-11.md)).

**Philosophy is the sharpest case: <!--n:philosophy-->120<!--/n--> entries, none human-verified.** It is the
second-largest field in the corpus and, with <!--n:philosophy_ai-->96<!--/n--> AI-Researched entries still, the
least substantiated. Treat those
recommendations as leads to check, not as findings.
