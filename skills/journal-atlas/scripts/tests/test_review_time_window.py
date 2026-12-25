"""Review times in cells that also name the period they were counted over."""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import fit_score  # noqa: E402


@pytest.mark.parametrize("cell,days", [
    ("154 days, median for the previous 12 months, submission to acceptance", 154),
    ("591 days, median for the previous 12 months, submission to acceptance", 591),
    ("Over the last 12 months, a median of 90 days to acceptance", 90),
    ("In the past 24 months: 200 days to acceptance", 200)])
def test_the_period_is_not_the_review(cell, days):
    assert fit_score.review_time_from_cell(cell) == pytest.approx(days / 30.44)


@pytest.mark.parametrize("cell", [
    "The page prints 2 days (median) from submission to acceptance, which does not fit its own 38 days for peer review",
    "Decision after Associate Editor screening ~2 months; target is a decision within ~3 months. A forum thread cited "
    "12-18 months to acceptance, but this is forum commentary, not the journal's own figure.",
    "369 days from submission to publication for 2021-2023; 434 days for the 2020 volume"])
def test_a_figure_the_entry_doubts_or_that_measures_something_else_is_no_review_time(cell):
    assert fit_score.review_time_from_cell(cell) is None


@pytest.mark.parametrize("cell,months", [
    ("~3.3 months", 3.3), ("12 months", 12.0), ("6.3 months first round; 14.4 months in total", 14.4)])
def test_plain_cells_read_as_before(cell, months):
    assert fit_score.review_time_from_cell(cell) == months
