"""The open calls that the entries record, one item per call.

An entry has a row "Special issues?" (journals) or "Submission deadline
pattern" (conferences), read on the venue's own pages. One row can name ten
calls. This module cuts a row into single calls: title, first date an author
has to meet, what is due on it, later dates, the venue's page and the date that
page was read. Nothing is fetched and nothing is stored: every item is made
from the entry each time, so an entry that is corrected corrects its calls.

A row is cut only where each title stands beside its own date in a form listed
below. Where it does not (dates of several calls in one phrase, a date without a
year, a number of calls that does not fit the number found, a call for
proposals from guest editors), the row is kept whole and nothing is guessed;
`read_row` says why.

    1 open call: A (1 May 2027)
    2 open calls: A (deadline 1 May 2027); B (abstracts by 1 March 2027; papers by 1 June 2027)
    Open: "A", deadline 1 May 2027; "B", by 2 May 2027

A call whose abstract deadline has passed, or that takes papers by invitation,
is not open to a new author: it is left out.

The conditions of the venue (fees, length limit, rule on text written with AI)
come from the same entry through fit_score.py and are given with each call.

License: MIT
"""
from __future__ import annotations

import datetime as dt
import functools
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fit_score  # noqa: E402

MONTHS = {name: i for i, name in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
_MONTH = "|".join(MONTHS)
DATE = rf"(?:\d{{4}}-\d\d-\d\d|\d{{1,2}} (?:{_MONTH}),? \d{{4}}|(?:{_MONTH}) \d{{1,2}},? \d{{4}})"
_DATE = re.compile(rf"\b(\d{{4}})-(\d\d)-(\d\d)\b|\b(\d{{1,2}}) ({_MONTH}),? (\d{{4}})\b|\b({_MONTH}) (\d{{1,2}}),? (\d{{4}})\b")
_ROW = re.compile(r"^\|\s*\*\*(Special issues\?|Submission deadline pattern)\*\*\s*\|(.*)\|\s*$", re.MULTILINE)
_NUMBERS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}

# What stands before the first colon when it announces a list of calls and is not the title of one.
_LEAD_WORD = re.compile(r"\b(?:calls?|collections?|issues?|open|yes|submissions?|deadlines?)\b", re.I)
_COUNT = re.compile(rf"\b(\d{{1,2}}|{'|'.join(_NUMBERS)}) (?:more |special |curated |open )*(?:calls?|collections?)\b", re.I)
_NOT_FOR_AUTHORS = re.compile(r"\bproposals?\b", re.I)
# What stands before a date and is not the title of one call: "Many open Collections (page 1 of 64 ...)".
_NOT_A_TITLE = re.compile(r"^(?:many|several|collections?)\b|\bproposals?\b|\bthe journal publishes\b|[.!] [A-Z]", re.I)
_CLOSED = re.compile(r"abstract (?:deadline|stage|date)[^;)]*\b(?:passed|closed)\b|\bby invitation\b|\babstracts were accepted\b", re.I)
_NO_DATE = re.compile(r"\bno closing date\b|\bongoing\b|\bno deadline\b", re.I)
_BEFORE_DATE = (r"(?:(?:final |initial |first )?(?:submission |manuscript |abstract )?deadline:?|closes(?: on)?|by|until|extended to|due|"
                r"(?:first |full )?(?:submissions?|manuscripts?|papers?)(?: are)? (?:due|by)|abstracts(?: of [\d,\u2013-]+ words)? by)")
_STATED = re.compile(rf"^(?P<title>.+?)\s*(?:,|;|\u2014|\u2013)\s*(?P<said>{_BEFORE_DATE} {DATE}|{DATE})(?P<rest>.*)$", re.S)
_STAGES = ((r"proposal", "proposal"), (r"abstract|metadata|title|registration|enrollment|submission form", "abstract"),
           (r"manuscript|paper|submission(?! form)", "manuscript"))


def dates_in(text: str) -> list[dt.date]:
    """Complete dates only: a day and a month without a year say nothing."""
    return [d for d, _, _ in _dated(text)]


def _dated(text: str) -> list[tuple[dt.date, int, int]]:
    found = []
    for m in _DATE.finditer(text):
        y1, m1, d1, d2, m2, y2, m3, d3, y3 = m.groups()
        try:
            found.append((dt.date(int(y1 or y2 or y3), int(m1) if m1 else MONTHS[m2 or m3], int(d1 or d2 or d3)), m.start(), m.end()))
        except ValueError:
            continue
    return found


def _outside(text: str, separator: str) -> list[str]:
    """`text` cut at a separator that stands outside brackets."""
    parts, depth, start = [], 0, 0
    for i, c in enumerate(text):
        depth += (c in "([") - (c in ")]")
        if depth <= 0 and text.startswith(separator, i):
            parts.append(text[start:i])
            start = i + len(separator)
    return [p.strip() for p in parts + [text[start:]] if p.strip()]


def _brackets(text: str) -> list[tuple[str, str, str]]:
    """(before, inside, after) for every bracket of the outer level."""
    out, depth, start = [], 0, 0
    for i, c in enumerate(text):
        if c == "(":
            start = i if depth == 0 else start
            depth += 1
        elif c == ")" and depth:
            depth -= 1
            if depth == 0:
                out.append((text[:start].rstrip(), text[start + 1:i], text[i + 1:]))
    return out


def _stage(text: str) -> str | None:
    """What is due, from the words nearest to the date."""
    best = max(((m.start(), name) for pattern, name in _STAGES for m in re.finditer(pattern, text, re.I)), default=None)
    return best[1] if best else None


def _stages(note: str, lead: str = "") -> list[dict] | None:
    """[{date, for}] for the dates in a note, in the order of the dates; None when a second date has no label."""
    out, end = [], 0
    dated = _dated(note)
    for n, (day, start, stop) in enumerate(dated):
        before = note[end:start]
        after = note[stop:dated[n + 1][1] if n + 1 < len(dated) else len(note)]
        end = stop
        if re.search(r"\bopens?(?: on)?\s*$|\bto appear\b|\bpublication\b", before, re.I):
            continue
        out.append({"date": day, "for": _stage(before) or _stage(re.split(r"[;,)]", after)[0])})
    if len(out) > 1 and all(s["for"] is None for s in out) and len(out) == 2 and "abstract date; full manuscript date" in lead:
        out[0]["for"], out[1]["for"] = "abstract", "manuscript"
    if "dates for the full manuscript" in lead:
        out = [{**s, "for": s["for"] or "manuscript"} for s in out]
    if len(out) > 1 and any(s["for"] is None for s in out[1:]) and any(s["for"] is None for s in out[:1]):
        return None
    return sorted(out, key=lambda s: s["date"])


def _split(cell: str) -> tuple[str, str]:
    """(lead, body): "2 open calls: A (...); B (...)" -> ("2 open calls", "A (...); B (...)")."""
    lead, colon, rest = cell.partition(": ")
    if colon and _LEAD_WORD.search(lead) and not re.search(r"[\"\u201c(]", re.sub(r"\([^()]*\)", "", lead)):
        return lead, rest
    return "", cell


def _plain(cell: str) -> str:
    """The row without its links, source notes and marks of emphasis."""
    text = " ".join(fit_score._drop_source_notes(cell).replace("*", "").split())
    return re.sub(r",? (?:retrieved|read) \d{4}-\d\d-\d\d", "", text).strip()


def read_row(cell: str) -> tuple[list[dict], str | None]:
    """(calls, None) or ([], why the row is kept whole).

    Each call: title, stages [{date, for}], closed (a new author can no longer
    take part), and dated False for one that gives no closing date."""
    text = _plain(cell)
    if re.match(r"No (?:special|open|call)", text):
        return [], "the row says that no special issue is open"
    lead, body = _split(text)
    if _NOT_FOR_AUTHORS.search(lead):
        return [], "a call for proposals"
    if re.search(r"\be\.g\.", body):
        return [], "an example of several calls"
    # "A" (1 May 2027), "B" (2 May 2027) and "C" (3 May 2027)
    body = re.sub(r"\)(?:,? and|,) (?=[\"'\u201c\u2018])", "); ", body)
    # What follows the list in sentences of its own is not part of it.
    cut = re.search(r"(?:(?<=[)\d])| )\. (?=[A-Z])", body)
    body = body[:cut.start()] if cut else body.rstrip(". ")

    shared = re.search(rf"\ball with the deadline ({DATE})$", lead)
    segments: list[str] = []
    for part in _outside(body, "; "):
        if segments and re.match(rf"{_BEFORE_DATE} {DATE}", part, re.I):   # "A, in Chinese or English; deadline 1 May 2027"
            segments[-1] += "; " + part
        else:
            segments.append(part)
    calls, undated = [], 0
    for segment in segments:
        # The note is the last bracket that holds a date or says there is none; one before it belongs to the title.
        note = next((b for b in reversed(_brackets(segment)) if _dated(b[1]) or _NO_DATE.search(b[1])), None)
        said = None if note and _dated(note[1]) and not _dated(note[0]) else _STATED.match(segment)
        if shared and not _dated(segment):
            title, stages, rest, closed = segment, [{"date": _dated(shared.group(1))[0][0], "for": None}], "", False
        elif said:
            title = said.group("title")
            stages, rest = _stages(said.group("said"), lead), said.group("rest")
            closed = bool(_CLOSED.search(rest))
            if not closed and _dated(re.sub(r"\bto appear in\b.*", "", rest)):
                return [], "a second date outside brackets"
        elif note and _dated(note[1]):
            title, words, rest = note
            if _dated(title) or _dated(rest):
                return [], "a date outside the brackets of its call"
            stages = _stages(words, lead)
            closed = bool(_CLOSED.search(words))
            if re.search(r"\bpriority\b|\bpassed on the retrieval date\b", words):
                undated += 1
                continue
        elif re.search(r"\banother\b.*\bclosed on\b", segment):
            continue
        elif not _dated(segment):
            undated += bool(_NO_DATE.search(segment))
            continue
        else:
            return [], "a date that does not stand beside one title"
        if stages is None:
            return [], "two dates and nothing that says what each is for"
        title = title.strip(" ,;:").strip("\"'\u201c\u201d\u2018\u2019").strip(" ,")
        if not stages or not title or len(title) > 220 or _NOT_A_TITLE.search(title):
            return [], "no title of one call beside the date"
        if re.search(rf"\b\d{{1,2}} (?:{_MONTH})\b(?!,? \d{{4}})", title + rest):
            return [], "a date without a year"
        calls.append({"title": title, "stages": stages, "closed": closed})
    said_count = _COUNT.search(lead)
    if said_count:
        number = said_count.group(1).lower()
        number = _NUMBERS.get(number) or int(number)
        if number != len(calls) + undated:
            return [], f"the row says {number} and {len(calls) + undated} were found"
    if not calls:
        return [], "no call with a date of its own"
    return calls, None


def read_deadlines(cell: str) -> list[dict]:
    """A conference's rounds, each as [{date, for}] in the order they stand.

    "abstract 22 January, paper 1 February 2027" is one round: a day and a month
    that stand before a complete date in the same part take its year when they
    are not later in it."""
    text = _plain(cell)
    rounds = []
    for part in re.split(r"; |(?<=\d)\. ", text):
        full = _dated(part)
        if not full:
            continue
        dated = [(d, s, e) for d, s, e in full]
        for m in re.finditer(rf"\b(\d{{1,2}}) ({_MONTH})\b(?!,? \d{{4}})", part):
            after = next((d for d, s, _ in full if s > m.start()), None)
            if after is None:
                continue
            try:
                day = dt.date(after.year, MONTHS[m.group(2)], int(m.group(1)))
            except ValueError:
                continue
            if day <= after:
                dated.append((day, m.start(), m.end()))
        dated.sort(key=lambda x: x[1])
        stages, end = [], 0
        for day, start, stop in dated:
            before = part[end:start]
            end = stop
            if re.search(r"\bopens\b|\bupdates until\b|\bcut-off\b|\bextended from\b|\bsupplementary\b", before):
                continue
            stages.append({"date": day, "for": _stage(before)})
        # an abstract starts a round; without one, every date is a round of its own
        for stage in stages:
            follows = bool(rounds) and (rounds[-1]["part"] == part or re.match(r"(?:full )?papers? ", part))
            if follows and any(s["for"] == "abstract" for s in rounds[-1]["stages"]):
                rounds[-1]["stages"].append(stage)
            else:
                rounds.append({"part": part, "stages": [stage]})
    return [r["stages"] for r in rounds]


POLICY_LENGTH = 420


def _ai_policy(content: str) -> str | None:
    """The start of the entry's summary of the venue's AI policy, cut at a sentence or a clause."""
    text = fit_score.table_cell(fit_score._extract_subsection(content, "AI Policy"), r"Summary\b")
    if not text or re.search(r"\bstates? no rule\b", text):
        return None
    text = re.sub(r"\s+([.;,])", r"\1", text.replace("*", "")).strip()
    if len(text) <= POLICY_LENGTH:
        return text
    ends = [m.end() for m in re.finditer(r"(?<!\be\.g)(?<!\bi\.e)[.;](?=\s)", text[:POLICY_LENGTH + 1])]
    if ends and ends[-1] > POLICY_LENGTH // 2:
        return text[:ends[-1]].rstrip(";.") + " ..."
    return text[:POLICY_LENGTH].rsplit(" ", 1)[0] + " ..."


def conditions(journal: dict, content: str) -> dict:
    """What the entry says a paper here costs, how long it may be, and what it
    may owe to AI. Every "not known" stays None."""
    # The same reader as the scorer's, so that the two cannot disagree about a venue.
    charges = journal.get("charges") or ()
    owed = [c for c in charges if c.applies != fit_score.CHARGE_CONDITIONAL]

    def amount_of(at_submission: bool) -> str | None:
        found = [c.amount if c.low is not None else "amount not read" for c in owed
                 if (c.kind == "submission fee") == at_submission]
        return " and ".join(found) or None

    apc, other = journal.get("apc_usd_oa"), journal.get("apc_other")
    if any(c.kind == "publication fee" for c in owed) and journal.get("oa_model") == fit_score.OA_UNKNOWN:
        apc = other = None  # given as page_charge: not a price for open access
    to_publish = fit_score.effective_apc(journal, False)
    free = None if to_publish is None and not other else to_publish == 0
    return {
        "oa_model": journal.get("oa_model"),
        "apc": other or (f"USD {apc:,}" if apc else "0" if apc == 0 else None),
        "submission_fee": amount_of(True),
        "page_charge": amount_of(False),  # page charges and publication fees
        # What only a longer paper, or one with colour or the like, pays; in the entry's words.
        "extra_charges": [c.text for c in charges if c.applies == fit_score.CHARGE_CONDITIONAL],
        # True: a paper can appear here without a payment, extra_charges apart. None: the entry does not say.
        "no_fee": False if owed else free,
        # "none", "charged", or None: the entry does not record whether one is asked for.
        "submission_fee_status": journal.get("submission_fee_status"),
        "fee_cover": journal.get("fee_cover"),  # who may pay it instead of the author
        "word_limit": journal.get("word_limit"), "character_limit": journal.get("character_limit"),
        # "banned", "editing_only", "limited", or None: the entry records none of them. None is not a permission, and it is not "no policy":
        # most such venues ask for disclosure, which `ai_policy` says in the entry's words (None: no rule was found).
        "ai_text_rule": journal.get("ai_text_rule"),
        "ai_policy": _ai_policy(content),
        "ai_permission_needed": journal.get("has_ai_permission_gate"),
    }


def _slug(text: str) -> str:
    return "-".join(re.findall(r"[^\W_]+", text.lower()))[:60].strip("-")


@functools.lru_cache(maxsize=4)
def _read_all(root: Path) -> tuple[list[dict], list[dict]]:
    items, whole = [], []
    for path in fit_score.entry_files(root):
        content = path.read_text(encoding="utf-8")
        rows = _ROW.findall(content)
        if not any(_DATE.search(cell) for _, cell in rows):
            continue
        journal = fit_score.parse_journal_file(path)
        if journal.get("publication_status") in fit_score.NOT_A_TARGET:
            continue
        is_event = any(row != "Special issues?" for row, _ in rows)
        base = {"venue": journal["name"], "entry": path.stem}
        for row, cell in rows:
            links = re.findall(r"\[([^\]]*)\]\((https?://(?:[^()\s]|\([^()\s]*\))+)\)", cell)
            urls = list(dict.fromkeys([u for _, u in links] or re.findall(r"https?://[^\s(),;]+", cell)))
            read = re.search(r"\b(?:read|retrieved)(?: in a real browser)?(?: on)? (\d{4}-\d\d-\d\d)", cell)
            facts = {**base, "read": read.group(1) if read else None}
            text = _plain(cell)
            if row == "Special issues?":
                calls, why = read_row(cell)
                if why:
                    whole.append({**facts, "kind": "conference" if is_event else "special-issue", "text": text, "urls": urls,
                                  "why": why, "dates": dates_in(text), "conditions": conditions(journal, content)})
                    continue
                # A link that carries a label of its own belongs to one call, and so does "source 2" where there is one number for each call.
                labels = [label.strip().lower() for label, _ in links]
                own = len(links) == len(calls) > 1 and (labels == [f"source {n}" for n in range(1, len(calls) + 1)]
                                                        or not any(re.match(r"source\b", label) for label in labels))
                for n, call in enumerate(calls):
                    items.append({**facts, "kind": "conference" if is_event else "special-issue", "title": call["title"],
                                  "stages": call["stages"], "closed": call["closed"], "urls": [links[n][1]] if own else urls,
                                  "text": text, "conditions": conditions(journal, content)})
            else:
                for stages in read_deadlines(cell):
                    items.append({**facts, "kind": "conference", "title": journal["name"], "stages": stages, "closed": False,
                                  "urls": urls, "text": text, "conditions": conditions(journal, content)})
    return items, whole


def open_calls(today: dt.date, root: Path | None = None) -> tuple[list[dict], list[dict]]:
    """(the calls a new author can still answer, the rows kept whole that hold a date to come).

    A call is open until the first date an author has to meet; when that has
    passed, a later date for the full paper does not open it again."""
    items, whole = _read_all(root or fit_score.JOURNALS_ROOT)
    calls, seen = [], set()
    for item in sorted(items, key=lambda i: (i["stages"][0]["date"], i["entry"], i["title"])):
        first = item["stages"][0]
        if item["closed"] or first["date"] < today:
            continue
        if item["kind"] == "conference" and item["title"] == item["venue"]:
            if item["entry"] in seen:  # the next round only
                continue
            seen.add(item["entry"])
        calls.append({
            "id": f"{item['entry']}--{_slug(item['title'])}" if item["title"] != item["venue"] else item["entry"],
            "title": item["title"], "venue": item["venue"], "entry": item["entry"], "kind": item["kind"],
            "deadline": first["date"].isoformat(), "days_left": (first["date"] - today).days, "deadline_for": first["for"],
            "later": [{"date": s["date"].isoformat(), "for": s["for"]} for s in item["stages"][1:]],
            "urls": item["urls"], "read": item["read"], "text": item["text"], **item["conditions"]})
    rows = []
    for row in whole:
        ahead = sorted(d for d in row["dates"] if d >= today)
        if ahead and not row["why"].startswith("the row says that no"):
            rows.append({"venue": row["venue"], "entry": row["entry"], "kind": row["kind"], "next_date": ahead[0].isoformat(),
                         "days_left": (ahead[0] - today).days, "text": row["text"], "urls": row["urls"], "read": row["read"],
                         "why_whole": row["why"], **row["conditions"]})
    return calls, sorted(rows, key=lambda r: (r["next_date"], r["entry"]))
