"""A list of venues is not filled up with venues that match none of the topics."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import fit_score  # noqa: E402

PAPER = fit_score.Paper(topics=["x"])


def venue(name: str, density: float | None) -> fit_score.JournalScore:
    return fit_score.JournalScore(path=Path(name), name=name, dimension_scores={"topic_density": density})


def test_only_the_venues_that_match_are_listed():
    ranked = [venue("a", 80.0), venue("b", 20.0), venue("unknown", None), venue("other", 0.0)]
    assert [js.name for js in fit_score.listed(PAPER, ranked, 10)] == ["a", "b"]
    assert [js.name for js in fit_score.listed(PAPER, ranked, 1)] == ["a"]


def test_a_list_without_any_match_or_any_topic_is_as_before():
    ranked = [venue("unknown", None), venue("other", 0.0)]
    assert fit_score.listed(PAPER, ranked, 10) == ranked
    ranked.append(venue("a", 80.0))
    assert fit_score.listed(fit_score.Paper(), ranked, 10) == ranked


def test_every_entry_has_a_topic_to_be_found_by():
    paper = fit_score.Paper(topics=["x"])
    without = [p.stem for p in fit_score.entry_files(fit_score.JOURNALS_ROOT)
               if fit_score.score_topic_density(paper, fit_score.parse_journal_file(p)) is None]
    assert without == [], "a venue without a topic table is never listed: name the subjects of its stated scope"


def test_the_command_says_that_the_list_is_short():
    out = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "fit_score.py"), "--fields", "management", "--top-n", "60",
                          "--topics", "Corporate Taxation and Avoidance"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "the list is shorter than asked" in out and "Topic match: none" not in out and "Topic match: unknown" not in out
