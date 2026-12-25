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


def venue(*topics):
    return {"topics": [(topic, 100) for topic in topics]}


def narrow(topics, *wanted):
    """narrow_match() where "Broad" is listed by 100 of 200 venues and the others by one or two."""
    corpus = [venue("Broad")] * 100 + [venue("Rare", "Scarce")] + [venue("Other")] * 99
    paper = fit_score.Paper(topics=topics)
    fit_score.expand_topics(paper, corpus, WORDS)
    return [fit_score.narrow_match(paper, venue(*names)) for names in wanted]


def test_one_of_three_comes_later_and_a_broad_one_last():
    three = ["broad", "rare", "scarce"]
    assert narrow(three, ["Broad", "Rare"], ["Rare"], ["Broad"], ["Else"]) == [0, 1, 2, 0]
    # Two topics: each is half of the subject.
    assert narrow(["broad", "rare"], ["Broad"], ["Rare"]) == [0, 0]
    # A topic that no venue lists says nothing about a venue.
    assert narrow(["broad", "rare", "unheard of"], ["Broad"], ["Rare"]) == [0, 0]


def test_it_ranks_below_a_lower_score_and_changes_no_score():
    paper = fit_score.Paper(topics=["a", "b", "c"])
    js = [fit_score.JournalScore(path=Path(str(n)), name=str(n), score=score, narrow_match=n, dimension_scores={"topic_density": 30.0})
          for n, score in ((2, 90), (1, 60), (0, 40))]
    assert [x.name for x in sorted(js, key=lambda x: fit_score.ranking_key(paper, x))] == ["0", "1", "2"]


def ranked(topics, **paper):
    paper = fit_score.Paper(topics=topics, methodology="qualitative", apc_budget=0, **paper)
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
    first = [js.name for js in venues[:5]]
    assert first[0] == "medical-anthropology"
    assert {"journal-of-family-psychology", "journal-of-child-and-family-studies"} <= set(first)
    assert not {"games-and-culture", "eludamos", "new-media-and-society", "american-political-science-review",
                "administrative-science-quarterly", "organization-science"} & {js.name for js in venues[:8]}


@pytest.mark.parametrize("topics", [["human-computer interaction", "generative AI"], ["teacher education"]])
def test_a_paper_in_chinese_gets_the_subject_first_then_the_language(topics):
    paper, venues = ranked(topics, manuscript_languages=["Chinese"])
    groups = [(fit_score.topic_basis(paper, js) != fit_score.TOPIC_MATCH, fit_score.language_unconfirmed(paper, js))
              for js in venues]
    assert groups == sorted(groups) and groups[0][0] is False
    if topics == ["teacher education"]:  # Taiwanese journals of education stay first
        assert groups[0] == groups[1] == (False, False) and "education" in venues[0].path.parts
