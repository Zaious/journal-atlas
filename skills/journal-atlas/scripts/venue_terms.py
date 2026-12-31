#!/usr/bin/env python3
"""
venue_terms.py - The calls that the entries record, as the site shows them.

Beside each call stand three answers from its venue's entry: whether an author
has to pay, how long a manuscript may be, and whether text drafted by AI is
accepted. An answer the entry does not give is null, "not stated". The fees come
from author_fees.py, the calls and the other conditions from cfp/official.py;
the skill's query_calls.py reads both too. This module adds the field and the
publisher to filter by.

    python scripts/venue_terms.py --json
    python scripts/venue_terms.py --calls 2027-01-15
    python scripts/venue_terms.py synthese

License: MIT
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_notice  # noqa: E402
import author_fees  # noqa: E402
import fit_score  # noqa: E402
import query_calls  # noqa: E402
from cfp import official  # noqa: E402

# One name for a publisher and its imprints; the first one named in the cell counts.
_HOUSES = [
    ("Springer Nature", r"springer|biomed central|\bBMC\b|nature portfolio|palgrave"),
    ("Elsevier", r"elsevier|cell press|lancet"),
    ("Taylor & Francis", r"taylor ?& ?francis|routledge|informa uk"),
    ("Sage", r"\bsage\b"),
    ("Wiley", r"wiley|blackwell"),
    ("Oxford University Press", r"oxford university press"),
    ("Cambridge University Press", r"cambridge university press"),
    ("ACM", r"association for computing machinery|\bACM\b"),
    ("IEEE", r"institute of electrical and electronics|\bIEEE\b"),
    ("American Psychological Association", r"american psychological association"),
    ("Emerald", r"emerald"),
    ("De Gruyter", r"de gruyter"),
    ("MIT Press", r"\bMIT press"),
    ("MDPI", r"\bMDPI\b|multidisciplinary digital publishing"),
]


def house_of(publisher: str) -> str | None:
    found = [(m.start(), name) for name, pattern in _HOUSES if (m := re.search(pattern, publisher, re.IGNORECASE))]
    return min(found)[1] if found else re.split(r"[.;,(（—]| on behalf ", publisher)[0].strip() or None


def _plain(cell: str) -> str:
    cell = re.sub(r"\s*\(\[[^\]]*\]\([^)]*\)[^)]*\)", "", cell)
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cell).replace("**", "").strip()


_NO_LENGTH = re.compile(r"\b(?:not|none|nothing|no\b[^.;]{0,60})\s(?:is |was |be |were )?(?:stated|found|given|seen|published|listed|recorded|confirmed|specified)\b|\b(?:pending|blank)\b", re.I)
_PAGES = re.compile(r"\b\d+\s(?:[\w-]+\s){0,3}pages\b", re.I)


def length_note(content: str) -> str | None:
    """What an entry without a word count says about length: "No overall limit", a limit in pages. None: nothing on record."""
    cell = ai_notice.plain(fit_score.table_cell(content, r"Word limit\b") or "", None)
    if not cell or (_NO_LENGTH.search(cell[:90]) and not _PAGES.search(cell)):
        cell = ai_notice.plain(fit_score.table_cell(content, r"Page limit\b") or "", None)
    if not cell or (_NO_LENGTH.search(cell[:90]) and not _PAGES.search(cell)):
        return None
    if len(cell) <= 160:
        return cell.rstrip(".")
    ends = [m.start() for m in re.finditer(r"[.;](?=\s)", cell[:160]) if cell[:m.start()].count("(") == cell[:m.start()].count(")")]
    kept = cell[:ends[-1]] if ends else ""
    if not kept or (_NO_LENGTH.search(kept) and not _PAGES.search(kept)):  # "No word limit stated": the limit in pages comes after it
        kept = cell[:160].rsplit(" ", 1)[0]
    return kept + " …"


def terms_of(path: Path) -> dict:
    content = path.read_text(encoding="utf-8")
    journal = fit_score.parse_journal_file(path)
    conditions = official.conditions(journal, content)
    return {
        "name": journal["name"],
        "field": path.parent.name,
        "publisher": house_of(_plain(fit_score.table_cell(content, r"Publisher\b") or "")),
        "fee": author_fees.read(content, journal),
        "words": conditions["word_limit"],
        "characters": conditions["character_limit"],
        "length_note": None if conditions["word_limit"] or conditions["character_limit"] else length_note(content),
        "ai_text": conditions["ai_text_rule"],  # "banned", "editing_only", "limited" or None: not stated
        "ai_notice": ai_notice.notice(content),  # where ai_text is None: what else it says about AI, for display only
        "ai_policy": conditions["ai_policy"] and ai_notice.supporting_words(content),  # what the entry says about AI; None: no rule on record
    }


@functools.lru_cache(maxsize=1)
def _paths() -> dict[str, Path]:
    return {path.stem: path for path in fit_score.entry_files(fit_score.JOURNALS_ROOT)}


@functools.lru_cache(maxsize=None)
def terms(slug: str) -> dict | None:
    return terms_of(_paths()[slug]) if slug in _paths() else None


def entry_calls(day: dt.date, words: list[str] = ()) -> list[dict]:
    """The open calls that the entries record. With a `title` a row is one call;
    without one it is a conference's next deadline, or the entry's own sentence
    where that could not be divided into calls."""
    single, whole, _ = query_calls.search_official(day, words)
    rows = [{"id": c["id"], "title": c["title"] if c["title"] != c["venue"] else None, "next_date": c["deadline"],
             "due": c["deadline_for"], "later": c["later"], "source": c} for c in single]
    rows += [{"id": f"{c['entry']}--all", "title": None, "next_date": c["next_date"], "due": None, "later": [], "source": c} for c in whole]
    out = []
    for row in rows:
        source = row.pop("source")
        limits = terms(source["entry"])
        if limits and source.get("own_words"):  # a special section can ask for shorter papers than the journal does
            limits = {**limits, "words": source["own_words"], "characters": None, "length_note": None}
        out.append({**row, **{k: source[k] for k in ("venue", "entry", "kind", "text", "urls", "read", "outcome")}, "terms": limits})
    return out


def all_terms(root: Path = fit_score.JOURNALS_ROOT) -> dict[str, dict]:
    return {path.stem: terms_of(path) for path in fit_score.entry_files(root)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Fee, length limit and AI rule of each venue, as its entry states them.")
    parser.add_argument("slug", nargs="*", help="entry file names; all entries when none is given")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--calls", type=dt.date.fromisoformat, metavar="DATE", help="print the calls still open on this day, as JSON")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if args.calls:
        print(json.dumps(entry_calls(args.calls), ensure_ascii=False))
        return 0
    found = all_terms()
    if args.slug:
        unknown = [s for s in args.slug if s not in found]
        if unknown:
            print(f"no entry: {', '.join(unknown)}", file=sys.stderr)
            return 1
        found = {s: found[s] for s in args.slug}
    if args.json:
        print(json.dumps(found, ensure_ascii=False))
        return 0
    for slug, t in found.items():
        print(f"{slug}: pay {t['fee']['pay'] or 'not stated'} {t['fee']}; words {t['words'] or 'not stated'}; AI-drafted text {t['ai_text'] or 'not stated'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
