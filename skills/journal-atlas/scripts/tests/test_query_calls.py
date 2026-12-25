"""query_calls.py: which calls are listed, in which order, and what is said about them."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import query_calls  # noqa: E402

TODAY = dt.date(2027, 1, 10)


def call(title, deadline="2027-02-01", status="entry", signals=None, **more):
    return {"id": title, "title": title, "kind": "conference", "topics": [], "deadline": deadline,
            "verification": {"status": status, "signals": signals or []},
            "sources": [{"site": "wikicfp", "url": "http://example.org/1", "read": "2027-01-01"}], **more}


def titles(calls, **kw):
    return [c["title"] for c in query_calls.search(calls, TODAY, **kw)[0]]


@pytest.mark.parametrize("term, text, expected", [
    ("AI", "Aid and development", False),
    ("AI", "Workshop on AI", True),
    ("philosoph", "Philosophy of mind", True),
    ("knowledge work", "Work and knowledge", True),
    ("knowledge work", "Knowledge graphs", False),
    ("  ", "Anything", False),
])
def test_term_matches(term, text, expected):
    assert query_calls.term_matches(term, query_calls.words_of(text)) is expected


def test_more_matches_first_then_the_nearest_deadline():
    calls = [call("Ethics late", "2027-03-01"), call("Ethics soon", "2027-01-20"), call("Ethics of AI", "2027-04-01"), call("Botany")]
    assert titles(calls, terms=["ethics", "AI"]) == ["Ethics of AI", "Ethics soon", "Ethics late"]


def test_passed_undated_and_baseless_are_left_out_and_counted():
    calls = [call("A", "2027-01-09"), call("B", None), call("C", status="unverified"), call("E", status="evidence", signals=[{"source": "openalex"}, {"source": "doaj"}]), call("D", "2027-01-10")]
    found, left_out = query_calls.search(calls, TODAY)
    assert [c["title"] for c in found] == ["D"] and found[0]["days_left"] == 0
    assert {k: n for k, n in left_out.items() if n} == {"passed": 1, "no_deadline": 1, "nothing_found": 2}


def test_filters():
    calls = [call("A", "2027-01-20", venue="synthese"), call("B", "2027-06-01"), call("C", kind="prize")]
    assert titles(calls, within_days=30) == ["A", "C"]
    assert titles(calls, kinds=["prize"]) == ["C"]
    assert titles(calls, venue="synthese") == ["A"]


def test_a_host_named_only_by_the_listing_is_not_shown_as_found():
    listed = {"source": "ror", "basis": "listed-host"}
    here = {"sources": [{"site": "philevents", "url": "https://philevents.org/event/show/1"}]}
    assert query_calls.checked({**call("A", status="evidence", signals=[listed]), **here}) == "listed-host"
    assert query_calls.checked(call("A", status="evidence", signals=[listed, {"source": "ror", "basis": "host-page"}])) == "address"


def test_text_names_the_source_and_asks_to_confirm(capsys):
    assert query_calls.main(["--today", "2026-12-23", "--limit", "3"]) == 0
    out = capsys.readouterr().out
    assert "Source: " in out and "Confirm every date" in out and "Left out: " in out


def test_every_site_of_the_dataset_has_a_name():
    data = json.loads((query_calls.DATA / "calls.json").read_text(encoding="utf-8"))
    assert {s["site"] for c in data["calls"] for s in c["sources"]} <= set(query_calls.SITE_NAMES)


def test_unknown_kind_and_missing_data(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit):
        query_calls.main(["--kind", "party"])
    monkeypatch.setattr(query_calls, "DATA", tmp_path)
    assert query_calls.main(["--today", "2026-12-23"]) == 0
    out = capsys.readouterr().out
    assert "not part of this copy" in out and "read on the venues' own pages" in out


@pytest.mark.parametrize("text, expected", [
    ("by 1 August 2027", ["2027-08-01"]), ("January 4, 2027 and 2027-02-28", ["2027-01-04", "2027-02-28"]),
    ("every January, 31 June 2027, May 2027", []),
])
def test_dates_in(text, expected):
    assert [d.isoformat() for d in query_calls.dates_in(text)] == expected


def test_entries_give_their_own_special_issues_and_deadlines(tmp_path, monkeypatch):
    def entry(name, row, cell):
        (tmp_path / "field").mkdir(exist_ok=True)
        (tmp_path / "field" / f"{name}.md").write_text(
            f"<!-- schema: v1.3 -->\n# {name.title()}\n\n## Format\n\n| Field | Value |\n|---|---|\n| **{row}** | {cell} |\n", encoding="utf-8")
    source = "([source](https://example.org/x), read 2026-12-22)"
    entry("open", "Special issues?", f"Open call: Ethics of AI (1 March 2027) {source}")
    entry("closed", "Special issues?", f"Open call: Ethics of AI (1 December 2026) {source}")
    entry("other", "Special issues?", f"Open call: Botany (1 March 2027) {source}")
    monkeypatch.setattr(query_calls.fit_score, "JOURNALS_ROOT", tmp_path)
    found = query_calls.search_entries(TODAY, ["ethics"])
    assert found[0]["venue"] == "Open"
    assert [(c["entry"], c["next_date"], c["read"], c["urls"]) for c in found] == [
        ("open", "2027-03-01", "2026-12-22", ["https://example.org/x"])]
    assert found[0]["text"] == "Open call: Ethics of AI (1 March 2027)"
    assert query_calls.search_entries(TODAY, ["ethics"], within_days=10) == []


def test_only_the_matching_calls_of_a_row_are_shown():
    row = "4 open calls: Ethics of AI (1 May 2027); Botany (2 May 2027); Old ethics (1 May 2026); More ethics (3 May 2027)"
    assert query_calls.matching_part(row, ["ethics"], TODAY) == "Ethics of AI (1 May 2027); More ethics (3 May 2027)"
    assert query_calls.matching_part(row, [], TODAY) == row
    # A part without a date of its own could belong to its neighbour: show all.
    prose = "Yes; two calls on ethics; the first closes on 1 May 2027"
    assert query_calls.matching_part(prose, ["ethics"], TODAY) == prose


def test_a_conference_matches_on_its_topics():
    journal = {"topics": [("Innovative Human-Technology Interaction", 40), ("Digital Economy and Work Transformation", 20)]}
    assert query_calls.topics_met(["human-AI", "work", "botany"], journal, []) == ["human-AI", "work"]
    assert query_calls.topics_met(["botany"], journal, ["botany"]) == ["botany"]


def test_a_date_for_one_part_is_printed_although_it_is_before_the_deadline():
    call = {"deadline": "2027-01-18", "days_left": 14, "dates": [
        {"date": "2026-11-01", "for": "abstract", "track": "side-format"},
        {"date": "2027-01-04", "for": "paper", "track": "side-format"},
        {"date": "2027-01-18", "for": "abstract", "track": "regular", "part": "talk"}]}
    assert query_calls.dates_after(call) == " (paper (side-format) 2027-01-04, abstract for a talk 2027-01-18)"
