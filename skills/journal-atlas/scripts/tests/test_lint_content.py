#!/usr/bin/env python3
"""Tests for lint_content.py's own checks — a linter that silently passes
everything is as bad as no linter."""
from __future__ import annotations

import os
import sys

import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lint_content  # noqa: E402


def test_uncited_high_methodology_score_flagged():
    content = """
## Soft Metadata

### Methodological Preferences

| Method | Receptiveness (0-5) | Evidence |
|--------|---------------------|----------|
| Autoethnography | 5 | Family norm |
"""
    violations = lint_content.check_uncited_high_scores(content)
    assert len(violations) == 1
    assert "Autoethnography" in violations[0]


def test_cited_high_methodology_score_not_flagged():
    content = """
## Soft Metadata

### Methodological Preferences

| Method | Receptiveness (0-5) | Evidence |
|--------|---------------------|----------|
| Meta-analysis | 4 | 12 articles found 2020-2025, https://example.com |
"""
    assert lint_content.check_uncited_high_scores(content) == []


def test_substantive_prose_justification_not_flagged():
    """The false-positive class that made the first version of this check
    unusable: a hand-authored justification naming a specific, checkable
    thing about the journal has no digit and no URL, but is nothing like a
    "Family norm" template default. Flagging it trains people to ignore
    the linter."""
    content = """
## Soft Metadata

### Sensitive Topics

| Topic Category | Receptiveness | Evidence |
|----------------|---------------|----------|
| Methodology critique | High | Methodology and Research Practice section explicitly welcomes critical work |
"""
    assert lint_content.check_uncited_high_scores(content) == []


def test_is_contentless_boundary():
    assert lint_content.is_contentless("Family norm")
    assert lint_content.is_contentless("Welcomed")
    assert lint_content.is_contentless("Core method")
    assert not lint_content.is_contentless("Core method — controlled cognitive experiments on memory")
    assert not lint_content.is_contentless("5 articles 2020-2025")  # has a digit -> cited


def test_low_score_never_flagged_even_if_uncited():
    """The whole point is asymmetric: only HIGH uncited claims are a problem."""
    content = """
## Soft Metadata

### Methodological Preferences

| Method | Receptiveness (0-5) | Evidence |
|--------|---------------------|----------|
| Autoethnography | 1 | |
"""
    assert lint_content.check_uncited_high_scores(content) == []


def test_uncited_high_sensitive_topic_flagged():
    content = """
## Soft Metadata

### Sensitive Topics

| Topic Category | Receptiveness | Evidence |
|-----------------|---------------|----------|
| BDSM / Kink | High | Family norm |
"""
    violations = lint_content.check_uncited_high_scores(content)
    assert any("BDSM" in v for v in violations)


def test_separator_row_not_treated_as_a_sensitive_topic():
    content = """
## Soft Metadata

### Sensitive Topics

| Topic Category | Receptiveness | Evidence |
|-----------------|---------------|----------|
| Drug use | Low | 0 articles |
"""
    assert lint_content.check_uncited_high_scores(content) == []


def test_tier1_with_placeholder_flagged():
    content = """
## Soft Metadata

### Framing Requirements

*(fill manually)*
"""
    violations = lint_content.check_tier1_placeholders(content)
    assert len(violations) == 1


def test_estimated_with_placeholder_not_flagged():
    """Estimated's whole point is family-level, not-yet-per-journal content —
    an unfilled cell there isn't a defect, it's the honest default state."""
    content = """
## Soft Metadata

> [!WARNING]
> **Estimated (not sourced per journal; not human-verified)** — family-level adaptation.

### Framing Requirements

*(fill manually)*
"""
    assert lint_content.check_tier1_placeholders(content) == []


def test_ai_researched_without_signal_quality_flagged():
    content = """
## Soft Metadata

> [!NOTE]
> **AI-Researched (2026-07-13)** — per-journal sourced facts.

### AI-Research Notes

Some findings, no score mentioned anywhere.
"""
    assert lint_content.check_ai_researched_has_signal_quality(content) != []


def test_ai_researched_with_signal_quality_not_flagged():
    content = """
## Soft Metadata

> [!NOTE]
> **AI-Researched (2026-07-13)** — per-journal sourced facts. Overall
> `signal_quality` for this pass: **2/5**.
"""
    assert lint_content.check_ai_researched_has_signal_quality(content) == []


def test_tier1_entry_unaffected_by_ai_researched_check():
    content = "## Soft Metadata\n\n### Epistemological & Political Leanings\n"
    assert lint_content.check_ai_researched_has_signal_quality(content) == []


# ---------- baseline mechanism (freezes pre-existing debt, blocks new/worse) ----------


def test_baseline_missing_file_treated_as_empty():
    assert lint_content._load_baseline("/does/not/exist.json") == {}


def test_relkey_is_relative_and_forward_slashed():
    p = os.path.join(lint_content.JOURNALS_ROOT, "hci", "acm-chi.md")
    key = lint_content.relkey(p)
    assert key == "hci/acm-chi.md"
    assert "\\" not in key


# --- experiential signal_quality backed by written counts ---------------------

def _overall(experiential: str) -> str:
    return ("**Overall signal_quality: 3/5.** Layer scores: policy and format 3/5 (guidelines "
            f"read 2026-11-23); soft-metadata counts 3/5 (Crossref); {experiential}.\n")


def test_experiential_three_on_a_small_single_survey_flagged():
    # 2026-12-16, Minds and Machines draft: APA n=3 alone raised the score to 3.
    content = _overall("experiential 3/5 (APA Journal Survey n=3; SciRev n=0)")
    violations = lint_content.check_experiential_score_backed(content)
    assert len(violations) == 1
    assert "3/5" in violations[0] and "at most 2/5" in violations[0]
    assert "APA Journal Survey n=3" in violations[0]


def test_experiential_score_with_empty_scirev_page_flagged():
    # A page with 0 reviews is not evidence for a higher band.
    content = _overall("experiential layer 3 (SciRev page found, 0 reviews displayed)")
    assert lint_content.check_experiential_score_backed(content)


def test_experiential_top_band_needs_first_hand_n_of_five():
    assert lint_content.check_experiential_score_backed(
        _overall("experiential 5/5 (SciRev n=7)")) == []
    assert lint_content.check_experiential_score_backed(
        _overall("experiential layer 3 (SciRev n = 10; one trade-press article)")) == []
    assert lint_content.check_experiential_score_backed(
        _overall("experiential 5/5 (SciRev n=4)"))


def test_crowdsourced_labels_reach_the_middle_band_only():
    # Two discussion sources with n>=2 each support 3-4, never 5.
    two = "experiential {s}/5 (LetPub 3 reviews, 小木虫 n=5)"
    assert lint_content.check_experiential_score_backed(_overall(two.format(s=4))) == []
    assert lint_content.check_experiential_score_backed(_overall(two.format(s=5)))
    # One discussion source is not "multiple public discussions".
    assert lint_content.check_experiential_score_backed(
        _overall("experiential 3/5 (LetPub 9 reviews)"))


def test_low_experiential_scores_need_no_counts():
    assert lint_content.check_experiential_score_backed(
        _overall("experiential 2/5 (journal median only)")) == []


def test_arrow_takes_the_new_score():
    content = "Experiential signal_quality 1/5 → 3/5 (SciRev n=1).\n"
    assert lint_content.check_experiential_score_backed(content)


def test_changelog_rows_are_not_read():
    content = ("| 2026-12-16 | experiential signal_quality 1/5 → 3/5 | AI-assisted |\n"
               + _overall("experiential 2/5 (SciRev n=1)"))
    assert lint_content.check_experiential_score_backed(content) == []


def test_aggregate_ai_research_line_is_not_an_experiential_score():
    content = ("Policies/Positioning/Experiential Soft Metadata from AI research "
               "(signal_quality 4/5).\n")
    assert lint_content.check_experiential_score_backed(content) == []


def test_first_hand_reports_section_counts_toward_the_score():
    items = "\n".join(f"- year: 2026 | role: author | outcome: accepted | reporter: @r{i} | via: contributor | public: yes"
                      for i in range(5))
    content = (_overall("experiential 5/5 (first-hand reports below; SciRev n=0)")
               + "\n### First-hand reports\n" + items + "\n")
    assert lint_content.check_experiential_score_backed(content) == []


def test_reasoned_exception_skips_the_check_but_a_bare_one_does_not():
    claim = _overall("experiential 3/5 (APA Journal Survey n=3)")
    reasoned = claim + "<!-- lint-exception: experiential-score: editor interview published 2026 -->\n"
    bare = claim + "<!-- lint-exception: experiential-score: ok -->\n"
    assert lint_content.check_experiential_score_backed(reasoned) == []
    assert lint_content.check_experiential_score_backed(bare)


def test_number_words_and_counts_before_the_source():
    assert lint_content.experiential_evidence("one SciRev review; LetPub 2 reviews") == [
        ("SciRev", 1), ("LetPub", 2)]


# --- a cell marked as having no value gives the readers no number -------------

def _review_cycle(cell: str) -> str:
    return ("## Metrics\n\n### Review Cycle Time\n\n| Stage | Value | Notes |\n|---|---|---|\n"
            f"| **Time to acceptance (total)** | {cell} | |\n\n### Publication Frequency\n")


def test_pending_review_time_cell_with_a_figure_is_not_read():
    # 2026-12-16, Topoi draft: fit_score.py read 13 months from this cell. Since
    # 2026-12-22 the reader itself skips a cell that opens as pending.
    cell = ("*(pending — APA avg publication 13 months, n=5, is a survey average, "
            "not a time-to-acceptance figure; see note)*")
    violations = lint_content.check_no_value_cell_not_read(_review_cycle(cell))
    assert violations == []


def test_review_time_figure_that_the_cell_disowns_is_flagged():
    cell = "~4 months on average, a survey mean and not a time-to-acceptance figure"
    violations = lint_content.check_no_value_cell_not_read(_review_cycle(cell))
    assert any("fit_score.py reads 4.0 months" in v for v in violations)


def test_blank_cell_with_a_year_is_not_read_as_months():
    # query_journals.py used to read the first number: 2026 months.
    cell = "Blank. SciRev lists no reviews (retrieved 2026-11-23)"
    assert lint_content.check_no_value_cell_not_read(_review_cycle(cell)) == []


def test_real_review_time_is_not_flagged():
    assert lint_content.check_no_value_cell_not_read(_review_cycle("~4 months (SciRev n=12)")) == []


def test_pending_word_limit_with_typical_range_flagged():
    content = "| **Word limit** | *(pending — publisher typical 6,000–10,000 words)* | |\n"
    violations = lint_content.check_no_value_cell_not_read(content)
    assert any("Word limit" in v and "10000 words" in v for v in violations)


def test_pending_apc_with_amount_flagged():
    content = "### Open Access\n\n| **APC** | *(pending — publisher list price $3,000)* | |\n"
    violations = lint_content.check_no_value_cell_not_read(content)
    assert any("APC" in v for v in violations)


def test_score_followed_by_sentence_punctuation_is_read():
    # Codex on PR #20: "experiential 3/5." used to escape the check.
    assert lint_content.check_experiential_score_backed("experiential 3/5.\n")
    assert lint_content.check_experiential_score_backed("experiential 1/5 → 3/5, see notes\n")
    assert lint_content.check_experiential_score_backed("experiential layer 3; nothing else\n")


def test_dates_and_decimals_are_not_scores():
    assert lint_content.check_experiential_score_backed("experiential 2026-11-23 check\n") == []
    assert lint_content.check_experiential_score_backed("experiential 3.5 months\n") == []


# --- Check 7: first-hand reports, one line per reporter

def _reports(*lines: str) -> str:
    return "\n### First-hand reports\n" + "\n".join(lines) + "\n\n### Next section\n"


_GOOD = "- year: 2026 | role: author | outcome: desk rejection | reporter: an author's public submission log | via: public log https://example.org/log | public: yes"


def test_well_formed_first_hand_items_pass():
    content = _reports(_GOOD + " | submissions: 3",
                       "- year: 2025 | role: reviewer | outcome: accepted | reporter: @someone | via: contributor | public: yes")
    assert lint_content.check_first_hand_items(content) == []


def test_same_reporter_twice_is_flagged():
    content = _reports(_GOOD, _GOOD.replace("2026", "2025"))
    problems = lint_content.check_first_hand_items(content)
    assert len(problems) == 1 and "2 items" in problems[0]


def test_reporter_compared_without_case_or_at_sign():
    content = _reports(_GOOD.replace("an author's public submission log", "@AnnL"),
                       _GOOD.replace("an author's public submission log", "annl"))
    assert any("2 items" in p for p in lint_content.check_first_hand_items(content))


def test_indented_or_free_text_items_are_flagged():
    content = _reports(_GOOD, "  - submissions: 3", "- Ann Lee, 2026, desk rejected")
    problems = lint_content.check_first_hand_items(content)
    assert len(problems) == 2 and all("not a report line" in p for p in problems)


def test_missing_fields_and_bad_submission_count_are_flagged():
    content = _reports("- year: 2026 | role: author | outcome: desk rejection | submissions: three")
    problems = lint_content.check_first_hand_items(content)
    assert any("reporter, via, public" in p for p in problems)
    assert any("whole number" in p for p in problems)


def test_one_reporter_with_many_submissions_counts_once_toward_the_score():
    content = (_overall("experiential 5/5 (first-hand reports below)")
               + _reports(_GOOD + " | submissions: 5"))
    problems = lint_content.check_experiential_score_backed(content)
    assert problems and "first-hand reports n=1" in problems[0]


def test_five_reporters_still_reach_the_top_band():
    items = [_GOOD.replace("an author's public submission log", f"@r{i}") for i in range(5)]
    content = _overall("experiential 5/5 (first-hand reports below)") + _reports(*items)
    assert lint_content.check_experiential_score_backed(content) == []



def test_via_must_be_contributor_or_a_public_log_url():
    content = _reports(_GOOD.replace("public log https://example.org/log", "twitter"),
                       _GOOD.replace("an author's public submission log", "@x").replace(
                           "public log https://example.org/log", "public log (no link)"))
    problems = lint_content.check_first_hand_items(content)
    assert len(problems) == 2 and all("via must be" in p for p in problems)


def test_first_hand_kinds_tell_contributor_from_public_log():
    from fit_score import first_hand_kinds, has_first_hand_report
    contributor = _GOOD.replace("an author's public submission log", "@x").replace(
        "public log https://example.org/log", "contributor")
    assert first_hand_kinds(_reports(_GOOD)) == {"public_log"}
    assert first_hand_kinds(_reports(_GOOD, contributor)) == {"public_log", "contributor"}
    assert first_hand_kinds("Desk reject in 6 days (personal experience 2026).") == {"contributor"}
    # A line without a valid via is not counted anywhere; the lint flags it.
    assert not has_first_hand_report(_reports(_GOOD.replace("public log https://example.org/log", "twitter")))


def test_a_public_log_is_reported_without_name_number_or_open_outcome():
    def problems(**swap):
        line = _GOOD
        for old, new in swap.values():
            line = line.replace(old, new)
        return lint_content.check_first_hand_items(_reports(line))

    assert problems() == []
    assert "do not name" in problems(a=("an author's public submission log", "Ann Lee"))[0]
    assert "no decision yet" in problems(a=("desk rejection", "desk rejection; under review"))[0]
    assert "manuscript number" in problems(a=("public: yes", "public: yes | notes: SYNT-D-26-01234"))[0]
    # A contributor may use a handle, and an address may hold a number of that shape.
    assert problems(a=("an author's public submission log", "@x"), b=("public log https://example.org/log", "contributor")) == []
    assert problems(a=("example.org/log", "example.org/SYNT-D-26-01234")) == []


def test_two_public_logs_are_two_reporters():
    content = _reports(_GOOD, _GOOD.replace("example.org", "example.net"))
    assert lint_content.check_first_hand_items(content) == []


# --- Check 8: editorial statements on their own 0-4 scale

def _editorial(score_line: str) -> str:
    return ("\n### Editorial Statements\n\n" + score_line + "\n\n| Date | Who | Type |\n|---|---|---|\n"
            "\n### Next section\n")


def test_editorial_score_on_four_point_scale_passes():
    assert lint_content.check_editorial_statements_score(_editorial("**signal_quality (0-4)**: 3/4")) == []
    assert lint_content.check_editorial_statements_score(_editorial("**signal_quality (0-4)**: 2")) == []


def test_editorial_score_out_of_five_is_flagged():
    assert lint_content.check_editorial_statements_score(_editorial("**signal_quality (0-4)**: 4/5"))
    assert lint_content.check_editorial_statements_score(_editorial("**signal_quality (0-4)**: 5"))


def test_editorial_score_outside_the_section_is_not_read():
    content = "**Overall signal_quality: 5/5.**\n" + _editorial("**signal_quality (0-4)**: 1/4")
    assert lint_content.check_editorial_statements_score(content) == []


# --- check 9: no Impact Factor figures

def test_impact_factor_row_with_a_figure_fails():
    row = "| **Impact Factor** | 3.4 (2024 JCR) | 2026-05-17 |\n"
    assert lint_content.check_no_impact_factor_figures(row)


def test_impact_factor_row_with_a_link_and_date_passes():
    row = ("| **Impact Factor** | See the [publisher's journal page](https://link.springer.com/journal/10805). "
           "The Journal Impact Factor is Clarivate (JCR) subscription data and is not copied here. | 2026-12-16 |\n")
    assert not lint_content.check_no_impact_factor_figures(row)


def test_pending_impact_factor_row_passes():
    row = "| **Impact Factor** | *(pending — not baked in; JCR is subscription-only, see docs/ATLAS_V2_DESIGN.md §6.1)* | |\n"
    assert not lint_content.check_no_impact_factor_figures(row)


def test_impact_factor_figure_in_prose_fails():
    assert lint_content.check_no_impact_factor_figures("- LetPub: IF 2.67, Q3\n")
    assert lint_content.check_no_impact_factor_figures("- 僅含期刊基本資料(影響因子4.1、年刊12期)\n")
    assert lint_content.check_no_impact_factor_figures("- 僅由摘要得知該文存在及IF=3.5等基本資訊\n")


def test_prose_without_a_figure_passes():
    assert not lint_content.check_no_impact_factor_figures("- LetPub: IF (figure not copied), Q3; if 2 reviewers agree\n")


# --- check 10: no long quotations

def test_long_quotation_fails():
    line = '- Scope: "' + "word " * 45 + '" (https://example.org)\n'
    assert lint_content.check_no_long_quotations(line)


def test_text_between_two_short_quotes_is_not_a_quotation():
    line = '- It says "short one" and then ' + "plain words " * 30 + 'before "another short one".\n'
    assert not lint_content.check_no_long_quotations(line)


def test_long_cjk_quotation_fails():
    assert lint_content.check_no_long_quotations("- 頁面寫道「" + "很長的引文" * 45 + "」\n")


def test_quote_marks_inside_code_are_ignored():
    line = '- regex `"' + "x" * 250 + '"` counted\n'
    assert not lint_content.check_no_long_quotations(line)


def _fh(line):
    return f"### First-hand reports\n\n{line}\n\n### AI-Research Notes\n"


def test_first_hand_report_without_venue_signal_flagged():
    base = "- year: 2026 | role: author | outcome: {o} | reporter: A B | via: public log https://x.org | public: yes"
    for o in ("withdrawn by author", "transferred in, then retired", "published | notes: publication announcement only"):
        assert any("says nothing about how the venue" in p
                   for p in lint_content.check_first_hand_items(_fh(base.format(o=o)))), o
    for o in ("desk rejection", "published | notes: submitted 2026-01-02, accepted 2026-04-01"):
        assert not any("says nothing" in p for p in lint_content.check_first_hand_items(_fh(base.format(o=o)))), o


# The lines an audit found in entries on 2026-12-22, which the first version of check 9 let through.
JCR_LINES = [
    "| **Quartile (by field)** | Q1, Computer Science, Artificial Intelligence, rank 6/210 (June 2026 JCR release); CiteScore Q1 | 2026-12-16 |",
    "- Impact-factor figures differ slightly by source vintage: publisher 18.8 (2025) vs LetPub 18.77; older pages show 13.9.",
    "| **Quartile (by field)** | ESCI, JCR Q2, Information Science & Library Science, 72/172 (June 2026 release) | 2026-12-16 |",
    "- 知乎 zhihu: 中科院三區、JCR Q2、影響因子約3、審稿週期約3個月",
    "- 稱審稿認真、速度快，IF (figure not copied)、JCR Q3）",
    "| **Impact Factor** | *(pending — JCR-indexed, IF ~5 estimated)* | |",
    "- 簡短分類描述(中科院四區/JCR Q3/影響因子(數字不轉錄))",
    "- 分區(中科院4區/JCR Q4)等制式資料",
    "- 基本資料(IF (figure not copied), JCR Q3, 中科院心理學3區)",
    "- CiteScore(7.5)、分區(中科院三區、JCR Q2)等量化指標",
    "consistent metadata: bimonthly, IF (figure not copied), JCR Q1, CAS 分区2, review speed",
    "impact factor (figure not copied), ranked 38/184 in the Clinical Psychology category.",
    "- 該刊為JCR二區、中科院SSCI三區",
    "titles ('影響因子為4+，中科院3區') could not be opened",
    '| **Impact Factor (JCR)** | Not recorded. The about page shows "3.8" with no year. | 2026-11-23 |',
    "a snippet mentioned the journal has slipped from JCR Tier 1 to Tier 2 in recent years",
]


@pytest.mark.parametrize("line", JCR_LINES)
def test_clarivate_values_found_by_the_audit_fail(line):
    assert lint_content.check_no_impact_factor_figures(line + "\n")


ALLOWED_LINES = [
    "| **Quality-tier facts (not JCR/SJR quartile)** | CAS 中科院分区: 1 [15/795] (Philosophy); JUFO (Finland): level 3 | 2026-07-13 |",
    "| **Quartile (by field)** | CiteScore Q1 in Artificial Intelligence (7/570, 98th percentile) | 2026-12-16 |",
    "| **Quartile (by field)** | Q1 Philosophy; Q2 Psychology (SCImago 2025) | 2026-12-16 |",
    "| **Impact Factor** | *(pending — not baked in; JCR is subscription-only, see docs/ATLAS_V2_DESIGN.md §6.1)* | |",
    "- 僅含 impact factor (figure not copied)、CiteScore(7.5)、分區(中科院三區)等量化指標",
    "- consistent metadata: IF (figure not copied), CAS 分区2, review speed 4-8 weeks",
    "- JCR-indexed (SSCI); SCImago Q1",
    "- JCR data are not copied here; the CiteScore is 6.1.",
    "- Different impact factors are given (observed 2026-12-05). Neither figure is copied here.",
    "- If 2 of 3 reviewers agree, the editor decides.",
]


@pytest.mark.parametrize("line", ALLOWED_LINES)
def test_allowed_metric_text_passes(line):
    assert not lint_content.check_no_impact_factor_figures(line + "\n")


# --- local drive paths, in every tracked file ---------------------------------

# Put together here, so that this file does not hold one itself.
DRIVE = "D" + ":"


@pytest.mark.parametrize("text", [
    DRIVE + "/work/atlas/notes.md",
    "see `" + DRIVE + "\\work\\atlas`",
    '"path": "' + DRIVE + "\\\\work\\\\atlas" + '"',
])
def test_a_local_drive_path_is_flagged_by_line_and_not_repeated(text):
    problems = lint_content.check_no_local_paths("first line\n" + text)
    assert len(problems) == 1 and problems[0].startswith("line 2:")
    assert "work" not in problems[0]


@pytest.mark.parametrize("text", [
    "https://example.org/a/b and HTTP://EXAMPLE.ORG/a/b",
    r"(?-i:\b(?:I|We|we)\b) and (?-i:\bAI\b)|\bChatGPT\b",
    "C" + ":/Windows/Fonts/arial.ttf",
    "C" + ":/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    "DOI:10.1000/182/x, ratio A:/b, skills/journal-atlas/references/journals/hci/x.md",
])
def test_urls_patterns_and_system_folders_are_not_local_paths(text):
    assert lint_content.check_no_local_paths(text) == []


def test_no_tracked_file_holds_more_local_paths_than_the_baseline():
    baseline = lint_content._load_baseline(lint_content.DEFAULT_BASELINE_PATH)
    found = lint_content.lint_local_paths()
    assert {k: v for k, v in found.items() if len(v) > baseline.get(k, 0)} == {}


# --- Check 12: no hidden text

HEADED = "<!-- schema: v1.3 -->\n<!-- Generated by scripts/import_openalex.py on 2026-12-01. -->\n# A Journal\n\n## Soft Metadata\n\n"

HIDDEN_LINES = [
    "- Takes interviews. <!-- a note for the reader -->",
    "<!-- several\nlines -->",
    "<!-- never closed",
    "- Takes\u200b interviews.",
    "- Takes interviews.\U000e0041\U000e0042",
    '- See [the guide](https://a.example/x "a note").',
    "[note]: https://a.example/x (a note)",
    '- <span title="a note">Takes interviews.</span>',
]


@pytest.mark.parametrize("line", HIDDEN_LINES)
def test_text_that_the_page_does_not_show_fails(line):
    assert lint_content.check_no_hidden_text(HEADED + line + "\n")


@pytest.mark.parametrize("line", [
    "- Takes interviews ([guide](https://a.example/x_(y)), read 2026-12-01).",
    "- [Another Journal](another-journal.md) (same publisher)",
    "- The form asks for <name> and <book title>; p < 0.05 = significant.",
    "- \u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645",
    "<!-- lint-exception: experiential-score: editor interview published in print only -->",
])
def test_ordinary_lines_pass(line):
    assert not lint_content.check_no_hidden_text(HEADED + line + "\n")


@pytest.mark.parametrize("comment,passes", [
    ("<!-- Scaffold built by hand on 2026-12-01. -->", True),
    ("<!-- Dear reader, note this. -->", False),
])
def test_the_comments_above_the_title_say_how_the_file_was_made(comment, passes):
    assert bool(lint_content.check_no_hidden_text(HEADED.replace("# A", comment + "\n# A"))) is not passes


def test_no_entry_holds_hidden_text():
    found = {}
    for path in lint_content.collect_files([]):
        with open(path, encoding="utf-8") as f:
            problems = lint_content.check_no_hidden_text(f.read())
        if problems:
            found[lint_content.relkey(path)] = problems
    assert not found


def test_the_scorer_reads_only_what_the_page_shows(tmp_path):
    entry = tmp_path / "x.md"
    entry.write_text("<!-- schema: v1.3 -->\n# A\u200b Journal<!-- note -->\n\n## Format\n<!-- never closed\n", encoding="utf-8")
    assert lint_content.fit_score.parse_journal_file(entry)["name"] == "A Journal"


def _ai_entry(publisher, summary):
    return (f"| **Publisher** | {publisher} |\n\n## Soft Metadata\n\n### AI Policy\n\n"
            f"| Field | Value |\n|---|---|\n| **Summary** | {summary} |\n")


def test_ai_rule_of_another_publisher_fails():
    text = "No drafting ([source](https://authorservices.taylorandfrancis.com/x/), read 2026-12-18)"
    publisher = "Wiley, for a society. Source: Crossref. Note: a Taylor & Francis page names it too"
    assert lint_content.check_ai_rule_of_own_publisher(_ai_entry(publisher, text))


@pytest.mark.parametrize("publisher,url", [
    ("Routledge", "https://authorservices.taylorandfrancis.com/x/"),
    ("Multidisciplinary Digital Publishing Institute", "https://www.mdpi.com/ethics"),
    ("A society, published by Wiley", "https://www.wiley.com/ai"),
    ("Imprint Academic", "https://www.imprint.co.uk/AI-Policy.pdf"),
    ("*(pending)*", "https://www.wiley.com/ai"),
])
def test_ai_rule_of_own_publisher_passes(publisher, url):
    assert not lint_content.check_ai_rule_of_own_publisher(_ai_entry(publisher, f"Disclose use ({url})"))


NOTE = "> AI-research note (not broken down per-stage): "
POINTER = "\n\n| Pre-submission | *(see note above)* | |\n"


@pytest.mark.parametrize("text", [
    NOTE + "*(pending)*" + POINTER,
    "| **ISSN (Print)** | 1751-9004 |\n| **ISSN (Online)** | 1751-9004 (source) |\n",
    "Notes: pages.txt in the researcher's scratch folder.\n",
    "The text was saved for the independent verifier.\n",
])
def test_pointers_that_lead_nowhere_fail(text):
    assert len(lint_content.check_pointers_lead_somewhere(text)) == 1


@pytest.mark.parametrize("text", [
    NOTE + "Preprints are accepted." + POINTER,
    "| **ISSN (Print)** | None stated; the journal gives a single ISSN, 2414-4088 |\n| **ISSN (Online)** | 2414-4088 |\n",
    "| **ISSN (Print)** | 1751-9003 |\n| **ISSN (Online)** | 1751-9004 |\n",
    "A theory built from scratch.\n",
])
def test_pointers_that_lead_somewhere_pass(text):
    assert not lint_content.check_pointers_lead_somewhere(text)


# ---------- checks 15 to 18: dates, open calls, status wording, unit of the limit ----------


@pytest.mark.parametrize("text, wrong", [
    ("1 open call: Maps (31 June 2027)", ["31 June 2027"]),
    ("due February 29, 2027; read 2026-13-01", ["February 29, 2027", "2026-13-01"]),
    ("29 February 2028, 31 December 2027, 2026-12-25 and June 2027", []),
    ("[page](https://example.org/2026-31-12) and https://example.org/2026-02-30/x", []),
])
def test_a_date_that_does_not_exist(text, wrong):
    assert lint_content.impossible_dates(text) == wrong
    assert len(lint_content.check_dates_exist(text)) == len(wrong)


def _special_issues(cell, read="2026-12-22"):
    return f"| **Special issues?** | {cell} ([source](https://example.org/x), read {read}) |\n"


@pytest.mark.parametrize("cell, count", [
    ("1 open call: Maps (17 July 2026)", 1),
    ("2 open calls: Maps (17 July 2027); Borders (1 May 2026)", 1),
    ("3 open calls: Maps (17 July 2026); Borders (1 May 2026)", 1),                  # not divided into calls: its last date
    ("1 open call: Maps (22 December 2026)", 0),                                     # the last day
    ("1 open call: Maps (abstracts by 1 December 2026; papers by 1 June 2027)", 0),
    ("No open call: the only one listed, Maps, closed on 13 October 2026", 0),
    ("The last call, on maps, closed on 31 October 2026", 0),
])
def test_an_open_call_was_open_when_the_page_was_read(cell, count):
    assert len(lint_content.check_open_calls_open_when_read(_special_issues(cell))) == count


def test_a_call_that_passed_since_it_was_read_is_no_error():
    """The day of the run plays no part: nobody changed the file."""
    assert not lint_content.check_open_calls_open_when_read(_special_issues("1 open call: Maps (1 May 2020)", read="2020-04-01"))


@pytest.mark.parametrize("line, passes", [
    ("> **Publication status:** Not open to submissions — the page says so", True),
    ("> **Publication status:** Appears to have ceased publication", True),
    ("> **Publication status:** Ceased publication — the home page says so", True),
    ("> **Publication status:** Paused until 2020-01-18 — the date has passed", True),
    ("> **Publication status:** Paused — closed to new submissions until 2027-01-18", True),
    ("> **Publication status:** Paused — new English manuscripts only", True),
    ("> **Publication status:** Dormant or uncertain — no recent issue", True),
    ("> **Publication status:** Uncertain — the last issue is from 2025", True),
    ("> **Publication status:** Open to submissions", False),
    ("> **Publication status:** Closed to submissions", False),
    ("> **Publication status**: Not open to submissions", False),   # the colon outside: no reader finds the banner
    ("Publication status: not open to submissions", False),
])
def test_the_status_banner_uses_a_known_wording(line, passes):
    assert (lint_content.check_publication_status_wording(line + "\n") == []) is passes


@pytest.mark.parametrize("cell, passes", [
    ("13,000 words in total including abstract", True),
    ("Up to 20,000 characters (字) in Chinese or 10,000 words in English", True),
    ("About 15,000 characters (字)", True),
    ("60,000 characters, spaces excluded", True),
    ("12,000 characters including spaces", True),
    ("13,000 characters in total including abstract", False),
    ("Research articles up to 40,000 words in Chinese or 12,000 words in English", False),
])
def test_the_unit_of_the_word_limit(cell, passes):
    row = f"| **Word limit** | {cell} |\n"
    assert (lint_content.check_word_limit_unit(row) == []) is passes
