"""check_docs.py: what fails a pull request, and what is only reported."""

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_docs  # noqa: E402

TODAY = date(2026, 12, 22)


def write(root: Path, files: dict[str, str]) -> set[str]:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    return set(files)


@pytest.mark.parametrize("heading, anchor", [
    ("Path 1 — Bring your whole field in, the way we did", "path-1--bring-your-whole-field-in-the-way-we-did"),
    ("2026-12-16 → 12-17: a second agent doing the legwork", "2026-12-16--12-17-a-second-agent-doing-the-legwork"),
    ("路徑二 —— 回填只有你知道的那部分", "路徑二--回填只有你知道的那部分"),
    ("Sourced (<!--n:sourced-->114<!--/n--> entries)", "sourced-114-entries"),
    ("The `fit_score.py` [rules](x.md)", "the-fit_scorepy-rules"),
])
def test_anchor_as_github_makes_it(heading, anchor):
    assert check_docs.slug(heading) == anchor


def test_repeated_headings_are_numbered():
    assert check_docs.anchors("# A\n## B\n## B\n") == {"a", "b", "b-1"}


def test_links(tmp_path):
    files = write(tmp_path, {
        "README.md": "\n".join([
            "# Top",
            "[ok](docs/A.md#two-words) [ok](#top) [folder](docs/) [out](https://example.org/x)",
            "[ok](docs/B%20(1).md) `[code](nowhere.md)`",
            "[gone](docs/C.md)",
            "[case](docs/a.md)",
            "[anchor](docs/A.md#three)",
            "[issue](../../issues/new?template=x.md) [bad](../../issues/new?template=y.md)",
            "[own](https://github.com/Zaious/journal-atlas/blob/main/docs/D.md)",
            '<img src="docs/none.png">',
            "```", "[code](nowhere.md)", "```",
        ]),
        "docs/A.md": "## Two words\n",
        "docs/B (1).md": "",
        ".github/ISSUE_TEMPLATE/x.md": "",
    })
    problems = check_docs.check_links(tmp_path, files)
    assert [p.split(":")[1] for p in problems] == ["4", "5", "6", "7", "8", "9"], problems


def test_language_pairs(tmp_path):
    files = write(tmp_path, {
        "README.md": "# A\n## B\n| a |\n<!--n:total-->5<!--/n-->\n",
        "README.zh-Hant.md": "# 甲\n",
        "docs/X.md": "# X\n",
        "docs/zh-Hant/X.md": "# 乙\n",
        "docs/zh-Hant/Y.md": "# 丙\n",
    })
    problems = check_docs.check_pairs(tmp_path, files)
    assert len(problems) == 4
    assert sum("README.zh-Hant.md" in p for p in problems) == 3
    assert any("there is no docs/Y.md" in p for p in problems)


def test_counts_in_any_file(tmp_path):
    files = write(tmp_path, {"a.md": "<!--n:total-->566<!--/n--> <!--n:ai-->4<!--/n-->"})
    problems = check_docs.check_counts(tmp_path, files, {"total": 566, "ai": 448}, [])
    assert len(problems) == 1 and "ai says 4" in problems[0] and "DOCUMENTS" in problems[0]


def test_plain_counts_need_a_marker_or_a_date(tmp_path):
    write(tmp_path, {"README.md": "It holds 399 entries.\n\nIn 2026-07 it held 399 entries.\n\n"
                                  "<!--n:total-->566<!--/n--> entries\n\nThe 5 entries and 22330 entries.\n",
                     "README.zh-Hant.md": "共 399 篇。\n"})
    assert len(check_docs.check_plain_counts(tmp_path)) == 2


@pytest.mark.parametrize("line", [
    "| **Special issues?** | Two open calls: one (deadline 7 October 2026) and one (deadline 30 November 2027) |",
    "Active special issue CFP, deadline 2026-11-20",
    "Open special issue (LOI due 2026-01-15, full manuscript due 2027-06-15)",
    "Open call: a theme (15 March 2026) ([source](https://example.org/2020-01-01), read 2026-12-19)",
    "Call for papers, deadline December 1, 2026",
])
def test_expired_calls_are_found(line):
    found = check_docs.expired_calls(f"# J\n\n{line}\n", TODAY)
    assert [n for n, _ in found] == [3] and len(found[0][1]) == 1


@pytest.mark.parametrize("line", [
    "Open call: a theme (deadline 31 January 2027) ([source](https://example.org), read 2026-12-19)",
    "No open call: the deadline was 11 December 2026",
    "| 2026-02-12 | Editors | Special issue CFP (deadline 2026-02-15) | x | y | Expired (CFP deadline passed) |",
    "| 2026-12-16 | Editors | Special issue CFP (deadline 2027-06-04) | theme | link (read 2026-12-16) | Current |",
    "Special issues: open calls listed on the 2024-03-27 copy of the page",
    "The article limit was changed on 2024-01-01",
])
def test_lines_that_are_not_expired_calls(line):
    assert check_docs.expired_calls(line, TODAY) == []


def test_changelog_is_history():
    assert check_docs.expired_calls("## Changelog\n\nCFP, deadline 2025-01-01\n", TODAY) == []


ENTRY = check_docs.JOURNALS + "x/j.md"


def test_old_entries(tmp_path):
    files = write(tmp_path, {
        ENTRY: "> **Last verified**: 2025-12-01\n",
        check_docs.JOURNALS + "x/new.md": "> **Last verified**: 2026-01-01\n",
    })
    text = "\n".join(check_docs.verified_section(tmp_path, files, TODAY))
    assert "(1)" in text and "x/j.md" in text and "x/new.md" not in text


def test_only_404_and_410_count_as_gone(tmp_path):
    files = write(tmp_path, {ENTRY: "[a](https://e.org/a) [b](https://e.org/b) [c](https://e.org/c)\n@handle\n"})
    status = {"https://e.org/a": 404, "https://e.org/b": 403, "https://e.org/c": 200}
    text = "\n".join(check_docs.links_section(tmp_path, files, TODAY, 10, fetch=status.get))
    assert "404 for <https://e.org/a>" in text and "e.org/b" not in text
    assert "1 more gave no clear answer" in text
    assert "@handle" not in text
