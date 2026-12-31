"""What a parser returns, the record the dataset keeps, and the same-call rule.

A parser returns `Listing` objects: one call as one site shows it, facts only.
`Dataset.add` turns listings into records. A record is one call, however many
sites list it.

Same-call rule. A listing belongs to an existing record when
  1. the record already has this listing's address (the same page read again:
     a changed deadline is an extension of the same call, never a second call); or
  2. the normalized titles are equal, the names (organizer, series, venue) do
     not contradict each other, and the deadlines are equal or at most
     WINDOW_DAYS apart. Titles shorter than MIN_TITLE_KEY characters after
     normalization ("Call for papers") join only when a name is shared.
Anything else is a new record. The rule never guesses: two sites that word a
title differently stay two records until overrides.json joins them.

Which site is believed. Every source has a role: the organizer's own page, the
publisher's page, or an aggregator. A record's deadline and names come from
the most authoritative source that states them; an aggregator is a lead, and
its listing is overruled as soon as the organizer's or publisher's page is read.
Where two sources of one rank disagree, the record has the earliest date that is
still to come: an author who meets it is in time by either. The other source
keeps its own date beside it.

The date a source gives and the date used. `deadline` of a source is what its
field shows. Where that is not the date to go by, `read_as` says which is: the
date in the text of the call, or the one a reviewer read (overrides.json). It is
null while the call is on hold: the field cannot be right, and nobody has
looked yet. A call with no other source is then undated and not shown.

Never stored: the text of an announcement, and people (contacts, organizers,
editors). `clean_title` cuts "edited by ..." from a title for that reason.
"""
from __future__ import annotations

import datetime as dt
import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .publish import CURATED

KINDS = ("special-issue", "journal-call", "publication", "book", "prize",
         "summer-school", "workshop", "conference", "other")
ROLES = ("organizer", "publisher", "aggregator")  # most authoritative first
MODES = ("in-person", "online", "hybrid")
LISTINGS = ("publication", "event")
CLASSES = ("entry-call", "standalone")
STATUSES = ("open", "expired", "undated")
WINDOW_DAYS = 90
MIN_TITLE_KEY = 12

TRANSLIT = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ß": "ss", "ł": "l", "Ł": "L",
                          "đ": "d", "Đ": "D", "þ": "th", "Þ": "Th", "ı": "i", "œ": "oe", "Œ": "OE"})


def fold(s: str) -> str:
    """Lower case, no accents."""
    s = unicodedata.normalize("NFKD", s.translate(TRANSLIT))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _words(s: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", fold(s).replace("&", " and ")).split())


# ---------- titles ----------

_LABEL = re.compile(
    r"^\s*(?:(?:cfp|cfa)\b\s*[:\-–—|]?"
    r"|(?:final call|(?:open )?call for (?:papers|abstracts|applications|submissions|proposals|contributions|chapters)"
    r"|deadline extended|extended deadline|new deadline|reminder)\s*[:\-–—|]+)\s*", re.I)
_TAIL_LABEL = re.compile(r"[\s_\-–—|:]+(?:cfp|cfa)\s*$", re.I)
# Editors are people, and people are not recorded.
_EDITORS = re.compile(r"[\s,;(\[–—-]*\b(?:(?:guest[- ])?edited\s+by|eds?\.\s+by|guest\s+editors?\b)\s*:?.*$", re.I | re.S)
UNTITLED = "Untitled call"
_EXTENDED = re.compile(r"deadline\s+(?:has\s+been\s+)?extended|extended\s+deadline|new\s+deadline|deadline\s+extension", re.I)


def clean_title(title: str) -> str:
    """The title without the label a site puts in front ("CFP:", "Call for
    papers -", "Deadline extended:") and without the names of editors."""
    s = " ".join(title.split())
    while True:
        cut = _LABEL.sub("", s, count=1)
        if cut == s or not cut:
            break
        s = cut
    s = _EDITORS.sub("", s)
    s = _TAIL_LABEL.sub("", s)
    s = s.strip(" \t-–—|:,;_") or " ".join(title.split())
    # Some rows carry an address where the title should be. It is no title, and
    # the address of a call often spells out its editors.
    return UNTITLED if re.fullmatch(r"(?:https?://|www\.)\S+", s, re.I) else s


def says_extended(title: str) -> bool:
    return bool(_EXTENDED.search(title))


_NO_TITLE = re.compile(r"^(?:final |open )?(?:cfp|cfa|call for \w+|untitled call)$")


def title_key(title: str) -> str:
    """The title for comparison; empty when it is nothing but "Call for papers"."""
    key = _words(clean_title(title))
    return "" if _NO_TITLE.match(key) else key


def name_key(name: str | None) -> str:
    return re.sub(r"^the ", "", _words(name or ""))


_TRACKING = re.compile(r"^(?:utm_\w+|srsltid|fbclid|gclid|mc_cid|mc_eid)$")


def clean_url(url: str) -> str:
    """The address without the parameters that only track who followed a link."""
    parts = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not _TRACKING.match(k)])
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


# ---------- kinds ----------

_KIND_RULES = [
    ("prize", r"\b(?:prize|award|essay (?:competition|contest))\b"),
    ("summer-school", r"\b(?:summer|winter|spring|autumn|fall) (?:school|institute)\b"),
    ("special-issue", r"\b(?:special (?:issue|section)|topical collection|thematic issue|themed issue|numero special)\b"),
    ("book", r"\b(?:edited (?:volume|collection)|book (?:proposal|series|chapters?)|handbook|companion|anthology|chapters?|(?<!new )series)\b"),
    ("workshop", r"\b(?:workshop|seminar|masterclass|reading group)\b"),
    ("conference", r"\b(?:conference|congress|symposium|colloquium|meeting|convention)\b"),
]
JOURNAL_WORDS = {"journal", "review", "quarterly", "yearbook", "zeitschrift", "revista", "rivista",
                 "revue", "jahrbuch", "annals", "bulletin"}
_EVENT_KINDS = {"prize", "summer-school", "workshop", "conference"}


def classify(title: str, listing: str) -> str:
    """The kind of call, from words in the title. A rule of thumb: the kind a
    site states in a field of its own always wins over this."""
    words = _words(clean_title(title))
    if listing != "event" and re.search(r"\bSI\b", title) and not re.search(_KIND_RULES[0][1], words):
        return "special-issue"  # "SI" in capitals; "si" is a word in Spanish and Italian
    for kind, pattern in _KIND_RULES:
        if listing == "event" and kind not in _EVENT_KINDS:
            continue
        if re.search(pattern, words):
            return kind
    if listing == "event":
        return "conference"
    return "journal-call" if JOURNAL_WORDS & set(words.split()) else "publication"


# ---------- what a parser returns ----------


@dataclass
class Listing:
    """One call as one site shows it. Facts only; no text of the announcement."""
    site: str                 # the parser's name
    role: str                 # organizer | publisher | aggregator
    key: str                  # the site's own id for the call
    url: str                  # the page that was read
    title: str                # as the site writes it
    listing: str              # publication | event
    deadline: dt.date | None
    topics: list[str] = field(default_factory=list)
    organizer: str | None = None     # an institution or a society, never a person
    series: str | None = None        # the recurring series, where the site names one
    venue_name: str | None = None    # the journal, where the site has a field for it
    kind: str | None = None          # where the site states it
    official_url: str | None = None  # the call's own page, as the site links it
    event_start: dt.date | None = None
    event_end: dt.date | None = None
    city: str | None = None
    country: str | None = None
    mode: str | None = None          # in-person | online | hybrid
    area: str | None = None          # one of conferences.AREAS
    submit: str | None = None        # one of conferences.SUBMITS
    note: str | None = None          # one line of ours, never the site's text
    dates: list[dict] = field(default_factory=list)  # every date of the edition (conferences.py)
    gives: dt.date | None = None     # what the site's field shows, where `deadline` is another date
    held: str | None = None          # why the field is not to be used; `deadline` is then None
    stated: list[dt.date] = field(default_factory=list)  # the dates that the text of a held call names
    read: dt.date | None = None      # the day the page was read, where that is not the day of the run
    checked: bool = True             # False: the call's own page was not read this time, so the field was not compared with the text


# ---------- records ----------


def _iso(d: dt.date | None) -> str | None:
    return d.isoformat() if d else None


def _rank(role: str) -> int:
    return ROLES.index(role)


def status_of(record: dict, as_of: dt.date) -> str:
    if not record.get("deadline"):
        return "undated"
    return "open" if dt.date.fromisoformat(record["deadline"]) >= as_of else "expired"


def date_used(source: dict) -> str | None:
    """The date to go by from this source; None while it is on hold or gives none."""
    return source["read_as"] if "read_as" in source else source["deadline"]


def stated_venue(record: dict) -> str | None:
    """The journal's name as the most authoritative source states it in a field of its own."""
    named = [s for s in record["sources"] if s.get("venue_name")]
    return min(named, key=lambda s: _rank(s["role"]))["venue_name"] if named else None


def _names(record: dict) -> set[str]:
    names = [record.get("organizer"), record.get("series"), record.get("venue_name")]
    names += [s.get("venue_name") for s in record["sources"]]
    return {k for k in map(name_key, names) if k}


def _shared(a: set[str], b: set[str]) -> bool:
    """Equal, or one name is the other with more in front or behind
    ("University of X" and "Department of Philosophy, University of X")."""
    for x in a:
        for y in b:
            short, long_ = sorted((x, y), key=len)
            if short == long_ or (len(short.split()) >= 2 and f" {short} " in f" {long_} "):
                return True
    return False


def _edition_key(title: str) -> str:
    return re.sub(r"^(?:(?:acm|ieee|cvf) )+", "", title_key(title))


def same_edition(record: dict, listing: Listing) -> bool:
    """One edition of one conference on two of the lists: the acronym and the
    year, and the first day or the host of its own site. The acronym alone is
    not enough: ESOC is a congress of chemists and one of stroke physicians."""
    if any(s["site"] == listing.site for s in record["sources"]) or _edition_key(record["title"]) != _edition_key(listing.title):
        return False
    mine, theirs = (urlsplit(u or "").netloc.removeprefix("www.") for u in (record.get("official_url"), listing.official_url))
    start = (record.get("event") or {}).get("start")
    return bool((mine and mine == theirs) or (start and start == _iso(listing.event_start)))


def _place(site: str) -> int:
    return CURATED.index(site) if site in CURATED else 0


def _own_page(record: dict, listing: Listing) -> bool:
    """One of the two was read on the call's own page, and the other gives that address for it."""
    first_hand = ("organizer", "publisher")
    if listing.role in first_hand and record.get("official_url") == listing.url:
        return True
    return bool(listing.official_url) and clean_url(listing.official_url) in {s["url"] for s in record["sources"] if s["role"] in first_hand}


def same_call(record: dict, listing: Listing) -> bool:
    if _own_page(record, listing):
        return True
    if listing.site in CURATED and any(s["site"] in CURATED for s in record["sources"]):
        return same_edition(record, listing)
    key = title_key(listing.title)
    if title_key(record["title"]) != key:
        return False
    mine = _names(record)
    theirs = {k for k in (name_key(listing.organizer), name_key(listing.series), name_key(listing.venue_name)) if k}
    named = bool(mine and theirs and _shared(mine, theirs))
    if mine and theirs and not named:
        return False
    if len(key) < MIN_TITLE_KEY and not named:
        return False
    if not record.get("deadline") or not listing.deadline:
        return named
    return abs((dt.date.fromisoformat(record["deadline"]) - listing.deadline).days) <= WINDOW_DAYS


class Dataset:
    """The records, and how a listing joins them."""

    def __init__(self, records: list[dict] | None = None, same: list[list[str]] | None = None,
                 corrections: list[dict] | None = None):
        self.records = list(records or [])
        self._by_url = {s["url"]: r for r in self.records for s in r["sources"]}
        # Addresses a reviewer declared to be one call (overrides.json).
        self._group = {url: tuple(group) for group in (same or []) for url in group}
        # Dates that a reviewer read on the call's own page (overrides.json).
        self.corrections = {c["url"]: c for c in corrections or [] if c.get("deadline")}
        self.stats = {"listings": 0, "new": 0, "seen_again": 0, "joined": 0, "deadline_changed": 0}
        for group in same or []:
            self._join_declared(group)

    def _join_declared(self, urls: list[str]) -> None:
        """Records already in the file that a reviewer has since declared one call."""
        found = list({id(r): r for r in (self._by_url.get(u) for u in urls) if r}.values())
        if len(found) < 2:
            return
        keep = min(found, key=self.records.index)
        for other in found:
            if other is keep:
                continue
            keep["sources"].extend(other["sources"])
            keep["topics"].extend(t for t in other["topics"] if t not in keep["topics"])
            keep["extended"] = keep["extended"] or other["extended"]
            for name in ("organizer", "series", "deadline", "official_url", "event"):
                if not keep.get(name) and other.get(name):
                    keep[name] = other[name]
            if other.get("previous_deadlines"):
                keep.setdefault("previous_deadlines", []).extend(other["previous_deadlines"])
            self.records.remove(other)
            for s in other["sources"]:
                self._by_url[s["url"]] = keep

    def _find(self, listing: Listing) -> tuple[dict | None, str]:
        if listing.url in self._by_url:
            return self._by_url[listing.url], "seen_again"
        for other in self._group.get(listing.url, ()):
            if other in self._by_url:
                return self._by_url[other], "joined"
        for record in self.records:
            if same_call(record, listing):
                return record, "joined"
        return None, "new"

    def add(self, listing: Listing, today: dt.date) -> dict:
        self.stats["listings"] += 1
        record, how = self._find(listing)
        self.stats[how] += 1
        if record is None:
            record = {
                "id": f"{listing.site}-{listing.key}",
                "title": clean_title(listing.title),
                "kind": listing.kind or classify(listing.title, listing.listing),
                "class": "standalone", "venue": None, "venue_name": None,
                "organizer": None, "series": None,
                "deadline": None, "extended": False, "status": "undated",
                "topics": [], "official_url": None, "sources": [],
            }
            self.records.append(record)
        self._apply(record, listing, today)
        self._by_url[listing.url] = record
        return record

    def _apply(self, record: dict, listing: Listing, today: dt.date) -> None:
        day = (listing.read or today).isoformat()
        source = next((s for s in record["sources"] if s["url"] == listing.url), None)
        if source is None:
            source = {"site": listing.site, "role": listing.role, "url": listing.url, "listing": listing.listing,
                      "deadline": None, "first_seen": day, "read": day}
            record["sources"].append(source)
        source["read"] = max(day, source["first_seen"])
        before = source["deadline"]
        seen_before = not listing.checked and before and before == _iso(listing.deadline)     # nothing new: what was read then stands
        if (listing.deadline or listing.held) and not seen_before:
            source["deadline"] = _iso(listing.gives or listing.deadline)
            source.pop("read_as", None)
            if listing.held:
                # The date used so far stands while the text still names it.
                source["read_as"] = record["deadline"] if record["deadline"] in [_iso(d) for d in listing.stated] else None
            elif source["deadline"] != _iso(listing.deadline):
                source["read_as"] = _iso(listing.deadline)
        fixed = self.corrections.get(source["url"], {})
        moved = source["deadline"] != before and (source["deadline"], before) != (fixed.get("deadline_was"), fixed.get("gives"))
        correction = self._correct(source)

        best = min(_rank(s["role"]) for s in record["sources"])
        leads = _rank(listing.role) <= best  # this listing is as authoritative as any the record has

        top = self._settle(record, today, listing.dates, moved=moved)
        on_hold = top is None and listing.held
        if (top is source or on_hold) and not seen_before:
            record.pop("note", None)
            if on_hold or listing.note:
                record["note"] = listing.held if on_hold else listing.note
            if listing.dates and listing.site in CURATED:
                record.update(area=listing.area, submit=listing.submit, dates=listing.dates)
                if listing.official_url:
                    record["official_url"] = clean_url(listing.official_url)  # the page that states this date
            elif listing.deadline or listing.held:
                for name, value in (("submit", listing.submit), ("dates", listing.dates)):
                    if value:
                        record[name] = value
                    else:
                        record.pop(name, None)
        elif listing.submit and record.get("submit") in (None, listing.submit):
            record["submit"] = listing.submit
            if not record.get("dates") and listing.dates and listing.dates[0]["date"] == record["deadline"]:
                record["dates"] = listing.dates
        if correction and top is source:
            self._reviewed(record, correction)
        if listing.area and not record.get("area"):
            record["area"] = listing.area
        if says_extended(listing.title):
            record["extended"] = True

        # The title is the most authoritative source's; among equals, the first one read.
        if min(record["sources"], key=lambda s: _rank(s["role"])) is source:
            record["title"] = clean_title(listing.title)
        if leads and listing.kind:
            record["kind"] = listing.kind
        if listing.venue_name:  # kept with the source that states it; collect_calls.py links from there
            source["venue_name"] = " ".join(listing.venue_name.split())
        # Like the title: among equals, the first one read. A second list may shorten a host's name.
        first = min(record["sources"], key=lambda s: _rank(s["role"])) is source
        for name in ("organizer", "series"):
            value = getattr(listing, name)
            if value and (first or not record[name]):
                record[name] = " ".join(value.split())
        for topic in listing.topics:
            if topic not in record["topics"]:
                record["topics"].append(topic)

        # The call's own page: the organizer's or publisher's page that was read,
        # else the address an aggregator gives for it.
        if listing.role in ("organizer", "publisher"):
            if leads or not record["official_url"]:
                record["official_url"] = listing.url
        elif listing.official_url and not record["official_url"]:
            own = clean_url(listing.official_url)
            # An address on the aggregator itself is another listing, not the call's own page.
            if urlsplit(own).netloc.removeprefix("www.") != urlsplit(listing.url).netloc.removeprefix("www."):
                record["official_url"] = own

        event = dict(record.get("event") or {})
        for name, value in (("start", _iso(listing.event_start)), ("end", _iso(listing.event_end)),
                            ("city", listing.city), ("country", listing.country), ("mode", listing.mode)):
            if value and (leads or not event.get(name)):
                event[name] = value
        if event:
            record["event"] = {k: event[k] for k in ("start", "end", "city", "country", "mode") if k in event}

    def _correct(self, source: dict) -> dict | None:
        """Use the date a reviewer read, for as long as the source gives the one
        it replaces: a correction ends by itself when the source changes its date."""
        correction = self.corrections.get(source["url"])
        if not correction or not source["deadline"] or source["deadline"] not in (correction["deadline_was"], correction.get("gives")):
            return None
        source["deadline"] = correction.get("gives", source["deadline"])
        source.pop("read_as", None)
        if source["deadline"] != correction["deadline"]:
            source["read_as"] = correction["deadline"]
        return correction

    @staticmethod
    def _reviewed(record: dict, correction: dict) -> None:
        """What else the reviewer read; and the new date in the list of dates."""
        if correction.get("extended"):
            record["extended"] = True
        if correction.get("submit"):
            record["submit"] = correction["submit"]
        dates, new = record.get("dates"), correction["deadline"]
        if dates and new not in {d["date"] for d in dates}:
            dates = [{**d, "date": new} if d["date"] == correction["deadline_was"] else d for d in dates]
            record["dates"] = sorted(dates, key=lambda d: d["date"])
            if new not in {d["date"] for d in dates}:
                del record["dates"]     # they belonged to the date that was wrong
        due, paper = correction.get("submit"), correction.get("paper")
        if paper or (due in ("abstract", "paper") and not record.get("dates")):
            record["submit"] = "paper" if paper else due
            record["dates"] = [{"date": new, "for": "abstract" if paper else due, "track": "regular"}]
            if paper:
                record["dates"].append({"date": paper, "for": "paper", "track": "regular"})

    def _settle(self, record: dict, today: dt.date, dates: list[dict] = (), moved: bool = True) -> dict | None:
        """Set the record's deadline from its sources and return the one it comes
        from: the most authoritative, and among equals the earliest still to
        come. `moved` says that a source changed its date; without it, another
        date is a better reading of the same source and not an extension."""
        dated = [s for s in record["sources"] if date_used(s)]
        if not dated:
            if any("read_as" in s for s in record["sources"]):
                record["deadline"] = None
            return None
        now = today.isoformat()
        rank = min((_rank(s["role"]), _place(s["site"])) for s in dated)
        equal = [s for s in dated if (_rank(s["role"]), _place(s["site"])) == rank]
        ahead = [s for s in equal if date_used(s) >= now]
        top = min(ahead, key=date_used) if ahead else max(equal, key=date_used)
        old, new = record["deadline"], date_used(top)
        next_round = any(d["date"] == old for d in dates)   # of the same edition: not a later date for the same round
        if old and new != old and moved and not next_round:
            record.setdefault("previous_deadlines", []).append({"deadline": old, "replaced": now})
            self.stats["deadline_changed"] += 1
            if new > old:
                record["extended"] = True
        record["deadline"] = new
        return top

    def correct(self, today: dt.date) -> None:
        """Apply the reviewers' dates to the records in the file, without a read."""
        for url in self.corrections:
            record = self._by_url.get(url)
            source = next((s for s in record["sources"] if s["url"] == url), None) if record else None
            if source and (correction := self._correct(source)):
                on_hold = not record["deadline"]
                if self._settle(record, today, moved=False) is source:
                    if on_hold:
                        record.pop("note", None)
                    self._reviewed(record, correction)

    def finish(self, as_of: dt.date) -> list[dict]:
        """Set every record's status for `as_of` and return them in file order."""
        for record in self.records:
            record["status"] = status_of(record, as_of)
            if earlier := [p for p in record.pop("previous_deadlines", []) if p["deadline"] != record["deadline"]]:
                record["previous_deadlines"] = earlier
        self.records.sort(key=lambda r: (r["deadline"] or "9999", r["id"]))
        return self.records


FIELD_ORDER = ("id", "title", "kind", "class", "venue", "venue_rule", "venue_name", "organizer", "series",
               "deadline", "previous_deadlines", "extended", "status", "submit", "outcome", "dates", "area", "topics", "event", "official_url",
               "verification", "sources", "note")


def ordered(record: dict) -> dict:
    return {k: record[k] for k in FIELD_ORDER if k in record}
