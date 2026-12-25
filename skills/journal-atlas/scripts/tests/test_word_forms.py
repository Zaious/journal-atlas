"""Plurals, word forms and the keyword search behind an author's topic words.

On 2026-12-25 "child" matched 109 venues and "children" 8, "family" 73 and
"families" none, and "women" stood for two venues because one direct match
switched the keyword search off.
"""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import fit_score  # noqa: E402


@pytest.mark.parametrize("one,other", [
    ("child", "children"), ("woman", "women"), ("family", "families"), ("identity", "identities"),
    ("inequality", "inequalities"), ("theory", "theories"), ("analysis", "analyses"), ("crisis", "crises"),
    ("approach", "approaches"), ("process", "processes"), ("virus", "viruses"), ("movie", "movies"),
    ("behavior", "behaviour"), ("organization", "organisations"), ("aging", "ageing"),
    ("nursing", "nurses"), ("older adult", "Older Adults"), ("disease", "diseases"), ("university", "universities")])
def test_two_forms_of_a_word_are_one(one, other):
    assert fit_score._words(one) == fit_score._words(other)


@pytest.mark.parametrize("one,other", [
    ("news", "new"), ("learning", "learn"), ("meaning", "mean"), ("housing", "house"), ("species", "specy"),
    ("ai", "chain"), ("age", "aging"), ("policy", "police"), ("mission", "missing"), ("universe", "university")])
def test_words_that_only_look_alike_stay_apart(one, other):
    assert fit_score._words(one) != fit_score._words(other)


def venue(*topics):
    return {"topics": [(name, 50) for name in topics]}


WORDS = {"synonyms": {}, "topics": {
    "Nursing Roles and Practices": "nursing practice",
    "Ethics in medical practice": "nursing ethics; nurse autonomy; nurses' rights; consent",
    "Gender Politics": "women's suffrage; women in office; women's movement; quotas",
    "Sports": "women's sport; training; rest",
    "Adolescent Development": "adolescent anxiety; peers"}}


def test_one_accidental_match_does_not_switch_off_the_keywords():
    paper = fit_score.Paper(topics=["women"])
    journals = [venue("Women in Computing"), venue("Gender Politics"), venue("Sports")]
    report = fit_score.expand_topics(paper, journals * 12, WORDS)
    assert "Gender Politics" not in report["women"]["read_as"]  # twelve venues list the word itself
    paper = fit_score.Paper(topics=["women"])
    report = fit_score.expand_topics(paper, journals[:1] + journals[1:] * 12, WORDS)
    # One keyword that holds the word is not enough ("Sports").
    assert report["women"]["read_as"] == ["Gender Politics"] and not paper.loose_aliases


def test_a_topic_found_by_keyword_stays_below_the_word_itself():
    """Medical ethics has nursing among its keywords; a nursing journal comes first."""
    paper = fit_score.Paper(topics=["nurses"])
    nursing, ethics = venue("Nursing Roles and Practices"), venue("Ethics in medical practice")
    fit_score.expand_topics(paper, [nursing] * 5 + [ethics], WORDS)
    assert paper.loose_aliases == {"nurses": ["Ethics in medical practice"]}
    full = fit_score.score_topic_density(paper, nursing)
    assert fit_score.score_topic_density(paper, ethics) == pytest.approx(full * fit_score.LOOSE_MATCH)


def test_the_words_of_a_keyword_may_stand_in_another_order():
    paper = fit_score.Paper(topics=["anxiety in adolescents"])
    report = fit_score.expand_topics(paper, [venue("Adolescent Development"), venue("Sports")], WORDS)
    assert report["anxiety in adolescents"]["read_as"] == ["Adolescent Development"]


def test_plural_and_singular_find_the_same_venues_in_the_real_entries():
    """The two runs of one word give the same scores, and a nurse finds the nursing journals."""
    journals = {p.stem: fit_score.parse_journal_file(p) for p in fit_score.entry_files(fit_score.JOURNALS_ROOT)
                if p.parent.name in ("medical", "psychology", "education", "philosophy")}

    def scores(word):
        paper = fit_score.Paper(topics=[word])
        fit_score.expand_topics(paper, list(journals.values()))
        return {stem: fit_score.score_topic_density(paper, j) for stem, j in journals.items()}

    for one, other in (("child", "children"), ("family", "families"), ("nursing", "nurses"), ("therapy", "therapies")):
        found = scores(other)
        assert scores(one) == found and sum(bool(s) for s in found.values()) >= 5, other
    assert scores("children")["child-development"] > 90
    best = sorted(found := scores("nurses"), key=lambda stem: -(found[stem] or 0))[:2]
    assert set(best) == {"journal-of-advanced-nursing", "international-journal-of-nursing-studies"}
