"""Conferences from lists kept by hand: rounds, what is due, joining, corrections. No network."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cfp import conferences as conf, match, model, publish, verify  # noqa: E402
from cfp.sources import ccfddl, conference_map, hci_deadlines, venue_radar  # noqa: E402

TODAY = dt.date(2027, 1, 10)


def cm(*rows, today=TODAY):
    """(deadline, submit) of an edition with these (key, date, comment) rows."""
    timeline = [{("abstract_deadline" if k == "a" else "deadline"): d, "comment": c} for k, d, c in rows]
    one = conf.listing(conf.Edition("X", 2027, conference_map.tracks_of({"timeline": timeline, "source": "https://x.org"})),
                       "conference-map", "https://github.com/a/b/blob/main/d/m/x.yml#2027", today)
    return one and (one.deadline.isoformat(), one.submit)


def test_what_is_due_and_when():
    assert cm(("a", "2027-02-01", "Regular abstracts"), ("a", "2027-03-01", "Late-breaking abstracts")) == ("2027-02-01", "abstract")
    assert cm(("a", "2026-12-01", "Regular abstracts"), ("a", "2027-03-01", "Late-breaking abstracts")) == ("2027-03-01", "late")
    assert cm(("a", "2027-02-01", "Regular abstracts and late-breaking placeholders")) == ("2027-02-01", "abstract")
    assert cm(("a", "2027-02-01", "Abstract submission"), ("d", "2027-04-01", "Full papers")) == ("2027-02-01", "paper")
    assert cm(("a", "2027-02-01", "Presentation abstracts"), ("d", "2027-04-01", "Optional proceedings papers")) == ("2027-02-01", "abstract")
    assert cm(("d", "2026-12-01", "Papers"), ("a", "2027-02-01", "Industry abstracts")) == ("2027-02-01", "late")


@pytest.mark.parametrize("rows, expected", [
    ((("d", "2027-02-01", "Full paper for the Rivers Day mini-conferences"), ("a", "2027-02-15", "Extended abstract for the main conference")), ("2027-02-15", "abstract")),
    ((("d", "2027-02-01", "Joint LETTERS and RIV papers"), ("d", "2027-02-15", "RIV-only papers")), ("2027-02-15", "paper")),
    ((("a", "2027-02-01", "Early decision abstracts"), ("a", "2027-04-15", "Regular abstracts")), ("2027-04-15", "abstract")),
    ((("a", "2027-02-01", "Virtual and Rivers Prize talks"), ("a", "2027-03-01", "In-person talks"), ("a", "2027-04-01", "Posters")), ("2027-03-01", "abstract")),
])
def test_a_date_for_one_part_is_not_the_deadline_of_the_meeting(rows, expected):
    assert cm(*rows) == expected
    assert cm(rows[0]) is not None         # with nothing else, it is what there is


@pytest.mark.parametrize("comment, part", [
    ("Oral abstracts", "talk"), ("Oral presentation consideration", "talk"), ("In-person talks", "talk"), ("Poster abstracts", "poster"),
    ("In-person poster abstracts", "poster"), ("Virtual poster abstracts", "poster"), ("Oral and poster abstracts", None),
    ("Regular abstracts", None), ("Posters, roundtables and lightning talks", None), ("Talk and poster abstracts", None),
])
def test_what_a_date_is_for(comment, part):
    timeline = [{"abstract_deadline": "2027-02-01", "comment": comment}]
    one = conf.listing(conf.Edition("X", 2027, conference_map.tracks_of({"timeline": timeline})), "conference-map", "https://github.com/a/b/blob/main/d/m/x.yml#2027", TODAY)
    assert one.dates[0].get("part") == part


def test_a_paper_whose_abstract_was_due_is_closed():
    assert cm(("a", "2026-12-01", "Regular abstracts"), ("d", "2027-04-01", "Full manuscripts")) is None
    assert cm(("a", "2026-12-01", "Initial abstracts"), ("a", "2027-02-01", "Extended abstracts")) is None
    assert cm(("a", "2026-12-01", "Poster abstracts"), ("d", "2027-04-01", "Invited Stage 1 reports")) is None


@pytest.mark.parametrize("value, zone, day", [
    ("2027-02-10 23:59:59", "AoE", "2027-02-10"), ("2027-02-10 11:59:59", "UTC+0", "2027-02-09"),
    ("2027-02-10 11:59:00", "America/New_York", "2027-02-10"), ("2027-04-06 00:00:00", "unstated", "2027-04-05"),
    (dt.date(2027, 2, 10), None, "2027-02-10"), ("TBD", "AoE", None),
])
def test_last_day(value, zone, day):
    assert conf.last_day(value, zone) == (day and dt.date.fromisoformat(day))


@pytest.mark.parametrize("place, expected", [
    ("Suntec Centre, Singapore", (None, "Singapore", None)), ("Hall, Houston, Texas, USA", ("Houston", "United States", None)),
    ("University of Bristol, Bristol, UK", ("Bristol", "United Kingdom", None)), ("Atlanta, USA", ("Atlanta", "United States", None)),
    ("Guiyang, China / Online", ("Guiyang", "China", "hybrid")), ("Virtual", (None, None, "online")), ("TBD", (None, None, None)),
])
def test_where(place, expected):
    assert conf.where(place) == expected


def test_event_dates():
    assert conf.event_dates("April 30-May 2, 2027") == (dt.date(2027, 4, 30), dt.date(2027, 5, 2))
    assert conf.event_dates("TBD") == (None, None)


class Copy:
    """Stands in for the reader: the repository is a folder of the test."""
    def __init__(self, root):
        self.root = root

    def checkout(self, repository):
        return self.root, "0" * 40


def test_ccfddl_takes_rated_conferences_and_their_next_round(tmp_path):
    folder = tmp_path / "conference" / "AI"
    folder.mkdir(parents=True)
    page = """- title: {name}
  description: Conference on {name}
  sub: AI
  rank: {{ccf: {ccf}, core: {core}}}
  confs:
    - year: 2027
      link: https://{name}.org/
      timezone: AoE
      date: June 1-3, 2027
      place: Rome, Italy
      timeline:
        - {{abstract_deadline: '2026-10-01 23:59:59', deadline: '2026-10-08 23:59:59', comment: round 1}}
        - {{abstract_deadline: '2027-02-01 23:59:59', deadline: '2027-02-08 23:59:59', comment: round 2 (tentative)}}
        - {{deadline: '2027-01-20 23:59:59', comment: Commitment deadline for reviewed papers}}
"""
    (folder / "a.yml").write_text(page.format(name="good", ccf="C", core="N"), encoding="utf-8")
    (folder / "b.yml").write_text(page.format(name="unrated", ccf="N", core="C"), encoding="utf-8")
    report = {}
    found = list(ccfddl.read(Copy(tmp_path), TODAY, report=report))
    assert [(c.title, c.deadline.isoformat(), c.submit, c.key) for c in found] == [("good 2027", "2027-02-01", "paper", "ai-a-2027")]
    assert found[0].note == conf.TENTATIVE_NOTE and len(found[0].dates) == 4
    assert report["editions"]["set_aside"] == 1


def test_hci_rounds_are_one_edition_and_one_date_says_nothing(tmp_path):
    (tmp_path / "conferences").mkdir()
    row = "- {{title: {t}, year: 2027, link: 'https://e.org', deadline: '{d} 23:59:59', timezone: UTC-12, place: 'Rome, Italy'}}\n"
    (tmp_path / "conferences" / "e.yml").write_text(
        row.format(t="E (Round 1)", d="2026-10-01") + row.format(t="E (Round 2)", d="2027-02-01") + row.format(t="E - resubmission only", d="2027-01-15"),
        encoding="utf-8")
    found = list(hci_deadlines.read(Copy(tmp_path), TODAY))
    assert [(c.title, c.deadline.isoformat(), c.submit) for c in found] == [("E 2027", "2027-02-01", None)]


def listing(site, title="DIS", day="2027-02-01", start=dt.date(2027, 6, 1), url="https://dis.acm.org/", **more):
    day = dt.date.fromisoformat(day)
    return model.Listing(site=site, role="aggregator", key=title, url=f"https://github.com/{site}/{title}{start}", title=f"{title} 2027", listing="event",
                         deadline=day, official_url=url, event_start=start, kind="conference", submit="paper", area="computing",
                         dates=[{"date": day.isoformat(), "for": "paper", "track": "regular"}], **more)


def test_one_edition_on_two_lists_is_one_record_and_the_first_list_decides():
    for order in (("hci-deadlines", "ccfddl"), ("ccfddl", "hci-deadlines")):
        data = model.Dataset()
        for site in order:
            data.add(listing(site, title="ACM DIS" if site == "ccfddl" else "DIS", day="2027-02-01" if site == "hci-deadlines" else "2027-02-08"), TODAY)
        assert len(data.records) == 1 and data.records[0]["deadline"] == "2027-02-01"
        assert data.records[0]["dates"][0]["date"] == "2027-02-01"


def test_the_same_letters_are_not_the_same_congress():
    data = model.Dataset()
    data.add(listing("conference-map", "ESOC", url="https://chem.org/"), TODAY)
    data.add(listing("ccfddl", "ESOC", url="https://stroke.org/", start=dt.date(2027, 5, 1)), TODAY)
    assert len(data.records) == 2


def test_the_next_round_is_not_an_extension():
    data = model.Dataset()
    one = listing("ccfddl")
    data.add(one, TODAY)
    one.deadline = dt.date(2027, 5, 1)
    one.dates = one.dates + [{"date": "2027-05-01", "for": "paper", "track": "regular"}]
    record = data.add(one, dt.date(2027, 2, 2))
    assert record["deadline"] == "2027-05-01" and not record["extended"] and "previous_deadlines" not in record


def test_a_correction_ends_when_the_list_changes():
    one = listing("ccfddl")
    data = model.Dataset(corrections=[{"url": one.url, "deadline": "2027-02-06", "deadline_was": "2027-02-01"}])
    record = data.add(one, TODAY)
    assert (record["deadline"], record["dates"][0]["date"]) == ("2027-02-06", "2027-02-06")
    assert (record["sources"][0]["deadline"], record["sources"][0]["read_as"]) == ("2027-02-01", "2027-02-06")   # what the list gives stays visible
    assert data.add(listing("ccfddl", day="2027-02-09"), TODAY)["deadline"] == "2027-02-09" and "read_as" not in record["sources"][0]


def test_the_basis_says_which_list_and_needs_the_official_page():
    data = model.Dataset()
    record = data.add(listing("ccfddl"), TODAY)
    verify.verify(data.records, None, {})
    assert record["verification"] == {"status": "evidence", "signals": [{"source": "curated-list", "site": "ccfddl"}]}
    assert publish.basis(record) == "curated-list"
    assert publish.basis({**record, "official_url": None}) is None


def test_an_entry_is_found_by_its_acronym():
    entries = match.load_entries(Path(__file__).resolve().parents[2] / "references" / "journals")
    assert match.find_conference("DIS 2027", entries) == ("acm-dis", "series")
    assert match.find_conference("ACM SIGGRAPH 2027", entries) == ("acm-siggraph", "series")
    assert match.find_conference("XYZ 2027", entries) is None


def test_an_address_with_a_document_key_is_not_kept_for_a_date():
    assert conf.date_page("https://x.org/view?DocumentKey=example") is None
    assert conf.date_page("https://x.org/dates?id=3") == "https://x.org/dates?id=3"


def radar(*deadlines, **more):
    """The edition of one row of Venue Radar with these (type, datetime, more) deadlines."""
    rows = [{"type": t, "label": t, "datetime": d, **m} for t, d, m in deadlines]
    return venue_radar.edition_of({"id": "x-2027", "series": "X", "year": 2027, "title": "Conference X", "confidence": "confirmed",
                                   "website": "https://x.org/", "topics": ["Neuro/AI"], "conference_start": dt.date(2027, 6, 1),
                                   "conference_end": dt.date(2027, 6, 3), "location": "Rome, Italy", "deadlines": rows, **more})


def due(edition):
    one = conf.listing(edition, "venue-radar", "https://github.com/a/b/blob/main/data/conferences.yml#x-2027", TODAY)
    return one and (one.deadline.isoformat(), one.submit)


def test_venue_radar_estimates_are_left_out():
    paper = ("full_paper", "2027-02-04T23:59:00-12:00", {})
    assert due(radar(paper)) == ("2027-02-04", "paper")
    assert due(radar((*paper[:2], {"confidence": "estimated"}))) is None
    guessed = radar(paper, confidence="estimated")
    assert guessed.start is None and guessed.place is None and due(guessed) is None


def test_venue_radar_a_paper_waits_for_the_abstract_that_gates_it():
    paper = ("full_paper", "2027-02-04T23:59:00-12:00", {})
    assert due(radar(("abstract", "2027-02-01T23:59:00-12:00", {"gate_for": "full_paper"}), paper)) == ("2027-02-01", "paper")
    assert due(radar(("abstract", "2027-01-05T23:59:00-12:00", {"gate_for": "full_paper"}), paper)) is None    # closed to a new author
    assert due(radar(("abstract", "2027-01-05T23:59:00-12:00", {}), paper)) == ("2027-02-04", "paper")         # a route of its own


def test_venue_radar_leaves_out_what_not_every_author_can_answer():
    assert due(radar(("poster", "2027-02-04T23:59:00-12:00", {"label": "Poster abstracts (members only)"}))) is None
    assert due(radar(("workshop_paper", "2027-02-04T23:59:00-12:00", {}))) is None
    assert due(radar(("notification", "2027-02-04T23:59:00-12:00", {}))) is None


@pytest.mark.parametrize("row, expected", [
    ({"datetime": "2027-02-04T23:59:00-12:00"}, (dt.date(2027, 2, 4), "AoE")),
    ({"datetime": "2027-02-04T17:00:00+01:00"}, (dt.date(2027, 2, 4), "UTC+1")),
    ({"datetime": "2027-02-04T00:00:00+01:00"}, (dt.date(2027, 2, 3), "UTC+1")),
    ({"datetime": "2027-02-04T23:59:00-12:00", "time_precision": "date"}, (dt.date(2027, 2, 4), "unstated")),
    ({"datetime": None}, None),
])
def test_venue_radar_last_day(row, expected):
    assert venue_radar.day_of(row) == expected


def test_venue_radar_reads_the_file_and_uses_the_present_name(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "conferences.yml").write_text("""
- id: lod-2027
  series: LOD
  short_title: AIS 2027 (formerly LOD)
  year: 2027
  title: Conference on Artificial Intelligence and Science
  confidence: confirmed
  website: https://ais2027.example.org/
  topics: [Machine Learning]
  conference_start: 2027-09-20
  conference_end: 2027-09-24
  location: Siena, Italy
  deadlines:
  - {type: full_paper, label: Papers, datetime: "2027-04-15T23:59:00-12:00"}
""", encoding="utf-8")
    report = {}
    (one,) = venue_radar.read(Copy(tmp_path), TODAY, report=report)
    assert "AIS 2027" in one.title and "LOD" not in one.title and one.url.endswith("/data/conferences.yml#lod-2027")
    assert report["editions"] == {"listed": 1, "read": 1, "pages_not_read": 0}
