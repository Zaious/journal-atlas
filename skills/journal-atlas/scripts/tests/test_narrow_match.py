"""A venue that matches one of three topics comes after those that match more,
on made-up venues and on the entries themselves."""
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import fit_score

JOURNALS = [(p, fit_score.parse_journal_file(p)) for p in fit_score.entry_files(SCRIPTS.parent / "references" / "journals")]
WORDS = {"synonyms": {}, "topics": {}}


def venue(*topics, **weak):
    """A tenth of 1,000 articles or more on each topic, and the given number on the weak ones."""
    rows = [(topic, 100) for topic in topics] + list(weak.items())
    return {"topics": rows + [("Filler", 1000 - sum(n for _, n in rows))]}


def narrow(topics, *wanted):
    """narrow_match() where "Broad" is listed by 100 of 200 venues and the others by one or two."""
    corpus = [venue("Broad")] * 100 + [venue("Rare", "Scarce")] + [venue("Other")] * 99
    paper = fit_score.Paper(topics=topics)
    fit_score.expand_topics(paper, corpus, WORDS)
    return [fit_score.narrow_match(paper, venue(*names)) for names in wanted]


def test_one_of_three_comes_later_and_a_broad_one_last():
    three = ["broad", "rare", "scarce"]
    assert narrow(three, ["Broad", "Rare"], ["Rare"], ["Broad"], ["Else"]) == [0, 1, 2, 0]

def corpus_of(**listed_by):
    return [venue(name) for name, n in listed_by.items() for _ in range(n)]


@pytest.mark.parametrize("listed_by,minor", [
    ({"Robots": 8, "Trust": 2, "Other": 90}, ["trust"]),       # thinly covered beside a covered one
    ({"Robots": 5, "Trust": 30, "Other": 65}, ["trust"]),       # broad beside a narrower one
    ({"Robots": 5, "Trust": 6, "Other": 89}, []),               # alike
    ({"Robots": 2, "Trust": 1, "Other": 97}, []),               # both thin
    ({"Robots": 30, "Trust": 40, "Other": 30}, [])])            # both broad
def test_of_two_topics_only_a_broad_or_thin_one_does_not_carry_a_venue(listed_by, minor):
    paper = fit_score.Paper(topics=["robots", "trust", "unheard of"])  # the third one counts for nothing
    fit_score.expand_topics(paper, corpus_of(**listed_by), WORDS)
    assert (paper.distinct_topics, paper.minor_topics) == (["robots", "trust"], minor)
    ranks = [fit_score.narrow_match(paper, venue(*names)) for names in (["Robots", "Trust"], ["Robots"], ["Trust"])]
    assert ranks == [0, 0, 1 if minor else 0]


def test_of_four_topics_a_little_commoner_one_is_not_broad():
    """Labour Economics came last for a paper on the minimum wage: its one topic
    had 17% of the rarity of four, where an even share is 25%."""
    paper = fit_score.Paper(topics=["Labor", "Gender", "Poverty", "Theory"])
    fit_score.expand_topics(paper, corpus_of(Labor=44, Gender=4, Poverty=12, Theory=1, Other=976), WORDS)
    assert paper.minor_topics == [] and fit_score.narrow_match(paper, venue("Labor")) == 1
    paper = fit_score.Paper(topics=["Women", "Labor", "Gender", "Theory"])
    fit_score.expand_topics(paper, corpus_of(Women=300, Labor=44, Gender=4, Theory=1, Other=688), WORDS)
    assert paper.minor_topics == ["Women"] and fit_score.narrow_match(paper, venue("Women")) == 2


def test_one_topic_changes_nothing():
    paper = fit_score.Paper(topics=["trust"])
    fit_score.expand_topics(paper, corpus_of(Trust=1, Other=99), WORDS)
    assert paper.minor_topics == [] and fit_score.narrow_match(paper, venue("Trust")) == 0


def test_two_weak_matches_are_no_more_than_a_strong_one():
    paper = fit_score.Paper(topics=["a1", "b1", "c1"])
    fit_score.expand_topics(paper, corpus_of(a1=5, b1=5, c1=5, Other=85), WORDS)
    strong, weak, both = venue("a1"), venue(a1=40, b1=45), venue(a1=60, b1=60)
    assert [fit_score.narrow_match(paper, v) for v in (strong, weak, both)] == [1, 1, 0]


def test_topics_that_read_the_same_count_once():
    words = {"synonyms": {}, "topics": {"Technology Use by Older Adults": "smart home;ageing in place"}}
    name = "Technology Use by Older Adults"
    paper = fit_score.Paper(topics=["older adults", "smart home", "robots", "trust"])
    fit_score.expand_topics(paper, [venue(name)] * 4 + [venue("Robots")] * 4 + [venue("Trust")] * 4 + [venue("X")] * 40, words)
    assert paper.distinct_topics == ["older adults", "robots", "trust"]
    assert fit_score.narrow_match(paper, venue(name)) == 1


def test_it_ranks_below_a_lower_score_and_changes_no_score():
    paper = fit_score.Paper(topics=["a", "b", "c"])
    js = [fit_score.JournalScore(path=Path(str(n)), name=str(n), score=score, narrow_match=n, dimension_scores={"topic_density": 30.0})
          for n, score in ((2, 90), (1, 60), (0, 40))]
    assert [x.name for x in sorted(js, key=lambda x: fit_score.ranking_key(paper, x))] == ["0", "1", "2"]


def ranked(topics, methodology="qualitative", **paper):
    paper = fit_score.Paper(topics=topics, methodology=methodology, **{"apc_budget": 0, **paper})
    fit_score.expand_topics(paper, [j for _, j in JOURNALS])
    out = []
    for path, journal in JOURNALS:
        if fit_score.check_hard_constraints(paper, journal):
            continue
        js = fit_score.JournalScore(path=path, name=path.stem)
        js.set_publication_status(journal)
        js.set_language(paper, journal)
        js.set_length(paper, journal)
        js.score, js.dimension_scores = fit_score.compute_score(paper, journal, fit_score.DEFAULT_WEIGHTS)
        out.append(js)
    return paper, sorted(out, key=lambda js: fit_score.ranking_key(paper, js))


def test_women_alone_does_not_lead_for_maternal_health():
    _, venues = ranked(["women", "maternal health", "midwifery"], word_count=6000)
    first = [js.name for js in venues[:6]]
    assert first[0] == "medical-anthropology"
    assert {"journal-of-family-psychology", "journal-of-child-and-family-studies"} <= set(first)
    assert not {"games-and-culture", "eludamos", "new-media-and-society", "american-political-science-review",
                "administrative-science-quarterly", "organization-science"} & {js.name for js in venues[:8]}


def test_the_example_of_the_readme_starts_with_human_computer_interaction():
    _, venues = ranked(["older adults", "voice assistants", "smart home", "technology adoption"], "mixed-methods",
                       word_count=8000)
    names = [js.name for js in venues]
    assert set(names[:3]) == {"international-journal-of-mobile-human-computer-interaction-ijmhci",
                              "international-journal-of-human-computer-interaction",
                              "universal-access-in-the-information-society"}
    assert names.index("technology-in-society") < names.index(
        "international-journal-of-educational-technology-in-higher-education")


def test_trust_alone_does_not_lead_for_human_robot_interaction():
    _, venues = ranked(["human-robot interaction", "trust"], None)
    assert "social-networks" not in [js.name for js in venues[:10]]


@pytest.mark.parametrize("topics", [["human-computer interaction", "generative AI"], ["teacher education"]])
def test_a_paper_in_chinese_gets_the_subject_first_then_the_language(topics):
    paper, venues = ranked(topics, manuscript_languages=["Chinese"])
    groups = [(fit_score.topic_basis(paper, js) != fit_score.TOPIC_MATCH, fit_score.language_unconfirmed(paper, js))
              for js in venues]
    assert groups == sorted(groups) and groups[0][0] is False
    if topics == ["teacher education"]:  # Taiwanese journals of education stay first
        assert groups[0] == groups[1] == (False, False) and "education" in venues[0].path.parts
