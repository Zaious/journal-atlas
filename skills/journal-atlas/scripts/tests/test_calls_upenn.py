"""The parser for the University of Pennsylvania's Call for Papers site, on made-up pages."""
import datetime as dt
import ssl
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cfp import fetch  # noqa: E402
from cfp.sources import upenn  # noqa: E402

TODAY = dt.date(2026, 12, 23)


def article(number, title, due, name):
    return (f'<article class="clearfix node-{number} node node-cfp"><h2 class="node-title"><a href="/node/{number}">{title}</a></h2>'
            f'<div class="field field-name-field-cfp-contact-name x"><div class="field-items"><div class="field-item even">{name}</div></div></div>'
            f'<div class="field field-name-field-cfp-due-date x"><div class="field-items"><div class="field-item even">{due}</div></div></div>'
            f'<p>The text of the announcement.</p></article>')


ALL_0 = ('<a href="/category/all">all</a><a href="/category/poetry">poetry</a>'
         '<a href="/category/international-conferences">international conferences</a>'
         + article(1, "[UPDATE] A Conference on Rivers", "Friday, January 15, 2027", "Jane Doe / Example University")
         + article(2, "Old call", "Friday, January 16, 2026", "Example University")
         + '<a href="/category/all?page=1">next</a>')
ALL_1 = (article(3, "Rivers in Verse", "Monday, February 1, 2027", "Journal of Example Studies (JES)")
         + article(4, "Call for Peer Reviewers", "Monday, February 1, 2027", "Example Press")
         + article(5, "Lakes", "Monday, February 1, 2027", "Jane Doe"))
PAGES = {
    upenn.HOME + "/robots.txt": "User-agent: *\nCrawl-delay: 60\nDisallow: /admin/\n",
    upenn.list_url(): ALL_0, upenn.list_url("all", 1): ALL_1,
    upenn.list_url("poetry"): '<a href="/category/poetry?_ab12=cd34&amp;page=1">2</a>',
    upenn.list_url("poetry", 1): article(3, "Rivers in Verse", "Monday, February 1, 2027", "x"),
    upenn.list_url("international-conferences"): article(1, "A Conference on Rivers", "Friday, January 15, 2027", "x")
    + article(5, "Lakes", "Monday, February 1, 2027", "x"),
    upenn.HOME + "/node/3": "",
}


def read(details=True):
    waits = []
    fetcher = fetch.Fetcher(cache_dir=None, transport=lambda url: (200, PAGES[url]), sleep=waits.append, clock=lambda: 0.0)
    report = {}
    return {r.key: r for r in upenn.read(fetcher, TODAY, details=details, report=report)}, report, waits


def test_open_calls_are_read_from_every_page_and_closed_ones_left_out():
    rows, report, waits = read()
    assert set(rows) == {"1", "3", "5"}
    assert report["all"] == {"listed": None, "read": 4, "set_aside": 1, "pages_not_read": 0}
    assert max(waits) == 60       # the site's own Crawl-delay


def test_what_a_record_holds():
    rows, _, _ = read()
    first, second, third = rows["1"], rows["3"], rows["5"]
    assert (first.title, first.listing, first.deadline) == ("A Conference on Rivers", "event", dt.date(2027, 1, 15))
    assert (first.organizer, first.venue_name, first.topics) == ("Example University", None, ["international conferences"])
    assert (second.listing, second.venue_name, second.organizer) == ("publication", "Journal of Example Studies", None)
    assert second.topics == ["poetry"]          # on the second page of its category
    assert third.listing == "event" and third.organizer is None and third.venue_name is None
    assert first.url == "https://call-for-papers.sas.upenn.edu/node/1" and first.official_url is None
    assert "Jane" not in repr(rows) and "announcement" not in repr(rows)


def test_the_category_lists_can_be_left_out():
    rows, _, _ = read(details=False)
    assert rows["1"].topics == [] and rows["1"].listing == "event"


@pytest.mark.parametrize("name, institution", [
    ("Jane Doe", None),
    ("Dr. Jane Doe, Example University", "Example University"),
    ("Jane Doe University of Somewhere", "University of Somewhere"),
    ("Lahore University of Management Sciences", "Lahore University of Management Sciences"),
    ("Jane Doe John Smith Society", None),
    ("Ralph Waldo Emerson Society", "Ralph Waldo Emerson Society"),
    ("California State University, Los Angeles - Department of English", "California State University, Los Angeles, Department of English"),
    ("Association for the Study of Law, Culture, and the Humanities", "Association for the Study of Law, Culture, and the Humanities"),
    ("Department of English, Example University, Exampletown, India", "Department of English, Example University"),
    ("Guest Editor: Jane Doe, Example University", "Example University"),
    ("Example Arts, Commerce and Science College, Town", None),
    ("Society for Classical Studies Annual Meeting", "Society for Classical Studies"),
    ("The 29th Annual University of Florida Reading Group Conference", None),
    ("jane@example.edu", None),
])
def test_a_person_in_the_name_field_is_never_kept(name, institution):
    assert upenn.institution_in(name) == institution


@pytest.mark.parametrize("name, journal", [
    ("M/C journal- https://example.org", "M/C journal"),
    ("Special Issue of Translation Review (November 2027)", "Translation Review"),
    ("Jane Doe, Editor, The Example Review (Example Society)", "The Example Review"),
    ("The Dial: A Journal of the Ralph Waldo Emerson Society", "The Dial: A Journal of the Ralph Waldo Emerson Society"),
    ("Example University Press Journals", None),
    ("Jane Doe", None),
])
def test_a_journal_in_the_name_field(name, journal):
    assert upenn.journal_in(name) == journal


def test_a_file_of_root_certificates_keeps_verification_on(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(fetch.ssl, "create_default_context", lambda cafile: seen.setdefault("made", ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)))
    monkeypatch.setattr(fetch, "http_get", lambda url, context: seen.update(used=context) or (200, ""))
    fetch.http_get_with(tmp_path / "roots.pem")("https://example.org/")
    assert seen["used"] is seen["made"] and seen["used"].verify_mode == ssl.CERT_REQUIRED and seen["used"].check_hostname


@pytest.mark.parametrize("title, expected", [
    ("Shutdown (Deadline March 1, 2027)", dt.date(2027, 3, 1)),
    ("Deadline: April 30 2027 - Maps", dt.date(2027, 4, 30)),
    ("Deadline extended, 2027 conference", None),
    ("Deadlines and time, March 2027", None),
])
def test_a_deadline_that_the_title_states(title, expected):
    assert upenn.stated_deadline(title) == expected
