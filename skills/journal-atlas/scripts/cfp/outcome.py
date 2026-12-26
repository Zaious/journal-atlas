"""What becomes of a paper that a conference accepts.

What an author sends (an abstract, a paper) and what comes of it are two
questions: some conferences take full papers and publish none, some publish
abstracts. The answer is one or more of TYPES, each with where it appears:

    journal      every accepted paper of that route is an article of a journal
    proceedings  accepted papers are published in proceedings
    abstracts    only abstracts are published
    selected     some papers are invited or recommended to a journal or a
                 volume afterwards, which reviews them again: no promise
    none         nothing is published
    unstated     the page was read and does not say

It is about the papers of the main round, not about posters, demos or
workshops. A conference nobody has looked at has no answer at all, which is
not the same as "unstated", and neither means that nothing is published.

An entry says it in the row "Where accepted papers appear"; for a conference
without an entry it is in data/calls-for-papers/outcomes.json.

License: MIT
"""
from __future__ import annotations

import datetime as dt
import re

ROW = "Where accepted papers appear"
LABELS = {"Journal": "journal", "Proceedings": "proceedings", "Abstracts": "abstracts", "Selected papers": "selected",
          "Not published": "none", "Not stated": "unstated"}
TYPES = tuple(LABELS.values())
ALONE = ("none", "unstated")     # an answer of its own, with no place
MAX_WHERE = 140

_ROW = re.compile(rf"^\|\s*\*\*{ROW}\*\*\s*\|(.*)\|\s*$", re.MULTILINE)
_LINK = re.compile(r"\]\((https?://[^)\s]+)\)")
_READ = re.compile(r"\bread (\d{4}-\d\d-\d\d)")
_SOURCE = re.compile(r"\s*\(\[source\b.*$", re.S)


def problems(found) -> list[str]:
    """What is wrong with an outcome: {"results": [{"type", "where"}], "pages": [...], "read": date}."""
    if not isinstance(found, dict) or set(found) != {"results", "pages", "read"}:
        return ["has exactly 'results', 'pages' and 'read'"]
    out = []
    results, pages = found["results"], found["pages"]
    if not isinstance(results, list) or not results or not all(isinstance(r, dict) for r in results):
        return ["'results' is a list with at least one result"]
    types = [r.get("type") for r in results]
    if len(set(types)) != len(types):
        out.append("names a type twice")
    if len(types) > 1 and set(types) & set(ALONE):
        out.append("'none' and 'unstated' stand alone")
    for r in results:
        if r.get("type") not in TYPES:
            out.append(f"type '{r.get('type')}' is not one of {list(TYPES)}")
        elif r["type"] in ALONE:
            if set(r) != {"type"}:
                out.append(f"'{r['type']}' names no place")
        elif set(r) != {"type", "where"} or not isinstance(r["where"], str) or not 0 < len(r["where"].strip()) <= MAX_WHERE:
            out.append(f"'{r['type']}' says where, in at most {MAX_WHERE} characters")
    if not isinstance(pages, list) or not pages or not all(isinstance(p, str) and re.fullmatch(r"https?://\S+", p) for p in pages):
        out.append("'pages' holds the address of every page it was read on")
    try:
        dt.date.fromisoformat(found["read"])
    except (TypeError, ValueError):
        out.append("'read' is the date the page was read, YYYY-MM-DD")
    return out


def read_cell(cell: str) -> dict | None:
    """The outcome in an entry's cell; None for a blank. A cell in another form is an error, not a guess."""
    text = cell.strip()
    if not text or text.startswith("*(pending"):
        return None
    read, results = _READ.search(text), []
    for part in _SOURCE.sub("", text).split("; "):
        label, colon, where = part.partition(": ")
        kind = LABELS.get(label.strip())
        if kind is None:
            raise ValueError(f"'{part}' does not start with one of: {', '.join(LABELS)}")
        results.append({"type": kind, **({"where": where.strip()} if colon else {})})
    found = {"results": results, "pages": list(dict.fromkeys(_LINK.findall(text))), "read": read.group(1) if read else None}
    if wrong := problems(found):
        raise ValueError("; ".join(wrong))
    return found


def of_entry(content: str) -> dict | None:
    """What an entry says in its row; None when it has no row or a blank one."""
    row = _ROW.search(content)
    return read_cell(row.group(1)) if row else None


def types_of(found: dict | None) -> list[str]:
    return [r["type"] for r in found["results"]] if found else []


_WORDS = {"journal": "published in a journal", "proceedings": "published in proceedings", "abstracts": "only abstracts are published",
          "selected": "some papers are invited or recommended to a journal or volume, with a new review", "none": "nothing is published",
          "unstated": "the page read does not say"}


def in_words(found: dict | None) -> str:
    """One line for a reader of the command line."""
    if not found:
        return "not recorded here; ask or read the call"
    return "; ".join(_WORDS[r["type"]] + (f": {r['where']}" if r.get("where") else "") for r in found["results"]) + f" (read {found['read']})"
