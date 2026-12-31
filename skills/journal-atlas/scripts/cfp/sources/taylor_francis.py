"""Taylor & Francis (https://callforpapers.taylorandfrancis.com): the open special issues and article collections of its journals that have an entry.

One list for all journals of the publisher, the one behind the search tool on its
Author Services pages. The site gives it as data, a hundred calls to a page, and
its robots.txt allows the address (read 2026-12-31; it asks for ten seconds
between requests, which fetch.py keeps).

The data also names the guest editors and the person who sent the call in, with
their addresses. Only the fields below are asked for, so none of that is fetched.

Each call has the publisher's code of its journal, and the address of the journal
in an entry holds the same code (tandfonline.com/journals/hihc20: HIHC). The
code is the link; names are not compared.

The site calls its second date the abstract deadline. It is the first date that
binds, so it is the deadline here and the manuscript's date is kept as the later one.
Where both are the same day there is no abstract to send in.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
from pathlib import Path
from typing import Iterator

from ..fetch import FetchError, Fetcher
from ..model import Listing

NAME = "taylor-francis"
LABEL = "Taylor & Francis"
ROLE = "publisher"
HOME = "https://callforpapers.taylorandfrancis.com"
JOURNALS = Path(__file__).resolve().parents[3] / "references" / "journals"
MAX_AGE_DAYS = 6.0
MAX_PAGES = 30  # of one kind; there were six of each on the first read
KINDS = ("special_issues", "article_collections")
_FIELDS = ("journal_select", "title", "deadline", "deadline2")

_URL_ROW = re.compile(r"^\|\s*\*\*URL\*\*\s*\|[^|\n]*tandfonline\.com/(?:journals|loi|toc|action/journalInformation\?journalCode=)/?([a-z]{4})\d\d", re.M)
_TITLE = re.compile(r"^# (.+?)\s*$", re.M)
_MONTHS = {name: i for i, name in enumerate(
    "January February March April May June July August September October November December".split(), 1)}


def address(kind: str, page: int) -> str:
    return f"{HOME}/wp-json/wp/v2/{kind}?_fields=link,{','.join(f'{kind}._{kind}_{f}' for f in _FIELDS)}&per_page=100&page={page}"


def _date(text: str | None) -> dt.date | None:
    m = re.fullmatch(r"(\d{1,2}) ([A-Z][a-z]+) (\d{4})", (text or "").strip())
    try:
        return dt.date(int(m.group(3)), _MONTHS[m.group(2)], int(m.group(1))) if m else None
    except (KeyError, ValueError):
        return None


def journals(root: Path) -> dict[str, str]:
    """{code: the entry's title}."""
    found = {}
    for path in sorted(root.rglob("*.md")):
        content = path.read_text(encoding="utf-8")
        code, title = _URL_ROW.search(content), _TITLE.search(content)
        if code and title:
            found.setdefault(code.group(1).upper(), title.group(1))
    return found


def parse(items: list[dict], kind: str, names: dict[str, str]) -> tuple[list[Listing], int]:
    """(the calls of journals with an entry, how many of those give no date)."""
    rows, undated = [], 0
    for item in items:
        facts = {f: " ".join(str((item.get(kind, {}).get(f"_{kind}_{f}") or [""])[0] or "").split()) for f in _FIELDS}
        journal = names.get(facts["journal_select"].upper())
        if not journal:
            continue
        paper, abstract = _date(facts["deadline"]), _date(facts["deadline2"])
        if paper is None:
            undated += 1
            continue
        first = abstract if abstract and abstract < paper else None
        title = html.unescape(re.sub(r"<[^>]+>", "", html.unescape(facts["title"]))).strip().rstrip(". ")
        rows.append(Listing(
            site=NAME, role=ROLE, key=item["link"].rstrip("/").rsplit("/", 1)[-1], url=item["link"], title=title, listing="publication",
            deadline=first or paper, venue_name=journal, kind="special-issue", submit="abstract" if first else "paper",
            dates=[{"date": first.isoformat(), "for": "abstract", "track": "regular"}, {"date": paper.isoformat(), "for": "paper", "track": "regular"}] if first else []))
    return rows, undated


def read(fetcher: Fetcher, today: dt.date, details: bool = True, known: dict[str, str | None] | None = None,
         report: dict | None = None) -> Iterator[Listing]:
    names = journals(JOURNALS)
    count = {"listed": 0, "read": 0, "pages_not_read": 0, "no_closing_date": 0}
    for kind in KINDS:
        for page in range(1, MAX_PAGES + 1):
            try:
                items = json.loads(fetcher.get(address(kind, page), MAX_AGE_DAYS))
            except (FetchError, ValueError):
                count["pages_not_read"] += 1
                break
            rows, undated = parse(items, kind, names)
            count["listed"] += len(rows) + undated
            count["no_closing_date"] += undated
            for row in rows:
                if row.deadline >= today:
                    count["read"] += 1
                    yield row
            if len(items) < 100:
                break
    if report is not None:
        report["calls"] = count
