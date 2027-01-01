#!/usr/bin/env python3
"""
test_update_metrics.py — the monthly refresh rewrites a metric's number and its
date, and nothing else in the row.

The first scheduled run (2026-11-01) rewrote the whole date/source cell of every
metric row it touched. That deleted 161 "(OpenAlex, via spine)" provenance notes
and a hand-written caveat on Frontiers in Psychology's h-index ("whole
megajournal, not just PSP section"). Nothing in CI could have caught it: the
output validated and linted clean, because a missing note is not a violation.

Fixtures are small inline markdown snippets, not the real corpus.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import update_metrics as um  # noqa: E402


TODAY = "2026-11-22"
CAVEAT = "(OpenAlex — whole Frontiers in Psychology megajournal, not just PSP section)"


# ---------- refresh_date_cell ----------


def test_plain_date_is_replaced():
    assert um.refresh_date_cell("2026-05-16", TODAY) == TODAY


def test_hand_written_caveat_after_the_date_is_kept_verbatim():
    assert um.refresh_date_cell(f"2026-05-13 {CAVEAT}", TODAY) == f"{TODAY} {CAVEAT}"


def test_spine_tag_is_replaced_not_carried_over():
    # The value now comes from the API, so "via spine" would be a false provenance claim.
    assert um.refresh_date_cell("2026-05-16 (OpenAlex, via spine)", TODAY) == f"{TODAY} (OpenAlex)"


def test_spine_tag_match_ignores_case_and_spacing():
    assert um.refresh_date_cell("2026-07-13 ( openalex ,  via Spine )", TODAY) == f"{TODAY} (OpenAlex)"


def test_cell_without_a_date_still_gets_one_and_keeps_its_text():
    out = um.refresh_date_cell("(OpenAlex)", TODAY)
    assert out.startswith(TODAY) and "(OpenAlex)" in out


def test_refreshing_twice_does_not_accumulate_notes():
    once = um.refresh_date_cell(f"2026-05-13 {CAVEAT}", "2026-11-01")
    twice = um.refresh_date_cell(once, "2026-12-01")
    assert twice == f"2026-12-01 {CAVEAT}"


# ---------- apply_file_diff, end to end on one small file ----------

ENTRY = f"""# Example Journal

> **Last verified**: 2026-05-16

## Metrics

| Metric | Value | Source / date |
|---|---|---|
| **h-index** | 302 | 2026-05-13 {CAVEAT} |
| **2-yr Mean Citedness (OpenAlex IF proxy)** | 4.10 | 2026-05-16 (OpenAlex, via spine) |
| **i10-index** | 500 | 2026-05-16 |
| **Total Works** | 9000 | 2026-05-16 |

## Changelog
| Date | Change | By |
|------|--------|----|
| 2026-05-16 | Created | @maintainer |
"""


def _apply(tmp_path: Path, diffs: list[um.MetricDiff]) -> str:
    path = tmp_path / "example-journal.md"
    path.write_text(ENTRY, encoding="utf-8")
    um.apply_file_diff(um.FileDiff(path=path, issn="1234-5678", diffs=diffs), TODAY)
    return path.read_text(encoding="utf-8")


def test_apply_changes_number_and_date_but_keeps_the_rest_of_the_row(tmp_path):
    out = _apply(tmp_path, [
        um.MetricDiff("h_index", "302", "313"),
        um.MetricDiff("two_yr_citedness", "4.10", "4.25"),
        um.MetricDiff("i10_index", "500", "500"),          # unchanged: row must stay as it was
        um.MetricDiff("works_count", "9000", "9120"),
    ])
    assert f"| **h-index** | 313 | {TODAY} {CAVEAT} |" in out
    assert f"| **2-yr Mean Citedness (OpenAlex IF proxy)** | 4.25 | {TODAY} (OpenAlex) |" in out
    assert "| **i10-index** | 500 | 2026-05-16 |" in out
    assert f"| **Total Works** | 9120 | {TODAY} |" in out


def test_apply_dates_the_refresh_but_not_the_verification(tmp_path):
    """OpenAlex numbers say nothing about whether the policies are still true."""
    out = _apply(tmp_path, [um.MetricDiff("h_index", "302", "313")])
    assert f"> **Last verified**: 2026-05-16\n> **Metrics refreshed**: {TODAY}\n\n" in out
    assert f"| {TODAY} | Refreshed metrics from OpenAlex (h_index) | @bot |" in out
    assert out.count("Refreshed metrics from OpenAlex") == 1


def test_a_second_refresh_replaces_the_refresh_date(tmp_path):
    once = um.set_metrics_refreshed(ENTRY, "2026-11-01")
    twice = um.set_metrics_refreshed(once, "2026-12-01")
    assert twice == ENTRY.replace("2026-05-16\n\n## M", "2026-05-16\n> **Metrics refreshed**: 2026-12-01\n\n## M")


def test_the_source_line_of_the_metrics_gets_the_date_and_no_other_line():
    text = ("## Impact & Metrics\n\n> Source: {}\n\n| a |\n\n## Scope\n\n> Source: OpenAlex API. Retrieved 2026-05-05.\n")
    for line in ("OpenAlex 2-year mean citedness as IF proxy. For authoritative IF, consult JCR. Retrieved {}.",
                 "OpenAlex 2-year mean citedness. Retrieved {}.", "OpenAlex API. Retrieved {}. More.", "OpenAlex (CC0), retrieved {}, unless a row says otherwise."):
        assert um.set_source_retrieved(text.format(line.format("2026-05-05")), "2027-01-01") == text.format(line.format("2027-01-01"))
    for line in ("OpenAlex (CC0), retrieved 2026-05-05 (taken before the record was merged).", "Crossref, retrieved 2026-05-05.", "publisher page. Retrieved 2026-05-05."):
        assert um.set_source_retrieved(text.format(line), "2027-01-01") == text.format(line)


def test_every_metric_row_in_the_corpus_is_read():
    """274 entries kept an old citedness figure because of their row's label."""
    root = Path(um.__file__).resolve().parents[1] / "references" / "journals"
    unread = {p.stem: rows for p in root.rglob("*.md")
              if (rows := um.unread_rows(p.read_text(encoding="utf-8")))}
    assert not unread
    assert um.unread_rows("| **Two-year citedness** | 1.2 | 2026 |\n") == ["Two-year citedness"]


def test_apply_with_nothing_changed_leaves_the_file_alone(tmp_path):
    out = _apply(tmp_path, [um.MetricDiff("h_index", "302", "302")])
    assert out == ENTRY


# ---------- the helpers must be importable, and main() must say why, without pyalex ----------


def test_module_imports_without_pyalex_and_main_reports_it(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "pyalex", None)       # "from pyalex import ..." now raises ImportError
    monkeypatch.setattr(sys, "argv", ["update_metrics.py"])
    sys.modules.pop("update_metrics", None)
    try:
        fresh = importlib.import_module("update_metrics")
        assert fresh.Sources is None
        assert fresh.main() == 1
        assert "pyalex not installed" in capsys.readouterr().err
    finally:
        sys.modules.pop("update_metrics", None)


# ---------- the value cell keeps its note; large drops are held (2026-12-15) ----------


def test_value_cell_keeps_the_note_after_the_number():
    assert um.refresh_value_cell("250 (OpenAlex)", "262") == "262 (OpenAlex)"
    caveat = "1.86 (OpenAlex proxy, not JCR; the local spine snapshot of 2026-07-13 shows 1.00 for the same source)"
    assert um.refresh_value_cell(caveat, "1.98") == caveat.replace("1.86", "1.98", 1)
    assert um.refresh_value_cell("4.10 (OpenAlex, via spine)", "4.25") == "4.25 (OpenAlex)"
    assert um.refresh_value_cell("Not available", "12") == "12"


def test_a_note_is_not_a_change_and_an_empty_api_value_never_erases():
    assert not um.MetricDiff("h_index", "250 (OpenAlex)", "250").changed()
    assert not um.MetricDiff("h_index", "250", "").changed()
    assert um.MetricDiff("h_index", "250 (OpenAlex)", "262").changed()


def test_a_drop_over_ten_percent_is_held_not_written(tmp_path):
    big_drop = um.MetricDiff("h_index", "302", "250")   # -17%
    small_drop = um.MetricDiff("works_count", "9000", "8800")  # -2%
    assert big_drop.held() and not big_drop.to_write()
    assert small_drop.to_write() and not small_drop.held()
    out = _apply(tmp_path, [big_drop, small_drop])
    assert f"| **h-index** | 302 | 2026-05-13 {CAVEAT} |" in out   # untouched
    assert f"| **Total Works** | 8800 | {TODAY} |" in out
    assert f"| {TODAY} | Refreshed metrics from OpenAlex (works_count) | @bot |" in out


def test_only_held_drops_leave_the_file_alone(tmp_path):
    out = _apply(tmp_path, [um.MetricDiff("h_index", "302", "100")])
    assert out == ENTRY


# ---------- only a real OpenAlex ID is used; prose falls back to the ISSN (2026-12-15) ----------


def test_openalex_id_is_read_only_when_it_is_a_real_id():
    assert um.extract_openalex_id("| **OpenAlex ID** | https://openalex.org/S123456 |") == "https://openalex.org/S123456"
    assert um.extract_openalex_id("| **OpenAlex ID** | S987 |") == "S987"
    for prose in (
        "| **OpenAlex ID** | not recorded (live OpenAlex lookup unavailable) |",
        "| **OpenAlex ID** | Not looked up (OpenAlex not called in this pass) |",
        "| **OpenAlex ID** | Blank: the local spine row carries no OpenAlex ID |",
        "| **OpenAlex ID** | Blank. The spine row has no OpenAlex ID |",
    ):
        assert um.extract_openalex_id(prose) is None, prose


# ---------- provenance, other sources, entries with no reliable record (2026-12-15) ----------


def test_every_spine_provenance_phrase_becomes_openalex():
    cases = {
        "1195 (OpenAlex snapshot via spine, all years)": "1300 (OpenAlex, all years)",
        "4.10 (OpenAlex snapshot 2026-07-13 via spine; proxy, not JCR)": "4.25 (OpenAlex; proxy, not JCR)",
        "4.10 (OpenAlex proxy via spine, not JCR)": "4.25 (OpenAlex proxy, not JCR)",
        "1,195 (OpenAlex, all years, via spine)": "1300 (OpenAlex, all years)",
        "1,195 (OpenAlex, spine snapshot). Crossref lists 1,409 DOIs": "1300 (OpenAlex). Crossref lists 1,409 DOIs",
    }
    for old, want in cases.items():
        new = "4.25" if old.startswith("4.10") else "1300"
        assert um.refresh_value_cell(old, new) == want, old


def test_a_comparison_with_the_snapshot_is_history_and_stays():
    old = "1.86 (OpenAlex proxy, not JCR; the local spine snapshot of 2026-07-13 shows 1.00 for the same source)"
    assert um.refresh_value_cell(old, "1.98") == old.replace("1.86", "1.98", 1)


def test_a_number_from_another_source_is_held():
    hand = "108 items (98 articles) in issues 21.1 to 26.1 counted from the archive page"
    assert um.is_other_source(hand, "2026-04-22 (copy date)")
    assert not um.is_other_source("378 (whole journal)", "2026-12-15 (OpenAlex)")
    assert not um.is_other_source("250", "2026-11-23")
    assert not um.is_other_source("Blank: not in the spine row", "")
    d = um.MetricDiff("works_count", hand, "377", other_source=True)
    assert d.held() and not d.to_write() and d.held_reason() == "not an OpenAlex figure"


def test_an_entry_with_no_reliable_record_is_not_refreshed(tmp_path):
    path = tmp_path / "x.md"
    path.write_text(ENTRY.replace("## Changelog", "- Metrics from OpenAlex: no reliable record.\n\n## Changelog")
                    + "| **ISSN (Online)** | 1234-5678 |\n", encoding="utf-8")
    fd = um.compute_file_diff(path)
    assert fd.error and "no reliable record" in fd.error and not fd.diffs


# ---------- the source must share an ISSN with the entry (2026-12-16) ----------

SOURCED = ENTRY.replace("## Metrics", "| **ISSN (Print)** | 1234-5678 |\n| **ISSN (Online)** | 8765-432X |\n\n## Metrics")


def _diff_with_source(tmp_path, monkeypatch, issns, h=200):
    path = tmp_path / "e.md"
    path.write_text(SOURCED, encoding="utf-8")
    monkeypatch.setattr(um, "fetch_current_metrics", lambda issn, oid: {
        "h_index": h, "two_yr_citedness": 4.10, "i10_index": 500, "works_count": 9000,
        "_id": "https://openalex.org/S1", "_issns": issns,
    })
    return um.compute_file_diff(path)


def test_entry_issns_reads_every_issn_row():
    assert um.entry_issns(SOURCED) == {"1234-5678", "8765-432X"}


def test_a_source_sharing_no_issn_is_not_used(tmp_path, monkeypatch):
    fd = _diff_with_source(tmp_path, monkeypatch, ["9999-0000"])
    assert fd.error and "shares no ISSN" in fd.error and not fd.diffs


def test_a_large_drop_on_a_verified_source_is_written(tmp_path, monkeypatch):
    fd = _diff_with_source(tmp_path, monkeypatch, ["8765-432X"], h=200)   # 302 -> 200
    d = next(d for d in fd.diffs if d.field == "h_index")
    assert d.source_verified and d.large_drop() and d.to_write() and not d.held()


def test_a_large_drop_without_an_issn_to_check_is_held():
    d = um.MetricDiff("h_index", "302", "200")   # source_verified defaults to False
    assert d.held() and "not checkable" in d.held_reason()


# ---------- half a refresh is not written (2027-01-01) ----------


@pytest.mark.parametrize("unanswered, code", [(1, 0), (2, 3)])
def test_a_run_that_openalex_mostly_turned_down_writes_nothing(tmp_path, monkeypatch, capsys, unanswered, code):
    (tmp_path / "field").mkdir()
    for n in range(20):
        (tmp_path / "field" / f"e{n:02}.md").write_text(SOURCED, encoding="utf-8")
    asked = []

    def fetch(issn, oid):
        asked.append(issn)
        if len(asked) <= unanswered:
            raise OSError("too many 429 error responses")
        return {"h_index": 310, "two_yr_citedness": 4.10, "i10_index": 500, "works_count": 9000,
                "_id": "https://openalex.org/S1", "_issns": ["1234-5678"]}

    monkeypatch.setattr(um, "fetch_current_metrics", fetch)
    monkeypatch.setattr(um, "Sources", object())
    monkeypatch.setattr(sys, "argv", ["update_metrics.py", "--apply", "--journals-root", str(tmp_path)])
    assert um.main() == code
    written = [p for p in (tmp_path / "field").iterdir() if p.read_text(encoding="utf-8") != SOURCED]
    assert len(written) == (20 - unanswered if code == 0 else 0)
    assert ("nothing was written" in capsys.readouterr().err) == (code == 3)


def test_an_issn_is_looked_up_as_one_record(monkeypatch):
    """A filter uses up OpenAlex's daily allowance; one record by its id does not."""
    asked = []

    class One:
        def __getitem__(self, key):
            asked.append(key)
            return {"id": "https://openalex.org/S1"}

    monkeypatch.setattr(um, "Sources", One)
    um.fetch_current_metrics("1234-5678", None)
    assert asked == ["issn:1234-5678"]
