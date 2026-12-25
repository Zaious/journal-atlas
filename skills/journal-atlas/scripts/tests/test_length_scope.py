"""What a word limit counts, and what is said when a paper is over it.

Until 2026-12-25 a limit of "8,000 words, excluding endnotes and references" was
compared with the author's whole word count, so a paper that fits was left out,
and the highest figure of the row was shown as the limit of every article.
"""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import fit_score  # noqa: E402


def venue(cell, negotiability=None):
    text = f"# X\n\n| **Word limit** | {cell} |\n"
    if negotiability:
        text += f"| **Word limit negotiability** | {negotiability} |\n"
    limit = fit_score._extract_word_limit(text)
    return {"word_limit": limit, "limit_leaves_out": fit_score.words_left_out(text, limit),
            "article_word_limit": fit_score.article_limit(text, limit),
            "longer_papers": fit_score.longer_papers(text)}


def judged(cell, words, negotiability=None, **paper):
    return fit_score.check_length(fit_score.Paper(word_count=words, **paper), venue(cell, negotiability))


@pytest.mark.parametrize("cell,left_out", [
    ("no more than 8,000 words, excluding abstract, endnotes and references", ("endnotes", "references")),
    ("At most 10,000 words, with title and tables; references and supplemental information are not counted", ("references",)),
    ("Articles 8,000 words. References are not counted (the book review limit does not say)", ("references",)),
    ("At most 12,000 words with footnotes, reference list not counted", ("reference list",)),
    ("Articles 8,000 words; brief reports 3,500 words (both excluding references, tables and figures)", ("references",)),
    # The limit counts them, or the exclusion is about something else.
    ("Articles at most 7,000 words with references and notes, abstract not counted", ()),
    ("Regular articles 10,000 words, references included; Opinion articles 5,000 words, references excluded", ()),
    ("8,000 words including references and notes, but excluding the abstract", ()),
    ("10,000 words. Whether references count is not stated", ()),
    ("10,000 words", ())])
def test_what_the_limit_leaves_out(cell, left_out):
    assert venue(cell)["limit_leaves_out"] == left_out


STHV = "no more than 8,000 words, excluding abstract, endnotes and references"


def test_a_limit_without_references_does_not_eliminate_on_the_whole_count():
    reason, note = judged(STHV, 9500)
    assert reason is None
    assert note == ("word limit 8,000 without endnotes and references; the paper has 9,500 words, so check that it "
                    "has at most 8,000 when endnotes and references are left out")
    assert judged(STHV, 8000) == (None, None)


def test_it_still_eliminates_when_the_text_alone_is_too_long():
    assert "word_limit too low" in judged(STHV, 9500, word_count_includes_references=False)[0]
    assert "word_limit too low" in judged(STHV, 16001)[0]  # the references would be longer than the text
    assert "word_limit too low" in judged("8,000 words, references included", 8001)[0]


def test_the_scope_is_shown_with_the_limit():
    assert fit_score.describe_length_limit(venue(STHV)) == "8,000 words, endnotes and references not counted"


MIXED = "Original Research articles 5,000 words; Review articles 8,000; Commentaries 3,000"


def test_the_figure_for_a_research_article_is_named():
    assert fit_score.describe_length_limit(venue(MIXED)) == "5,000 words for research articles, 8,000 at most"
    reason, note = judged(MIXED, 7500)
    assert reason is None and note.startswith("over the 5,000 words the entry gives for research articles")
    assert judged(MIXED, 4900) == (None, None)
    assert judged(MIXED, 8001)[0]


def test_one_figure_is_the_limit_of_every_article():
    assert venue("Articles 5,000 to 9,000 words; notes 3,000")["article_word_limit"] is None


@pytest.mark.parametrize("cell,negotiability", [
    ("Papers up to 12,000 words; longer and shorter papers both welcome", None),
    ("Papers up to 12,000 words", "Longer manuscripts can be considered on occasion")])
def test_a_venue_that_takes_longer_papers_is_kept_with_its_own_words(cell, negotiability):
    reason, note = judged(cell, 12001, negotiability)
    assert reason is None and "the entry says" in note and "onger" in note
    assert judged(cell, 20000, negotiability)[0]


@pytest.mark.parametrize("negotiability", [
    "None: longer papers are returned without review", "No exception procedure is described",
    "Only the Methods Forum: longer manuscripts are considered with justification"])
def test_a_firm_limit_stays_firm(negotiability):
    assert judged("Papers no longer than 12,000 words", 12001, negotiability)[0]


def test_a_figure_without_a_comma_counts():
    assert venue("Research articles 9,000 words; systematic reviews 15000")["word_limit"] == 15000
