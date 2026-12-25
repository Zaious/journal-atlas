"""The deadline in the text of a call, compared with the one in the site's field
(cfp/wording.py), and what the PhilEvents and UPenn parsers do with it.

Every call below is made up; none is copied from a site.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cfp import fetch, model, wording  # noqa: E402
from cfp.sources import philevents, upenn  # noqa: E402

TODAY = dt.date(2026, 12, 22)
D = dt.date


# ---------- the dates ----------


@pytest.mark.parametrize("text, dues", [
    ("Applications must be submitted by January 4, 2027.", [(D(2027, 1, 4), None)]),
    ("Deadline for submission: 15.01.2027\nPlease send abstracts by 10.01.2027.", [(D(2027, 1, 10), "abstract"), (D(2027, 1, 15), None)]),
    ("Abstracts are due 1 February 2027. Full papers are due no later than 1 June 2027.", [(D(2027, 2, 1), "abstract"), (D(2027, 6, 1), "paper")]),
    ("Deadline: 18th December2026", [(D(2026, 12, 18), None)]),
    ("31 January 2027 – Deadline for abstract submission\n14 May 2027 – Deadline for revised abstract submission", [(D(2027, 1, 31), "abstract")]),
    ("Submission deadline: March 5", [(D(2027, 3, 5), None)]),                       # the year nearest to the field's date
    ("Submissions by 03/04/2027", []),                                              # March or April: not guessed at
    ("Submit by May 20, 2027. Decisions are sent by June 3, 2027. The conference is held on July 1, 2027.", [(D(2027, 5, 20), None)]),
    ("This step is optional: you may email an abstract by June 15, 2026.", []),
    ("Registration deadline: April 2, 2027", []),
    ("The conference takes place on 9 April 2027.", []),
])
def test_dates_that_the_text_calls_a_deadline(text, dues):
    assert [(d.day, d.what) for d in wording.read(text, D(2027, 3, 1))] == dues


def test_a_date_crossed_out_is_not_a_date():
    text = wording.plain("<p>Send abstracts by <s>December 21</s> January 4th, 2027.</p>")
    assert [d.day for d in wording.read(text, D(2026, 12, 31))] == [D(2027, 1, 4)]


# ---------- an abstract or a paper ----------


@pytest.mark.parametrize("text, what", [
    ("Please submit an abstract of no more than 500 words.", "abstract"),
    ("We invite proposals (300 words) on any topic.", "abstract"),
    ("Submit your paper title and an abstract of 250 words.", "abstract"),
    ("Please send abstracts of 600 words. Full papers of 3,000 words should be prepared once accepted.", "abstract"),
    ("Papers should be 3,500 words and include an abstract of 150 words.", "paper"),
    ("Submit full papers prepared for blind review.", "paper"),
    ("Manuscripts of 6000-8000 words are submitted on the journal's site.", "paper"),
    ("Doors are open to all. The keynote is on Friday.", None),
])
def test_what_is_due(text, what):
    assert wording.asked(text) == what


# ---------- the comparison ----------


@pytest.mark.parametrize("field, start, text, why", [
    (D(2027, 5, 21), D(2027, 5, 21), "Submissions by January 4, 2027.", wording.ON_EVENT),
    (D(2027, 5, 22), D(2027, 5, 21), "All are welcome.", wording.ON_EVENT),                    # the text gives no date
    (D(2027, 6, 1), D(2027, 1, 14), "Deadline: June 1, 2026", wording.ON_EVENT),               # the field has the wrong year
    (D(2027, 5, 21), D(2027, 5, 21), "Deadline: May 21, 2027", None),                          # odd, but the text says the same
    (D(2027, 1, 16), D(2027, 5, 20), "Send abstracts by January 15, 2027.", wording.OTHER_DATE),
    (D(2027, 1, 8), D(2027, 4, 1), "Deadline: January 8, 2026", None),                         # the text has the wrong year
    (D(2027, 1, 8), D(2027, 4, 1), "All are welcome.", None),                                  # nothing read is nothing said
    (D(2027, 6, 1), None, "Abstracts by 1 March 2027. Full articles are due by 1 June 2027.", wording.ABSTRACT_FIRST),
    (D(2027, 3, 1), None, "Abstracts by 1 March 2027. Full articles are due by 1 June 2027.", None),
    (D(2027, 3, 1), None, "The deadline is 1 March 2027. Abstracts for the companion book are due by 1 January 2027.", None),
])
def test_when_a_field_is_not_taken_as_it_stands(field, start, text, why):
    assert wording.compare(field, start, wording.read(text, field)) == why


# ---------- PhilEvents ----------


def show(deadline, text, held="May 21, 2027 -  May 22, 2027"):
    return (f"<script>{{\"description\": \"{re.sub('<[^>]+>', ' ', text)}\"}}</script><h1 itemprop=\"name\">T</h1><div class=\"timeInfo\"><p>Submission deadline:  {deadline}</p><p>Conference date(s):<br /> {held}</p></div>"
            f"<div class=\"smallFont\" itemprop=\"description\">{text}</div><h2>Supporting material</h2><p>Contact: Ada Example, by January 9, 2027</p>")


def philevents_rows(page, title="CFP: Riverton Meeting on Doors", known=None):
    listing = ("<input id='numberOfMatchedEvents' type='hidden' value='1' /><div class='event'><span class=\"date\">21</span>"
               "<span class=\"month\">May</span><span class=\"year\">2027</span>"
               f"<div class='title'><a href='/event/show/7' >{title}</a></div></div><div class='clear'></div>")
    pages = {philevents.HOME + "/robots.txt": "", philevents.HOME + "/publicationCfps": "", philevents.HOME + "/conferenceCfps": listing}
    if page:
        pages[philevents.HOME + "/event/show/7"] = page
    fetcher = fetch.Fetcher(cache_dir=None, transport=lambda u: (200, pages[u]) if u in pages else (404, ""), sleep=lambda s: None)
    report: dict = {}
    return list(philevents.read(fetcher, TODAY, known=known, report=report)), report


def test_a_header_on_the_day_of_the_event_is_never_published_as_the_deadline():
    (row,), _ = philevents_rows(show("May 21, 2027", "<p>Please submit an abstract of 500 words by February 2, 2027.</p>"))
    assert (row.deadline, row.gives, row.held, row.stated) == (None, D(2027, 5, 21), wording.ON_EVENT, [D(2027, 2, 2)])
    data = model.Dataset()
    data.add(row, TODAY)
    (record,) = data.finish(TODAY)
    assert (record["status"], record["note"], record["submit"]) == ("undated", wording.ON_EVENT, "abstract")
    assert "Ada" not in repr(row) and "submit an abstract" not in repr(row)


def test_a_header_that_moves_to_the_day_of_the_event_leaves_the_right_date_alone():
    text = "<p>Submission deadline: February 1, 2027. Send an abstract of 500 words by February 2, 2027.</p>"
    data = model.Dataset()
    for header in ("February 1, 2027", "May 21, 2027", "May 21, 2027"):
        (row,), _ = philevents_rows(show(header, text))
        assert (row.gives or row.deadline).strftime("%B %#d, %Y" if sys.platform == "win32" else "%B %-d, %Y") == header
        data.add(row, TODAY)
        (record,) = data.finish(TODAY)
        assert (record["deadline"], record["status"], record["extended"]) == ("2027-02-01", "open", False)
        assert "note" not in record and "previous_deadlines" not in record


def test_a_page_that_is_missing_changes_nothing_that_was_read_from_it():
    data = model.Dataset()
    for page in (show("May 21, 2027", "<p>Abstracts of 300 words by February 2, 2027.</p>"), None):
        (row,), _ = philevents_rows(page)
        data.add(row, TODAY)
        (record,) = data.finish(TODAY)
        assert (record["deadline"], record["submit"], record["note"]) == (None, "abstract", wording.ON_EVENT)


def test_header_and_text_agree():
    (row,), _ = philevents_rows(show("February 1, 2027", "<p>Submit full papers by February 1, 2027.</p>"))
    assert (row.deadline, row.held, row.submit) == (D(2027, 2, 1), None, "paper")
    assert row.dates == [{"date": "2027-02-01", "for": "paper", "track": "regular"}]


def test_an_abstract_and_the_paper_after_it():
    (row,), _ = philevents_rows(show("February 1, 2027", "<p>Abstract deadline: 1 February 2027</p><p>Full paper deadline: 1 March 2027</p>"))
    assert row.submit == "paper" and [(d["date"], d["for"]) for d in row.dates] == [("2027-02-01", "abstract"), ("2027-03-01", "paper")]


@pytest.mark.parametrize("title, kept", [("Attendee Registration: Riverton Meeting on Doors", 0), ("Registration for the Riverton Meeting", 0),
                                         ("CFP: The Registration of Doors", 1)])
def test_a_registration_is_no_call(title, kept):
    rows, report = philevents_rows(show("February 1, 2027", ""), title=title)
    assert len(rows) == kept and report["event"].get("set_aside", 0) == 1 - kept


# ---------- UPenn ----------


def upenn_rows(text, name="Journal of Example Studies", known=None):
    field = '<div class="field field-name-field-cfp-{} x"><div class="field-items"><div class="field-item even">{}</div></div></div>'
    row = ('<article class="node-9 node node-cfp"><h2>Rivers in Verse</h2>' + field.format("contact-name", name)
           + field.format("due-date", "Tuesday, June 1, 2027") + "</article>")
    asked = []
    pages = {upenn.HOME + "/robots.txt": "", upenn.list_url(): row, f"{upenn.HOME}/node/9": field.format("content", text)}

    def answer(url):
        asked.append(url)
        return (200, pages[url])
    fetcher = fetch.Fetcher(cache_dir=None, transport=answer, sleep=lambda s: None)
    return list(upenn.read(fetcher, TODAY, known=known)), asked


def test_abstracts_due_before_the_date_of_the_post_hold_it():
    (row,), _ = upenn_rows("<p>Send abstracts to the editor by <b>January 30, 2027.</b> First drafts of essays are due no later than June 1, 2027.</p>")
    assert (row.deadline, row.gives, row.held, row.submit) == (None, D(2027, 6, 1), wording.ABSTRACT_FIRST, "abstract")
    (row,), _ = upenn_rows("<p>Essays of 7,000 words are due by June 1, 2027.</p>")
    assert (row.deadline, row.held, row.submit) == (D(2027, 6, 1), None, "paper")


def test_an_earlier_date_of_another_project_does_not_say_what_is_due():
    (row,), _ = upenn_rows("<p>The deadline for submissions to the issue is June 1, 2027. Essays are 6,000 words.</p>"
                           "<p>For the companion book, send a 300-word abstract by January 15, 2027.</p>")
    assert (row.deadline, row.held, row.submit) == (D(2027, 6, 1), None, "paper")


def test_a_posts_own_page_is_read_only_for_a_journal_or_a_call_in_the_dataset():
    own = f"{upenn.HOME}/node/9"
    assert own in upenn_rows("")[1]
    assert own not in upenn_rows("", name="Jane Doe")[1]
    assert own in upenn_rows("", name="Jane Doe", known={own: "2027-06-01"})[1]
