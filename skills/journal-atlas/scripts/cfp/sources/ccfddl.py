"""ccf-deadlines: conferences in computer science (MIT licence).

The list also holds conferences without any rating. Only those are read that
the China Computer Federation puts in class A, B or C, or CORE in A*, A or B.
"""
from __future__ import annotations

import datetime as dt

from .. import conferences as conf

NAME = "ccfddl"
LABEL = "CCF Deadlines"
ROLE = "aggregator"
HOME = "https://ccfddl.com"
LICENCE = {"name": "MIT", "url": "https://github.com/ccfddl/ccf-deadlines/blob/main/LICENSE"}
REPOSITORY = "https://github.com/ccfddl/ccf-deadlines"

CCF, CORE = {"A", "B", "C"}, {"A*", "A", "B"}
SUBJECTS = {
    "AI": "Artificial Intelligence", "CG": "Computer Graphics and Multimedia", "CT": "Computing Theory",
    "DB": "Databases, Data Mining and Information Retrieval", "DS": "Computer Architecture, Parallel Computing and Storage",
    "HI": "Human-Computer Interaction and Ubiquitous Computing", "MX": "Interdisciplinary Computing",
    "NW": "Computer Networks", "SC": "Network and Information Security", "SE": "Software Engineering and Programming Languages",
}


def rated(page: dict) -> bool:
    rank = page.get("rank") or {}
    return rank.get("ccf") in CCF or rank.get("core") in CORE


def tracks_of(edition: dict) -> list[conf.Track]:
    tracks = []
    zone = edition.get("timezone")
    for row in edition.get("timeline") or []:
        comment = str(row.get("comment") or "")
        paper = conf.last_day(row.get("deadline"), zone)
        if paper is None or conf.NOT_NEW.search(comment):
            continue
        steps = [conf.Step(paper, "paper", zone)]
        abstract = conf.last_day(row.get("abstract_deadline"), zone)
        if abstract and not conf._SOFT.search(comment):
            steps.insert(0, conf.Step(abstract, "abstract", zone))
        tracks.append(conf.Track(steps, conf.category(comment), bool(conf.TENTATIVE.search(comment))))
    return tracks


def read(fetcher, today: dt.date, details: bool = True, known=None, report: dict | None = None):
    root, _ = fetcher.checkout(REPOSITORY)
    listed = found = unrated = 0
    for path in sorted((root / "conference").glob("*/*.yml")):
        for page in conf.read_yaml(path) or []:
            for item in page.get("confs") or []:
                listed += 1
                start, end = conf.event_dates(item.get("date"))
                edition = conf.Edition(
                    acronym=page["title"], year=item["year"], tracks=tracks_of(item), name=page.get("description"),
                    link=item.get("link"), area="computing", topics=[SUBJECTS[page["sub"]]] if page.get("sub") in SUBJECTS else [],
                    start=start, end=end, place=item.get("place"))
                url = f"{REPOSITORY}/blob/main/conference/{path.parent.name}/{path.name}#{item['year']}"
                one = conf.listing(edition, NAME, url, today)
                if one and not rated(page):
                    unrated += 1
                elif one:
                    found += 1
                    yield one
    if report is not None:
        report["editions"] = {"listed": listed, "read": found, "pages_not_read": 0, "set_aside": unrated}
