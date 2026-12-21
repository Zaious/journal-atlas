#!/usr/bin/env python3
"""
test_submission_language.py - The Submission Languages row and everything
derived from it: the class, validation, the query filters, the scorer's
language rules and left-out count, the site manifest; and that a venue with a
Chinese title gets through the same tools.

Fixture entries only, so that no test depends on what a real entry says today.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import fit_score  # noqa: E402
import lint_content  # noqa: E402
import query_journals  # noqa: E402
import similar_journals  # noqa: E402
import site_manifest  # noqa: E402
import validate_structure  # noqa: E402

SOURCE = "([author guidelines](https://example.org/guide_(2026)), read 2026-12-21)"
CHINESE_TITLE = "測試教育研究集刊"


def entry(title: str = "Test Journal", languages: str | None = None, topic: str = "Embodied Cognition",
          count: int = 40, word_limit: str = "20,000 words") -> str:
    row = "" if languages is None else f"| **Submission Languages** | {languages} |\n"
    h3 = lambda names: "\n".join(f"### {n}\n\ntext\n" for n in names)
    v = validate_structure
    return f"""<!-- schema: v1.3 -->

# {title}

> **Last verified**: 2026-12-21

## Identity

| Field | Value |
|-------|-------|
| **Publisher** | Test Press |
{row}
## Metrics

{h3(v.REQUIRED_H3_UNDER_METRICS)}
## Policies

{h3(v.REQUIRED_H3_UNDER_POLICIES)}
## Format

| Aspect | Detail |
|--------|--------|
| **Word limit** | {word_limit} |

## Subject Density

### Top Topics (last 5 years)

| Topic | Article Count |
|-------|--------------|
| {topic} | {count} |

## Soft Metadata

{h3(v.REQUIRED_H3_UNDER_SOFT_METADATA)}
## Strategic Notes

{h3(v.REQUIRED_H3_UNDER_STRATEGIC_NOTES)}
## Changelog

| Date | Change | By |
|------|--------|----|
| 2026-12-21 | Fixture | test |
"""


@pytest.fixture
def corpus(tmp_path):
    """One venue of each class, best topic match first: non-English, both,
    English only, unverified."""
    root = tmp_path / "references" / "journals"
    folder = root / "education"
    folder.mkdir(parents=True)
    for slug, text in {
        "bulletin-of-test-education": entry(CHINESE_TITLE, f"Chinese (Traditional) {SOURCE}", count=50),
        "revue-test": entry("Revue Test", f"English, French {SOURCE}", count=45),
        "english-test": entry("English Test", "English", count=30),
        "unverified-test": entry("Unverified Test", count=20),
    }.items():
        (folder / f"{slug}.md").write_text(text, encoding="utf-8")
    return root


def run_fit(monkeypatch, capsys, corpus, *args, as_json=True):
    argv = ["fit_score.py", "--journals-root", str(corpus), "--topics", "Embodied Cognition", *args]
    monkeypatch.setattr(sys, "argv", argv + (["--json"] if as_json else []))
    assert fit_score.main() == 0
    out = capsys.readouterr().out
    return json.loads(out) if as_json else out


def names(results):
    return [r["name"] for r in results]


# ---------- the helper ----------


@pytest.mark.parametrize("cell,languages,cls", [
    ("English", ["English"], "english-only"),
    (f"English {SOURCE}", ["English"], "english-only"),
    (f"Chinese (Traditional), English {SOURCE}", ["Chinese (Traditional)", "English"], "english-and-other"),
    ("English, French", ["English", "French"], "english-and-other"),
    (f"Chinese (Traditional) {SOURCE}", ["Chinese (Traditional)"], "non-english"),
    ("Chinese ([a](https://a.org), read 2026-12-21), English ([b](https://b.org), read 2026-12-21)",
     ["Chinese", "English"], "english-and-other"),
    # An English abstract is not an English manuscript.
    ("Chinese (Traditional) ([source](https://a.org), read 2026-12-21; English abstract required)",
     ["Chinese (Traditional)"], "non-english"),
    ("*(pending)*", None, "unverified"),
    ("", None, "unverified"),
    (f"Not stated {SOURCE}", None, "unverified"),
    (None, None, "unverified"),
])
def test_class_is_derived_from_the_row(cell, languages, cls):
    found = fit_score.submission_languages(entry(languages=cell))
    assert found == languages
    assert fit_score.language_class(found) == cls


def test_the_template_row_is_not_a_value():
    template = (SCRIPTS.parent / "TEMPLATE.md").read_text(encoding="utf-8")
    assert fit_score.submission_languages_cell(template)
    assert fit_score.submission_languages(template) is None


@pytest.mark.parametrize("name", ["Chinese", "chinese", "Chinese (Traditional)", "Traditional Chinese",
                                  "Mandarin Chinese", "zh-TW", "中文", "繁體中文"])
def test_varieties_of_a_language_match(name):
    assert fit_score.base_language(name) == "Chinese"


def test_localised_name_codes():
    assert fit_score.language_code("Chinese (Traditional)") == "zh-Hant"
    assert fit_score.language_code("French") == "fr"


# ---------- validation ----------


def errors(tmp_path, text):
    path = tmp_path / "test-journal.md"
    path.write_text(text, encoding="utf-8")
    return validate_structure.validate_file(path, "v1.3").errors


@pytest.mark.parametrize("cell", [None, "", "*(pending)*", "English", f"Chinese (Traditional), English {SOURCE}"])
def test_missing_pending_and_readable_rows_validate(tmp_path, cell):
    assert errors(tmp_path, entry(languages=cell)) == []


@pytest.mark.parametrize("cell", [
    "Chineese", "Chinese; English", "Chinese, English (abstract only)", "Chinese, English abstract",
    "Chinese,", "non-english", "Chinese with an English abstract", f"Chinese and English {SOURCE}",
])
def test_unreadable_row_fails_and_eliminates_nothing(tmp_path, cell):
    text = entry(languages=cell)
    assert any("Submission Languages" in e for e in errors(tmp_path, text))
    assert fit_score.submission_languages(text) is None


def test_misplaced_or_repeated_row_fails(tmp_path):
    row = "| **Submission Languages** | English |\n"
    misplaced = entry().replace("| **Word limit**", row + "| **Word limit**")
    assert any("Identity" in e for e in errors(tmp_path, misplaced))
    assert any("one row" in e for e in errors(tmp_path, entry(languages="Chinese").replace(
        "| **Publisher**", row + "| **Publisher**")))


# ---------- query_journals ----------


def run_query(monkeypatch, capsys, corpus, *args):
    monkeypatch.setattr(sys, "argv", ["query_journals.py", "--journals-root", str(corpus), *args])
    assert query_journals.main() == 0
    return capsys.readouterr().out


@pytest.mark.parametrize("cls,expected", [
    ("english-only", {"English Test"}), ("english-and-other", {"Revue Test"}),
    ("non-english", {CHINESE_TITLE}), ("unverified", {"Unverified Test"}),
])
def test_query_by_class(monkeypatch, capsys, corpus, cls, expected):
    out = json.loads(run_query(monkeypatch, capsys, corpus, "--language-class", cls, "--format", "json"))
    assert {r["name"] for r in out} == expected
    assert {r["language_class"] for r in out} == {cls}


@pytest.mark.parametrize("language,expected", [
    ("Chinese", {CHINESE_TITLE}), ("french", {"Revue Test"}), ("English", {"Revue Test", "English Test"}),
])
def test_query_by_language(monkeypatch, capsys, corpus, language, expected):
    out = json.loads(run_query(monkeypatch, capsys, corpus, "--submission-language", language, "--format", "json"))
    assert {r["name"] for r in out} == expected


def test_query_rejects_an_unknown_language(monkeypatch, capsys, corpus):
    with pytest.raises(SystemExit):
        run_query(monkeypatch, capsys, corpus, "--submission-language", "Chineese")


def test_query_table_labels_only_when_there_is_something_to_label(monkeypatch, capsys, corpus):
    assert "Chinese (Traditional)" in run_query(monkeypatch, capsys, corpus)
    for slug in ("bulletin-of-test-education", "revue-test"):
        (corpus / "education" / f"{slug}.md").unlink()
    assert "language_class" not in run_query(monkeypatch, capsys, corpus)


def test_query_table_aligns_a_chinese_title(monkeypatch, capsys, corpus):
    lines = run_query(monkeypatch, capsys, corpus).splitlines()
    columns = {query_journals._width(l[:l.index("education")]) for l in lines if " education " in l}
    assert len(columns) == 1


# ---------- fit_score ----------


def test_english_is_the_default_and_the_count_is_reported(monkeypatch, capsys, corpus):
    out = run_fit(monkeypatch, capsys, corpus)
    assert names(out["passing"]) == ["Revue Test", "English Test", "Unverified Test"]
    assert names(out["eliminated"]) == [CHINESE_TITLE]
    assert out["left_out_for_language"] == {
        "count": 1, "groups": [{"kind": "language", "languages": ["Chinese"], "count": 1}],
        "note": "1 more takes manuscripts in Chinese, with no mention of the language you would submit in"}
    text = run_fit(monkeypatch, capsys, corpus, as_json=False)
    assert "Left out for language: 1 more takes manuscripts in Chinese, with no mention of the language you would submit in." in text
    assert "Submission languages: English and other languages: English, French" in text


def test_a_chinese_only_paper_leaves_out_venues_without_chinese(monkeypatch, capsys, corpus):
    out = run_fit(monkeypatch, capsys, corpus, "--manuscript-languages", "Chinese")
    assert names(out["passing"]) == [CHINESE_TITLE, "Unverified Test"]
    assert out["left_out_for_language"]["note"] == (
        "1 more takes manuscripts in English, with no mention of the language you would submit in; 1 more takes manuscripts in English or French, with no mention of the language you would submit in")


def test_listing_both_languages_reaches_every_venue(monkeypatch, capsys, corpus):
    out = run_fit(monkeypatch, capsys, corpus, "--manuscript-languages", "English, Chinese")
    assert names(out["passing"]) == [CHINESE_TITLE, "Revue Test", "English Test", "Unverified Test"]
    assert out["left_out_for_language"] == {"count": 0, "groups": [], "note": None}


@pytest.mark.parametrize("paper_languages", [["English"], ["Chinese"], ["Thai"]])
def test_unverified_is_never_eliminated_but_says_so(paper_languages):
    paper = fit_score.Paper(manuscript_languages=paper_languages, multilingual_venues="exclude")
    journal = {"submission_languages": None}
    assert fit_score.check_hard_constraints(paper, journal) is None
    js = fit_score.JournalScore(path=Path("x"), name="x")
    js.set_language(paper, journal)
    assert js.warnings == ["submission language not verified"]
    assert js.as_dict()["language_class"] == "unverified"


def test_a_venue_failing_two_constraints_still_counts_for_language():
    paper = fit_score.Paper(word_count=99_999)
    reason = fit_score.check_hard_constraints(
        paper, {"submission_languages": ["Chinese"], "word_limit": 5000})
    assert "takes manuscripts in Chinese" in reason


@pytest.mark.parametrize("choice,passing,left_out", [
    ("include", ["Revue Test", "English Test", "Unverified Test"], 1),
    ("last", ["English Test", "Unverified Test", "Revue Test"], 1),
    ("exclude", ["English Test", "Unverified Test"], 2),
])
def test_multilingual_venues(monkeypatch, capsys, corpus, choice, passing, left_out):
    default = run_fit(monkeypatch, capsys, corpus)
    out = run_fit(monkeypatch, capsys, corpus, "--multilingual-venues", choice)
    assert names(out["passing"]) == passing
    assert out["left_out_for_language"]["count"] == left_out
    scores = {r["name"]: r["score"] for r in default["passing"]}
    assert all(r["score"] == scores[r["name"]] for r in out["passing"])
    if choice == "exclude":
        assert out["left_out_for_language"]["note"] == (
            "1 more takes manuscripts in Chinese, with no mention of the language you would submit in; 1 more accepts English and other languages, left out as you asked")


def test_paper_json_fields():
    paper = fit_score.Paper.from_dict({"manuscript_languages": ["French"], "multilingual_venues": "last"})
    assert (paper.manuscript_languages, paper.multilingual_venues) == (["French"], "last")
    for blank in ({}, {"manuscript_languages": None, "multilingual_venues": None}, {"manuscript_languages": []}):
        paper = fit_score.Paper.from_dict(blank)
        assert (paper.manuscript_languages, paper.multilingual_venues) == (["English"], "include")
    with pytest.raises(ValueError):
        fit_score.Paper.from_dict({"multilingual_venues": "sometimes"})


# ---------- a Chinese title through the tools ----------


def test_similar_journals_leaves_out_what_the_target_cannot_reach(monkeypatch, capsys, corpus):
    monkeypatch.setattr(sys, "argv", ["similar_journals.py", "--journals-root", str(corpus),
                                      "--target", "english-test"])
    assert similar_journals.main() == 0
    out = capsys.readouterr()
    assert CHINESE_TITLE not in out.out and "Left out for language: 1" in out.err
    assert "English and other languages: English, French" in out.out
    # Found by its Chinese title.
    profiles = similar_journals.collect_profiles(corpus)
    assert similar_journals.find_target(profiles, "教育研究").slug == "bulletin-of-test-education"


def test_chinese_topics_match():
    paper = fit_score.Paper(topics=["教育政策"])
    assert fit_score.score_topic_density(paper, {"topics": [("教育政策研究", 500)]}) == 100.0
    assert fit_score._mentions_any("不收教育類稿件", ["教育"])
    assert not fit_score._mentions_any("Partial data", ["art"])


def test_chinese_evidence_is_not_called_contentless():
    assert not lint_content.is_contentless("徵稿簡則明列歡迎質性研究與敘事探究")
    assert lint_content.is_contentless("歡迎")


def test_site_manifest_carries_the_class_and_title(monkeypatch, capsys, corpus):
    (corpus.parent.parent / "TEMPLATE.md").write_text(
        (SCRIPTS.parent / "TEMPLATE.md").read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(site_manifest, "JOURNALS", corpus)
    assert site_manifest.main() == 0
    items = {i["slug"]: i for i in json.loads(capsys.readouterr().out)}
    chinese = items["bulletin-of-test-education"]
    assert chinese["name"] == CHINESE_TITLE and chinese["language_class"] == "non-english"
    assert chinese["facts"][0] == {"label": "Submission languages", "value": "Chinese (Traditional)"}
    assert items["unverified-test"]["language_class"] == "unverified"
    assert "Submission languages" not in {f["label"] for f in items["unverified-test"]["facts"]}


@pytest.mark.skipif(importlib.util.find_spec("pyalex") is None, reason="pyalex not installed")
def test_file_names_from_titles():
    import import_openalex
    assert import_openalex.needs_english_title(CHINESE_TITLE)
    assert not import_openalex.needs_english_title("Política & Sociedade")
    assert import_openalex.normalize_filename("Política & Sociedade") == "politica-and-sociedade"
    assert import_openalex.normalize_filename("The Journal of Personality") == "journal-of-personality"
