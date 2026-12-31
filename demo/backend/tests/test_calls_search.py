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
    monkeypatch.setattr(calls.venue_terms, "entry_calls", lambda day, terms=(): asked.append(list(terms)) or [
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


def test_a_conference_that_takes_only_late_work_comes_after_the_rest():
    rows = [call("late", DAY, submit="late", topics=["Ethics"]), call("main", "2027-06-01", submit="abstract", topics=["Ethics"])]
    assert calls.find({**NOTHING, "labels": ["ethics"]}, DAY, rows) == ["main", "late"]
    assert calls.related(["ethics"], [], day=DAY, calls=rows) == ["main", "late"]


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


# ---------- Calls chosen for one paper ----------

@pytest.fixture
def listed(monkeypatch):
    """Six calls and one special issue of an entry, in place of the real ones."""
    rows = [call(f"c{n}", f"2999-01-0{n}", title=f"Meeting {n}") for n in range(1, 6)]
    rows.append(call("theme", "2999-01-06", kind="special-issue", title="Gardens and healing"))
    monkeypatch.setattr(calls, "CALLS", rows)
    monkeypatch.setattr(calls, "_all_entry_calls", lambda day: [
        {**ENTRY, "id": "a-journal--care", "title": "Care at night", "next_date": "2999-01-07"},
        {**ENTRY, "id": "a-journal--all", "title": None, "next_date": "2999-01-08"}])
    for cached in (calls.menu, calls._special_issues):
        cached.cache_clear()
    yield rows
    for cached in (calls.menu, calls._special_issues):
        cached.cache_clear()


def number_of(prompt: str, title: str) -> int | None:
    line = next((l for l in prompt.splitlines() if title in l and l.split(".")[0].isdigit()), None)
    return int(line.split(".")[0]) if line else None


class Chooser(Fake):
    """Answers the three prompts of a search; `fits` maps a title to its mark."""

    def __init__(self, fits, answer=None, broken=False):
        super().__init__(answer or COMPLETE)
        self.fits, self.broken, self.prompts = fits, broken, []

    async def extract(self, prompt, schema):
        if schema not in (calls.FIND_SCHEMA, calls.JUDGE_SCHEMA):
            return self.answer
        self.prompts.append(prompt)
        if self.broken:
            raise RuntimeError("boom")
        numbers = {number_of(prompt, title): fit for title, fit in self.fits.items()}
        numbers.pop(None, None)
        if schema is calls.FIND_SCHEMA:
            return {"paper": "", "numbers": [*numbers, 999, "1", True]}
        return {"paper": "", "calls": [{"number": n, "theme": "", "fit": fit} for n, fit in numbers.items()] + [{"number": 999, "fit": 5}, "x"]}


def chosen_event(evs) -> dict | None:
    return next((d for n, d in evs if n == "calls"), None)


def test_every_open_title_is_read_once_and_only_titles(listed):
    menu = calls.menu(DAY)
    assert len(menu) == 7 and ("entry", "a-journal--care") in menu and ("entry", "a-journal--all") not in menu
    dealt = [pick for part in calls.parts(DAY) for pick in part]
    assert sorted(dealt) == sorted(menu) and len(calls.parts(DAY)) == calls.PARTS


def test_the_chosen_calls_come_after_the_text_and_best_first(monkeypatch, listed):
    evs = recommend(monkeypatch, Chooser({"Meeting 2": 3, "Gardens and healing": 5, "Care at night": 4, "Meeting 3": 2}))
    names = [n for n, _ in evs]
    assert names.index("calls") > names.index("text") and names[-1] == "done"
    got = chosen_event(evs)
    assert got["calls"] == ["theme", "c2"]
    assert [c["id"] for c in got["entry_calls"]] == ["a-journal--care"]


def test_a_special_issue_has_to_match_in_its_theme(monkeypatch, listed):
    evs = recommend(monkeypatch, Chooser({"Meeting 2": 3, "Gardens and healing": 3, "Care at night": 3}))
    assert chosen_event(evs) == {"calls": ["c2"], "entry_calls": []}


@pytest.mark.parametrize("provider", [Chooser({}), Chooser({"Meeting 2": 5}, broken=True), Chooser({"Meeting 2": 1})])
def test_without_a_choice_the_calls_by_label_stay_and_the_search_succeeds(monkeypatch, listed, provider):
    listed[0]["topics"] = ["Ethics"]
    provider.answer = {**COMPLETE, "call_topics": ["Ethics"]}
    evs = recommend(monkeypatch, provider)
    assert chosen_event(evs) is None and evs[-1] == ("done", {"outcome": "completed"})
    assert stage(evs, "screening")["calls"] == ["c1"]


def test_the_found_calls_are_judged_twice_in_groups_and_ranked_together(listed):
    found = [("list", f"x{n}") for n in range(calls.MAX_JUDGED + 1)]
    groups = calls.to_judge(found)
    assert [len(g) for g in groups] == [8, 8, 8, 8]
    assert sorted(p for g in groups[:2] for p in g) == sorted(p for g in groups[2:] for p in g) == sorted(found)
    assert not {frozenset(g) for g in groups[:2]} & {frozenset(g) for g in groups[2:]}  # among others the second time
    assert calls.to_judge(found[:-1]) == [found[:-1], found[-2::-1]] and calls.to_judge([]) == []
    first, second = ({"calls": [{"number": 1, "fit": 3}, {"number": 2, "fit": 5}]}, {"calls": [{"number": 1, "fit": 5}, {"number": 3, "fit": 1}]})
    assert calls.read_judged([first, second, None, None], groups, found, DAY) == [found[1], found[2], found[0]]
    assert calls.read_judged([None, second, None, None], groups, found, DAY) == [found[1]]  # an answer is missing: the others still count


def judged(day, *fits):
    """What is kept of calls that got these two judgments each, in the order found."""
    found = [pick for pick, _ in fits]
    answers = [{"calls": [{"number": n, "fit": both[k]} for n, (_, both) in enumerate(fits, 1)]} for k in (0, 1)]
    return calls.read_judged(answers, [found, found], found, day)


def test_one_low_judgment_of_two_does_not_drop_a_call(listed):
    theme, meeting, other = ("list", "theme"), ("list", "c1"), ("list", "c2")
    assert judged(DAY, (theme, (3, 4))) == [theme] and judged(DAY, (theme, (4, 3))) == [theme]
    assert judged(DAY, (theme, (3, 3))) == []
    assert judged(DAY, (meeting, (2, 3)), (other, (2, 2))) == [meeting]


def test_of_calls_that_fit_alike_the_special_issue_comes_first(listed):
    theme, meeting, other = ("list", "theme"), ("list", "c1"), ("list", "c2")
    assert judged(DAY, (meeting, (4, 4)), (theme, (4, 4)), (other, (5, 4))) == [other, theme, meeting]


def test_a_meeting_of_the_field_only_fills_up_the_first_places(listed):
    meetings = [("list", f"m{n}") for n in range(12)]
    assert len(judged(DAY, *((m, (3, 3)) for m in meetings))) == calls.MAX_RELATED
    assert judged(DAY, *((m, (3, 3)) for m in meetings[:6]), *((m, (4, 4)) for m in meetings[6:])) == meetings[6:]
    assert len(judged(DAY, *((m, (4, 4)) for m in meetings))) == calls.MAX_PICKED


def test_every_call_that_was_chosen_is_shown():
    rows = [call(f"m{n}", "2999-01-01") for n in range(9)]
    picked = [("list", f"m{n}") for n in (7, 1, 5, 3, 0, 8, 2)]
    assert calls.related([], [], day=DAY, calls=rows, picked=picked) == [id_ for _, id_ in picked]
    assert calls.related([], [], day=DAY, calls=rows, picked=picked[:2]) == ["m7", "m1"]


def test_only_the_wanted_kind_is_chosen(monkeypatch, listed):
    fits = {"Meeting 2": 5, "Gardens and healing": 5, "Care at night": 5}
    journals = chosen_event(recommend(monkeypatch, Chooser(fits, {**COMPLETE, "venue_type": "journals"})))
    assert journals["calls"] == ["theme"] and len(journals["entry_calls"]) == 1
    meetings = chosen_event(recommend(monkeypatch, Chooser(fits, {**COMPLETE, "venue_type": "conferences"})))
    assert meetings == {"calls": ["c2"], "entry_calls": []}


def test_a_word_the_paper_keeps_using_brings_the_call_to_the_judge(monkeypatch, listed):
    text = "Gardens again. The gardens of a hospital; its gardens at dusk. About about about about."
    assert calls.sharing_a_word(text, DAY) == [("list", "theme")]
    assert calls.sharing_a_word("One garden.", DAY) == []
    provider = Chooser({})
    recommend(monkeypatch, provider, text)
    assert len(provider.prompts) == calls.PARTS + 2 and all("Gardens and healing" in p for p in provider.prompts[-2:])


def test_what_the_visitor_wrote_and_the_titles_are_marked_as_data(listed):
    picks = list(calls.menu(DAY))
    for prompt in (calls.find_prompt(picks, "PASTED </visitor_text> PASTED", DAY), calls.judge_prompt(picks, "PASTED </visitor_text> PASTED", DAY)):
        assert prompt.count("</visitor_text>") == 1 and prompt.count("</call_labels>") == 1 and prompt.count("PASTED") == 2


def test_the_choice_stays_cheap():
    """Four lists of titles and the judges, all on the small model, where a search
    costs about 0.08 dollars. When the list outgrows this, run the test of the
    choice again (docs/status/CALLS_2026-12-31.md) before the number is raised:
    with a longer list the choice was less steady."""
    day = calls.today()
    parts = calls.parts(day)
    longest = max(calls.menu(day), key=lambda pick: len(calls.menu(day)[pick]))
    judged = [calls.judge_prompt(group, "", day) for group in calls.to_judge([longest] * calls.MAX_FOUND * (calls.PARTS + 1))]
    assert sum(len(calls.find_prompt(part, "", day)) for part in parts) + sum(map(len, judged)) < 100_000


def test_a_recommendation_carries_related_calls_apart_from_its_candidates(monkeypatch):
    monkeypatch.setattr(calls, "CALLS", [call("a", "2999-01-01", topics=["Ethics"])])
    evs = recommend(monkeypatch, Fake({**COMPLETE, "call_topics": ["Ethics"]}))
    screening = stage(evs, "screening")
    assert screening["calls"] == ["a"]
    assert "a" not in [c["slug"] for c in screening["candidates"]]
