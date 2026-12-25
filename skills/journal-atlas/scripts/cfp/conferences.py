"""Conference editions from lists that people maintain by hand in a public repository.

Three such lists are read (sources/conference_map.py, hci_deadlines.py,
ccfddl.py). Each has a file per conference with the dates of its editions and
the address of the conference's own page. The files are read, not the lists'
web sites. One edition ("ACS Fall 2027") becomes one listing.

Dates come in tracks. A track is what one submission has to pass, in order: an
abstract and, where the edition wants one, the paper after it. An edition can
have several: regular abstracts and late-breaking ones, or three rounds of
papers. A track is open while its first obligatory date is still to come: when
the abstract was due yesterday, the paper due next week is not open to a new
author. The edition's deadline is the first date of the first open track.

`submit` says what that track asks for:
  abstract  an abstract, a digest or a proposal; the list names no paper after it
  paper     a paper, whether or not an abstract is due before it
  late      the main track is over; what is left is late-breaking work,
            posters only, or another side format
  None      the list does not say

A date is the last whole day on which one can still submit. A cut-off at 00:00
is therefore the day before, and one at 11:59 UTC is the end of the day before
anywhere on earth (AoE), which is how those lists write AoE in UTC.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

from .model import Listing

AREAS = ("biomed", "engineering", "computing", "humanities-social", "business-economics", "education", "multidisciplinary")
SUBMITS = ("abstract", "paper", "late")
TRACKS = ("regular", "late-breaking", "side-format", "invited")
STEPS = ("abstract", "paper", "optional-paper")
PARTS = ("talk", "poster")

_LATE = re.compile(r"late\b|post-?deadline|developing topics", re.I)
_SIDE = re.compile(r"poster|industry|treo|interactive presentations|ongoing trials|clinical trials|p2s\b|medically challenging"
                   r"|presentation(?:-only| and poster)|virtual poster|in-person poster|auxiliary|one-page research posters", re.I)
# A date for one part of the meeting beside its main call: a day before it, a joint route through
# a journal, an earlier round for those who want an early answer, talks given online.
_ASIDE = re.compile(r"full papers? for the .*\bmini-conferences?\b|joint \S+ and \S+ papers|early[- ](?:decision|review)\b|virtual and\b.*\btalks\b", re.I)
_TALK = re.compile(r"(?:oral|in-person talks?|virtual)\b", re.I)
_INVITED = re.compile(r"invited\b(?! papers)", re.I)
# Not open to a new author: a second step for papers that were already reviewed elsewhere.
NOT_NEW = re.compile(r"\bcommitment\b|resubmissions? only|\bfast track\b|reviewed papers only", re.I)
TENTATIVE = re.compile(r"\btentative\b|\bprovisional\b|\bpreliminary\b|subject to change", re.I)
TENTATIVE_NOTE = "The list marks these dates as provisional."
_SOFT = re.compile(r"abstract submission is a soft deadline", re.I)


@dataclass
class Step:
    day: dt.date
    what: str                  # one of STEPS
    timezone: str | None = None
    page: str | None = None    # the conference's page that states this date
    part: str | None = None    # one of PARTS, where the date is for talks only or for posters only


@dataclass
class Track:
    steps: list[Step]
    kind: str = "regular"      # one of TRACKS
    tentative: bool = False    # the list says that the dates are not final

    @property
    def first(self) -> Step:
        return self.steps[0]

    def open_on(self, today: dt.date) -> bool:
        return self.kind != "invited" and self.first.day >= today


@dataclass
class Edition:
    acronym: str
    year: int
    tracks: list[Track]
    name: str | None = None         # the name in full
    organizer: str | None = None
    link: str | None = None
    area: str | None = None
    topics: list[str] = field(default_factory=list)
    start: dt.date | None = None
    end: dt.date | None = None
    place: str | None = None


def last_day(value, timezone: str | None) -> dt.date | None:
    """The last whole day before a cut-off; None for "TBD"."""
    m = re.match(r"(\d{4}-\d\d-\d\d)(?:[ T](\d\d):(\d\d))?", str(value or ""))
    if not m:
        return None
    day = dt.date.fromisoformat(m[1])
    clock = (m[2], m[3])
    utc = re.fullmatch(r"UTC(?:[+-]0+)?|GMT", (timezone or "").strip(), re.I)
    return day - dt.timedelta(days=1) if clock == ("00", "00") or (utc and clock == ("11", "59")) else day


def category(comment: str | None) -> str:
    """One of TRACKS, from the list's own words. Those words are not kept."""
    text = (comment or "").strip()
    if _INVITED.match(text):
        return "invited"
    if _LATE.match(text):
        return "late-breaking"
    return "side-format" if _SIDE.match(text) or _ASIDE.match(text) else "regular"


def part(comment: str | None) -> str | None:
    """"Oral abstracts" is for talks, "Poster abstracts" for posters; most dates are for both."""
    text = (comment or "").strip()
    poster = re.search(r"\bposters?\b", text, re.I)
    if _TALK.match(text):
        return None if poster and not re.match(r"virtual poster", text, re.I) else "poster" if poster else "talk"
    return "poster" if re.match(r"(?:in-person )?posters?\b", text, re.I) and not re.search(r"\btalks?\b|roundtables", text, re.I) else None


# ---------- dates and places of the event ----------

_MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def event_dates(text) -> tuple[dt.date | None, dt.date | None]:
    """"April 30-May 2, 2027" as two dates; (None, None) when it is written in another way."""
    m = re.fullmatch(r"([A-Z][a-z]+)\.? (\d{1,2})(?:\s*[-–]\s*(?:([A-Z][a-z]+)\.? )?(\d{1,2}))?, (\d{4})", str(text or "").strip())
    if not m:
        return None, None
    try:
        first, last = _MONTHS[m[1][:3].lower()], _MONTHS[(m[3] or m[1])[:3].lower()]
        start, end = dt.date(int(m[5]), first, int(m[2])), dt.date(int(m[5]), last, int(m[4] or m[2]))
    except (KeyError, ValueError):
        return None, None
    return (start, end) if start <= end else (None, None)


_COUNTRIES = {"usa": "United States", "united states": "United States", "uk": "United Kingdom",
              "the netherlands": "Netherlands", "republic of korea": "South Korea", "czechia": "Czech Republic"}
_WITH_STATES = {"United States", "Canada"}
_NATIONS = {"england", "scotland", "wales", "northern ireland", "bavaria"}
_CITY_STATES = {"Singapore"}


def where(place: str | None) -> tuple[str | None, str | None, str | None]:
    """(city, country, mode) of "Suntec Centre, Singapore", as far as the text gives them."""
    text = (place or "").strip()
    if not text or text.upper() == "TBD" or ";" in text:
        return None, None, None
    if re.fullmatch(r"online|virtual", text, re.I):
        return None, None, "online"
    mode = "hybrid" if re.search(r"/ ?online|\(hybrid\)", text, re.I) else None
    parts = [p.strip() for p in re.sub(r"/ ?online|\(hybrid\)", "", text, flags=re.I).split(",") if p.strip()]
    if len(parts) == 1:
        return None, _COUNTRIES.get(parts[0].lower(), parts[0]), mode
    if parts[-1].lower() in _NATIONS - {"bavaria"}:
        parts.append("UK")
    country = _COUNTRIES.get(parts[-1].lower(), parts[-1])
    state = len(parts) > 2 and (country in _WITH_STATES or parts[-2].lower() in _NATIONS)
    return None if country in _CITY_STATES else parts[-3 if state else -2], country, mode


# ---------- the listing ----------


def choose(tracks: list[Track], today: dt.date) -> Track | None:
    """The first open track, a regular one before any other."""
    live = [t for t in tracks if t.open_on(today)]
    return min(live, key=lambda t: (t.kind != "regular", t.first.day), default=None)


def submit_of(track: Track, tracks: list[Track], today: dt.date) -> str:
    if track.kind == "late-breaking":
        return "late"
    if track.kind == "side-format" and any(t.kind == "regular" and not t.open_on(today) for t in tracks):
        return "late"
    return "paper" if any(s.what == "paper" for s in track.steps) else "abstract"


def listing(edition: Edition, site: str, url: str, today: dt.date, unsure: bool = False) -> Listing | None:
    """The edition as a listing, or None when nothing in it is open. `unsure`:
    the list does not say whether an abstract or a paper is due."""
    track = choose(edition.tracks, today)
    if track is None:
        return None
    dates = []
    for t in edition.tracks:
        for step in t.steps:
            row = {"date": step.day.isoformat(), "for": None if unsure else step.what, "track": t.kind}
            row |= {k: v for k, v in (("timezone", step.timezone), ("page", date_page(step.page)), ("part", step.part)) if v}
            if row not in dates:
                dates.append(row)
    dates.sort(key=lambda r: (r["date"], r["track"], r["for"] or ""))
    city, country, mode = where(edition.place)
    title = edition.acronym if str(edition.year) in edition.acronym else f"{edition.acronym} {edition.year}"
    return Listing(
        site=site, role="aggregator", key="-".join(re.sub(r"[^a-z0-9]+", "-", part.lower()) for part in (*Path(url.split("#")[0]).with_suffix("").parts[-2:], str(edition.year))),
        url=url, title=title, listing="event", deadline=track.first.day, topics=edition.topics,
        organizer=edition.organizer, series=edition.name or edition.acronym, kind="conference",
        official_url=track.first.page or edition.link, event_start=edition.start, event_end=edition.end,
        city=city, country=country, mode=mode, area=edition.area,
        note=TENTATIVE_NOTE if track.tentative else None,
        submit=None if unsure else submit_of(track, edition.tracks, today), dates=dates)


def date_page(url: str | None) -> str | None:
    """The page that states a date, unless its address holds a document key: a
    scan for secrets takes that for a credential. The official page stays."""
    return None if url and "documentkey=" in url.lower() else url


def read_yaml(path: Path):
    import yaml  # only the three lists need it (requirements.txt)
    return yaml.safe_load(path.read_text(encoding="utf-8"))
