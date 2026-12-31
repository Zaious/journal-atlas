#!/usr/bin/env python3
"""Read the own page of each open call that came from a publisher's list, and print
what the list does not say: an abstract that is due first, or a circle of
authors outside of which nobody can submit.

A publisher's list has one date for a call. On 2026-12-31 the pages of 281 calls
were read, and 23 of them could no longer be entered, or never by everybody:
abstracts had been due months before, or only the papers of one conference were
taken. Run this after collect_calls.py has read a list again.

    python scripts/check_call_pages.py                # calls whose page is new since the last run
    python scripts/check_call_pages.py --all          # also those whose page was read before
    python scripts/check_call_pages.py --site springer

It decides nothing. Somebody reads what it prints and writes a correction into
data/calls-for-papers/overrides.json; a call with a correction is not printed
again. Only sites that answer a program are read (SITES); the pages of the others
are read in a browser, together with their lists.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cfp import fetch  # noqa: E402

DATA = Path(__file__).resolve().parents[3] / "data" / "calls-for-papers"
SITES = ("springer", "taylor-francis")
MAX_SHOWN = 3   # passages of one page
MAX_AGE_DAYS = 30.0

_STEP = re.compile(
    r"\b(?:extended abstracts?|abstracts?|proposals?|expressions? of interest|letters? of intent)\b|"
    r"\binvitation[- ]only\b|\bby invitation\b|\binvited (?:authors|papers|contributions|manuscripts)\b|"
    r"\bonly (?:invites|papers (?:from|of|presented)|participants|accepts)\b|\bpresented at\b|\bparticipants of\b|"
    r"\bselected (?:authors|papers)\b", re.I)
# What makes such a word a condition: a date, a limit or a choice beside it.
_CONDITION = re.compile(
    r"\b20\d\d\b|\b(?:january|february|march|april|june|july|august|september|october|november|december)\b|"
    r"\bonly\b|\binvit|\bselected\b|\bfirst submit\b", re.I)


def text_of(page: str) -> str:
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


def passages(text: str) -> list[str]:
    """The places that name an earlier step or a closed circle, a few of them."""
    found, last = [], -300
    for m in _STEP.finditer(text):
        around = text[max(0, m.start() - 110):m.end() + 160]
        if m.start() - last >= 300 and _CONDITION.search(around):
            found.append(around)
            last = m.start()
    return found[:MAX_SHOWN]


def to_read(calls: list[dict], corrected: set[str], sites: tuple[str, ...]) -> list[tuple[dict, str]]:
    return [(c, s["url"]) for c in calls if c["status"] == "open" for s in c["sources"]
            if s["site"] in sites and s["url"] not in corrected]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", action="append", choices=SITES, help="read only the calls of this site (repeatable)")
    ap.add_argument("--all", action="store_true", help="print the calls whose page was read in an earlier run too")
    ap.add_argument("--delay", type=float, default=fetch.DEFAULT_DELAY, help="seconds between requests")
    ap.add_argument("--cache-dir", type=Path, default=fetch.DEFAULT_CACHE, help="where pages are kept between runs")
    ap.add_argument("--dir", type=Path, default=DATA, help="the calls-for-papers directory")
    args = ap.parse_args(argv)

    calls = json.loads((args.dir / "calls.json").read_text(encoding="utf-8"))["calls"]
    overrides = json.loads((args.dir / "overrides.json").read_text(encoding="utf-8"))
    corrected = {o["url"] for o in overrides.get("calls", [])}
    fetcher = fetch.Fetcher(cache_dir=args.cache_dir, delay=args.delay)
    read = shown = failed = 0
    refused = set()  # sites that said no: nothing more is asked of them
    for call, url in to_read(calls, corrected, tuple(args.site or SITES)):
        if url.split("/")[2] in refused:
            continue
        before = fetcher.requests
        try:
            page = fetcher.get(url, max_age_days=MAX_AGE_DAYS)
        except (fetch.FetchError, fetch.Refused) as exc:
            if isinstance(exc, fetch.Refused):
                refused.add(url.split("/")[2])
            failed += 1
            print(f"not read: {call['id']} {url}: {exc}")
            continue
        read += 1
        found = passages(text_of(page)) if args.all or fetcher.requests > before else []
        if found:
            shown += 1
            print(f"\n{call['id']}  {call['title']}\n  in the list: {call.get('submit') or 'due'} {call['deadline']}  {url}")
            print(*(f"  ... {p}" for p in found), sep="\n")
    print(f"\n{dt.date.today()}: {read} pages read, {shown} with something to look at, {failed} not read")
    return 1 if failed else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
