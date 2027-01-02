"""Publishers' own lists of open calls that were read by hand: most of their sites answer no script.

What was read stands in data/calls-for-papers/publisher-lists.json: for each
publisher the address of its list (or of its journals' pages), the day it was
read, and the open calls of the journals that have an entry. This module turns
them into listings like those of a list that is fetched. Nothing is fetched here.

A list is replaced as a whole when somebody reads it again: a call that is no
longer in it has closed or was withdrawn. `venue` is the file name of the
entry, so no name has to be compared.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Iterator

from ..model import Listing

PATH = Path(__file__).resolve().parents[5] / "data" / "calls-for-papers" / "publisher-lists.json"
JOURNALS = Path(__file__).resolve().parents[3] / "references" / "journals"
ROLE = "publisher"

# field of a call: whether it must be there. `abstract`: an abstract or a proposal has to be in by then, before the paper.
# `read`: the day this call was read, where it was added after the day of the list.
FIELDS = {"venue": True, "title": True, "url": True, "deadline": True, "abstract": False, "read": False}

_TITLE = re.compile(r"^# (.+?)\s*$", re.M)


def lists(path: Path | None = None) -> dict[str, dict]:
    path = path or PATH
    return {item["site"]: item for item in json.loads(path.read_text(encoding="utf-8"))["lists"]} if path.is_file() else {}


def key(call: dict) -> str:
    """The number of the call where the address has one, else the journal and the last part of the address."""
    number = re.search(r"/special-issue/(\d+)/", call["url"])
    last = re.sub(r"[^a-z0-9]+", "-", call["url"].split("?")[0].rstrip("/").rsplit("/", 1)[-1].lower()).strip("-")
    return number.group(1) if number else f"{call['venue']}-{last}"[:90].strip("-")


def titles(root: Path | None = None) -> dict[str, str]:
    found = {}
    for path in (root or JOURNALS).rglob("*.md"):
        title = _TITLE.search(path.read_text(encoding="utf-8"))
        if title:
            found[path.stem] = title.group(1)
    return found


class SavedList:
    """One publisher. Has what cfp/sources/__init__.py asks of a module."""

    ROLE = ROLE

    def __init__(self, name: str, label: str, home: str):
        self.NAME, self.LABEL, self.HOME = name, label, home

    def read(self, fetcher, today: dt.date, details: bool = True, known=None, report: dict | None = None) -> Iterator[Listing]:
        saved = lists().get(self.NAME, {"read": today.isoformat(), "calls": []})
        names, count = titles() if saved["calls"] else {}, 0
        for call in saved["calls"]:
            paper = dt.date.fromisoformat(call["deadline"])
            first = dt.date.fromisoformat(call["abstract"]) if call.get("abstract") else None
            if (first or paper) < today:
                continue
            count += 1
            yield Listing(
                site=self.NAME, role=ROLE, key=key(call),
                url=call["url"], title=call["title"], listing="publication", deadline=first or paper, venue_name=names.get(call["venue"], call["venue"]),
                kind="special-issue", submit="abstract" if first else "paper", read=dt.date.fromisoformat(call.get("read", saved["read"])),
                dates=[{"date": first.isoformat(), "for": "abstract", "track": "regular"}, {"date": paper.isoformat(), "for": "paper", "track": "regular"}] if first else [])
        if report is not None:
            report["calls"] = {"listed": len(saved["calls"]), "read": count, "pages_not_read": 0}
            report["read"] = saved["read"]


SITES = tuple(SavedList(*row) for row in (
    ("elsevier", "ScienceDirect (Elsevier)", "https://www.sciencedirect.com/browse/calls-for-papers"),
    ("wiley", "Wiley Online Library", "https://onlinelibrary.wiley.com"),
    ("sage", "Sage Journals", "https://journals.sagepub.com"),
    ("oxford", "Oxford Academic", "https://academic.oup.com"),
    ("cambridge", "Cambridge Core", "https://www.cambridge.org"),
    ("apa", "APA Journals", "https://www.apa.org/pubs/journals/resources/calls-for-papers"),
    ("informs", "INFORMS PubsOnLine", "https://pubsonline.informs.org"),
    ("aom", "Academy of Management", "https://www.aom.org/research/journals/"),
    ("aaa", "American Accounting Association", "https://aaahq.org/Research/Journals"),
))
