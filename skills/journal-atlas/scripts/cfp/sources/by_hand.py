"""Calls that a person or an agent read on the organizer's own page, because no list that is read here has them.

They stand in data/calls-for-papers/by-hand.json, each with the page and the day
it was read. This module turns them into listings like those of any other
source, so the same rules decide what gets in (cfp/publish.py): being added by
hand is no evidence for a call. `host_page` in overrides.json gives the page of
an institution that vouches for one whose own address says nothing.

Nothing is fetched. A date changes when somebody reads the page again and
corrects it in the file.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Iterator

from ..model import Listing

NAME = "by-hand"
LABEL = "Read by hand on the organizer's page"
ROLE = "organizer"
HOME = "https://github.com/Zaious/journal-atlas/blob/main/data/calls-for-papers/by-hand.json"
PATH = Path(__file__).resolve().parents[5] / "data" / "calls-for-papers" / "by-hand.json"

# field: whether an item must have it
FIELDS = {"id": True, "url": True, "title": True, "kind": True, "listing": True, "deadline": True, "read": True, "submit": False,
          "organizer": False, "series": False, "venue_name": False, "official_url": False, "role": False, "area": False, "topics": False,
          "event_start": False, "event_end": False, "city": False, "country": False, "mode": False}
_DATES = ("deadline", "read", "event_start", "event_end")


def read(fetcher, today: dt.date, details: bool = True, known=None, report: dict | None = None) -> Iterator[Listing]:
    items = json.loads(PATH.read_text(encoding="utf-8"))["calls"] if PATH.is_file() else []
    for item in items:
        facts = {f: v for f, v in item.items() if f != "id"}
        yield Listing(**{"site": NAME, "role": ROLE, "key": item["id"], **facts,
                         **{f: dt.date.fromisoformat(item[f]) for f in _DATES if item.get(f)}})
    if report is not None:
        report["calls"] = {"listed": len(items), "read": len(items), "pages_not_read": 0}
