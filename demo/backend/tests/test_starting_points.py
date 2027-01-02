"""Starting from a direction instead of a paper, and limits set after a first
result. Uses the real corpus with a fake provider."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))

import main  # noqa: E402
import usage  # noqa: E402
from test_events import Fake, follow_up, fresh, recommend, stage  # noqa: E402, F401

NLP = {"topics": ["Machine translation", "Natural Language Processing Techniques"], "methodology": "experimental"}


class Recording(Fake):
    async def extract(self, prompt, schema):
        if schema not in (main.calls.FIND_SCHEMA, main.calls.JUDGE_SCHEMA):
            self.extraction_prompt = prompt
        return await super().extract(prompt, schema)


def kinds(evs) -> list[str]:
    return ["conference" if c["venue_type"].lower().startswith("conference") else "journal"
            for c in stage(evs, "screening")["candidates"]]


def test_a_direction_lists_journals_then_conferences(monkeypatch):
    provider = Recording(NLP)
    evs = recommend(monkeypatch, provider, start="direction", skip_clarify=True)
    found = kinds(evs)
    assert found == ["journal"] * 6 + ["conference"] * 4
    assert all(c["topic_basis"] == "match" for c in stage(evs, "screening")["candidates"][6:])
    assert main.DIRECTION_RULE in provider.extraction_prompt
    assert main.DIRECTION_NOTE in provider.prompt and "no paper yet" in provider.prompt


def test_a_direction_lists_no_venue_whose_topics_do_not_match(monkeypatch):
    evs = recommend(monkeypatch, Fake({**NLP, "topics": ["zzz nothing here"]}), start="direction", skip_clarify=True)
    assert kinds(evs) == []
    assert [d["code"] for name, d in evs if name == "error"] == ["no_topic"]


@pytest.mark.parametrize("topic, venue", [("Philosophy of mind", "mind-and-language"), ("Open Science", "quantitative-science-studies")])
def test_a_subject_the_entries_call_something_else_is_found(monkeypatch, topic, venue):
    evs = recommend(monkeypatch, Fake({**NLP, "topics": [topic]}), start="direction", skip_clarify=True)
    found = stage(evs, "screening")["candidates"]
    assert venue in [c["slug"] for c in found] and {c["topic_basis"] for c in found} == {"match"}


def test_a_paper_that_matches_nothing_is_not_recommended_as_usual(monkeypatch):
    provider = Recording({**NLP, "topics": ["zzz nothing here"]})
    evs = recommend(monkeypatch, provider, skip_clarify=True)
    # Each card says so, which is what puts the page's notice above the list.
    assert {c["topic_basis"] for c in stage(evs, "screening")["candidates"]} <= {"none", "no-data"}
    assert main.NO_TOPIC_NOTE in provider.prompt and "your top pick, which is" not in provider.prompt


def test_in_a_paper_too_the_venues_that_match_come_first(monkeypatch):
    provider = Recording({**NLP, "topics": ["Philosophy of mind", "zzz nothing here"]})
    first = stage(recommend(monkeypatch, provider, skip_clarify=True), "screening")["candidates"][0]
    assert first["topic_basis"] == "match"
    assert main.NO_TOPIC_NOTE not in provider.prompt and "your top pick, which is" in provider.prompt


@pytest.mark.parametrize("wanted,kind", [("journals", "journal"), ("conferences", "conference")])
def test_a_direction_keeps_to_the_kind_the_author_named(monkeypatch, wanted, kind):
    evs = recommend(monkeypatch, Fake({**NLP, "venue_type": wanted}), start="direction", skip_clarify=True)
    assert set(kinds(evs)) == {kind}


def test_a_method_the_direction_does_not_word_is_dropped(monkeypatch):
    evs = recommend(monkeypatch, Fake(NLP), start="direction", skip_clarify=True)
    assert stage(evs, "parsing")["paper"]["methodology"] is None
    assert stage(evs, "parsing")["paper"]["methodology_matched"] is None
    evs = recommend(monkeypatch, Fake({**NLP, "methodology_as_written": "an experiment"}),
                    start="direction", skip_clarify=True)
    assert stage(evs, "parsing")["paper"]["methodology"] == "an experiment"


def test_a_paper_search_is_unchanged(monkeypatch):
    provider = Recording(NLP)
    evs = recommend(monkeypatch, provider, skip_clarify=True)
    assert stage(evs, "parsing")["paper"]["methodology"] == "experimental"
    assert main.DIRECTION_RULE not in provider.extraction_prompt
    assert main.DIRECTION_NOTE not in provider.prompt


def test_conditions_replace_what_was_read_and_nothing_is_asked(monkeypatch):
    provider = Fake({**NLP, "word_count": 9000, "budget_amount": 5000, "budget_currency": "USD"})
    evs = recommend(monkeypatch, provider, conditions={"budget_usd": 0, "irb": False})
    assert "clarify" not in dict(evs)
    applied = {a["key"]: a["value"] for a in stage(evs, "parsing")["paper"]["applied"]}
    assert applied["budget"]["usd"] == 0 and applied["irb"] is False
    assert "word_count" not in applied and "word_count" in stage(evs, "parsing")["unstated_keys"]
    assert any(r["reason"] == "fee" for r in stage(evs, "screening")["left_out"])
    assert "publication fees: cannot pay any\nlength: not stated\nethics approval: human participants, no approval" \
        in provider.prompt


def test_conditions_reach_a_followup(monkeypatch):
    provider = Fake()
    follow_up(monkeypatch, provider, start="direction", conditions={"budget_usd": 1200, "character_count": 20000})
    assert "research direction (no paper yet)" in provider.prompt
    assert "at most US$1,200\nlength: 20,000 Chinese characters" in provider.prompt


@pytest.mark.parametrize("body", [
    {"start": "calls"}, {"conditions": {"budget_usd": -1}}, {"conditions": {"word_count": 0}},
    {"conditions": {"irb": "maybe"}}, {"conditions": {"topics": []}}, {"conditions": {"topics": ["  "]}},
    {"conditions": {"topics": ["x"] * (main.MAX_TOPICS + 1)}}, {"conditions": {"topics": ["x" * 301]}},
])
def test_values_outside_the_closed_sets_are_refused(monkeypatch, body):
    monkeypatch.setattr(main, "PROVIDER", Fake())
    assert TestClient(main.app).post("/api/recommend", json={"paper_description": "x", **body}).status_code == 422


def test_starting_points_are_counted_without_content(monkeypatch, tmp_path):
    path = tmp_path / "usage.json"
    monkeypatch.setattr(main, "USAGE", usage.UsageCounter(path))
    recommend(monkeypatch, Fake(NLP), start="direction", skip_clarify=True)
    recommend(monkeypatch, Fake(NLP), skip_clarify=True)
    recommend(monkeypatch, Fake(NLP), skip_clarify=True)
    assert usage.UsageCounter(path).snapshot()["days"][-1]["starts"] == {"paper": 2, "direction": 1, "calls": 0}
    with pytest.raises(ValueError):
        main.USAGE.record("completed", start="my secret paper")


@pytest.mark.parametrize("text, none", [
    ("全文約 7,000 字，以英文撰寫，沒有開放近用費預算。", True), ("沒有預算", True), ("沒有出版費的預算", True), ("付不出刊登費", True),
    ("無 APC 預算", True), ("no budget for open-access fees", True), ("We have no publication budget.", True), ("I cannot pay any fees", True),
    ("沒有預算限制", False), ("還沒有出版費預算的數字", False), ("沒有設定預算", False), ("預算 500 美元", False), ("no budget limit", False),
    ("沒有研究經費", False), ("沒有參與者，預算 500 美元", False), ("a study of a no-frills budget airline", False),
])
def test_no_budget_is_read_by_the_code_when_the_model_leaves_it_out(monkeypatch, text, none):
    evs = recommend(monkeypatch, Fake(NLP), text, skip_clarify=True)
    assert ("budget" not in stage(evs, "parsing")["unstated_keys"]) == none


def test_a_budget_the_model_did_read_stands(monkeypatch):
    evs = recommend(monkeypatch, Fake({**NLP, "budget_amount": 300, "budget_currency": "USD"}),
                    "no budget at the school, 300 dollars of my own", skip_clarify=True)
    assert stage(evs, "parsing")["paper"]["apc_budget"] == 300


def test_what_rules_venues_out_has_to_be_answered():
    assert {"word_count", "character_count", "budget_amount", "irb", "venue_type"} <= set(main.PAPER_SCHEMA["required"])


def read_topics(monkeypatch, text, start="direction", **answer):
    evs = recommend(monkeypatch, Fake({**NLP, **answer}), text, start=start, skip_clarify=True)
    return stage(evs, "parsing")["paper"]["topics"], [c["slug"] for c in stage(evs, "screening")["candidates"]]


@pytest.mark.parametrize("guess", [["Philosophical Thought and Analysis"], ["Free Will and Agency", "Philosophy, Ethics, and Existentialism"]])
def test_a_direction_is_searched_by_the_subject_it_names_too(monkeypatch, guess):
    topics, slugs = read_topics(monkeypatch, "心靈哲學", topics=guess, subject_names=["philosophy of mind"])
    assert topics == guess + ["philosophy of mind"]
    assert {"philosophical-psychology", "mind-and-language", "synthese"} & set(slugs[:4])


def test_the_subject_does_not_push_out_the_topics_that_were_read(monkeypatch):
    listed = ["E-Learning and Knowledge Management", "Online and Blended Learning", "Digital Education and Society"]
    _, slugs = read_topics(monkeypatch, "數位學習", topics=listed, subject_names=["digital learning"])
    assert "learning-media-and-technology" in slugs[:5] and "information-technology-and-libraries" not in slugs[:5]


def test_a_longer_direction_keeps_its_topics_and_adds_the_subject(monkeypatch):
    topics, _ = read_topics(monkeypatch, "Philosophy of mind and how machine translation changes what we call understanding",
                            subject_names=["philosophy of mind", "machine translation"])
    assert topics == NLP["topics"] + ["philosophy of mind"]


def test_a_name_said_of_many_settings_is_not_searched_for(monkeypatch):
    listed = ["Digital Economy and Work Transformation", "Artificial Intelligence Applications"]
    assert read_topics(monkeypatch, "生成式 AI", topics=listed, subject_names=["generative AI"])[0] == listed


def test_a_paper_keeps_the_topics_that_were_read(monkeypatch):
    assert read_topics(monkeypatch, "心靈哲學", "paper", subject_names=["philosophy of mind"])[0] == NLP["topics"]


def test_a_topic_that_no_venue_lists_is_helped_out_by_the_subjects(monkeypatch):
    """Two of three topics found nothing, and a paper on suppliers went to operational research."""
    topics = ["Reciprocity among Procurement Partners", "Supply Chain and Inventory Management"]
    read, slugs = read_topics(monkeypatch, "Trust between firms and those that supply them", "paper", topics=topics,
                              subject_names=["supplier relationships"])
    assert read == topics + ["supplier relationships"]
    assert "journal-of-operations-management" in slugs[:2]     # with Decision Sciences, which publishes on supply chains too


@pytest.mark.parametrize("languages, words, chars", [(["English"], 7000, None), (["Chinese"], None, 7000), (None, None, 7000)])
def test_a_length_in_zi_of_an_english_manuscript_is_in_words(languages, words, chars):
    paper = main.paper_input.read_answer({**NLP, "character_count": 7000, "manuscript_languages": languages}).paper
    assert (paper.word_count, paper.character_count) == (words, chars)


@pytest.mark.parametrize("text, words", [("全文約 7,000 字，以英文撰寫", 7000), ("全文約 7,000 字", None), ("7,000 字，研究英文教學", None)])
def test_the_text_says_the_unit_when_the_model_names_no_language(text, words):
    assert main.paper_input.read_answer({**NLP, "character_count": 7000}, text).paper.word_count == words
