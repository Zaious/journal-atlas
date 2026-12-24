"""What an author has to know before submitting, as the entries state it."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fit_score  # noqa: E402
import query_calls  # noqa: E402
import site_manifest  # noqa: E402
import venue_terms  # noqa: E402

REPO = Path(__file__).resolve().parents[4]
TERMS = venue_terms.all_terms()
CONDITIONS = {"no_fee": None, "apc": None, "submission_fee": None, "page_charge": None, "submission_fee_status": None}


def fee(oa_model=fit_score.OA_HYBRID, **conditions):
    return venue_terms.fee_terms({**CONDITIONS, **conditions}, {"oa_model": oa_model, "has_subscription_path": oa_model == fit_score.OA_HYBRID})


def test_a_hybrid_journal_is_free_by_subscription_unless_it_charges_to_submit():
    free = fee(no_fee=True, apc="USD 3,000", submission_fee_status="none")
    assert (free["pay"], free["route"], free["open_access"], free["asks_to_submit"]) == ("no", "subscription", "USD 3,000", False)
    charged = fee(no_fee=False, submission_fee="USD 1,250", submission_fee_status="charged")
    assert (charged["pay"], charged["submission"], charged["asks_to_submit"]) == ("yes", "USD 1,250", True)


def test_what_is_not_known_is_not_called_free():
    assert fee()["pay"] is None
    assert fee(no_fee=True)["asks_to_submit"] is None
    assert fee(fit_score.OA_FULL, no_fee=True, apc="0")["open_access"] is None


def test_the_calls_of_the_entries_carry_their_conditions():
    rows = venue_terms.entry_calls(dt.date(2026, 12, 23))
    assert len({r["id"] for r in rows}) == len(rows) > 50
    assert all(r["terms"]["field"] and r["next_date"] >= "2026-12-23" for r in rows)
    assert {r["title"] is None for r in rows if r["kind"] == "special-issue"} == {True, False}


@pytest.mark.parametrize("cell, name", [
    ("Routledge (Taylor & Francis Group)", "Taylor & Francis"), ("Elsevier (The Lancet Group)", "Elsevier"), ("BMC, part of Springer Nature", "Springer Nature"),
    ("SAGE Publishing for the American Educational Research Association", "Sage"), ("University of Chicago Press", "University of Chicago Press"), ("", None),
])
def test_imprints_count_as_their_publisher(cell, name):
    assert venue_terms.house_of(cell) == name


def test_the_entries_give_all_three_answers():
    assert len(TERMS) > 800
    assert {t["fee"]["pay"] for t in TERMS.values()} == {"yes", "no", None}
    assert {t["ai_text"] for t in TERMS.values()} == {"banned", "editing_only", "limited", None}
    assert TERMS["the-review-of-economic-studies"]["fee"]["pay"] == "yes"


def test_the_card_of_every_entry_goes_by_the_same_answers(capsys):
    """site_manifest.py feeds the card at the top of an entry's page. The words
    of an entry can say "disclose it" first and the ban last, so the card opens
    with the verdict, and a cell on fees or length is never cut."""
    assert site_manifest.main() == 0
    items = {item["slug"]: item for item in json.loads(capsys.readouterr().out)}
    assert {slug: item["ai_text"] for slug, item in items.items()} == {slug: t["ai_text"] for slug, t in TERMS.items()}
    assert {slug: item["ai_notice"] for slug, item in items.items()} == {slug: t["ai_notice"] for slug, t in TERMS.items()}
    assert items["behaviour-and-information-technology"]["ai_text"] == "banned"
    for slug, item in items.items():
        facts = {f["label"]: f for f in item["facts"]}
        assert not item["ai_text"] or "AI policy" in facts, slug
        assert facts.get("Submission fee", {}).get("value") == TERMS[slug]["fee"]["submission"], slug
        assert not [f for f in ("Word limit", "Page limit", "Abstract", "APC") if facts.get(f, {}).get("more")], slug
    assert items["journal-of-financial-economics"]["facts"][-1]["label"] != "Submission fee"


def test_the_page_and_the_filters_refuse_ai_drafts_by_the_same_rules():
    """calls.ts, query_calls.py and the scorer each filter; one list of rules decides."""
    source = (REPO / "demo/frontend/src/calls.ts").read_text(encoding="utf-8")
    table = dict(re.findall(r"(\w+): (true|false)", re.search(r"REFUSES_DRAFTS[^=]*= \{([^}]*)\}", source).group(1)))
    assert {rule for rule, refuses in table.items() if refuses == "true"} == set(fit_score.REFUSES_AI_DRAFTS)
    assert set(table) == {t["ai_text"] for t in TERMS.values()} - {None}
    for rule, refuses in table.items():
        assert (query_calls.fits({"ai_text_rule": rule}, False, True) == "ai") == (refuses == "true")
