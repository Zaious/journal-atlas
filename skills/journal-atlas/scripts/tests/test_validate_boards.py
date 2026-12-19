"""validate_boards.py and build_board_index.py on small fixture boards, plus the real data."""

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_board_index  # noqa: E402
import validate_boards  # noqa: E402

TODAY = dt.date(2026, 12, 19)


def _venue(slug="test-journal", **over):
    data = {
        "venue": slug,
        "title": "Test Journal",
        "board_url": "https://example.org/board",
        "read": "2026-12-19",
        "members": [
            {"name": "Ada Example", "role": "Editor-in-Chief", "role_class": "editor-in-chief", "affiliation": "University of Somewhere"},
            {"name": "Ben Sample", "role": "Editorial Board", "role_class": "board", "affiliation": None},
        ],
        "excluded": {"past_or_former": 2},
    }
    data.update(over)
    return data


def _setup(tmp_path, venues, aliases=None, build_index=True):
    boards = tmp_path / "boards"
    journals = tmp_path / "journals" / "psychology"
    boards.mkdir()
    journals.mkdir(parents=True)
    for v in venues:
        (journals / f"{v['venue']}.md").write_text(f"# {v['title']}\n", encoding="utf-8")
        (boards / f"{v['venue']}.json").write_text(json.dumps(v), encoding="utf-8")
    (boards / "aliases.json").write_text(json.dumps({"aliases": aliases or []}), encoding="utf-8")
    if build_index:
        (boards / "people-index.json").write_text(build_board_index.render(build_board_index.build(boards)), encoding="utf-8")
    return boards, tmp_path / "journals"


def _run(boards, journals):
    n, lines = validate_boards.validate(boards, journals, TODAY)
    return n, "\n".join(lines)


def test_valid_file_passes(tmp_path):
    n, out = _run(*_setup(tmp_path, [_venue()]))
    assert n == 0, out


def test_email_field_fails(tmp_path):
    v = _venue()
    v["members"][0]["email"] = "ada at example.org"
    n, out = _run(*_setup(tmp_path, [v], build_index=False))
    assert n > 0 and "email" in out


def test_at_sign_in_a_value_fails(tmp_path):
    v = _venue()
    v["members"][1]["role"] = "Editorial Board (ben@example.org)"
    n, out = _run(*_setup(tmp_path, [v], build_index=False))
    assert n > 0 and "'@'" in out


def test_country_field_fails(tmp_path):
    v = _venue()
    v["members"][0]["country"] = "Somewhere"
    n, out = _run(*_setup(tmp_path, [v], build_index=False))
    assert n > 0 and "country" in out


def test_unknown_field_fails(tmp_path):
    v = _venue()
    v["members"][0]["h_index"] = 40
    n, out = _run(*_setup(tmp_path, [v], build_index=False))
    assert n > 0 and "unknown field 'h_index'" in out


def test_bad_role_class_fails(tmp_path):
    v = _venue()
    v["members"][0]["role_class"] = "chief"
    n, out = _run(*_setup(tmp_path, [v], build_index=False))
    assert n > 0 and "role_class" in out


def test_missing_board_url_or_read_fails(tmp_path):
    v = _venue()
    del v["board_url"]
    del v["read"]
    n, out = _run(*_setup(tmp_path, [v], build_index=False))
    assert "missing field 'board_url'" in out and "missing field 'read'" in out


def test_slug_without_entry_fails(tmp_path):
    boards, journals = _setup(tmp_path, [_venue()])
    (journals / "psychology" / "test-journal.md").unlink()
    n, out = _run(boards, journals)
    assert n > 0 and "has no journal entry" in out


def test_stale_index_fails(tmp_path):
    boards, journals = _setup(tmp_path, [_venue()])
    v = _venue()
    v["members"].append({"name": "Cleo New", "role": "Editorial Board", "role_class": "board", "affiliation": "X University"})
    (boards / "test-journal.json").write_text(json.dumps(v), encoding="utf-8")
    n, out = _run(boards, journals)
    assert n > 0 and "stale" in out
    assert build_board_index.check(boards)


def test_old_read_date_warns_but_passes(tmp_path):
    n, out = _run(*_setup(tmp_path, [_venue(read="2025-06-01")]))
    assert n == 0 and "WARN" in out


def test_same_person_rule(tmp_path):
    a = _venue("journal-a", members=[
        {"name": "Dr. Ada Exámple", "role": "Editorial Board", "role_class": "board", "affiliation": "The University of Somewhere"},
        {"name": "Ben Sample", "role": "Editorial Board", "role_class": "board", "affiliation": "North College"},
        {"name": "Cleo Moved", "role": "Editorial Board", "role_class": "board", "affiliation": "Old University"},
    ])
    b = _venue("journal-b", members=[
        {"name": "Ada Example, PhD", "role": "Associate Editor", "role_class": "associate-editor", "affiliation": "University of Somewhere"},
        {"name": "Ben Sample", "role": "Editorial Board", "role_class": "board", "affiliation": "South College"},
        {"name": "Cleo Moved", "role": "Editorial Board", "role_class": "board", "affiliation": "New University"},
    ])
    aliases = [{"listings": [{"venue": "journal-a", "name": "Cleo Moved"}, {"venue": "journal-b", "name": "Cleo Moved"}],
                "evidence": "test"}]
    boards, journals = _setup(tmp_path, [a, b], aliases=aliases)
    index = build_board_index.build(boards)["index"]
    multi = {k for k, p in index.items() if len(p["boards"]) == 2}
    assert "ada-example" in multi  # same name after folding, same institution
    assert "cleo-moved" in multi  # joined only by the alias
    assert not any(k.startswith("ben-sample") and k in multi for k in index)  # same name, different institution
    n, out = _run(boards, journals)
    assert n == 0, out


def test_committed_board_data_is_valid():
    n, out = validate_boards.validate()
    assert n == 0, out


def test_removed_person_listed_again_fails(tmp_path):
    boards, journals = _setup(tmp_path, [_venue()])
    removal = [{"name_sha256": validate_boards.removal_hash("Dr. Ben  Sample"), "requested": "2026-12-19"}]
    (boards / "removals.json").write_text(json.dumps(removal), encoding="utf-8")
    n, out = _run(boards, journals)
    assert n > 0 and "asked to be removed" in out


def test_removal_list_with_a_name_fails(tmp_path):
    boards, journals = _setup(tmp_path, [_venue()])
    (boards / "removals.json").write_text(json.dumps([{"name": "Someone", "requested": "2026-12-19"}]), encoding="utf-8")
    n, out = _run(boards, journals)
    assert n > 0 and "name_sha256" in out


def test_readme_without_removal_route_fails(tmp_path):
    boards, journals = _setup(tmp_path, [_venue()])
    (boards / "README.md").write_text("# Boards\n\n## Corrections\n", encoding="utf-8")
    n, out = _run(boards, journals)
    assert n > 0 and "removal route" in out


def test_real_readme_keeps_removal_route():
    text = (validate_boards.BOARDS / "README.md").read_text(encoding="utf-8")
    assert validate_boards.REMOVAL_SENTENCE in text
