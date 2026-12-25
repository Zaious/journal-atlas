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


# ---------- A length the model left out ----------

def lengths(text, **answer):
    paper = paper_input.read_answer({"topics": ["x"], "word_count": None, "character_count": None, **answer}, text).paper
    return paper.word_count, paper.character_count


@pytest.mark.parametrize("text,words", [
    ("A philosophical argument about luck. About 9,500 words, no budget for open-access fees.", 9500),
    ("A 9500-word paper on moral luck.", 9500), ("I have a 9,500 word manuscript about sleep.", 9500),
    ("My article is about 8k words.", 8000), ("8k words, journals only", 8000), ("Moral luck; 9.5k words.", 9500),
    ("The manuscript runs to roughly 12 thousand words and compares two schools.", 12000),
    ("Interviews with 18 midwives in 3 hospitals in 2024. 7,000 words.", 7000),
    ("I have written a 9,500-word philosophy paper on luck.", 9500), ("Our manuscript of 9,500 words asks why.", 9500),
    ("Word count: 7200 words", 7200), ("My paper (9,500 words) asks whether luck matters.", 9500),
    ("9,500 words. As I said, the paper is 9,500 words long.", 9500),
])
def test_a_length_the_model_left_out_is_read_from_the_text(text, words):
    assert lengths(text) == (words, None)


@pytest.mark.parametrize("text,words,characters", [
    ("一篇哲學論證：運氣不會減弱道德責任。約 9,500 字，以英文投稿，沒有開放近用費用的預算。", 9500, None),
    ("一篇哲學論證。約 9,500 字，沒有預算。", None, 9500), ("全文共 1.2 萬字。", None, 12000),
    ("全文約１.２萬字，用英文撰寫", 12000, None), ("一篇 8000 字的論文，談睡眠", None, 8000),
    ("訪談 18 位助產師，論文約 7 千字", None, 7000), ("字數：9500字左右", None, 9500), ("全文約9500字，以英文投稿", 9500, None),
])
def test_a_length_in_zi_keeps_its_rule(text, words, characters):
    assert lengths(text) == (words, characters)


@pytest.mark.parametrize("text", [
    "", "No length here, 24 households.", "In 2024 we interviewed 9500 people.",
    # two figures
    "The paper is 9,500 words, the abstract 250 words.", "8,000 to 9,500 words", "8,000-9,500 words.", "約 8,000 至 9,500 字",
    "8,000 words, or 9,500 words with notes", "論文 9,500 字，摘要 300 字", "Between 8k and 9k words.",
    # another thing's
    "Abstract: 1,500 words", "An extended abstract (1,000 words) on luck.", "摘要約 1,000 字", "延伸摘要，共 1,000 字",
    "The journal's limit is 8,000 words.", "The journal allows 8,000 words", "Up to 8,000 words.", "期刊上限 8,000 字", "不超過 8,000 字",
    "The limit, 8,000 words, is a problem.",
    "We analysed a corpus of 9,500 words.", "語料共 9,500 字", "The corpus comes from news sites, 9,500 words.", "逐字稿約 9,500 字",
    "Participants read a 1,500-word article.", "學生每人寫一篇 800 字的文章", "Students wrote 1,000 words.", "Lexical decision with 2,000 words.",
    "A study of 40 words.", "40 words", "Speech at 1,500 words per hour",
    "A close reading of a 3,000-word essay.", "A paper on a 9,500-word manuscript from 1602.", "論文分析一篇 3,000 字的文章",
    "翻譯一篇 5,000 字的文章", "The paper compares an article of 9,500 words with its source.", "1,000 words from the paper",
    "The paper must be 8,000 words", "Their paper has 9,500 words", "訪談稿約 9,500 字", "目標期刊要 8,000 字",
    "Cut from 12,000 words.", "The paper was cut from 12,000 words", "從 12,000 字刪減", "原稿 12,000 字",
    "9,500 字元", "收錄 9,500 字彙", "9,500 words. " * 1000,
])
def test_a_length_that_may_be_another_things_is_left_out(text):
    assert lengths(text) == (None, None)


def test_a_figure_of_the_model_stands():
    text = "About 9,500 words."
    assert lengths(text, word_count=8000) == (8000, None)
    assert lengths(text, character_count=8000) == (None, 8000)
    assert lengths(text, word_count="6,000 to 8,000") == (None, None)


def test_a_length_from_the_text_is_shown_and_applied_as_the_models():
    text = "About 9,500 words."
    from_text = paper_input.read_answer({"topics": ["x"]}, text)
    from_model = paper_input.read_answer({"topics": ["x"], "word_count": 9500}, text)
    assert from_text.applied() == from_model.applied() == [{"key": "word_count", "value": 9500}]
    assert from_text == from_model == paper_input.read_answer({"topics": ["x"], "word_count": '"null"'}, text)
    assert "word_count" not in [key for key, _ in main.unstated_items(from_text.paper)]


def test_the_log_does_not_repeat_the_text(capsys):
    paper_input.read_answer({"topics": ["x"]}, "My secret paper. About 9,500 words.")
    err = capsys.readouterr().err
    assert "length" in err and "secret" not in err and "9" not in err
