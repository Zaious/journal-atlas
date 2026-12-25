"""The two upload packages, and the OpenAlex client. No network."""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atlas_common as common  # noqa: E402
import bundle_for_upload as bundle  # noqa: E402
import package_for_claude_ai as package  # noqa: E402
import related_papers  # noqa: E402
import topic_trend_scan  # noqa: E402


# ---------- ChatGPT ----------


@pytest.mark.parametrize("max_files", [20, 5])
def test_bundle_holds_every_entry_once_within_the_file_limit(max_files):
    files = bundle.build(bundle.JOURNALS_ROOT, max_files)
    assert len(files) <= max_files
    held = [name for text in files.values() for name in re.findall(r"^<!-- BEGIN ENTRY: (.+) -->$", text, re.M)]
    entries = [p.relative_to(bundle.JOURNALS_ROOT).with_suffix("").as_posix()
               for p in bundle.JOURNALS_ROOT.rglob("*.md")]
    assert sorted(held) == sorted(entries)
    assert any(name.startswith("conferences/") for name in held)
    index = files[bundle.INDEX_NAME]
    assert index.count("\n| ") == len(entries) + 1  # and the heading row
    assert all(name in index for name in files if name.startswith("journal-atlas-"))
    assert "| ceased |" in index


def test_instructions_fit_the_smallest_stated_limit():
    assert len(bundle.INSTRUCTIONS) <= bundle.MAX_INSTRUCTION_CHARS
    assert bundle.INDEX_NAME in bundle.INSTRUCTIONS


def test_pack_keeps_order_and_balances():
    runs = bundle.pack([5, 5, 5, 5, 20], 3)
    assert [i for run in runs for i in run] == [0, 1, 2, 3, 4]
    assert len(runs) <= 3
    assert bundle.pack([1], 3) == [range(0, 1)]


# ---------- claude.ai ----------


def test_the_claude_ai_package_points_only_to_what_it_holds(tmp_path):
    root = tmp_path / "journal-atlas"
    package.build(root)
    assert package.check_package(root) == []
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    assert "${CLAUDE" not in skill and "claude-code-only" not in skill
    assert "related_papers.py" not in skill and "query_spine.py" not in skill
    assert "similar_journals.py" in skill and (root / "scripts" / "similar_journals.py").is_file()
    # Links in the entries as well: each leads to a file in the package or to a web page.
    for page in (root / "references" / "journals").rglob("*.md"):
        for m in re.finditer(r"\]\((\.\.?/[^)#\s]*)", page.read_text(encoding="utf-8")):
            assert (page.parent / m.group(1)).exists(), f"{page.name}: {m.group(1)}"
    # The check itself finds faults.
    (root / "SKILL.md").write_text(skill + "\n[x](gone.md) and `scripts/gone.py`\n", encoding="utf-8")
    assert len(package.check_package(root)) == 2


def test_every_script_starts_inside_the_claude_ai_package(tmp_path):
    """A script that imports a module the package leaves out fails here and nowhere in the repository."""
    root = tmp_path / "journal-atlas"
    package.build(root)
    for name in package.INCLUDED_SCRIPTS:
        if "/" in name:
            continue
        run = subprocess.run([sys.executable, "-I", str(root / "scripts" / name), "--help"], capture_output=True, text=True, encoding="utf-8")
        assert run.returncode == 0, f"{name}: {run.stderr[-400:]}"


def test_a_clone_in_the_output_folder_is_left_alone(tmp_path, monkeypatch):
    """The zip was once staged in <out-dir>/journal-atlas, which it deleted first."""
    kept = tmp_path / "journal-atlas" / "my-work.md"
    kept.parent.mkdir()
    kept.write_text("x", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["package_for_claude_ai.py", "--out-dir", str(tmp_path)])
    assert package.main() == 0
    assert kept.is_file() and (tmp_path / "journal-atlas-claude-ai-skill.zip").is_file()


def test_packaged_scripts_need_only_what_is_packaged():
    local = {p.stem for p in package.SKILL_DIR.joinpath("scripts").glob("*.py")}
    shipped = {Path(n).stem for n in package.INCLUDED_SCRIPTS}
    for name in package.INCLUDED_SCRIPTS:
        text = (package.SKILL_DIR / "scripts" / name).read_text(encoding="utf-8")
        used = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M)) & (local | {"pyalex", "requests"})
        assert used <= shipped, name


# ---------- finding an entry ----------


@pytest.mark.parametrize("query, slug", [
    ("PCS", "phenomenology-and-the-cognitive-sciences"),
    ("pcs", "phenomenology-and-the-cognitive-sciences"),
    ("T&P", "theory-and-psychology"),
    ("Theory & Psychology", "theory-and-psychology"),
    ("cognition", "cognition"),
    ("phenomenology-and-the-cog", "phenomenology-and-the-cognitive-sciences"),
])
def test_an_entry_is_found_by_file_name_abbreviation_or_title(query, slug):
    assert common.find_entry(query).stem == slug


def test_a_print_only_journal_has_an_issn(tmp_path):
    entry = tmp_path / "x.md"
    entry.write_text("| **ISSN (Print)** | 0026-4423 |\n", encoding="utf-8")
    assert common.entry_issn(entry) == "0026-4423"


def test_an_unclear_or_unknown_name_is_refused():
    with pytest.raises(common.LookupFailed, match="several"):
        common.find_entry("psychology")
    with pytest.raises(common.LookupFailed, match="no entry"):
        common.find_entry("no such journal at all")


@pytest.mark.parametrize("cell", ["*(pending)*", "*(fill manually)*", "not stated on the pages read",
                                  "Blank. No abbreviation source was read", "none stated on the journal pages"])
def test_a_remark_is_not_an_abbreviation(cell):
    assert common.abbreviations(f"| **Abbreviation** | {cell} |\n") == set()


# ---------- OpenAlex ----------


class FakeOpenAlex:
    """Answers like the API: numbered pages of works, one source, topic groups."""

    def __init__(self, count):
        self.count, self.requests = count, []

    def __call__(self, request, timeout):
        url = urllib.parse.urlsplit(request.full_url)
        query = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        self.requests.append((request, query))
        if url.path == "/sources":
            data = {"results": [{"id": "https://openalex.org/S1", "display_name": "J", "issn": ["1234-5678"]}]}
        elif "group_by" in query:
            data = {"meta": {"count": self.count}, "group_by": [
                {"key_display_name": "B", "count": 2}, {"key_display_name": "A", "count": 9}]}
        else:
            page, size = int(query.get("page", 1)), int(query["per-page"])
            assert page * size <= 10_000, "OpenAlex refuses pages beyond 10,000 records"
            left = max(0, min(size, self.count - (page - 1) * size))
            data = {"meta": {"count": self.count}, "results": [
                {"id": f"W{page}-{i}", "title": "On habit", "publication_year": 2026} for i in range(left)]}
        return io.BytesIO(json.dumps(data).encode())


@pytest.fixture
def openalex(monkeypatch):
    def install(count):
        fake = FakeOpenAlex(count)
        monkeypatch.setattr(common.urllib.request, "urlopen", fake)
        return fake
    monkeypatch.setenv("OPENALEX_EMAIL", "someone@example.org")
    monkeypatch.delenv("OPENALEX_API_KEY", raising=False)
    return install


def test_works_are_read_without_a_cursor_and_without_an_email(openalex):
    fake = openalex(450)
    works, total = common.openalex_works("x", "id")
    assert (len(works), total) == (450, 450)
    for request, query in fake.requests:
        assert "cursor" not in query and "mailto" not in query and "api_key" not in query
        assert "@" not in request.full_url + str(request.header_items())
        assert not request.has_header("Authorization")


def test_a_very_large_journal_stops_at_the_page_limit(openalex):
    openalex(16_000)
    works, total = common.openalex_works("x", "id")
    assert (len(works), total) == (10_000, 16_000)


def test_the_key_goes_into_a_header(openalex, monkeypatch):
    fake = openalex(1)
    monkeypatch.setenv("OPENALEX_API_KEY", "secret")
    common.openalex_get("works", **{"per-page": 1})
    request, _ = fake.requests[0]
    assert request.get_header("Authorization") == "Bearer secret" and "secret" not in request.full_url


def test_related_papers_searches_a_very_large_journal(openalex):
    fake = openalex(related_papers.MAX_WORKS + 1)
    hits, note = related_papers.find_related("1234-5678", ["habit", 'a "b", c'], years=5, top_n=3)
    assert len(hits) == 3 and "Read the newest" in note
    assert fake.requests[-1][1]["filter"].endswith('title_and_abstract.search:"habit"|"a  b   c"')


def test_topic_counts_come_from_one_request_and_keyword_checks_are_not_cached(openalex, monkeypatch, tmp_path):
    monkeypatch.setattr(topic_trend_scan, "CACHE_DIR", tmp_path)
    fake = openalex(50_000)
    result = topic_trend_scan.scan("1234-5678", None, 3, [])
    assert result.topic_counts == {"A": 9, "B": 2} and result.total_works == 50_000
    assert len(fake.requests) == 2 and len(list(tmp_path.iterdir())) == 1
    openalex(300)
    checked = topic_trend_scan.scan("1234-5678", None, 5, ["habit"])
    assert checked.keyword_hits == {"habit": 300} and len(list(tmp_path.iterdir())) == 1
