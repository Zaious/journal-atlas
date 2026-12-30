"""Venue Radar: conferences in machine learning, neuroscience, health and control (CC BY 4.0).

It marks each date as confirmed on the organizer's page or as an estimate from
earlier years. Only confirmed dates are read. `gate_for` says which abstract has
to be in before a paper; an abstract without it stands alone. The ICORE and CCF
ranks in the same repository are not its own and are not read.
"""
from __future__ import annotations

import datetime as dt
import re

from .. import conferences as conf

NAME = "venue-radar"
LABEL = "Venue Radar"
ROLE = "aggregator"
HOME = "https://gon-uri.github.io/venue-radar/"
LICENCE = {"name": "CC BY 4.0", "url": "https://github.com/gon-uri/venue-radar/blob/main/CONTENT-LICENSE.md"}
REPOSITORY = "https://github.com/gon-uri/venue-radar"

# The types that a new author can answer: (what is due, the kind of track). Any other type is a
# proposal, a notice to authors or a step after acceptance. A paper for a workshop is left out:
# each workshop sets its own date.
TYPES = {
    "full_paper": ("paper", "regular"), "regular_paper": ("paper", "regular"), "journal_paper": ("paper", "side-format"),
    "abstract": ("abstract", "regular"), "extended_abstract": ("abstract", "regular"),
    "short_paper": ("paper", "side-format"), "special_session_paper": ("paper", "side-format"),
    "discussion_paper": ("paper", "side-format"), "resource_paper": ("paper", "side-format"),
    "poster": ("abstract", "side-format"), "late_abstract": ("abstract", "late-breaking"),
}
MEMBERS = re.compile(r"\bmembers only\b", re.I)  # not open to every author
FIELDS = (("biomed", ("Neuro", "Brain", "BCI", "Healthcare", "Biomedical", "Medical", "Clinical")),
          ("engineering", ("Control & Robotics", "Nonlinear Dynamics")))


def day_of(row: dict) -> tuple[dt.date, str] | None:
    """The last day, and the zone it is stated in ("AoE", "UTC+1")."""
    try:
        when = dt.datetime.fromisoformat(str(row.get("datetime") or ""))
    except ValueError:
        return None
    if row.get("time_precision") == "date" or when.utcoffset() is None:
        return when.date(), "unstated"
    hours = when.utcoffset().total_seconds() / 3600
    zone = "AoE" if hours == -12 else f"UTC{hours:+g}"
    return conf.last_day(when.strftime("%Y-%m-%d %H:%M"), zone), zone


def tracks_of(edition: dict) -> list[conf.Track]:
    sure = [d for d in edition.get("deadlines") or [] if (d.get("confidence") or edition.get("confidence")) == "confirmed" and day_of(d)]
    tracks = []
    for row in sure:
        label = row.get("label") or ""
        if row["type"] not in TYPES or row.get("gate_for") or MEMBERS.search(label):
            continue
        what, kind = TYPES[row["type"]]
        if kind == "regular":
            kind = conf.category(label)  # "Industry track extended abstracts"
        steps = [conf.Step(*day_of(r)[:1], w, day_of(r)[1], r.get("source_url"))
                 for r, w in [*((r, "abstract") for r in sure if r.get("gate_for") == row["type"]), (row, what)]]
        tracks.append(conf.Track(sorted(steps, key=lambda s: s.day), kind))
    return tracks


def area_of(topics: list[str]) -> str:
    """The first topic is the main one."""
    first = topics[0] if topics else ""
    return next((area for area, words in FIELDS if any(w in first for w in words)), "computing")


def edition_of(item: dict) -> conf.Edition:
    topics = list(item.get("topics") or [])
    sure = item.get("confidence") == "confirmed"  # said of the days and the place of the meeting
    place = str(item.get("location") or "")
    return conf.Edition(
        acronym=re.sub(r"\s*\(formerly [^)]*\)", "", item.get("short_title") or item["series"]), year=item["year"],
        tracks=tracks_of(item), name=item.get("title"), link=item.get("website"), area=area_of(topics), topics=topics,
        start=dt.date.fromisoformat(str(item["conference_start"])) if sure else None,
        end=dt.date.fromisoformat(str(item["conference_end"])) if sure else None,
        place=place if sure and not place.lower().startswith("to be") else None)


def read(fetcher, today: dt.date, details: bool = True, known=None, report: dict | None = None):
    root, _ = fetcher.checkout(REPOSITORY)
    listed = found = 0
    for item in conf.read_yaml(root / "data" / "conferences.yml") or []:
        listed += 1
        url = f"{REPOSITORY}/blob/main/data/conferences.yml#{item['id']}"
        if one := conf.listing(edition_of(item), NAME, url, today):
            one.key = item["id"]
            if one.mode is None and item.get("confidence") == "confirmed" and item.get("mode") in ("online", "hybrid"):
                one.mode = item["mode"]
            found += 1
            yield one
    if report is not None:
        report["editions"] = {"listed": listed, "read": found, "pages_not_read": 0}
