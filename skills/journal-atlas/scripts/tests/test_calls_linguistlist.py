"""The parser for the LINGUIST List, on made-up pages."""
import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cfp import fetch  # noqa: E402
from cfp.sources import linguistlist as ll  # noqa: E402

TODAY = dt.date(2026, 12, 23)


def issue(subject, body):
    return (f'<h4>Calls: {subject}</h4><strong>From:</strong> Ada Example &lt;ada@example.edu&gt;<br/>'
            f'<strong>Subject:</strong> {subject}<br/><a href="#">E-mail this message to a friend</a><div>{body}'
            f'<p>Contact Person: Ada Example<br>The text of the call. The deadline is 1 January 2031.</p></div>')


def event(title, due, held="06-May-2027 - 08-May-2027", where="Riverton, Freedonia"):
    return issue(title, f'<p>Full Title: {title}<br>Short Title: X</p><p>Date: {held}<br>Location: {where}<br>'
                        f'Web Site: <a href="https://rivers.example.org/?a=1&amp;b=2">x</a></p>'
                        f'<p>Linguistic Field(s): Phonology; Syntax{"<br>Call Deadline: " + due if due else ""}</p>')


PAGES = {
    ll.HOME + "/robots.txt": "User-agent: *\nAllow: /\n",
    ll.list_url(): '<a href="/issues/37/1/">a</a><a href="/issues/37/2/">b</a><a href="?type=Call&amp;page=2">2</a>',
    ll.list_url(2): '<a href="/issues/37/3/">c</a><a href="/issues/37/4/">d</a>',
    ll.FEED: "<link>https://linguistlist.org/issues/37/5/</link><link>https://linguistlist.org/issues/37/6/</link>",
    ll.issue_url("37-1"): event("Rivers in Speech", "15-Jan-2027"),
    ll.issue_url("37-2"): event("Closed", "15-Dec-2026"),
    ll.issue_url("37-3"): event("No deadline in its field", None),
    ll.issue_url("37-4"): event("Held before its deadline", "15-Jan-2027", held="01-Jan-2027 - 02-Jan-2027"),
    ll.issue_url("37-5"): issue('Journal of Rivers - "Special Issue: Deltas" (Jrnl)',
                                "<p>Publisher: Example Press<br>Journal: Journal of Rivers<br>Issue: Deltas<br>Call Deadline: 01-Mar-2027</p>"),
    ll.issue_url("37-6"): issue("Lake Studies (Jrnl)", "<p>Journal: Lake Studies<br>Call Deadline: 01-Mar-2027</p>"),
}


def read():
    report = {}
    fetcher = fetch.Fetcher(cache_dir=None, transport=lambda url: (200, PAGES[url]), sleep=lambda s: None)
    return {r.key: r for r in ll.read(fetcher, TODAY, report=report)}, report


def test_open_calls_with_a_deadline_in_its_field():
    rows, report = read()
    assert set(rows) == {"37-1", "37-5", "37-6"}
    assert report == {"events": {"listed": 4, "read": 1, "pages_not_read": 0, "set_aside": 2},
                      "journals": {"listed": 2, "read": 2, "pages_not_read": 0, "set_aside": 0}}


def test_the_text_says_what_is_due_and_the_field_gives_the_date():
    pages = {**PAGES, ll.issue_url("37-1"): event("Rivers in Speech", "15-Jan-2027").replace("The text of the call.", "Submit an abstract of 300 words.")}
    fetcher = fetch.Fetcher(cache_dir=None, transport=lambda url: (200, pages[url]), sleep=lambda s: None)
    one = next(r for r in ll.read(fetcher, TODAY) if r.key == "37-1")
    assert (one.submit, one.deadline, one.held) == ("abstract", dt.date(2027, 1, 15), None)
    assert one.dates == [{"date": "2027-01-15", "for": "abstract", "track": "regular"}]


def test_what_a_record_holds():
    rows, _ = read()
    one = rows["37-1"]
    assert (one.title, one.listing, one.deadline, one.topics) == ("Rivers in Speech", "event", dt.date(2027, 1, 15), ["Phonology", "Syntax"])
    assert (one.event_start, one.event_end, one.city, one.country) == (dt.date(2027, 5, 6), dt.date(2027, 5, 8), "Riverton", "Freedonia")
    assert one.official_url == "https://rivers.example.org/?a=1&b=2" and one.url == "https://linguistlist.org/issues/37/1/"
    issue_, journal = rows["37-5"], rows["37-6"]
    assert (issue_.title, issue_.venue_name, issue_.kind) == ('Journal of Rivers - "Special Issue: Deltas"', "Journal of Rivers", "special-issue")
    assert (journal.title, journal.venue_name, journal.kind) == ("Lake Studies", "Lake Studies", "journal-call")
    assert "Ada" not in repr(rows) and "example.edu" not in repr(rows) and "2031" not in repr(rows)


@pytest.mark.parametrize("where, place", [
    ("Riverton, Freedonia", ("Riverton", "Freedonia", "in-person")),
    ("Columbus, OH, USA", ("Columbus", "USA", "in-person")),
    ("Seoul, Korea, South", ("Seoul", "South Korea", "in-person")),
    ("USA", (None, "USA", "in-person")),
    ("Online", (None, None, "online")),
    (None, (None, None, None)),
])
def test_places(where, place):
    assert ll._place(where) == place
