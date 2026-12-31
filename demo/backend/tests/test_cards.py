"""What a card says about money, and what stands above the list."""

from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import author_fees  # noqa: E402
import explain  # noqa: E402
import fit_score  # noqa: E402
import main  # noqa: E402
import venue_terms  # noqa: E402
from test_events import COMPLETE, Fake, cards, fresh, recommend, stage, write  # noqa: E402,F401

Paper = fit_score.Paper


def entry_of(slug):
    return next(e for e in main.the_corpus().entries if e.slug == slug)


def card(slug, **paper):
    asked = Paper(**paper)
    js = next(js for js in main._score_all(asked) if js.path == entry_of(slug).path)
    return main.candidate_card(asked, js, 0)


@pytest.mark.parametrize("slug, answer", [
    ("american-journal-of-public-health", "free"), ("journal-of-financial-economics", "charged"), ("collabra-psychology", "charged")])
def test_a_card_gives_the_fee_of_the_calls_page(slug, answer):
    fee = card(slug, apc_budget=9000)["fee"]
    assert fee["answer"] == answer and fee == venue_terms.terms(slug)["fee"]


def test_every_entry_has_a_fee_for_its_card():
    for e in main.the_corpus().entries:
        if e.parsed:
            assert author_fees.read(e.content, e.data) == venue_terms.terms(e.slug)["fee"], e.slug


def test_a_venue_that_needs_an_exemption_says_so_once_and_in_few_words():
    paper = {"apc_budget": 0, "topics": ["biology education"]}
    exempt = card("the-american-biology-teacher", **paper)
    assert exempt["needs_waiver"] is True and exempt["fee"]["page"] == "USD 100"
    assert not [w for w in exempt["warnings"] if w["code"] == "other"]
    assert card("american-journal-of-public-health", **paper)["needs_waiver"] is False


def test_charges_are_not_repeated_as_warnings_but_reach_the_model(monkeypatch, write):
    write("dear", model="Hybrid", apc="$3,000", practical="| Aspect | Detail |\n|---|---|\n| **Submission fee** | USD 100 for members, USD 6,000 for others |\n"
          "| **Page charge** | USD 220 for each page over 10 |")
    provider = Fake(COMPLETE)
    (got,) = cards(monkeypatch, provider).values()
    assert got["fee"]["submission"] == "USD 100 to 6,000"
    assert [w["code"] for w in got["warnings"]] == ["fee_highest"]
    assert "submission fee USD 100 to 6,000" in provider.prompt and "USD 220 for each page beyond" in provider.prompt


def test_who_wants_open_access_is_told_its_price(monkeypatch, write):
    write("hybrid", model="Hybrid", apc="$3,000")
    (got,) = cards(monkeypatch, Fake(COMPLETE)).values()
    assert (got["wants_open_access"], got["fee"]["answer"], got["fee"]["open_access"]) == (False, "free", "USD 3,000")


def test_open_access_that_is_wanted_reaches_the_card():
    assert card("american-journal-of-public-health", oa_required=True)["wants_open_access"] is True


# ---------- Later than its score ----------

def placed(name, score, narrow=0, waiver=False):
    return fit_score.JournalScore(path=Path(name), name=name, score=score, narrow_match=narrow, needs_waiver=waiver,
                                  submission_languages=["English"], dimension_scores={"topic_density": score})


@pytest.mark.parametrize("js, earlier, said", [
    (placed("part", 33.2, 1), [placed("whole", 12.6)], True),
    (placed("part", 9.0, 1), [placed("whole", 12.6)], False),                   # its score alone puts it there
    (placed("part", 33.2, 1), [placed("other part", 40.0, 1)], False),          # so does every venue of the list
    (placed("least", 20.0, 2), [placed("part", 40.0, 1)], False),
    (placed("least", 50.0, 2), [placed("part", 40.0, 1)], True),
    (placed("first", 33.2, 1), [], False),
    (placed("whole", 33.2), [placed("whole too", 40.0)], False),
    (placed("part", 47.0, 1, waiver=True), [placed("affordable", 12.6)], False),  # the waiver is the reason
    (placed("part", 47.0, 1, waiver=True), [placed("whole", 30.0, waiver=True)], True),
])
def test_a_card_says_when_matching_part_of_the_topics_moved_it_back(js, earlier, said):
    assert main.moved_back_for_topics(Paper(topics=["a", "b"]), js, earlier) is said


def test_the_reason_reaches_the_card_of_a_real_search(monkeypatch):
    topics = ["Artificial Intelligence in Education", "Educational Technology and Pedagogy"]
    monkeypatch.setattr(main, "TOP_N_SCREEN", 40)  # a new entry must not push the example off the list
    got = list(cards(monkeypatch, Fake({**COMPLETE, "topics": topics, "budget_amount": 0})).values())
    assert all(isinstance(c["partial_topics"], bool) for c in got)
    # Out of the order of the scores, with the same fee answer: the card has to say why.
    for i, c in enumerate(got):
        if c["partial_topics"]:
            assert any(e["score"] < c["score"] for e in got[:i]), c["name"]
    assert any(c["partial_topics"] for c in got), [(c["name"], c["score"]) for c in got]


# ---------- Above the list ----------

def venue(name, strengths, score=50.0, languages=("English",), ruled_out=None):
    js = fit_score.JournalScore(path=Path(name), name=name, score=score, submission_languages=list(languages) if languages else None,
                                dimension_scores={"topic_density": max(strengths.values())})
    if ruled_out:
        js.eliminated, js.elimination_reason = True, ruled_out
    return js, strengths


def notes(monkeypatch, paper, *venues, report=None, direction=False):
    table = {js.path: strengths for js, strengths in venues}
    monkeypatch.setattr(fit_score, "topic_strengths", lambda _paper, path: table[path])
    results = [js for js, _ in venues]
    return explain.ranking_notes(paper, results, [js for js in results if not js.eliminated], report or {},
                                 {path: path for path in table}, direction)


def test_a_subject_the_entries_do_not_cover(monkeypatch):
    (note,) = notes(monkeypatch, Paper(topics=["oncology"]), venue("a", {"oncology": 60.0}))
    assert (note["code"], note["topics"]) == ("not_covered", ["oncology"]) and "look beyond this list" in note["text"]


def test_limits_that_removed_the_subject(monkeypatch):
    gone = [venue(f"g{i}", {"finance": 90.0}, ruled_out="APC $3,000 exceeds budget $0") for i in range(5)]
    left = [venue(f"l{i}", {"finance": 70.0}) for i in range(3)]
    for kept in (left[:1], left):
        (note,) = notes(monkeypatch, Paper(topics=["finance"]), *gone, *kept)
        assert (note["code"], note["count"], note["of"]) == ("limits", 5, 5 + len(kept))


def test_a_first_place_on_one_topic_and_a_thin_topic(monkeypatch):
    paper = Paper(topics=["a", "b", "c"])
    every = [venue(f"v{i}", {"a": 60.0, "b": 60.0, "c": 60.0}, 30) for i in range(3)]
    narrow = venue("narrow", {"a": 99.0, "b": 0.0, "c": 0.0}, 90)
    (note,) = notes(monkeypatch, paper, narrow, *every)
    assert (note["code"], note["count"], note["of"], note["venues"]) == ("narrow", 1, 3, ["v0", "v1", "v2"])
    assert notes(monkeypatch, paper, narrow, *every, direction=True) == []
    thin = [(js, {**s, "c": 0.0}) for js, s in every[1:]]
    codes = [n["code"] for n in notes(monkeypatch, paper, every[0], *thin, venue("w", {"a": 60.0, "b": 60.0, "c": 0.0}))]
    assert codes == ["few_on_topic"]


def test_what_the_words_of_the_topics_do(monkeypatch):
    report = {"x": {"matches": False, "venues": 0}, "social": {"matches": True, "venues": 80}, "and": {"matches": False, "venues": 0, "ignored": True}}
    many = [venue(f"v{i}", {"social": 60.0}) for i in range(120)]
    assert [(n["code"], n["topics"]) for n in notes(monkeypatch, Paper(topics=["social"]), *many, report=report)] == [
        ("unmatched", ["x"]), ("general", ["social"])]
    # The page has its own sentence for a list where nothing matches.
    assert notes(monkeypatch, Paper(topics=["x"]), *many, report={"x": {"matches": False, "venues": 0}}) == []
    assert [n["code"] for n in notes(monkeypatch, Paper(), *many)] == ["no_topic"]


def test_a_language_nobody_confirmed_counts_the_venues_shown(monkeypatch):
    paper = Paper(topics=["education"], manuscript_languages=["Chinese"])
    venues = [venue(f"v{i}", {"education": 60.0}, languages=None if i < 2 else ("Chinese",)) for i in range(5)]
    (note,) = notes(monkeypatch, paper, *venues)
    assert (note["code"], note["count"], note["languages"]) == ("language", 2, ["Chinese"])


@pytest.mark.parametrize("topics", [["women", "maternal health", "midwifery"], ["asset pricing"], ["oncology"], ["archaeology", "chemistry"], []])
@pytest.mark.parametrize("languages", [["English"], ["Chinese"]])
def test_every_warning_of_the_scorer_is_understood(topics, languages):
    """A sentence that fit_score.py words anew would vanish from the page."""
    paper = Paper(topics=list(topics), apc_budget=0, manuscript_languages=languages)
    data = {e.path: e.data for e in main.the_corpus().entries if e.parsed}
    fit_score.expand_topics(paper, list(data.values()), main.TOPIC_WORDS)
    results = main._score_all(paper)
    lines = fit_score.ranking_warnings(paper, results, {js.path: fit_score.topic_strengths(paper, data[js.path]) for js in results})
    assert [line for line in lines if explain.ranking_note(line) is None] == []


def test_the_page_and_the_model_get_the_same_notes(monkeypatch):
    provider = Fake({**COMPLETE, "topics": ["archaeology", "chemistry"]})
    sent = stage(recommend(monkeypatch, provider, skip_clarify=True), "screening")["ranking_notes"]
    assert [n["code"] for n in sent] == ["few_on_topic"]
    assert sent[0]["text"] in provider.prompt


# ---------- A subject the venue says it does not take ----------

REFUSED = {"topics": ["EFL/ESL Teaching and Learning", "Multilingual Education and Policy"], "subjects": ["EFL writing"]}


def test_a_card_names_the_subject_that_the_venue_refuses():
    got = card("language-and-education", **REFUSED)
    assert got["not_taken"] == "English as a foreign language"
    (warning,) = [w for w in got["warnings"] if w["code"] == "not_taken"]
    assert got["not_taken"] in warning["text"] and not [w for w in got["warnings"] if w["code"] == "other"]
    assert card("language-teaching", **REFUSED)["not_taken"] is None


def test_the_page_says_which_venues_were_moved_down_and_the_answer_does_not_get_them():
    paper = {**COMPLETE, "topics": REFUSED["topics"], "subject_names": REFUSED["subjects"], "methodology": None}
    found = main.screen(main.paper_input.read_answer(paper).paper)
    (note,) = [n for n in found.notes if n["code"] == "not_taken"]
    assert any(v.startswith("Language and Education (") for v in note["venues"]) and note["venues"][0] in note["text"]
    assert "Language and Education" not in [js.name for js in found.candidates]
    assert not [js.name for _, js, _, _ in found.fallbacks if js.not_taken]


def refused_for(text, **answer):
    raw = {**COMPLETE, "topics": REFUSED["topics"], "subject_names": ["second language writing", "automated writing feedback"], **answer}

    class Provider:
        async def consider(self, *args, **kwargs):
            return await self.extract(*args, **kwargs)

        async def extract(self, prompt, schema):
            asked = schema["properties"]["refused_subjects"]
            assert "refused_subjects" in schema["required"] and set(asked["required"]) == set(asked["properties"])
            assert "EFL" in asked["properties"]["english_as_a_foreign_language"]["description"]
            return raw

    paper = asyncio.run(main.read_paper(Provider(), text)).paper
    return fit_score.subject_not_taken(paper, entry_of("language-and-education").data)


ABSTRACT = ("This mixed-methods study examines how university students learning English as a foreign language (EFL) in Taiwan "
            "respond to teacher and automated written feedback on their argumentative essays, in a multilingual classroom.")


@pytest.mark.parametrize("text, answer, said", [
    (ABSTRACT, {}, True),  # the live reading of 2026-12-31, which left the subject out
    ("這篇研究台灣大學生以英語為外語寫作時，如何回應教師與自動回饋。", {"refused_subjects": {"english_as_a_foreign_language": True, "translation": False}}, True),
    ("Unlike work on EFL, this study follows heritage speakers at home.", {}, False),
    ("A study of heritage speakers at home.", {"refused_subjects": {"heritage_languages": True}}, False),  # not asked for
])
def test_a_subject_the_reading_left_out_is_found_in_the_text_or_on_the_list(text, answer, said):
    assert refused_for(text, **answer) == ("English as a foreign language" if said else None)


def test_every_refused_subject_is_a_question_the_providers_accept():
    names = main.refused_subjects()
    schema = main.paper_input.schema_with(names)
    asked = schema["properties"]["refused_subjects"]["properties"]
    assert len(asked) == len(names) and all(re.fullmatch(r"[a-z0-9_]{1,64}", key) for key in asked)
    assert set(main.providers.to_gemini_schema(schema)["properties"]["refused_subjects"]["properties"]) == set(asked)
    assert set(main.paper_input.REFUSED_HINTS) <= set(names)
    assert "refused_subjects" not in main.paper_input.schema_with([])["properties"]


def test_the_same_search_without_the_subject_keeps_the_venue():
    found = main.screen(Paper(topics=REFUSED["topics"], subjects=["academic writing"]))
    assert "Language and Education" in [js.name for js in found.candidates]
