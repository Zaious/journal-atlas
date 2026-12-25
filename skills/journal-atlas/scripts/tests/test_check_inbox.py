"""research-inbox ledgers must agree with the entries' First-hand reports lines."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_inbox  # noqa: E402

HEADER = ",".join(check_inbox.COLUMNS)
LOG = "https://example.org/log.html"


def entry(reporter: str | None = None, submissions: int = 1) -> str:
    line = ""
    if reporter:
        line = (f"- year: 2026 | role: author | outcome: desk rejection | reporter: {reporter} "
                f"| via: public log {LOG} | public: yes | submissions: {submissions} | verified: no\n")
    return f"# Journal\n\n## Policies\n\n### First-hand reports\n\n{line}\n### AI-Research Notes\n\nx\n"


def row(entry_path="field/j-one", reporter="Ann Lee", submitted="2026-03-01", journal="J One"):
    return f"{reporter},{LOG},P1,{journal},{entry_path},ID-1,{submitted},desk rejection,2026-03-05,"


def setup(tmp_path, entries: dict[str, str], rows: list[str], header=HEADER):
    journals = tmp_path / "journals"
    for rel, text in entries.items():
        p = journals / f"{rel}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    if rows is not None:
        (inbox / "ledger.csv").write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return inbox, journals


def test_the_real_inbox_is_consistent():
    errors, _ = check_inbox.check()
    assert not errors, "\n".join(errors)


def test_matching_counts_pass(tmp_path):
    inbox, journals = setup(tmp_path, {"field/j-one": entry("Ann Lee", 2)}, [row(), row()])
    assert check_inbox.check(inbox, journals) == ([], [])


def test_a_report_without_a_name_is_matched_by_the_host_of_its_log(tmp_path):
    unnamed = check_inbox.fit_score.UNNAMED_REPORTER
    inbox, journals = setup(tmp_path, {"field/j-one": entry(unnamed, 1)}, [row(), row()])
    errors, _ = check_inbox.check(inbox, journals)
    assert any("submissions: 1, ledger lists 2" in e for e in errors)


def test_a_row_without_a_decision_is_not_counted(tmp_path):
    waiting = row().replace("desk rejection", "Under review")
    inbox, journals = setup(tmp_path, {"field/j-one": entry("Ann Lee", 1)}, [row(), waiting])
    assert check_inbox.check(inbox, journals) == ([], [])


def test_entry_undercounts_the_ledger(tmp_path):
    inbox, journals = setup(tmp_path, {"field/j-one": entry("Ann Lee", 1)}, [row(), row()])
    errors, _ = check_inbox.check(inbox, journals)
    assert any("submissions: 1, ledger lists 2" in e for e in errors)


def test_entry_reports_a_journal_the_ledger_lacks(tmp_path):
    inbox, journals = setup(
        tmp_path,
        {"field/j-one": entry("Ann Lee"), "field/j-two": entry("ann lee")},
        [row()],
    )
    errors, _ = check_inbox.check(inbox, journals)
    assert any(e.startswith("field/j-two") and "no row" in e for e in errors)


def test_reporters_without_a_ledger_are_not_checked(tmp_path):
    inbox, journals = setup(tmp_path, {"field/j-one": entry("Someone Else", 5)}, [row()])
    errors, pending = check_inbox.check(inbox, journals)
    assert errors == []
    assert len(pending) == 1  # Ann Lee's row has no line yet


def test_pending_fails_only_when_strict(tmp_path):
    inbox, journals = setup(tmp_path, {"field/j-one": entry()}, [row()])
    assert check_inbox.check(inbox, journals)[0] == []
    errors, _ = check_inbox.check(inbox, journals, strict=True)
    assert errors and errors[0].startswith("pending:")


def test_rows_outside_the_atlas_are_allowed(tmp_path):
    inbox, journals = setup(tmp_path, {}, [row(entry_path="", journal="Journal of Elsewhere")])
    assert check_inbox.check(inbox, journals) == ([], [])


def test_malformed_rows_fail(tmp_path):
    inbox, journals = setup(
        tmp_path, {"field/j-one": entry()},
        [row(entry_path="field/missing"), row(submitted="March 1, 2026"), row(reporter="")],
    )
    errors, _ = check_inbox.check(inbox, journals)
    text = "\n".join(errors)
    assert "is not a journal file" in text
    assert "YYYY-MM-DD" in text
    assert "'reporter' is empty" in text


def paper_row(paper, sid="", notes="", reporter="Ann Lee", entry_path="field/j-one", journal="J One"):
    return f'{reporter},{LOG},{paper},{journal},{entry_path},{sid},,desk rejected,,"{notes}"'


SAME_24 = "same submission as Paper 06: title extends Paper 06's; no page or ID of its own"


def test_a_marked_row_is_listed_but_not_counted(tmp_path):
    inbox, journals = setup(
        tmp_path, {"field/j-one": entry("Ann Lee", 2)},
        [paper_row("Paper 06", "EPI-1"), paper_row("Paper 14", "EPI-2"), paper_row("Paper 24", notes=SAME_24)],
    )
    assert check_inbox.check(inbox, journals) == ([], [])


def test_the_marker_needs_evidence(tmp_path):
    inbox, journals = setup(
        tmp_path, {"field/j-one": entry("Ann Lee", 1)},
        [paper_row("Paper 06", "EPI-1"), paper_row("Paper 24", notes="same submission as Paper 06: ")],
    )
    errors, _ = check_inbox.check(inbox, journals)
    assert any("needs the evidence" in e for e in errors)


def test_the_marker_must_match_one_row_of_the_same_reporter_and_journal(tmp_path):
    inbox, journals = setup(
        tmp_path, {"field/j-one": entry("Ann Lee", 1), "field/j-two": entry()},
        [paper_row("Paper 06", "EPI-1", entry_path="field/j-two"), paper_row("Paper 24", notes=SAME_24),
         paper_row("Paper 30")],
    )
    errors, _ = check_inbox.check(inbox, journals)
    assert any("must match exactly one row" in e and "found 0" in e for e in errors)


def test_different_ids_are_two_submissions(tmp_path):
    inbox, journals = setup(
        tmp_path, {"field/j-one": entry("Ann Lee", 1)},
        [paper_row("Paper 06", "EPI-1"), paper_row("Paper 24", "EPI-9", notes=SAME_24)],
    )
    errors, _ = check_inbox.check(inbox, journals)
    assert any("different submission IDs" in e for e in errors)


def test_a_marker_may_not_point_to_a_marked_row(tmp_path):
    inbox, journals = setup(
        tmp_path, {"field/j-one": entry("Ann Lee", 1)},
        [paper_row("Paper 01", "EPI-1"),
         paper_row("Paper 06", notes="same submission as Paper 01: same title"),
         paper_row("Paper 24", notes=SAME_24)],
    )
    errors, _ = check_inbox.check(inbox, journals)
    assert any("itself marked" in e for e in errors)


def test_wrong_header_fails(tmp_path):
    inbox, journals = setup(tmp_path, {}, [], header="journal,count")
    errors, _ = check_inbox.check(inbox, journals)
    assert errors and "header must be exactly" in errors[0]


NOT_USED = "not used: publication announcement only; says nothing about the journal's handling"


def test_a_not_used_row_is_neither_counted_nor_pending(tmp_path):
    inbox, journals = setup(
        tmp_path, {"field/j-one": entry("Ann Lee", 1), "field/j-two": entry()},
        [paper_row("Paper 06", "EPI-1"), paper_row("Paper 07", notes=NOT_USED),
         paper_row("Paper 08", notes=NOT_USED, entry_path="field/j-two", journal="J Two")],
    )
    assert check_inbox.check(inbox, journals, strict=True) == ([], [])


def test_a_report_line_resting_only_on_not_used_rows_fails(tmp_path):
    inbox, journals = setup(tmp_path, {"field/j-one": entry("Ann Lee", 1)}, [paper_row("Paper 07", notes=NOT_USED)])
    errors, _ = check_inbox.check(inbox, journals)
    assert any("no row" in e for e in errors)


def test_not_used_needs_a_reason(tmp_path):
    inbox, journals = setup(tmp_path, {"field/j-one": entry()}, [paper_row("Paper 07", notes="not used: ")])
    errors, _ = check_inbox.check(inbox, journals)
    assert any("needs the reason" in e for e in errors)
