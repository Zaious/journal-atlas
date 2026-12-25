"""A venue that fits the budget only with a waiver comes after those that fit it."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fit_score

ENTRY = """# {name}

### Open Access

| Aspect | Detail |
|---|---|
| **Model** | {model} |
| **APC (if OA chosen)** | {apc} |
| **Read & Publish agreements** | {cover} |
{extra}
"""
PAPER = {"topics": ["x"], "apc_budget": 0}
ASK = "Waivers are considered case by case"


def read(tmp_path, model="Full OA", apc="USD 1,690", cover=ASK, extra="", **paper):
    path = tmp_path / "venue.md"
    path.write_text(ENTRY.format(name="Venue", model=model, apc=apc, cover=cover, extra=extra), encoding="utf-8")
    journal = fit_score.parse_journal_file(path)
    paper = fit_score.Paper(**{**PAPER, **paper})
    js = fit_score.JournalScore(path=path, name="Venue", score=90, dimension_scores={"topic_density": 90.0})
    js.set_length(paper, journal)
    assert fit_score.check_hard_constraints(paper, journal) is None  # it is kept
    return paper, js


def free(score, topic, **more):
    return fit_score.JournalScore(path=Path("free"), name="free", score=score,
                                  dimension_scores={"topic_density": topic}, **more)


def test_a_waiver_that_has_to_be_granted_comes_after_what_fits_the_budget(tmp_path):
    paper, js = read(tmp_path)
    assert js.needs_waiver and js.as_dict()["needs_waiver"]
    assert js.warnings == ["fee USD 1,690 unless a waiver applies to you; your budget is $0, "
                           "so it is listed after the venues you can afford without that"]
    ranked = sorted([js, free(20, 10.0), free(50, 0.0)], key=lambda r: fit_score.ranking_key(paper, r))
    # After every venue on the subject that fits; a venue on another subject is no alternative.
    assert [r.score for r in ranked] == [20, 90, 50]


@pytest.mark.parametrize("cover", [
    'Agreements exist; "if an author has no funding to pay an APC, the charge will be waived"',
    "Any author can request a full waiver after acceptance. The journal states that no author will face a financial "
    "barrier to publication",
    "The fee is automatically waived where it cannot be paid; no waiver form is needed"])
def test_a_waiver_open_to_everyone_stays_where_it_is(tmp_path, cover):
    paper, js = read(tmp_path, cover=cover)
    assert not js.needs_waiver
    assert "authors who cannot pay do not have to" in js.warnings[0]
    assert fit_score.ranking_key(paper, js) < fit_score.ranking_key(paper, free(20, 10.0))


@pytest.mark.parametrize("cover", [
    ASK, "The fee will be waived for authors from low-income countries",
    "Authors who cannot afford the fee can ask for a full waiver during submission"])
def test_a_waiver_for_some_authors_or_on_request_is_not_open(tmp_path, cover):
    assert read(tmp_path, cover=cover)[1].needs_waiver


def test_only_a_fee_above_the_budget_needs_one(tmp_path):
    assert not read(tmp_path, apc_budget=1690)[1].needs_waiver
    assert not read(tmp_path, apc_budget=None)[1].needs_waiver
    assert not read(tmp_path, model="Hybrid")[1].needs_waiver
    assert not read(tmp_path, apc="No APC")[1].needs_waiver
    assert read(tmp_path, apc="CHF 1,795")[1].needs_waiver
    # The price was not read: unknown is no reason to put it behind.
    assert not read(tmp_path, apc="not found")[1].needs_waiver


def test_a_submission_fee_with_exemptions_is_treated_alike(tmp_path):
    fee = "| **Submission fee** | USD 25 for new submissions; free for members |"
    _, js = read(tmp_path, model="Hybrid", extra=fee)
    assert js.needs_waiver
    assert any("the submission fee is USD 25 unless you are exempt, so it is listed after" in w for w in js.warnings)
    assert not read(tmp_path, model="Hybrid", extra=fee, apc_budget=50)[1].needs_waiver
    _, js = read(tmp_path, model="Hybrid", extra="| **Submission fee** | A submission fee of USD 100 applies to every "
                 "submission, except when none of its authors appears on another submission |")
    assert not js.needs_waiver
