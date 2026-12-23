"""The verification status of a call: entry, evidence or unverified.

The spine here is a few rows written for the tests, in the shape
scripts/spine/build_spine.py gives the real one. No journal in it is real and
no test uses the network.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import validate_calls  # noqa: E402
from cfp import publish, verify  # noqa: E402
from test_calls import HOME, ROWS, L, _fake_site, _run, journals  # noqa: E402,F401

@pytest.fixture(autouse=True)
def _write_every_record(monkeypatch):
    """These tests are about reading and joining; the rule on what is written has test_calls_publish.py."""
    monkeypatch.setattr(publish, "written", lambda record: True)
    monkeypatch.setattr(publish, "NOT_USED", {})


TODAY = dt.date(2026, 12, 22)

# issn_l, display_name, publisher, homepage, type, is_in_doaj, jufo_level, norway_level, cas_zone
SPINE_ROWS = [
    ("11110001", "Deep Field Studies", "Lantern Press", "https://journals.lantern.example.org/dfs", "journal", 1, "0", "1", "4 [700/795]"),
    ("11110002", "Quiet Logic Review", None, None, "journal", 0, None, None, None),
    ("11110003", "Meridian", "Harbour Press", "https://meridian.example.org/", "journal", 0, "1", None, None),
    ("11110004", "Northern Letters", "First Press", "https://first.example.org/nl", "journal", 0, "2", "2", None),
    ("11110005", "Northern Letters", "Second Press", "https://second.example.net/letters", "journal", 0, None, "X", None),
    ("11110006", "Example Graduate Conference", "Proceedings House", None, "conference", 0, None, None, None),
    ("11110007", "Slow Thought Yearbook", "Lantern Press", None, "book series", 0, "1", None, None),
]


@pytest.fixture()
def spine(tmp_path):
    path = tmp_path / "spine.db"
    db = sqlite3.connect(path)
    db.execute("create table journals (issn_l text primary key, display_name text, publisher text, homepage text, type text, "
               "is_in_doaj integer, jufo_level text, norway_level text, cas_zone text, retraction_count integer, built_on text)")
    db.execute("create table issn_index (issn text primary key, issn_l text)")
    for row in SPINE_ROWS:
        db.execute("insert into journals values (?,?,?,?,?,?,?,?,?,3,'2026-07-13')", row)
        db.execute("insert into issn_index values (?,?)", (row[0], row[0]))
    db.execute("insert into issn_index values ('22220005', '11110005')")
    db.commit()
    db.close()
    return verify.Spine.open(path)


# in the shape scripts/spine/build_institutions.py writes; no institution here is real
INSTITUTIONS = {"released": "2026-12-14", "organizations": [
    {"id": "0aaaaaa11", "name": "University of Somewhere", "hosts": ["somewhere-u.example", "uni-somewhere.example"],
     "names": ["Universität Irgendwo"]},
    {"id": "0bbbbbb22", "name": "Somewhere Doubt Laboratory School", "hosts": ["lab.uni-somewhere.example"], "names": []},
    {"id": "0cccccc33", "name": "Riverton College", "hosts": ["riverton.pages.example"], "names": []},
    {"id": "0dddddd44", "name": "Twin Campus University North", "hosts": ["twin-campus.example"], "names": ["Twin Campus University"]},
    {"id": "0eeeeee55", "name": "Twin Campus University South", "hosts": ["twin-campus.example"], "names": ["Twin Campus University"]},
    {"id": "0ffffff66", "name": "Somewhere", "hosts": [], "names": []},
]}


@pytest.fixture()
def institutions(tmp_path):
    path = tmp_path / "institutions.json"
    path.write_text(json.dumps(INSTITUTIONS), encoding="utf-8")
    return verify.Institutions.open(path)


@pytest.fixture()
def societies(tmp_path):
    folder = tmp_path / "societies"
    folder.mkdir()
    table = "| **Type** | {kind} |\n| **URL** | {url} |\n"
    (folder / "slow-thought-society.md").write_text(table.format(kind="Society", url="https://www.slowthought.example/"), encoding="utf-8")
    (folder / "harbour-press.md").write_text(table.format(kind="Publisher", url="https://harbourpress.example/"), encoding="utf-8")
    (folder / "shared-site-society.md").write_text(table.format(kind="Society", url="https://pages.example/our-society"), encoding="utf-8")
    (folder / "TEMPLATE.md").write_text(table.format(kind="Society", url="https://template.example/"), encoding="utf-8")
    return folder


# ---------- a journal with no entry ----------


def test_a_journal_found_by_name_lists_its_sources_and_levels_as_they_stand(spine):
    found = verify.find_journal(spine, "Deep Field Studies")
    assert found == {
        "status": "evidence", "matched_by": "name", "issn_l": "1111-0001", "name": "Deep Field Studies",
        "publisher": "Lantern Press",
        "signals": [{"source": "openalex", "type": "journal"}, {"source": "doaj"}, {"source": "jufo", "level": "0"},
                    {"source": "norwegian-register", "level": "1"}, {"source": "cas", "zone": "4"}],
        "as_of": "2026-07-13"}


def test_a_lowest_level_is_listed_like_any_other_and_nothing_is_said_about_it(spine):
    found = verify.find_journal(spine, "Deep Field Studies")
    assert {"source": "jufo", "level": "0"} in found["signals"]
    assert set(found) == {"status", "matched_by", "issn_l", "name", "publisher", "signals", "as_of"}
    assert all(set(s) <= {"source", "type", "level", "zone"} for s in found["signals"])


def test_a_journal_only_openalex_holds_says_only_that(spine):
    found = verify.find_journal(spine, "Quiet Logic Review")
    assert found["signals"] == [{"source": "openalex", "type": "journal"}] and "publisher" not in found


def test_retractions_are_not_a_signal(spine):
    assert "retraction" not in json.dumps(verify.find_journal(spine, "Deep Field Studies"))


def test_a_name_the_spine_does_not_hold_is_unverified(spine):
    assert verify.find_journal(spine, "Journal of Things Nobody Indexed") == {"status": "unverified", "reason": verify.NOT_IN_SPINE}


def test_a_one_word_name_needs_the_address_or_an_issn(spine):
    assert verify.find_journal(spine, "Meridian") == {"status": "unverified", "reason": verify.ONE_WORD}
    assert verify.find_journal(spine, "Meridian", "https://elsewhere.example.com/meridian")["status"] == "unverified"
    by_address = verify.find_journal(spine, "Meridian", "https://www.meridian.example.org/calls/2027")
    assert (by_address["matched_by"], by_address["issn_l"]) == ("name-and-address", "1111-0003")
    assert verify.find_journal(spine, "Meridian", issn="1111-0003")["matched_by"] == "issn"


def test_a_name_two_journals_share_is_not_guessed(spine):
    assert verify.find_journal(spine, "Northern Letters") == {"status": "unverified", "reason": verify.SHARED_NAME}
    by_address = verify.find_journal(spine, "Northern Letters", "https://second.example.net/letters/cfp")
    assert by_address["issn_l"] == "1111-0005" and {"source": "norwegian-register", "level": "X"} in by_address["signals"]
    by_issn = verify.find_journal(spine, "Northern Letters", issn="2222-0005")
    assert (by_issn["matched_by"], by_issn["issn_l"]) == ("issn", "1111-0005")


def test_an_issn_the_spine_does_not_hold_is_unverified_not_matched_by_name(spine):
    assert verify.find_journal(spine, "Deep Field Studies", issn="9999-9999") == {"status": "unverified", "reason": verify.ISSN_NOT_FOUND}


def test_a_book_series_or_a_conference_of_that_name_is_not_the_journal(spine):
    assert verify.find_journal(spine, "Slow Thought Yearbook")["status"] == "unverified"
    assert verify.find_journal(spine, "Example Graduate Conference")["status"] == "unverified"


# ---------- a call that names no journal ----------


@pytest.mark.parametrize("address, signals", [
    ("https://philosophy.somewhere.edu/workshop", [{"source": "address", "kind": "academic-domain", "host": "philosophy.somewhere.edu"}]),
    ("https://www.phil.ox.ac.uk/events/1", [{"source": "address", "kind": "academic-domain", "host": "phil.ox.ac.uk"}]),
    ("https://www.ntu.edu.sg/x", [{"source": "address", "kind": "academic-domain", "host": "ntu.edu.sg"}]),
    ("https://meetings.slowthought.example/2027",
     [{"source": "address", "kind": "society-domain", "host": "meetings.slowthought.example", "society": "slow-thought-society"}]),
])
def test_what_an_address_can_show(societies, address, signals):
    assert verify.address_signals(address, verify.load_societies(societies)) == signals


@pytest.mark.parametrize("address", [
    None,
    "https://sites.google.com/view/a-workshop",
    "https://www.uni-somewhere.de/philosophie/tagung",     # a university, but the name of the domain does not say so
    "https://education.example.com/conference",
    "https://someedu.org/",
    "https://harbourpress.example/events",                  # a publisher in the registry is not a society
    "https://template.example/",
    "https://pages.example/somebody-else",                  # a society whose page sits under a path on a shared site
])
def test_what_an_address_cannot_show(societies, address):
    assert verify.address_signals(address, verify.load_societies(societies)) == []


def _verified(record, spine=None, institutions=None, societies=None, issns=None):
    record = {"class": "standalone", **record}
    verify.verify([record], spine, societies or {}, issns, institutions)
    return record["verification"]


def test_an_event_with_nothing_to_check_is_unverified(spine, institutions):
    record = {"kind": "conference", "series": None, "official_url": None}
    assert _verified(record, spine, institutions) == {"status": "unverified", "reason": verify.NOTHING_FOUND}
    # and it says so when one of the two lists was not there to be asked
    assert _verified(record, spine) == {"status": "unverified", "reason": verify.NOT_ALL_CHECKED}
    assert _verified(record, None, institutions) == {"status": "unverified", "reason": verify.NOT_ALL_CHECKED}
    # what a full run found stands on a later run without the lists
    assert _verified({**record, "verification": {"status": "unverified", "reason": verify.NOTHING_FOUND}})["reason"] == verify.NOTHING_FOUND


def test_a_series_that_is_a_conference_source_in_the_spine(spine, institutions):
    found = _verified({"kind": "conference", "series": "Example Graduate Conference", "official_url": None}, spine, institutions)
    assert found == {"status": "evidence", "matched_by": "name", "issn_l": "1111-0006", "name": "Example Graduate Conference",
                     "publisher": "Proceedings House", "as_of": "2026-07-13", "signals": [{"source": "openalex", "type": "conference"}]}
    assert verify.rests_on(found) == "spine"
    # a journal of the same name as a series is not the series
    assert _verified({"kind": "workshop", "series": "Deep Field Studies", "official_url": None}, spine, institutions)["status"] == "unverified"


# ---------- the institution list ----------


def test_the_parts_of_a_listed_host_longest_first_and_last_first():
    assert verify.spans("Department of Doubt, University of Somewhere, Freedonia") == [
        "Department of Doubt, University of Somewhere, Freedonia",
        "University of Somewhere, Freedonia", "Department of Doubt, University of Somewhere",
        "Freedonia", "University of Somewhere", "Department of Doubt"]
    assert "Riverton College" in verify.spans("The Centre for Slow Thought (CST) at Riverton College")
    assert "Riverton College" in verify.spans("Harbour Institute and Riverton College")
    assert "Riverton College" in verify.spans("Harbour Institute - Riverton College")
    assert verify.spans(None) == [] and verify.spans("  ") == []


@pytest.mark.parametrize("address, name, domain", [
    ("https://www.uni-somewhere.example/philosophie/tagung", "University of Somewhere", "uni-somewhere.example"),
    ("https://doubt.phil.uni-somewhere.example/2027", "University of Somewhere", "uni-somewhere.example"),
    ("https://www.somewhere-u.example/x", "University of Somewhere", "somewhere-u.example"),   # from the record's `domains`
    ("https://lab.uni-somewhere.example/cfp", "Somewhere Doubt Laboratory School", "lab.uni-somewhere.example"),  # the nearest host decides
    ("https://riverton.pages.example/", "Riverton College", "riverton.pages.example"),
])
def test_an_address_on_a_host_an_institution_gives_as_its_own(institutions, address, name, domain):
    org, host = institutions.by_address(address)
    assert (org["name"], host) == (name, domain)


@pytest.mark.parametrize("address", [
    None,
    "https://another-workshop.pages.example/",          # the site that hosts an institution's page is not the institution
    "https://pages.example/",
    "https://www.twin-campus.example/events",           # two institutions give this host: not guessed
    "https://uni-somewhere.example.net/",
    "https://notuni-somewhere.example/",
])
def test_an_address_the_institution_list_does_not_settle(institutions, address):
    assert institutions.by_address(address) is None


@pytest.mark.parametrize("listed, name, listed_as", [
    ("University of Somewhere", "University of Somewhere", "University of Somewhere"),
    ("Department of Doubt, University of Somewhere", "University of Somewhere", "University of Somewhere"),
    ("Institut für Zweifel, Universität Irgendwo, Freedonia", "University of Somewhere", "Universität Irgendwo"),
    ("Centre for Slow Thought (CST), Riverton College", "Riverton College", "Riverton College"),
    ("The Harbour Institute at Riverton College", "Riverton College", "Riverton College"),
    ("Department of Doubt, Twin Campus University, North", "Twin Campus University North", "Twin Campus University, North"),
])
def test_a_listed_host_that_holds_the_full_name_of_one_institution(institutions, listed, name, listed_as):
    org, span = institutions.by_listing(listed)
    assert (org["name"], span) == (name, listed_as)


@pytest.mark.parametrize("listed", [
    None,
    "Department of Doubt, Twin Campus University",       # two institutions bear this name
    "Somewhere",                                         # an institution of one word is not matched on its name
    "SDL",
    "University of Somewhere Else",
    "Friends of the University of Somewhere Society",    # the name is inside a longer one, not a part of its own
    "Riverbank Reading Circle",
])
def test_a_listed_host_the_institution_list_does_not_settle(institutions, listed):
    assert institutions.by_listing(listed) is None


def test_an_institution_signal_says_what_it_was_matched_on(institutions):
    record = {"kind": "workshop", "official_url": "https://phil.uni-somewhere.example/w", "organizer": "Department of Doubt, Riverton College"}
    assert verify.institution_signals(record, institutions) == [
        {"source": "ror", "basis": "address", "id": "0aaaaaa11", "name": "University of Somewhere",
         "domain": "uni-somewhere.example", "as_of": "2026-12-14"},
        {"source": "ror", "basis": "listed-host", "id": "0cccccc33", "name": "Riverton College",
         "listed_as": "Riverton College", "as_of": "2026-12-14"}]


def test_what_evidence_rests_on(spine, institutions):
    own_page = _verified({"kind": "workshop", "official_url": "https://phil.uni-somewhere.example/w", "organizer": None}, spine, institutions)
    listed = _verified({"kind": "workshop", "official_url": "https://a-workshop.example.com/", "organizer": "Riverton College"}, spine, institutions)
    assert (own_page["status"], verify.rests_on(own_page)) == ("evidence", "address")
    assert (listed["status"], verify.rests_on(listed)) == ("evidence", "listing")
    assert set(listed) == {"status", "signals"} and [s["basis"] for s in listed["signals"]] == ["listed-host"]
    assert verify.rests_on({"status": "unverified", "reason": verify.NOTHING_FOUND}) is None
    assert verify.rests_on({"status": "entry"}) is None


def test_a_journal_the_spine_does_not_hold_can_still_show_where_its_call_is(spine, institutions):
    record = {"kind": "journal-call", "venue_name": "Somewhere Student Review of Doubt",
              "official_url": "https://journals.uni-somewhere.example/ssrd", "organizer": None}
    found = _verified(record, spine, institutions)
    assert found == {"status": "evidence", "spine": verify.NOT_IN_SPINE, "signals": [
        {"source": "ror", "basis": "address", "id": "0aaaaaa11", "name": "University of Somewhere",
         "domain": "uni-somewhere.example", "as_of": "2026-12-14"}]}
    assert verify.rests_on(found) == "address"
    # the same journal on an address that shows nothing stays unverified, for the spine's reason
    assert _verified({**record, "official_url": "https://ssrd.example.com/"}, spine, institutions) == {
        "status": "unverified", "reason": verify.NOT_IN_SPINE}
    # an academic ending of the domain counts for a journal as it does for an event
    by_ending = _verified({**record, "official_url": "https://journals.somewhere.edu/ssrd"}, spine, institutions)
    assert (by_ending["spine"], by_ending["signals"]) == (
        verify.NOT_IN_SPINE, [{"source": "address", "kind": "academic-domain", "host": "journals.somewhere.edu"}])


def test_a_journal_found_in_the_spine_also_lists_what_its_call_s_address_shows(spine, institutions):
    record = {"kind": "special-issue", "venue_name": "Deep Field Studies",
              "official_url": "https://phil.uni-somewhere.example/dfs-issue", "organizer": None}
    found = _verified(record, spine, institutions)
    assert (found["matched_by"], found["issn_l"]) == ("name", "1111-0001") and "spine" not in found
    assert [s["source"] for s in found["signals"]] == ["openalex", "doaj", "jufo", "norwegian-register", "cas", "ror"]
    assert verify.rests_on(found) == "spine"
    # for the list of candidates, what is said of the journal leaves the call's address out
    assert [s["source"] for s in verify.spine_part(found)["signals"]] == ["openalex", "doaj", "jufo", "norwegian-register", "cas"]
    assert verify.spine_part({"status": "evidence", "spine": verify.ONE_WORD, "signals": [{"source": "address"}]}) == {
        "status": "unverified", "reason": verify.ONE_WORD}


def test_without_the_institution_list_its_signals_are_kept_while_the_record_says_the_same(institutions):
    record = {"kind": "workshop", "official_url": "https://phil.uni-somewhere.example/w", "organizer": "Department of Doubt, Riverton College"}
    with_list = _verified(record, None, institutions)
    assert _verified({**record, "verification": with_list}) == with_list
    # the call moved to another site: the address signal goes, the listed host stays
    moved = _verified({**record, "official_url": "https://a-workshop.example.com/", "verification": with_list})
    assert [s["basis"] for s in moved["signals"]] == ["listed-host"]
    # the listing names another host: that signal goes too, and nothing new is claimed
    renamed = _verified({**record, "official_url": None, "organizer": "Harbour Institute", "verification": with_list})
    assert renamed == {"status": "unverified", "reason": verify.NOT_ALL_CHECKED}


# ---------- through the command ----------


def _spine_path(spine):
    return ["--spine", str(spine.path)]


def test_every_record_gets_a_status_and_none_is_dropped(tmp_path, journals, monkeypatch, spine, societies):  # noqa: F811
    rows = ROWS + [L(url=HOME + "/event/show/301", title="CFP: Reading Group on Doubt", listing="event",
                     deadline=dt.date(2027, 3, 1), official_url="https://philosophy.somewhere.edu/doubt")]
    data, load = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=rows)}, *_spine_path(spine),
                      "--societies", str(societies))
    calls = {c["id"]: c for c in load("calls.json")["calls"]}
    assert len(calls) == len(rows)
    assert {k: v["verification"]["status"] for k, v in calls.items()} == {
        "philevents-101": "entry",        # special issue of a journal that has an entry
        "philevents-102": "evidence",     # special issue of a journal the spine holds
        "philevents-103": "unverified",   # a prize: no journal, no series, no address
        "philevents-201": "entry",        # a workshop whose series has an entry
        "philevents-202": "evidence",     # a conference whose series is a conference source in the spine
        "philevents-301": "evidence",     # nothing but an address on an academic domain
    }
    assert calls["philevents-101"]["verification"] == {"status": "entry"}
    assert calls["philevents-102"]["verification"]["issn_l"] == "1111-0001"
    assert calls["philevents-301"]["verification"] == {
        "status": "evidence", "signals": [{"source": "address", "kind": "academic-domain", "host": "philosophy.somewhere.edu"}]}
    candidate = load("venue-candidates.json")["journals"][0]
    assert candidate["name"] == "Deep Field Studies" and candidate["verification"]["issn_l"] == "1111-0001"
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures == 0, lines


def test_without_the_spine_nothing_is_claimed_and_what_was_found_before_is_kept(tmp_path, journals, monkeypatch, spine):  # noqa: F811
    sites = {"philevents": _fake_site(rows=ROWS)}
    data, load = _run(tmp_path, journals, monkeypatch, sites)
    first = {c["id"]: c["verification"] for c in load("calls.json")["calls"]}
    assert first["philevents-102"] == {"status": "unverified", "reason": verify.NO_SPINE}
    assert first["philevents-101"] == {"status": "entry"}
    assert validate_calls.validate(data, journals, TODAY)[0] == 0

    _run(tmp_path, journals, monkeypatch, sites, "--no-read", *_spine_path(spine))
    with_spine = {c["id"]: c["verification"] for c in load("calls.json")["calls"]}
    assert with_spine["philevents-102"]["status"] == "evidence" and with_spine["philevents-202"]["status"] == "evidence"

    _run(tmp_path, journals, monkeypatch, sites, "--no-read")
    assert {c["id"]: c["verification"] for c in load("calls.json")["calls"]} == with_spine


def test_the_institution_list_through_the_command(tmp_path, journals, monkeypatch, spine, institutions, capsys):  # noqa: F811
    rows = ROWS + [
        L(url=HOME + "/event/show/301", title="CFP: Reading Group on Doubt", deadline=dt.date(2027, 3, 1),
          official_url="https://doubt.phil.uni-somewhere.example/2027"),
        L(url=HOME + "/event/show/302", title="CFP: Colloquium on Hesitation", deadline=dt.date(2027, 3, 2),
          organizer="Department of Doubt, Riverton College"),
        L(url=HOME + "/event/show/303", title="CFP: Somewhere Student Review of Doubt, Issue 3", listing="publication",
          kind="journal-call", venue_name="Somewhere Student Review of Doubt", deadline=dt.date(2027, 3, 3),
          official_url="https://journals.uni-somewhere.example/ssrd"),
    ]
    sites = {"philevents": _fake_site(rows=rows)}
    where = [*_spine_path(spine), "--institutions", str(institutions.path)]
    data, load = _run(tmp_path, journals, monkeypatch, sites, *where)
    printed = capsys.readouterr().out
    assert "the spine 2, the call's own address 2, a page of the host that a reviewer found 0, the host its listing names and nothing else 1" in printed
    assert "institution list: " in printed and "ROR release 2026-12-14" in printed
    calls = {c["id"]: c["verification"] for c in load("calls.json")["calls"]}
    assert [s["basis"] for s in calls["philevents-301"]["signals"]] == ["address"]
    assert [s["basis"] for s in calls["philevents-302"]["signals"]] == ["listed-host"]
    assert calls["philevents-303"]["spine"] == verify.NOT_IN_SPINE and calls["philevents-303"]["signals"][0]["id"] == "0aaaaaa11"
    # the candidate list says of the journal what the spine says, not where one call was posted
    candidate = {j["name"]: j for j in load("venue-candidates.json")["journals"]}["Somewhere Student Review of Doubt"]
    assert candidate["verification"] == {"status": "unverified", "reason": verify.NOT_IN_SPINE}
    assert validate_calls.validate(data, journals, TODAY)[0] == 0

    # a later run on a machine with neither list writes the same file
    before = (data / "calls.json").read_text(encoding="utf-8")
    _run(tmp_path, journals, monkeypatch, sites, "--no-read")
    assert "institution signals are kept as they were" in capsys.readouterr().out
    assert (data / "calls.json").read_text(encoding="utf-8") == before


def test_a_page_of_the_host_that_a_reviewer_found(tmp_path, journals, monkeypatch, institutions, capsys):  # noqa: F811
    rows = [L(url=HOME + "/event/show/302", title="CFP: Colloquium on Hesitation", deadline=dt.date(2027, 3, 2),
              organizer="Department of Doubt, Riverton College"),
            L(url=HOME + "/event/show/303", title="CFP: Symposium on Second Thoughts", deadline=dt.date(2027, 3, 3),
              organizer="University of Somewhere")]
    sites = {"philevents": _fake_site(rows=rows)}
    where = ["--institutions", str(institutions.path)]
    data, load = _run(tmp_path, journals, monkeypatch, sites, *where)
    assert {verify.rests_on(c["verification"]) for c in load("calls.json")["calls"]} == {"listing"}

    (data / "overrides.json").write_text(json.dumps({"calls": [
        {"url": HOME + "/event/show/302", "host_page": "https://riverton.pages.example/events/hesitation", "read": "2026-12-23",
         "why": "The college's events page lists the colloquium under this title for March 2027."},
        {"url": HOME + "/event/show/303", "host_page": "https://a-workshop.example.com/second-thoughts", "read": "2026-12-23",
         "why": "A page that names the symposium, on a site that is not the university's."}]}), encoding="utf-8")
    capsys.readouterr()
    _run(tmp_path, journals, monkeypatch, sites, "--no-read", *where)
    printed = capsys.readouterr().out
    assert "a page of the host that a reviewer found 1," in printed
    assert "host page not on a host of the institution list, no signal: philevents-303" in printed
    calls = {c["id"]: c["verification"] for c in load("calls.json")["calls"]}
    assert calls["philevents-302"]["signals"][0] == {
        "source": "ror", "basis": "host-page", "id": "0cccccc33", "name": "Riverton College", "domain": "riverton.pages.example",
        "page": "https://riverton.pages.example/events/hesitation", "read": "2026-12-23", "as_of": "2026-12-14"}
    assert verify.rests_on(calls["philevents-302"]) == "host-page" and verify.rests_on(calls["philevents-303"]) == "listing"
    assert validate_calls.validate(data, journals, TODAY)[0] == 0

    # without the list the signal stays for as long as the reviewer gives that page
    before = (data / "calls.json").read_text(encoding="utf-8")
    _run(tmp_path, journals, monkeypatch, sites, "--no-read")
    assert (data / "calls.json").read_text(encoding="utf-8") == before
    (data / "overrides.json").write_text(json.dumps({"calls": []}), encoding="utf-8")
    _run(tmp_path, journals, monkeypatch, sites, "--no-read")
    assert verify.rests_on({c["id"]: c["verification"] for c in load("calls.json")["calls"]}["philevents-302"]) == "listing"


@pytest.mark.parametrize("item, message", [
    ({"host_page": "https://riverton.pages.example/e", "why": "The page lists it."}, "read"),
    ({"host_page": "not an address", "read": "2026-12-23", "why": "The page lists it."}, "host_page"),
    ({"read": "2026-12-23", "why": "The page lists it."}, "host_page"),
])
def test_validator_refuses_a_host_page_without_its_address_or_date(tmp_path, journals, monkeypatch, item, message):  # noqa: F811
    data, _ = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=ROWS)})
    (data / "overrides.json").write_text(json.dumps({"calls": [{"url": HOME + "/event/show/201", **item}]}), encoding="utf-8")
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures >= 1 and any(message in line for line in lines), lines


RIVERTON = {"ror": "0cccccc33", "host": "riverton.example", "page": "https://riverton.pages.example/", "read": "2026-12-23",
            "why": "The host the registry gives redirects to this one."}


def test_a_host_a_reviewer_added_to_an_institution(tmp_path, journals, monkeypatch, institutions, capsys):  # noqa: F811
    rows = [L(url=HOME + "/event/show/302", title="CFP: Colloquium on Hesitation", deadline=dt.date(2027, 3, 2),
              organizer="Department of Doubt, Riverton College", official_url="https://events.riverton.example/hesitation")]
    sites = {"philevents": _fake_site(rows=rows)}
    where = ["--institutions", str(institutions.path)]
    data, load = _run(tmp_path, journals, monkeypatch, sites, *where)
    assert verify.rests_on(load("calls.json")["calls"][0]["verification"]) == "listing"

    (data / "overrides.json").write_text(json.dumps({"institution_hosts": [
        RIVERTON, {**RIVERTON, "host": "somewhere-u.example"}, {**RIVERTON, "ror": "0zzzzzz99", "host": "nobody.example"}]}),
        encoding="utf-8")
    capsys.readouterr()
    _run(tmp_path, journals, monkeypatch, sites, "--no-read", *where)
    printed = capsys.readouterr().out
    assert "not added: somewhere-u.example: the list already gives this host (University of Somewhere)" in printed
    assert "not added: nobody.example: no institution 0zzzzzz99 in the list" in printed
    found = load("calls.json")["calls"][0]["verification"]
    assert found["signals"][0] == {
        "source": "ror", "basis": "address", "id": "0cccccc33", "name": "Riverton College", "domain": "riverton.example",
        "host_from": "reviewer", "as_of": "2026-12-14"}
    assert verify.rests_on(found) == "address"
    assert validate_calls.validate(data, journals, TODAY)[0] == 0

    before = (data / "calls.json").read_text(encoding="utf-8")
    _run(tmp_path, journals, monkeypatch, sites, "--no-read")
    assert (data / "calls.json").read_text(encoding="utf-8") == before


def test_a_host_the_registry_gives_is_not_marked_as_added(institutions):
    institutions.add_hosts([RIVERTON])
    signals = verify.institution_signals({"official_url": "https://uni-somewhere.example/x"}, institutions)
    assert signals and "host_from" not in signals[0]


@pytest.mark.parametrize("items, message", [
    ([{**RIVERTON, "ror": "https://ror.org/0cccccc33"}], "ror must be"),
    ([{**RIVERTON, "host": "www.riverton.example"}], "host must be"),
    ([{**RIVERTON, "host": "riverton.example/events"}], "host must be"),
    ([RIVERTON, RIVERTON], "given twice"),
    ([{**RIVERTON, "why": " "}], "why must say"),
    ([{**RIVERTON, "read": "yesterday"}], "read"),
    ([{k: v for k, v in RIVERTON.items() if k != "page"}], "page"),
])
def test_validator_refuses_an_institution_host_that_is_not_shown(tmp_path, journals, monkeypatch, items, message):  # noqa: F811
    data, _ = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=ROWS)})
    (data / "overrides.json").write_text(json.dumps({"institution_hosts": items}), encoding="utf-8")
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures >= 1 and any(message in line for line in lines), lines


def test_a_reviewer_s_issn_settles_a_shared_name(tmp_path, journals, monkeypatch, spine):  # noqa: F811
    rows = [L(url=HOME + "/event/show/401", title="CFP: Winter Light - Special Issue of Northern Letters",
              listing="publication", deadline=dt.date(2027, 2, 1))]
    sites = {"philevents": _fake_site(rows=rows)}
    data, load = _run(tmp_path, journals, monkeypatch, sites, *_spine_path(spine))
    assert load("calls.json")["calls"][0]["verification"] == {"status": "unverified", "reason": verify.SHARED_NAME}
    (data / "overrides.json").write_text(json.dumps({"venues": [
        {"name": "Northern Letters", "issn": "1111-0004", "why": "The ISSN printed on the journal's own page."}]}), encoding="utf-8")
    _run(tmp_path, journals, monkeypatch, sites, "--no-read", *_spine_path(spine))
    found = load("calls.json")["calls"][0]["verification"]
    assert (found["status"], found["matched_by"], found["publisher"]) == ("evidence", "issn", "First Press")
    assert validate_calls.validate(data, journals, TODAY)[0] == 0


def test_a_call_that_gains_an_entry_becomes_entry(tmp_path, journals, monkeypatch, spine):  # noqa: F811
    sites = {"philevents": _fake_site(rows=ROWS)}
    data, load = _run(tmp_path, journals, monkeypatch, sites, *_spine_path(spine))
    (journals / "philosophy" / "deep-field-studies.md").write_text("# Deep Field Studies\n", encoding="utf-8")
    _run(tmp_path, journals, monkeypatch, sites, "--no-read", *_spine_path(spine))
    assert {c["id"]: c for c in load("calls.json")["calls"]}["philevents-102"]["verification"] == {"status": "entry"}


# ---------- the validator ----------


def _break(data, change):
    path = data / "calls.json"
    content = json.loads(path.read_text(encoding="utf-8"))
    change({c["id"]: c for c in content["calls"]})
    path.write_text(json.dumps(content), encoding="utf-8")


@pytest.mark.parametrize("change, message", [
    (lambda c: c["philevents-103"].pop("verification"), "missing field 'verification'"),
    (lambda c: c["philevents-103"]["verification"].update(status="predatory"), "status 'predatory' is not one of"),
    (lambda c: c["philevents-103"].update(verification={"status": "unverified"}), "says why in one line"),
    (lambda c: c["philevents-103"].update(verification={"status": "entry"}), "exactly when the call belongs to an entry"),
    (lambda c: c["philevents-101"].update(verification={"status": "unverified", "reason": "not looked up"}), "exactly when the call belongs to an entry"),
    (lambda c: c["philevents-102"]["verification"].update(signals=[]), "lists what was found"),
    (lambda c: c["philevents-102"]["verification"]["signals"].append({"source": "a-blacklist"}), "source 'a-blacklist' is not one of"),
    (lambda c: c["philevents-102"]["verification"]["signals"].append({"source": "jufo", "level": "low"}), "level 'low' is not one of"),
    (lambda c: c["philevents-102"]["verification"]["signals"][2].update(comment="the lowest level"), "a 'jufo' signal has only"),
    (lambda c: c["philevents-102"]["verification"].update(verdict="doubtful"), "unknown field 'verdict'"),
    (lambda c: c["philevents-102"]["verification"].pop("issn_l"), "gives its ISSN-L"),
    (lambda c: c["philevents-102"]["verification"].update(matched_by="a guess"), "matched_by 'a guess' is not one of"),
    (lambda c: c["philevents-102"]["verification"].update(spine=verify.NOT_IN_SPINE), "gives no reason for not being found there"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].pop("id"), "gives the ROR id"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].update(id="not-an-id"), "gives the ROR id"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].pop("name"), "gives the name of the institution"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].update(basis="a hunch"), "basis 'a hunch' is not one of"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].pop("listed_as"), "gives 'listed_as' and not 'domain'"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].update(domain="riverton.pages.example"), "gives 'listed_as' and not 'domain'"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].update(standing="reputable"), "a 'ror' signal has only"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].update(page="https://riverton.pages.example/e"), "only a 'ror' signal on the basis 'host-page'"),
    (lambda c: c["philevents-201x"]["verification"]["signals"][0].update(basis="host-page", domain="riverton.pages.example"), "gives 'domain' and not 'listed_as'"),
    (lambda c: c["philevents-201x"]["verification"].update(spine="it looked fine"), "one of the reasons a journal is not found"),
    (lambda c: c["philevents-201x"]["verification"].update(name="Riverton College"), "carries the signals and, for a journal"),
])
def test_validator_refuses(tmp_path, journals, monkeypatch, spine, institutions, change, message):  # noqa: F811
    rows = ROWS + [L(url=HOME + "/event/show/201x", title="CFP: Colloquium on Hesitation", deadline=dt.date(2027, 3, 2),
                     organizer="Department of Doubt, Riverton College")]
    data, _ = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=rows)}, *_spine_path(spine),
                   "--institutions", str(institutions.path))
    assert validate_calls.validate(data, journals, TODAY)[0] == 0
    _break(data, change)
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures >= 1 and any(message in line for line in lines), lines


@pytest.mark.parametrize("venues, message", [
    ([{"name": "Northern Letters", "issn": "11110004x", "why": "read on the journal's page"}], "issn must be an ISSN"),
    ([{"name": "Northern Letters", "issn": "1111-0004"}], "missing field 'why'"),
])
def test_validator_refuses_an_issn_override_without_its_reason(tmp_path, journals, monkeypatch, venues, message):  # noqa: F811
    data, _ = _run(tmp_path, journals, monkeypatch, {"philevents": _fake_site(rows=ROWS)})
    (data / "overrides.json").write_text(json.dumps({"venues": venues}), encoding="utf-8")
    failures, lines = validate_calls.validate(data, journals, TODAY)
    assert failures >= 1 and any(message in line for line in lines), lines


def test_the_committed_data_gives_every_record_a_status():
    calls = json.loads((validate_calls.DATA / "calls.json").read_text(encoding="utf-8"))["calls"]
    assert all(c["verification"]["status"] in verify.STATUSES for c in calls)
    assert sum(verify.counts(calls).values()) == len(calls)
