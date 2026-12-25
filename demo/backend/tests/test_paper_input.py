"""Every field of the model's answer is read by one normaliser: understood, or
dropped and named in the log without its content (BO-2, BO-6, BO-16)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build_method_vocabulary  # noqa: E402
import explain  # noqa: E402
import main  # noqa: E402
import money  # noqa: E402
import paper_input  # noqa: E402
import providers  # noqa: E402


def read(**answer) -> paper_input.Reading:
    return paper_input.read_answer({"topics": ["x"], "methodology": None, **answer})


@pytest.mark.parametrize("value,expected", [
    (8000, 8000), ("8000", 8000), ("8,000", 8000), ("about 8,000 words", 8000), ("8k", 8000), (8000.0, 8000),
    ("2\u842c\u5b57", 20000), (None, None), ("null", None), ("not stated", None),
    ("6,000 to 8,000", None), (True, None), (-5, None), (0, None), ([1], None), (float("nan"), None),
    (float("inf"), None),
])
def test_lengths(value, expected):
    assert read(word_count=value).paper.word_count == expected


@pytest.mark.parametrize("field", ["irb", "oa_required", "preprint_intent"])
@pytest.mark.parametrize("value,expected", [
    (True, True), ("true", True), ("Yes", True), (1, True),
    (False, False), ("false", False), ("no", False), (0, False),
    (None, None), ("null", None), ("perhaps", None), ([], None),
])
def test_booleans(field, value, expected):
    """irb "false" was ignored, and "false" for the others counted as true."""
    got = getattr(read(**{field: value}).paper, field)
    assert got == (expected if field == "irb" else bool(expected))


@pytest.mark.parametrize("value,use,stated", [
    ("editing", "editing", True), ("Drafting", "drafting", True), ("none", "none", True),
    ("unstated", "none", False), (None, "none", False), ("ghostwriting", "none", False), ([], "none", False),
    (True, "drafting", True), ("yes", "drafting", True), (False, "none", True),
])
def test_ai_use(value, use, stated):
    reading = read(ai_usage=value)
    assert reading.paper.ai_use == use
    assert [a["value"] for a in reading.applied() if a["key"] == "ai_usage"] == ([use] if stated else [])
    assert ('"ai_usage": "not stated"' in main._shown_attributes(reading.paper, reading)) is not stated


@pytest.mark.parametrize("value,expected", [
    ("fast", "fast"), ("Fast", "fast"), ("urgent", "fast"), ("ASAP", "fast"), ("no rush", "flexible"),
    ("normal", "normal"), (None, "normal"), ("whenever the moon is full", "normal"),
])
def test_timeline(value, expected):
    assert read(timeline_priority=value).paper.timeline_priority == expected


@pytest.mark.parametrize("value,expected", [
    ("journal articles", "journals"), ("journal only", "journals"), ("only journals", "journals"),
    ("academic journals", "journals"), ("no conferences", "journals"),
    ("conference proceedings", "conferences"), ("conference papers", "conferences"),
    ("journals and conferences", "either"), ("both", "either"),
    ("anything but journals", None), ("not journals", None), (["journals"], "journals"),
])
def test_venue_type(value, expected):
    assert read(venue_type=value).venue_type == expected


@pytest.mark.parametrize("value,expected", [
    (["none"], []), (["None", None, "suicide"], ["suicide"]), (None, []), ("self-harm", ["self-harm"]), ({"a": 1}, []),
])
def test_placeholder_topics_are_not_sensitive_content(value, expected):
    assert read(sensitive_content=value).paper.sensitive_content == expected


def test_topics_null_is_an_empty_list():
    assert read(topics=None).paper.topics == []


def test_languages_named_in_one_string():
    assert read(manuscript_languages="English and Chinese").paper.manuscript_languages == ["English", "Chinese"]


def test_the_log_names_the_field_and_never_its_content(capsys):
    read(word_count="ZEBRA thousand", venue_type="ZEBRA", timeline_priority={"ZEBRA": 1})
    err = capsys.readouterr().err
    assert "word_count" in err and "venue_type" in err and "timeline_priority" in err
    assert "ZEBRA" not in err
    read(word_count=None, venue_type="none")
    assert capsys.readouterr().err == ""  # silence is not an unreadable answer


@pytest.mark.parametrize("answer", [None, [], "text", 7])
def test_an_answer_that_is_no_object_is_an_empty_one(answer):
    with pytest.raises(providers.ModelError) as e:
        paper_input.read_answer(answer)
    assert e.value.code == "empty"


def test_any_mixture_of_odd_types_still_screens():
    odd = [None, "", "null", "false", "8,000", -1, 0, 3.5, True, [], ["none"], [None], {"a": 1}, "\u7121"]
    for value in odd:
        reading = paper_input.read_answer({name: value for name in paper_input.PAPER_SCHEMA["properties"]})
        main.screen(reading.paper, reading.venue_type)
        json.dumps(reading.applied(), allow_nan=False)


# ---------- Budget ----------

@pytest.mark.parametrize("amount,currency,expected", [
    (30000, "TWD", {"amount": 30000, "currency": "TWD", "usd": 908, "rate_date": "2026-12-21"}),
    ("NT$30,000", "NT$", {"amount": 30000, "currency": "TWD", "usd": 908, "rate_date": "2026-12-21"}),
    (500, "pounds sterling", {"amount": 500, "currency": "GBP", "usd": 639, "rate_date": "2026-12-21"}),
    (1000, "eur", {"amount": 1000, "currency": "EUR", "usd": 1071, "rate_date": "2026-12-21"}),
    (1500, "USD", {"amount": 1500, "currency": "USD", "usd": 1500, "rate_date": None}),
    (1500, "$", {"amount": 1500, "currency": "USD", "usd": 1500, "rate_date": None}),
    (0, None, {"amount": 0, "currency": "USD", "usd": 0, "rate_date": None}),
    (400, None, {"amount": 400, "currency": None, "usd": None, "rate_date": None}),
    (400, "kr", {"amount": 400, "currency": "kr", "usd": None, "rate_date": None}),
])
def test_budget_currencies(amount, currency, expected):
    reading = read(budget_amount=amount, budget_currency=currency)
    assert reading.budget == expected
    assert reading.paper.apc_budget == expected["usd"]
    assert {"key": "budget", "value": expected} in reading.applied()


def test_no_budget_is_no_budget():
    reading = read()
    assert reading.budget is None and reading.paper.apc_budget is None
    assert not [a for a in reading.applied() if a["key"] == "budget"]


def test_an_unknown_currency_is_reported_and_asked_about_not_applied():
    reading = read(budget_amount=400, budget_currency="kr", word_count=8000, irb=True, venue_type="journals")
    items = main.unstated_items(reading.paper, reading.venue_type, reading.budget)
    assert [k for k, _ in items] == ["budget"] and "400 kr" in items[0][1]
    text, missing = main.open_questions(reading.paper, reading.venue_type, reading.budget)
    assert missing == ["budget"] and "currency" in text
    assert not [r for r in main.screen(reading.paper, "journals").left_out if r["reason"] == "fee"]


def test_thirty_thousand_taiwan_dollars_rule_venues_out():
    left_out = {r["reason"]: r["count"] for r in main.screen(read(budget_amount=30000, budget_currency="TWD").paper).left_out}
    assert left_out.get("fee", 0) > 0


def test_the_rate_table_names_its_sources_and_date():
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", money.RATE_DATE)
    assert "ecb.europa.eu" in money.RATES["sources"]["per_eur"] and "cbc.gov.tw" in money.RATES["sources"]["per_usd"]
    assert set(money._ALIASES.values()) <= set(money.USD_PER_UNIT)
    # An amount in yen and one in pounds, so that no rate is upside down.
    assert money.to_usd(10_000, "JPY") < 100 and money.to_usd(100, "GBP") > 100


# ---------- Methods ----------

def test_committed_method_vocabulary_matches_the_corpus():
    committed = json.loads(build_method_vocabulary.OUTPUT_PATH.read_text(encoding="utf-8"))
    assert committed == build_method_vocabulary.collect_methods(), (
        "method_vocabulary.json is stale. Run: python demo/backend/build_method_vocabulary.py")


@pytest.mark.parametrize("wording,matched", [
    ("qualitative semi-structured interviews", "interviews"),
    ("Autoethnography", "autoethnography"),
    ("theoretical", "theoretical"),
    ("quantitative survey", "quantitative"),
    ("mixed methods with a survey", "mixed methods"),
    ("tea-leaf reading", "tea-leaf reading"),
])
def test_method_wording_reaches_the_tables(wording, matched):
    assert paper_input.match_method(wording) == matched


def test_matched_methods_reach_many_entries_and_the_wording_is_kept():
    reading = read(methodology="interviews", methodology_as_written="semi-structured interviews with 20 nurses")
    assert reading.method_as_written == "semi-structured interviews with 20 nurses"
    scored = main._score_all(reading.paper)
    assert sum(js.dimension_scores.get("methodology_fit") is not None for js in scored if not js.eliminated) > 100


def test_the_prompt_offers_the_method_names():
    prompt = main._build_extraction_prompt("TEXT")
    assert "autoethnography\n" in prompt and "methodology_as_written" in prompt and prompt.endswith("<visitor_text>\nTEXT\n</visitor_text>")


@pytest.mark.parametrize("method,theoretical", [
    ("theoretical / conceptual", True), ("philosophical argument", True), ("conceptual analysis", True),
    ("critical discourse analysis", False), ("interviews", False), (None, False),
])
def test_ethics_is_not_asked_of_a_theory_paper(method, theoretical):
    assert explain.is_theoretical(method) is theoretical


def test_applied_lists_only_what_the_text_said():
    assert read(timeline_priority="normal", oa_required=False, ai_usage="unstated", preprint_intent=False,
                fields=["hci"]).applied() == []
    reading = read(word_count="8,000", oa_required="true", ai_usage="editing", irb=False, preprint_intent=True,
                   timeline_priority="urgent", manuscript_languages=["Chinese"], character_count=20000,
                   multilingual_venues="last", venue_type="journals")
    assert {a["key"]: a["value"] for a in reading.applied()} == {
        "venue_type": "journals", "word_count": 8000, "character_count": 20000, "oa_required": True,
        "ai_usage": "editing", "irb": False, "preprint": True, "timeline": "fast", "languages": ["Chinese"],
        "multilingual_venues": "last"}
