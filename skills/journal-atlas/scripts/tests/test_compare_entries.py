"""compare_entries.py: a change that an author would notice is shown, and needs a Changelog row."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import compare_entries  # noqa: E402

ENTRY = """<!-- schema: v1.3 -->
# Journal of Maps

## Identity

| Field | Value |
|---|---|
| **Submission Languages** | English |

## Policies

### AI Policy

| Field | Value |
|---|---|
| **Explicit permission gate?** | Yes: authors write to the editors first |
| **Summary** | Use must be declared |

### Open Access

| Field | Value |
|---|---|
| **Model** | Hybrid |
| **APC (if OA chosen)** | $3,000 |
| **Submission fee** | USD 125 ([source](https://example.org/fees), read 2026-12-20) |

## Format

| Field | Value |
|---|---|
| **Word limit** | 8,000 words |
| **Special issues?** | 1 open call: Old Maps (1 May 2027) ([source](https://example.org/cfp), read 2026-12-20) |

## Changelog

| Date | Change | By |
|---|---|---|
| 2026-12-20 | Entry written | @someone |
"""
NEW_ROW = "| 2026-12-25 | Read the author page again | @someone |\n"
NAME = "maps/journal-of-maps.md"


@pytest.fixture
def repo(tmp_path):
    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.org",
                        "-c", "core.autocrlf=false", *args], check=True, capture_output=True)
    path = tmp_path / compare_entries.JOURNALS / NAME
    path.parent.mkdir(parents=True)
    path.write_text(ENTRY, encoding="utf-8")
    git("init", "-q")
    git("add", ".")
    git("commit", "-q", "-m", "one")
    return tmp_path, path, git


def run(repo, capsys):
    code = compare_entries.main(["--repo", str(repo[0]), "--base", "HEAD"])
    return code, capsys.readouterr().out


@pytest.mark.parametrize("old, new, row", [
    ("# Journal of Maps\n", "# Journal of Maps\n\n> **Publication status:** Not open to submissions — the editors paused it.\n",
     "| Any paper in English | can be recommended | ruled out: not open to submissions |"),
    ("USD 125", "None", "| Fees | hybrid; charged; submission fee USD 125"),
    ("Yes: authors write to the editors first", "No", "| Paper with AI-drafted text | ruled out: AI policy requires explicit permission"),
    ("8,000 words", "8,000 characters", "| Length limit | 8,000 words | none read |"),
    ("8,000 words", "18,000 words", "| Length limit | 8,000 words | 18,000 words |"),
    ("1 May 2027", "1 June 2027", "| Deadlines | 2027-05-01: Old Maps | 2027-06-01: Old Maps |"),
    ("| English |", "| German |", "| Languages |"),
])
def test_a_changed_result_is_shown_and_needs_a_changelog_row(repo, capsys, old, new, row):
    assert old in ENTRY
    repo[1].write_text(ENTRY.replace(old, new), encoding="utf-8")
    code, out = run(repo, capsys)
    assert code == 1 and row in out and compare_entries.NO_ROW in out, out
    repo[1].write_text(ENTRY.replace(old, new) + NEW_ROW, encoding="utf-8")
    code, out = run(repo, capsys)
    assert code == 0 and row in out and compare_entries.NO_ROW not in out, out


def test_an_edited_old_row_is_not_a_new_one(repo, capsys):
    repo[1].write_text(ENTRY.replace("8,000 words", "9,000 words").replace("Entry written", "Entry written, limit corrected"), encoding="utf-8")
    assert run(repo, capsys)[0] == 1


def test_a_change_that_no_reader_sees_only_informs(repo, capsys):
    repo[1].write_text(ENTRY.replace("https://example.org/fees", "https://example.org/costs"), encoding="utf-8")
    code, out = run(repo, capsys)
    assert code == 0 and "1 with the same results" in out and "| Entry |" not in out


def test_new_removed_and_renamed_entries(repo, capsys):
    root, path, git = repo
    other = path.with_name("another.md")
    other.write_text("# Another\n\nA text of its own, nothing like the first.\n", encoding="utf-8")
    git("add", ".")
    code, out = run(repo, capsys)
    assert code == 0 and "1 new" in out
    git("commit", "-q", "-m", "two")
    other.unlink()
    path.rename(path.with_name("maps.md"))
    path.with_name("maps.md").write_text(ENTRY.replace("8,000 words", "9,000 words"), encoding="utf-8")
    git("add", "-A")
    code, out = run(repo, capsys)
    assert code == 1 and "1 removed" in out and "| maps/maps.md | Length limit |" in out, out


def test_text_of_an_entry_cannot_break_the_table(repo, capsys):
    repo[1].write_text(ENTRY.replace("Old Maps", "<img src=x> `Maps` [a](b)"), encoding="utf-8")
    out = run(repo, capsys)[1]
    row = next(line for line in out.splitlines() if "| Deadlines |" in line)
    assert "<img" not in row and "`" not in row and "[" not in row and row.count("|") == 6


def test_a_comparison_that_was_not_made_is_not_a_pass(repo, capsys):
    assert compare_entries.main(["--repo", str(repo[0]), "--base", "no-such-commit"]) == 2
    assert "Nothing was compared" in capsys.readouterr().err
