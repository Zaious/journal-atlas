"""A venue that says it does not take the paper's subject comes after the others on it."""
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import fit_score
import validate_structure

SOURCE = "([source](https://example.org/aims), read 2026-12-31)"
LINE = f"- **Subjects not taken:** English as a foreign language (also EFL); translation {SOURCE}"
LISTED = [(p, fit_score.parse_journal_file(p)) for p in fit_score.entry_files(fit_score.JOURNALS_ROOT)
          if "**Subjects not taken:**" in p.read_text(encoding="utf-8")]


def section(*lines, heading="Hard Blockers"):
    return f"### {heading}\n\n" + "\n".join(lines) + "\n\n### Soft Tax\n"


def refused(topics=(), subjects=(), line=LINE):
    journal = {"subjects_not_taken": fit_score.read_subjects_not_taken(section(line))}
    return fit_score.subject_not_taken(fit_score.Paper(topics=list(topics), subjects=list(subjects)), journal)


def test_the_line_is_read_with_its_other_names():
    assert fit_score.read_subjects_not_taken(section("- Book reviews", LINE)) == {
        "English as a foreign language": ["English as a foreign language", "EFL"], "translation": ["translation"]}
    assert fit_score.read_subjects_not_taken(section("- Papers on translation are out of scope")) == {}
    assert fit_score.read_subjects_not_taken(section(LINE, heading="Best Suited For")) == {}


@pytest.mark.parametrize("name, subject", [
    ("EFL writing", "English as a foreign language"),
    ("feedback in English as a foreign language", "English as a foreign language"),
    ("literary translation", "translation"),
    ("Translation Studies and Practices", "translation"),
    ("foreign language", None),                       # wider than what is refused
    ("English as an additional language", None),
    ("EFL/ESL Teaching and Learning", None),          # one of the two is taken
    ("translational medicine", None),                 # whole words only
])
def test_the_refused_words_must_stand_in_the_papers(name, subject):
    assert refused([name]) == subject


def test_a_joined_name_counts_when_both_parts_are_refused():
    both = f"- **Subjects not taken:** EFL; ESL {SOURCE}"
    assert refused(["EFL/ESL Teaching and Learning"], line=both) == "EFL"


def test_the_papers_own_words_go_before_the_topic_names_chosen_for_it():
    assert refused(["EFL writing"], ["academic writing"]) is None
    assert refused(["academic writing"], ["EFL writing"]) == "English as a foreign language"


@pytest.mark.parametrize("text, found", [
    ("Students learning English as a foreign language (EFL) wrote essays.", ["EFL", "English as a foreign language"]),
    ("Unlike work on EFL, we study heritage speakers.", []),              # once is in passing
    ("Translation of novels. Two translations are compared.", ["translation"]),
    ("Translational research needs translational models.", []),
    ("The translation database and translation data were searched.", []),  # a source
    ("", []),
])
def test_a_text_names_a_refused_subject_when_it_says_it_twice(text, found):
    assert fit_score.subjects_in_text(text, [{"subjects_not_taken": fit_score.read_subjects_not_taken(section(LINE))}, {}]) == found


def test_a_name_that_one_journal_uses_does_not_count_for_another():
    wide = {"subjects_not_taken": {"language teaching": ["language teaching", "EFL"]}}
    plain = {"subjects_not_taken": {"language teaching": ["language teaching"]}}
    found = fit_score.subjects_in_text("EFL corpora: how EFL learners use hedges.", [wide, plain])
    paper = fit_score.Paper(topics=["x"], subjects=found)
    assert fit_score.subject_not_taken(paper, wide) == "language teaching" and fit_score.subject_not_taken(paper, plain) is None


def placed(name, score, density=60.0, **more):
    return fit_score.JournalScore(path=Path(name), name=name, score=score, submission_languages=["English"],
                                  dimension_scores={"topic_density": density}, **more)


def test_it_comes_after_the_others_on_the_subject_and_before_the_rest():
    paper = fit_score.Paper(topics=["x"])
    venues = [placed("refuses", 90.0, not_taken="x"), placed("weak", 12.0), placed("costly", 50.0, needs_waiver=True),
              placed("elsewhere", 49.0, density=0.0)]
    ranked = sorted(venues, key=lambda js: fit_score.ranking_key(paper, js))
    assert [js.name for js in ranked] == ["weak", "costly", "refuses", "elsewhere"]
    assert [js.name for js in fit_score.moved_down(paper, ranked, 1)] == ["refuses"]
    assert ranked[2].score == 90.0  # its score is not changed


def test_a_venue_that_would_not_have_been_shown_is_not_named():
    paper = fit_score.Paper(topics=["x"])
    assert fit_score.moved_down(paper, [placed("first", 90.0), placed("refuses", 20.0, not_taken="x")], 1) == []


@pytest.mark.parametrize("text", [
    section(LINE.replace(SOURCE, "")),                                  # no source
    section(LINE.replace(", read 2026-12-31", "")),                     # no date
    section(LINE, LINE),
    section(LINE.replace("(also EFL)", "(EFL)")),
    section(LINE, heading="Not Recommended For"),
])
def test_the_validator_stops_a_line_that_cannot_move_a_venue(text):
    assert validate_structure.check_subjects_not_taken(text)


def test_the_validator_accepts_the_line_and_an_entry_without_one():
    assert validate_structure.check_subjects_not_taken(section(LINE)) == []
    assert validate_structure.check_subjects_not_taken(section("- Book reviews")) == []


def test_every_line_in_the_entries_is_read_and_refuses_its_own_names():
    assert LISTED
    for path, journal in LISTED:
        assert journal["subjects_not_taken"], path.stem
        for subject, names in journal["subjects_not_taken"].items():
            for name in names:
                assert fit_score.subject_not_taken(fit_score.Paper(topics=[name]), journal), (path.stem, name)


def test_the_command_says_what_it_moved_down():
    out = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "fit_score.py"), "--fields", "linguistics", "--top-n", "15",
                          "--topics", "EFL/ESL Teaching and Learning,Multilingual Education and Policy",
                          "--subjects", "EFL writing"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    note = next(line for line in out.splitlines() if line.startswith("Note: moved down"))
    assert "Language and Education (English as a foreign language)" in note
    assert ". Language and Education  (" not in out
