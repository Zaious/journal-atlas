# Calls for papers (first version)

Open calls: special issues, single rounds of a conference, workshops, summer
schools, prizes. Each call is a record of facts with the address it was read
from. The first version reads two sites, both on 2026-12-22: PhilEvents
(philosophy) and WikiCFP (its categories for philosophy, ethics, psychology,
cognitive science and human-computer interaction).

A call is not an entry. The journal or the recurring conference has an entry
under `skills/journal-atlas/references/journals/`; a call is something that
venue, or somebody else, announces for a limited time. So calls live here, in a
dataset of their own, and no entry file is changed by anything in this folder.

## Three things, kept apart

| What | Where it lives | Example |
|---|---|---|
| The venue itself: a journal, a conference that recurs | Its entry. Not in this dataset | *Synthese*; ACM CHI |
| A call under a venue that has an entry: a special issue, one year's round | Here, `class: "entry-call"`, with `venue` set to the entry's file name | A topical collection of *Synthese* |
| A call with no entry behind it: a regional conference, a workshop, a summer school, a prize, a special issue of a journal that has no entry | Here only, `class: "standalone"` | A graduate conference; a special issue of a journal not in the atlas |

All calls are collected, not only those of venues that have an entry. A
`standalone` call is a notice with an end date: it gets no entry, it is not
scored and it is never ranked (`fit_score.py` and the site's ranking do not read
this folder). When the venue behind a standalone call gets an entry later,
`collect_calls.py --no-read` turns the call into an `entry-call`.

## Files

| File | What it holds |
|---|---|
| `calls.json` | The calls, one record each. Written by `skills/journal-atlas/scripts/collect_calls.py`; never edited by hand. `as_of` is the date of the run that wrote it. |
| `venue-candidates.json` | Journals and conference series that calls name and that have no entry, each with the calls and addresses it was read from. A list for the editors of the entries; nothing creates an entry from it. |
| `sources.json` | One row per site: when it was last read, whether it let itself be read, how many calls its lists said they had and how many were read. |
| `overrides.json` | Corrections by a reviewer, each with its reason (`why`): a link to an entry that the rules missed or got wrong (`venue`), a journal's name (`venue_name`), a kind, a call taken out on request (`remove`), two addresses that are one call (`same_call`). The only file here that is edited by hand. |

## What a record holds

```json
{
  "id": "philevents-000000",
  "title": "Slow Reasons - Special Issue of Example Review",
  "kind": "special-issue",
  "class": "entry-call",
  "venue": "example-review",
  "venue_rule": "marker",
  "venue_name": "Example Review",
  "organizer": null,
  "series": null,
  "deadline": "2027-01-19",
  "previous_deadlines": [{"deadline": "2027-01-05", "replaced": "2027-01-02"}],
  "extended": true,
  "status": "open",
  "topics": ["Epistemology"],
  "official_url": "https://example.org/calls/slow-reasons",
  "sources": [
    {"site": "philevents", "role": "aggregator", "url": "https://philevents.org/event/show/000000",
     "listing": "publication", "deadline": "2027-01-19", "first_seen": "2026-12-22", "read": "2027-01-02"}
  ]
}
```

| Field | Meaning |
|---|---|
| `title` | The title as the site writes it, without the label in front ("CFP:", "Call for papers:", "Deadline extended:") and without the names of editors. |
| `kind` | `special-issue`, `journal-call` (a journal's call that is not a special issue), `publication` (a call for texts whose kind the title does not tell), `book`, `prize`, `summer-school`, `workshop`, `conference`, `other`. Read from words in the title unless the site states it; a rule of thumb. |
| `class` | `entry-call` or `standalone`, as above. |
| `venue`, `venue_rule` | The entry's file name, and how the link was made: `field`, `marker`, `title`, `series` or `override` (see "Link to an entry"). `null` for a standalone call. |
| `venue_name` | The journal's name: the entry's title for a linked call, else the name as read from the call. `venue_rule` then says how it was read: `field` (the site has a field for it), `marker`, `journal-word`, `issue-number` or `override`. |
| `organizer`, `series` | The institution or society that hosts an event, and the series it belongs to. Never a person. |
| `deadline` | The submission deadline. `null` when the site gives none. |
| `previous_deadlines`, `extended` | Deadlines this call had before, with the date the change was read. `extended` is true when the deadline moved later, or the title says it was extended. |
| `status` | `open`, `expired` or `undated`, on the date in `as_of`. An expired call is kept, not deleted. |
| `topics` | Topic areas in the site's own words. |
| `event` | For events: `start`, `end`, `city`, `country`, `mode` (`in-person`, `online`, `hybrid`). Present only where the site gives them. |
| `official_url` | The call's own page: the organizer's or publisher's page when it was read, else the address an aggregator gives for it (not read by this project). |
| `sources` | Every address the call was read from: the site, its `role` (`organizer`, `publisher`, `aggregator`), the deadline that page showed, the first and the latest date it was read. |
| `note` | Optional. One line, at most 160 characters, in our own words. |

## What is recorded and what is not

Recorded: the facts in the table above, and the address of every page read.

Not recorded: the text of an announcement, in whole or in part (PhilEvents'
terms say announcements belong to those who submitted them and may not be
reproduced without permission); and people: contacts, organizers, editors,
keynote speakers. A title that ends in "edited by ..." is stored without that
part, and a row that shows an address where its title should be is stored as
"Untitled call". A person who is the subject of a call (a conference on a
philosopher's work, a prize that bears a name) is part of its title and stays. The validator (`skills/journal-atlas/scripts/validate_calls.py`, run in
CI) rejects unknown fields, fields for people or for text, any value holding an
e-mail address or an "@name" handle, and a title too long to be a title.

A record says that a call was announced, and where. It is not a recommendation:
an aggregator carries whatever is posted to it, and nothing here judges the
event or the journal behind a call. The one thing a parser sets aside is a row
that contradicts itself (on WikiCFP, an event dated before its own deadline);
`sources.json` counts those as `set_aside`.

## One call, one record

A listing joins an existing record when

1. the record already has the listing's address. The same page read again is
   the same call: a new deadline replaces the old one, the old one goes to
   `previous_deadlines`, and no second record appears; or
2. the titles are equal after normalization (case, accents, punctuation and the
   label in front ignored), the names (organizer, series, journal) do not
   contradict each other, and the deadlines are equal or at most 90 days apart.
   A title shorter than 12 characters after normalization joins only when a
   name is shared.

A record that several sites list keeps every address in `sources`.

Which site is believed: a record's deadline, title and names come from the
most authoritative source that states them: the organizer's own page, then the
publisher's page, then an aggregator. An aggregator is a lead. As soon as the
organizer's or publisher's page of a call has been read, its facts overrule
the aggregator's row, also when the aggregator is read again later.

The rule never guesses, so it misses real matches: two sites that word a title
differently, or one site that lists a call twice under two titles. The command
prints such pairs when they share a deadline and one title contains the other,
or when they give the same address for the call's own page; a reviewer who
finds them to be one call adds the two addresses to `same_call` in
`overrides.json`. The same series in two different years is two calls: the
deadlines are more than 90 days apart.

## Link to an entry

Where a site has a field for the journal, that name decides (`field`), and the
title is not consulted. Most sites have no such field; the journal is in the
title, and a call is linked to an entry only where the title names a venue:

- `marker`: the entry's name stands next to "special issue (of / in / for)",
  "topical collection (in / of)", "thematic issue" or "SI";
- `title`: the whole title is the entry's name, or, for names of two words or
  more, one part of the title between separators is;
- `series`: for an event, its series or its title equals the name of a
  conference entry;
- `override`: a reviewer set it in `overrides.json`.

A one-word name (*Mind*, *Ethics*, *Analysis*) is accepted only by the marker
rule: as a plain word in a title it is nearly always the subject. Two entries
that fit one title equally well give no link.

Where the title names a journal that has no entry, the name goes to
`venue-candidates.json` with `found_by`: `marker` as above; `journal-word` (a
part of the title that calls itself a journal, review, yearbook, Zeitschrift,
revista ...), the weakest; `issue-number` (a name followed by the number of an
issue). These names are guesses for a person to check before any entry is
written ([how entries are added](../../CONTRIBUTING.md)). Student journals, new
journals and publishers' series are in the list as they were found. A call
whose title does not say which journal it belongs to is in neither list; it
stays a `standalone` call of kind `publication`.

## Sources

| Site | Role | Field | How it is read | Status |
|---|---|---|---|---|
| [PhilEvents](https://philevents.org) | aggregator | philosophy | The two lists of calls (`/publicationCfps`, `/conferenceCfps`) and each call's page. No feed was found on the pages read. `robots.txt` disallows only `/ajax/`, which is never asked for | read, 2026-12-22 |
| [WikiCFP](http://www.wikicfp.com) | aggregator | the categories listed in `cfp/sources/wikicfp.py` | Each category's list down to its row "Expired CFPs", and each open call's page. The site answers on http only. `robots.txt` disallows nothing for this reader and sets `Crawl-delay: 5`; the site's data page asks for at most one query every five seconds. Licensed CC BY-SA 3.0 | read, 2026-12-22 |

First read, 2026-12-22: the two lists named 347 calls (114 publication, 233
event) and all 347 were read, with 345 requests five seconds apart and no page
refused. They became 343 records: one call was listed twice under the same
title and three more pairs were joined by a reviewer in `overrides.json`. 13
records are linked to 10 entries; 59 name a journal that has no entry (51
journals in `venue-candidates.json`, with 64 names of conference series beside
them). Every record has a deadline. Not found on the site: subject headings for
36 records, the call's own address for 120, the organizer for 2 of the 232
events, city and country for 8 of them.

WikiCFP, first read 2026-12-22: seven category lists and 36 call pages, 44
requests five seconds apart, none refused. Of the 36 open calls listed, 2
contradicted themselves and were set aside. Of the 34 kept, one was posted
twice and 4 were already here from PhilEvents (1 joined by the rule below, 3 by
a reviewer), so 29 records were added and 4 gained a second address. Every one
has a deadline, subject headings and the call's own address. The site has no
field for an organizer or a journal; of the 28 events, 4 have no place that
could be read. The dataset now holds 372 records: 13 linked to 10 entries, 61
naming a journal that has no entry (53 journals in `venue-candidates.json`).

The reader (`skills/journal-atlas/scripts/cfp/fetch.py`) asks `robots.txt`
first, waits at least 3 seconds between requests (5 by default, longer when
the site's `robots.txt` sets a longer `Crawl-delay`), and keeps
pages in a cache outside the repository (`~/.cache/journal-atlas/calls/`). Its
User-Agent is `journal-atlas-scripts`: no e-mail address and no person's name.

**A site that refuses automated reading is not read.** HTTP 401, 403 or 429, a
challenge page or a captcha ends the run for that site: no other client, no
headless or disguised browser, no archived copy. `sources.json` records the
site as `refused` with the reason, and the run goes on to the next site.

## Refresh

A run reads every list again and the page of each call that is new or whose
deadline changed on the list; a call's page already in the cache is reused for
30 days. The lists are a handful of requests, so the whole command is run
weekly: that re-reads the calls near their deadline every week, which is when
deadlines get extended. After a deadline passes, the call disappears from the
site's list and stays here as `expired`, with the last date it was read.

`as_of` goes stale between runs. The validator warns, and does not fail, when
calls marked open have passed their deadline since `as_of` and when the file is
more than 35 days old, because both happen without anybody changing a file.

```bash
python skills/journal-atlas/scripts/collect_calls.py            # read every site, rewrite the files
python skills/journal-atlas/scripts/collect_calls.py --dry-run  # read and print the summary only
python skills/journal-atlas/scripts/collect_calls.py --no-read  # no network: statuses, links, candidates
python skills/journal-atlas/scripts/validate_calls.py
```

## Adding a site

One site is one module in `skills/journal-atlas/scripts/cfp/sources/`, and
every module has the same face:

```python
NAME = "example"            # used in ids and in sources[].site
ROLE = "publisher"          # organizer | publisher | aggregator
HOME = "https://example.org"

def read(fetcher, today, details=True, known=None, report=None):
    """Yield one cfp.model.Listing per call."""
```

1. Check that the site answers a plain request and read its `robots.txt` and
   its terms. If it refuses, stop: add nothing that gets around it.
2. Write the module. Ask for pages only through `fetcher.get(url)`, so that
   robots, the pause and the cache apply. Fill the `Listing` with facts; leave
   out the announcement's text and every person. Prefer a feed or an API to
   pages where the site offers one.
3. Add the module to `SOURCES` in `cfp/sources/__init__.py` and a row to the
   table above.
4. Add tests beside `skills/journal-atlas/scripts/tests/test_calls.py` (a file
   of the site's own, like `test_calls_wikicfp.py`) with pages written by hand in the shape of the site's pages. Do not commit pages
   saved from the site.
5. Run `collect_calls.py`, look at the pairs it prints as possible duplicates
   and at the new candidates, and commit the three generated files.

Nothing else changes: the same-call rule, the link to entries and the
candidate list work on what the module yields.

## Entries and their evidence tables

An entry may still cite a call as evidence for what a venue asks for (the
"Special issue CFP (deadline YYYY-MM-DD)" source type in the template). That is
a citation inside the entry and stays there. This dataset is where the calls
themselves are kept and kept up to date.

## Corrections and removal

If a record is wrong, or you run a call and want it corrected or taken out, use
the form at
[journal-atlas.chroniclecore.com/contribute/](https://journal-atlas.chroniclecore.com/contribute/)
(choose "Something else"; no account needed) or open an issue or a pull request
on GitHub. A correction goes into `overrides.json` with its reason. A call that
is taken out is listed there with `"remove": true`, so that the next read of
the site does not add it back.

## Licence

The data is licensed CC BY-SA 4.0, like the rest of the knowledge base. The
scripts, the parsers included, are MIT.

Records with a `wikicfp` source draw on [WikiCFP](http://www.wikicfp.com),
which is licensed CC BY-SA 3.0; each keeps the address of its WikiCFP page in
`sources`. What is taken is the facts listed above, restated in this dataset's
fields, never the text of a call.
