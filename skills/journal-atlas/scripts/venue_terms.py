#!/usr/bin/env python3
"""
venue_terms.py - What to know about a venue before sending it something.

Three answers per entry, each read from the entry and each "not stated" when the
entry does not say: whether an author has to pay, how long a manuscript may be,
and whether text drafted by AI is accepted. The site shows them beside every
special issue.

    python scripts/venue_terms.py --json
    python scripts/venue_terms.py synthese

License: MIT
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402

# Charges beside the open access fee. A cell that opens with an amount asks for it.
_OTHER_CHARGE = re.compile(r"^\|\s*\*\*(Submission fee|Page charges?)\*\*\s*\|([^|\n]*)\|", re.MULTILINE)
_AMOUNT = re.compile(r"\W*((?:USD|EUR|GBP|CHF|TWD|NT\$|US\$|\$|€|£)\s?\d+(?:,\d{3})*)")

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


def fee_terms(content: str, journal: dict) -> dict:
    """`pay` is "yes", "no" or None (not stated). "no" with route "subscription"
    means that publishing is free unless the author chooses open access, whose
    price is then `open_access`."""
    charges = {}
    for label, cell in _OTHER_CHARGE.findall(content):
        amount = _AMOUNT.match(_plain(cell))
        if amount and re.search(r"[1-9]", amount.group(1)):
            charges["submission" if label == "Submission fee" else "page"] = amount.group(1)
    listed = journal["apc_usd_oa"]
    price = f"USD {listed:,}" if listed else journal["apc_other"]
    route = "open" if journal["oa_model"] == fit_score.OA_FULL else "subscription" if journal["has_subscription_path"] else None
    cost = fit_score.effective_apc(journal, oa_required=False)
    pay = "yes" if charges or (route == "open" and price) else "no" if cost == 0 else None
    return {"pay": pay, "route": route, "open_access": price, **charges}


def terms_of(path: Path) -> dict:
    content = path.read_text(encoding="utf-8")
    journal = fit_score.parse_journal_file(path)
    publisher = _plain(fit_score.table_cell(content, r"Publisher\b") or "")
    return {
        "name": journal["name"],
        "field": path.parent.name,
        "publisher": house_of(publisher),
        "fee": fee_terms(content, journal),
        "words": journal["word_limit"],
        "characters": journal["character_limit"],
        "ai_text": journal["ai_text_rule"],  # "banned", "limited" or None: not stated
    }


def all_terms(root: Path = fit_score.JOURNALS_ROOT) -> dict[str, dict]:
    return {path.stem: terms_of(path) for path in fit_score.entry_files(root)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Fee, length limit and AI rule of each venue, as its entry states them.")
    parser.add_argument("slug", nargs="*", help="entry file names; all entries when none is given")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    terms = all_terms()
    if args.slug:
        unknown = [s for s in args.slug if s not in terms]
        if unknown:
            print(f"no entry: {', '.join(unknown)}", file=sys.stderr)
            return 1
        terms = {s: terms[s] for s in args.slug}
    if args.json:
        print(json.dumps(terms, ensure_ascii=False))
        return 0
    for slug, t in terms.items():
        print(f"{slug}: pay {t['fee']['pay'] or 'not stated'} {t['fee']}; words {t['words'] or 'not stated'}; AI-drafted text {t['ai_text'] or 'not stated'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
