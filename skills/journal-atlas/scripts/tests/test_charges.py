"""Submission fees, page charges and fees in New Taiwan dollars.

Until 2026-12-25 the scorer read none of them: with a budget of 0 it listed the
Journal of Financial Economics (USD 850 to submit) at "$0 via subscription".
"""

import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import author_fees  # noqa: E402
import fit_score  # noqa: E402
import query_calls  # noqa: E402
import query_journals  # noqa: E402

ROOT = fit_score.JOURNALS_ROOT


def entry(tmp_path, *practical, model="Hybrid", apc="USD 3,000"):
    rows = "\n".join(f"| **{label}** | {cell} |" for label, cell in practical)
    path = tmp_path / "venue.md"
    path.write_text(f"# Venue\n\n## Policies\n\n### Open Access\n\n| Field | Value |\n|---|---|\n| **Model** | {model} |\n"
                    f"| **APC (if OA chosen)** | {apc} |\n\n## Format\n\n### Practical Concerns\n\n| Field | Value |\n|---|---|\n{rows}\n",
                    encoding="utf-8")
    return fit_score.parse_journal_file(path)


def judged(journal, budget, **paper):
    """(elimination reason, the notes about money)."""
    p = fit_score.Paper(apc_budget=budget, **paper)
    return fit_score.check_hard_constraints(p, journal), fit_score.constraint_notes(p, journal)


def cost_line(journal):
    js = fit_score.JournalScore(path=Path("v.md"), name="V", oa_model=journal["oa_model"],
                                apc_oa_usd=journal["apc_usd_oa"])
    js.set_length(fit_score.Paper(), journal)
    return js.cost_note()


def test_a_submission_fee_rules_out_a_paper_with_no_money(tmp_path):
    venue = entry(tmp_path, ("Submission fee", "USD 850 plus VAT for a new submission; USD 400 is refunded after a desk rejection"))
    assert judged(venue, 0)[0] == "APC aside, the submission fee of USD 850 exceeds budget $0"
    assert fit_score.elimination_kind(judged(venue, 0)[0]) == "over the budget"
    assert cost_line(venue) == "$0 via subscription / $3,000 via OA; plus submission fee USD 850"
    assert judged(venue, 849)[0] and judged(venue, 850) == (None, [])


def test_the_submission_fee_is_added_to_the_open_access_fee(tmp_path):
    venue = entry(tmp_path, ("Submission fee", "USD 100"), model="Full open access")
    assert judged(venue, 3100)[0] is None
    assert judged(venue, 3099)[0] == "APC $3,000 plus the submission fee of USD 100 exceeds budget $3,099"


def test_a_fee_with_several_rates_rules_out_only_below_the_lowest(tmp_path):
    venue = entry(tmp_path, ("Submission fee", "USD 285 for members of the association, USD 680 for non-members"))
    assert "USD 285 to 680" in judged(venue, 284)[0]
    reason, notes = judged(venue, 300)
    assert reason is None and "highest rate is above your budget" in notes[0]


@pytest.mark.parametrize("cell", [
    "USD 125 for each new submission; none if most authors work in low-income economies",
    "USD 79 for each original submission, not refunded after a desk rejection. No fee for revisions; anyone unable to pay can choose a waiver",
    "$25, nonrefundable, for authors who are not members of the society; free for members"])
def test_a_fee_that_some_authors_do_not_pay_is_a_note(tmp_path, cell):
    reason, notes = judged(entry(tmp_path, ("Submission fee", cell)), 0)
    assert reason is None
    assert "not for every author" in notes[0] and "check whether you must pay it" in notes[0]


@pytest.mark.parametrize("cell", [
    "USD 45, which cannot be waived",
    "USD 250; waived for authors who wrote three or more referee reports for the journal in the past 12 months",
    "USD 190 for a new submission; none for invited resubmissions"])
def test_an_exemption_that_a_new_author_cannot_use_does_not_count(tmp_path, cell):
    assert "exceeds budget $0" in judged(entry(tmp_path, ("Submission fee", cell)), 0)[0]


def test_a_charge_that_depends_on_length_or_colour_is_a_note(tmp_path):
    venue = entry(tmp_path, ("Submission fee", "None"), ("Colour in print", "£300 / US$400 per figure; free online"),
                  apc="USD 2,800. Page charges are separate: a voluntary USD 110 per printed page, and a mandatory USD 200 for each page over 10")
    reason, notes = judged(venue, 0)
    assert reason is None
    assert notes[0].startswith("may charge in some cases: colour in print")
    assert notes[1:] == ["no page charge up to 10 pages, then USD 200 for each page beyond"]
    assert "USD 110" not in "".join(notes)
    assert cost_line(venue) == "$0 via subscription / $2,800 via OA"


def test_an_amount_that_cannot_be_read_is_never_free(tmp_path):
    venue = entry(tmp_path, ("Submission fee", "None"), ("Page charge", "Half of the production cost per typeset page; no amount is stated"))
    reason, notes = judged(venue, 0)
    assert reason is None and notes[0].startswith("may charge a page charge")
    assert "may charge a page charge" in cost_line(venue)


def test_a_charge_on_every_page_is_not_optional(tmp_path):
    venue = entry(tmp_path, ("Page charge", "USD 15 per typeset page on acceptance"), model="Subscription", apc="None mentioned")
    assert "page charge of USD 15 a page exceeds budget $0" in judged(venue, 0)[0]
    assert "not compared with your budget" in judged(venue, 500)[1][0]


def test_a_charge_for_every_paper_in_the_apc_cell(tmp_path):
    venue = entry(tmp_path, apc="USD 1,500 assessed for every accepted manuscript, regardless of length (separate from the open access fee)")
    assert "publication fee of USD 1,500 exceeds budget $0" in judged(venue, 0)[0]
    assert venue["apc_usd_oa"] is None


def test_a_rate_that_starts_later():
    cell = "USD 250, or USD 125 for individual subscribers; from 1 January 2027 USD 500 and USD 375"
    assert fit_score._amounts(cell, date(2026, 12, 25)) == {"USD": [250, 125]}
    assert fit_score._amounts("From 1 January 2027: NT$1,000 at submission", date(2026, 12, 25)) == {"TWD": [1000]}


def test_a_submission_fee_nobody_recorded_is_not_called_none(tmp_path):
    assert entry(tmp_path)["submission_fee_status"] is None
    assert entry(tmp_path, ("Submission fee", "*(pending)*"))["submission_fee_status"] is None
    assert entry(tmp_path, ("Submission fee", "None mentioned in the guide"))["submission_fee_status"] == "none"
    assert entry(tmp_path, ("Submission fee", "None required; the journal asks for a donation of USD 25"))["charges"] == ()


# ---------- New Taiwan dollars, and "the entry does not say" ----------

@pytest.mark.parametrize("cell,fee", [
    ("Publication fee NT$3,000", "TWD 3,000"),
    ("NT$2,000 when the paper goes to external review, plus NT$3,000 for typesetting on publication; authors abroad US$100 a paper", "TWD 5,000"),
    ("Publication fee of NT$3,000 on acceptance, plus NT$600 for each typeset page beyond 18", "TWD 3,000"),
    ("NT$500 a page when the paper thanks a funder, NT$3,000 an article when it names none", "TWD 3,000"),
    ("No review fee; NT$500 for editing the English abstract", None),
    ("None up to 12 pages; NT$1,000 for each further page", None)])
def test_a_fee_in_nt_dollars_is_read(cell, fee):
    assert fit_score.parse_nt_fee(cell) == fee


def test_the_same_nt_dollar_fee_is_treated_the_same(tmp_path):
    """Journal of Research in Education Sciences was ruled out for its price
    abroad, and Curriculum & Instruction Quarterly, which costs more, stayed."""
    both = entry(tmp_path, model="Full open access", apc="Publication fee: NT$3,000 for authors living in Taiwan, US$100 for authors living elsewhere")
    assert judged(both, 0)[0] == "APC TWD 3,000 exceeds budget $0"
    assert "TWD 3,000, or USD 100 for some authors" in judged(both, 50)[1][0]
    unclear = entry(tmp_path, model="Unknown", apc="Publication fee NT$3,000")
    assert judged(unclear, 0)[0] == "APC aside, the publication fee of TWD 3,000 exceeds budget $0"


def test_the_entry_does_not_say_is_printed_only_when_it_does_not(tmp_path):
    silent = "the entry does not say whether authors pay"
    free = entry(tmp_path, model="Unknown", apc="None: no fees or charges for publishing")
    assert judged(free, 0) == (None, []) and cost_line(free) == "no fee to publish"
    assert "whether open access is offered" in judged(free, 0, oa_required=True)[1][0]
    assert any(silent in n for n in judged(entry(tmp_path, model="Unknown", apc="*(pending)*"), 0)[1])

    paper = fit_score.Paper(apc_budget=0)
    for path in fit_score.entry_files(ROOT):
        journal = fit_score.parse_journal_file(path)
        if any(silent in note for note in fit_score.constraint_notes(paper, journal)):
            cell = fit_score.table_cell(fit_score._extract_subsection(path.read_text(encoding="utf-8"), "Open Access"), r"(?:Standard )?APC\b") or ""
            assert not fit_score._MONEY.search(cell) and not fit_score._NO_FEE.match(cell), path.stem


# ---------- the real entries, and the other tools ----------

def test_the_entries_that_charge_are_never_free_in_silence():
    """Every entry with a charge an ordinary author meets is ruled out at a
    budget of 0, or says so; and the calls agree with the scorer."""
    paper, seen = fit_score.Paper(apc_budget=0, manuscript_languages=["English", "Chinese"]), 0
    for path in fit_score.entry_files(ROOT):
        journal = fit_score.parse_journal_file(path)
        owed = [c for c in journal["charges"] if c.applies != fit_score.CHARGE_CONDITIONAL]
        assert (author_fees.as_conditions(path.read_text(encoding="utf-8"), journal)["no_fee"] is False) or not owed, path.stem
        if owed:
            seen += 1
            reason = fit_score.check_hard_constraints(paper, journal)
            assert reason or any(c.kind in " ".join(fit_score.constraint_notes(paper, journal)) for c in owed), path.stem
    assert seen >= 55


def test_the_calls_name_a_charge_that_only_some_papers_pay(tmp_path):
    venue = entry(tmp_path, ("Submission fee", "None"), ("Other charges", "USD 750 for color figures"))
    terms = author_fees.as_conditions((tmp_path / "venue.md").read_text(encoding="utf-8"), venue)
    assert terms["no_fee"] is True and terms["page_charge"] is None
    assert "in some cases also: USD 750 for color figures" in query_calls.fee_line(terms)


def test_max_apc_counts_the_submission_fee(tmp_path):
    entry(tmp_path, ("Submission fee", "USD 100"))
    record = query_journals.parse_journal_file(tmp_path / "venue.md")
    assert record.apc_usd == 3000 and record.fees_usd == 3100
    assert record.other_fees == "submission fee USD 100"
    assert "other_fees" in query_journals.default_columns([record], query_journals.argparse.Namespace(language_class=None, submission_language=None))
    entry(tmp_path, ("Submission fee", "GBP 100"))
    assert query_journals.parse_journal_file(tmp_path / "venue.md").fees_usd is None


@pytest.mark.parametrize("cell,free,amount", [
    ("USD 455 for each page beyond 5, before tax, on the standard licence; none up to 5 pages, and none on the "
     "open access route; a waiver can be requested", 5, 455),
    ("Mandatory over the length limit: USD 220 for each page over 10", 10, 220),
    ("USD 175 per printed page, for every page beyond 12", 12, 175)])
def test_a_charge_beyond_free_pages_is_a_note(cell, free, amount):
    """An author without money can stay within the free pages."""
    (charge,), _ = fit_score.read_charges(f"### Open Access\n\n| **Page charge** | {cell} |\n")
    assert charge.applies == fit_score.CHARGE_CONDITIONAL and not charge.due
    assert (charge.free_pages, charge.low) == (free, amount)
    reason, notes = fit_score.check_charges(fit_score.Paper(apc_budget=0), {"charges": (charge,)})
    assert reason is None
    assert notes == [f"no page charge up to {free} pages, then USD {amount} for each page beyond"]


def test_free_pages_may_be_named_first():
    (charge,), _ = fit_score.read_charges("### Open Access\n\n| **Page charge** | None up to 12 pages; USD 175 a page after that |\n")
    assert not charge.due


def test_a_charge_on_every_page_with_a_dearer_rate_beyond_is_owed():
    (charge,), _ = fit_score.read_charges(
        "### Open Access\n\n| **Page charge** | USD 15 a page; USD 100 for each page beyond 40 |\n")
    assert charge.due and fit_score.check_charges(fit_score.Paper(apc_budget=0), {"charges": (charge,)})[0]


@pytest.mark.parametrize("cell,note", [
    ("USD 200 for each page over 12 formatted pages of a regular paper; mandatory, with or without open access",
     "no page charge up to 12 pages, then USD 200 for each page beyond"),
    ("USD 220 for each page over 10 (regular paper), 5 (technical correspondence) or 15 (survey paper). A separate "
     "USD 110 per printed page is requested after acceptance and is voluntary",
     "no page charge within the page limit; above it: USD 220 for each page over 10 (regular paper), 5 (technical "
     "correspondence) or 15 (survey paper)."),
    ("USD 200 for each page over 10 (full papers), 15 (survey), imposed if the voluntary page charge is not paid; that "
     "voluntary charge is USD 110 per printed page",
     "no page charge within the page limit; above it: USD 200 for each page over 10 (full papers), 15 (survey), imposed "
     "if the voluntary page charge is not paid")])
def test_the_row_over_length_page_charge_is_a_note(cell, note):
    charges, status = fit_score.read_charges(f"### Open Access\n\n| **Over-length page charge** | {cell} |\n")
    assert status is None and not any(c.due for c in charges)
    assert fit_score.check_charges(fit_score.Paper(apc_budget=0), {"charges": charges}) == (None, [note])


def test_a_voluntary_charge_is_not_owed():
    assert fit_score.read_charges("### Open Access\n\n| **Page charge** | USD 110 per printed page, voluntary |\n")[0] == ()
    assert fit_score.read_charges("### Open Access\n\n| **Optional page charge** | USD 830 for a Letter |\n")[0] == ()


@pytest.mark.parametrize("said,status", [
    ('$0 USD: "Neither Submission Charges nor Article Processing Charges (APCs) are required from authors"', "none"),
    ("The instructions state no submission fees, publication fees or page charges", "none"),
    ("No fee is payable to submit or publish otherwise", "none"),
    ("The journal does not charge authors for submission or publication", "none"),
    ("No submission charge is stated on the guidelines page", None),
    ("The page read does not name a submission fee", None),
    ("The submission portal page lists no submission fee", None),
    ("Authors who cannot afford the fee can ask for a full waiver during submission", None)])
def test_free_submission_stated_in_the_open_access_rows(said, status):
    rows = f"### Open Access\n\n| **Model** | Hybrid |\n| **Subscription submission cost** | {said} |\n"
    assert fit_score.read_charges(rows) == ((), status)
    assert fit_score.read_charges(rows + "| **Submission fee** | USD 25 |\n")[1] == "charged"


def test_an_entry_without_open_access_rows_is_read():
    assert fit_score.read_charges("# A venue\n\nNo tables yet.\n") == ((), None)
