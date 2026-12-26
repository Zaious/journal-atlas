"""What becomes of an accepted paper: the row of an entry, outcomes.json, and the search."""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect_calls  # noqa: E402
import fit_score  # noqa: E402
import query_calls  # noqa: E402
import validate_calls  # noqa: E402
from cfp import outcome  # noqa: E402

SOURCE = "([source](https://example.org/cfp), read 2026-12-26)"
GOOD = {"results": [{"type": "proceedings", "where": "Springer LNCS"}, {"type": "selected", "where": "Journal X"}],
        "pages": ["https://example.org/cfp"], "read": "2026-12-26"}


def test_a_cell_is_read():
    assert outcome.read_cell(f"Proceedings: Springer LNCS; Selected papers: Journal X {SOURCE}") == GOOD
    assert outcome.read_cell(f"Not stated {SOURCE}")["results"] == [{"type": "unstated"}]
    assert outcome.read_cell("*(pending)*") is outcome.read_cell("") is None
    assert outcome.of_entry("# X\n\nno such row\n") is None


@pytest.mark.parametrize("cell", [
    f"In the ACM Digital Library {SOURCE}",          # no label
    f"Proceedings {SOURCE}",                         # no place
    f"Not published: anywhere {SOURCE}",             # a place for nothing
    f"Not stated; Proceedings: ACM {SOURCE}",        # an answer beside "does not say"
    f"Journal: A; Journal: B {SOURCE}",              # one type twice
    "Proceedings: ACM",                              # no source, no date
    "Proceedings: ACM ([source](https://example.org), read last week)",
])
def test_a_cell_in_another_form_is_an_error(cell):
    with pytest.raises(ValueError):
        outcome.read_cell(cell)


def test_every_conference_entry_has_the_row():
    paths = [p for p in fit_score.entry_files(fit_score.JOURNALS_ROOT) if "conferences" in p.parts]
    found = {p.stem: outcome.of_entry(p.read_text(encoding="utf-8")) for p in paths}
    assert all(f"**{outcome.ROW}**" in p.read_text(encoding="utf-8") for p in paths)
    assert outcome.types_of(found["acm-cscw"]) == ["journal"]
    assert outcome.types_of(found["acm-siggraph"]) == ["journal", "proceedings"]
    assert sum(f is not None for f in found.values()) >= 50


def test_the_search_keeps_what_goes_there_and_counts_the_rest():
    assert query_calls.outcome_fits(GOOD, []) is query_calls.outcome_fits(None, []) is None
    assert query_calls.outcome_fits(GOOD, ["selected"]) is None
    assert query_calls.outcome_fits(GOOD, ["journal"]) == "outcome"
    assert query_calls.outcome_fits(None, ["journal"]) == "outcome_unknown"
    assert query_calls.outcome_fits({**GOOD, "results": [{"type": "unstated"}]}, ["none"]) == "outcome_unknown"


def test_the_command_line(capsys):
    with pytest.raises(SystemExit):
        query_calls.main(["--outcome", "fame"])
    with pytest.raises(SystemExit):
        query_calls.main(["--outcome", "journal", "--kind", "special-issue"])
    capsys.readouterr()
    assert query_calls.main(["--outcome", "journal", "--today", "2026-12-26", "--json", "--limit", "500"]) == 0
    answer = json.loads(capsys.readouterr().out)
    shown = answer["official"]["calls"] + answer["calls"]
    assert len(shown) >= 10 and all("journal" in outcome.types_of(c["outcome"]) for c in shown)
    assert answer["left_out"]["outcome_unknown"] > 0
    query_calls.main(["--words", "zzz-no-such-subject", "--today", "2026-12-26"])
    assert "outcome" not in capsys.readouterr().out


def test_not_known_is_not_said_as_nothing_published():
    assert "not recorded" in outcome.in_words(None)
    assert outcome.in_words({**GOOD, "results": [{"type": "none"}]}).startswith("nothing is published")


def test_the_file_kept_by_hand_and_the_calls_agree():
    said = json.loads((collect_calls.DATA / collect_calls.OUTCOMES).read_text(encoding="utf-8"))
    calls = json.loads((collect_calls.DATA / "calls.json").read_text(encoding="utf-8"))["calls"]
    assert validate_calls.validate_outcomes(said, calls)[0] == []
    changed = copy.deepcopy(said)
    changed["calls"][0]["results"] = [{"type": "none"}]
    assert any("differ" in e for e in validate_calls.validate_outcomes(changed, calls)[0])
    assert any("differ" in e for e in validate_calls.validate_outcomes({"calls": []}, calls)[0])
    twice = {"calls": said["calls"] + said["calls"][:1]}
    assert any("twice" in e for e in validate_calls.validate_outcomes(twice, calls)[0])
    old = {"calls": said["calls"] + [{**said["calls"][0], "id": "gone-2020"}]}
    errors, warnings = validate_calls.validate_outcomes(old, calls)
    assert not errors and "gone-2020" in warnings[0]
