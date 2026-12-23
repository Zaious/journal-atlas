"""WikiCFP (http://www.wikicfp.com): calls entered by their organizers and by readers.

An aggregator: a listing here is a lead, and the address it gives under
"Link" is the call's own. The wiki is licensed CC BY-SA 3.0; every record read
from it keeps its WikiCFP address as a source, which is the attribution.

First read 2026-12-22: plain requests are answered on http (https did not answer);
robots.txt disallows nothing for this reader and sets Crawl-delay: 5, and the
site's data page asks for at most one query every five seconds. The reader
keeps both.

A category's list (/cfp/call?conference=<category>) shows open calls first,
ordered by deadline, then a row "Expired CFPs" and the past ones. Only the
rows above that row are read; a call that expires later is marked expired in
the dataset by its date, not read again from the expired part. A row gives the
title, the dates and place of the event ("N/A" for a call that is not an
event) and the deadline. The call's page adds its categories and the address
the poster gave for it. The place is free text of at most 40 characters: only
a plain "town, country" is read from it, and nothing from a text that fills the
40 characters, which may have been cut.

The site takes whatever is posted to it. A row that contradicts itself (an
event held before its own deadline) is set aside and counted; nothing else is
judged here, and a record is not a recommendation of the event behind it.

Not read: the text of the announcement on the call's page, and the id of the
account that posted it, which the list puts in every link (the address kept is
the one without it). The site has no field for a journal or an organizer.
"""
from __future__ import annotations

import datetime as dt
import html
import re
from typing import Iterator
from urllib.parse import quote

from ..fetch import FetchError, Fetcher
from ..model import Listing

NAME = "wikicfp"
ROLE = "aggregator"
HOME = "http://www.wikicfp.com"
# The categories read, chosen for the fields the entries cover most.
# The site's categories are words that posters type, so one field has several.
# A call in more than one is counted under the first of them in this order.
CATEGORIES = (
    "philosophy", "ethics", "psychology", "cognitive science", "neuroscience",
    "HCI", "human-computer interaction", "human computer interaction",
    # education
    "education", "higher education", "e-learning", "elearning", "e-education", "teaching", "learning", "pedagogy",
    # management and economics
    "management", "business", "business management", "marketing", "economics", "finance",
    "innovation", "entrepreneurship", "leadership", "knowledge management",
    # law, politics, society
    "law", "politics", "political science", "international relations",
    "sociology", "social sciences", "social science", "society", "social",
    "communication", "media", "social media",
    # medicine and public health
    "medicine", "medical", "public health", "health", "healthcare", "nursing", "mental health", "health informatics",
    # culture, language, the humanities
    "cultural studies", "culture", "popular culture", "anthropology", "history", "humanities", "religion",
    "linguistics", "language", "games", "interdisciplinary", "multidisciplinary",
    # information
    "information systems", "information system", "information management", "information science",
    "information retrieval", "digital humanities",
    # artificial intelligence
    "NLP", "natural language processing", "computational linguistics",
    "artificial intelligence", "AI", "machine learning", "deep learning",
)
MAX_PAGES = 30               # of one category's list; open calls end long before
DETAIL_MAX_AGE_DAYS = 30.0
WHERE_CAP = 40               # the site keeps 40 characters of "Where"; a text that long may be cut short

_MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
_DATE = re.compile(r"([A-Z][a-z]{2})[a-z]*\.?\s+(\d{1,2}),\s+(\d{4})")
_EXPIRED = re.compile(r"<td[^>]*>\s*Expired CFPs\s*</td>")
_ROW = re.compile(
    r"<a href=\"/cfp/servlet/event\.showcfp\?eventid=(\d+)[^\"]*\">.*?</a>.*?"   # the id; the acronym is not kept
    r"<td[^>]*colspan=\"3\"[^>]*>(.*?)</td>.*?"                                    # the title
    r"<tr[^>]*>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>",  # when, where, deadline
    re.S)
_ONLINE = re.compile(r"\b(online|virtual|virtually|remote|zoom|webinar)\b", re.I)
_HYBRID = re.compile(r"\bhybrid\b", re.I)
_BRACKETED_MODE = re.compile(r"[(\[]\s*(online|virtual|hybrid)\s*[)\]]", re.I)
_PLAIN_PART = re.compile(r"[^\W\d_]+(?:[ .'\-]+[^\W\d_]+)*\.?")   # words of letters: a town, a region, a country
_NOT_A_PLACE = re.compile(r"\b(?:to be announced|tba|tbd|universi\w+|uni|cruise|hotel|resort|campus|college|institute|"
                          r"cent(?:er|re)|hall|building|online|virtual|hybrid)\b", re.I)
_AND_ONLINE = re.compile(r"\s*(?:\band\b|&|\+)\s*(?:online|virtual(?:ly)?)\s*$", re.I)   # "Prague, Czechia and Online"
# A place of one word or name is a town unless it is one of these.
_COUNTRIES = frozenset("""
argentina|australia|austria|bangladesh|belgium|bosnia and herzegovina|brazil|bulgaria|cambodia|canada|chile|china|colombia|
croatia|cyprus|czech republic|czechia|denmark|ecuador|egypt|england|estonia|ethiopia|finland|france|georgia|germany|ghana|
greece|hungary|iceland|india|indonesia|iran|iraq|ireland|israel|italy|japan|jordan|kazakhstan|kenya|kuwait|latvia|lebanon|
lithuania|malaysia|malta|mexico|montenegro|morocco|nepal|netherlands|new zealand|nigeria|north macedonia|northern ireland|
norway|oman|pakistan|peru|philippines|poland|portugal|qatar|republic of korea|romania|russia|saudi arabia|scotland|serbia|
slovakia|slovenia|south africa|south korea|spain|sri lanka|sweden|switzerland|taiwan|tanzania|thailand|the netherlands|
tunisia|turkey|türkiye|uae|uganda|uk|ukraine|united arab emirates|united kingdom|united states|united states of america|
uruguay|usa|uzbekistan|vietnam|wales""".replace("\n", "").split("|"))
_AT = re.compile(r"(?<!\S)@\s*(?=\w)")          # "Workshop on X @EAMT 2027": the sign stands for "at"
_POSTER_TAG = re.compile(r"^[A-Z]{2,10}--\s*")   # "IEEE--2027 8th ...": a label some posters put in front


def _text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def _dates(text: str) -> list[dt.date]:
    out = []
    for month, day, year in _DATE.findall(text):
        try:
            out.append(dt.date(int(year), _MONTHS[month.lower()], int(day)))
        except (KeyError, ValueError):
            pass
    return out


def call_url(event_id: str) -> str:
    """The call's page, without the id of the account that posted it."""
    return f"{HOME}/cfp/servlet/event.showcfp?eventid={event_id}"


def list_url(category: str, page: int = 1) -> str:
    return f"{HOME}/cfp/call?conference={quote(category)}" + (f"&page={page}" if page > 1 else "")


def _place(where: str, title: str = "") -> tuple[str | None, str | None, str | None]:
    """(city, country, mode) from the free text of "Where". Only parts that are
    plainly a town, a region or a country are kept; a venue, a note or anything
    with digits or signs in it is left out, and so is a text long enough to have
    been cut short by the site."""
    marked = _BRACKETED_MODE.search(title)
    said = f"{where} {marked.group(1) if marked else ''}"
    both = _AND_ONLINE.search(where)
    if both and len(where) < WHERE_CAP and re.search(r"\w", where[:both.start()]):   # a place, and online as well
        where, said = where[:both.start()], "hybrid"
    mode = "hybrid" if _HYBRID.search(said) else "online" if _ONLINE.search(said) else None
    if not where or where.upper() in ("N/A", "TBD", "TBA") or len(where) >= WHERE_CAP or mode == "online":
        return None, None, mode          # an online event has no place, whatever town is named beside it
    parts = [p.strip().rstrip(".") for p in where.split(",")]
    parts = [p for p in parts if _PLAIN_PART.fullmatch(p) and not _NOT_A_PLACE.search(p) and len(p.split()) <= 4]
    if not parts:
        return None, None, mode
    mode = mode or "in-person"
    if len(parts) == 1 and parts[0].lower() in _COUNTRIES:
        return None, parts[0], mode
    if len(parts) == 1 or re.fullmatch(r"[A-Z]{2}", parts[-1]):  # "Vancouver, BC": a state or province, not a country
        return ", ".join(parts[-2:]), None, mode
    return ", ".join(parts[-3:-1]), parts[-1], mode


def parse_list(page: str) -> tuple[list[Listing], bool]:
    """(the open calls on this page, whether the list goes on with more open calls)."""
    expired = _EXPIRED.search(page)
    head = page[:expired.start()] if expired else page
    rows = []
    for block in re.split(r"<td rowspan=\"2\"", head)[1:]:
        m = _ROW.search(block)
        if not m:
            continue
        event_id, title, when, where, deadline = m.group(1), _text(m.group(2)), _text(m.group(3)), _text(m.group(4)), _text(m.group(5))
        title = _AT.sub("at ", _POSTER_TAG.sub("", title))
        if not title:
            continue
        held = _dates(when)
        due = _dates(deadline)       # "Jan 15, 2027 (Jan 8, 2027)": the second is for abstracts
        city, country, mode = _place(where, title)
        rows.append(Listing(
            site=NAME, role=ROLE, key=event_id, url=call_url(event_id), title=title,
            listing="event" if held else "publication", deadline=due[0] if due else None,
            event_start=held[0] if held else None, event_end=held[1] if len(held) > 1 else None,
            city=city if held else None, country=country if held else None, mode=mode if held else None,
        ))
    return rows, bool(rows) and not expired


def _cell(page: str, heading: str) -> str | None:
    m = re.search(rf"<th>\s*{heading}\s*</th>\s*<td[^>]*>(.*?)</td>", page, re.S)
    return _text(m.group(1)) if m else None


def _due(page: str, label: str) -> dt.date | None:
    """The date in the row `label` of a call's page."""
    m = re.search(rf"<th>\s*{label}\s*</th>(.*?)</tr>", page, re.S)
    if not m:
        return None
    iso = re.search(r"content=\"(\d{4})-(\d{2})-(\d{2})T", m.group(1))
    try:
        return dt.date(*map(int, iso.groups())) if iso else (_dates(_text(m.group(1))) or [None])[0]
    except ValueError:
        return None


def parse_detail(page: str) -> dict:
    """The fields of a call's page: deadline, the dates and place of the event,
    categories, the call's own address. `submission` is the row "Submission
    Deadline"; `deadline` is the first date an author has to meet: the row
    "Abstract Registration Due" where that is earlier, else `submission`."""
    out: dict = {}
    held = _dates(_cell(page, "When") or "")
    if held:
        out["event_start"], out["event_end"] = held[0], held[1] if len(held) > 1 else None
    where = _cell(page, "Where")
    if where and where.upper() != "N/A":
        out["where"] = where
    submission, abstract = _due(page, "Submission Deadline"), _due(page, "Abstract Registration Due")
    if submission:
        out["submission"] = submission
        out["deadline"] = min(submission, abstract or submission)
    m = re.search(r"<b>\s*Categories\s*</b>(.*?)</h5>", page, re.S)
    if m:
        out["topics"] = [t for t in (_text(a) for a in re.findall(r"<a href=\"[^\"]*call\?conference=[^\"]*\">(.*?)</a>", m.group(1), re.S)) if t]
    m = re.search(r"Link:\s*<a href=\"(https?://[^\"\s]+)\"", page)
    if m:
        out["official_url"] = html.unescape(m.group(1))
    return out


def read(fetcher: Fetcher, today: dt.date, details: bool = True,
         known: dict[str, str | None] | None = None, report: dict | None = None) -> Iterator[Listing]:
    """Every open call in the categories read. A call listed in several
    categories is returned once. `known` maps the address of a call already in
    the dataset to its deadline there: its page is read again only when the
    list shows another deadline than the page did (or the cached copy is a
    month old). The list shows the submission deadline alone."""
    known = known or {}
    report = report if report is not None else {}
    seen: set[str] = set()
    for category in CATEGORIES:
        rows: list[Listing] = []
        for number in range(1, MAX_PAGES + 1):
            page_rows, more = parse_list(fetcher.get(list_url(category, number)))
            rows.extend(page_rows)
            if not more:
                break
        rows = [row for row in {row.url: row for row in rows}.values() if row.url not in seen]
        seen.update(row.url for row in rows)
        report[category] = {"listed": None, "read": len(rows), "pages_not_read": 0, "set_aside": 0}
        for row in rows:
            row.topics = [category]
            submission = row.deadline
            if details:
                changed = row.url in known and known[row.url] != (row.deadline.isoformat() if row.deadline else None)
                try:
                    detail = parse_detail(fetcher.get(row.url, max_age_days=DETAIL_MAX_AGE_DAYS))
                    if changed and detail.get("submission") != row.deadline:
                        detail = parse_detail(fetcher.get(row.url, max_age_days=0))
                except FetchError:  # one page missing does not lose the row; a refusal still stops the site
                    report[category]["pages_not_read"] += 1
                    detail = {}
                if detail.get("deadline"):
                    row.deadline, submission = detail["deadline"], detail["submission"]
                if detail.get("topics"):
                    row.topics = detail["topics"]
                if detail.get("official_url"):
                    row.official_url = detail["official_url"]
                if detail.get("event_start"):
                    row.listing, row.event_start, row.event_end = "event", detail["event_start"], detail["event_end"]
                if row.listing == "event" and detail.get("where"):
                    row.city, row.country, row.mode = _place(detail["where"], row.title)
            if row.event_start and submission and row.event_start < submission:
                # The row contradicts itself (an event held before its own deadline): not taken.
                report[category]["set_aside"] += 1
                continue
            yield row
