#!/usr/bin/env python3
"""
venue_terms.py - The calls that the entries record, as the site shows them.

Beside each call stand three answers from its venue's entry: whether an author
has to pay, how long a manuscript may be, and whether text drafted by AI is
accepted. An answer the entry does not give is null, "not stated". The calls and
the conditions come from cfp/official.py, which the skill's query_calls.py
reads too; this module adds the field and the publisher to filter by.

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


def fee_terms(conditions: dict, journal: dict) -> dict:
    """`pay` is "yes", "no" or None (not stated). "no" with route "subscription"
    means that publishing is free unless the author chooses open access, whose
    price is then `open_access`. `asks_to_submit` is None when the entry does
    not say whether there is a submission fee."""
    route = "open" if journal["oa_model"] == fit_score.OA_FULL else "subscription" if journal["has_subscription_path"] else None
    return {
        "pay": {True: "no", False: "yes", None: None}[conditions["no_fee"]],
        "route": route,
        "open_access": conditions["apc"] if conditions["apc"] != "0" else None,
        "submission": (conditions["submission_fee"] or "").rstrip(",;") or None,
        "page": conditions["page_charge"],
        "asks_to_submit": {"charged": True, "none": False, None: None}[conditions["submission_fee_status"]],
    }


def terms_of(path: Path) -> dict:
    content = path.read_text(encoding="utf-8")
    journal = fit_score.parse_journal_file(path)
    conditions = official.conditions(journal, content)
    return {
        "name": journal["name"],
        "field": path.parent.name,
        "publisher": house_of(_plain(fit_score.table_cell(content, r"Publisher\b") or "")),
        "fee": fee_terms(conditions, journal),
        "words": conditions["word_limit"],
        "characters": conditions["character_limit"],
        "ai_text": conditions["ai_text_rule"],  # "banned", "editing_only", "limited" or None: not stated
        "ai_notice": ai_notice.notice(content),  # where ai_text is None: disclosure, silence, or no submissions; never a permission
        "ai_policy": conditions["ai_policy"],  # what the entry says about AI; None: no rule on record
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
        out.append({**row, **{k: source[k] for k in ("venue", "entry", "kind", "text", "urls", "read")}, "terms": terms(source["entry"])})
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
