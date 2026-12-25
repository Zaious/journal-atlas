"""Venues that no longer publish must never be offered as a target."""
import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import fit_score  # noqa: E402

JOURNALS = SCRIPTS.parent / "references" / "journals"
BANNERS = [p for p in sorted(JOURNALS.rglob("*.md"))
           if "Publication status:" in p.read_text(encoding="utf-8")]


def by_status(status):
    # A day before every pause in the entries ends: a pause that is over has no status.
    return [p for p in BANNERS if fit_score.publication_status(p.read_text(encoding="utf-8"), date(2026, 1, 1))[0] == status]


def test_every_banner_is_read():
    assert BANNERS
    assert sum(len(by_status(s)) for s in (fit_score.CEASED, fit_score.CLOSED, fit_score.PAUSED, fit_score.DORMANT)) == len(BANNERS)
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
    assert (journal["publication_status_note"] or fit_score.DORMANT_NOTE) in js.warnings


@pytest.mark.parametrize("opening", ["Ceased publication", "Appears to have ceased publication"])
def test_a_closure_the_venue_states_counts_like_one_that_was_inferred(opening):
    banner = (f"> **Publication status:** {opening} — ended with the May 2026 issue. It **should not be recommended "
              "as a live submission target**. Last issue May 2026; no successor is named.")
    assert fit_score.publication_status(banner) == (fit_score.CEASED, "Last issue May 2026; no successor is named.")


def test_a_venue_closed_to_submissions_is_eliminated_with_the_reason():
    banner = "> **Publication status:** Not open to submissions — invited papers only ([source](https://x.org), read 2026-12-22)."
    status, note = fit_score.publication_status(banner)
    assert (status, note) == (fit_score.CLOSED, "invited papers only (source, read 2026-12-22).")
    reason = fit_score.check_hard_constraints(
        fit_score.Paper(), {"publication_status": status, "publication_status_note": note})
    assert reason.startswith("not open to submissions: invited papers only")


def test_a_paused_venue_stays_with_the_date_and_reopens_by_itself():
    banner = "> **Publication status:** Paused — closed to submissions until 2027-05-15 ([source](https://x.org), read 2026-12-22)."
    status, note = fit_score.publication_status(banner, date(2027, 5, 14))
    assert (status, note) == (fit_score.PAUSED, "closed to new submissions until 2027-05-15")
    journal = {"publication_status": status, "publication_status_note": note}
    assert fit_score.check_hard_constraints(fit_score.Paper(), journal) is None
    js = fit_score.JournalScore(name="X", path=Path("x.md"))
    js.set_publication_status(journal)
    assert js.warnings == [note]
    assert fit_score.publication_status(banner, date(2027, 5, 15)) == (None, None)


def test_a_pause_for_some_manuscripts_only_keeps_the_venue_and_says_which():
    banner = ("> **Publication status:** Paused — new English submissions, no reopening date given; "
              "French submissions are open ([source](https://x.org), read 2026-12-22).")
    status, note = fit_score.publication_status(banner)
    assert status == fit_score.PAUSED
    assert note == "new English submissions, no reopening date given; French submissions are open."


def test_an_uncertain_future_is_a_warning_with_its_own_reason():
    banner = "> **Publication status:** Uncertain — the last issue is December 2026 ([source](https://x.org), read 2026-12-22)."
    assert fit_score.publication_status(banner) == (fit_score.DORMANT, "its future is uncertain: the last issue is December 2026.")


def test_no_banner_means_no_status():
    assert fit_score.publication_status("# X\n\n> **Last verified**: 2026-01-01\n") == (None, None)


def test_an_unknown_wording_is_treated_as_a_warning():
    assert fit_score.publication_status("> **Publication status:** On hold.")[0] == fit_score.DORMANT
