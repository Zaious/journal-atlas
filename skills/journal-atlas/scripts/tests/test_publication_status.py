"""Venues that no longer publish must never be offered as a target."""
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import fit_score  # noqa: E402

JOURNALS = SCRIPTS.parent / "references" / "journals"
BANNERS = [p for p in sorted(JOURNALS.rglob("*.md"))
           if "Publication status:" in p.read_text(encoding="utf-8")]


def by_status(status):
    return [p for p in BANNERS if fit_score.publication_status(p.read_text(encoding="utf-8"))[0] == status]


def test_every_banner_is_read():
    assert BANNERS
    assert len(by_status(fit_score.CEASED)) + len(by_status(fit_score.DORMANT)) == len(BANNERS)
    assert by_status(fit_score.CEASED) and by_status(fit_score.DORMANT)


@pytest.mark.parametrize("path", by_status(fit_score.CEASED), ids=lambda p: p.stem)
def test_a_ceased_venue_is_eliminated_and_says_what_became_of_it(path):
    reason = fit_score.check_hard_constraints(fit_score.Paper(), fit_score.parse_journal_file(path))
    assert reason.startswith("no longer published: ")
    assert "OpenAlex indexing" not in reason and "*" not in reason


@pytest.mark.parametrize("path", by_status(fit_score.DORMANT), ids=lambda p: p.stem)
def test_a_dormant_venue_stays_with_a_warning(path):
    journal = fit_score.parse_journal_file(path)
    assert fit_score.check_hard_constraints(fit_score.Paper(), journal) is None
    js = fit_score.JournalScore(path=path, name=journal["name"])
    js.set_publication_status(journal)
    assert fit_score.DORMANT_NOTE in js.warnings


def test_no_banner_means_no_status():
    assert fit_score.publication_status("# X\n\n> **Last verified**: 2026-01-01\n") == (None, None)


def test_an_unknown_wording_is_treated_as_a_warning():
    assert fit_score.publication_status("> **Publication status:** On hold.")[0] == fit_score.DORMANT
