#!/usr/bin/env python3
"""
test_character_limit.py - Length limits in Chinese characters (字) are read with
their unit and never compared with a count in English words; prices in NT$ are
not read as US dollars; the optional English Share row is shown, not scored.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import fit_score  # noqa: E402
import query_journals  # noqa: E402
import similar_journals  # noqa: E402
import site_manifest  # noqa: E402

SOURCE = "([source](https://example.org/x), read 2026-12-21)"
BOTH = ("Research papers up to 20,000 characters (字) in Chinese or 7,500 words in English; book reviews "
        f"5,000 characters (字) or 3,000 words {SOURCE}")


def entry(limit: str, languages: str = "Chinese (Traditional), English", apc: str = "*(pending)*",
          share: str | None = None) -> str:
    extra = f"| **English Share of Research Articles** | {share} |\n" if share else ""
    return f"""<!-- schema: v1.3 -->

# Test Journal (測試期刊)

## Identity

| Field | Value |
|-------|-------|
| **Publisher** | Test Press |
| **Submission Languages** | {languages} {SOURCE} |
{extra}
## Policies

### Open Access

| Aspect | Detail |
|--------|--------|
| **Model** | Full OA {SOURCE} |
| **APC (if OA chosen)** | {apc} |

## Format

| Aspect | Detail |
|--------|--------|
| **Word limit** | {limit} |
"""


def limits(cell: str) -> tuple:
    text = entry(cell)
    return fit_score.extract_character_limit(text), fit_score._extract_word_limit(text)


@pytest.mark.parametrize("cell, expected", [
    ("20,000字", (20_000, None)),
    ("15,000-30,000 字 (characters)", (30_000, None)),
    ("15,000–30,000 characters (字), references included", (30_000, None)),
    ("2萬字", (20_000, None)),
    ("20,000 Chinese characters", (20_000, None)),
    (BOTH, (20_000, 7_500)),
    ("Chinese up to 25,000 characters (字); English up to about 40 A4 pages, double-spaced", (25_000, None)),
    ("摘要 1,500字; paper 20,000字", (20_000, None)),
    # Not Chinese characters: letters and spaces of a Latin-script text.
    ("60,000 characters, spaces excluded (limit stated in characters)", (None, None)),
    ("~50,000 characters with spaces (~7,500 words)", (None, 7_500)),
    ("8,000 words", (None, 8_000)),
    ("*(pending)*", (None, None)),
])
def test_limit_is_read_with_its_unit(cell, expected):
    assert limits(cell) == expected


def journal(cell: str, languages=("Chinese (Traditional)", "English")) -> dict:
    characters, words = limits(cell)
    return {"character_limit": characters, "word_limit": words,
            "submission_languages": list(languages) if languages else None}


def check(cell, venue=("Chinese (Traditional)", "English"), **paper):
    return fit_score.check_length(fit_score.Paper(**paper), journal(cell, venue))


def test_characters_never_meet_an_english_word_count():
    reason, note = check("20,000字", word_count=30_000)
    assert reason is None and "20,000 characters (字)" in note and "not compared" in note
    assert check("20,000字", word_count=30_000, manuscript_languages=["English", "Chinese"])[0] is None
    # An unverified venue is not ruled out either, and no length means no note.
    assert check("20,000字", None, word_count=30_000)[0] is None
    assert check("20,000字") == (None, None)


def test_a_chinese_manuscript_is_held_to_the_character_limit():
    chinese = {"manuscript_languages": ["Chinese"]}
    assert "20,000 characters (字)" in check(BOTH, word_count=25_000, **chinese)[0]
    assert "20,000 characters (字)" in check(BOTH, character_count=25_000, **chinese)[0]
    assert check(BOTH, word_count=18_000, **chinese) == (None, None)
    reason, note = check("7,500 words", word_count=18_000, **chinese)
    assert reason is None and "7,500 words" in note


def test_an_english_manuscript_is_held_to_the_word_limit():
    assert check(BOTH, word_count=9_000)[0].startswith("word_limit too low (7,500")
    assert check(BOTH, word_count=7_000) == (None, None)
    # A length in characters means nothing for a paper in English only.
    assert check(BOTH, character_count=90_000) == (None, None)


def test_two_languages_are_ruled_out_only_when_neither_fits():
    both = {"manuscript_languages": ["English", "Chinese"]}
    assert check(BOTH, word_count=9_000, **both)[0] is None
    assert check(BOTH, word_count=9_000, character_count=25_000, **both)[0]
    assert check(BOTH, character_count=25_000, **both)[0] is None
    assert check(BOTH, ("Chinese (Traditional)",), character_count=25_000, **both)[0]
    assert check("7,500 words", word_count=9_000, **both)[0]


@pytest.fixture
def corpus(tmp_path):
    folder = tmp_path / "education"
    folder.mkdir()
    (folder / "characters-only.md").write_text(entry("20,000字"), encoding="utf-8")
    (folder / "both.md").write_text(entry(BOTH), encoding="utf-8")
    return tmp_path


def run(script: str, corpus: Path, *args: str) -> str:
    out = subprocess.run([sys.executable, str(SCRIPTS / script), "--journals-root", str(corpus), *args],
                         capture_output=True, encoding="utf-8", check=False)
    assert out.returncode == 0, out.stderr
    return out.stdout


def test_query_filters_keep_the_units_apart(corpus):
    names = lambda *a: [Path(r["path"]).stem for r in json.loads(run("query_journals.py", corpus, "--format", "json", *a))]
    assert names("--min-word-limit", "7000") == ["both"]
    assert names("--min-word-limit", "10000") == []
    assert sorted(names("--min-character-limit", "20000")) == ["both", "characters-only"]
    assert "20,000 characters (字)" in run("query_journals.py", corpus)


def test_cli_shows_the_unit_and_the_note(corpus):
    out = run("fit_score.py", corpus, "--topics", "x", "--word-count", "30000")
    assert "Length limit: 20,000 characters (字) in Chinese" in out
    assert "not compared with a count in words" in out
    assert "word_limit too low (7,500" in out
    out = run("fit_score.py", corpus, "--topics", "x", "--character-count", "25000",
              "--manuscript-languages", "Chinese")
    assert out.count("length limit too low (20,000 characters (字)") == 2


READ = "([source](https://example.org/2024/guide_072014.pdf), read 2026-12-22)"


@pytest.mark.parametrize("cell, words", [
    # Pages, years and digits of a source are not words.
    (f"Stated in pages, not words: Research Article 55 {READ}", None),
    (f"No page or word count limit {READ}", None),
    (f"Section papers 20,000 characters, plenary papers 35,000 characters {READ}", None),
    (f"15,000-30,000 characters, spaces included {READ}", None),
    (f"Reviews typically 1,500-2,000 words {READ}", 2_000),
    ("Live instructions (read 2026-11-24): no more than 7000 words", 7_000),
    # A plain limit is not lost to a "no" that is about something else.
    ("No more than 8,000 words, excluding references", 8_000),
    ("Research Article: no more than 7000 words. No limit is stated for Book Reviews", 7_000),
    ("Regular Articles: no length limit; Letters: 4,500 words", None),
    # The unit is written once and the list goes on.
    (f"Reports 4,000 words; research articles 7,000; previews 1,000 {READ}", 7_000),
    ("Articles 3,000 words, up to 40 pages, 1,200 references", 3_000),
    # A length for a commentary says nothing about an article.
    ("Commentary: 4,000 words maximum. Brief Communication: no limit stated", None),
    ("Commentary: 4,000 words; Research Article: 9,000 words", 9_000),
    # What the cell marks as replaced.
    ('8,000 words. The earlier "~8,000-10,000, estimated" is replaced.', 8_000),
    ("Papers to 10,000 words. An older checklist copy gives 12,000 words", 10_000),
])
def test_one_reader_of_the_word_limit(tmp_path, cell, words):
    folder = tmp_path / "education"
    folder.mkdir()
    path = folder / "one.md"
    path.write_text(entry(cell), encoding="utf-8")
    assert fit_score.parse_journal_file(path)["word_limit"] == words
    assert query_journals.parse_journal_file(path).word_limit == words
    assert similar_journals.parse_profile(path).word_limit == words


def test_no_entry_has_a_year_or_an_absurd_figure_as_its_limit():
    root = SCRIPTS.parent / "references" / "journals"
    for path in root.rglob("*.md"):
        limit = fit_score._extract_word_limit(path.read_text(encoding="utf-8"))
        assert limit is None or (limit <= 50_000 and (limit == 2_000 or not 1_990 <= limit <= 2_035)), path


def test_similarity_does_not_use_characters_as_words(corpus):
    assert similar_journals.parse_profile(corpus / "education" / "characters-only.md").word_limit is None
    assert similar_journals.parse_profile(corpus / "education" / "both.md").word_limit == 7_500


@pytest.mark.parametrize("apc, usd", [
    ("NT$2,000 for review and NT$3,000 for typesetting", None),
    ("NT$3,000 for authors in Taiwan; US$100 for authors elsewhere", 100),
    ("US$290 in all", 290),
    ("$1,500", 1_500),
])
def test_only_us_dollars_are_read_as_us_dollars(apc, usd):
    assert fit_score._extract_listed_apc(entry("20,000字", apc=apc)) == usd
    assert query_journals._parse_apc(apc) == usd


def test_a_free_journal_costs_nothing():
    js = fit_score.JournalScore(path=Path("x"), name="x", oa_model="full_oa", apc_oa_usd=0)
    assert js.cost_note() == "$0 (full OA)"


def test_english_share_is_shown_and_not_scored():
    share = f"20 of 47 (43%), 2021–2025, counted from the journal's own contents pages {SOURCE}"
    text = entry("20,000字", share=share)
    shown = "20 of 47 (43%), 2021–2025, counted from the journal's own contents pages"
    assert fit_score.english_share(text) == shown
    facts = site_manifest.key_facts(text, site_manifest.template_values())
    assert {"label": "Articles in English", "value": shown} in facts
    assert fit_score.english_share(entry("20,000字")) is None
    assert fit_score.english_share(entry("20,000字", languages="English", share=share)) is None
    assert fit_score.english_share(entry("20,000字", share="*(pending)*")) is None


def test_template_row_is_a_placeholder():
    template = (SCRIPTS.parent / "TEMPLATE.md").read_text(encoding="utf-8")
    assert "| **English Share of Research Articles** |" in template
    assert fit_score.english_share(template) is None
