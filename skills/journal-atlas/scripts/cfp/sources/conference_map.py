"""Conference Map: conferences of medicine, the sciences, engineering, economics and the social sciences.

Data: CC BY 4.0 (disciplines/LICENSE.md in the repository). Its rule is that a
date comes from the conference's official page and is never estimated; every
date can name a page of its own, which is not always the edition's page.
"""
from __future__ import annotations

import datetime as dt
import re

from .. import conferences as conf

NAME = "conference-map"
LABEL = "Conference Map"
ROLE = "aggregator"
HOME = "https://confmap.xiangzi34.com"
LICENCE = {"name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/"}
REPOSITORY = "https://github.com/conference-map/conference-map"

AREA = {"medicine": "biomed", "life": "biomed", "engineering": "engineering", "physics": "engineering", "math": "engineering",
        "chemistry": "engineering", "earth": "engineering", "econ": "business-economics", "social": "humanities-social"}


def tracks_of(edition: dict) -> list[conf.Track]:
    """The tracks behind a flat list of dates. A paper due after the regular
    abstracts is the second step of the same track, not a second chance; so are
    extended abstracts after "initial" ones."""
    tracks: list[conf.Track] = []
    main: conf.Track | None = None
    main_initial = False
    for row in edition.get("timeline") or []:
        comment = str(row.get("comment") or "")
        paper = "deadline" in row
        zone = str(row.get("timezone") or edition.get("timezone") or "") or None
        day = conf.last_day(row.get("deadline") if paper else row.get("abstract_deadline"), zone)
        if day is None or conf.NOT_NEW.search(comment):
            continue
        optional = paper and comment.lower().startswith("optional")
        step = conf.Step(day, "optional-paper" if optional else "paper" if paper else "abstract", zone,
                         row.get("source") or edition.get("source"), conf.part(comment))
        kind = conf.category(comment)
        follows = main and day > main.first.day and kind != "invited" and (
            paper or (main_initial and re.match(r"extended abstracts", comment, re.I)))
        if follows:
            main.steps.append(step)
            continue
        track = conf.Track([step], kind, bool(conf.TENTATIVE.search(comment)))
        tracks.append(track)
        if main is None and not paper and kind == "regular":
            main, main_initial = track, comment.lower().startswith("initial")
    return tracks


def read(fetcher, today: dt.date, details: bool = True, known=None, report: dict | None = None):
    root, _ = fetcher.checkout(REPOSITORY)
    listed = found = 0
    for folder in sorted((root / "disciplines").iterdir()):
        if folder.name not in AREA:
            continue
        subs: dict = {}
        files = sorted(folder.glob("*.yml"))
        pages = [(path, conf.read_yaml(path)) for path in files]
        for _, page in pages:
            subs |= page.get("subs") or {}
        for path, page in pages:
            for item in page.get("confs") or []:
                listed += 1
                start, end = conf.event_dates(item.get("date"))
                edition = conf.Edition(
                    acronym=page["title"], year=item["year"], tracks=tracks_of(item), name=page.get("description"),
                    organizer=page.get("society"), link=item.get("link") or page.get("link"),
                    area="education" if page.get("sub") == "EDU" else AREA[folder.name],
                    topics=[subs[page["sub"]]["en"]] if page.get("sub") in subs else [],
                    start=start, end=end, place=item.get("place"))
                url = f"{REPOSITORY}/blob/main/disciplines/{folder.name}/{path.name}#{item['year']}"
                if one := conf.listing(edition, NAME, url, today):
                    found += 1
                    yield one
    if report is not None:
        report["editions"] = {"listed": listed, "read": found, "pages_not_read": 0}
