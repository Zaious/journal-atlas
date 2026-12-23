"""cfp/publish.py: which calls are written to the dataset."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect_calls  # noqa: E402
import validate_calls  # noqa: E402
from cfp import publish  # noqa: E402
from cfp.sources import SOURCES  # noqa: E402

LISTED = {"source": "ror", "basis": "listed-host"}


def record(*signals, status="evidence", site="philevents"):
    return {"verification": {"status": status, "signals": list(signals)}, "sources": [{"site": site}]}


@pytest.mark.parametrize("signals, expected", [
    ([{"source": "openalex", "type": "journal"}], None),
    ([{"source": "openalex", "type": "journal"}, {"source": "doaj"}, {"source": "cas", "zone": "4"}], None),
    ([{"source": "openalex", "type": "conference"}], None),
    ([{"source": "jufo", "level": "0"}, {"source": "norwegian-register", "level": "X"}], None),
    ([{"source": "jufo", "level": "0"}, {"source": "norwegian-register", "level": "1"}], "register"),
    ([{"source": "jufo", "level": "3"}], "register"),
    ([{"source": "address", "kind": "academic-domain"}], "address"),
    ([{"source": "address", "kind": "society-domain"}], "address"),
    ([{"source": "ror", "basis": "address"}], "address"),
    ([{"source": "ror", "basis": "host-page"}, LISTED], "address"),
    ([LISTED], "listed-host"),
    ([], None),
])
def test_what_is_enough(signals, expected):
    assert publish.basis(record(*signals)) == expected
    assert publish.written(record(*signals)) is (expected is not None)


def test_a_listed_host_counts_on_philevents_only():
    assert publish.basis(record(LISTED, site="linguistlist")) is None
    assert publish.basis(record(status="entry", site="linguistlist")) == "entry"


def test_a_site_not_used_gives_no_record_even_with_an_entry():
    assert not publish.written(record(status="entry", site="wikicfp"))
    assert set(publish.NOT_USED) <= set(SOURCES)


def test_the_dataset_holds_nothing_else():
    calls = json.loads((collect_calls.DATA / "calls.json").read_text(encoding="utf-8"))["calls"]
    assert calls and all(publish.written(c) for c in calls)
    assert {c["verification"]["status"] for c in calls} <= {"entry", "evidence"}


def test_the_validator_refuses_a_call_with_nothing_behind_it():
    data = json.loads((collect_calls.DATA / "calls.json").read_text(encoding="utf-8"))
    data["calls"] = data["calls"][:1]
    data["calls"][0].update({"class": "standalone", "venue": None, "verification": {"status": "unverified", "reason": "nothing"}})
    errors, _ = validate_calls.validate_calls(data, set(), collect_calls.dt.date(2026, 12, 23))
    assert any("nothing it rests on is enough" in e for e in errors), errors


def test_a_site_not_used_is_read_on_a_dry_run_only(capsys):
    with pytest.raises(SystemExit):
        collect_calls.main(["--source", "wikicfp", "--offline"])
    assert "--dry-run only" in capsys.readouterr().err
