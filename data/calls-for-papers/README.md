# Calls for papers (first version)

Open calls: special issues, single rounds of a conference, workshops, summer
schools, prizes. Each call is a record of facts with the address it was read
from. Four sites are read: PhilEvents (philosophy, 2026-12-22), WikiCFP
(2026-12-23, its categories for the fields the entries cover: philosophy,
psychology, human-computer interaction, education, management and economics,
law, politics and society, medicine and health, the humanities, information
science, artificial intelligence), the Call for Papers site of the
University of Pennsylvania's Department of English (2026-12-23, literature and
the humanities) and the LINGUIST List (2026-12-23, linguistics).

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
| `venue-candidates.json` | Journals and conference series that calls name and that have no entry, each with the calls and addresses it was read from, and for a journal what the ISSN spine holds under that name (`verification`). A list for the editors of the entries; nothing creates an entry from it. |
| `sources.json` | One row per site: when it was last read, whether it let itself be read, how many calls its lists said they had and how many were read. |
| `overrides.json` | Corrections by a reviewer, each with its reason (`why`): a link to an entry that the rules missed or got wrong (`venue`), a journal's name (`venue_name`), a kind, a call taken out on request (`remove`), two addresses that are one call (`same_call`), the ISSN of a journal whose name alone does not single it out (`venues`), a page of the host institution that announces the call (`host_page`, with the date it was `read`), a host of an institution that the registry does not give (`institution_hosts`). The only file here that is edited by hand. |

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
  "verification": {"status": "entry"},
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
| `deadline` | The first date an author has to meet. Where the site gives an earlier deadline for abstracts in a field of its own, that one; else the submission deadline. `null` when the site gives none. |
| `previous_deadlines`, `extended` | Deadlines this call had before, with the date the change was read. `extended` is true when the deadline moved later, or the title says it was extended. |
| `status` | `open`, `expired` or `undated`, on the date in `as_of`. An expired call is kept, not deleted. |
| `topics` | Topic areas in the site's own words. |
| `event` | For events: `start`, `end`, `city`, `country`, `mode` (`in-person`, `online`, `hybrid`). Present only where the site gives them. |
| `official_url` | The call's own page: the organizer's or publisher's page when it was read, else the address an aggregator gives for it (not read by this project). |
| `verification` | What could be checked about the venue behind the call: `status` is `entry`, `evidence` or `unverified`, with what was found (`signals`) or why nothing was (`reason`; `spine` where a journal was not found there and the address still showed something). See "What could be checked about the venue". |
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

## What could be checked about the venue

Anybody can post a call, so every record says what could be checked about the
venue behind it. This is not a blacklist and it passes no verdict: no record is
labelled doubtful, and none is left out. `verification.status` takes one of
three values.

| `status` | Meaning | What the record carries |
|---|---|---|
| `entry` | The call belongs to a venue that has an entry (`class: "entry-call"`) | Nothing more. The entry holds the facts |
| `evidence` | No entry, and a check below found something | `signals`: what was found, as the source gives it |
| `unverified` | Nothing was found, or nothing could be checked | `reason`: which of the two, in one line |

`unverified` means only that these checks found nothing. Many sound venues are
unverified: a new journal, a journal OpenAlex does not index under that name, a
society's meeting announced on the society's own site, a workshop with a page
on a site of its own.

Four things are checked, each against a list that is public: the journal a call
names, the series of an event, the address of the call's own page, and the host
that the listing names.

**A call that names a journal** (`special-issue`, `journal-call`) is looked up
in the ISSN spine, the local table that joins OpenAlex with DOAJ, JUFO, the
Norwegian Register and the CAS partition
([`scripts/spine/`](../../skills/journal-atlas/scripts/spine/README.md)). The
signals say which of them hold the journal and what level each gives it:

| `source` | What the signal says | Values |
|---|---|---|
| `openalex` | OpenAlex has a source record under this ISSN-L | `type`, as OpenAlex gives it: `journal` for every match by name |
| `doaj` | The journal is listed in DOAJ | (none) |
| `jufo` | The level in the Finnish Publication Forum | `level`: `0`, `1`, `2`, `3` |
| `norwegian-register` | The level in the Norwegian Register for Scientific Journals, Series and Publishers | `level`: `0`, `1`, `2`, `X` |
| `cas` | The zone of the journal's broad category in the CAS journal partition, 2025 edition (not updated since) | `zone`: `1` to `4` |

A level is copied as it stands, the lowest included, and nothing is added to
it. What a level means is for its source to say. A source that is missing from
the list does not hold the journal under that ISSN; that is all its absence
says.

```json
"verification": {
  "status": "evidence", "matched_by": "name", "issn_l": "1234-5678",
  "name": "Example Review", "publisher": "Example Press",
  "signals": [{"source": "openalex", "type": "journal"}, {"source": "doaj"},
              {"source": "jufo", "level": "1"}, {"source": "norwegian-register", "level": "1"}],
  "as_of": "2026-07-13"
}
```

`name` and `publisher` are OpenAlex's, and `as_of` is the date the spine was
built. `matched_by` says how the journal was found, because a call carries no
ISSN:

- `issn`: a reviewer gave the ISSN in `overrides.json` (`venues`, with where it
  was read).
- `name-and-address`: the full name matches, and the call's own address is on
  the same site as the homepage OpenAlex records for the journal.
- `name`: the full name matches, has two words or more, and one journal only in
  the spine bears it. This says that a journal of that name is in those
  sources. It does not say that the page which posted the call belongs to that
  journal: a call can borrow a journal's name.

A one-word name, or a name several journals share, is not matched on the name
alone; the record stays `unverified` with that reason until the address or a
reviewer's ISSN settles it. Names are compared whole, after the same
normalization as everywhere else in this dataset. Nothing is matched on a part
of a name.

**A call that names no journal** (a conference, a workshop, a summer school, a
prize) has no ISSN. Its `series` is looked up in the spine:

| `source` | What the signal says |
|---|---|
| `openalex`, `type: "conference"` | The call's `series` is a source of the type "conference" in the spine, under exactly that name. The record then carries the `publisher` OpenAlex gives for it |

**The address of the call's own page** (`official_url`) is checked for every
call, whether it names a journal or not:

| `source` | What the signal says |
|---|---|
| `address`, `kind: "academic-domain"` | The address is on a domain ending in `.edu`, `.edu.xx` or `.ac.xx` |
| `ror`, `basis: "address"` | The address is on a host that one institution of the institution list gives as its own (`domain`), or on a host below it. The signal names the institution (`id`, `name`) |
| `address`, `kind: "society-domain"` | The address is on the site of a society in [`references/societies/`](../../skills/journal-atlas/references/societies/), named in `society` |

An address signal says where the page is hosted. It does not say who runs the
event or the journal: a department, a student society and a member of staff can
all publish on a university's host.

**The host that the listing names** (`organizer`) is checked where a site has
such a field:

| `source` | What the signal says |
|---|---|
| `ror`, `basis: "listed-host"` | A part of the host's name as the listing gives it (`listed_as`) is the full name of one institution of the institution list |

This is the weakest of the checks, and the signal says which it is. It repeats
what the listing says. Whoever posts a call types the host in, and no page of
the institution was read to confirm it.

**A page of the host that a reviewer found** settles that. A reviewer searches
the institution's own site for the event and, where a page there announces it
(the same event, the same edition), gives the page's address and the date it
was read in `overrides.json` (`host_page`, `read`, and in `why` what the page
shows):

| `source` | What the signal says |
|---|---|
| `ror`, `basis: "host-page"` | The `page` a reviewer gave is on a host of one institution of the institution list (`domain`). The signal carries the page and the date it was `read` |

A page counts when it names this event, for this edition. A page for another
year, a page about the series, a news item that only mentions the event, a page
that could not be read (refused, or empty) and an address that carries a
person's name do not count, and the record keeps its `listed-host` signal. Not
finding a page says nothing against an event: many departments do not post
their conferences. This check is done by hand and is not part of a run; the
figures below say when it was last done.

```json
"verification": {
  "status": "evidence",
  "signals": [
    {"source": "address", "kind": "academic-domain", "host": "philosophy.example.edu"},
    {"source": "ror", "basis": "address", "id": "0abcdef12", "name": "Example University",
     "domain": "example.edu", "as_of": "2026-12-14"},
    {"source": "ror", "basis": "listed-host", "id": "0abcdef12", "name": "Example University",
     "listed_as": "Example University", "as_of": "2026-12-14"}
  ]
}
```

**The institution list** is cut from the data dump of the
[Research Organization Registry](https://ror.org) (ROR): the active records
whose types include "education", each with its ROR id, its names and the hosts
it gives as its own. `as_of` in a `ror` signal is the date of the dump. The
rules are narrow on purpose:

- Only "education". The registry also holds companies, publishers, funders and
  nonprofits, and being registered there says nothing about a conference that
  such an organization runs; those types are not used. A research institute or
  an academy of sciences that the registry files under another type is
  therefore not recognized, and neither is a learned society (societies are
  matched against `references/societies/` only).
- A host is an institution's own when the registry gives it in `domains`, or as
  a website with no path. An institution whose website is a page on a hosting
  service (`sites.example.com/a-school`) gives no host, so the other pages of
  that service match nothing.
- The registry does not give every host of an institution. A reviewer can add
  one in `overrides.json` (`institution_hosts`: the ROR id, the `host`, the
  `page` that shows it is the institution's, the date it was `read`, and `why`).
  It counts when a host the registry gives redirects to it, when it redirects
  to such a host, or when such a host is below it; a site that only looks like
  the institution's does not. A signal matched on an added host carries
  `host_from: "reviewer"`. A host the registry already gives is never
  reassigned: the run says so and leaves it.
- The address is matched on its host, then on each host above it, and the first
  one the list holds decides. A host that several institutions give (campuses
  of one university) is not matched.
- A listed host is cut at commas, brackets, "and", "at" and dashes; a part
  counts when it is, whole, a name of exactly one institution, in two words or
  more. Acronyms are not names, and a name several institutions bear is passed
  over ("Department of Philosophy, Western University" matches nothing: four
  institutions are called Western University).

A call that names a journal the spine does not hold, and whose address shows
something, is `evidence` on the address alone. It then says why the spine gave
nothing (`spine`, one of the reasons above), so the two are never confused:

```json
"verification": {
  "status": "evidence", "spine": "no journal of this name in the spine",
  "signals": [{"source": "ror", "basis": "address", "id": "0abcdef12", "name": "Example University",
               "domain": "example.edu", "as_of": "2026-12-14"}]
}
```

Not used as signals: the spine's retraction counts (they are joined to journals
by name and say nothing for or against a venue), the registry's records of
other types, and anything the title says about the event.

On 2026-12-23, with the spine built on 2026-07-13 and the ROR dump of
2026-12-14, the 1478 records were: 14 `entry`, 460 `evidence`, 1004 `unverified`.

- Of the 460, 115 name a journal found in the spine (83 by name, 32 by name and
  address). 99 rest on the address of the call's own page: 91 on an
  institution's host (4 of them on a host a reviewer added), 7 on the ending of
  the domain alone, 1 on the site of a society; 12 of the 99 name a journal the
  spine does not hold or does not single out. 15 rest on a page of the host
  that a reviewer found, and 231 on the listed host and nothing else.
- The host's site was searched by hand on 2026-12-23 for the 153 calls that
  then rested on the listed host: a page was accepted for 15 and set aside for
  4 (one refused reading, one came back empty, one was a news item, one address
  carried a person's name); nothing was found for 134, on 3 of which the site
  refused reading. Six of the 134 were checked again the same day because a
  host was missing from the registry's record of the institution: the own
  address of 4 is on a host that was then added, and nothing was found for the
  other 2.
- Of the 1004, 99 name a journal (87 names the spine does not hold, 6 one-word
  names, 6 names that several journals share) and 905 name none. Of those 905,
  632 have an address that showed nothing (a site of the event's own, a
  society, a hosting service) and 273 have none; 712 have no listed host, and 114
  have neither an address nor a listed host.
- Most of the unverified come from WikiCFP, which has no field for the host of
  an event: of the 603 records it added on 2026-12-23, 64 are `evidence` and
  539 `unverified`. The Pennsylvania site gives no address for a call, so its
  records can rest on a name alone: of the 439 it added, 149 are `evidence`
  (52 on the journal's name, 97 on the listed host, not searched by hand) and 290 `unverified`.
- No series was a conference source in the spine.

**How this is meant to be shown.** A page that lists calls shows the `entry`
and `evidence` records by default and keeps the `unverified` ones folded away
behind one control, on the same page, with their reason. They are not removed
and not marked as anything but unverified. Two kinds of `evidence` carry a
label of their own, because what they rest on was not read on the venue's own
page:

- a journal found by its name alone (`matched_by: "name"`) is labelled as a
  match on the name only, apart from the journals found by ISSN or by name and
  address;
- a record whose only signals are `ror` signals on the basis `listed-host` is
  labelled as "host as named on the listing". A record with a `host-page`
  signal is not: a page of the institution was read.

The website does not show calls yet; this is the rule for when it does.

**The spine and the institution list are not in the repository.** Both are
built locally: the spine is about 250 MB
([how](../../skills/journal-atlas/scripts/spine/README.md)), and the institution
list is about 5 MB, written by `build_institutions.py` in the same folder from
a ROR dump that was downloaded by hand. A run of `collect_calls.py` on a machine
that has them (`--spine`, `--institutions`; by default both are looked for in
`skills/journal-atlas/scripts/spine/`) checks every record again, the pages in
`overrides.json` included. A run without
one of them keeps what that list gave on an earlier run, for as long as the
record still names the same journal, address and host, and claims nothing new:
a new journal call gets the reason "the spine was not available", and a new
event that shows nothing gets "not checked in full". The domain endings and the
societies need neither list and are always checked. The validator checks the
shape of the field and that `status` is `entry` exactly for the calls linked to
an entry; it needs neither list.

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
| [WikiCFP](http://www.wikicfp.com) | aggregator | the categories listed in `cfp/sources/wikicfp.py` | Each category's list down to its row "Expired CFPs", and each open call's page. The site answers on http only. `robots.txt` disallows nothing for this reader and sets `Crawl-delay: 5`; the site's data page asks for at most one query every five seconds. Its terms set no limit on reading. Licensed CC BY-SA 3.0 | read, 2026-12-23 |
| [Call for Papers, University of Pennsylvania](https://call-for-papers.sas.upenn.edu) | aggregator | literature, the humanities | The list of all posts and the list of each of its 41 categories; not each call's page, which adds only a contact's address. `robots.txt` disallows only the site's own machinery and sets `Crawl-delay: 60`. No terms of use were found on the site. The site has no field for an address of the call's own, for the dates of an event or for its place | read, 2026-12-23 |
| [LINGUIST List](https://linguistlist.org) | aggregator | linguistics | The list of active calls for events (`/conf/search/?type=Call`), the feed of the last 20 calls of journals (`/issues/rss/calls`), and the issue page of each. `robots.txt` allows every path to a reader it does not name, shuts out training crawlers, and signals `search=yes, ai-train=no, use=reference`. The site's policies set no limit on reading | read, 2026-12-23 |

Looked at and not read, on 2026-12-23:

| Site | Why |
|---|---|
| [EasyChair](https://easychair.org/cfp/) | Its terms of service (3.3) rule out access "through any automated means" |
| [Fabula](https://www.fabula.org/actualites/appels/) | Its `robots.txt` shuts out the readers of AI companies by name, under a heading that says all of them, and its content is licensed CC BY-NC-ND 2.0, which this dataset's licence does not fit |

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
could be read. The dataset then held 372 records.

WikiCFP, more categories, 2026-12-23: 71 category lists and the page of every
open call in them, none refused. Of the 759 open calls listed, 16 contradicted
themselves and were set aside. Of the 743 kept, 44 were calls the dataset
already had, 96 were the same call posted more than once (same address, same
deadline, same dates), and 603 records were added: 520 conferences, 29
workshops, 44 calls of journals. By the site's subject headings, 380 of the 603
are about artificial intelligence, 70 education, 64 management and economics,
51 information, 48 the humanities and language, 27 medicine and health, 20 law,
politics and society, 20 communication; a call can be in several. The dataset
then held 975 records.

Pennsylvania, first read 2026-12-23: 290 list pages, one a minute, none
refused. Of 1,608 posts, 509 had a deadline that had not passed; 8 of those
call for something else than papers (reviewers, staff, applicants, answers to a
survey) and were left out. Of the 501 kept, 62 were joined to a call already
here or posted twice on the site (19 pairs of titles by a reviewer), and 439
records were added: 184 conferences and workshops, 109 calls of journals, 22 of
books, 4 prizes, and 120 whose title does not say what they are for. The name
field of a post holds a person as often as an institution: only a part that is
plainly an institution, a society or a journal is kept, and everything else is
dropped. Twenty of the 439, drawn at random, were
compared with their page on the site: title, deadline and the name kept matched
for all twenty. The site gives no address, so none was compared with the
organizer's own page.

LINGUIST List, first read 2026-12-23: 27 list pages, the feed and 268 issue
pages, five seconds apart, none refused. Of the 268 calls (248 events, 20
journals) 7 have no date in the field "Call Deadline" and were left out, and
188 had a deadline that had passed. Of the 73 kept, 9 were joined to a call
already here or posted twice, and 64 records were added: 40 conferences, 9
workshops, 15 calls of journals; 1 `entry`, 25 `evidence`, 38 `unverified`. Twenty
drawn at random were compared with their issue page: title, deadline, dates and
town matched for all twenty. On the organizer's own page the deadline was the
same for 9 and was not seen for 6; one site refused, and 4 have no address.

What WikiCFP says is what somebody typed there, and it is not always what the
organizer's page says. Twenty of the 603, drawn at random, were compared with
their WikiCFP page and with the organizer's own page on 2026-12-23. All twenty
matched WikiCFP in title, deadline, dates and address. On the organizer's page
the deadline was the same for 12; for 2 it was the later of two (the abstract
is due earlier); for 3 it was another date, by one day in one case; and for 3
no deadline could be read. Check the call's own page before relying on a
deadline.

Two dates on one call: a WikiCFP page may give a date for abstracts beside the
one for papers. Until 2026-12-23 the date for papers was stored. Since then
`deadline` is the first date an author has to meet, so 41 records moved to the
earlier date for abstracts, and 9 of them turned from open to expired. This is
a change of definition, not of the calls, so it is not in `previous_deadlines`.
Where the page dates the abstract after the paper, the date for papers stays.
PhilEvents has one field, "Submission deadline", and none for abstracts (347
pages looked at): an earlier date for abstracts that stands only in the
announcement's text is not read, so for such a call the stored date can be too
late (3 such calls were seen in those 347 pages).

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
deadlines get extended. The Pennsylvania site asks for a minute between
requests: a run that reads its categories again takes over four hours, so it is
read on its own (`--source upenn`), away from the others. After a deadline passes, the call disappears from the
site's list and stays here as `expired`, with the last date it was read.

`as_of` goes stale between runs. The validator warns, and does not fail, when
calls marked open have passed their deadline since `as_of` and when the file is
more than 35 days old, because both happen without anybody changing a file.

```bash
python skills/journal-atlas/scripts/collect_calls.py            # read every site, rewrite the files
python skills/journal-atlas/scripts/collect_calls.py --dry-run  # read and print the summary only
python skills/journal-atlas/scripts/collect_calls.py --no-read  # no network: statuses, links, candidates, verification
python skills/journal-atlas/scripts/validate_calls.py
```

Certificates are always verified. On a machine whose own list of root
certificates is out of date, `--ca-file path/to/roots.pem` names another one.

The summary a run prints has a line that counts the three verification
statuses and what the evidence rests on, and two lines that say which spine and
which institution list were read, or that none was found.

The institution list is rebuilt when a newer ROR dump is wanted (the registry
publishes its dumps at
[zenodo.org/communities/ror-data](https://zenodo.org/communities/ror-data)):

```bash
python skills/journal-atlas/scripts/spine/build_institutions.py path/to/vX.Y-YYYY-MM-DD-ror-data.zip
python skills/journal-atlas/scripts/collect_calls.py --no-read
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
whose content is licensed under the [Creative Commons Attribution-ShareAlike
3.0 License](https://creativecommons.org/licenses/by-sa/3.0/). It has been
adapted here: facts were selected and restated in this dataset's fields (dates,
places, names, headings), records of one call were joined, and the text of a
call is never taken. Each record keeps the address of its WikiCFP page in
`sources`.

The `verification` signals restate facts from the sources of the ISSN spine:
[OpenAlex](https://openalex.org/) (CC0), [DOAJ](https://doaj.org/) (CC BY-SA
4.0), the Finnish Publication Forum, JUFO (CC BY 4.0), the Norwegian Register
for Scientific Journals, Series and Publishers (CC BY 4.0 / NLOD), and the CAS
journal partition, 2025 edition (zones recorded as facts). The spine's own
README lists where each is fetched from. A `ror` signal restates the id and the
name of a record of the [Research Organization Registry](https://ror.org)
(CC0).
