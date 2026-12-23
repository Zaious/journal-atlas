"""The WikiCFP parser, and the reader's Crawl-delay.

No test uses the network. The pages below are written by hand in the shape of
the site's pages; nothing in them is copied from a real announcement.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import collect_calls  # noqa: E402
import validate_calls  # noqa: E402
from cfp import fetch, match, model, publish  # noqa: E402
from cfp.sources import SOURCES, philevents, wikicfp  # noqa: E402

@pytest.fixture(autouse=True)
def _write_every_record(monkeypatch):
    """These tests are about reading and joining; the rule on what is written has test_calls_publish.py."""
    monkeypatch.setattr(publish, "written", lambda record: True)
    monkeypatch.setattr(publish, "NOT_USED", {})


TODAY = dt.date(2026, 12, 22)
HOME = "http://www.wikicfp.com"
PHIL = "https://philevents.org"


# ---------- pages written for the tests ----------


def _row(number, title, when="N/A", where="N/A", deadline="Jan 5, 2027", poster=4242, acronym="ABC 2027"):
    return (f'<tr bgcolor="#f6f6f6">\n<td rowspan="2" align="left"><a href="/cfp/servlet/event.showcfp?eventid={number}'
            f'&amp;copyownerid={poster}">{acronym}</a></td>\n<td align="left" colspan="3">{title}</td>'
            f'<td align="center" rowspan="2"><input type="checkbox" name="eventid_{number}"></td>\n</tr>\n'
            f'<tr bgcolor="#f6f6f6">\n<td align="left">{when}</td>\n<td align="left">{where}</td>\n'
            f'<td align="left">{deadline}</td>\n</tr>\n')


EXPIRED = '<tr align="center" bgcolor="#d0d0d0"><td colspan="5">Expired CFPs</td></tr>\n'


def _list(open_rows, past_rows=None):
    """`past_rows` None: the page is all open calls and the list goes on."""
    past = EXPIRED + "".join(past_rows) if past_rows is not None else ""
    return ('<html><body><table><tr align="center" bgcolor="#bbbbbb"><td> Event </td><td> When </td><td> Where </td>'
            f'<td> Deadline</td><td></td></tr>{"".join(open_rows)}{past}</table>'
            '<a href="/cfp/call?conference=x&amp;page=2">next</a></body></html>')


def _detail(number, iso, shown, link="https://call.example.org/", categories=("philosophy", "logic"), when="N/A", where="N/A"):
    cats = "&nbsp;&nbsp; ".join(f'<a href="../call?conference={c}">{c}</a>' for c in categories)
    return (f'<html><head><title>ABC 2027 : A title</title></head><body><table><tr><td>Link: <a href="{link}" target="_newtab">{link}</a>\n'
            f'</td></tr></table><table class="gglu"><tr><th>When</th><td align="center">\n {when}\n </td></tr>'
            f'<tr><th>Where</th><td align="center">{where}</td></tr>'
            '<tr><th>Submission Deadline</th><td align="center"><span xmlns:v="http://rdf.data-vocabulary.org/#" typeof="v:Event">'
            f'<span property="v:summary" content="Submission Deadline"></span><span property="v:startDate" content="{iso}T00:00:00">{shown}</span>'
            '</span></td></tr><tr><th>Notification Due</th><td align="center"><span property="v:startDate" content="2031-01-01T00:00:00">'
            'Jan 1, 2031</span></td></tr></table>'
            f'<table class="gglu"><tr><td align="center"><h5><a class="blackbold" href="/cfp/allcat"><b>Categories</b></a>&nbsp;&nbsp;&nbsp; {cats}</h5>'
            '</td></tr></table><h3>Call For Papers</h3><div class="cfp" align="left">The text of the announcement, which is never read.'
            '<br>Keynote: Ada Example<br>Write to Ada Example</div></body></html>')


CUT = "The Old Riverbank Hall of Doors, Riverto"   # as long as the site keeps: the town's name is cut
PHILOSOPHY_1 = _list([
    _row(301, "The Lantern Review - Special Issue: Slow Reasons", deadline="Jan 5, 2027", poster=11),
    _row(302, "RVB--4th Riverbank Workshop on Vagueness", when="May 6, 2027 - May 8, 2027", where=CUT,
         deadline="Jan 2, 2027 (Dec 20, 2026)", poster=12),
])  # no "Expired CFPs" row: the open calls go on to the next page
PHILOSOPHY_2 = _list(
    [_row(303, "Doors &amp; Windows: an Online Symposium", when="Mar 3, 2027", where="online (video call)", deadline="Feb 1, 2027")],
    past_rows=[_row(399, "A Call Long Past", deadline="Dec 1, 2026")])
ETHICS_1 = _list(
    [_row(302, "RVB--4th Riverbank Workshop on Vagueness", when="May 6, 2027 - May 8, 2027", where=CUT, deadline="Jan 2, 2027"),
     _row(304, "Graduate Conference in Ethics", when="Apr 9, 2027 - Apr 10, 2027", where="Riverton, RV", deadline="TBD"),
     _row(305, "Publish with us all year", when="Sep 3, 2026 - Dec 31, 2027", where="Riverton, Freedonia", deadline="Dec 31, 2027")],
    past_rows=[])

SITE = {
    HOME + "/robots.txt": (200, "User-agent: *\nDisallow: \nCrawl-delay: 7\n"),
    wikicfp.list_url("philosophy"): (200, PHILOSOPHY_1),
    wikicfp.list_url("philosophy", 2): (200, PHILOSOPHY_2),
    wikicfp.list_url("ethics"): (200, ETHICS_1),
    wikicfp.call_url("301"): (200, _detail(301, "2027-01-05", "Jan 5, 2027", link="https://lantern.example.org/calls/slow-reasons")),
    wikicfp.call_url("302"): (200, _detail(302, "2027-01-09", "Jan 9, 2027", link="https://riverbank.example.org/",
                                           when="May 6, 2027 - May 8, 2027", where="Riverbank Hall, Riverton, Freedonia")),
    wikicfp.call_url("303"): (200, _detail(303, "2027-02-01", "Feb 1, 2027", categories=("philosophy",),
                                           when="Mar 3, 2027", where="online (video call)")),
    wikicfp.call_url("304"): (200, _detail(304, "2027-03-15", "Mar 15, 2027", categories=("ethics",),
                                           when="Apr 9, 2027 - Apr 10, 2027", where="Riverton, RV")),
    wikicfp.call_url("305"): (200, _detail(305, "2027-12-31", "Dec 31, 2027", categories=("ethics",),
                                           when="Sep 3, 2026 - Dec 31, 2027", where="Riverton, Freedonia")),
}


class Web:
    def __init__(self, pages):
        self.pages, self.asked = dict(pages), []

    def __call__(self, url):
        self.asked.append(url)
        return self.pages.get(url, (404, "not found"))


def reader(pages=SITE, tmp_path=None, **kw):
    web = Web(pages)
    waits: list[float] = []
    return fetch.Fetcher(cache_dir=tmp_path, transport=web, sleep=waits.append, clock=lambda: 0.0, **kw), web, waits


@pytest.fixture(autouse=True)
def two_categories(monkeypatch):
    monkeypatch.setattr(wikicfp, "CATEGORIES", ("philosophy", "ethics"))


# ---------- the list ----------


def test_only_open_calls_are_read_and_the_poster_s_id_is_dropped():
    rows, more = wikicfp.parse_list(PHILOSOPHY_2)
    assert [r.key for r in rows] == ["303"] and not more          # 399 is under "Expired CFPs"
    rows, more = wikicfp.parse_list(PHILOSOPHY_1)
    assert [r.key for r in rows] == ["301", "302"] and more       # no such row yet: the list goes on
    assert rows[0].url == HOME + "/cfp/servlet/event.showcfp?eventid=301"
    assert all("copyownerid" not in r.url and "ABC 2027" not in r.title for r in rows)
    assert rows[1].title == "4th Riverbank Workshop on Vagueness"  # without the label the poster put in front
    assert (rows[0].site, rows[0].role) == ("wikicfp", "aggregator")


def test_a_row_without_dates_is_a_publication_call_and_one_with_dates_an_event():
    rows, _ = wikicfp.parse_list(PHILOSOPHY_1)
    assert (rows[0].listing, rows[0].event_start, rows[0].city, rows[0].mode) == ("publication", None, None, None)
    assert (rows[1].listing, rows[1].event_start, rows[1].event_end) == ("event", dt.date(2027, 5, 6), dt.date(2027, 5, 8))
    assert len(CUT) == wikicfp.WHERE_CAP
    assert (rows[1].city, rows[1].country, rows[1].mode) == (None, None, None)  # 40 characters: it may be cut, so it is not read
    assert rows[1].deadline == dt.date(2027, 1, 2)                # the date in brackets is for abstracts
    online = wikicfp.parse_list(PHILOSOPHY_2)[0][0]
    assert (online.title, online.mode, online.city, online.event_end) == ("Doors & Windows: an Online Symposium", "online", None, None)
    undated = wikicfp.parse_list(ETHICS_1)[0][1]
    assert undated.deadline is None and (undated.city, undated.country) == ("Riverton, RV", None)  # a state, not a country


@pytest.mark.parametrize("where, place", [
    ("Vilnius, Lithuania", ("Vilnius", "Lithuania", "in-person")),
    ("Cambridge, MA, USA", ("Cambridge, MA", "USA", "in-person")),
    ("Vancouver, BC", ("Vancouver, BC", None, "in-person")),
    ("Paris", ("Paris", None, "in-person")),
    ("United Kingdom", (None, "United Kingdom", "in-person")),
    ("Example University, United Kingdom", (None, "United Kingdom", "in-person")),
    ("Prague, Czechia and Online", ("Prague", "Czechia", "hybrid")),
    ("Paris & virtual", ("Paris", None, "hybrid")),
    ("Online", (None, None, "online")),
    ("online (video call)", (None, None, "online")),
    ("Hybrid, Paris, France", ("Paris", "France", "hybrid")),
    ("Lisbon, Portugal / online", (None, None, "online")),
    ("University of X, Riverton, Freedonia", ("Riverton", "Freedonia", "in-person")),
    ("5* Grand Resort, Riverton, Freedonia", ("Riverton", "Freedonia", "in-person")),
    ("5* Grand Resort and Marina, Riverton, Fr", (None, None, None)),   # 40 characters: perhaps cut
    ("Example University ● Riverton ● Freedonia", (None, None, None)),
    ("To be announced", (None, None, None)),
    ("N/A", (None, None, None)),
])
def test_place_is_read_only_when_it_is_plain(where, place):
    assert wikicfp._place(where) == place


def test_a_title_that_says_online_in_brackets_sets_the_mode():
    assert wikicfp._place("Riverton", "Memory and Doors - 10th Conference (ONLINE)") == (None, None, "online")
    assert wikicfp._place("Riverton, Freedonia", "Memory and Doors (hybrid)") == ("Riverton", "Freedonia", "hybrid")


def test_a_journal_s_new_series_is_not_a_book_series():
    assert model.classify("The Riverton Journal of the Arts. New Series - 1/2027", "publication") == "journal-call"
    assert model.classify("Doors: a volume in the Lantern Book Series", "publication") == "book"


def test_an_at_sign_in_a_title_is_written_out():
    rows, _ = wikicfp.parse_list(_list([_row(306, "4th Workshop on Doors @RIVER 2027"), _row(307, "Doors @ Riverton")], past_rows=[]))
    assert [r.title for r in rows] == ["4th Workshop on Doors at RIVER 2027", "Doors at Riverton"]


def test_an_international_journal_is_not_a_name_by_itself():
    assert match.guess_venue_name("Doors, Windows and Other Openings: An International Journal") == (
        "Doors, Windows and Other Openings: An International Journal", "journal-word")
    assert match.guess_venue_name("Doors, Windows and Other Openings: Riverton Journal of Thresholds") == (
        "Riverton Journal of Thresholds", "journal-word")


# ---------- the call's page ----------


def test_detail_fields_and_nothing_else():
    detail = wikicfp.parse_detail(SITE[wikicfp.call_url("302")][1])
    assert detail == {"deadline": dt.date(2027, 1, 9), "submission": dt.date(2027, 1, 9), "topics": ["philosophy", "logic"], "official_url": "https://riverbank.example.org/",
                      "event_start": dt.date(2027, 5, 6), "event_end": dt.date(2027, 5, 8), "where": "Riverbank Hall, Riverton, Freedonia"}
    assert wikicfp.parse_detail(SITE[wikicfp.call_url("301")][1]) == {
        "deadline": dt.date(2027, 1, 5), "submission": dt.date(2027, 1, 5), "topics": ["philosophy", "logic"], "official_url": "https://lantern.example.org/calls/slow-reasons"}
    text = json.dumps(detail, default=str)
    assert "Ada Example" not in text and "never read" not in text and "2031" not in text


# ---------- reading the site ----------


def test_read_stops_at_the_expired_part_and_returns_a_call_once():
    f, web, _ = reader()
    report: dict = {}
    rows = list(wikicfp.read(f, TODAY, report=report))
    assert [r.key for r in rows] == ["301", "302", "303", "304"]  # 302 is in both categories; 305 contradicts itself
    assert report == {"philosophy": {"listed": None, "read": 3, "pages_not_read": 0, "set_aside": 0},
                      "ethics": {"listed": None, "read": 2, "pages_not_read": 0, "set_aside": 1}}
    by = {r.key: r for r in rows}
    assert by["302"].deadline == dt.date(2027, 1, 9)              # the call's page is believed over the list
    assert by["302"].topics == ["philosophy", "logic"] and by["302"].official_url == "https://riverbank.example.org/"
    assert (by["302"].city, by["302"].country) == ("Riverton", "Freedonia")  # the call's page, where it is plain
    assert by["304"].deadline == dt.date(2027, 3, 15)             # "TBD" on the list
    assert wikicfp.list_url("philosophy", 3) not in web.asked and wikicfp.list_url("ethics", 2) not in web.asked
    assert not any("copyownerid" in url for url in web.asked)


def test_read_without_details_asks_only_for_the_lists():
    f, web, _ = reader()
    rows = list(wikicfp.read(f, TODAY, details=False))
    assert len(rows) == 4 and not any("event.showcfp" in url for url in web.asked)
    assert {r.key: r.topics for r in rows}["304"] == ["ethics"]   # the category it was listed under


def test_one_missing_page_keeps_the_row_and_a_refusal_stops_the_site():
    pages = {k: v for k, v in SITE.items() if not k.endswith("=303")}
    report: dict = {}
    assert len(list(wikicfp.read(reader(pages)[0], TODAY, report=report))) == 4 and report["philosophy"]["pages_not_read"] == 1
    refused = dict(SITE)
    refused[wikicfp.list_url("ethics")] = (403, "Forbidden")
    with pytest.raises(fetch.Refused):
        list(wikicfp.read(reader(refused)[0], TODAY))


def test_the_site_s_crawl_delay_is_kept_when_it_is_longer():
    f, web, waits = reader()
    f.get(wikicfp.list_url("philosophy"))
    f.get(wikicfp.list_url("ethics"))
    assert waits == [7.0, 7.0]                                    # robots.txt asks for 7; the reader's own pause is 5
    f, _, waits = reader({**SITE, HOME + "/robots.txt": (200, "User-agent: *\nCrawl-delay: 1\n")})
    f.get(wikicfp.list_url("philosophy"))
    assert waits == [fetch.DEFAULT_DELAY]                         # never shorter than the reader's own


# ---------- through the command, beside the first site ----------


def _phil_row(number, day, month, title, year):
    return (f"<div class='event'><div class='calendar'><span class=\"date\">{day}</span><span class=\"month\">{month}</span>"
            f"<span class='year'>{year}</span></div><div class='details'><div class='title'><a href='/event/show/{number}' >{title}</a></div>"
            "<div class='host'><a href='/search/host/1'>University of Somewhere</a></div>"
            "<div class='topics'>Topics: <a class='topic' href='/search/topic/1'>Logic</a></div></div></div><div class='clear'></div>")


PHIL_SITE = {
    PHIL + "/robots.txt": (200, "User-agent: *\nDisallow: /ajax/\n"),
    PHIL + "/publicationCfps": (200, "<html><body><input id='numberOfMatchedEvents' value='0' /></body></html>"),
    PHIL + "/conferenceCfps": (200, "<html><body><input id='numberOfMatchedEvents' value='1' />"
                               + _phil_row(201, 9, "Jan", "CFP: 4th Riverbank Workshop on Vagueness", 2027) + "</body></html>"),
    PHIL + "/event/show/201": (200, "<html><body><p>Submission deadline:  January 9, 2027</p></body></html>"),
}


def _run(tmp_path, monkeypatch, pages, sites):
    journals = tmp_path / "journals"
    (journals / "philosophy").mkdir(parents=True, exist_ok=True)
    web = Web(pages)
    real = fetch.Fetcher
    monkeypatch.setattr(fetch, "Fetcher", lambda **kw: real(transport=web, sleep=lambda s: None, **kw))
    monkeypatch.setattr(collect_calls, "SOURCES", sites)
    monkeypatch.setattr(validate_calls, "SOURCES", sites)
    data = tmp_path / "calls"
    assert collect_calls.main(["--dir", str(data), "--journals", str(journals), "--cache-dir", str(tmp_path / "cache"),
                               "--today", "2026-12-22"]) == 0
    return data, journals, lambda name: json.loads((data / name).read_text(encoding="utf-8"))


def test_both_parsers_are_listed():
    assert SOURCES["wikicfp"] is wikicfp and SOURCES["philevents"] is philevents


def test_one_call_on_two_sites_is_one_record_with_both_addresses(tmp_path, monkeypatch):
    data, journals, load = _run(tmp_path, monkeypatch, {**SITE, **PHIL_SITE}, {"philevents": philevents, "wikicfp": wikicfp})
    calls = load("calls.json")["calls"]
    assert len(calls) == 4                                        # five listings, one call seen on both sites
    workshop = next(c for c in calls if "Riverbank" in c["title"])
    assert sorted(s["url"] for s in workshop["sources"]) == [HOME + "/cfp/servlet/event.showcfp?eventid=302", PHIL + "/event/show/201"]
    assert workshop["official_url"] == "https://riverbank.example.org/"
    text = (data / "calls.json").read_text(encoding="utf-8")
    assert "Ada Example" not in text and "never read" not in text and "copyownerid" not in text
    sites = {s["site"]: s for s in load("sources.json")["sources"]}
    assert sites["wikicfp"]["home"] == HOME and sites["wikicfp"]["status"] == "read"
    assert sites["wikicfp"]["lists"]["ethics"]["set_aside"] == 1
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures == 0, lines


def test_an_http_address_is_accepted_only_on_a_site_that_answers_on_http(tmp_path, monkeypatch):
    data, journals, load = _run(tmp_path, monkeypatch, SITE, {"wikicfp": wikicfp})
    assert validate_calls.validate(data, journals, TODAY)[0] == 0
    content = load("calls.json")
    content["calls"][0]["sources"][0]["url"] = "http://elsewhere.example.org/cfp/1"
    (data / "calls.json").write_text(json.dumps(content), encoding="utf-8")
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures >= 1 and any("must be an https address" in line for line in lines), lines


@pytest.mark.parametrize("abstract, deadline", [
    ("2027-01-10", dt.date(2027, 1, 10)),   # due before the paper: the first date an author has to meet
    ("2027-03-10", dt.date(2027, 2, 1)),    # due after the paper: not taken
    (None, dt.date(2027, 2, 1)),
])
def test_the_deadline_is_the_first_one_an_author_has_to_meet(abstract, deadline):
    def row(label, day):
        return f'<tr><th>{label}</th><td><span property="v:startDate" content="{day}T00:00:00">x</span></td></tr>'
    page = (row("Abstract Registration Due", abstract) if abstract else "") + row("Submission Deadline", "2027-02-01")
    detail = wikicfp.parse_detail(page)
    assert (detail["deadline"], detail["submission"]) == (deadline, dt.date(2027, 2, 1))
