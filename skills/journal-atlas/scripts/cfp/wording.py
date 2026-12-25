"""What the words of an announcement say about its deadline.

A listing site has one field for the deadline, and the organizer types into it.
Often it holds something else: the first day of the event, last year's date
with the wrong year, the day the full papers are due when abstracts are due
months before. The text of the call then has the right date. This module reads
the dates that a text calls a deadline and what is due on each, so that the
field can be compared with them.

    read(text, field)            -> [Due(day, what), ...]
    asked(text, dues)            -> "abstract" | "paper" | None
    compare(field, start, dues)  -> why the field cannot be taken as it stands, or None
    apply(listing, text)         -> puts all of it on a listing

Nothing of the text is kept: what leaves this module is dates, the words
"abstract" and "paper", and a sentence of ours.

A date counts as a deadline only where the words around it say so ("deadline",
"submit ... by", "due", "no later than"). The day of a decision, of the event,
of registration, or of the paper that only accepted authors send does not
count, nor does a step that is optional. Where a sentence cannot be read with
certainty it is left out: a missed date leaves the field as it is, and a wrong
one would hold back a good call. For the same reason a text without a deadline
says nothing against the field, unless the field shows a day of the event.
"""
from __future__ import annotations

import datetime as dt
import html
import re
from dataclasses import dataclass

from .model import Listing

ON_EVENT = "On hold: the deadline field shows a day on or after the start of the event, and the text of the call does not confirm it."
OTHER_DATE = "On hold: the text of the call gives another deadline than the deadline field."
ABSTRACT_FIRST = "On hold: the text of the call has abstracts due before the date in the deadline field."

_MONTHS = {m: i + 1 for i, m in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}
_MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|"
          r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?![a-z])\.?")
_DATE = re.compile(
    rf"\b(?P<m1>{_MONTH})\s+(?P<d1>\d{{1,2}})(?!\d)(?:\s?(?:st|nd|rd|th)\b)?(?:\s*,?\s*(?P<y1>20\d\d)\b)?"
    rf"|\b(?P<d2>\d{{1,2}})(?:\s?(?:st|nd|rd|th))?\s*(?:of\s+)?(?P<m2>{_MONTH})(?:\s*,?\s*(?P<y2>20\d\d)\b)?"
    r"|\b(?P<y3>20\d\d)-(?P<m3>\d\d)-(?P<d3>\d\d)\b"
    r"|\b(?P<d4>\d{1,2})\.\s?(?P<m4>\d{1,2})\.\s?(?P<y4>20\d\d)\b"
    r"|\b(?P<a5>\d{1,2})/(?P<b5>\d{1,2})/(?P<y5>20\d\d)\b", re.I)

# Said of a date, in the words before it (nearest first) or right after it.
_CUE = re.compile(r"\bdead-?line\b|\bdue\b|\bno(?:t)? later than\b|\bsubmi(?:t|ts|tted|ssions?)\b|\bsend\b|\bsent\b|\breceived?\b|"
                  r"\bclos(?:es?|ing)\b|\buntil\b|\bcut-?off\b|\be-?mail(?:ed)?\b|\bupload(?:ed)?\b", re.I)
_OTHER = re.compile(r"\bnotif\w*|\baccept(?:ance|ed)\b|\bdecisions?\b|\binformed\b|\brespon[sd]\w*|\bfeedback\b|\bregist\w*|\brevis\w*|"
                    r"\bcamera\b|\bpublish\w*|\bpublication\b|\bappear\w*|\bheld\b|\btak(?:e|es|ing) place\b|\bconference dates?\b|\bevent dates?\b|"
                    r"\bdates? of (?:the )?(?:conference|event|workshop)\b|\bopen(?:s|ed|ing)?\b|\bannounce\w*|\bhear (?:back|from)\b|\bresults?\b|"
                    r"\bselected\b|\binvit(?:ed|ation)\b|\bwhen:|\breview(?:s|ed)? (?:completed?|due|returned)\b|\bpre-?read\b|\bcirculat\w*|"
                    r"\bprogram(?:me)?\b|\bvolunteer\w*|\bbursar\w*|\bfunding\b|\bscholarships?\b|\bearly bird\b|\bpayment\b|\bhotel\b|\breviewers?\b|\boptional\b", re.I)
_OTHER_DEADLINE = re.compile(rf"(?:{_OTHER.pattern})\W+(?:\w+\W+)?dead-?lines?\b[^.;]*$", re.I)      # "registration deadline:"
_THING_BY = re.compile(r"\b(?:abstracts?|proposals?|papers?|manuscripts?|essays?|articles?|drafts?|applications?)\s+by\W+(?:\w+day\W+)?$", re.I)
_STRUCK = re.compile(r"\b(?:originally|previously|formerly|extended from|was|initial deadline|instead of|old deadline)\b\W*(?:\w+\W+){0,2}$", re.I)
_ABSTRACT = re.compile(r"\babstracts?\b|\bproposals?\b|\bexpressions? of interest\b|\bletters? of (?:intent|interest)\b|\binquir(?:y|ies)\b|"
                       r"\bsynops[ei]s\b|\bpitch(?:es)?\b|\bsummar(?:y|ies)\b", re.I)
_PAPER = re.compile(r"\b(?:full|complete[d]?|final|finished|first)[- ](?:(?:length|draft|research)\s)?(?:papers?|drafts?|manuscripts?|articles?|essays?|chapters?|texts?|versions?|contributions?|submissions?)\b|"
                    r"\bmanuscripts?\b|\barticles?\b|\bessays?\b|\bpapers?\b|\bdrafts?\b|\bchapters?\b", re.I)


@dataclass(frozen=True)
class Due:
    day: dt.date
    what: str | None      # "abstract" (or a proposal), "paper", None where the words do not say


def plain(fragment: str) -> str:
    """The text of a piece of a page, one line for each paragraph, item or cell."""
    fragment = re.sub(r"(?is)<(?:s|del|strike)\b[^>]*>.*?</(?:s|del|strike)>", " ", fragment)     # a date crossed out is not a date
    fragment = re.sub(r"(?i)<(?:br|/p|/li|/h\d|/div|/tr|/td)\b[^>]*>", "\n", re.sub(r"\s+", " ", fragment))
    lines = (" ".join(html.unescape(re.sub(r"<[^>]+>", "", line)).split()) for line in fragment.split("\n"))
    return "\n".join(line for line in lines if line)


def _day(m: re.Match, near: dt.date | None) -> dt.date | None:
    g = m.groupdict()
    try:
        if g["a5"]:
            a, b = int(g["a5"]), int(g["b5"])
            if a == b or max(a, b) > 12:                       # 1/2/2027 is January in one country and February in another
                return dt.date(int(g["y5"]), min(a, b), max(a, b))
            return None
        number = g["m3"] or g["m4"]
        month = int(number) if number else _MONTHS[(g["m1"] or g["m2"])[:3].lower()]
        day, year = int(g["d1"] or g["d2"] or g["d3"] or g["d4"]), g["y1"] or g["y2"] or g["y3"] or g["y4"]
        if year:
            return dt.date(int(year), month, day)
        if near is None:
            return None
        # No year: the one that puts the day nearest to the field's date.
        return min((dt.date(near.year + n, month, day) for n in (-1, 0, 1)), key=lambda d: abs(d - near))
    except ValueError:
        return None


# "An abstract of your paper" and "a paper proposal" are abstracts; "your paper and an abstract" is a paper.
_ABSTRACT_OF_PAPER = re.compile(r"\b(?:abstracts?|proposals?|summar(?:y|ies))\b[^.;:]{0,40}?\b(?:of|for)\b(?: \w+){0,3} papers?\b|\bpapers? (?:abstracts?|proposals?)\b", re.I)
_PAPER_TITLE = re.compile(r"\b(?:title of (?:the|your) paper|papers?['’]?s? titles?)\b", re.I)
_PAPER_AND_ABSTRACT = re.compile(r"\b(?:papers?|manuscripts?|essays?|articles?)\b.{0,120}?\b(?:and|with|includ\w+|accompanied by)\b.{0,25}?\babstracts?\b", re.I)


def _told_apart(text: str) -> str:
    text = _ABSTRACT_OF_PAPER.sub("abstract", _PAPER_TITLE.sub("title", text))
    return _PAPER_AND_ABSTRACT.sub("paper", text)


def _what(text: str) -> str | None:
    """What the words name last: "full papers" in "abstracts by 1 May, full papers by 1 June"."""
    text = _told_apart(text)
    found = [(m.end(), name) for name, pattern in (("abstract", _ABSTRACT), ("paper", _PAPER)) for m in pattern.finditer(text)]
    return max(found)[1] if found else None


def _sentences(line: str) -> list[str]:
    return re.split(r"(?<=[.!?;])\s+(?=[A-Z(\[])(?<!\bno\. )(?<!\bDr\. )(?<!\bProf\. )", line)


def read(text: str, field: dt.date | None = None) -> list[Due]:
    """The dates that the text calls a deadline, the first one first. A date
    without a year is taken only next to `field`, the date the site gives."""
    out: dict[dt.date, str | None] = {}
    lines = text.split("\n")
    for n, line in enumerate(lines):
        for sentence in _sentences(line):
            end = 0
            for m in _DATE.finditer(sentence):
                before, after = sentence[end:m.start()], sentence[m.end():]
                whole_before = sentence[:m.start()]
                end = m.end()
                following = _DATE.search(after)
                after = after[:following.start()] if following else after
                label = ""
                if not re.search(r"\w{3}", re.sub(r"(?i)\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\bon\b", "", whole_before)) and n:
                    label = lines[n - 1] if len(lines[n - 1]) <= 90 and not _DATE.search(lines[n - 1]) else ""   # "Deadline:" on a line of its own
                words = f"{label} {before}"
                day = _day(m, field)
                if not day or _STRUCK.search(before) or re.match(r"\s*(?:[-–—]|to)\s*\d", after):
                    continue
                cues, others = list(_CUE.finditer(words)), list(_OTHER.finditer(words))
                right_after = re.match(rf"[\s,(:–—-]{{0,4}}(?:{_CUE.pattern}|(?:abstract|paper|proposal)s?\b[^.]{{0,20}}\bdeadline)", after[:40], re.I)
                if re.match(r"[\s,(:–—-]{0,4}(?:the )?(?:notif|decision|accept|conference|event|workshop|registration)", after, re.I):
                    continue
                if right_after and not whole_before.strip(" -–—•*:"):
                    # "31 January 2027: abstracts due"
                    if _OTHER.search(after[:80]):
                        continue
                    words = after[:80]
                elif not cues:
                    if others or not _THING_BY.search(words):      # "abstracts by 1 March"
                        continue
                elif _OTHER_DEADLINE.search(words):
                    continue
                elif others and others[-1].start() > cues[-1].start():
                    continue
                elif others and not re.search(r"\bdead-?line\b|\bdue\b|\blater than\b", words[others[-1].end():], re.I):
                    continue
                elif not re.search(r"\bdead-?line\b", words, re.I) and not re.search(
                        r"(?:\bby|\bdue|\buntil|\bbefore|\blater than|\bclos\w+|\bclosing date|\bcut-?off|:|\bon|\bis|\bend of)\W*"
                        r"(?:(?:the|on|midnight|noon|end|of|close|day|at|\d{1,2}(?::\d\d)?\s*(?:[ap]\.?m\.?)?|e\.?s\.?t|aoe|cet|gmt|"
                        r"\(?[a-z]{2,4}\)?|time|eastern|pacific|mountain|central|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\W+)*$", words, re.I):
                    continue
                what = _what(words) or _what(sentence[:m.start()]) or (_what(after[:60]) if right_after else None)
                if day not in out or out[day] is None:
                    out[day] = what
    return [Due(day, out[day]) for day in sorted(out)]


def compare(field: dt.date, start: dt.date | None, dues: list[Due]) -> str | None:
    """Why the date in the site's field cannot be taken as it stands, or None."""
    days = [d.day for d in dues]
    if field in days:
        first = dues[0]
        paper_after = any(d.day == field and d.what == "paper" for d in dues)
        return ABSTRACT_FIRST if first.day < field and first.what == "abstract" and paper_after else None
    if start and field >= start:
        return ON_EVENT
    if not days or any((d.month, d.day) == (field.month, field.day) for d in days):    # the same day of another year: a slip in the text
        return None
    return OTHER_DATE


# ---------- an abstract or a paper ----------

_ABSTRACT_WORD = r"(?:abstracts?|proposals?|expressions? of interest)"
_PAPER_WORD = r"(?:papers?|manuscripts?|essays?|articles?|drafts?)"
_ASK = (r"(?:submit\w*|send\w*|invit\w*|welcom\w*|solicit\w*|submissions? of|e-?mail\w*|provide|upload\w*|consider\w*|call(?:s|ing)? for)")
_FULL_PAPER = re.compile(rf"\b(?:full|complete[d]?|finished|entire)[- ](?:length[- ])?(?:draft )?{_PAPER_WORD}\b", re.I)
# A sentence with one of these is about what comes after the first submission, or about something else.
_LATER = re.compile(r"\b(?:accepted|selected|chosen|successful|after|publish\w*|publication|proceedings|volume|special issue|later|not required|"
                    r"no(?:t)? (?:need|full)|rather than|instead of|do not|based on|eventual|final)\b", re.I)
_NUMBER = r"(?P<n>\d{1,2},\d{3}|\d{3,5}|\d{1,2}\s?k)\b[\s-]*words?\b"
PAPER_WORDS = 1500      # a length from here on is a paper's


def _number(m: re.Match) -> int:
    number = re.sub(r"[,\s]", "", m["n"].lower())
    return int(number[:-1]) * 1000 if number.endswith("k") else int(number)


def _short_for_abstract(sentence: str) -> bool:
    """The sentence gives a length for an abstract or a proposal ("abstracts of 300 words", "a 500-word abstract")."""
    return any(_number(m) < PAPER_WORDS and not re.search(rf"\b{_PAPER_WORD}\b", m["gap"], re.I)
               for pattern in (rf"\b{_ABSTRACT_WORD}\b(?P<gap>[^.;\n]{{0,90}}?)\b{_NUMBER}", rf"\b{_NUMBER}(?P<gap>[\s,()a-z-]{{0,30}}?)\b{_ABSTRACT_WORD}\b")
               for m in re.finditer(pattern, sentence, re.I))


def asked(text: str, dues: list[Due] = ()) -> str | None:
    """What a first submission is: "abstract" (or a proposal), "paper" (with or
    without an abstract beside it), or None where the text does not settle it.
    A paper that has a later deadline of its own in `dues` is not the first one."""
    if dues and dues[0].what == "abstract":
        return "abstract"
    abstract = paper = plain_paper = False
    for sentence in (s for line in text.split("\n") for s in _sentences(line)):
        if re.search(r"\babstracts?\b(?: \S+){0,6} or (?:(?:full|complete)[- ])?(?:length )?papers?\b", sentence, re.I):
            return "abstract"       # either will do
        if _LATER.search(sentence):
            continue
        sentence = _PAPER_TITLE.sub("title", re.sub(r"\b(?:panel|symposium) proposals?\b", "panels", sentence, flags=re.I))
        asks = re.search(rf"\b{_ASK}\b", sentence, re.I)
        abstract = abstract or _short_for_abstract(sentence) or bool(
            re.search(rf"\b{_ASK}\b[^.;]{{0,60}}?\b{_ABSTRACT_WORD}\b|\b{_ABSTRACT_WORD}\b[^.;]{{0,60}}\b(?:submitted|sent|due)\b", sentence, re.I))
        paper = paper or bool(asks and _FULL_PAPER.search(sentence)) \
            or any(_number(m) >= PAPER_WORDS for m in re.finditer(rf"\b{_NUMBER}", sentence, re.I)) \
            or bool(re.search(rf"\bsubmit\w*\W+(?:\w+\W+){{0,3}}{_PAPER_WORD}\b.{{0,120}}\b(?:and|with|includ\w+|accompanied by)\b.{{0,20}}\babstract\b", sentence, re.I))
        plain_paper = plain_paper or bool(re.search(rf"\bsubmit\w*\W+(?:\w+\W+){{0,3}}{_PAPER_WORD}\b|\bsubmissions? of papers\b", sentence, re.I))
    if abstract and any(d.what == "paper" for d in dues[1:]):
        return "abstract"
    # "Papers of 3,500 words with an abstract of 300" is a paper; an abstract alone is one.
    return "paper" if paper or (plain_paper and not abstract) else "abstract" if abstract else None


# ---------- on a listing ----------


def apply(listing: Listing, text: str, check: bool = True) -> None:
    """Put on the listing what its text says is due, and hold it where the text
    and the deadline field do not agree. `check` False only reads what is due:
    for a site whose field is one that its editors fill in."""
    if not listing.deadline:
        return
    dues = read(text, listing.deadline)
    why = compare(listing.deadline, listing.event_start, dues) if check else None
    if not why:
        dues = [d for d in dues if d.day >= listing.deadline]       # an earlier date is another step or another project
    listing.submit = asked(text, dues)
    if why:
        listing.gives, listing.deadline, listing.held, listing.stated = listing.deadline, None, why, [d.day for d in dues]
        return
    if listing.submit:
        listing.dates = [{"date": listing.deadline.isoformat(), "for": listing.submit, "track": "regular"}]
    if dues and dues[0] == Due(listing.deadline, "abstract") and (paper := next((d for d in dues if d.what == "paper"), None)):
        listing.submit = "paper"        # as for conferences: a paper, with an abstract due before it
        listing.dates.append({"date": paper.day.isoformat(), "for": "paper", "track": "regular"})
