"""The calls-for-papers dataset: the reader, the PhilEvents parser, the
same-call rule, the link to entries, the command and the validator.

No test uses the network. The pages below are written by hand in the shape of
the site's pages; nothing in them is copied from a real announcement.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import types
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import collect_calls  # noqa: E402
import validate_calls  # noqa: E402
from cfp import fetch, match, model, publish  # noqa: E402
from cfp.model import Listing  # noqa: E402
from cfp.sources import philevents  # noqa: E402

@pytest.fixture(autouse=True)
def _write_every_record(monkeypatch):
    """These tests are about reading and joining; the rule on what is written has test_calls_publish.py."""
    monkeypatch.setattr(publish, "written", lambda record: True)
    monkeypatch.setattr(publish, "NOT_USED", {})


TODAY = dt.date(2026, 12, 22)
HOME = "https://philevents.org"

# ---------- pages written for the tests ----------


def _row(number, day, month, title, year=None, host=None, badge=None, series=None, topics=("Epistemology",)):
    year_span = f"<span class='year'>{year}</span>" if year else ""
    host_div = ""
    if host:
        badge_span = f"<span style='color: white;'><i class='fa fa-wifi'></i>{badge}</span>" if badge else ""
        host_div = f"<div class='host'>{badge_span}<a href='/search/host/1' title='More events at this venue' >{host}</a></div>"
    series_div = (f"<div class='series'><a href='/search/index?series=x' title='More events in this series' >{series}</a></div>"
                  if series else "")
    topic_links = ", ".join(f"<a class='topic' href='/search/topic/1' title='More events in {t}' >{t}</a>" for t in topics)
    return (f"<div class='event' style=''><div class='calendar'><div><span class='day'></span>"
            f"<span class=\"date\">{day}</span><span class=\"month\">{month}</span>{year_span}</div></div>"
            f"<div class='details' style=''><div class='title'><a href='/event/show/{number}' >{title}</a></div>"
            f"{host_div}{series_div}<div class='topics'>Topics: {topic_links}</div></div></div><div class='clear'></div>")


def _list_page(rows, total, pages=()):
    steps = "".join(f'<a href="{href}" class="step">{n + 2}</a>' for n, href in enumerate(pages))
    return (f"<html><body><input id='numberOfMatchedEvents' type='hidden' value='{total}' /><div class='events'>"
            f"{''.join(rows)}</div><div class='pagination'><span class=\"currentStep\">1</span>{steps}</div>"
            "<a class='topic' href='/x'>Not a row</a></body></html>")


PUB_1 = _list_page([
    _row(101, 30, "Dec", "CFP: Maps of Doubt - A Special Issue of Test Journal of Philosophy"),
    _row(102, 5, "Jan", "CFP: Call for Papers | Lantern Review Special Issue: &ldquo;Slow Reasons&rdquo;", year=2027,
         topics=("Metaphysics", "Aesthetics")),
], total=3, pages=["/publicationCfps?hits=3&amp;offset=50&amp;max=50"])
PUB_2 = _list_page([_row(103, 9, "Feb", "CFP: Essays on Borrowed Time, edited by Ada Example", year=2027, topics=())], total=3)
CONF_1 = _list_page([
    _row(201, 31, "Dec", "CFP: 4th Riverbank Workshop on Vagueness", host="Department of Philosophy, University of Somewhere",
         badge="Hybrid", series="Riverbank Workshop"),
    _row(202, 14, "Jan", "CFP: Example Graduate Conference 2027", year=2027, host="Example University"),
], total=2)


def _detail(deadline, dates="", venue="", website=None, owner="Ada Example"):
    site = f"&sprop=website:{website}" if website else ""
    return (f"<html><body><h1 itemprop=\"name\">A title</h1><div class=\"timeInfo\"><p>Submission deadline:  {deadline}</p>{dates}</div>"
            f"{venue}<div class=\"smallFont\" itemprop=\"description\"><p>The text of the announcement, which is never read.</p></div>"
            f"<a href=\"https://www.google.com/calendar/event?action=TEMPLATE&text=A title&dates=20270101/20270102{site}"
            f"&location=Somewhere&details={HOME}/event/show/1\">Add to Google Calendar</a>"
            f"<h2>Contacting: {owner}</h2></body></html>")


DETAILS = {
    101: _detail("December 30, 2026"),
    102: _detail("January 5, 2027", website="https://lantern.example.org/calls/slow-reasons?a=1&amp;b=2"),
    103: _detail("February 9, 2027"),
    201: _detail("January 2, 2027",
                 dates="<p>Conference date(s):<br /> May 6, 2027 -  May 8, 2027</p>",
                 venue="<h2>Conference Venue:</h2><p> Department of Philosophy, University of Somewhere <br /> Riverton, Freedonia </p>",
                 website="https://riverbank.example.org/"),
    202: _detail("January 14, 2027", dates="<p>Conference date(s):<br /> April 3, 2027</p>"),
}
SITE = {
    HOME + "/robots.txt": (200, "User-agent: *\nDisallow: /ajax/\n"),
    HOME + "/publicationCfps": (200, PUB_1),
    HOME + "/publicationCfps?hits=3&offset=50&max=50": (200, PUB_2),
    HOME + "/conferenceCfps": (200, CONF_1),
    **{f"{HOME}/event/show/{n}": (200, page) for n, page in DETAILS.items()},
}


class Web:
    """A transport that serves the pages above and counts what is asked."""

    def __init__(self, pages):
        self.pages, self.asked = dict(pages), []

    def __call__(self, url):
        self.asked.append(url)
        return self.pages.get(url, (404, "not found"))


def reader(pages=SITE, tmp_path=None, **kw):
    web = Web(pages)
    waits: list[float] = []
    f = fetch.Fetcher(cache_dir=tmp_path, transport=web, sleep=waits.append, clock=lambda: 0.0, **kw)
    return f, web, waits


# ---------- the reader ----------


def test_user_agent_names_no_person():
    assert "@" not in fetch.USER_AGENT and " " not in fetch.USER_AGENT and "http" not in fetch.USER_AGENT


def test_reader_waits_between_requests_and_never_below_the_floor():
    f, web, waits = reader(delay=0.0)
    assert f.delay == fetch.MIN_DELAY
    f.get(HOME + "/publicationCfps")
    f.get(HOME + "/conferenceCfps")
    assert len(web.asked) == 3  # robots.txt and two pages
    assert waits == [fetch.MIN_DELAY, fetch.MIN_DELAY]


def test_reader_obeys_robots():
    f, web, _ = reader()
    with pytest.raises(fetch.Refused, match="robots"):
        f.get(HOME + "/ajax/searchCity")
    assert web.asked == [HOME + "/robots.txt"]


@pytest.mark.parametrize("answer", [
    (403, "Forbidden"),
    (429, "slow down"),
    (200, "<html><head><title>Just a moment...</title></head><body></body></html>"),
    (503, "<html><script src='/cdn-cgi/challenge-platform/h/b/orchestrate'></script></html>"),
])
def test_a_refusal_is_final(answer):
    f, web, _ = reader({HOME + "/robots.txt": (404, ""), HOME + "/publicationCfps": answer})
    with pytest.raises(fetch.Refused):
        f.get(HOME + "/publicationCfps")
    assert web.asked.count(HOME + "/publicationCfps") == 1  # asked once, not again


@pytest.mark.parametrize("path, allowed", [
    ("/journal/1/collections?filter=Open", True), ("/journal/1/figures", False), ("/other", False), ("/", True), ("/about/x", True),
])
def test_robots_wildcards_and_the_longest_rule(path, allowed):
    rules = ("User-agent: *\nDisallow: /\nAllow: /$\nAllow: /about\nAllow: /journal*\nDisallow: /journal/*/figures\n"
             "\nUser-agent: OtherBot\nDisallow: /\n")
    assert fetch.robots_allow(rules, "https://example.org" + path) is allowed


def test_robots_rules_that_name_this_reader_come_first():
    rules = f"User-agent: *\nAllow: /\n\nUser-agent: OtherBot\nUser-agent: {fetch.USER_AGENT.split('/')[0]}\nDisallow: /\n"
    assert not fetch.robots_allow(rules, "https://example.org/a")


def test_a_refused_robots_file_closes_the_site():
    f, web, _ = reader({HOME + "/robots.txt": (403, "Forbidden")})
    with pytest.raises(fetch.Refused):
        f.get(HOME + "/publicationCfps")
    assert web.asked == [HOME + "/robots.txt"]


def test_a_missing_page_is_an_error_not_a_refusal():
    f, _, _ = reader()
    with pytest.raises(fetch.FetchError):
        f.get(HOME + "/event/show/999")


def test_a_page_about_captchas_is_not_a_challenge():
    assert not fetch.looks_like_challenge("<html><head><title>Workshop on robots</title></head><body>captcha, access denied</body></html>")


def test_cache_and_offline(tmp_path):
    f, web, _ = reader(tmp_path=tmp_path)
    first = f.get(HOME + "/publicationCfps")
    assert f.get(HOME + "/publicationCfps") == first and web.asked.count(HOME + "/publicationCfps") == 1
    assert f.get(HOME + "/publicationCfps", max_age_days=0) == first and web.asked.count(HOME + "/publicationCfps") == 2
    offline, web2, _ = reader(tmp_path=tmp_path, offline=True)
    assert offline.get(HOME + "/publicationCfps") == first and web2.asked == []
    with pytest.raises(fetch.FetchError):
        offline.get(HOME + "/conferenceCfps")


# ---------- the PhilEvents parser ----------


def test_list_rows():
    rows, total, pages = philevents.parse_list(PUB_1, "publication", TODAY)
    assert total == 3 and pages == ["/publicationCfps?hits=3&offset=50&max=50"]
    assert [r.key for r in rows] == ["101", "102"]
    assert rows[0].url == HOME + "/event/show/101" and rows[0].role == "aggregator"
    assert rows[0].deadline == dt.date(2026, 12, 30)  # no year on the row: the year of the read
    assert rows[1].deadline == dt.date(2027, 1, 5)    # the row says 2027
    assert rows[1].title == "CFP: Call for Papers | Lantern Review Special Issue: \u201cSlow Reasons\u201d"
    assert rows[1].topics == ["Metaphysics", "Aesthetics"] and rows[0].organizer is None


def test_event_rows_have_host_mode_and_series():
    rows, _, _ = philevents.parse_list(CONF_1, "event", TODAY)
    assert rows[0].organizer == "Department of Philosophy, University of Somewhere"
    assert rows[0].mode == "hybrid" and rows[0].series == "Riverbank Workshop"
    assert rows[1].mode == "in-person" and rows[1].series is None


def test_detail_fields_and_nothing_else():
    detail = philevents.parse_detail(DETAILS[201])
    assert detail == {"deadline": dt.date(2027, 1, 2), "event_start": dt.date(2027, 5, 6), "event_end": dt.date(2027, 5, 8),
                      "city": "Riverton", "country": "Freedonia", "official_url": "https://riverbank.example.org/"}
    assert philevents.parse_detail(DETAILS[102])["official_url"] == "https://lantern.example.org/calls/slow-reasons?a=1&b=2"
    assert philevents.parse_detail(DETAILS[202])["event_end"] is None
    assert "Ada Example" not in json.dumps(philevents.parse_detail(DETAILS[101]), default=str)


def test_read_follows_the_list_and_takes_the_year_from_the_page():
    f, web, _ = reader()
    report: dict = {}
    rows = list(philevents.read(f, TODAY, report=report))
    assert [r.key for r in rows] == ["101", "102", "103", "201", "202"]
    assert report == {"publication": {"listed": 3, "read": 3, "pages_not_read": 0},
                      "event": {"listed": 2, "read": 2, "pages_not_read": 0}}
    by = {r.key: r for r in rows}
    assert by["201"].deadline == dt.date(2027, 1, 2)  # the list said 31 Dec; the call's page is believed
    assert (by["201"].city, by["201"].country, by["201"].official_url) == ("Riverton", "Freedonia", "https://riverbank.example.org/")
    assert not any("/ajax/" in url for url in web.asked)


def test_read_without_details_asks_only_for_the_lists():
    f, web, _ = reader()
    assert len(list(philevents.read(f, TODAY, details=False))) == 5
    assert not any("/event/show/" in url for url in web.asked)


def test_a_run_from_the_cache_keeps_the_day_each_page_was_read(tmp_path):
    lists, page = dt.datetime(2026, 12, 20, 12, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 21, 12, tzinfo=dt.timezone.utc)
    now = [lists]
    first, _, _ = reader(tmp_path=tmp_path, now=lambda: now[0])
    for url in SITE:
        now[0] = page if "/event/show/" in url else lists
        first.get(url)
    offline, web, _ = reader(tmp_path=tmp_path, offline=True, now=lambda: page + dt.timedelta(days=5))
    data = model.Dataset()
    (row,) = collect_calls.read_sites(data, ["philevents"], offline, dt.date(2026, 12, 26), True, [])
    assert row["read"] == "2026-12-20" and web.asked == []
    assert {s["read"] for r in data.records for s in r["sources"]} == {"2026-12-21"}


def test_one_missing_page_keeps_the_row_and_a_refusal_stops_the_site():
    pages = {k: v for k, v in SITE.items() if not k.endswith("/103")}
    report: dict = {}
    rows = list(philevents.read(reader(pages)[0], TODAY, report=report))
    assert len(rows) == 5 and report["publication"]["pages_not_read"] == 1
    refused = dict(SITE)
    refused[HOME + "/event/show/102"] = (403, "Forbidden")
    with pytest.raises(fetch.Refused):
        list(philevents.read(reader(refused)[0], TODAY))


# ---------- titles and kinds ----------


@pytest.mark.parametrize("raw, clean", [
    ("CFP: CFP: Formal Things Workshop (FTW)", "Formal Things Workshop (FTW)"),
    ("CFP Deadline Extended: Special Issue on Doors", "Special Issue on Doors"),
    ("CFP: FINAL CALL \u2014 Lantern Review: Slow Reasons", "Lantern Review: Slow Reasons"),
    ("CFP: Call for Papers | Lantern Review Special Issue", "Lantern Review Special Issue"),
    ("Call for submissions for an edited volume on Doors", "Call for submissions for an edited volume on Doors"),
    ("CFP: Essays on Borrowed Time, edited by Ada Example", "Essays on Borrowed Time"),
    ("CFP: Borrowed Time Edited by  Ada Example (Here) & Ben Sample (There)", "Borrowed Time"),
    ("CFP: Old Questions, New Answers_CfP", "Old Questions, New Answers"),
    ("CFP: Https://www.example.org/en/doors-xxxvii-1-2027-a-cura-di-ada-example/", "Untitled call"),
])
def test_clean_title(raw, clean):
    assert model.clean_title(raw) == clean


def test_extension_is_read_from_the_title():
    assert model.says_extended("CFP Deadline Extended: Special Issue on Doors")
    assert not model.says_extended("CFP: The Extended Mind Revisited")


@pytest.mark.parametrize("title, listing, kind", [
    ("Maps of Doubt - A Special Issue of Test Journal of Philosophy", "publication", "special-issue"),
    ("Scientific Maps [SI, Lantern Review]", "publication", "special-issue"),
    ("Si no ahora, cuando", "publication", "publication"),
    ("Lantern Review Topical Collection: Doors", "publication", "special-issue"),
    ("Riverton Essay Prize 2027", "publication", "prize"),
    ("Riverton Summer School 2027 (Call for Applications)", "publication", "summer-school"),
    ("Call for submissions for an edited volume on Doors", "publication", "book"),
    ("Riverton Yearbook of Philosophy", "publication", "journal-call"),
    ("Riverton Press's 'Doors and Windows' series", "publication", "book"),
    ("Riverton Lecture Series", "event", "conference"),
    ("The Aesthetics of Doors", "publication", "publication"),
    ("4th Riverbank Workshop on Vagueness", "event", "workshop"),
    ("Doors and Windows", "event", "conference"),
    ("Special Issues in Logic: a conference", "event", "conference"),
])
def test_classify(title, listing, kind):
    assert model.classify(title, listing) == kind


# ---------- one call, one record ----------


def L(url="https://agg.example.org/1", title="CFP: Doors and Windows in Logic", deadline=dt.date(2027, 1, 10), **kw):
    kw.setdefault("site", "philevents")
    kw.setdefault("role", "aggregator")
    kw.setdefault("key", url.rsplit("/", 1)[-1])
    kw.setdefault("listing", "event")
    return Listing(url=url, title=title, deadline=deadline, **kw)


def test_an_extended_deadline_updates_the_same_record():
    ds = model.Dataset()
    ds.add(L(), TODAY)
    ds.add(L(deadline=dt.date(2027, 1, 31)), TODAY + dt.timedelta(days=7))
    (record,) = ds.finish(TODAY + dt.timedelta(days=7))
    assert record["deadline"] == "2027-01-31" and record["extended"] is True
    assert record["previous_deadlines"] == [{"deadline": "2027-01-10", "replaced": "2026-12-29"}]
    assert record["sources"][0]["first_seen"] == "2026-12-22" and record["sources"][0]["read"] == "2026-12-29"
    assert ds.stats["seen_again"] == 1 and ds.stats["deadline_changed"] == 1


def test_two_lists_that_disagree_give_the_earliest_date_still_to_come_whichever_is_read_last():
    early, late = dt.date(2027, 1, 17), dt.date(2027, 1, 18)
    for first, second in ((early, late), (late, early)):
        ds = model.Dataset()
        ds.add(L(deadline=first), TODAY)
        ds.add(L(url="https://other.example.org/9", site="upenn", deadline=second), TODAY + dt.timedelta(days=1))
        (record,) = ds.records
        assert record["deadline"] == "2027-01-17" and not record["extended"]
        assert {s["deadline"] for s in record["sources"]} == {"2027-01-17", "2027-01-18"}
    ds.add(L(deadline=dt.date(2027, 2, 18)), dt.date(2027, 1, 19))      # one list has the extension, the other the date that has passed
    assert ds.records[0]["deadline"] == "2027-02-18"


FIX = {"url": "https://agg.example.org/1", "deadline": "2027-01-04", "deadline_was": "2027-05-21"}


@pytest.mark.parametrize("more, gives, read_as", [({}, "2027-05-21", "2027-01-04"), ({"gives": "2027-01-15"}, "2027-01-15", "2027-01-04")])
def test_a_reviewed_date_applies_to_the_file_and_to_every_later_read(more, gives, read_as):
    ds = model.Dataset()
    ds.add(L(deadline=dt.date(2027, 5, 21)), TODAY)
    again = model.Dataset(ds.records, corrections=[{**FIX, **more, "submit": "paper"}])
    for step in (lambda: again.correct(TODAY), lambda: again.add(L(deadline=dt.date(2027, 5, 21)), TODAY), lambda: again.correct(TODAY)):
        step()
        (record,) = again.finish(TODAY)
        assert (record["deadline"], record["submit"], record["extended"]) == ("2027-01-04", "paper", False)
        assert (record["sources"][0]["deadline"], record["sources"][0]["read_as"]) == (gives, read_as)
        assert "previous_deadlines" not in record      # the source did not move: it was misread
    ds = model.Dataset([], corrections=[{**FIX, **more}])
    ds.add(L(deadline=dt.date(2027, 5, 21)), TODAY)
    assert "previous_deadlines" not in ds.records[0]
    again.add(L(deadline=dt.date(2027, 6, 1)), TODAY)  # the source changes its date: the correction has ended
    assert again.records[0]["deadline"] == "2027-06-01" and "read_as" not in again.records[0]["sources"][0]


@pytest.mark.parametrize("more, submit, dates", [
    ({"submit": "abstract"}, "abstract", [("2027-01-04", "abstract")]),
    ({"paper": "2027-03-01"}, "paper", [("2027-01-04", "abstract"), ("2027-03-01", "paper")]),
])
def test_a_reviewed_date_says_what_is_due_on_it(more, submit, dates):
    ds = model.Dataset([], corrections=[{**FIX, **more}])
    ds.add(L(deadline=dt.date(2027, 5, 21)), TODAY)
    ds.correct(TODAY)
    assert ds.records[0]["submit"] == submit and [(d["date"], d["for"]) for d in ds.records[0]["dates"]] == dates


def test_a_reviewed_extension_says_so():
    ds = model.Dataset([], corrections=[{**FIX, "deadline": "2027-05-25", "extended": True}])
    assert ds.add(L(deadline=dt.date(2027, 5, 21)), TODAY)["extended"] is True


def test_a_call_on_hold_has_no_date_until_somebody_reads_one():
    held = dict(deadline=None, gives=dt.date(2027, 5, 21), held="The field shows the day of the event.")
    ds = model.Dataset()
    ds.add(L(**held), TODAY)
    (record,) = ds.finish(TODAY)
    assert (record["deadline"], record["status"], record["note"]) == (None, "undated", "The field shows the day of the event.")
    assert (record["sources"][0]["deadline"], record["sources"][0]["read_as"]) == ("2027-05-21", None)
    again = model.Dataset(ds.records, corrections=[FIX])
    again.correct(TODAY)
    (record,) = again.finish(TODAY)
    assert (record["deadline"], record["status"]) == ("2027-01-04", "open") and "note" not in record


def test_a_field_changed_to_the_day_of_the_event_does_not_replace_a_date_that_the_text_still_names():
    ds = model.Dataset()
    ds.add(L(deadline=dt.date(2027, 2, 1), event_start=dt.date(2027, 5, 21)), TODAY)
    held = dict(deadline=None, gives=dt.date(2027, 5, 21), held="The field shows the day of the event.", event_start=dt.date(2027, 5, 21))
    record = ds.add(L(**held, stated=[dt.date(2027, 2, 1), dt.date(2027, 2, 2)]), TODAY)
    assert record["deadline"] == "2027-02-01" and "note" not in record and not record["extended"]
    assert ds.add(L(**held, stated=[dt.date(2027, 3, 1)]), TODAY)["deadline"] is None      # the text has another date now


def test_a_deadline_moved_earlier_is_recorded_but_is_no_extension():
    ds = model.Dataset()
    ds.add(L(), TODAY)
    ds.add(L(deadline=dt.date(2027, 1, 3)), TODAY)
    (record,) = ds.finish(TODAY)
    assert record["deadline"] == "2027-01-03" and record["extended"] is False and len(record["previous_deadlines"]) == 1


def test_two_sites_one_call_keeps_both_addresses_and_believes_the_organizer():
    ds = model.Dataset()
    ds.add(L(organizer="University of Somewhere", official_url="https://doors.example.org/"), TODAY)
    ds.add(L(url="https://doors.example.org/cfp", site="doors", role="organizer", title="Doors and Windows in Logic",
             deadline=dt.date(2027, 1, 17), organizer="Department of Philosophy, University of Somewhere"), TODAY)
    (record,) = ds.finish(TODAY)
    assert [s["url"] for s in record["sources"]] == ["https://agg.example.org/1", "https://doors.example.org/cfp"]
    assert record["deadline"] == "2027-01-17"                      # the organizer's page, not the aggregator's row
    assert record["official_url"] == "https://doors.example.org/cfp"
    assert record["organizer"] == "Department of Philosophy, University of Somewhere"
    assert ds.stats["joined"] == 1
    # The aggregator is read again and still shows the old date: the organizer is still believed.
    ds.add(L(organizer="University of Somewhere"), TODAY + dt.timedelta(days=1))
    assert ds.records[0]["deadline"] == "2027-01-17" and len(ds.records) == 1


def test_the_title_stays_the_first_source_s_until_a_better_source_is_read():
    same = [["https://agg.example.org/1", "https://agg.example.org/2"]]
    ds = model.Dataset(same=same)
    ds.add(L(), TODAY)
    ds.add(L(url="https://agg.example.org/2", title="CFP: https://doors.example.org/cfp-by-ada-example"), TODAY)
    assert len(ds.records) == 1 and ds.records[0]["title"] == "Doors and Windows in Logic"
    ds.add(L(title="CFP: Doors and Windows in Modal Logic"), TODAY)  # the first source changed its title
    assert ds.records[0]["title"] == "Doors and Windows in Modal Logic"
    two = model.Dataset()
    two.add(L(url="https://agg.example.org/3", title="CFP: https://a.example.org/x"), TODAY)
    two.add(L(url="https://agg.example.org/4", title="CFP: https://b.example.org/y"), TODAY)
    assert len(two.records) == 2  # two rows without a title are not one call


def test_the_call_s_own_address():
    ds = model.Dataset()
    ds.add(L(official_url="https://www.example.org/j/x?srsltid=AbC123&utm_source=list&contents=about#calls"), TODAY)
    assert ds.records[0]["official_url"] == "https://www.example.org/j/x?contents=about#calls"  # no tracking parameters
    ds.add(L(url="https://agg.example.org/2", title="CFP: Another call", official_url="https://agg.example.org/3"), TODAY)
    assert ds.records[1]["official_url"] is None  # the aggregator's own page is not the call's page


def test_what_keeps_two_calls_apart():
    ds = model.Dataset()
    ds.add(L(organizer="University of Somewhere"), TODAY)
    ds.add(L(url="https://agg.example.org/2", organizer="Example University"), TODAY)             # another organizer
    ds.add(L(url="https://agg.example.org/3", deadline=dt.date(2027, 9, 1)), TODAY)               # next year's round
    ds.add(L(url="https://agg.example.org/4", title="CFP: Doors and Windows in Ethics"), TODAY)   # another title
    assert len(ds.records) == 4


def test_a_bare_title_joins_only_on_a_shared_name():
    ds = model.Dataset()
    ds.add(L(title="CFP: Call for Papers", listing="publication"), TODAY)
    ds.add(L(url="https://agg.example.org/2", title="Call for papers", listing="publication"), TODAY)
    assert len(ds.records) == 2
    ds = model.Dataset()
    ds.add(L(title="CFP: Lantern", listing="publication", venue_name="Lantern Review"), TODAY)
    ds.add(L(url="https://pub.example.org/2", role="publisher", title="Lantern", listing="publication",
             venue_name="Lantern Review"), TODAY)
    assert len(ds.records) == 1 and ds.records[0]["sources"][1]["venue_name"] == "Lantern Review"


def test_the_calls_own_page_joins_the_listing_that_links_to_it():
    page = "https://publisher.example.org/collections/doors"
    listed = L(title="Lantern Review Topical Collection: Doors", official_url=page + "?utm_source=list", deadline=dt.date(2027, 1, 15))
    own = L(url=page, site="publisher", role="publisher", title="Doors", official_url=page, deadline=dt.date(2027, 4, 15))
    for first, second in ((listed, own), (own, listed)):
        ds = model.Dataset()
        ds.add(first, TODAY)
        ds.add(second, TODAY)
        (record,) = ds.records
        assert record["deadline"] == "2027-04-15" and record["official_url"] == page and record["title"] == "Doors"
    ds = model.Dataset()        # two lists that give the same address may mean two rounds or two tracks of it
    ds.add(listed, TODAY)
    ds.add(L(url="https://other.example.org/9", site="upenn", title="Windows", official_url=page, deadline=dt.date(2027, 4, 15)), TODAY)
    assert len(ds.records) == 2


def test_a_reviewer_can_join_two_addresses():
    same = [["https://agg.example.org/1", "https://agg.example.org/2"]]
    ds = model.Dataset(same=same)
    ds.add(L(), TODAY)
    ds.add(L(url="https://agg.example.org/2", title="CFP: Call for Papers: Doors and Windows in Logic (Riverton, 2027)"), TODAY)
    assert len(ds.records) == 1 and len(ds.records[0]["sources"]) == 2


def test_records_already_written_are_joined_when_a_reviewer_says_so():
    ds = model.Dataset()
    ds.add(L(topics=["Logic"]), TODAY)
    ds.add(L(url="https://agg.example.org/2", title="CFP: Doors and Windows in Logic (Riverton)", topics=["Metaphysics"],
             official_url="https://doors.example.org/"), TODAY)
    assert len(ds.records) == 2
    again = model.Dataset(ds.records, same=[["https://agg.example.org/1", "https://agg.example.org/2"]])
    (record,) = again.finish(TODAY)
    assert record["id"] == "philevents-1" and record["title"] == "Doors and Windows in Logic"
    assert [s["url"] for s in record["sources"]] == ["https://agg.example.org/1", "https://agg.example.org/2"]
    assert record["topics"] == ["Logic", "Metaphysics"] and record["official_url"] == "https://doors.example.org/"
    again.add(L(url="https://agg.example.org/2", title="CFP: Doors and Windows in Logic (Riverton)"), TODAY)
    assert len(again.records) == 1


def test_an_expired_call_is_kept_and_marked():
    ds = model.Dataset()
    ds.add(L(), TODAY)
    ds.add(L(url="https://agg.example.org/2", title="CFP: Undated things", deadline=None), TODAY)
    records = ds.finish(dt.date(2027, 2, 1))
    assert [r["status"] for r in records] == ["expired", "undated"]


# ---------- which entry, which candidate ----------


@pytest.fixture()
def journals(tmp_path):
    root = tmp_path / "journals"
    for folder, slug, title, abbreviation in [
        ("philosophy", "mind", "Mind", ""),
        ("philosophy", "lantern-review", "Lantern Review: An International Journal of Slow Thought", "LR"),
        ("philosophy", "the-journal-of-philosophy", "The Journal of Philosophy", ""),
        ("philosophy", "test-journal-of-philosophy", "Test Journal of Philosophy (TJP)", ""),
        ("philosophy", "ethics-policy-and-environment", "Ethics, Policy & Environment", ""),
        ("philosophy", "philosophical-perspectives", "Philosophical Perspectives", ""),
        ("conferences/logic", "riverbank-workshop", "Riverbank Workshop (RW)", ""),
    ]:
        path = root / folder / f"{slug}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {title}\n\n| **Abbreviation** | {abbreviation} |\n", encoding="utf-8")
    return root


@pytest.mark.parametrize("title, slug, rule", [
    ("Maps of Doubt - A Special Issue of Test Journal of Philosophy", "test-journal-of-philosophy", "marker"),
    ("Special Issue of Test Journal of Philosophy on Maps", "test-journal-of-philosophy", "marker"),
    ("Maps: A Special Issue of The Journal of Philosophy", "the-journal-of-philosophy", "marker"),
    ("The Journal of Philosophy: Special Issue on Maps", "the-journal-of-philosophy", "marker"),
    ("Maps of Doubt (Special Issue of TJP)", "test-journal-of-philosophy", "marker"),
    ("Lantern Review Special Issue: \u201cSlow Reasons\u201d", "lantern-review", "marker"),
    ("Slow Reasons (Lantern Review Topical Collection)", "lantern-review", "marker"),
    ("Slow Reasons [SI, Lantern Review]", "lantern-review", "marker"),
    ("Environmental Maps (Special Issue: Ethics, Policy and Environment)", "ethics-policy-and-environment", "marker"),
    ("Mind Special Issue: Slow Reasons", "mind", "marker"),
    ("Slow Reasons / Lantern Review", "lantern-review", "title"),
    ("Lantern Review", "lantern-review", "title"),
])
def test_a_title_that_names_an_entry(journals, title, slug, rule):
    assert match.find_venue(title, "publication", match.load_entries(journals)) == (slug, rule)


@pytest.mark.parametrize("title", [
    "Mind",                                                       # a one-word name is a subject, not a journal
    "Philosophy of Mind: New Essays",
    "Special Issue: Mind",                                        # the theme of somebody's special issue
    "Mind: Special Issue of Deep Field Studies",                  # the theme again; the journal has no entry
    "Special Issue on Doors - Voir Dire: Journal of Philosophy",  # another journal, whose name ends the same way
    "Philosophical Perspectives on Doors, Windows, and Walls",    # the words of a name inside a longer phrase
    "Lantern Reviews of Doors",
    "Special issue of Lantern Review and Mind",                   # ambiguous is not a link
])
def test_a_title_that_names_no_entry(journals, title):
    assert match.find_venue(title, "publication", match.load_entries(journals)) is None


def test_a_journal_named_in_a_field_is_taken_at_its_word(journals):
    entries = match.load_entries(journals)
    assert match.find_named("Mind", entries) == ("mind", "field")
    assert match.find_named("Lantern Review", entries) == ("lantern-review", "field")
    assert match.find_named("The Journal of Philosophy", entries) == ("the-journal-of-philosophy", "field")
    assert match.find_named("Voir Dire: Journal of Philosophy", entries) is None
    assert match.find_named("Riverbank Workshop", entries) is None  # a conference is not a journal


def test_the_same_name_goes_before_a_title_that_begins_with_it(journals):
    (journals / "philosophy" / "delta.md").write_text("# Delta", encoding="utf-8")
    (journals / "philosophy" / "delta-journal-of-rivers.md").write_text("# DELTA - Journal of Rivers", encoding="utf-8")
    entries = match.load_entries(journals)
    assert match.find_named("Delta", entries) == ("delta", "field")
    assert match.find_named("DELTA - Journal of Rivers", entries) == ("delta-journal-of-rivers", "field")


def test_a_stated_journal_decides_the_link_not_the_title(tmp_path, journals, monkeypatch):
    rows = [L(url="https://pub.example.org/si/1", site="philevents", role="publisher", listing="publication",
              title="Doors: a Special Issue of Lantern Review", venue_name="Mind"),
            L(url="https://pub.example.org/si/2", site="philevents", role="publisher", listing="publication",
              title="Windows", venue_name="Deep Field Studies")]
    _, load = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=rows)})
    one, two = sorted(load("calls.json")["calls"], key=lambda c: c["id"])
    assert (one["venue"], one["venue_rule"]) == ("mind", "field")
    assert (two["venue"], two["venue_name"], two["venue_rule"], two["official_url"]) == (
        None, "Deep Field Studies", "field", "https://pub.example.org/si/2")
    assert two["kind"] == "journal-call"  # the title does not say so; the field does
    assert [(c["name"], c["found_by"]) for c in load("venue-candidates.json")["journals"]] == [("Deep Field Studies", ["field"])]


def test_events_link_by_series_only(journals):
    entries = match.load_entries(journals)
    assert match.find_venue("4th Riverbank Workshop on Vagueness", "event", entries, "Riverbank Workshop") == ("riverbank-workshop", "series")
    assert match.find_venue("Doors: a Special Issue of Mind", "event", entries) is None
    assert match.find_venue("4th Riverbank Workshop on Vagueness", "event", entries) is None


@pytest.mark.parametrize("title, name, rule", [
    ("Maps of Doubt - A Special Issue of Deep Field Studies", "Deep Field Studies", "marker"),
    ("Special issue of Agora: European Journal for Maps: \u201cDoors\u201d", "Agora", "marker"),
    ("Riverton Journal of Philosophy Special Issue on \u201cDOORS\u201d", "Riverton Journal of Philosophy", "marker"),
    ("Doors today [SI, Philosophia Exempli]", "Philosophia Exempli", "marker"),
    ("Special Issue Puncta \u201cDoors\u201d", "Puncta", "marker"),
    ("Special Issue on Doors - Voir Dire: Journal of Philosophy / Revue de philosophie", "Voir Dire: Journal of Philosophy", "journal-word"),
    ("\u201cDoors\u201d. Cr\u00edtica. Revista de Ejemplos", "Cr\u00edtica. Revista de Ejemplos", "journal-word"),
    ("Riverton Yearbook of Philosophy", "Riverton Yearbook of Philosophy", "journal-word"),
    ("Journal of Example Studies XXXIX 2027: \u201cDoors\u201d", "Journal of Example Studies", "journal-word"),
    ("Disciplina Exempli, XXXVII, 1, 2027: Doors", "Disciplina Exempli", "issue-number"),
    ("Social Example (Volume 3, issue 2, 2026)", "Social Example", "issue-number"),
])
def test_the_name_of_a_journal_that_has_no_entry(title, name, rule):
    assert match.guess_venue_name(title) == (name, rule)


@pytest.mark.parametrize("title", [
    "The Aesthetics of Doors",
    "Doors: Issues and Directions (Special Issue: Maps, Doors and Windows)",  # journal or theme: not guessed
    "JXYZ-Book Reviews",
    "Doors 2027",
])
def test_no_name_is_guessed_where_the_title_gives_none(title):
    assert match.guess_venue_name(title) is None


# ---------- the command ----------


def _fake_site(name="philevents", rows=None, error=None):
    def read(fetcher, today, details=True, known=None, report=None):
        for row in rows or []:
            yield row
        if error:
            raise error
    return types.SimpleNamespace(NAME=name, ROLE="aggregator", HOME=f"https://{name}.example.org", read=read)


ROWS = [
    L(url=HOME + "/event/show/101", title="CFP: Maps of Doubt - A Special Issue of Test Journal of Philosophy", listing="publication",
      deadline=dt.date(2026, 12, 30), topics=["Epistemology"]),
    L(url=HOME + "/event/show/102", title="CFP: Slow Reasons - Special Issue of Deep Field Studies", listing="publication",
      deadline=dt.date(2027, 1, 5)),
    L(url=HOME + "/event/show/103", title="CFP: Riverton Essay Prize 2027", listing="publication", deadline=dt.date(2027, 2, 9)),
    L(url=HOME + "/event/show/201", title="CFP: 4th Riverbank Workshop on Vagueness", organizer="University of Somewhere",
      series="Riverbank Workshop", city="Riverton", country="Freedonia", mode="hybrid",
      event_start=dt.date(2027, 5, 6), event_end=dt.date(2027, 5, 8), official_url="https://riverbank.example.org/"),
    L(url=HOME + "/event/show/202", title="CFP: Example Graduate Conference 2027", organizer="Example University",
      series="Example Graduate Conference"),
]


def _run(tmp_path, journals, monkeypatch, sites, *args, today="2026-12-22"):
    monkeypatch.setattr(collect_calls, "SOURCES", sites)
    monkeypatch.setattr(validate_calls, "SOURCES", sites)
    data = tmp_path / "calls"
    # no spine and no society registry unless the test names them: a built spine on this machine changes nothing here
    where = [] if "--spine" in args else ["--spine", str(tmp_path / "no-spine.db")]
    where += [] if "--societies" in args else ["--societies", str(tmp_path / "no-societies")]
    where += [] if "--institutions" in args else ["--institutions", str(tmp_path / "no-institutions.json")]
    code = collect_calls.main(["--dir", str(data), "--journals", str(journals), "--cache-dir", str(tmp_path / "cache"),
                               "--today", today, *where, *args])
    assert code == 0
    load = lambda name: json.loads((data / name).read_text(encoding="utf-8"))  # noqa: E731
    return data, load


def test_collect_writes_three_files_that_validate(tmp_path, journals, monkeypatch):
    data, load = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=ROWS)})
    calls = {c["id"]: c for c in load("calls.json")["calls"]}
    assert len(calls) == 5 and load("calls.json")["as_of"] == "2026-12-22"
    linked = calls["philevents-101"]
    assert (linked["class"], linked["venue"], linked["venue_rule"]) == ("entry-call", "test-journal-of-philosophy", "marker")
    assert linked["title"] == "Maps of Doubt - A Special Issue of Test Journal of Philosophy"
    workshop = calls["philevents-201"]
    assert (workshop["class"], workshop["venue"], workshop["kind"]) == ("entry-call", "riverbank-workshop", "workshop")
    assert workshop["event"] == {"start": "2027-05-06", "end": "2027-05-08", "city": "Riverton", "country": "Freedonia", "mode": "hybrid"}
    assert calls["philevents-103"]["class"] == "standalone" and calls["philevents-103"]["venue_name"] is None
    cands = load("venue-candidates.json")
    assert [(c["name"], c["found_by"], c["calls"][0]["urls"]) for c in cands["journals"]] == [
        ("Deep Field Studies", ["marker"], [HOME + "/event/show/102"])]
    assert [c["name"] for c in cands["conference_series"]] == ["Example Graduate Conference"]
    assert load("sources.json")["sources"][0]["status"] == "read"
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures == 0, lines


def test_collect_never_touches_an_entry(tmp_path, journals, monkeypatch):
    before = {p: p.read_bytes() for p in journals.rglob("*.md")}
    _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=ROWS)})
    assert {p: p.read_bytes() for p in journals.rglob("*.md")} == before


def test_a_second_read_adds_nothing_and_marks_the_expired(tmp_path, journals, monkeypatch):
    sites = {"philevents": _fake_site(rows=ROWS)}
    _run(tmp_path, journals, monkeypatch, sites)
    later = [L(url=HOME + "/event/show/102", title="CFP Deadline Extended: Slow Reasons - Special Issue of Deep Field Studies",
               listing="publication", deadline=dt.date(2027, 1, 19))]
    data, load = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=later)}, today="2027-01-02")
    calls = {c["id"]: c for c in load("calls.json")["calls"]}
    assert len(calls) == 5
    assert calls["philevents-101"]["status"] == "expired" and calls["philevents-101"]["sources"][0]["read"] == "2026-12-22"
    moved = calls["philevents-102"]
    assert moved["deadline"] == "2027-01-19" and moved["extended"] and moved["previous_deadlines"][0]["deadline"] == "2027-01-05"
    assert validate_calls.validate(data, journals, dt.date(2027, 1, 2))[0] == 0


def test_a_site_that_refuses_is_recorded_and_the_run_goes_on(tmp_path, journals, monkeypatch):
    sites = {"closed": _fake_site("closed", error=fetch.Refused("https://closed.example.org/calls", "HTTP 403", 403)),
             "philevents": _fake_site(rows=ROWS[:2])}
    data, load = _run(tmp_path, journals, monkeypatch, sites)
    rows = {s["site"]: s for s in load("sources.json")["sources"]}
    assert rows["closed"]["status"] == "refused" and rows["closed"]["reason"] == "HTTP 403" and rows["closed"]["listings"] == 0
    assert rows["philevents"]["status"] == "read" and len(load("calls.json")["calls"]) == 2
    assert validate_calls.validate(data, journals, TODAY)[0] == 0


def test_no_read_links_a_candidate_once_its_entry_exists(tmp_path, journals, monkeypatch):
    sites = {"philevents": _fake_site(rows=ROWS)}
    data, load = _run(tmp_path, journals, monkeypatch, sites)
    (journals / "philosophy" / "deep-field-studies.md").write_text("# Deep Field Studies\n", encoding="utf-8")
    assert any("have an entry by now" in line for line in validate_calls.validate(data, journals, TODAY)[1])
    data, load = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(error=AssertionError("no reading"))}, "--no-read")
    call = next(c for c in load("calls.json")["calls"] if c["id"] == "philevents-102")
    assert (call["class"], call["venue"]) == ("entry-call", "deep-field-studies")
    assert load("venue-candidates.json")["journals"] == []


def test_overrides_set_and_remove_links(tmp_path, journals, monkeypatch):
    data = tmp_path / "calls"
    data.mkdir()
    (data / "overrides.json").write_text(json.dumps({
        "calls": [
            {"url": HOME + "/event/show/101", "venue": None, "why": "the special issue is hosted elsewhere"},
            {"url": HOME + "/event/show/103", "venue": "lantern-review", "kind": "special-issue", "why": "the call's page names the journal"},
            {"url": HOME + "/event/show/102", "venue_name": "Deep Field Studies: A Journal", "why": "the full name on the journal's page"},
        ],
    }), encoding="utf-8")
    data, load = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=ROWS)})
    calls = {c["id"]: c for c in load("calls.json")["calls"]}
    assert calls["philevents-101"]["class"] == "standalone" and calls["philevents-101"]["venue"] is None
    assert (calls["philevents-103"]["venue"], calls["philevents-103"]["venue_rule"], calls["philevents-103"]["kind"]) == (
        "lantern-review", "override", "special-issue")
    assert (calls["philevents-102"]["venue_name"], calls["philevents-102"]["venue_rule"]) == ("Deep Field Studies: A Journal", "override")
    assert validate_calls.validate(data, journals, TODAY)[0] == 0
    # once the journal a reviewer named has an entry, the next run links the call to it
    (journals / "philosophy" / "deep-field-studies-a-journal.md").write_text("# Deep Field Studies: A Journal\n", encoding="utf-8")
    data, load = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(error=AssertionError("no reading"))}, "--no-read")
    call = next(c for c in load("calls.json")["calls"] if c["id"] == "philevents-102")
    assert (call["class"], call["venue"], call["venue_rule"]) == ("entry-call", "deep-field-studies-a-journal", "override")


def test_a_call_taken_out_on_request_stays_out(tmp_path, journals, monkeypatch):
    sites = {"philevents": _fake_site(rows=ROWS)}
    data, load = _run(tmp_path, journals, monkeypatch, sites)
    (data / "overrides.json").write_text(json.dumps({"calls": [
        {"url": HOME + "/event/show/202", "remove": True, "why": "asked for by the organizers"}]}), encoding="utf-8")
    for args in (["--no-read"], []):  # dropped at once, and not added back by the next read
        data, load = _run(tmp_path, journals, monkeypatch, sites, *args)
        assert "philevents-202" not in {c["id"] for c in load("calls.json")["calls"]}
        assert load("venue-candidates.json")["conference_series"] == []
    assert validate_calls.validate(data, journals, TODAY)[0] == 0


def test_dry_run_writes_nothing(tmp_path, journals, monkeypatch):
    data, _ = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=ROWS)}, "--dry-run")
    assert not data.exists()


def test_the_real_parser_through_the_command(tmp_path, journals, monkeypatch):
    web = Web(SITE)
    real = fetch.Fetcher
    monkeypatch.setattr(fetch, "Fetcher", lambda **kw: real(transport=web, sleep=lambda s: None, **kw))
    data, load = _run(tmp_path, journals, monkeypatch, {"philevents": philevents})
    calls = load("calls.json")["calls"]
    assert len(calls) == 5 and all(c["sources"][0]["site"] == "philevents" for c in calls)
    assert "Ada Example" not in (data / "calls.json").read_text(encoding="utf-8")       # neither the editor nor the contact
    assert "never read" not in (data / "calls.json").read_text(encoding="utf-8")        # nor the announcement
    assert validate_calls.validate(data, journals, TODAY)[0] == 0


# ---------- the validator ----------


def _valid(tmp_path, journals, monkeypatch):
    return _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=ROWS)})


def _break(data, change):
    path = data / "calls.json"
    content = json.loads(path.read_text(encoding="utf-8"))
    change(content["calls"])
    path.write_text(json.dumps(content), encoding="utf-8")


@pytest.mark.parametrize("change, message", [
    (lambda calls: calls[0].update(contact="Ada Example"), "field 'contact' is not recorded"),
    (lambda calls: calls[0].update(description="The announcement says..."), "field 'description' is not recorded"),
    (lambda calls: calls[0].update(organizer="ada@example.org"), "an e-mail address or a handle"),
    (lambda calls: calls[0].update(title="Write to @adaexample about the workshop"), "an e-mail address or a handle"),
    (lambda calls: calls[0].update(title="word " * 80), "a title, not the announcement"),
    (lambda calls: calls[0].update(note="x" * 200), "note must be one line"),
    (lambda calls: calls[0].update(colour="red"), "unknown field 'colour'"),
    (lambda calls: calls[0].update(kind="festival"), "kind 'festival'"),
    (lambda calls: calls[0].update(status="expired"), "does not follow from deadline"),
    (lambda calls: calls[0].update(venue=None), "class is 'entry-call' exactly when"),
    (lambda calls: calls[2].update({"class": "entry-call", "venue": "no-such-entry", "venue_rule": "override"}), "has no entry"),
    (lambda calls: calls[0].update(deadline="30 December"), "must be a date"),
    (lambda calls: calls[0].update(sources=[]), "at least one source"),
    (lambda calls: calls[1]["sources"].append(dict(calls[0]["sources"][0])), "one call, one record"),
    (lambda calls: calls[0]["sources"][0].update(site="somewhere"), "has no parser"),
    (lambda calls: calls[0]["sources"][0].update(url="http://plain.example.org/1"), "must be an https address"),
    (lambda calls: calls.append(dict(calls[0])), "id is used twice"),
])
def test_validator_refuses(tmp_path, journals, monkeypatch, change, message):
    data, _ = _valid(tmp_path, journals, monkeypatch)
    _break(data, change)
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures >= 1 and any(message in line for line in lines), lines


@pytest.mark.parametrize("title", ["48th Graduate Philosophy Conference @ Lantern", "PGSA@LTU: Moral Heroes"])
def test_an_at_sign_that_means_at_is_not_a_contact(tmp_path, journals, monkeypatch, title):
    data, _ = _valid(tmp_path, journals, monkeypatch)
    _break(data, lambda calls: calls[0].update(title=title))
    assert validate_calls.validate(data, journals, TODAY)[0] == 0


def test_a_deadline_that_passes_is_a_warning_not_a_failure(tmp_path, journals, monkeypatch):
    data, _ = _valid(tmp_path, journals, monkeypatch)
    failures, lines = validate_calls.validate(data, journals, dt.date(2027, 3, 1))
    assert failures == 0
    assert any(line.startswith("WARN") and "deadline has passed" in line for line in lines)
    assert any(line.startswith("WARN") and "more than 35 days ago" in line for line in lines)


def _event(calls):
    return next(c for c in calls if c.get("event", {}).get("end") == "2027-05-08")


def _due(call, day, **source):
    call.update(deadline=day, status="open")
    call["sources"][0].update(deadline=day, **source)


@pytest.mark.parametrize("change, message", [
    (lambda calls: calls[0].update(deadline="2027-01-30"), "is in none of the sources"),
    (lambda calls: _due(_event(calls), "2027-05-09"), "is after the event, which ends 2027-05-08"),
    (lambda calls: _due(calls[0], "2026-12-01"), "does not follow from deadline"),     # past on the day of the data
])
def test_a_deadline_that_cannot_be_right_is_refused(tmp_path, journals, monkeypatch, change, message):
    data, _ = _valid(tmp_path, journals, monkeypatch)
    _break(data, change)
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures == 1 and any(message in line for line in lines), lines


def test_a_deadline_on_the_last_day_of_the_event_passes(tmp_path, journals, monkeypatch):
    data, _ = _valid(tmp_path, journals, monkeypatch)
    _break(data, lambda calls: _due(_event(calls), "2027-05-08"))
    assert validate_calls.validate(data, journals, TODAY)[0] == 0


def test_an_exception_holds_for_its_own_dates_only(tmp_path, journals, monkeypatch):
    data, load = _valid(tmp_path, journals, monkeypatch)
    name = _event(load("calls.json")["calls"])["id"]
    monkeypatch.setattr(validate_calls, "DEADLINE_AFTER_EVENT", {name: ("2027-05-08", "2027-06-01", "read")})
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures == 0 and any("no longer needs its exception" in line for line in lines)
    _break(data, lambda calls: _due(_event(calls), "2027-06-01"))
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures == 0 and not any("exception" in line for line in lines)
    _break(data, lambda calls: _due(_event(calls), "2027-06-02"))
    assert validate_calls.validate(data, journals, TODAY)[0] == 1


def test_the_committed_data_is_valid():
    failures, lines = validate_calls.validate()
    assert failures == 0, [line for line in lines if line.startswith("FAIL")]


def test_the_committed_data_holds_no_text_and_no_contact():
    calls = json.loads((validate_calls.DATA / "calls.json").read_text(encoding="utf-8"))["calls"]
    assert calls and all(set(c) <= set(model.FIELD_ORDER) for c in calls)
    assert max(len(c["title"]) for c in calls) <= validate_calls.MAX_TITLE


def test_a_second_list_does_not_shorten_the_name_of_the_host():
    data = model.Dataset([])
    first = L(url=HOME + "/event/show/201", title="CFP: Mundane Matters Graduate Conference", organizer="Department of Religion, Example University")
    data.add(first, TODAY)
    record = data.add(L(url="https://other.example.org/9", title="Mundane Matters Graduate Conference", organizer="Example University"), TODAY)
    assert record["organizer"] == "Department of Religion, Example University" and len(record["sources"]) == 2
