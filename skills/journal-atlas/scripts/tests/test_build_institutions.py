"""The institution list is cut from a ROR data dump: which records and which of their fields.

The dump here is a few records written for the tests, in the shape of ROR's
schema v2. No organization in it is real and no test uses the network.
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "spine"))

import build_institutions  # noqa: E402
from cfp import verify  # noqa: E402


def _record(ror_id, display, *, types=("education",), status="active", links=(), domains=(), other=()):
    names = [{"value": display, "types": ["ror_display", "label"], "lang": "en"}]
    names += [{"value": value, "types": [kind], "lang": None} for value, kind in other]
    return {"id": f"https://ror.org/{ror_id}", "status": status, "types": list(types), "names": names,
            "links": [{"type": kind, "value": value} for kind, value in links], "domains": list(domains),
            "locations": [{"geonames_details": {"country_code": "FD", "name": "Riverton"}}], "established": 1900,
            "external_ids": [{"type": "wikidata", "all": ["Q0"], "preferred": None}], "relationships": []}


DUMP = [
    _record("0aaaaaa11", "University of Somewhere", types=("education", "funder"),
            links=[("website", "https://www.Uni-Somewhere.example/"), ("wikipedia", "https://wiki.example/University_of_Somewhere")],
            domains=["somewhere-u.example"], other=[("Universität Irgendwo", "label"), ("UoS", "acronym"), ("Somewhere University", "alias")]),
    _record("0cccccc33", "Riverton College", links=[("website", "https://sites.hosting.example/riverton-college")]),
    _record("0gggggg77", "Closed College of Doubt", status="inactive", links=[("website", "https://closed.example/")]),
    _record("0hhhhhh88", "Withdrawn School", status="withdrawn", links=[("website", "https://withdrawn.example/")]),
    _record("0jjjjjj99", "Harbour Press", types=("company",), links=[("website", "https://harbourpress.example/")]),
    _record("0kkkkkk10", "Society for Slow Thought", types=("nonprofit",), links=[("website", "https://slowthought.example/")]),
    _record("0mmmmmm12", "Riverbank Institute of Measurement", types=("facility",), links=[("website", "https://rim.example/")]),
    _record("0nnnnnn13", "Lakeside Polytechnic", links=[("website", "https://lakeside.example/?lang=en"), ("website", "http://lakeside-poly.example")]),
]


def test_only_active_institutions_of_education_are_kept_with_their_names_and_own_hosts():
    data = build_institutions.build(DUMP, "v9.9-2026-12-14-ror-data.json")
    assert (data["version"], data["released"]) == ("9.9", "2026-12-14")
    assert data["organizations"] == [
        {"id": "0aaaaaa11", "name": "University of Somewhere", "hosts": ["somewhere-u.example", "uni-somewhere.example"],
         "names": ["Somewhere University", "Universität Irgendwo"]},          # no acronym, no Wikipedia link
        {"id": "0cccccc33", "name": "Riverton College", "hosts": [], "names": []},   # its page is under a path on a host of others
        {"id": "0nnnnnn13", "name": "Lakeside Polytechnic", "hosts": ["lakeside-poly.example"], "names": []},
    ]
    kept = json.dumps(data)
    assert all(word not in kept for word in ("Riverton\"}", "geonames", "wikidata", "established", "Harbour Press", "Closed College"))


def test_the_list_is_built_from_the_zip_as_it_is_published_and_read_back(tmp_path, capsys):
    dump = tmp_path / "v9.9-2026-12-14-ror-data.zip"
    with zipfile.ZipFile(dump, "w") as archive:
        archive.writestr("v9.9-2026-12-14-ror-data.json", json.dumps(DUMP))
        archive.writestr("v9.9-2026-12-14-ror-data.csv", "id,name\n")
    out = tmp_path / "institutions.json"
    assert build_institutions.main([str(dump), "--out", str(out)]) == 0
    assert "8 records read" in capsys.readouterr().out
    institutions = verify.Institutions.open(out)
    assert institutions.released == "2026-12-14"
    assert institutions.by_address("https://phil.uni-somewhere.example/x")[0]["id"] == "0aaaaaa11"
    assert institutions.by_listing("Institute of Doubt, Somewhere University")[1] == "Somewhere University"
    assert institutions.by_address("https://sites.hosting.example/another-school") is None
    assert institutions.by_address("https://harbourpress.example/") is None
    assert build_institutions.main([str(tmp_path / "nothing.zip")]) == 2
    assert verify.Institutions.open(tmp_path / "nothing.json") is None
