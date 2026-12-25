#!/usr/bin/env python3
"""check_inbox.py — research-inbox ledgers must agree with the entries.

A ledger (research-inbox/*.csv, format in research-inbox/README.md) lists
every submission one reporter's source records, one row per submission, as
read from the source. The entries' `### First-hand reports` lines are written
from it. This checks the two against each other:

  * every row is well formed: known columns, https source, ISO dates, an
    `entry` that names an existing journal file (or is blank when the journal
    is not in the Atlas);
  * for each reporter that has a ledger, every entry with a report line from
    that reporter has ledger rows, and its `submissions:` equals the number
    of rows for that entry;
  * ledger rows whose entry has no report line from the reporter yet are
    "pending": listed, and an error only with --strict;
  * a row whose notes start `same submission as <paper>: <evidence>` stays in
    the ledger but is not counted. Its <paper> must name exactly one other,
    unmarked row of the same reporter and journal; the two may not carry
    different submission IDs; the evidence may not be empty. When the marker
    may be used is in research-inbox/README.md ("Two rows, one submission").
  * a row whose notes start `not used: <reason>` stays in the ledger but is
    not counted and no report line is expected for it: the source records the
    submission but says nothing a reader could use to choose a venue (a
    publication announcement, a withdrawal by the author). The reason may not
    be empty. When to use it is in research-inbox/README.md ("Rows not used");
  * a row whose outcome is still open ("under review", "under consideration",
    "submitted") is not counted either: an entry reports decisions, and does
    not point to a paper that is still in anonymous review.

An entry does not name the author of a public log. Its report line is matched
to the ledger by the log's host.

Exit 0 when consistent, 1 otherwise.

Usage:
    python skills/journal-atlas/scripts/check_inbox.py [--strict]
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fit_score  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[1]
JOURNALS = SKILL / "references" / "journals"
INBOX = REPO / "research-inbox"

COLUMNS = [
    "reporter", "source_url", "paper", "journal_name", "entry",
    "submission_id", "submitted", "outcome", "decided", "notes",
]
REQUIRED = ("reporter", "source_url", "journal_name", "outcome")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
SAME = re.compile(r"same submission as\s+([^:]+?)\s*:\s*(.*)", re.I | re.S)
NOT_USED = re.compile(r"not used\s*:\s*(.*)", re.I | re.S)


def read_ledgers(inbox: Path, journals: Path) -> tuple[list[dict[str, str]], list[str]]:
    rows: list[dict[str, str]] = []
    errors: list[str] = []
    for path in sorted(inbox.glob("*.csv")):
        with path.open(encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames != COLUMNS:
                errors.append(f"{path.name}: header must be exactly {','.join(COLUMNS)}")
                continue
            for n, row in enumerate(reader, start=2):
                where = f"{path.name}:{n}"
                row = {k: (v or "").strip() for k, v in row.items() if k is not None}
                for col in REQUIRED:
                    if not row[col]:
                        errors.append(f"{where}: '{col}' is empty")
                if row["source_url"] and not row["source_url"].startswith("https://"):
                    errors.append(f"{where}: source_url must start with https://")
                for col in ("submitted", "decided"):
                    if row[col] and not DATE.fullmatch(row[col]):
                        errors.append(f"{where}: '{col}' must be YYYY-MM-DD or blank, got {row[col]!r}")
                if row["entry"] and not (journals / f"{row['entry']}.md").is_file():
                    errors.append(f"{where}: entry '{row['entry']}' is not a journal file under references/journals/")
                same = SAME.match(row["notes"])
                row["_same_as"] = same.group(1).strip() if same else ""
                if same and not same.group(2).strip():
                    errors.append(f"{where}: 'same submission as {row['_same_as']}' needs the evidence "
                                  "from the source after the colon")
                unused = NOT_USED.match(row["notes"])
                row["_not_used"] = bool(unused)
                if unused and not unused.group(1).strip():
                    errors.append(f"{where}: 'not used:' needs the reason after the colon")
                row["_where"] = where
                rows.append(row)
    return rows, errors


def entry_reports(journals: Path) -> dict[str, list[dict[str, str]]]:
    """entry path (no .md) -> its well-formed First-hand reports items."""
    out = {}
    for path in journals.rglob("*.md"):
        if path.name == "TEMPLATE.md":
            continue
        items = fit_score.first_hand_items(path.read_text(encoding="utf-8"))
        if items:
            out[path.relative_to(journals).with_suffix("").as_posix()] = items
    return out


def _journal(row: dict[str, str]) -> str:
    return row["entry"] or row["journal_name"].casefold()


def check_same_submission(rows: list[dict[str, str]]) -> list[str]:
    """Validate `same submission as <paper>:` markers against the other rows."""
    errors = []
    for r in rows:
        if not r["_same_as"]:
            continue
        targets = [
            t for t in rows
            if t is not r
            and fit_score.reporter_key(t["reporter"]) == fit_score.reporter_key(r["reporter"])
            and _journal(t) == _journal(r)
            and t["paper"].casefold() == r["_same_as"].casefold()
        ]
        if len(targets) != 1:
            errors.append(f"{r['_where']}: 'same submission as {r['_same_as']}' must match exactly one row "
                          f"of the same reporter and journal, found {len(targets)}")
            continue
        t = targets[0]
        if t["_same_as"]:
            errors.append(f"{r['_where']}: points to {t['_where']}, which is itself marked; "
                          "point to the counted row")
        if r["submission_id"] and t["submission_id"] and r["submission_id"] != t["submission_id"]:
            errors.append(f"{r['_where']}: different submission IDs ({r['submission_id']} vs "
                          f"{t['submission_id']}) are two submissions; remove the marker")
    return errors


def check(inbox: Path = INBOX, journals: Path = JOURNALS, strict: bool = False) -> tuple[list[str], list[str]]:
    """(errors, pending) — pending is folded into errors when strict."""
    rows, errors = read_ledgers(inbox, journals)
    errors += check_same_submission(rows)
    ledger_count = Counter(
        (fit_score.reporter_key(r["reporter"]), r["entry"])
        for r in rows if r["entry"] and r["reporter"] and not r["_same_as"] and not r["_not_used"]
        and not fit_score.OPEN_OUTCOME.search(r["outcome"])
    )
    by_log = {fit_score.reporter_of({"reporter": fit_score.UNNAMED_REPORTER, "via": r["source_url"]}):
              fit_score.reporter_key(r["reporter"]) for r in rows if r["reporter"]}
    reporters = {fit_score.reporter_key(r["reporter"]) for r in rows if r["reporter"]}
    reports = entry_reports(journals)
    for items in reports.values():
        for item in items:
            item["reporter"] = by_log.get(item.get("reporter", ""), item.get("reporter", ""))

    pending: list[str] = []
    for entry, items in sorted(reports.items()):
        by_reporter = Counter(i.get("reporter", "") for i in items)
        for reporter in sorted(reporters & set(by_reporter)):
            if by_reporter[reporter] > 1:
                errors.append(f"{entry}: {by_reporter[reporter]} report lines from '{reporter}'; one reporter is one line")
                continue
            item = next(i for i in items if i.get("reporter") == reporter)
            raw = item.get("submissions", "1")
            try:
                stated = int(raw)
            except ValueError:
                errors.append(f"{entry}: '{reporter}' submissions is not a number: {raw!r}")
                continue
            listed = ledger_count.get((reporter, entry), 0)
            if listed == 0:
                errors.append(f"{entry}: report line from '{reporter}' but the ledger has no row for this entry")
            elif stated != listed:
                errors.append(f"{entry}: '{reporter}' submissions: {stated}, ledger lists {listed}")

    for (reporter, entry), n in sorted(ledger_count.items()):
        if not any(i.get("reporter") == reporter for i in reports.get(entry, [])):
            pending.append(f"{entry}: ledger lists {n} submission(s) by '{reporter}', entry has no report line yet")

    if strict:
        errors += [f"pending: {p}" for p in pending]
    return errors, pending


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--strict", action="store_true", help="treat pending ledger rows as errors")
    args = ap.parse_args()
    errors, pending = check(strict=args.strict)
    for p in pending:
        print(f"pending: {p}")
    for e in errors:
        print(f"ERROR: {e}")
    print(f"check_inbox: {len(errors)} error(s), {len(pending)} pending")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
