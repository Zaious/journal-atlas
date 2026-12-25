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


def warned(paper, *venues, strengths=None):
    """ranking_warnings() with each venue's topic_density as its strength on every
    topic, or the strengths given by name."""
    table = {js.path: (strengths or {}).get(js.name) or {t: js.dimension_scores["topic_density"] or 0.0 for t in paper.topics}
             for js in venues}
    return fit_score.ranking_warnings(paper, list(venues), table)


def ruled_out(js, reason="APC $3,000 exceeds budget $0"):
    js.eliminated, js.elimination_reason = True, reason
    return js


CHINESE = fit_score.Paper(topics=["education"], manuscript_languages=["Chinese"])


def test_a_venue_known_to_take_chinese_comes_before_one_nobody_checked():
    unchecked = scored("unchecked", 90, 80, None)
    known = scored("known", 60, 55, ("Chinese", "English"))
    assert order(CHINESE, unchecked, known) == ["known", "unchecked"]
    # Subject first: known and matching, unchecked and matching, then the rest.
    others = [scored("off topic", 0, 90, ("Chinese",)), scored("no topics", None, 95, ("Chinese",))]
    assert order(CHINESE, *others, unchecked, known) == ["known", "unchecked", "no topics", "off topic"]


@pytest.mark.parametrize("languages", [["English"], ["Chinese", "English"]])
def test_for_an_english_paper_nothing_moves(languages):
    paper = fit_score.Paper(topics=["education"], manuscript_languages=languages)
    unchecked, known = scored("unchecked", 90, 80, None), scored("known", 60, 55)
    assert order(paper, unchecked, known) == ["unchecked", "known"]
    assert warned(paper, unchecked, known, *(scored(f"v{i}", 90) for i in range(3))) == []


def test_unchecked_languages_are_counted_in_a_warning():
    known = [scored(f"known{i}", 60, 55, ("Chinese",)) for i in range(3)]
    (line,) = warned(CHINESE, *known, scored("u", 90, 80, None))
    assert line.startswith("WARNING: nobody has checked whether 1 of the 4 venues take manuscripts in Chinese")
    assert line.endswith("1 of them match the subject, the best being u.")


def test_it_is_said_when_no_venue_on_the_subject_is_known_to_take_the_language():
    unchecked = [scored(f"u{i}", 90, 80, None) for i in range(3)]
    (line,) = warned(CHINESE, scored("off topic", 0, 50, ("Chinese",)), *unchecked)
    assert line.endswith("No venue on the subject is known to take the paper's language.")
    (line,) = warned(CHINESE, scored("known", 60, 50, ("Chinese",)), *unchecked)
    assert "is known to take" not in line


def test_a_dormant_venue_is_not_first_and_covers_nothing():
    paper = fit_score.Paper(topics=["software"])
    dormant = [scored(f"dormant{i}", 75, 60, status=fit_score.DORMANT) for i in range(3)]
    active = scored("active", 60, 40)
    assert order(paper, dormant[0], active, scored("off topic", 0, 90)) == ["active", "dormant0", "off topic"]
    (line,) = warned(paper, *dormant, active)
    assert "do not cover the subject well" in line and '"software" (1)' in line


def test_a_subject_with_strong_venues_is_covered_whatever_the_mean():
    """Three topics that no venue holds together: until later on 2026-12-25 the
    best mean of 33 was called a subject not covered."""
    paper = fit_score.Paper(topics=["mind", "trust", "age"])
    venues = {f"{t}{i}": {s: 99.0 if s == t else 0.0 for s in paper.topics} for t in paper.topics for i in range(3)}
    lines = warned(paper, *(scored(name, 33) for name in venues), strengths=venues)
    assert lines == []


def test_a_thin_topic_beside_covered_ones_is_a_note():
    paper = fit_score.Paper(topics=["women", "midwifery"])
    venues = {f"v{i}": {"women": 90.0, "midwifery": 60.0 if i == 0 else 0.0} for i in range(4)}
    (line,) = warned(paper, *(scored(name, 45) for name in venues), strengths=venues)
    assert line.startswith('Note: few venues here publish much on "midwifery" (1)')


def test_limits_that_removed_the_subject_are_told_from_a_subject_not_covered():
    paper = fit_score.Paper(topics=["finance"])
    gone = [ruled_out(scored(f"g{i}", 90)) for i in range(4)] + [ruled_out(scored("w", 90), "word_limit too low (1 < paper 2)")]
    (line,) = warned(paper, *gone, scored("left", 70))
    assert line.startswith("WARNING: the entries cover the subject, but the paper's limits ruled out 5 of the 6 venues")
    assert "(over the budget: 4; word_limit too low: 1)" in line and "do not cover" not in line
    # Enough are left: only a note.
    (line,) = warned(paper, *gone, *(scored(f"left{i}", 70) for i in range(3)))
    assert line.startswith("Note: the paper's limits ruled out 5 of the 8 venues")
    assert warned(paper, *gone[:2], *(scored(f"left{i}", 70) for i in range(3))) == []


def test_a_first_place_on_one_of_three_topics_is_said():
    paper = fit_score.Paper(topics=["a", "b", "c"])
    venues = {"narrow": {"a": 99.0, "b": 0.0, "c": 0.0}, "broad": {"a": 60.0, "b": 60.0, "c": 0.0},
              **{f"v{i}": {"a": 60.0, "b": 60.0, "c": 60.0} for i in range(3)}}
    scores = {"narrow": 90, "broad": 60}
    lines = warned(paper, *(scored(n, 40, scores.get(n, 30)) for n in venues), strengths=venues)
    assert lines == ["Note: the first place matches 1 of the 3 topics. Venues that match more of them: broad; v0; v1."]


def test_no_topic_is_said():
    (line,) = warned(fit_score.Paper(), scored("a", None))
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
