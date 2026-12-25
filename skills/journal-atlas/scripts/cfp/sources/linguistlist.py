"""The LINGUIST List (https://linguistlist.org): conferences and journals in linguistics.

An aggregator: organizers and editors submit, the list's editors post. Read
2026-12-23: plain requests are answered; robots.txt allows every path to a
reader it does not name (it names training crawlers) and signals
"search=yes, ai-train=no, use=reference"; the site's policies are about
posting and set no limit on reading.

What is read: the list of active calls for events (/conf/search/?type=Call),
the feed of the latest calls of journals (/issues/rss/calls, the last 20), and
the issue page of each. An issue page is posted once and never changes, so it
is read once; an extended deadline comes as a new issue. The page has the
fields used here: title, dates, place, web site, linguistic fields, call
deadline, and for a journal its name.

A call without a "Call Deadline" is left out: a date that stands only in the
text is not guessed at. The text is read for what is due, an abstract or a paper
(cfp/wording.py). Never kept: who sent the message, the contact person,
the e-mail address, the text.
"""
from __future__ import annotations

import datetime as dt
import html
import re
from typing import Iterator

from .. import wording
from ..fetch import Fetcher, FetchError
from ..model import Listing

NAME = "linguistlist"
LABEL = "LINGUIST List"
AREA = "humanities-social"
ROLE = "aggregator"
HOME = "https://linguistlist.org"
FEED = HOME + "/issues/rss/calls"
MAX_PAGES = 60    # of the list of active calls; it had 27 on the first read

_ISSUE = re.compile(r"/issues/(\d+)/(\d+)/")
_ONLINE = re.compile(r"^(?:online|virtual|zoom)\b", re.I)


def list_url(page: int = 1) -> str:
    return f"{HOME}/conf/search/?type=Call" + (f"&page={page}" if page > 1 else "")


def issue_url(key: str) -> str:
    return f"{HOME}/issues/{key.replace('-', '/')}/"


def _text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def _field(page: str, label: str) -> str | None:
    """The value of the first line that starts with the label."""
    m = re.search(rf"(?:<p>|<br\s*/?>)\s*{re.escape(label)}:\s*(.*?)(?=<br|</p>)", page, re.S)
    return (_text(m.group(1)) or None) if m else None


def _dates(text: str | None) -> list[dt.date]:
    found = []
    for day in re.findall(r"\b\d{1,2}-[A-Z][a-z]{2}-\d{4}\b", text or ""):
        try:
            found.append(dt.datetime.strptime(day, "%d-%b-%Y").date())
        except ValueError:
            pass
    return found


def _place(where: str | None) -> tuple[str | None, str | None, str | None]:
    """(city, country, mode). The site writes "Town, Country" or "Town, State, Country"."""
    if not where:
        return None, None, None
    if _ONLINE.match(where):
        return None, None, "online"
    where = where.replace("Korea, South", "South Korea").replace("Korea, North", "North Korea")
    parts = [p.strip() for p in where.split(",") if p.strip()]
    return (parts[0] if len(parts) > 1 else None), parts[-1], "in-person"


def parse_issue(page: str) -> dict:
    out: dict = {"deadline": (_dates(_field(page, "Call Deadline")) or [None])[0],
                 "topics": [t.strip() for t in (_field(page, "Linguistic Field(s)") or "").split(";") if t.strip()]}
    journal, title = _field(page, "Journal"), _field(page, "Full Title")
    if title:
        held = _dates(_field(page, "Date"))
        out.update(title=title, listing="event", where=_field(page, "Location"),
                   event_start=held[0] if held else None, event_end=held[1] if len(held) > 1 else None)
    elif journal:
        subject = re.search(r"<strong>Subject:</strong>(.*?)<br", page, re.S)
        said = re.sub(r"\s*\((?:Jrnl|Journal)\)\s*$", "", _text(subject.group(1))) if subject else journal
        out.update(title=said, listing="publication", venue_name=journal,
                   kind="special-issue" if re.search(r"\bspecial issue\b", said, re.I) and not re.search(r"special issues", said, re.I)
                   else "journal-call")
    site = re.search(r"(?:<p>|<br\s*/?>)\s*Web Site:\s*<a href=\"(https?://[^\"\s]+)\"", page)
    if site:
        out["official_url"] = html.unescape(site.group(1))
    return out


def call_text(page: str) -> str:
    """The announcement. Read for what is due, never kept."""
    m = re.search(r"Call Deadline:[^<]*(?:<br\s*/?>|</p>)(.*?)(?:Page Updated|$)", page, re.S)
    return wording.plain(m.group(1)) if m else ""


def _keys(fetcher: Fetcher) -> tuple[list[str], list[str]]:
    """The issues that carry the active calls: of events, of journals."""
    events: dict[str, None] = {}
    for number in range(1, MAX_PAGES + 1):
        page = fetcher.get(list_url(number))
        events.update(dict.fromkeys("-".join(k) for k in re.findall(r"<a href=\"/issues/(\d+)/(\d+)/\"", page)))
        if not re.search(rf"page={number + 1}\"", page):
            break
    journals = dict.fromkeys("-".join(k) for k in _ISSUE.findall(fetcher.get(FEED)))
    return list(events), [k for k in journals if k not in events]


def read(fetcher: Fetcher, today: dt.date, details: bool = True,
         known: dict[str, str | None] | None = None, report: dict | None = None) -> Iterator[Listing]:
    """Every active call whose deadline has not passed. The lists give no
    deadline, so `details` False has nothing to return."""
    report = report if report is not None else {}
    for name, keys in zip(("events", "journals"), _keys(fetcher)):
        report[name] = {"listed": len(keys), "read": 0, "pages_not_read": 0, "set_aside": 0}
        for key in keys if details else []:
            try:
                page = fetcher.get(issue_url(key), max_age_days=None)
                call = parse_issue(page)
            except FetchError:
                report[name]["pages_not_read"] += 1
                continue
            if not call["deadline"] or not call.get("title"):
                report[name]["set_aside"] += 1      # no deadline in the field for it
                continue
            if call["deadline"] < today:
                continue
            if call.get("event_start") and call["event_start"] < call["deadline"]:
                report[name]["set_aside"] += 1      # held before its own deadline
                continue
            report[name]["read"] += 1
            city, country, mode = _place(call.get("where"))
            one = Listing(site=NAME, role=ROLE, key=key, url=issue_url(key), title=call["title"], listing=call["listing"],
                          deadline=call["deadline"], topics=call["topics"], venue_name=call.get("venue_name"),
                          kind=call.get("kind"), official_url=call.get("official_url"),
                          event_start=call.get("event_start"), event_end=call.get("event_end"),
                          city=city, country=country, mode=mode)
            wording.apply(one, call_text(page), check=False)
            yield one
