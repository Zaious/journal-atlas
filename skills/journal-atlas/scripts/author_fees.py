#!/usr/bin/env python3
"""
author_fees.py - What an author has to pay, in the words of the website and the calls list.

The amounts are those of fit_score.py (`charges`, the price of open access), so
that a list and a ranking cannot disagree about a venue. Added here is only how
to say it: one answer for a list, and the parts of one sentence for the
journal's page.
Publishing by subscription usually costs the author nothing, so `answer` is
"free" there unless a charge is on record; `pay` is "no" only where the entry
itself says that authors pay nothing on some route.
Charges that depend on the paper (pages over a limit, colour figures) are given
apart, because an ordinary paper may not meet them.

    python scripts/author_fees.py                 # how many entries get each answer
    python scripts/author_fees.py synthese        # one entry

License: MIT
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402

# "No APC is described on the pages read" and "None mentioned in the guide" say that nothing was found, not that nothing is due.
_NOT_FOUND = re.compile(r"\b(?:is|are|was) (?:described|stated|found|mentioned|named|listed|given)\b|^\W*(?:none|no [\w ]{0,30}) (?:described|stated|found|mentioned|named|listed|given)\b|"
                        r"\bAPC value\b|\bspine\b|\bscaffold\b|\bpages? read lists? no\b|\blists no\b|\binstitutions?\b|\bnot (?:found|read|stated)\b", re.IGNORECASE)
_FREE = re.compile(
    r"\bno (?:separate )?(?:APC|(?:author|author-paid|publication|publishing|article processing) (?:fee|charge)s?)\b|"
    r"\bno (?:submission|review|author processing)\b[^.;]{0,40}\b(?:publication|page|processing|submission) (?:fees?|charges?)\b|"
    r"\bno fees? (?:is |are )?(?:payable )?(?:to (?:submit|publish)|for authors|is charged for publishing|of any kind)|\bno fees? payable to submit\b|"
    r"\bno (?:charge|fee|cost)s? (?:on the subscription route|for authors|to authors|if open access is not chosen|to publish|to submit or publish)|"
    r"\bsubscription (?:route )?(?:with|at) no (?:charge|cost|fee)|\bsubscription with no charge\b|\bstandard licen[cs]e without charge\b|"
    r"\bwithout open access costs nothing\b|\bnone otherwise\b|\bat no cost to authors\b|\bfree (?:of charge )?(?:for|to) authors\b|"
    r"\bno charge for the standard licen[cs]e\b|\botherwise no fee\b|\bsubscription without fees\b|\bno payment for submission or standard publication\b|"
    r"\bno fee (?:without open access|for the author to publish)|\bno page, submission or publication charges\b|\bdoes not charge authors\b|\bdoes not (?:use|apply)\b[^.;]{0,20}\b(?:article processing charges|charges or fees)\b|\bauthors pay no\b|\b(?:diamond|platinum)\b(?! \d)|^\W*no charge\W*$", re.IGNORECASE)
_NONE = re.compile(r"\W*(?:none\b|no\b|(?:US)?\$\s?0\b|USD 0\b|0\b|zero\b|free\b)(?!-)", re.IGNORECASE)
_REFERENCES = re.compile(r"\bfee for references above the limit\b", re.IGNORECASE)
_WORDS_OVER = re.compile(r"\bper ([\d,]+) words over ([\d,]+) words\b", re.IGNORECASE)

# Who pays less or nothing, or pays more: "USD 500 for members, USD 750 for non-members", "none for invited articles".
_WHO_PAYS_WHAT = re.compile(
    r"\b(?:non-)?members?\b|\bstudents?\b|\bsubscribers\b|\b(?:un)?funded\b|\ba funder\b|\bsponsored by\b|\bfrom abroad\b|"
    r"\b(?:none|free|nothing|no fee|waived)\b (?:for|if|when)\b|\bare free\b|\d% off\b|\bdiscounted rate\b", re.IGNORECASE)
# A figure that the entry sets aside, or that comes from another source, is no condition.
_ANOTHER_SOURCE = re.compile(
    r"\bpublisher's 2\d{3} list\b|\bsupersed|\bout of date\b|\bstale\b|\bearlier\b|\bOpenAlex\b|\bDOAJ\b|\bSCImago\b|\bscaffold\b", re.IGNORECASE)
_ANOTHER_DAY = re.compile(r"\buntil\b|\bfrom \d|\bbefore\)|\bupdated \d", re.IGNORECASE)
_NO_CONDITION = re.compile(r"\bno student discount\b|\bresubmissions?\b|\bdoes not pay it again\b", re.IGNORECASE)
_ADDED = re.compile(r",? plus [^,;.]*", re.IGNORECASE)


def _has_conditions(cells: list[str]) -> bool:
    """Whether the cells give more than one price for a paper, or say who does not pay the one they give."""
    clauses = [c for cell in cells for c in re.split(r"[.;]\s", cell)
               if not (_ANOTHER_SOURCE.search(c) or _NO_CONDITION.search(c) or fit_score._NOT_THE_PRICE.search(c))]
    if any(_WHO_PAYS_WHAT.search(c) for c in clauses):
        return True
    # "NT$3,000, plus NT$600 for each page beyond 18" is one price and an extra.
    prices = fit_score._amounts("; ".join(_ADDED.sub("", c) for c in clauses if not _ANOTHER_DAY.search(c)))
    return any(len(set(values)) > 1 for values in prices.values())


def _rows(section: str) -> dict[str, list[str]]:
    """The cells that state fees, by kind, without their source notes."""
    kinds = (("model", r"Model\b"), ("apc", r"(?:Standard )?APC\b"), ("submission", r"Submission fee\b"),
             ("subscription", r"Subscription submission cost\b"))
    out: dict[str, list[str]] = {kind: [] for kind, _ in kinds}
    for m in re.finditer(r"^\|\s*\**\s*([^|\n]*)\|([^|\n]*)\|", section, re.MULTILINE):
        kind = next((k for k, label in kinds if re.match(label, m.group(1), re.IGNORECASE)), None)
        if kind and not fit_score._TEMPLATE_CELL.fullmatch(m.group(2)) and (cell := fit_score._drop_source_notes(m.group(2))):
            out[kind].append(cell)
    return out


def _clauses(cell: str) -> list[str]:
    return re.split(r"[.;:](?=\s|$)|[()]|, (?=or |and points)", cell)


def says_free(cells: list[str]) -> bool:
    """Whether a clause says that authors pay nothing on some route."""
    return any(_FREE.search(c) and not _NOT_FOUND.search(c) for cell in cells for c in _clauses(cell))


def _money(currency: str, low: int, high: int) -> str:
    """"USD 190 to 290", "NT$3,000"."""
    return ("NT$" if currency == "TWD" else currency + " ") + f"{low:,}" + (f" to {high:,}" if high != low else "")


def _price(charge: fit_score.Charge) -> str | None:
    return None if charge.low is None else _money(charge.currency, charge.low, charge.high)


def _extra(charge: fit_score.Charge) -> list[dict]:
    """A charge that depends on the paper, as one or two items."""
    text, amount = charge.text, _price(charge)
    if charge.kind == "colour charge" or re.search(r"\bcolou?r figures\b", text, re.IGNORECASE):
        found = [{"kind": "colour", "amount": amount, "print": charge.kind == "colour charge"}]
        return found + ([{"kind": "references"}] if _REFERENCES.search(text) else [])
    if words := _WORDS_OVER.search(text):
        return [{"kind": "words", "amount": amount, "each": words[1], "over": words[2]}]
    if re.search(r"\bfor each (?:[a-z]+ )?page\b", text):
        return [{"kind": "page", "amount": amount, "over": charge.free_pages}]
    return [{"kind": "editing", "amount": amount}]


def read(content: str, journal: dict) -> dict:
    """What the entry says about fees; None stands for "not stated".

        answer          "free" (usually free: the entry says so, or it names a subscription route and no charge),
                        "charged" or "unknown": what lists, filters and counts go by
        pay             "yes", "no" (the entry says that authors pay nothing on some route) or None
        route           "open", "subscription" or None: how the paper then appears
        open_access     the price of open access
        submission      the fee to submit; asks_to_submit: whether there is one
        publication     the fee every published paper pays
        abroad          what authors abroad pay instead of a price in New Taiwan dollars
        page            charge per page, for every paper; page_unpriced: due, no amount stated
        donation        a donation of no fixed amount is compulsory
        conditions      an amount above differs by author or by kind of paper in a way that nothing else here tells
        some            which of "submission", "publication", "page" the entry does not ask of every author
        extra           [{kind: "page", amount, over} | {kind: "colour", amount, print} | {kind: "references"}
                        | {kind: "words", amount, each, over} | {kind: "editing", amount}]
    """
    model, charges = journal["oa_model"], journal["charges"]
    route = "open" if model == fit_score.OA_FULL else "subscription" if model in (fit_score.OA_HYBRID, fit_score.OA_SUBSCRIPTION) else None
    owed = {c.kind: c for c in charges if c.applies != fit_score.CHARGE_CONDITIONAL}
    due = {kind: owed.get(f"{kind} {word}") for kind, word in (("submission", "fee"), ("publication", "fee"), ("page", "charge"))}
    usd, other = journal["apc_usd_oa"], journal["apc_other"]
    local = other and other.startswith("TWD")
    listed = other.replace("TWD ", "NT$") if other else f"USD {usd:,}" if usd else None
    charged = bool(owed) or bool(route == "open" and listed)

    rows = _rows(fit_score._extract_subsection(content, "Open Access") or "")
    # "APC: None" is the whole of what a journal without a paid open access option charges to publish.
    says_nothing_is_due = (
        says_free([cell for cells in rows.values() for cell in cells])
        or any(_NONE.match(c) and not _NOT_FOUND.search(re.split(r"[;:,.]", c)[0]) for c in rows["subscription"])
        or any(re.match(r"\W*none\b", c, re.IGNORECASE) and not _NOT_FOUND.search(c) for c in rows["apc"])
        or (route != "subscription" and usd == 0))
    status = journal["submission_fee_status"]
    if status == "none" and any(_NOT_FOUND.search(re.split(r"[;:,.]", c)[0]) for c in rows["submission"]):
        status = None
    shown = [[c.text] for c in due.values() if c and c.applies == fit_score.CHARGE_ALWAYS and c.low is not None]
    if route == "open" and not due["publication"] and listed:
        shown.append(rows["apc"])
    return {
        "answer": "charged" if charged else "free" if fit_score.effective_apc(journal, False) == 0 else "unknown",
        "pay": "yes" if charged else "no" if says_nothing_is_due else None,
        "route": route,
        "open_access": None if due["publication"] and route != "subscription" else listed,
        "submission": due["submission"] and _price(due["submission"]),
        "asks_to_submit": {"charged": True, "none": False, None: None}[status],
        "publication": due["publication"] and _price(due["publication"]),
        "abroad": f"USD {usd:,}" if local and usd else None,
        "page": due["page"] and _price(due["page"]),
        "page_unpriced": bool(due["page"]) and due["page"].low is None,
        "donation": "donation" in owed,
        "conditions": any(_has_conditions(cells) for cells in shown),
        "some": [kind for kind, charge in due.items() if charge and charge.applies == fit_score.CHARGE_UNLESS],
        "extra": [item for c in charges if c.applies == fit_score.CHARGE_CONDITIONAL for item in _extra(c)],
    }


def as_conditions(content: str, journal: dict) -> dict:
    """The same reading in the names that query_calls.py uses. An amount that not every author owes says so."""
    found = read(content, journal)

    def said(kind: str, each: str = "") -> str | None:
        return found[kind] and found[kind] + each + (", not for every author" if kind in found["some"] else "")

    return {
        "oa_model": journal["oa_model"],
        "apc": found["open_access"] or ("0" if journal["apc_usd_oa"] == 0 else None),
        "no_fee": {"charged": False, "free": True, "unknown": None}[found["answer"]],
        "no_fee_stated": found["pay"] == "no",  # False beside no_fee True: only a subscription route is on record
        "submission_fee": said("submission"),
        "submission_fee_status": {True: "charged", False: "none", None: None}[found["asks_to_submit"]],
        "publication_fee": said("publication"),
        "page_charge": said("page", " a page") or ("amount not read" if found["page_unpriced"] else None),
        "donation": found["donation"],
        # What only a longer paper, or one with colour or the like, pays; in the entry's words.
        "extra_charges": [c.text for c in journal["charges"] if c.applies == fit_score.CHARGE_CONDITIONAL],
        "fee_cover": journal["fee_cover"],  # who may pay it instead of the author
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    wanted = set(sys.argv[1:])
    counts: collections.Counter = collections.Counter()
    for path in fit_score.entry_files(fit_score.JOURNALS_ROOT):
        if wanted and path.stem not in wanted:
            continue
        found = read(path.read_text(encoding="utf-8"), fit_score.parse_journal_file(path))
        counts[f"{found['answer']}: pay {found['pay'] or 'not stated'}, route {found['route'] or 'not stated'}"] += 1
        if wanted:
            print(path.stem, json.dumps(found, ensure_ascii=False))
    for name, n in counts.most_common() if not wanted else ():
        print(f"{n:4} {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
