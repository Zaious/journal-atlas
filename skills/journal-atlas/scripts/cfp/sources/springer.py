"""Springer Nature Link (https://link.springer.com): the open collections of every Springer journal that has an entry.

The publisher's own page, one for each journal: /journal/<number>/collections?filter=Open.
Read 2026-12-31: robots.txt allows /journal/*/collections*. The number is taken from
the row "URL" of the entry, so only journals with an entry are read and each call
belongs to that entry.

A card on the page gives the title, the address of the collection, whether it is
open and its submission deadline. "Ongoing" stands where there is no closing
date; those are counted and not kept, since the dataset holds calls with an end.
The first lines of the description also stand on the card. They are not read.

The site sets a cookie by way of a redirect; fetch.py says how that is read.
"""
from __future__ import annotations

import datetime as dt
import html
import re
from pathlib import Path
from typing import Iterator

from ..fetch import FetchError, Fetcher
from ..model import Listing

NAME = "springer"
LABEL = "Springer Nature Link"
ROLE = "publisher"
HOME = "https://link.springer.com"
JOURNALS = Path(__file__).resolve().parents[3] / "references" / "journals"
MAX_AGE_DAYS = 6.0  # a weekly run reads every journal again
MAX_PAGES = 5       # of one journal; none had a second page on the first read, with up to 50 collections

_URL_ROW = re.compile(r"^\|\s*\*\*URL\*\*\s*\|[^|\n]*springer\.com/journal/(\d+)", re.M)
_TITLE = re.compile(r"^# (.+?)\s*$", re.M)
_CARD = re.compile(r'<article class="app-card-collection">(.*?)</article>', re.S)
_LINK = re.compile(r'<a class="app-card-collection__heading-link" href="(/collections/([a-z]+))"[^>]*>(.*?)</a>', re.S)
_MONTHS = {name: i for i, name in enumerate(
    "January February March April May June July August September October November December".split(), 1)}


def _text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def _field(card: str, name: str) -> str | None:
    m = re.search(rf"<dt>\s*{name}\s*</dt>\s*<dd>(.*?)</dd>", card, re.S)
    return _text(m.group(1)) if m else None


def _date(text: str | None) -> dt.date | None:
    m = re.fullmatch(r"(\d{1,2}) ([A-Z][a-z]+) (\d{4})", text or "")
    try:
        return dt.date(int(m.group(3)), _MONTHS[m.group(2)], int(m.group(1))) if m else None
    except (KeyError, ValueError):
        return None


def journals(root: Path) -> list[tuple[str, str]]:
    """[(number, the entry's title)] of the entries whose own address is a Springer journal."""
    found = {}
    for path in sorted(root.rglob("*.md")):
        content = path.read_text(encoding="utf-8")
        number, title = _URL_ROW.search(content), _TITLE.search(content)
        if number and title:
            found.setdefault(number.group(1), title.group(1))
    return sorted(found.items(), key=lambda item: int(item[0]))


def parse(page: str, journal: str) -> tuple[list[Listing], int]:
    """(the open collections with a deadline, how many are open and have none)."""
    rows, ongoing = [], 0
    for card in _CARD.findall(page):
        link = _LINK.search(card)
        if not link or _field(card, "Submission status") != "Open":
            continue
        deadline = _date(_field(card, "Submission deadline"))
        if deadline is None:
            ongoing += 1
            continue
        rows.append(Listing(site=NAME, role=ROLE, key=link.group(2), url=HOME + link.group(1), title=_text(link.group(3)).rstrip(". "),
                            listing="publication", deadline=deadline, venue_name=journal, kind="special-issue", submit="paper"))
    return rows, ongoing


def read(fetcher: Fetcher, today: dt.date, details: bool = True, known: dict[str, str | None] | None = None,
         report: dict | None = None) -> Iterator[Listing]:
    seen: set[str] = set()  # two journals can share a collection: it stays with the first
    count = {"listed": 0, "read": 0, "pages_not_read": 0, "no_closing_date": 0}
    for number, journal in journals(JOURNALS):
        for n in range(1, MAX_PAGES + 1):
            address = f"{HOME}/journal/{number}/collections?filter=Open" + (f"&page={n}" if n > 1 else "")
            try:
                page = fetcher.get(address, MAX_AGE_DAYS)
            except FetchError:
                count["pages_not_read"] += 1
                break
            rows, ongoing = parse(page, journal)
            count["listed"] += len(rows) + ongoing
            count["no_closing_date"] += ongoing
            for row in rows:
                if row.deadline >= today and row.key not in seen:
                    seen.add(row.key)
                    count["read"] += 1
                    yield row
            if not re.search(rf"[?&](?:amp;)?page={n + 1}\b", page):
                break
    if report is not None:
        report["collections"] = count
