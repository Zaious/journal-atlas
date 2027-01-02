"""The topic part also counts how near the rest of what a venue publishes is to the
paper's topics: made-up venues, and two searches on the entries themselves."""
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import fit_score
from test_narrow_match import JOURNALS, WORDS, ranked


def venue(**counts):
    return {"topics": list(counts.items())}


# Economists publish on labour, tax and prices; anthropologists on ritual, kinship and, now and then, water.
LABOUR, GENERAL = venue(Labour=60, Prices=40), venue(Labour=10, Tax=50, Prices=40)
RITUAL = venue(Ritual=70, Kinship=20, Water=10)
CORPUS = [LABOUR] * 10 + [GENERAL] * 10 + [RITUAL] * 3 + [venue(Ritual=60, Kinship=40)] * 10 + [venue(Cells=100)] * 20


def paper_on(*topics, corpus=CORPUS):
    paper = fit_score.Paper(topics=list(topics))
    fit_score.expand_topics(paper, corpus, WORDS)
    return paper


def topic_part(paper, journal):
    return fit_score.compute_score(paper, journal, fit_score.DEFAULT_WEIGHTS)[1]["topic_density"]


def test_of_two_venues_with_the_same_match_the_one_nearer_to_the_subject_is_first():
    paper = paper_on("labour", "tax")
    near, far = venue(Labour=10, Prices=90), venue(Labour=10, Ritual=90)
    assert fit_score.score_topic_density(paper, near) == fit_score.score_topic_density(paper, far)
    assert topic_part(paper, near) > topic_part(paper, far)


def test_a_topic_that_goes_with_no_other_counts_half_and_gives_no_nearness():
    paper = paper_on("labour", "tax", "water")
    assert paper.near_topics["water"] == {} and paper.near_topics["labour"] and paper.near_topics["tax"]
    assert fit_score.score_nearness(paper, RITUAL) == 0 < fit_score.score_nearness(paper, LABOUR)
    match = fit_score.score_topic_density(paper, RITUAL)
    assert topic_part(paper, RITUAL) == pytest.approx((1 - fit_score.NEARNESS_PART) * fit_score.LONE_MATCH * match)


def test_topics_are_linked_through_a_third_one():
    """No venue lists "labour" with "rent", but both go with prices, so "water" is alone."""
    corpus = CORPUS + [venue(Rent=50, Prices=50)] * 5
    near = paper_on("labour", "rent", "water", corpus=corpus).near_topics
    assert near["labour"] and near["rent"] and near["water"] == {}


def test_it_counts_when_there_is_nothing_to_hold_it_against():
    """Two topics, or three of which none goes with another."""
    for topics in (("labour", "water"), ("labour", "water", "cells")):
        assert all(paper_on(*topics).near_topics.values()), topics


def test_a_venue_without_a_match_stays_without_one():
    paper = paper_on("labour")
    prices = venue(Prices=100)
    assert fit_score.score_nearness(paper, prices) > 0 and topic_part(paper, prices) == 0


def test_few_venues_cannot_tell_which_topics_go_together():
    paper = paper_on("labour", corpus=CORPUS[:fit_score.NEARNESS_VENUES - 1])
    assert paper.near_topics == {} and fit_score.score_nearness(paper, LABOUR) is None
    assert topic_part(paper, LABOUR) == fit_score.score_topic_density(paper, LABOUR)


def test_the_parts_of_a_table_add_up_to_one():
    for journal in (LABOUR, {"topics": [("a", 5), ("b", 5)], "topic_shares": [("a", 5, 20)]}, {"topic_names": ["a", "b"]}):
        assert sum(fit_score.topic_portions(journal).values()) == pytest.approx(1)
    assert fit_score.topic_portions({}) == fit_score.topic_portions({"topics": [("a", 0)]}) == {}


def test_a_water_tax_is_not_a_subject_of_anthropology():
    """Three journals of anthropology alone list water governance; they were 3rd, 6th and 8th."""
    _, venues = ranked(["Water resources management and optimization", "Environmental Impact and Sustainability",
                        "Water Governance and Infrastructure",
                        "Environmental law and policy", "Agricultural Innovations and Practices"], "experiment", apc_budget=None)
    names = [js.name for js in venues]
    economics = ["american-journal-of-agricultural-economics", "european-review-of-agricultural-economics", "ecological-economics", "journal-of-development-economics",
                 "journal-of-environmental-economics-and-management"]
    assert set(names[:5]) == set(economics)
    assert min(map(names.index, ("ethnos", "critique-of-anthropology", "oceania"))) >= 8


def test_every_entry_has_a_nearness_between_0_and_100():
    paper = fit_score.Paper(topics=["women", "trust", "Labor market dynamics and wage inequality"])
    fit_score.expand_topics(paper, [j for _, j in JOURNALS])
    found = [fit_score.score_nearness(paper, j) for _, j in JOURNALS]
    assert 0 <= min(found) < max(found) <= 100
