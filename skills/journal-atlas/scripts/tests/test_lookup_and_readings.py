"""Small readings corrected on 2026-12-25: entry lookup by name, keywords in
related papers, a price for members only, and rules on AI text."""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import atlas_common  # noqa: E402
import fit_score  # noqa: E402
import related_papers  # noqa: E402
import similar_journals  # noqa: E402


@pytest.fixture
def journals(tmp_path):
    for stem, title in (("erasmus-journal-ejpe", "Erasmus Journal (EJPE)"),
                        ("the-journal-of-philosophy", "The Journal of Philosophy"),
                        ("journal-of-philosophy-of-education", "Journal of Philosophy of Education"),
                        ("ethics-an-international-journal", "Ethics: An International Journal"),
                        ("bioethics", "Bioethics"), ("ethics-and-education", "Ethics and Education"),
                        ("curriculum-quarterly", "Curriculum Quarterly (課程與教學季刊)")):
        (tmp_path / f"{stem}.md").write_text(f"# {title}\n", encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("query,stem", [
    ("Ethics", "ethics-an-international-journal"), ("課程與教學季刊", "curriculum-quarterly"),
    ("課程與教學", "curriculum-quarterly"), ("journal-of-philosophy", "the-journal-of-philosophy"),
    ("EJPE", "erasmus-journal-ejpe"), ("erasm", "erasmus-journal-ejpe")])
def test_an_entry_is_found_by_whole_words(journals, query, stem):
    assert atlas_common.find_entry(query, journals).stem == stem


@pytest.mark.parametrize("query", ["JPE", "心理學報", "  "])
def test_part_of_a_word_is_no_match(journals, query):
    with pytest.raises(atlas_common.LookupFailed):
        atlas_common.find_entry(query, journals)


def test_the_article_may_be_left_out_of_a_target(journals):
    profiles = [type("P", (), {"slug": p.stem, "name": p.stem})() for p in journals.glob("*.md")]
    assert similar_journals.find_target(profiles, "journal-of-philosophy").slug == "the-journal-of-philosophy"


@pytest.mark.parametrize("title,keyword,found", [
    ("Supply chain resilience", "AI", False), ("Herself and himself in Austen", "self", False),
    ("Human–computer interaction today", "human-computer interaction", True),
    ("AI in schools", "AI", True), ("Learning in families", "family", True)])
def test_a_keyword_is_whole_words_of_the_title(title, keyword, found):
    score, matched = related_papers.score_paper({"title": title}, [keyword], 2020)
    assert matched == ([keyword] if found else []) and bool(score) is found


def test_a_price_for_members_is_not_the_price():
    cell = ("Amount not readable: the page points to a finder. The same copy says members pay reduced APCs of "
            "GBP 1,340 (UK-based members) or USD 2,144 (elsewhere)")
    assert fit_score.parse_fee(cell) == (None, None)


def ai(gate="No", summary="Disclose it."):
    return (f"### AI Policy\n\n| **Explicit permission gate?** | {gate} |\n| **Leniency (1-5)** | 2 |\n"
            f"| **Summary** | {summary} |\n")


def test_text_allowed_only_with_the_editors_permission_is_a_gate():
    assert fit_score._detect_ai_permission_gate(ai(
        "Conditional — AI-generated text is not allowed unless fully disclosed and explicit editor permission is granted"))
    assert fit_score._detect_ai_permission_gate(ai("Conditional: disclosure is required")) is None


def test_polishing_and_not_generating_is_editing_only():
    assert fit_score._extract_ai_text_rule(ai(
        summary="May use generative AI only to polish language/grammar, not to generate paper content.")) == "editing_only"


def test_a_venue_that_bans_editing_does_not_also_ask_whether_it_allows_it():
    venue = {"ai_text_rule": "banned", "ai_editing_banned": True}
    paper = fit_score.Paper(ai_usage="editing")
    assert "not even for language editing" in fit_score.check_hard_constraints(paper, venue)
    assert fit_score.constraint_notes(paper, venue) == []
    assert "allows language editing" in fit_score.constraint_notes(paper, {"ai_text_rule": "banned"})[0]
