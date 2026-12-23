"""hci-deadlines: conferences in human-computer interaction, chosen by its maintainers (MIT licence).

A row is one round of one edition. A row with an abstract date and a second
date is a round of papers; a row with one date does not say what is due.
"""
from __future__ import annotations

import datetime as dt
import re

from .. import conferences as conf

NAME = "hci-deadlines"
LABEL = "hci-deadlines"
ROLE = "aggregator"
HOME = "https://github.com/hci-deadlines/conf-database"
LICENCE = {"name": "MIT", "url": "https://github.com/hci-deadlines/conf-database/blob/main/LICENSE"}
REPOSITORY = HOME


def read(fetcher, today: dt.date, details: bool = True, known=None, report: dict | None = None):
    root, _ = fetcher.checkout(REPOSITORY)
    listed = found = 0
    for path in sorted((root / "conferences").glob("*.yml")):
        editions: dict[tuple[str, int], list[dict]] = {}
        for row in conf.read_yaml(path) or []:
            listed += 1
            if conf.NOT_NEW.search(f"{row['title']} {row.get('note') or ''}"):
                continue
            name = re.sub(r"\s*\(Round \d\)", "", row["title"])
            editions.setdefault((name, row["year"]), []).append(row)
        for (name, year), rows in editions.items():
            tracks = []
            for row in rows:
                steps = [conf.Step(day, what, row.get("timezone"), row.get("link"))
                         for key, what in (("abstract_deadline", "abstract"), ("deadline", "paper"))
                         if (day := conf.last_day(row.get(key), row.get("timezone")))]
                if steps:
                    tracks.append(conf.Track(steps, tentative=bool(conf.TENTATIVE.search(str(row.get("note") or "")))))
            row = rows[-1]
            edition = conf.Edition(
                acronym=name, year=year, tracks=tracks, name=row.get("full_name"), link=row.get("link"), area="computing",
                topics=["Human-Computer Interaction"], start=row.get("start"), end=row.get("end"), place=row.get("place"))
            url = f"{REPOSITORY}/blob/main/conferences/{path.name}#{year}"
            if one := conf.listing(edition, NAME, url, today, unsure=not any(len(t.steps) > 1 for t in tracks)):
                found += 1
                yield one
    if report is not None:
        report["rounds"] = {"listed": listed, "read": found, "pages_not_read": 0}
