"""spine/report_io.py: a report names entries by repository path and loads back."""
import json
import os
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS / "spine"))

import report_io  # noqa: E402

DRAFTS = SCRIPTS.parent / "references" / "_soft_metadata_drafts"
REPORTS = ["_defunct_report.json", "_cite_uncited_report.json",
           "_methodology_evidence_report.json", "_top_topics_fix_report.json"]


def test_a_report_holds_repository_paths_and_loads_back(tmp_path):
    # the shape the scripts pass in: absolute, with ".." in the middle
    entry = os.path.join(str(SCRIPTS), "spine", "..", "..", "references", "journals", "hci", "x.md")
    report = tmp_path / "report.json"
    report_io.save_report(str(report), [{"path": entry, "name": "X"}, {"rel": "hci/y.md", "skip": "no ISSN"}])

    saved = json.loads(report.read_text(encoding="utf-8"))
    assert saved[0] == {"path": "skills/journal-atlas/references/journals/hci/x.md", "name": "X"}
    assert saved[1] == {"rel": "hci/y.md", "skip": "no ISSN"}

    loaded = report_io.load_report(str(report))
    assert loaded[0]["path"] == os.path.normpath(entry)
    assert loaded[1] == saved[1]


@pytest.mark.parametrize("name", REPORTS)
def test_the_committed_reports_point_at_entries(name):
    paths = [r["path"] for r in report_io.load_report(str(DRAFTS / name)) if "path" in r]
    assert paths
    # entries are renamed now and then, so not every path has to exist
    assert sum(os.path.isfile(p) for p in paths) > 0.8 * len(paths)
