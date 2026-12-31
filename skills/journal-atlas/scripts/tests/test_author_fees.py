"""What an author pays, as the entry's Open Access section says it."""
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import author_fees  # noqa: E402
import fit_score  # noqa: E402
import query_calls  # noqa: E402
import site_manifest  # noqa: E402
import venue_terms  # noqa: E402

PATHS = {p.stem: p for p in fit_score.entry_files(fit_score.JOURNALS_ROOT)}


def fees(tmp_path, **rows):
    labels = {"model": "Model", "apc": "APC (if OA chosen)", "submission": "Submission fee", "page": "Page charge", "other": "Other charges"}
    path = tmp_path / "x.md"
    path.write_text("# X\n\n### Open Access\n\n| Aspect | Detail |\n|---|---|\n" + "".join(f"| **{labels[k]}** | {v} |\n" for k, v in rows.items()), encoding="utf-8")
    return author_fees.read(path.read_text(encoding="utf-8"), fit_score.parse_journal_file(path))


def of(slug):
    return author_fees.read(PATHS[slug].read_text(encoding="utf-8"), fit_score.parse_journal_file(PATHS[slug]))


@pytest.mark.parametrize("rows", [
    {"model": "Hybrid: subscription with no publication fee, or open access with a charge"},
    {"model": "Hybrid", "apc": "USD 3,000; no charge on the subscription route"},
    {"model": "Hybrid", "apc": "USD 3,000 if open access is chosen", "submission": "None: no fees to submit or publish"},
    {"model": "Hybrid", "apc": "USD 3,000. No submission, publication or page charges"},
    {"model": "Diamond open access", "apc": "None"},
])
def test_free_is_what_the_entry_says_is_free(tmp_path, rows):
    assert fees(tmp_path, **rows)["pay"] == "no"


@pytest.mark.parametrize("rows", [
    {"model": "Hybrid", "apc": "USD 3,000"},
    {"model": "Hybrid", "apc": "USD 3,000 if open access is chosen", "submission": "None"},
    {"model": "Hybrid", "apc": "USD 3,000. No author fee is stated for the subscription route"},
    {"model": "Subscription", "apc": "No APC is described on the pages read"},
])
def test_a_subscription_route_is_usually_free_though_the_entry_does_not_say_so(tmp_path, rows):
    found = fees(tmp_path, **rows)
    assert (found["pay"], found["answer"]) == (None, "free")


@pytest.mark.parametrize("rows, answer", [
    ({"model": "Hybrid: subscription with no charge", "apc": "USD 3,000"}, "free"),
    ({"model": "Hybrid", "apc": "USD 3,000", "submission": "USD 850"}, "charged"),
    ({"model": "Subscription", "page": "USD 15 per typeset page"}, "charged"),
    ({"model": "Full open access", "apc": "USD 1,000"}, "charged"),
    ({"model": "Full open access"}, "unknown"),
    ({}, "unknown"),
])
def test_a_list_gives_one_of_three_answers(tmp_path, rows, answer):
    assert fees(tmp_path, **rows)["answer"] == answer


def test_a_fee_to_submit_is_a_fee(tmp_path):
    found = fees(tmp_path, model="Hybrid: subscription with no publication fee", apc="USD 3,000", submission="USD 850 plus VAT; none for a resubmission")
    assert (found["pay"], found["submission"], found["asks_to_submit"], found["route"]) == ("yes", "USD 850", True, "subscription")
    old = fees(tmp_path, model="Hybrid", submission="None since 1 July 2016 (NT$3,000 before)")
    assert (old["submission"], old["asks_to_submit"]) == (None, False)
    assert fees(tmp_path, model="Hybrid", submission="None mentioned in the guide")["asks_to_submit"] is None


def test_what_depends_on_the_paper_stands_apart(tmp_path):
    long = fees(tmp_path, model="Hybrid: subscription with no charge", page="Mandatory: USD 220 for each page over 10")
    assert long["pay"] == "no" and long["page"] is None and long["extra"] == [{"kind": "page", "amount": "USD 220", "over": 10}]
    colour = fees(tmp_path, model="Hybrid", other="USD 750 for color figures, and a fee for references above the limit")
    assert colour["pay"] is None and colour["page"] is None and colour["extra"] == [{"kind": "colour", "amount": "USD 750", "print": False}, {"kind": "references"}]
    words = fees(tmp_path, model="Diamond open access", apc="None. At acceptance, an overage fee of $30 per 250 words over 9,000 words may apply")
    assert words["pay"] == "no" and words["extra"] == [{"kind": "words", "amount": "USD 30", "each": "250", "over": "9,000"}]
    every = fees(tmp_path, model="Subscription", page="USD 15 per typeset page on acceptance")
    assert (every["pay"], every["page"], every["extra"]) == ("yes", "USD 15", [])


def test_an_amount_that_not_every_author_pays_says_so(tmp_path):
    found = fees(tmp_path, model="Hybrid", submission="USD 200 for members, USD 300 for non-members; none for authors in low-income countries")
    assert (found["submission"], found["some"]) == ("USD 200 to 300", ["submission"])


@pytest.mark.parametrize("rows, said", [
    ({"model": "Subscription", "page": "USD 77 per page when the corresponding author is not a member of the society; members get 10% off"}, True),
    ({"model": "Full open access", "apc": "USD 500 for ACM/SIG members, USD 750 for non-members"}, True),
    ({"model": "Full open access", "apc": "USD 100 on acceptance; none for invited articles and letters"}, True),
    ({"model": "Full open access", "apc": "CHF 1,795 (A-type), CHF 1,440 (B-type), free (C-type)"}, True),
    ({"model": "Full open access", "apc": "USD 2,425 / GBP 1,900 for research articles, before tax; USD 1,213 for comments"}, True),
    ({"model": "Full open access", "apc": "USD 2,425 / GBP 1,900 excl. tax"}, False),
    ({"model": "Full open access", "apc": "USD 3,450 excl. tax; USD 3,590 on the publisher's 2027 list"}, False),
    ({"model": "Full open access", "apc": "USD 1,450 until 31 December 2026; USD 1,494 from 1 January 2027"}, False),
    ({"model": "Full open access", "apc": "Publication fee of NT$3,000 on acceptance, plus NT$600 for each typeset page beyond 18"}, False),
    ({"model": "Hybrid", "submission": "USD 75 for a new submission; non-refundable; no student discount"}, False),
    # "Not every author" is said beside the amount already, and what is not due is not in the sentence.
    ({"model": "Hybrid", "submission": "USD 25; none for student members"}, False),
    ({"model": "Hybrid", "apc": "USD 3,000; 10% off for members"}, False),
])
def test_an_amount_that_depends_on_the_author_or_the_paper_says_so(tmp_path, rows, said):
    assert fees(tmp_path, **rows)["conditions"] is said


@pytest.mark.parametrize("budget, reason", [(0, "APC aside, the publication fee of USD 2,510 exceeds budget $0"), (2510, None)])
def test_delayed_open_access_is_owed_on_the_subscription_route(budget, reason):
    journal = fit_score.parse_journal_file(PATHS["proceedings-of-the-national-academy-of-sciences"])
    assert fit_score.check_charges(fit_score.Paper(apc_budget=budget), journal)[0] == reason
    # Immediate open access is paid instead of it, not on top.
    assert fit_score.check_hard_constraints(fit_score.Paper(apc_budget=5560, oa_required=True), journal) is None


def as_the_scorer_treats_it(journal):
    """"charged", "free" or "unknown": what an author without money is told."""
    paper = fit_score.Paper(apc_budget=0)
    ruled_out, note = fit_score.check_cost(paper, journal)
    ruled_out_too, notes = fit_score.check_charges(paper, journal)
    owed = [n for n in notes if not n.startswith(("may charge in some cases", "no page charge"))]
    if ruled_out or ruled_out_too or owed or re.match(r"fee .* unless", note or ""):
        return "charged"
    return "unknown" if note else "free"


def test_the_scorer_the_calls_list_and_the_journals_page_agree(capsys):
    """For every entry, open or not. An entry where they cannot agree would be
    named here with the reason; there is none."""
    assert site_manifest.main() == 0
    pages = {item["slug"]: item["fee"] for item in json.loads(capsys.readouterr().out)}
    listed = venue_terms.all_terms()
    differ = {}
    for slug, path in PATHS.items():
        journal = fit_score.parse_journal_file(path)
        page, call = pages[slug], query_calls.entry_conditions(slug)
        answers = {as_the_scorer_treats_it(journal), page["answer"], {False: "charged", True: "free", None: "unknown"}[call["no_fee"]]}
        # The amounts too: each one the page names is in the scorer's line on cost, and in the line of the call.
        score = fit_score.JournalScore(path=path, name=slug, oa_model=journal["oa_model"], apc_oa_usd=journal["apc_usd_oa"])
        score.set_length(fit_score.Paper(), journal)
        amounts = [page[k] for k in ("submission", "publication", "page") if page[k]]
        cost = score.cost_note().replace("TWD ", "NT$")
        missing = [a for a in amounts if a not in cost or a not in query_calls.fee_line(call)]
        if len(answers) != 1 or missing or listed[slug]["fee"] != page:
            differ[slug] = (answers, missing)
    assert differ == {}


def test_the_entries_of_the_repository():
    health = of("american-journal-of-public-health")
    assert (health["pay"], health["answer"]) == (None, "free")
    pnas = of("proceedings-of-the-national-academy-of-sciences")
    assert (pnas["pay"], pnas["publication"], pnas["open_access"]) == ("yes", "USD 2,510", "USD 5,560")
    assert of("bulletin-of-educational-research")["publication"] == "USD 190 to 290"
    chinese = of("chinese-journal-of-psychology")
    assert (chinese["open_access"], chinese["extra"]) == ("NT$3,000", [{"kind": "page", "amount": "NT$600", "over": 18}])
    practice = of("journal-of-educational-practice-and-research")
    assert (practice["submission"], practice["publication"]) == ("NT$3,000", "NT$6,000")
    assert of("journal-of-management-and-business-research")["publication"] == "NT$4,000"
    assert of("interaction-design-and-architecture-s-ixdanda")["donation"] is True
    path = next(p for p in fit_score.entry_files(fit_score.JOURNALS_ROOT) if p.stem == "interaction-design-and-architecture-s-ixdanda")
    journal = fit_score.parse_journal_file(path)
    score = fit_score.JournalScore(path=path, name=path.stem, oa_model=journal["oa_model"], apc_oa_usd=journal["apc_usd_oa"])
    score.set_length(fit_score.Paper(), journal)
    assert score.cost_note() == fit_score.DONATION
    # Three limits, by type of paper: the sentence says "over the limit".
    assert of("ieee-transactions-on-human-machine-systems")["extra"] == [{"kind": "page", "amount": "USD 220", "over": None}]
    assert of("contemporary-educational-research-quarterly")["abroad"] == "USD 100"
    assert of("behaviour-and-information-technology")["asks_to_submit"] is False
    assert of("journal-of-the-american-society-of-nephrology")["conditions"] and of("korean-journal-of-radiology")["conditions"]
    assert not of("lancet-digital-health")["conditions"] and not of("synthese")["conditions"]
    assert [slug for slug in PATHS if of(slug)["page"]] == [slug for slug in PATHS if slug in {
        "american-economic-journal-applied-economics", "american-economic-journal-economic-policy", "american-economic-journal-macroeconomics",
        "american-economic-journal-microeconomics", "american-economic-review", "american-economic-review-insights", "journal-of-research-in-science-teaching",
        "journal-of-the-american-society-of-nephrology", "molecular-psychiatry", "the-american-biology-teacher"}], "a new page charge: read the cell, it may be a charge for colour or length"
