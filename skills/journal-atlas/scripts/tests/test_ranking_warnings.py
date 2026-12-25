"""What fit_score.py says before the first place: subject not covered, language
not confirmed, venue dormant, no topic, a method nobody rates by that name."""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import fit_score  # noqa: E402


def scored(name, density, score=50.0, languages=("English",), status=None):
    return fit_score.JournalScore(path=Path(name), name=name, score=score, publication_status=status,
                                  submission_languages=list(languages) if languages else None,
                                  dimension_scores={"topic_density": density})


def order(paper, *venues):
    return [js.name for js in sorted(venues, key=lambda js: fit_score.ranking_key(paper, js))]


CHINESE = fit_score.Paper(topics=["education"], manuscript_languages=["Chinese"])


def test_a_venue_known_to_take_chinese_comes_before_one_nobody_checked():
    unchecked = scored("unchecked", 90, 80, None)
    known = scored("known", 60, 55, ("Chinese", "English"))
    assert order(CHINESE, unchecked, known) == ["known", "unchecked"]
    # Also before one on the subject: that is no use in a language it refuses.
    assert order(CHINESE, unchecked, scored("off topic", 0, 20, ("Chinese",))) == ["off topic", "unchecked"]


@pytest.mark.parametrize("languages", [["English"], ["Chinese", "English"]])
def test_for_an_english_paper_nothing_moves(languages):
    paper = fit_score.Paper(topics=["education"], manuscript_languages=languages)
    unchecked, known = scored("unchecked", 90, 80, None), scored("known", 60, 55)
    assert order(paper, unchecked, known) == ["unchecked", "known"]
    assert fit_score.ranking_warnings(paper, [unchecked, known]) == []


def test_unchecked_languages_are_counted_in_a_warning():
    (line,) = fit_score.ranking_warnings(CHINESE, [scored("known", 60, 55, ("Chinese",)), scored("u", 90, 80, None)])
    assert line.startswith("WARNING: nobody has checked whether 1 of the 2 venues take manuscripts in Chinese")
    assert line.endswith("1 of them match the subject, the best being u.")


def test_only_venues_known_to_take_the_language_count_as_coverage():
    first, second = fit_score.ranking_warnings(CHINESE, [scored("x", 0, 50, ("Chinese",)), scored("u", 90, 80, None)])
    assert "known to take the paper's language matches the subject" in first and "nobody has checked" in second


def test_a_dormant_venue_is_not_first():
    paper = fit_score.Paper(topics=["software"])
    dormant = scored("dormant", 75, 60, status=fit_score.DORMANT)
    assert order(paper, dormant, scored("active", 60, 40), scored("off topic", 0, 90)) == ["active", "dormant", "off topic"]
    # Its match is no coverage either.
    (line,) = fit_score.ranking_warnings(paper, [dormant])
    assert "do not cover the subject well" in line


def test_a_weak_best_match_is_called_that():
    paper = fit_score.Paper(topics=["code review", "software"])
    (line,) = fit_score.ranking_warnings(paper, [scored("a", 31), scored("b", 0)])
    assert "do not cover the subject well" in line and "(best: 31)" in line
    assert fit_score.ranking_warnings(paper, [scored("a", 72)]) == []


def test_every_match_ruled_out_is_said():
    (line,) = fit_score.ranking_warnings(fit_score.Paper(topics=["x"]), [scored("b", 0)])
    assert "no venue that passed the limits matches the subject" in line


def test_no_topic_is_said():
    (line,) = fit_score.ranking_warnings(fit_score.Paper(), [scored("a", None)])
    assert "no topic was given" in line


WORDS = {"synonyms": {}, "topics": {}}


def test_a_joining_word_is_no_topic():
    paper = fit_score.Paper(topics=["and", "ethics"])
    journals = [{"topics": [("Ethics and Law", 50)]}, {"topics": [("Arts and Crafts", 50)]}]
    report = fit_score.expand_topics(paper, journals, WORDS)
    assert paper.topics == ["ethics"] and report["and"]["ignored"]
    assert fit_score.score_topic_density(paper, journals[1]) == 0
    assert "names no subject: 'and'" in fit_score.topic_messages(report)[0]


def test_the_number_of_venues_and_a_too_general_word_are_shown():
    journals = [{"topics": [("Media Studies", 5)]}] * 80 + [{"topics": [("Bees", 5)]}] * 40
    report = fit_score.expand_topics(fit_score.Paper(topics=["studies", "bees"]), journals, WORDS)
    lines = fit_score.topic_counts(report, len(journals))
    assert lines[0] == 'Venues found by topic, of 120: "studies" 80; "bees" 40'
    assert lines[1].startswith("WARNING: too general to tell venues apart: studies.")


def test_a_chinese_topic_word_gets_the_advice_to_use_english():
    report = fit_score.expand_topics(fit_score.Paper(topics=["數位學習"]), [{"topics": [("E-learning", 5)]}], WORDS)
    assert any("give the topics in English" in line for line in fit_score.topic_messages(report))


RATINGS = {"Qualitative interviews": 4, "Case study": 3, "Phenomenological": 5, "Formal modelling": 2,
           "Quantitative experimental": 1}


@pytest.mark.parametrize("method,level", [
    ("case studies", 3), ("phenomenology", 5), ("formal modeling", 2), ("RCT", 1), ("clinical trial", 1),
    ("interviews", 4), ("tarot", None)])
def test_other_names_of_a_method(method, level):
    assert fit_score.methodology_level(RATINGS, method) == level


def test_a_method_nobody_rates_is_said():
    journals = [{"methodology_scores": RATINGS}]
    assert "tarot" in fit_score.method_warning(fit_score.Paper(methodology="tarot"), journals)[0]
    assert fit_score.method_warning(fit_score.Paper(methodology="case studies"), journals) == []
    assert fit_score.method_warning(fit_score.Paper(), journals) == []


def test_a_quoted_search_pattern_does_not_say_whom_a_venue_suits():
    text = "- Teacher learning: frequent in the counts (`well-being|burnout|emotion` 19.71%)"
    assert not fit_score._mentions_any(text, ["burnout"])
    assert fit_score._mentions_any(text, ["teacher learning"])
