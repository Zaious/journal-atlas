"""The Call for Papers site of the University of Pennsylvania's Department of
English (https://call-for-papers.sas.upenn.edu): literature and the humanities.

An aggregator: anybody with an account can post. Read 2026-12-23: plain
requests are answered; robots.txt disallows only the site's own machinery and
sets Crawl-delay: 60 (a second block says 10; the longer one is kept). No terms
of use were found on the site.

What is read: the list of all posts (/category/all, 50 to a page, the latest
change first) and the list of each category. A post stays on the list after its
deadline, so every page is read and the posts whose deadline has passed are
left out. A row gives the title, the deadline and one field for "full name /
name of organization". The category lists say which categories a post is in.

A post's own page is read only where the post names a journal or is in the
dataset already: at one request a minute all the open posts would take a working
day. The page has the whole text of the announcement, which is read for its own
deadline and for what is due (cfp/wording.py), and not kept: the site has one
"deadline for submissions", and posters put the date of the finished articles
there when abstracts are due months before. A post where the two do not agree is
held until somebody has looked.

The site has no field for the address of a call's own page, nor for the dates or
place of an event, so a record from here has none.

The one name field holds a person as often as an institution. Only a part of it
that is plainly an institution, a society or a journal is kept
(`institution_in`, `journal_in`); everything else is dropped, never stored.
"""
from __future__ import annotations

import datetime as dt
import html
import re
from typing import Iterator

from .. import wording
from ..fetch import FetchError, Fetcher
from ..model import JOURNAL_WORDS, Listing, fold

NAME = "upenn"
LABEL = "UPenn CFP"
AREA = "humanities-social"
ROLE = "aggregator"
HOME = "https://call-for-papers.sas.upenn.edu"
MAX_PAGES = 80               # of one list; the list of all posts had 33 on the first read
CATEGORY_MAX_AGE_DAYS = 6.0  # a weekly run reads the categories again
POST_MAX_AGE_DAYS = 30.0     # a post's own page

_ARTICLE = re.compile(r"<article class=\"[^\"]*\bnode-(\d+) node\b(.*?)</article>", re.S)
_CATEGORY = re.compile(r"href=\"/category/([a-z-]+)\"[^>]*>([^<]+)</a>")
_EVENT_CATEGORIES = {"graduate conferences", "international conferences", "online conferences"}
_EVENT_WORDS = re.compile(r"\b(?:conference|symposium|workshop|seminar|colloquium|convention|congress|panel|roundtable|"
                          r"summer school|annual meeting)\b", re.I)
_TEXT_WORDS = re.compile(r"\b(?:special issues?|journal|chapters?|volume|essays?|collection|anthology|book|issue|"
                         r"review|handbook|companion|encyclopedia)\b", re.I)
# "[UPDATE]", "**DEADLINE EXTENDED**": what a poster puts in front of a title, beside the labels model.clean_title cuts
_NOTICE = re.compile(r"^\s*(?:\[\s*(?:update[d]?|extended|deadline extended|reminder)[^\]]*\]|\*+[^*]{3,40}\*+|\(?update[d]?\)?\s*:)\s*", re.I)
_ADDRESS = re.compile(r"\s*\(?\b\S+@\S+\.\w+\)?|\s*https?://\S+")

_ORGANIZATION = re.compile(
    r"\b(?:universi\w*|univ|college|collège|colegio|institut\w*|istituto|school|academy|academia|akadem\w*|polytechnic|"
    r"politecnico|department|dept|faculty|cent(?:er|re|rum|ro)|society|société|sociedad|association|associazione|asociación|"
    r"consortium|federation|foundation|council|network|library|museum|archives?|press|routledge|bloomsbury|palgrave|brill|"
    r"springer|publishing|publishers?|laboratory|lab|project|programme?|caucus|committee|collective|forum|guild|union|"
    r"organi[sz]ation|working group|research group|research networks?)\b", re.I)
_PERSONAL = re.compile(r"\b(?:dr|prof|professor|mr|mrs|ms|phd|ph\.d|editors?|co-?editors?|guest|chair|co-?chairs?|organi[sz]ers?|"
                       r"director|lecturer|candidate|student of|contact|c/o)\b", re.I)
# A town that is part of the institution's name: "California State University, Los Angeles".
_CAMPUS = {"London", "Los Angeles", "Berkeley", "Irvine", "Davis", "San Diego", "Santa Barbara", "Santa Cruz", "Riverside",
           "Long Beach", "Fresno", "Northridge", "Fullerton", "Sacramento", "Chico", "Bloomington", "Milwaukee", "Madison"}
# Posts that call for something else than a paper: staff, reviewers, applicants, an audience.
_NOT_A_CALL = re.compile(r"\bpeer review(?:ers?| coordinator)\b|\b(?:website|social media) (?:editor|manager)\b|\bfreelance\b|"
                         r"\bfellowships?\b|\bcall for reviews\b|\bcall for applications\b|\btalk series\b", re.I)
_AT_A_MEETING = re.compile(r"\b(?:ALA|ASLE|MLA|NeMLA|ACLA|RMMLA|SCMS|PCA|AACS|PNRS)\b[^a-z]{0,4}(?:Boston[, ]*)?(?:20\d\d|CFP|conf)|\bat ALA\b|"
                           r"\bAmerican Literature Association\b|\bint\. conf\.", re.I)
_OPENERS = ("the", "department", "dept", "faculty", "school", "college", "institute", "center", "centre", "university",
            "society", "association", "graduate", "english", "international", "national", "american", "european", "british")


def _text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def _field(block: str, name: str) -> str:
    m = re.search(rf"field-name-field-cfp-{name} .*?<div class=\"field-item even\">(.*?)</div>", block, re.S)
    return _text(m.group(1)) if m else ""


def _parts(name: str) -> list[str]:
    """The field cut where one name ends and another begins ("M/C journal" is one name)."""
    name = _ADDRESS.sub("", name)
    return [p.strip(" .:-–—") for p in re.split(r"\s*[,;|()\[\]•]\s*|(?<!\b\w)\s*/\s*|\s+[-–—]+\s+", name) if p.strip(" .:-–—")]


def journal_in(name: str) -> str | None:
    """The journal the field names, or None. A journal calls itself one ("Journal of", "... Review")."""
    for part in _parts(name):
        part = re.sub(r"^(?:special issue|issue \d+) (?:of|for|in) (?:the )?", "", part, flags=re.I)
        said = [m.start() for m in re.finditer(r"\w+", part) if fold(m.group()) in JOURNAL_WORDS]
        institution = _ORGANIZATION.search(part)   # "a journal of the X Society" is a journal, "X Press Journals" is not
        if said and 2 <= len(part.split()) <= 14 and not _PERSONAL.search(part) \
                and (not institution or said[0] < institution.start()):
            return part
    return None


def _institution(part: str) -> str | None:
    """The part as an institution's name, or None where it is not one or may hold a person."""
    part = re.sub(r"\s+(?:annual (?:meeting|conference)|conference)$", "", part, flags=re.I)
    if not _ORGANIZATION.search(part) or _PERSONAL.search(part) or _EVENT_WORDS.search(part) \
            or re.match(r"deemed\b|and\b", part, re.I) or re.search(r"\b\d+(?:st|nd|rd|th)\b", part):
        return None
    of = re.search(r"\bUniversity of\b", part)
    if of and not _ORGANIZATION.search(part[:of.start()]):
        before = [w for w in part[:of.start()].split() if w.lower() != "the"]
        if len(before) >= 2:       # "Jane Doe University of Somewhere"
            part = part[of.start():]
    words = part.split()
    if words[-1].lower() == "society" and len(words) >= 5 and all(w[:1].isupper() for w in words) \
            and len(_ORGANIZATION.findall(part)) == 1 and words[0].lower() not in _OPENERS:
        return None                # "Jane Doe John Smith Society": where the person ends cannot be told
    return part


def institution_in(name: str) -> str | None:
    """The institution or society the field names, or None. Parts that may be a person are left out."""
    name = re.sub(r"\bLaw, Culture,? and the Humanities\b", "Law Culture and the Humanities", name)
    kept: list[str] = []
    after = False                  # the part before this one was kept
    for part in _parts(name):
        found = _institution(part)
        if found and " and " in found and not after and found.split()[0].lower() not in _OPENERS and kept == [] \
                and re.search(re.escape(part), name) and name.find(part) > 0 and name[:name.find(part)].rstrip().endswith(","):
            found = None           # the second half of a name with commas in it
        if found:
            kept.append(found)
        elif after and part in _CAMPUS:
            kept.append(part)
        after = bool(found)
    text = ", ".join(dict.fromkeys(kept)).replace("Law Culture and the Humanities", "Law, Culture, and the Humanities")
    return (text if len(text) <= 160 else kept[0]) or None


def clean(title: str) -> str:
    title = _ADDRESS.sub("", title)
    while True:
        cut = _NOTICE.sub("", title, count=1)
        if cut == title or not cut:
            return title.strip()
        title = cut


def stated_deadline(title: str) -> dt.date | None:
    """A whole date that the title itself calls the deadline: "(Deadline March 1, 2027)"."""
    m = re.search(r"\bdeadline:?\s+([A-Z][a-z]+ \d{1,2},? \d{4})\b", title, re.I)
    try:
        return dt.datetime.strptime(m.group(1).replace(",", ""), "%B %d %Y").date() if m else None
    except ValueError:
        return None


def is_event(title: str, topics: list[str]) -> bool:
    """The site does not say whether a post is for an event or a publication: the title does, or the category."""
    if (_EVENT_WORDS.search(title) or _AT_A_MEETING.search(title)) and not re.search(r"\b(?:special issue|edited (?:volume|collection)|chapters?)\b", title, re.I):
        return True
    return bool(_EVENT_CATEGORIES & set(topics)) and "journals and collections of essays" not in topics \
        and not _TEXT_WORDS.search(title)


def list_url(category: str = "all", page: int = 0) -> str:
    return f"{HOME}/category/{category}" + (f"?page={page}" if page else "")


def parse_list(page: str) -> list[dict]:
    rows = []
    for number, block in _ARTICLE.findall(page):
        head = re.search(r"<h2[^>]*>(.*?)</h2>", block, re.S)
        title = clean(_text(head.group(1))) if head else ""
        if not title:
            continue
        try:
            deadline = dt.datetime.strptime(_field(block, "due-date"), "%A, %B %d, %Y").date()
        except ValueError:
            deadline = None
        said = stated_deadline(title)
        if deadline and said and said < deadline:   # the first date an author has to meet
            deadline = said
        rows.append({"key": number, "title": title, "deadline": deadline, "name": _field(block, "contact-name")})
    return rows


def post_text(page: str) -> str:
    """The announcement on a post's own page. Read for dates, never kept."""
    m = re.search(r'field-name-field-cfp-content .*?<div class="field-item even">(.*?)</div>\s*</div>\s*</div>', page, re.S)
    return wording.plain(m.group(1)) if m else ""


def _pages(fetcher: Fetcher, category: str, max_age_days: float) -> Iterator[str]:
    for number in range(MAX_PAGES):
        page = fetcher.get(list_url(category, number), max_age_days=max_age_days)
        yield page
        if not re.search(rf'[?;]page={number + 1}"', page):   # a category's links carry another parameter first
            return


def read(fetcher: Fetcher, today: dt.date, details: bool = True,
         known: dict[str, str | None] | None = None, report: dict | None = None) -> Iterator[Listing]:
    """Every post whose deadline has not passed. `details` False leaves out the category lists and the posts' own pages."""
    known = known or {}
    report = report if report is not None else {}
    rows: dict[str, dict] = {}
    names: dict[str, str] = {}
    for page in _pages(fetcher, "all", 1.0):
        names.update({slug: _text(label) for slug, label in _CATEGORY.findall(page) if slug != "all"})
        for row in parse_list(page):
            rows.setdefault(row["key"], row)
    rows = {k: r for k, r in rows.items() if r["deadline"] and r["deadline"] >= today}
    wanted = {k: r for k, r in rows.items() if not _NOT_A_CALL.search(r["title"])}
    report["all"] = {"listed": None, "read": len(rows), "set_aside": len(rows) - len(wanted), "pages_not_read": 0}
    rows = wanted
    topics: dict[str, list[str]] = {}
    if details:
        for slug in sorted(names):
            for page in _pages(fetcher, slug, CATEGORY_MAX_AGE_DAYS):
                for number, _ in _ARTICLE.findall(page):
                    if names[slug] not in topics.setdefault(number, []):
                        topics[number].append(names[slug])
    for key, row in rows.items():
        event = is_event(row["title"], topics.get(key, []))
        journal = None if event else journal_in(row["name"])
        one = Listing(
            site=NAME, role=ROLE, key=key, url=f"{HOME}/node/{key}", title=row["title"],
            listing="event" if event else "publication", deadline=row["deadline"], topics=topics.get(key, []),
            organizer=institution_in(row["name"]) if not journal else None, venue_name=journal, checked=False)
        if details and (journal or one.url in known):
            changed = one.url in known and known[one.url] != row["deadline"].isoformat()
            try:
                text = post_text(fetcher.get(one.url, max_age_days=0 if changed else POST_MAX_AGE_DAYS))
                one.checked = True
                wording.apply(one, text)
            except FetchError:         # one page missing does not lose the row
                report["all"]["pages_not_read"] += 1
        yield one
