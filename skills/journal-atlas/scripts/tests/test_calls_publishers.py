"""Calls read on a publisher's own list and by hand, and that no open special issue stays unseen in an entry."""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fit_score  # noqa: E402
import query_calls  # noqa: E402
from cfp import conferences, fetch, model, official, publish  # noqa: E402
from cfp.sources import by_hand, springer  # noqa: E402

TODAY = dt.date(2027, 1, 2)


def card(key: str, title: str, deadline: str, status: str = "Open") -> str:
    return (f'<article class="app-card-collection"><h2 class="app-card-collection__heading">'
            f'<a class="app-card-collection__heading-link" href="/collections/{key}" data-track="x">{title}</a></h2>'
            f'<div class="app-card-collection__text">Words of the announcement by Ada Example...</div>'
            f'<dl><dt>Submission status</dt> <dd>{status}</dd></dl><dl><dt>Submission deadline</dt> <dd>{deadline}</dd></dl></article>')


PAGE = "<main>" + card("aaa", "Doors &amp; Windows.", "31 August 2027") + card("bbb", "Always Open", "Ongoing") \
    + card("ccc", "Shut", "1 May 2027", "Closed") + card("ddd", "Over", "1 January 2027") + "</main>"


class Web:
    """A fetcher that answers from a dictionary."""

    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get(self, url, max_age_days=1.0):
        self.asked.append(url)
        if url not in self.pages:
            raise fetch.FetchError(url)
        return self.pages[url]


def entry(folder: Path, name: str, title: str, url: str) -> None:
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.md").write_text(f"# {title}\n\n| Field | Value |\n|---|---|\n| **URL** | {url} |\n", encoding="utf-8")


def test_a_card_gives_title_address_and_deadline_and_none_of_the_text():
    rows, ongoing = springer.parse(PAGE, "Lantern Review")
    assert [(r.key, r.title, r.deadline) for r in rows] == [("aaa", "Doors & Windows", dt.date(2027, 8, 31)), ("ddd", "Over", dt.date(2027, 1, 1))]
    assert ongoing == 1
    assert rows[0].url == "https://link.springer.com/collections/aaa" and rows[0].role == "publisher"
    assert "Ada Example" not in repr(rows)


def test_only_journals_whose_own_address_is_there_are_read(tmp_path, monkeypatch):
    entry(tmp_path / "a", "lantern", "Lantern Review", "https://link.springer.com/journal/101")
    entry(tmp_path / "a", "old-address", "Old Address", "https://www.springer.com/journal/102")
    entry(tmp_path / "a", "elsewhere", "Moved Away", "https://journals.example.org/ (before: https://example.org/journal/103)")
    monkeypatch.setattr(springer, "JOURNALS", tmp_path)
    page = "https://link.springer.com/journal/{}/collections?filter=Open".format
    web, report = Web({page(101): PAGE}), {}
    rows = list(springer.read(web, TODAY, report=report))
    assert web.asked == [page(101), page(102)]
    assert [(r.key, r.venue_name) for r in rows] == [("aaa", "Lantern Review")]     # "Over" has passed
    assert report == {"collections": {"listed": 3, "read": 1, "pages_not_read": 1, "no_closing_date": 1}}


def test_a_collection_that_two_journals_share_is_read_once(tmp_path, monkeypatch):
    entry(tmp_path / "a", "lantern", "Lantern Review", "https://link.springer.com/journal/101")
    entry(tmp_path / "a", "mirror", "Mirror Review", "https://link.springer.com/journal/104")
    monkeypatch.setattr(springer, "JOURNALS", tmp_path)
    page = "https://link.springer.com/journal/{}/collections?filter=Open".format
    rows = list(springer.read(Web({page(101): PAGE, page(104): PAGE}), TODAY))
    assert [(r.key, r.venue_name) for r in rows] == [("aaa", "Lantern Review")]


def test_a_second_page_is_read(tmp_path, monkeypatch):
    entry(tmp_path / "a", "lantern", "Lantern Review", "https://link.springer.com/journal/101")
    monkeypatch.setattr(springer, "JOURNALS", tmp_path)
    page = "https://link.springer.com/journal/101/collections?filter=Open"
    web = Web({page: PAGE + '<a href="?filter=Open&amp;page=2">Next</a>', page + "&page=2": "<main>" + card("eee", "More Doors", "2 May 2027") + "</main>"})
    assert [r.key for r in springer.read(web, TODAY)] == ["aaa", "eee"]


def test_a_site_that_hands_out_a_cookie_is_read_under_the_same_name(monkeypatch):
    ran = []

    def run(command, **_):
        ran.append(command)
        return subprocess.CompletedProcess(command, 0, "<p>é</p>\n200".encode(), b"")

    monkeypatch.setattr(fetch.subprocess, "run", run)
    assert fetch.http_get("https://link.springer.com/journal/101") == (200, "<p>é</p>")
    assert ran[0][ran[0].index("--user-agent") + 1] == fetch.USER_AGENT and ran[0][-1] == "https://link.springer.com/journal/101"
    assert fetch.looks_like_challenge("<title>Client Challenge</title>")


def test_the_calls_read_by_hand_are_complete():
    items = json.loads(by_hand.PATH.read_text(encoding="utf-8"))["calls"]
    assert len({i["id"] for i in items}) == len({i["url"] for i in items}) == len(items)
    for item in items:
        assert set(item) <= set(by_hand.FIELDS) and all(item.get(f) for f, needed in by_hand.FIELDS.items() if needed), item["id"]
        assert item["listing"] in model.LISTINGS and item.get("role", "organizer") in model.ROLES
        assert item.get("submit") in (None, *conferences.SUBMITS) and item.get("area") in (None, *conferences.AREAS)
    assert [r.key for r in by_hand.read(None, TODAY)] == [i["id"] for i in items]


def test_a_call_read_by_hand_needs_somebody_behind_it_like_any_other():
    record = {"verification": {"status": "unverified"}, "sources": [{"site": "by-hand"}], "official_url": "https://prize.example.com/"}
    assert not publish.written(record)


# ---------- the entries beside the publisher's list ----------


@pytest.fixture
def held(monkeypatch, tmp_path):
    def put(*calls):
        (tmp_path / "calls.json").write_text(json.dumps({"calls": [
            {"venue": venue, "title": title, "sources": [{"role": role}]} for venue, title, role in calls]}), encoding="utf-8")
        monkeypatch.setattr(query_calls, "DATA", tmp_path)
        query_calls.from_publishers.cache_clear()
    yield put
    query_calls.from_publishers.cache_clear()


def test_the_publishers_list_stands_for_the_same_call_in_the_entry(held, monkeypatch):
    def item(entry_, title, kind="special-issue"):
        return {"entry": entry_, "venue": entry_, "title": title, "kind": kind, "text": title or "Many are open", "deadline": "2027-05-01",
                "next_date": "2027-05-01", "days_left": 100, "outcome": None}
    calls = [item("lantern", "Doors and Windows"), item("lantern", "Stairs"), item("other", "Doors and Windows")]
    monkeypatch.setattr(official, "open_calls", lambda *_: (calls, [item("lantern", None), item("other", None)]))
    monkeypatch.setattr(query_calls, "_read_here", lambda _path: {})
    monkeypatch.setattr(fit_score, "entry_files", lambda _root: [Path("lantern.md"), Path("other.md")])

    def seen():
        single, whole, _ = query_calls.search_official(TODAY)
        return [(c["entry"], c["title"]) for c in single], [w["entry"] for w in whole]
    held(("lantern", "Doors & Windows", "publisher"))
    assert seen() == ([("lantern", "Stairs"), ("other", "Doors and Windows")], ["other"])
    held(("lantern", "Doors & Windows", "aggregator"))      # a site that only lists it: the entry was read on the journal's own page
    assert len(seen()[0]) == 3


def test_a_call_can_ask_for_another_length_than_its_journal():
    calls, why = official.read_row("2 open calls: Doors (1 June 2027; 3,000–4,000 words); Stairs (abstracts by 1 May 2027; papers by 2 July 2027)")
    assert why is None and [c.get("words") for c in calls] == [4000, None]
    assert [s["date"].isoformat() for c in calls for s in c["stages"]] == ["2027-06-01", "2027-05-01", "2027-07-02"]
    limits = {"word_limit": 8000, "character_limit": None, "ai_text_rule": None}
    assert official.with_own_length(limits, 4000)["word_limit"] == 4000 and official.with_own_length(limits, None) == limits


def test_the_length_of_one_call_reaches_both_lists():
    import venue_terms
    day = dt.date(2026, 12, 31)
    name = "Crosscurrents Special Section on Media & Communication Research Scholarship in the Age of AI"
    (seen,) = [c for c in query_calls.search_official(day)[0] if c["title"] == name]
    (site,) = [c for c in venue_terms.entry_calls(day) if c["title"] == name]
    assert seen["word_limit"] == site["terms"]["words"] == 4000
    assert venue_terms.terms("media-culture-and-society")["words"] == 8000


_STATEMENT = re.compile(r"Special issue CFP \(deadline (\d{4}-\d\d-\d\d)\)[^|]*\|([^|]*)\|")


def test_an_open_special_issue_in_another_table_of_an_entry_is_in_the_list_of_calls_too():
    data = json.loads((query_calls.DATA / "calls.json").read_text(encoding="utf-8"))
    day = dt.date.fromisoformat(data["as_of"])
    seen = {(c["venue"], model.title_key(c["title"])) for c in data["calls"] if c.get("venue") and c.get("deadline")}
    seen |= {(c["entry"], model.title_key(c["title"])) for c in official.open_calls(day, fit_score.JOURNALS_ROOT)[0]}
    unseen = []
    for path in fit_score.entry_files(fit_score.JOURNALS_ROOT):
        for date, said in _STATEMENT.findall(path.read_text(encoding="utf-8")):
            named = re.search(r'["“]([^"”]+)["”]', said)
            title = model.title_key(named.group(1) if named else said)
            if date > data["as_of"] and not any(entry == path.stem and (title in key or key in title) for entry, key in seen):
                unseen.append((path.stem, date, title))
    assert not unseen, "put these in the row 'Special issues?' as `1 open call: Title (1 May 2027)`"
