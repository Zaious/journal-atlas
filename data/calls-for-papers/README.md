# Calls for papers (first version)

Open calls: special issues, single rounds of a conference, workshops, summer
schools, prizes. Each call is a record of facts with the address it was read
from. Three sites that list calls are read: PhilEvents (philosophy, 2026-12-22), the Call for
Papers site of the University of Pennsylvania's Department of English
(2026-12-23, literature and the humanities) and the LINGUIST List (2026-12-23,
linguistics). Conferences of medicine, the sciences, engineering, economics and
computing come from three lists that people maintain by hand (2026-12-23):
[CONFERENCE-LISTS.md](CONFERENCE-LISTS.md). The special issues of Springer
journals that have an entry come from the publisher's own page for each journal
(2026-12-31), those of Taylor & Francis from the publisher's one list for all its journals
(2026-12-31), those of Elsevier, Wiley, Sage, Oxford, Cambridge, the APA, INFORMS, the Academy of Management and the American Accounting Association from pages that were read by hand
(`publisher-lists.json`, 2026-12-31 to 2027-01-02), and a few calls that no list has were read by hand
(`by-hand.json`). A call is here only when something shows who is behind it: the rule is under "What gets in".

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

Calls of venues without an entry are kept too, when they meet the rule below. A
`standalone` call is a notice with an end date: it gets no entry, it is not
scored and it is never ranked (`fit_score.py` and the site's ranking do not read
this folder). When the venue behind a standalone call gets an entry later,
`collect_calls.py --no-read` turns the call into an `entry-call`.

**Special issues that somebody read on a journal's own pages are not in this folder**, except those
of the publishers above. Their lists have one form for all journals and are read again as a whole, so
what an entry says about the same call is then not shown a second time: the same title, or the same
date and most of the words of the shorter title.
For all other journals the entries record them, and `query_calls.py` cuts them into one item per call
([`cfp/official.py`](../../skills/journal-atlas/scripts/cfp/official.py)) each time
it runs, with the fees, the length limit and the rule on text written with AI
that the same entry holds. Nothing of that is stored a second time. A row that
cannot be cut without guessing is shown as the entry has it. Where a call asks for another length than the journal, the row says so
(`Title (1 June 2027; 3,000–4,000 words)`), and the call is shown with that limit.

## Files

| File | What it holds |
|---|---|
| `calls.json` | The calls, one record each. Written by `skills/journal-atlas/scripts/collect_calls.py`; never edited by hand. `as_of` is the date of the run that wrote it. |
| `venue-candidates.json` | Journals and conference series that calls name and that have no entry, each with the calls and addresses it was read from, and for a journal what the ISSN spine holds under that name (`verification`). A list for the editors of the entries; nothing creates an entry from it. |
| `sources.json` | One row per site: when it was last read, whether it let itself be read, how many calls its lists said they had and how many were read. |
| `publisher-lists.json` | The open calls that nine publishers list for journals with an entry, read by hand: most of the sites answer only a browser, and the others have no common form for their calls. For each publisher the address of the list, the day it was read and the calls, with the entry (`venue`), the title, the address, the date the paper is due and, where there is one, the earlier date for an abstract or a proposal. A call added on a later day has that day as its own `read`. A list is replaced as a whole when somebody reads it again; a call that is no longer in it has closed. The own page of each call is read too: a list has one date and does not say that abstracts were due before, or that only the papers of one conference are taken. Such calls are left out. Requests for guest editors ("call for special issue proposals") are left out, and so are calls without a date. Where two calls stand on one page, `#` and words of the title are added to the address of the second. |
| `by-hand.json` | Calls that no list read here has, read by a person or an agent on the page in `url`. Edited by hand. Being in this file is no evidence: the rule under "What gets in" decides as for any other call. |
| `overrides.json` | Corrections by a reviewer, each with its reason (`why`): a link to an entry that the rules missed or got wrong (`venue`), a journal's name (`venue_name`), a kind, a call taken out (`remove`: on request, because the listing asks for no contribution, because it is a journal's standing invitation and no call that closes, or because a new paper cannot enter: the abstracts were due before, or only invited authors or the papers of one conference are taken; with the entry and the `title`, so that a test can see that the entry does not give it as open), a date read on the call's own page (`deadline`, for as long as the source gives `deadline_was`; with it `submit`, `extended`, `paper` for the date of the paper after an abstract, and `gives` where the page has a second date), two addresses that are one call (`same_call`), the ISSN of a journal whose name alone does not single it out (`venues`), a page of the host institution that announces the call (`host_page`, with the date it was `read`), a host of an institution that the registry does not give (`institution_hosts`). Edited by hand. |
| `outcomes.json` | What becomes of the papers a conference accepts, for calls whose conference has no entry: one record per call, by its `id`, with the pages it was read on and the date. The lists do not say it, so a person or an agent reads the conference's own page. Edited by hand; `collect_calls.py --no-read` copies it into `calls.json` (`outcome`). An `id` belongs to one edition, so a record ends with it. |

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
| `deadline` | The first date an author has to meet. Where the site gives an earlier deadline for abstracts in a field of its own, that one; else the submission deadline. `null` when the site gives none, or while the call is on hold (`note` says why). |
| `previous_deadlines`, `extended` | Deadlines this call had before, with the date the change was read. `extended` is true when the deadline moved later, or the title says it was extended. |
| `status` | `open`, `expired` or `undated`, on the date in `as_of`. An expired call is kept, not deleted. |
| `submit` | What is due: `abstract`, `paper` (with or without an abstract due before it) or `late`; absent or `null` where the source does not say. For conferences from the three lists see [CONFERENCE-LISTS.md](CONFERENCE-LISTS.md); for the other sites it is read from the text of the call. |
| `outcome` | What becomes of an accepted paper of the main round (not of posters, demos or workshops), read on the conference's own page. `results` has one or more types, each with the place (`where`): `journal` (every accepted paper of that route is an article of a journal), `proceedings`, `abstracts` (only abstracts are published), `selected` (some papers are invited or recommended to a journal or volume afterwards and reviewed again); or alone `none` (nothing is published) or `unstated` (the page was read and does not say). `pages` and `read` say where and when. **Absent means that nobody has looked**, not that nothing is published. A conference with an entry has it in the entry's row "Where accepted papers appear". |
| `dates` | For conferences from the three lists every date of the edition, for other calls the deadline and, where the text gives one, the date of the paper after it: with what is due (`for`), whether it is the main round (`track`), the time zone in the list's words (`unstated` stays `unstated`) and the conference's page that states it. |
| `area` | `biomed`, `engineering` (with the natural sciences and mathematics), `computing`, `humanities-social`, `business-economics`, `education` or `multidisciplinary`; from the source, not from the title. |
| `topics` | Topic areas in the site's own words. |
| `event` | For events: `start`, `end`, `city`, `country`, `mode` (`in-person`, `online`, `hybrid`). Present only where the site gives them. |
| `official_url` | The call's own page: the organizer's or publisher's page when it was read, else the address an aggregator gives for it (not read by this project). |
| `verification` | What the call rests on: `status` is `entry` or `evidence`, with what was found (`signals`; `spine` says why a journal was not found there when the address still showed something). See "What gets in" and "What could be checked about the venue". |
| `sources` | Every address the call was read from: the site, its `role` (`organizer`, `publisher`, `aggregator`), the deadline that page shows in its field for it, the first and the latest date it was read. `read_as` is there where that is not the date to go by: the date used instead, or `null` while the call is on hold. |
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
that contradicts itself (an event dated before its own deadline);
`sources.json` counts those as `set_aside`.

## What gets in

A call is written to `calls.json` when at least one of these holds:

1. its venue has an entry in Journal Atlas;
2. it names a journal that JUFO or the Norwegian Register puts at level 1 or
   above;
3. its own address, or a page a reviewer found, is on a site of a university or
   school, or of a society in `references/societies/`;
4. PhilEvents lists it and names a host that is an institution of the Research
   Organization Registry. Such a record keeps the signal `listed-host`: it is
   what the listing says, and the host's own site was not seen;
5. it is a conference on one of the three [lists kept by hand](CONFERENCE-LISTS.md),
   with the address of its own page. The signal is `curated-list`: it says which
   list has it, not that this project checked it.

These are not enough, alone or together: a journal's name in OpenAlex, a listing
in DOAJ, a zone of the CAS partition, a level of `0` or `X` in a register, a host
that a site other than PhilEvents names. OpenAlex gathers whatever is published
under an ISSN, so a name there says that a journal exists and no more.

A call that meets none of the five is not in the dataset, not even folded away.
That is not a finding against it: a sound workshop with a page on a site of its
own is left out too. The collector prints how many it left out, and the
validator refuses a record that meets none. The rule is one file,
[`cfp/publish.py`](../../skills/journal-atlas/scripts/cfp/publish.py). On
2026-12-23 it kept 230 of the 343 calls read from PhilEvents.

## What could be checked about the venue

Anybody can post a call, so every record says what could be checked about the
venue behind it. The checks only find and record; which findings are enough is
the rule above. `verification.status` takes one of three values while a run is
under way, and only the first two are written.

| `status` | Meaning | What the record carries |
|---|---|---|
| `entry` | The call belongs to a venue that has an entry (`class: "entry-call"`) | Nothing more. The entry holds the facts |
| `evidence` | No entry, and a check below found something | `signals`: what was found, as the source gives it |
| `unverified` | Nothing was found, or nothing could be checked. Not written to the dataset | `reason`: which of the two, in one line |

`unverified` means only that these checks found nothing. Many sound venues end
there: a new journal, a journal OpenAlex does not index under that name, a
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
2026-12-14, the 282 records were: 14 `entry`, 268 `evidence`.

- Of the 268, 44 name a journal at level 1 or above in a register. 90 rest on an
  address: 75 on the address of the call's own page and 15 on a page of the host
  that a reviewer found. 134 rest on the listed host and nothing else.
- The host's site was searched by hand on 2026-12-23 for the calls that rested
  on the listed host. For the 134, no page that announces the event was found.
- 113 calls read from PhilEvents were left out: for 109 nothing was found, and 4
  name a journal that OpenAlex holds and no register puts at level 1.

**How this is meant to be shown.** Two kinds of record carry a label of their
own, because what they rest on was not read on the venue's own page:

- a journal found by its name alone (`matched_by: "name"`) is labelled as a
  match on the name only;
- a record whose only signals are `ror` signals on the basis `listed-host` is
  labelled as "host as named on the listing". A record with a `host-page`
  signal is not: a page of the institution was read.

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
the aggregator's row, also when the aggregator is read again later. Where two
aggregators give different dates, the record has the earliest that is still to
come, and each source keeps its own.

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
| [Call for Papers, University of Pennsylvania](https://call-for-papers.sas.upenn.edu) | aggregator | literature, the humanities | The list of all posts and the list of each of its 41 categories; not each call's page, which adds only a contact's address. `robots.txt` disallows only the site's own machinery and sets `Crawl-delay: 60`. No terms of use were found on the site. The site has no field for an address of the call's own, for the dates of an event or for its place | read, 2026-12-23 |
| [LINGUIST List](https://linguistlist.org) | aggregator | linguistics | The list of active calls for events (`/conf/search/?type=Call`), the feed of the last 20 calls of journals (`/issues/rss/calls`), and the issue page of each. `robots.txt` allows every path to a reader it does not name, shuts out training crawlers, and signals `search=yes, ai-train=no, use=reference`. The site's policies set no limit on reading | read, 2026-12-23 |
| [Conference Map](https://confmap.xiangzi34.com), [hci-deadlines](https://github.com/hci-deadlines/conf-database), [CCF Deadlines](https://ccfddl.com), [Venue Radar](https://gon-uri.github.io/venue-radar/) | aggregator | conferences: medicine, sciences, engineering, economics, social sciences; human-computer interaction; computer science | The files of their public GitHub repositories, one copy of each repository per run; not their web sites. See [CONFERENCE-LISTS.md](CONFERENCE-LISTS.md) | read, 2026-12-23 |

Not used, as of 2026-12-23:

| Site | Why |
|---|---|
| [WikiCFP](http://www.wikicfp.com) | It can be read, and was on 2026-12-23. Anybody can post there and posts are not checked before they appear; for most of the calls nothing showed who organizes them. Its parser stays in the repository and runs with `--dry-run` only; `sources.json` lists it as `not-used` |
| [EasyChair](https://easychair.org/cfp/) | Its terms of service (3.3) rule out access "through any automated means" |
| [Fabula](https://www.fabula.org/actualites/appels/) | Its `robots.txt` shuts out the readers of AI companies by name, under a heading that says all of them, and its content is licensed CC BY-NC-ND 2.0, which this dataset's licence does not fit |

First read, 2026-12-22: the two lists named 347 calls (114 publication, 233
event) and all 347 were read, with 345 requests five seconds apart and no page
refused. They became 343 calls: one was listed twice under the same title and
three more pairs were joined by a reviewer in `overrides.json`. 230 of them meet
the rule above. 13 are linked to 10 entries. PhilEvents has one field,
"Submission deadline", and none for abstracts. Organizers type into it, and for
some calls it holds the first day of the event, a later step or the wrong year.
Check the call's own page before relying on a deadline.

Pennsylvania, first read 2026-12-23: 290 list pages, one a minute, none refused.
Of 1,608 posts, 509 had a deadline that had not passed, and 8 of those call for
something else than papers (reviewers, reviews, staff, applicants, answers to a
survey). The site gives no address for a call, so what can show who is behind
one is the journal it names: 28 calls of journals at level 1 or above were
added, and 9 calls already here gained a second address. The other posts,
calls for anthologies of fiction and poetry among them, are not in the dataset.
A post's own page is read where the post names a journal or is in the dataset;
the other pages are not, because of the minute between requests.
The name field of a post holds a person as often as an institution: only a part
that is plainly an institution, a society or a journal is kept.

LINGUIST List, first read 2026-12-23: 27 list pages, the feed and 268 issue
pages, five seconds apart, none refused. Of the 268 calls (248 events, 20
journals) 7 have no date in the field "Call Deadline" and were left out, and 188
had a deadline that had passed. Of the 73 that were open, 24 meet the rule and
were added: 19 on the address of an institution, 4 on a register level, 1 with
an entry. A first sample of twenty, drawn at random from the open calls before
the rule was applied, matched its issue page in title, deadline, dates and town;
on the organizer's own page the deadline was the same for 9 and was not seen for
6, one site refused, and 4 have no address.

**The deadline field is compared with the text.** On PhilEvents and the
Pennsylvania site the text of the call is read for the dates it calls a deadline
(`skills/journal-atlas/scripts/cfp/wording.py`; nothing of the text is kept). A
call is put on hold, without a deadline and not shown, when

- the field shows a day on or after the start of the event and the text does not
  give that same day as the deadline;
- the text gives deadlines and the field's date is not one of them (the same day
  with another year counts as a slip in the text); or
- the text has abstracts due first and the field has the date of the paper.

A text in which no deadline was found does not put a call on hold by itself. A
date that was right before stays when only the field changes and the text still
names it. The run prints every call on hold; a reviewer reads it and gives the
date in `overrides.json`. On 2026-12-25 the rules held 29 of the calls in the
dataset, 23 from PhilEvents and 6 from the Pennsylvania site. All were read by
hand: 28 have a date from the call or the organizer's page, and 1, whose text
gives no deadline, stays on hold.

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
python skills/journal-atlas/scripts/collect_calls.py --no-read  # no network: reviewed dates, statuses, links, candidates, verification
python skills/journal-atlas/scripts/check_call_pages.py         # the own pages of new calls of Springer and Taylor & Francis
python skills/journal-atlas/scripts/validate_calls.py
```

`check_call_pages.py` prints the passages of a call's own page that name an
abstract due first, or a closed circle of authors. Read them, and write what is
wrong in the list into `overrides.json`. Many of them are harmless: an abstract
that is only welcome changes nothing.

The summary a run prints says how many calls were left out, and has a line that
counts the verification statuses and what the evidence rests on, and two lines that say which spine and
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
5. Look at who can post there and what shows who is behind a call. Where that
   is mostly nothing, give the reason in `NOT_USED` in `cfp/publish.py`.
6. Run `collect_calls.py`, look at the pairs it prints as possible duplicates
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

**Permission for humanity-agent.** The rights holder of Journal Atlas has agreed
that [humanity-agent](https://github.com/humanity-agent/humanity-agent) may
publish calls from this dataset under CC BY-SA 4.0 with "Journal Atlas" as the
only credit to this project. Anyone who reuses the calls from there may credit
them the same way. Agreed on 2 January 2027. For these calls, this replaces the
credit asked for in [LICENSE](../../LICENSE). It does not cover the conference
lists named below, which keep their own credits.

Conference dates come from Conference Map (CC BY 4.0), hci-deadlines (MIT),
CCF Deadlines (MIT) and Venue Radar (CC BY 4.0): [the credits and the licence texts](CONFERENCE-LISTS.md#credits-and-licences).

The `verification` signals restate facts from the sources of the ISSN spine:
[OpenAlex](https://openalex.org/) (CC0), [DOAJ](https://doaj.org/) (CC BY-SA
4.0), the Finnish Publication Forum, JUFO (CC BY 4.0), the Norwegian Register
for Scientific Journals, Series and Publishers (CC BY 4.0 / NLOD), and the CAS
journal partition, 2025 edition (zones recorded as facts). The spine's own
README lists where each is fetched from. A `ror` signal restates the id and the
name of a record of the [Research Organization Registry](https://ror.org)
(CC0).
