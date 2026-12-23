"""Finding open calls for papers: what is shown, what matches, and what happens
when the sentence cannot be read."""

from __future__ import annotations

import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calls  # noqa: E402
import main  # noqa: E402
import providers  # noqa: E402
from test_events import COMPLETE, Fake, fresh, recommend, stage  # noqa: E402, F401

DAY = "2027-01-10"
NOTHING = {"labels": [], "title_words": [], "kinds": [], "deadline_from": None, "deadline_to": None}


def call(id_, deadline="2027-02-01", kind="conference", topics=(), title="A meeting", signals=(), **more):
    return {"id": id_, "title": title, "kind": kind, "deadline": deadline, "topics": list(topics), "venue": None,
            "venue_name": None, "series": None,
            "verification": {"status": "evidence", "signals": list(signals)}, **more}


def journal(id_, signals, **more):
    c = call(id_, kind="journal-call", signals=signals, **more)
    c["verification"]["matched_by"] = "name"
    return c


def test_only_checked_calls_with_a_deadline_are_loaded():
    assert calls.CALLS
    assert {c["verification"]["status"] for c in calls.CALLS} <= {"entry", "evidence"}
    assert calls.LABELS and "general" not in calls.LABELS


def test_a_call_is_open_through_its_deadline_and_not_after():
    rows = [call("past", "2027-01-09"), call("today", DAY), call("later", "2027-03-01")]
    assert calls.find(NOTHING, DAY, rows) == ["today", "later"]


def test_subject_kind_and_dates_are_all_applied():
    rows = [call("far", "2027-06-01", topics=["Philosophy of Mind"]),
            call("near", "2027-02-01", topics=["Philosophy of Mind, Miscellaneous"]),
            call("other-subject", topics=["Ethics"]),
            call("journal", kind="special-issue", topics=["Philosophy of Mind"]),
            call("title", "2027-03-01", title="Minds and machines")]
    query = {**NOTHING, "labels": ["philosophy of mind"], "title_words": ["machine"], "kinds": ["conference"],
             "deadline_to": "2027-04-01"}
    assert calls.find(query, DAY, rows) == ["title", "near"]


def test_a_word_matches_as_it_does_in_the_skill():
    rows = [call("ai", title="AI in schools"), call("agents", title="Agents at work"), call("fair", title="Fair trade"),
            call("topic", topics=["Large Language Models"])]

    def found(word):
        return calls.find({**NOTHING, "title_words": [word]}, DAY, rows)
    assert found("AI") == ["ai"] and found("agent") == ["agents"] and found("large language model") == ["topic"]


ENTRY = {"venue": "A Journal", "entry": "a-journal", "matched": [], "next_date": "2027-02-01", "days_left": 22,
         "kind": "special-issue", "text": "One: 1 February 2027", "urls": ["https://example.org"], "read": "2026-12-22"}


def test_what_the_entries_record_is_held_to_the_same_kind_and_dates(monkeypatch):
    asked = []
    monkeypatch.setattr(calls.query_calls, "search_entries", lambda day, terms=(): asked.append(list(terms)) or [
        ENTRY, {**ENTRY, "entry": "a-conference", "kind": "conference", "next_date": "2027-05-01"}])
    calls._all_entry_calls.cache_clear()

    def slugs(**q):
        return [c["entry"] for c in calls.find_entries({**NOTHING, "title_words": ["AI"], **q}, DAY)]
    assert slugs(labels=["ethics"]) == ["a-journal", "a-conference"] and asked == [["AI", "ethics"]]
    assert slugs(kinds=["conference"]) == ["a-conference"]
    assert slugs(kinds=["workshop"]) == []
    assert slugs(deadline_to="2027-03-01") == ["a-journal"]
    assert slugs(deadline_from="2027-03-01") == ["a-conference"]
    assert [c["entry"] for c in calls.related_entries(["other", "a-conference", "a-journal"], DAY)] == ["a-conference", "a-journal"]
    calls._all_entry_calls.cache_clear()


def test_the_entries_do_record_open_calls():
    found = calls.find_entries({**NOTHING, "title_words": ["generative AI", "knowledge work", "future of work"]}, "2026-12-23")
    assert found and all(c["next_date"] >= "2026-12-23" and c["entry"] and c["text"] for c in found)


def test_what_cannot_be_read_is_left_out():
    read = calls.read_query({"labels": [calls.LABELS[0].title(), "No such label"], "title_words": ["none", "agency"],
                             "kinds": ["conference", "party"], "deadline_from": "soon", "deadline_to": "2027-02-31"}, "a conference")
    assert read == {**NOTHING, "labels": [calls.LABELS[0]], "title_words": ["agency"], "kinds": ["conference"]}
    assert calls.read_query({"deadline_from": "2027-05-01", "deadline_to": "2027-02-01"}, "") == NOTHING
    with pytest.raises(providers.ModelError):
        calls.read_query("text", "")


@pytest.mark.parametrize("sentence, kinds", [
    ("生成式 AI 或 AI 倫理，兩個月內截止的研討會", ["conference", "workshop"]),
    ("心靈哲學的工作坊", ["workshop"]), ("知識工作的特刊", ["journal"]), ("想投期刊，三月前截止", ["journal"]),
    ("期刊或工作坊都可以", ["journal", "workshop"]), ("AI 倫理的徵稿", None), ("除了工作坊都可以", None),
    ("a conference on ethics", None),
])
def test_chinese_words_for_a_kind_have_a_fixed_meaning(sentence, kinds):
    assert calls.chinese_kinds(sentence) == kinds
    # The model's own reading stands only where the sentence settles nothing.
    assert calls.read_query({"kinds": ["other"]}, sentence)["kinds"] == (kinds or (["other"] if "工作坊" in sentence or "conference" in sentence else []))


@pytest.mark.parametrize("sentence, kept", [
    ("AI 倫理的徵稿，三月前截止", False), ("open calls on AI ethics", False), ("ethics on Facebook", False),
    ("a symposium on ethics", True), ("Special Issues on ethics", True), ("a book on ethics", True), ("倫理學專書", True),
])
def test_a_sentence_that_names_no_kind_leaves_none_out(sentence, kept):
    assert calls.read_query({"kinds": ["conference"]}, sentence)["kinds"] == (["conference"] if kept else [])


def test_a_chinese_search_reaches_conferences_when_the_model_says_workshop(monkeypatch):
    monkeypatch.setattr(calls, "CALLS", [call("a", "2999-01-01"), call("b", "2999-01-02", kind="workshop"), call("c", "2999-01-01", kind="special-issue")])
    monkeypatch.setattr(calls, "find_entries", lambda query: [])
    res = ask(monkeypatch, Fake({**NOTHING, "kinds": ["workshop"]}), query="兩個月內截止的研討會")
    assert res.json()["ids"] == ["a", "b"]


def test_a_numbered_or_differently_cased_subject_is_the_same_label():
    assert {calls._label(t) for t in ("1. Ethics", "ETHICS", "Ethics, Miscellaneous")} == {"ethics"}
    assert not [label for label in calls.LABELS if label[0].isdigit() and "." in label[:3]]


def test_a_journal_only_openalex_lists_comes_last_and_is_not_offered_with_a_recommendation():
    weak = journal("weak", [{"source": "openalex"}, {"source": "jufo", "level": "0"}], topics=["Ethics"])
    good = journal("good", [{"source": "openalex"}, {"source": "doaj"}], topics=["Ethics"], deadline="2027-05-01")
    assert calls.only_openalex(weak) and not calls.only_openalex(good)
    assert not calls.only_openalex(call("event"))
    assert calls.find({**NOTHING, "labels": ["ethics"]}, DAY, [weak, good]) == ["good", "weak"]
    assert calls.related(["ethics"], [], day=DAY, calls=[weak, good]) == ["good"]


def test_related_calls_start_with_the_recommended_venues_and_keep_to_the_kind_wanted():
    rows = [call("event", topics=["Ethics"]), call("unrelated"),
            call("venue", "2027-06-01", kind="special-issue", venue="mind")]
    assert calls.related(["ethics"], ["mind"], day=DAY, calls=rows) == ["venue", "event"]
    assert calls.related(["ethics"], ["mind"], "conferences", DAY, rows) == ["event"]
    assert calls.related(["ethics"], ["mind"], "journals", DAY, rows) == ["venue"]
    assert calls.related([], [], day=DAY, calls=rows) == []


def test_a_call_read_on_the_journals_own_page_comes_first():
    listed = call("listed", DAY, topics=["Ethics"])
    own = call("own", "2027-06-01", kind="special-issue", title="Ethics now", sources=[{"site": "x", "role": "publisher"}])
    assert calls.find({**NOTHING, "labels": ["ethics"], "title_words": ["ethics"]}, DAY, [listed, own]) == ["own", "listed"]
    assert calls.find(NOTHING, DAY, [listed, own]) == ["own", "listed"]


def test_an_entrys_sentence_gives_way_to_its_special_issues_one_by_one(monkeypatch):
    row = {"entry": "mind-and-language", "kind": "special-issue", "next_date": "2999-01-01"}
    monkeypatch.setattr(calls.query_calls, "search_entries", lambda day, terms=(): [row])
    monkeypatch.setattr(calls, "CALLS", [])
    found = calls._entry_calls(DAY)
    assert [c["entry"] for c in found] == ["mind-and-language"] and found[0]["terms"]["publisher"]
    monkeypatch.setattr(calls, "CALLS", [call("a", venue="mind-and-language", sources=[{"site": "x", "role": "publisher"}])])
    assert calls._entry_calls(DAY) == []


# ---------- The endpoint ----------

def ask(monkeypatch, provider, own=None, query="Philosophy conferences before March"):
    monkeypatch.setattr(main, "PROVIDER", provider)
    monkeypatch.setattr(main, "CALLS_PROVIDER", own)
    return TestClient(main.app).post("/api/calls", json={"query": query})


def test_a_sentence_gives_ids_and_what_was_read(monkeypatch):
    monkeypatch.setattr(calls, "CALLS", [call("a", "2999-01-01", topics=[calls.LABELS[0]])])
    monkeypatch.setattr(calls, "find_entries", lambda query: [ENTRY])
    res = ask(monkeypatch, Fake({**NOTHING, "labels": [calls.LABELS[0]]}))
    assert res.status_code == 200
    assert res.json() == {"ids": ["a"], "entries": [ENTRY], "read": {**NOTHING, "labels": [calls.LABELS[0]]}}
    day = main.USAGE.snapshot()["days"][-1]
    assert day["starts"]["calls"] == 1 and day["outcomes"]["completed"] == 1


def test_the_search_uses_its_own_key_when_there_is_one(monkeypatch):
    broken = Fake(extract_error=RuntimeError("must not be used"))
    assert ask(monkeypatch, broken, own=Fake(NOTHING)).status_code == 200
    assert ask(monkeypatch, Fake(NOTHING), own=broken).status_code == 503


def test_a_workspace_limit_is_a_used_up_quota_not_a_broken_setting(monkeypatch):
    import anthropic
    body = {"type": "error", "error": {"type": "invalid_request_error",
            "message": "You have reached your specified workspace API usage limits. You will regain access on 2027-02-01."}}
    error = anthropic.BadRequestError(
        "Error code: 400 - " + str(body), body=body,
        response=httpx.Response(400, request=httpx.Request("POST", "https://api.anthropic.com/v1/messages")))
    res = ask(monkeypatch, Fake(extract_error=error))
    assert res.status_code == 503 and res.json()["code"] == "quota"


def test_failures_have_a_code_and_the_sentence_is_not_logged(monkeypatch, capsys):
    res = ask(monkeypatch, Fake(extract_error=RuntimeError("boom")), query="ZEBRA conferences")
    assert res.json()["code"] == "internal"
    assert ask(monkeypatch, None).json()["code"] == "config"
    assert ask(monkeypatch, Fake([]), query="ZEBRA").json()["code"] == "empty"
    assert "ZEBRA" not in capsys.readouterr().err
    assert ask(monkeypatch, Fake(), query="x" * (main.MAX_DESCRIPTION_CHARS + 1)).status_code == 422


def test_the_key_and_model_come_from_their_own_variables(monkeypatch):
    monkeypatch.delenv("CALLS_ANTHROPIC_API_KEY", raising=False)
    assert providers.build_calls_provider(5, 0) is None
    monkeypatch.setenv("CALLS_ANTHROPIC_API_KEY", "test-value")
    monkeypatch.setenv("CALLS_MODEL", "")
    assert providers.build_calls_provider(5, 0).extraction_model == "claude-haiku-5-5"
    monkeypatch.setenv("CALLS_MODEL", "another-model")
    assert providers.build_calls_provider(5, 0).extraction_model == "another-model"


def test_a_recommendation_carries_related_calls_apart_from_its_candidates(monkeypatch):
    monkeypatch.setattr(calls, "CALLS", [call("a", "2999-01-01", topics=["Ethics"])])
    evs = recommend(monkeypatch, Fake({**COMPLETE, "call_topics": ["Ethics"]}))
    screening = stage(evs, "screening")
    assert screening["calls"] == ["a"]
    assert "a" not in [c["slug"] for c in screening["candidates"]]
