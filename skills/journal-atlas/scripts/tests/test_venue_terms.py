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
    assert {t["fee"]["answer"] for t in TERMS.values()} == {"charged", "free", "unknown"}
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


def test_length_in_the_entrys_own_words_where_there_is_no_word_count():
    def note(cell, label="Word limit"):
        return venue_terms.length_note(f"# X\n\n### Format\n\n| Aspect | Detail |\n|---|---|\n| **{label}** | {cell} |\n")

    assert note("No overall limit; Comments under 2,000 words") == "No overall limit; Comments under 2,000 words"
    assert note("Up to 40 double-spaced pages, everything included.") == "Up to 40 double-spaced pages, everything included"
    assert note("Long papers up to 8 pages", "Page limit (submission)") == "Long papers up to 8 pages"
    assert note("Not stated on the pages read") is None
    assert note("No word limit is stated in the author guidelines") is None
    assert note("No word limit; " + "a long remark about how the length is counted " * 5) == "No word limit \u2026"


def test_a_card_leaves_out_how_the_entry_was_made():
    import site_manifest

    assert site_manifest.without_notes("USD 3,655 (retrieved 2026-11-23). The scaffold carried no APC value") == "USD 3,655 (retrieved 2026-11-23)."
    assert site_manifest.without_notes("USD 1. The spine's figure differs; the publisher's list has USD 1") == "USD 1. The publisher's list has USD 1"
    assert site_manifest.without_notes("14 days, a median (home page: Wayback 2025-01-04 URL above)") == "14 days, a median (home page)"
    assert site_manifest.plain("Hybrid (home page, read in a real browser on 2026-11-24)") == "Hybrid (home page, read on 2026-11-24)"
    assert site_manifest.plain("Full OA (APC-funded;, read 2026-11-23)") == "Full OA (APC-funded, read 2026-11-23)"
