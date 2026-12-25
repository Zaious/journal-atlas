"""PhilEvents (https://philevents.org): calls in philosophy, entered by their organizers.

An aggregator: a listing here is a lead, and the page it links to is the
call's own. Read 2026-12-22: plain requests are answered; robots.txt disallows
only /ajax/, which this parser never asks for; no feed was found on the pages
read, so the two lists are read as pages:

    /publicationCfps   special issues, journals, volumes, prizes, schools
    /conferenceCfps    conferences and workshops

A list row gives the title, the deadline (day and month; the year only when it
is not the current one), the topic areas and, for events, the host institution,
whether it is online or hybrid, and the series. The call's page adds the
deadline with its year, the dates and place of the event, and the address the
organizer gave for it. The site has no field for the journal of a publication
call; cfp/match.py reads it from the title.

The field "Submission deadline" is typed in by the organizer and is often left
on the first day of the event. So the text of the call is read for its own
deadline and for what is due (cfp/wording.py), and a call where the two do not
agree is held until somebody has looked. A listing that registers people who
attend is no call and is set aside.

The site's terms say announcements belong to those who submitted them and may
not be reproduced without permission. So nothing of an announcement's text is
kept: only the fields above and dates. The call's page also names the person who
entered it; that is never read.
"""
from __future__ import annotations

import datetime as dt
import html
import re
from typing import Iterator
from urllib.parse import urljoin

from .. import wording
from ..fetch import FetchError, Fetcher
from ..model import Listing

NAME = "philevents"
LABEL = "PhilEvents"
AREA = "humanities-social"
ROLE = "aggregator"
HOME = "https://philevents.org"
LISTS = {"publication": "/publicationCfps", "event": "/conferenceCfps"}
DETAIL_MAX_AGE_DAYS = 30.0

Q = r"""['"]"""
_EVENT = re.compile(rf"<div class={Q}event{Q}")
_MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
_NOT_A_CALL = re.compile(r"^\W*(?:(?:attendees?|participants?|audience)\s+)?registration\b", re.I)
_LONG_DATE = r"([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})"


def _text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def _span(block: str, name: str) -> str | None:
    m = re.search(rf"<span class={Q}{name}{Q}>\s*([^<]*?)\s*</span>", block)
    return m.group(1) if m and m.group(1) else None


def _div(block: str, name: str) -> str | None:
    m = re.search(rf"<div class={Q}{name}{Q}>(.*?)</div>", block, re.S)
    return m.group(1) if m else None


def _date(month: str, day: str, year: str) -> dt.date | None:
    try:
        return dt.date(int(year), _MONTHS[month[:3].lower()], int(day))
    except (KeyError, ValueError):
        return None


def parse_list(page: str, listing: str, today: dt.date) -> tuple[list[Listing], int | None, list[str]]:
    """(the rows, the number of calls the list says it has, the other pages of the list)."""
    rows = []
    for block in _EVENT.split(page)[1:]:
        block = re.split(rf"<div class={Q}(?:clear|pagination){Q}", block)[0]
        link = re.search(rf"<div class={Q}title{Q}>\s*<a href={Q}(/event/show/(\d+)){Q}[^>]*>(.*?)</a>", block, re.S)
        if not link:
            continue
        day, month, year = _span(block, "date"), _span(block, "month"), _span(block, "year")
        # The list leaves the year out when it is the current one.
        deadline = _date(month, day, year or str(today.year)) if day and month else None
        host = _div(block, "host")
        organizer = mode = None
        if host:
            badge = re.search(r"<span[^>]*>(.*?)</span>", host, re.S)
            label = _text(badge.group(1)).lower() if badge else ""
            mode = label if label in ("online", "hybrid") else "in-person"
            name = re.search(r"<a [^>]*>(.*?)</a>", host, re.S)
            organizer = _text(name.group(1)) if name else None
        series = _div(block, "series")
        rows.append(Listing(
            site=NAME, role=ROLE, key=link.group(2), url=HOME + link.group(1),
            title=_text(link.group(3)), listing=listing, deadline=deadline,
            topics=[_text(t) for t in re.findall(rf"<a class={Q}topic{Q}[^>]*>(.*?)</a>", block, re.S)],
            organizer=organizer or None, series=_text(series) if series else None, mode=mode,
        ))
    total = re.search(rf"id={Q}numberOfMatchedEvents{Q}[^>]*value={Q}(\d+){Q}", page)
    pages = [html.unescape(h) for h in re.findall(rf"<a href={Q}([^'\"]+){Q} class={Q}step{Q}", page)]
    return rows, int(total.group(1)) if total else None, list(dict.fromkeys(pages))


def parse_detail(page: str) -> dict:
    """The fields of a call's page: deadline, event dates, city, country, the call's own address."""
    out: dict = {}
    # In its own block: the head of the page repeats the text of the call, which may have a "Submission deadline:" too.
    m = re.search(rf"class={Q}timeInfo{Q}.*?Submission deadline:\s*" + _LONG_DATE, page, re.S)
    if m:
        out["deadline"] = _date(*m.groups())
    m = re.search(r"Conference date\(s\):\s*(?:<br\s*/?>)?\s*" + _LONG_DATE + r"(?:\s*-\s*" + _LONG_DATE + ")?", page)
    if m:
        out["event_start"] = _date(*m.groups()[:3])
        out["event_end"] = _date(*m.groups()[3:]) if m.group(4) else None
    m = re.search(r"<h2>\s*Conference Venue:\s*</h2>\s*<p>(.*?)</p>", page, re.S)
    if m:
        lines = [_text(part) for part in re.split(r"<br\s*/?>", m.group(1))]
        place = [p.strip() for p in lines[-1].split(",")] if len(lines) >= 2 else []
        if len(place) >= 2 and place[-1]:
            out["country"] = place[-1]
            out["city"] = ", ".join(p for p in place[:-1] if p) or None
    m = re.search(r"sprop=website:(https?://[^\s\"'<>]+?)&(?:amp;)?(?:location|details)=", page)
    if m:
        out["official_url"] = html.unescape(m.group(1))
    return out


def call_text(page: str) -> str:
    """The announcement. Read for its dates, never kept."""
    m = re.search(r'itemprop="description"[^>]*>(.*?)<h2>Supporting material', page, re.S)
    return wording.plain(m.group(1)) if m else ""


def read(fetcher: Fetcher, today: dt.date, details: bool = True,
         known: dict[str, str | None] | None = None, report: dict | None = None) -> Iterator[Listing]:
    """Every call on the two lists. `known` maps the address of a call already
    in the dataset to its deadline there: its page is read again only when the
    list shows another deadline (or the cached copy is a month old)."""
    known = known or {}
    report = report if report is not None else {}
    for listing, path in LISTS.items():
        first = HOME + path
        rows, total, more = parse_list(fetcher.get(first), listing, today)
        for href in more:
            page_rows, _, _ = parse_list(fetcher.get(urljoin(first, href)), listing, today)
            rows.extend(page_rows)
        rows = list({row.url: row for row in rows}.values())
        report[listing] = {"listed": total, "read": len(rows), "pages_not_read": 0}
        for row in rows:
            if _NOT_A_CALL.search(row.title):
                report[listing]["set_aside"] = report[listing].get("set_aside", 0) + 1
                continue
            row.checked = False
            page = None
            if details:
                changed = row.url in known and known[row.url] != (row.deadline.isoformat() if row.deadline else None)
                try:
                    page = fetcher.get(row.url, max_age_days=0 if changed else DETAIL_MAX_AGE_DAYS)
                    detail = parse_detail(page)
                except FetchError:  # one page missing does not lose the row; a refusal still stops the site
                    report[listing]["pages_not_read"] += 1
                    detail = {}
                if detail.get("deadline"):
                    row.deadline = detail["deadline"]
                for name in ("event_start", "event_end", "city", "country", "official_url"):
                    if detail.get(name):
                        setattr(row, name, detail[name])
                if page is not None:
                    row.checked = True
                    wording.apply(row, call_text(page))
            yield row
