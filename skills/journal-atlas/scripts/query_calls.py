#!/usr/bin/env python3
"""
query_calls.py - Open calls for papers, by topic and deadline.

Reads data/calls-for-papers/calls.json, which is part of the repository and of
the plugin but not of the zip for claude.ai, where only the entries are
searched. A call is a notice that somebody
posted: it is not scored, and nothing here judges the event or the journal.

    python scripts/query_calls.py --words "generative AI,large language models,knowledge work"
    python scripts/query_calls.py --words "ethics" --within-days 60 --kind special-issue
    python scripts/query_calls.py --venue synthese

Two places are searched. The dataset holds what aggregators list. The entries
themselves record special issues and submission deadlines that were read on the
venue's own pages; those with a date still to come are printed first.

A term matches when every word of it stands in the call's title, topics, venue
or series. A word of four letters or more also matches the start of a longer
one ("philosoph" finds "philosophy"); a shorter one must match exactly, so that
"AI" does not find "aid". Calls that match more terms come first, then the
nearest deadline.

Left out unless asked for: calls whose deadline has passed on the day of the
search, and calls behind which no institution, journal or entry was found
(`--include-unverified`). The output says how many were left out.

License: MIT
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402

DATA = Path(__file__).resolve().parent / "../../../data/calls-for-papers"
SITE_NAMES = {"philevents": "PhilEvents", "wikicfp": "WikiCFP", "upenn": "UPenn CFP", "linguistlist": "LINGUIST List"}
KINDS = ["special-issue", "journal-call", "publication", "book", "prize", "summer-school", "workshop", "conference", "other"]
CHECKED = {
    "entry": "its venue has an entry in Journal Atlas",
    "listed-host": "host named only by the site that lists the call",
    "evidence": "an institution or journal was found behind it; the call itself was not checked",
    "unverified": "nothing found that shows who is behind it",
}


MONTHS = {name: i for i, name in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
_MONTH = "|".join(MONTHS)
_DATE = re.compile(rf"\b(\d{{4}})-(\d\d)-(\d\d)\b|\b(\d{{1,2}}) ({_MONTH}),? (\d{{4}})\b|\b({_MONTH}) (\d{{1,2}}),? (\d{{4}})\b")
_ENTRY_ROW = re.compile(r"^\|\s*\*\*(Special issues\?|Submission deadline pattern)\*\*\s*\|(.*)\|\s*$", re.MULTILINE)


def dates_in(text: str) -> list[dt.date]:
    """Complete dates only: a day and a month without a year say nothing."""
    found = []
    for m in _DATE.finditer(text):
        y1, m1, d1, d2, m2, y2, m3, d3, y3 = m.groups()
        try:
            found.append(dt.date(int(y1 or y2 or y3), int(m1) if m1 else MONTHS[m2 or m3], int(d1 or d2 or d3)))
        except ValueError:
            continue
    return found


def words_of(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def term_matches(term: str, words: list[str]) -> bool:
    wanted = words_of(term)
    return bool(wanted) and all(
        any(w == have or (len(w) >= 4 and have.startswith(w)) for have in words) for w in wanted)


def checked(call: dict) -> str:
    """How far the venue behind the call could be checked: a key of CHECKED."""
    verification = call.get("verification") or {}
    status = verification.get("status", "unverified")
    signals = verification.get("signals") or []
    if status == "evidence" and signals and all(s.get("basis") == "listed-host" for s in signals):
        return "listed-host"
    return status


def search(calls: list[dict], today: dt.date, terms: list[str] = (), within_days: int | None = None,
           kinds: list[str] = (), venue: str | None = None, include_unverified: bool = False) -> tuple[list[dict], dict]:
    """(matching calls, how many matching ones were left out and why)."""
    found, left_out = [], {"passed": 0, "no_deadline": 0, "unverified": 0}
    for call in calls:
        event = call.get("event") or {}
        words = words_of(" ".join([call.get("title") or "", *(call.get("topics") or []), call.get("venue_name") or "",
                                   call.get("series") or ""]))
        hits = [t for t in terms if term_matches(t, words)]
        if (terms and not hits) or (kinds and call.get("kind") not in kinds) or (venue and call.get("venue") != venue):
            continue
        if not call.get("deadline"):
            left_out["no_deadline"] += 1
            continue
        days = (dt.date.fromisoformat(call["deadline"]) - today).days
        if days < 0:
            left_out["passed"] += 1
            continue
        if within_days is not None and days > within_days:
            continue
        level = checked(call)
        if level == "unverified" and not include_unverified:
            left_out["unverified"] += 1
            continue
        found.append({
            "title": call["title"], "kind": call.get("kind"), "deadline": call["deadline"], "days_left": days,
            "matched": hits, "entry": call.get("venue"), "venue_name": call.get("venue_name"),
            "organizer": call.get("organizer"),
            "place": ", ".join(p for p in (event.get("city"), event.get("country")) if p) or event.get("mode"),
            "checked": level, "checked_means": CHECKED.get(level, level), "official_url": call.get("official_url"),
            "sources": [{"name": SITE_NAMES.get(s["site"], s["site"]), "url": s["url"], "read": s.get("read")}
                        for s in call.get("sources") or []],
        })
    found.sort(key=lambda c: (-len(c["matched"]), c["deadline"], c["title"]))
    return found, left_out


def matching_part(text: str, terms: list[str], today: dt.date) -> str:
    """"3 open calls: A (1 May 2027); B (2 May 2027); C (...)" -> the calls that
    match a term and are still open, when the row lists each with its own date."""
    label, colon, rest = text.partition(": ")
    parts = [p.strip() for p in (rest if re.search(r"\b(?:call|collection|issue|topic)s?$", label, re.I) else text).split("; ")]
    if not terms or len(parts) < 2 or not all(dates_in(p) for p in parts):
        return text
    kept = [p for p in parts if any(term_matches(t, words_of(p)) for t in terms) and max(dates_in(p)) >= today]
    return "; ".join(kept) or text


def topics_met(terms: list[str], journal: dict, hits: list[str]) -> list[str]:
    """The terms that a venue covers: `hits`, and those its topic table has under
    the same or another name ("human-AI": Innovative Human-Technology Interaction)."""
    rows = fit_score.topic_rows(journal)
    paper = fit_score.Paper(topics=list(terms))
    fit_score.expand_topics(paper, [journal])
    return [t for t in terms if t in hits or t in paper.topic_aliases
            or any(term_matches(t, words_of(row)) for row in rows)]


def search_entries(today: dt.date, terms: list[str] = (), within_days: int | None = None,
                   venue: str | None = None) -> list[dict]:
    """Special issues and conference deadlines that the entries record, with a
    date still to come. The text is the entry's own; `next_date` is the first
    date in it that has not passed, which may be an abstract or an event date."""
    found = []
    for path in fit_score.entry_files(fit_score.JOURNALS_ROOT):
        if venue and path.stem != venue:
            continue
        content = path.read_text(encoding="utf-8")
        head = next((line[2:].strip() for line in content.splitlines() if line.startswith("# ")), path.stem)
        for row, cell in _ENTRY_ROW.findall(content):
            links = re.findall(r"\]\((https?://[^)\s]+)\)", cell)
            read = re.search(r"\bread (\d{4}-\d\d-\d\d)", cell)
            text = re.sub(r"\s*\(\[[^\]]*\]\([^)]*\)(?:[^()]|\[[^\]]*\]\([^)]*\))*\)", "", cell)  # the source note
            text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).strip(" *")
            if row == "Special issues?":
                text = matching_part(text, terms, today)
            ahead = sorted(d for d in dates_in(text) if d >= today)
            if not ahead or (within_days is not None and (ahead[0] - today).days > within_days):
                continue
            words = words_of(f"{head} {text}")
            hits = [t for t in terms if term_matches(t, words)]
            if row != "Special issues?":  # a conference takes papers on all its topics
                hits = topics_met(terms, fit_score.parse_journal_file(path), hits)
            if terms and not hits:
                continue
            if fit_score.parse_journal_file(path).get("publication_status") in ("ceased", "closed"):
                break
            found.append({"venue": head, "entry": path.stem, "matched": hits, "next_date": ahead[0].isoformat(),
                          "days_left": (ahead[0] - today).days,
                          "kind": "special-issue" if row == "Special issues?" else "conference",
                          "text": text, "urls": links, "read": read.group(1) if read else None})
    found.sort(key=lambda c: (-len(c["matched"]), c["next_date"], c["venue"]))
    return found


def entries_as_text(found: list[dict], limit: int) -> str:
    lines = [f"{len(found)} entries record a matching special issue or conference deadline still to come"
             + (f", first {limit} shown" if len(found) > limit else "") + ". Read on the venue's own pages."]
    for c in found[:limit]:
        text = c["text"] if len(c["text"]) <= 500 else c["text"][:500].rsplit(" ", 1)[0] + " ... (cut; see the entry)"
        lines += ["", f"- {c['venue']}  [{c['kind']}]", f"  Next date: {c['next_date']} ({c['days_left']} days left)",
                  f"  {text}", f"  Entry: {c['entry']}" + (f"; read {c['read']}" if c["read"] else "")]
        lines += [f"  Page: {url}" for url in c["urls"][:3]]
    return "\n".join(lines)


def as_text(found: list[dict], left_out: dict, as_of: str, limit: int) -> str:
    lines = [f"{len(found)} open calls from aggregator sites match" + (f", first {limit} shown" if len(found) > limit else "")
             + f". Data read up to {as_of}."]
    for c in found[:limit]:
        lines += ["", f"- {c['title']}  [{c['kind']}]", f"  Deadline: {c['deadline']} ({c['days_left']} days left)"]
        for label, value in (("Journal", c["venue_name"]), ("Entry", c["entry"]), ("Organizer", c["organizer"]),
                             ("Place", c["place"]), ("Call's own page", c["official_url"] or "not given by the source")):
            if value:
                lines.append(f"  {label}: {value}")
        lines.append(f"  Checked: {c['checked_means']}")
        lines.append("  Source: " + "; ".join(f"{s['name']} {s['url']}" for s in c["sources"]))
    lines += ["", f"Left out: {left_out['unverified']} with nothing found behind them (--include-unverified shows them), "
                  f"{left_out['passed']} past their deadline, {left_out['no_deadline']} without a deadline.",
              "Dates are as the source site gives them and can be wrong or changed; some calls also have an earlier "
              "abstract deadline. Confirm every date on the call's own page before planning around it."]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Open calls for papers, by topic and deadline.")
    ap.add_argument("--words", default="", help="terms separated by commas; a call matching any of them is listed")
    ap.add_argument("--within-days", type=int, default=None, help="only deadlines at most this many days away")
    ap.add_argument("--kind", default="", help="kinds separated by commas: " + ", ".join(KINDS))
    ap.add_argument("--venue", default=None, help="file name of an entry, without .md")
    ap.add_argument("--include-unverified", action="store_true", help="also list calls with nothing found behind them")
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--today", type=dt.date.fromisoformat, default=None, help="search as on this date (YYYY-MM-DD)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    today = args.today or dt.date.today()
    terms = [t.strip() for t in args.words.split(",") if t.strip()]
    kinds = [k.strip() for k in args.kind.split(",") if k.strip()]
    if unknown := [k for k in kinds if k not in KINDS]:
        ap.error(f"unknown kind: {', '.join(unknown)}; choose from {', '.join(KINDS)}")
    recorded = [c for c in search_entries(today, terms, args.within_days, args.venue) if not kinds or c["kind"] in kinds]
    path = DATA / "calls.json"
    if not path.is_file():
        note = ("Calls listed by aggregator sites are not part of this copy. They are in the repository, "
                "data/calls-for-papers/: https://github.com/Zaious/journal-atlas")
        print(json.dumps({"from_entries": recorded[:args.limit], "calls": None, "note": note}, ensure_ascii=False, indent=2)
              if args.json else entries_as_text(recorded, args.limit) + "\n\n" + note)
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    found, left_out = search(data["calls"], today, terms, args.within_days, kinds, args.venue, args.include_unverified)
    if args.json:
        print(json.dumps({"from_entries": recorded[:args.limit], "as_of": data["as_of"], "matches": len(found), "left_out": left_out,
                          "calls": found[:args.limit]}, ensure_ascii=False, indent=2))
    else:
        print(entries_as_text(recorded, args.limit) + "\n")
        print(as_text(found, left_out, data["as_of"], args.limit))
    return 0


if __name__ == "__main__":
    sys.exit(main())
