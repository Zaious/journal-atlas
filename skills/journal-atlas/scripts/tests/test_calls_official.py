"""cfp/official.py: the calls that an entry records, cut into single ones."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import query_calls  # noqa: E402
from cfp import official  # noqa: E402

TODAY = dt.date(2027, 1, 10)
SOURCE = " ([source](https://example.org/x), read 2026-12-22)"


def short(cell):
    calls, why = official.read_row(cell + SOURCE)
    return [(c["title"], [(s["date"].isoformat(), s["for"]) for s in c["stages"]], c["closed"]) for c in calls] or why


@pytest.mark.parametrize("cell, expected", [
    ("1 open call: Maps (1 May 2027)", [("Maps", [("2027-05-01", None)], False)]),
    ("2 open calls: Maps: Old, New (deadline 1 May 2027); Borders (NAMs) (2 May 2027)",
     [("Maps: Old, New", [("2027-05-01", None)], False), ("Borders (NAMs)", [("2027-05-02", None)], False)]),
    ('Open: "Maps", deadline 1 May 2027, 12,000 characters; "Borders", by 2 May 2027',
     [("Maps", [("2027-05-01", None)], False), ("Borders", [("2027-05-02", None)], False)]),
    ('Yes. The page lists two open calls: "Maps" (31 March 2027) and "Borders" (28 May 2027). Virtual issues too',
     [("Maps", [("2027-03-31", None)], False), ("Borders", [("2027-05-28", None)], False)]),
    ("Open call: Maps, in Chinese or English; deadline 1 March 2027, to appear in June 2028",
     [("Maps, in Chinese or English", [("2027-03-01", None)], False)]),
    ("1 open call: Maps (papers by 1 July 2027; abstracts by 1 February 2027)",
     [("Maps", [("2027-02-01", "abstract"), ("2027-07-01", "manuscript")], False)]),
    ("2 calls (abstract date; full manuscript date): Maps (1 March 2027; 2 August 2027); Borders (3 March 2027; 4 August 2027)",
     [("Maps", [("2027-03-01", "abstract"), ("2027-08-02", "manuscript")], False),
      ("Borders", [("2027-03-03", "abstract"), ("2027-08-04", "manuscript")], False)]),
    ("2 open collections, all with the deadline 31 December 2027: Maps; Borders",
     [("Maps", [("2027-12-31", None)], False), ("Borders", [("2027-12-31", None)], False)]),
    ("One call: Maps (deadline 1 November 2027; the submission window opens 18 October 2027)",
     [("Maps", [("2027-11-01", None)], False)]),
    ("1 call: Maps (full manuscripts by 31 January 2027, for authors whose abstracts were accepted; the abstract deadline passed on 30 September 2026)",
     [("Maps", [("2026-09-30", "abstract"), ("2027-01-31", "manuscript")], True)]),
])
def test_a_title_beside_its_date(cell, expected):
    assert short(cell) == expected


@pytest.mark.parametrize("cell", [
    "3 open calls: Maps (1 May 2027); Borders (2 May 2027)",                       # a number that does not fit
    "2 open calls: Maps (1 May 2027); Borders (8 February)",                       # a date without a year
    "Maps and borders; two calls; 1 May 2027 and 2 May 2027",
    "Collections: 17 are listed, from 31 December 2026 to 27 August 2027",
    "Many open Collections (page 1 of 20: 10 open, deadlines to 24 August 2027)",
    "Call for proposals: Volume 42 (due 1 May 2027)",                              # for guest editors
    "Yes, one open call: proposals for the 2028 issue, due 8 January 2027",
    "1 open call: Maps in the creator economy. Abstracts by 15 February 2027; papers by 1 July 2027",
    "1 open call: Maps (1 May 2027; 1 July 2027)",                                 # which is which is not said
    "No call open to new authors. Papers due 15 March 2027",
])
def test_what_is_not_plain_is_kept_whole(cell):
    assert isinstance(short(cell), str)


def rounds(cell):
    return [[(s["date"].isoformat(), s["for"]) for s in r] for r in official.read_deadlines(cell + SOURCE)]


def test_the_rounds_of_a_conference():
    assert rounds("AIED 2027: abstract 22 January, paper 1 February 2027 (23:59 AoE)") == [
        [("2027-01-22", "abstract"), ("2027-02-01", "manuscript")]]
    assert rounds("ICER 2027: titles, abstracts and authors 2 April 2027; full paper 9 April 2027") == [
        [("2027-04-02", "abstract"), ("2027-04-09", "manuscript")]]
    assert rounds("Three rounds: 15 May 2026, 15 September 2026 and 15 January 2027") == [
        [("2026-05-15", None)], [("2026-09-15", None)], [("2027-01-15", None)]]


def entry(root, name, special, extra=""):
    (root / "field").mkdir(exist_ok=True)
    (root / "field" / f"{name}.md").write_text(
        f"<!-- schema: v1.3 -->\n# {name.title()}\n\n## Format\n\n| Field | Value |\n|---|---|\n| **Special issues?** | {special}{SOURCE} |\n{extra}",
        encoding="utf-8")


OPEN_ACCESS = "\n### Open Access\n\n| Field | Value |\n|---|---|\n| **Model** | {} |\n| **APC (USD)** | {} |\n| **Submission fee** | {} |\n"
AI = "\n### AI Policy\n\n| Field | Value |\n|---|---|\n| **Summary** | {} |\n| **Leniency (1-5)** | {} |\n"


@pytest.fixture
def root(tmp_path, monkeypatch):
    entry(tmp_path, "free", "1 open call: Maps (1 May 2027)", OPEN_ACCESS.format("Hybrid: subscription with no publication fee", "USD 3,000", "None") + AI.format("Use must be declared", "4"))
    entry(tmp_path, "route", "1 open call: Atlases (2 May 2027)", OPEN_ACCESS.format("Hybrid", "USD 3,000", ""))
    entry(tmp_path, "asks", "1 open call: Maps (2 May 2027)", OPEN_ACCESS.format("Hybrid", "USD 3,000", "USD 850 plus VAT"))
    entry(tmp_path, "gold", "1 open call: Maps (3 May 2027)", OPEN_ACCESS.format("Full open access", "USD 1,000", "None"))
    entry(tmp_path, "banned", "1 open call: Maps (4 May 2027)", OPEN_ACCESS.format("Hybrid: subscription with no publication fee", "USD 3,000", "None") + AI.format("Not accepted", "1"))
    entry(tmp_path, "blank", "1 open call: Maps (5 May 2027)")
    entry(tmp_path, "past", "1 open call: Maps (abstracts by 1 January 2027; papers by 6 May 2027)")
    entry(tmp_path, "whole", "Two calls on maps are open until 7 May 2027")
    monkeypatch.setattr(query_calls.fit_score, "JOURNALS_ROOT", tmp_path)
    return tmp_path


def names(calls):
    return [c["entry"] for c in calls]


def test_a_call_is_open_until_its_first_date_and_a_row_can_stay_whole(root):
    calls, whole, _ = query_calls.search_official(TODAY, ["maps"])
    assert names(calls) == ["free", "asks", "gold", "banned", "blank"]       # "past": its abstract date has gone by
    assert names(whole) == ["whole"] and whole[0]["why_whole"]
    assert calls[0]["urls"] == ["https://example.org/x"] and calls[0]["read"] == "2026-12-22"


def test_numbered_sources_belong_to_the_calls_in_their_order(root):
    row = ("2 open calls: Maps (1 May 2027); Lakes (2 May 2027) ([{}](https://example.org/maps), [{}](https://example.org/lakes), read 2026-12-22)")
    urls = {}
    for name, labels in (("numbered", ("source 1", "source 2")), ("unsure", ("source", "source"))):
        (root / "field" / f"{name}.md").write_text(
            f"<!-- schema: v1.3 -->\n# {name.title()}\n\n## Format\n\n| Field | Value |\n|---|---|\n| **Special issues?** | {row.format(*labels)} |\n", encoding="utf-8")
    official._read_all.cache_clear()
    for call in official.open_calls(TODAY, root)[0]:
        urls.setdefault(call["entry"], []).append(call["urls"])
    assert urls["numbered"] == [["https://example.org/maps"], ["https://example.org/lakes"]]
    assert urls["unsure"] == [["https://example.org/maps", "https://example.org/lakes"]] * 2


def test_the_filters_count_what_they_leave_out(root):
    calls, _, left_out = query_calls.search_official(TODAY, ["maps"], no_fee=True)
    assert names(calls) == ["free", "banned"] and (left_out["fee"], left_out["fee_unknown"]) == (2, 2)
    calls, _, _ = query_calls.search_official(TODAY, ["atlases"], no_fee=True)
    assert names(calls) == ["route"], "a subscription route with no charge on record is usually free, and the line says what is not known"
    assert query_calls.fee_line(calls[0]).startswith("usually free; it has a subscription route, and the entry does not say")
    calls, _, left_out = query_calls.search_official(TODAY, ["maps"], ai_drafting=True)
    assert names(calls) == ["free", "asks", "gold", "blank"] and left_out["ai"] == 1


def test_no_rule_is_never_printed_as_a_permission(root):
    calls = {c["entry"]: c for c in query_calls.search_official(TODAY, ["maps"])[0]}
    assert "not a permission" in query_calls.ai_line(calls["free"]) and "Use must be declared" in query_calls.ai_line(calls["free"])
    assert "No AI rule was found" in query_calls.ai_line(calls["blank"])
    assert "not accepted" in query_calls.ai_line(calls["banned"])
    assert query_calls.fee_line(calls["asks"]).startswith("charged; submission fee USD 850")
    assert query_calls.fee_line(calls["blank"]) == "not known"
    assert "does not say" not in query_calls.fee_line(calls["free"])


def test_a_page_charge_is_printed(root):
    entry(root, "pages", "1 open call: Globes (1 May 2027)", OPEN_ACCESS.format("Hybrid", "USD 3,000", "None") +
          "\n| **Page charge** | USD 75 for every page |\n")
    call = query_calls.search_official(TODAY, ["globes"])[0][0]
    assert call["no_fee"] is False and "USD 75" in query_calls.fee_line(call)


def test_a_charge_for_pages_over_the_limit_is_shown_and_is_not_a_fee(root):
    entry(root, "long", "1 open call: Atlases (1 May 2027)", OPEN_ACCESS.format("Hybrid", "USD 3,000", "None") +
          "\n| **Over-length page charge** | USD 220 for each page over 10; USD 110 per page is voluntary |\n")
    call = query_calls.search_official(TODAY, ["atlases"], no_fee=True)[0][0]
    assert (call["no_fee"], call["page_charge"], call["extra_charges"]) == (True, None, ["USD 220 for each page over 10"])
    assert query_calls.fee_line(call).startswith("usually free; it has a subscription route")
    assert "in some cases also: USD 220 for each page over 10" in query_calls.fee_line(call)


def test_the_entries_of_the_repository():
    calls, whole = official.open_calls(dt.date(2026, 12, 23))
    assert len(calls) > 100 and len({c["id"] for c in calls}) == len(calls)
    for call in calls:
        assert call["title"] and call["urls"] and call["deadline"] >= "2026-12-23", call["id"]
        assert all(later["date"] > call["deadline"] for later in call["later"]), call["id"]
