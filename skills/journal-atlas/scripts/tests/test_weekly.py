"""weekly.py: what is new is listed once, and a changed rule is one that an author would notice."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import weekly  # noqa: E402

ENTRY = """<!-- schema: v1.3 -->
# Journal of Maps

## Policies

### AI Policy

| Field | Value |
|---|---|
| **Generative AI for text** | {ai} |

### Open Access

| Field | Value |
|---|---|
| **Model** | Hybrid |
| **APC (if OA chosen)** | {apc} |

## Format

| Field | Value |
|---|---|
| **Word limit** | {words} |
"""
BASE = {"ai": "Prohibited", "apc": "USD 3,000", "words": "8,000 words"}


def state(root: Path, slug: str = "journal-of-maps", **cells: str) -> dict:
    path = root / weekly.JOURNALS / "sociology" / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(ENTRY.format(**{**BASE, **cells}), encoding="utf-8")
    return weekly.read_entries(root)


def changes(tmp_path: Path, before: dict, after: dict) -> tuple[list[dict], int]:
    old, new = tmp_path / "old", tmp_path / "new"
    return weekly.changed_rules(old, new, state(old, **before), state(new, **after))


def test_a_week_runs_from_monday_to_sunday_and_has_its_iso_name():
    for day in (dt.date(2026, 12, 28), dt.date(2027, 1, 1), dt.date(2027, 1, 3)):
        monday, sunday = weekly.week_of(day)
        assert (monday, sunday) == (dt.date(2026, 12, 28), dt.date(2027, 1, 3))
        assert weekly.name_of(monday) == "2026-w53"
    assert weekly.name_of(dt.date(2027, 1, 4)) == "2027-w01"


def test_a_changed_length_and_price_are_listed_with_both_values(tmp_path):
    rows, filled = changes(tmp_path, {}, {"words": "6,000 words", "apc": "USD 3,500"})
    assert filled == 0 and {r["what"] for r in rows} == {"fee", "length"}
    length = next(r for r in rows if r["what"] == "length")
    assert (length["before"]["words"], length["after"]["words"]) == (8000, 6000)
    assert (length["entry"], length["name"], length["field"]) == ("journal-of-maps", "Journal of Maps", "sociology")


def test_other_words_for_the_same_rule_are_no_change(tmp_path):
    assert changes(tmp_path, {}, {"words": "8,000 words, notes included"}) == ([], 0)


def test_a_blank_that_was_filled_is_counted_and_not_listed(tmp_path):
    assert changes(tmp_path, {"words": ""}, {}) == ([], 1)


def test_whose_page_asks_for_disclosure_is_no_change_but_silence_after_a_rule_is(monkeypatch, tmp_path):
    state(tmp_path)
    path = tmp_path / weekly.JOURNALS / "sociology" / "journal-of-maps.md"
    terms = weekly.venue_terms.terms_of(path)

    def said(notice, text=None):
        monkeypatch.setattr(weekly.venue_terms, "terms_of", lambda _: {**terms, "ai_text": text, "ai_notice": notice})
        return weekly.rules_of(path)["ai"][0]

    assert said({"kind": "disclose", "by": "publisher"}) == said({"kind": "disclose", "by": "journal"}) is not None
    assert said({"kind": "silent"}) is None and said(None) is None
    assert said(None, "banned") != said(None, "limited")


def test_a_new_entry_is_no_changed_rule(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    before = state(old)
    state(new)
    assert weekly.changed_rules(old, new, before, state(new, slug="another", words="1,000 words")) == ([], 0)


def test_a_reworded_row_is_no_new_call():
    row = {"id": "a--one", "entry": "a", "title": "Maps and Power"}
    assert weekly.new_calls([row], [{**row, "id": "a--two", "title": "Maps and power."}]) == []
    assert weekly.new_calls([row], [{**row, "title": "Renamed"}]) == []
    assert len(weekly.new_calls([row], [{**row, "id": "b--one", "entry": "b"}])) == 1


def test_a_day_ahead_writes_nothing(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(weekly, "OUT", tmp_path)
    assert weekly.main(["--day", (dt.date.today() + dt.timedelta(days=9)).isoformat()]) == 2
    assert not list(tmp_path.iterdir()) and "lies ahead" in capsys.readouterr().err


def files() -> list[Path]:
    return sorted((weekly.REPO / "data" / "weekly").glob("*.json"))


def test_there_is_a_week_to_show():
    assert files()


@pytest.mark.parametrize("path", files(), ids=lambda p: p.stem)
def test_a_written_week_holds_facts_only(path):
    week = json.loads(path.read_text(encoding="utf-8"))
    monday = dt.date.fromisoformat(week["from"])
    assert path.stem == week["week"] == weekly.name_of(monday) and weekly.week_of(monday)[1].isoformat() == week["to"]
    assert week["from"] <= week["through"] <= week["to"]
    known = {"title", "kind", "venue", "entry", "deadline", "url", "field", "area"}
    for call in week["new_calls"] + week["closing"]["calls"]:
        assert set(call) <= known and (call.get("title") or call.get("venue"))
    assert all(week["through"] < c["deadline"] <= week["closing"]["until"] for c in week["closing"]["calls"])
    assert all(c["before"] != c["after"] and c["what"] in ("status", "fee", "length", "ai") for c in week["changed"])
