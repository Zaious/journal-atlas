#!/usr/bin/env python3
"""
update_metrics.py — Refresh quantitative metrics from OpenAlex.

For each existing journal entry, fetch the latest h-index, 2yr citedness,
i10-index, and works count from OpenAlex, then emit a unified diff showing
what would change. Does NOT modify files by default — proposes changes for
human review.

Usage (from any folder):
    # Dry-run: show diffs for all entries (default)
    python update_metrics.py

    # Dry-run a specific field
    python update_metrics.py --field psychology

    # Apply changes (writes files after confirmation)
    python update_metrics.py --apply

    # JSON output
    python update_metrics.py --json

Design notes:
    - Only touches the Metrics section (rows for h-index / 2-yr citedness /
      i10-index / Total Works). Never touches Soft Metadata, Strategic Notes,
      Policies, Format, or Identity — those are not OpenAlex-derived.
    - Skips entries without a recognizable ISSN or OpenAlex ID.
    - With --apply it adds a Changelog row and writes the date to its own header
      line, "Metrics refreshed". It never changes "Last verified": that date
      says when the venue's own pages were last read, and this script reads
      only OpenAlex. (Until 2026-12-22 it did change it, so the warning about
      old policies could not fire.)

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Optional

try:
    from pyalex import Sources, config
except ImportError:
    # Only fetching needs pyalex. The pure helpers below stay importable so the
    # tests can run without it; main() reports the missing dependency.
    Sources = config = None
else:
    # Optional: a free key gives a larger daily allowance
    # (https://openalex.org/settings/api). No email address is ever sent.
    if api_key := os.environ.get("OPENALEX_API_KEY"):
        config.api_key = api_key


FETCH_FAILED = "OpenAlex fetch failed"
# The share of entries that may stay unread when a refresh is written. On
# 1 January 2027 OpenAlex turned down half of the requests of the monthly run.
MAX_UNREAD = 0.05

METRIC_PATTERNS: dict[str, re.Pattern] = {
    "h_index": re.compile(
        r"(\|\s*\*\*h-index\*\*\s*\|\s*)([^|]*?)(\s*\|\s*)([^|]*?)(\s*\|)"
    ),
    "two_yr_citedness": re.compile(
        r"(\|\s*\*\*2-(?:yr|Year) Mean Citedness(?: \(OpenAlex IF proxy\))?\*\*\s*\|\s*)([^|]*?)(\s*\|\s*)([^|]*?)(\s*\|)"
    ),
    "i10_index": re.compile(
        r"(\|\s*\*\*i10-index\*\*\s*\|\s*)([^|]*?)(\s*\|\s*)([^|]*?)(\s*\|)"
    ),
    "works_count": re.compile(
        r"(\|\s*\*\*Total Works\*\*\s*\|\s*)([^|]*?)(\s*\|\s*)([^|]*?)(\s*\|)"
    ),
}

# A row that is one of the four metrics, however its label is spelled. A label
# that METRIC_PATTERNS does not read is reported: 274 entries once kept an old
# citedness figure because theirs said "2-Year" instead of "2-yr".
METRIC_LABELS: dict[str, re.Pattern] = {
    "h_index": re.compile(r"^\|\s*\*\*([^*|]*\bh-?index[^*|]*)\*\*", re.I | re.M),
    "two_yr_citedness": re.compile(r"^\|\s*\*\*([^*|]*citedness[^*|]*)\*\*", re.I | re.M),
    "i10_index": re.compile(r"^\|\s*\*\*([^*|]*\bi10[^*|]*)\*\*", re.I | re.M),
    "works_count": re.compile(r"^\|\s*\*\*([^*|]*\bworks\b[^*|]*)\*\*", re.I | re.M),
}

LAST_VERIFIED_LINE = re.compile(r"^(>\s*)\*\*Last verified\*\*:?.*$", re.M)
METRICS_REFRESHED_LINE = re.compile(r"^(>\s*)\*\*Metrics refreshed\*\*:?.*$", re.M)


def unread_rows(content: str) -> list[str]:
    """Labels of metric rows that are there but that this script cannot read."""
    return [
        m.group(1) for field, pattern in METRIC_LABELS.items()
        if not METRIC_PATTERNS[field].search(content)
        and (m := pattern.search(content))
    ]


def set_metrics_refreshed(content: str, today: str) -> str:
    """Write the refresh date: in its own header line, right after "Last
    verified", which is left as it is."""
    new = rf"\g<1>**Metrics refreshed**: {today}"
    if METRICS_REFRESHED_LINE.search(content):
        return METRICS_REFRESHED_LINE.sub(new, content, count=1)
    return LAST_VERIFIED_LINE.sub(lambda m: f"{m.group(0)}\n{m.group(1)}**Metrics refreshed**: {today}",
                                  content, count=1)

# The line above the table that says when its figures were read. A date with a
# remark in brackets after it belongs to that remark and stays.
SOURCE_RETRIEVED_LINE = re.compile(
    r"^(> Source: OpenAlex(?: 2-year mean citedness(?: as IF proxy\. For authoritative IF, consult JCR)?\. R| API\. R| \(CC0\), r)etrieved )"
    r"\d{4}-\d{2}-\d{2}(?! \()", re.M)


def set_source_retrieved(content: str, today: str) -> str:
    """Date that line too, in the metrics section: another section's source was not read again."""
    start = re.search(r"^## .*Metrics.*$", content, re.M)
    if not start:
        return content
    after = re.search(r"^## ", content[start.end():], re.M)
    end = start.end() + after.start() if after else len(content)
    return content[:start.end()] + SOURCE_RETRIEVED_LINE.sub(rf"\g<1>{today}", content[start.end():end], count=1) + content[end:]


DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}")
# The July spine pass wrote this after the date. It names where the OLD value
# came from; a value fetched from the API now is no longer "via spine".
SPINE_TAG = re.compile(r"\(\s*OpenAlex\s*,\s*via spine\s*\)", re.IGNORECASE)


# Ways the July spine pass named its provenance inside a note. Once the value
# comes from the API they are no longer true, so they are rewritten to plain
# OpenAlex. A note that compares with the snapshot ("the local spine snapshot
# of 2026-07-13 shows 1.00 for the same source") is history and is kept.
SPINE_PROVENANCE = [
    (re.compile(r"\s+snapshot(?:\s+\d{4}-\d{2}-\d{2})?\s+via spine", re.I), ""),
    (re.compile(r",\s*spine snapshot", re.I), ""),
    (re.compile(r"\s*[,;]\s*via spine", re.I), ""),
    (re.compile(r"\s+via spine", re.I), ""),
]


def drop_spine_provenance(note: str) -> str:
    note = SPINE_TAG.sub("(OpenAlex)", note)
    for pattern, repl in SPINE_PROVENANCE:
        note = pattern.sub(repl, note)
    return note


# An entry that records that OpenAlex has no reliable record for it (two
# unrelated source rows, an ISSN row with no works) is not refreshed: the
# record the API returns is the one a person already judged wrong.
NO_RELIABLE_RECORD = re.compile(r"no reliable (?:OpenAlex )?record", re.I)


def refresh_date_cell(old_cell: str, today: str) -> str:
    """New content for the date/source cell of a metric row.

    Only the date is ours to change. Whatever follows it is provenance or a
    caveat about what the number means, e.g. "(OpenAlex - whole megajournal,
    not just the PSP section)", and it stays: the first monthly run dropped
    161 provenance notes and that caveat because the cell was rewritten whole.
    The one note that is replaced is the spine tag, which stops being true once
    the value comes from the API.
    """
    rest = DATE_PREFIX.sub("", old_cell.strip(), count=1).strip()
    rest = drop_spine_provenance(rest)
    return f"{today} {rest}".strip()


# The number a value cell starts with. Whatever follows it is a note about the
# number ("(OpenAlex)", "(OpenAlex proxy, not JCR; ...)") and is kept.
LEADING_NUMBER = re.compile(r"^\s*([0-9][0-9,]*(?:\.[0-9]+)?)")

# A refreshed value more than this much below the old one could mean OpenAlex
# matched a different source record. Every source read is therefore checked
# against the entry's own ISSNs (see compute_file_diff): a source that shares
# none is not used at all, and a large drop on a source that shares one is
# written, since it is the same journal and the figure is what OpenAlex now
# says. Only where the entry has no ISSN to check against is a large drop held
# for a person. Checked by hand on 2026-12-16: all 76 drops held that day were
# on the right source (the old values were up to seven months old, from before
# OpenAlex revised its counts), which is what this check now does by itself.
MAX_UNREVIEWED_DROP = 0.10


def is_other_source(value_cell: str, date_cell: str) -> bool:
    """A number with a note, where neither the note nor the date cell names
    OpenAlex: e.g. "108 items (98 articles) ... counted from the archive page".
    A bare number, or one whose note or date cell names OpenAlex (or the
    OpenAlex spine), is an OpenAlex figure."""
    m = LEADING_NUMBER.match(value_cell or "")
    if not m or not value_cell[m.end():].strip():
        return False
    return not re.search(r"openalex|spine", f"{value_cell} {date_cell}", re.I)


def number_in(cell: str) -> Optional[float]:
    m = LEADING_NUMBER.match(cell or "")
    return float(m.group(1).replace(",", "")) if m else None


def refresh_value_cell(old_cell: str, new_value: str) -> str:
    """New content for the value cell of a metric row: the number replaced, the
    note after it kept.

    The first fix (2026-11-22) kept notes in the date cell; the 2026-12-15 run
    showed the same loss in the value cell: "250 (OpenAlex)" became "229" and
    "1.86 (OpenAlex proxy, not JCR; ...)" lost the caveat that it is not a
    journal impact factor. A cell with no leading number ("Not available") is
    replaced whole, since there is no note to keep apart from it.
    """
    m = LEADING_NUMBER.match(old_cell or "")
    if not m:
        return new_value
    rest = drop_spine_provenance(old_cell[m.end():].strip())
    return f"{new_value} {rest}".strip()


@dataclass
class MetricDiff:
    field: str
    old_value: str
    new_value: str
    # Set when the number there now is not an OpenAlex figure (a count made by
    # hand from an archive page, say): it is not ours to overwrite, and keeping
    # its note under a new number would make the note false.
    other_source: bool = False
    # The OpenAlex source read shares an ISSN with the entry.
    source_verified: bool = False

    def changed(self) -> bool:
        """The number differs. A note next to it is not a change, and an empty
        value from the API never erases a number that is there."""
        new = number_in(self.new_value)
        if new is None:
            return False
        return number_in(self.old_value) != new

    def held(self) -> bool:
        """Not written without a person looking: the number there is from
        another source, or the drop is too large (see MAX_UNREVIEWED_DROP)."""
        return self.changed() and bool(self.held_reason())

    def held_reason(self) -> str:
        if self.other_source:
            return "not an OpenAlex figure"
        if self.large_drop() and not self.source_verified:
            return f"drop > {int(MAX_UNREVIEWED_DROP * 100)}%, source not checkable by ISSN"
        return ""

    def large_drop(self) -> bool:
        old, new = number_in(self.old_value), number_in(self.new_value)
        return bool(old) and new is not None and (old - new) / old > MAX_UNREVIEWED_DROP

    def to_write(self) -> bool:
        return self.changed() and not self.held()


@dataclass
class FileDiff:
    path: Path
    issn: Optional[str]
    diffs: list[MetricDiff]
    error: Optional[str] = None
    unread: list[str] = field(default_factory=list)  # labels of rows it cannot read

    def has_changes(self) -> bool:
        return any(d.to_write() for d in self.diffs)

    def held(self) -> list["MetricDiff"]:
        return [d for d in self.diffs if d.held()]


# ---------- Extraction helpers ----------


def extract_issn(content: str) -> Optional[str]:
    """Find the first ISSN in the Identity table (Print preferred, Online fallback)."""
    for label in ("ISSN \\(Print\\)", "ISSN \\(Online\\)"):
        pattern = re.compile(
            rf"\|\s*\*\*{label}\*\*\s*\|\s*([0-9]{{4}}-[0-9Xx]{{4}})",
        )
        match = pattern.search(content)
        if match:
            return match.group(1)
    return None


def entry_issns(content: str) -> set[str]:
    """Every ISSN written on an ISSN row of the entry (print, online, linking)."""
    found: set[str] = set()
    for line in content.splitlines():
        if re.match(r"\s*\|\s*\*\*ISSN", line):
            found |= {i.upper() for i in re.findall(r"\b\d{4}-\d{3}[\dXx]\b", line)}
    return found


def extract_openalex_id(content: str) -> Optional[str]:
    """Find the OpenAlex source ID if one is listed.

    Only a real ID counts (S followed by digits, bare or as an openalex.org
    URL). 42 entries say in words why there is none ("not recorded ...",
    "Blank: ..."); taking the first word of that as an ID sent "not" and
    "Blank." to the API, which returned 404 and skipped the entry, although its
    ISSN would have found it. Without a real ID the ISSN is used.
    """
    match = re.search(
        r"\*\*OpenAlex ID\*\*\s*\|\s*((?:https?://openalex\.org/)?S\d+)\b", content
    )
    if match:
        return match.group(1)
    return None


def fetch_current_metrics(
    issn: Optional[str], openalex_id: Optional[str]
) -> dict[str, Optional[float | int]]:
    """Return latest metrics from OpenAlex."""
    if openalex_id:
        source = Sources()[openalex_id]
    elif issn:
        # One record by its id costs nothing; a filter uses up the daily allowance.
        source = Sources()[f"issn:{issn}"]
    else:
        raise ValueError("No ISSN or OpenAlex ID found in file")

    stats = source.get("summary_stats") or {}
    return {
        "h_index": stats.get("h_index"),
        "two_yr_citedness": stats.get("2yr_mean_citedness"),
        "i10_index": stats.get("i10_index"),
        "works_count": source.get("works_count"),
        "_id": source.get("id"),
        "_issns": [i.upper() for i in (source.get("issn") or [])] + (
            [source["issn_l"].upper()] if source.get("issn_l") else []
        ),
    }


def format_value(field: str, value: Optional[float | int]) -> str:
    if value is None:
        return ""
    if field == "two_yr_citedness" and isinstance(value, (int, float)):
        return f"{value:.2f}"
    return str(value)


# ---------- Diff computation ----------


def compute_file_diff(path: Path) -> FileDiff:
    content = path.read_text(encoding="utf-8")
    issn = extract_issn(content)
    openalex_id = extract_openalex_id(content)

    if not issn and not openalex_id:
        return FileDiff(
            path=path,
            issn=None,
            diffs=[],
            error="No ISSN or OpenAlex ID found in Identity section",
        )

    if NO_RELIABLE_RECORD.search(content):
        return FileDiff(
            path=path,
            issn=issn,
            diffs=[],
            error="Entry records that OpenAlex has no reliable record for it; not refreshed",
        )

    try:
        new_metrics = fetch_current_metrics(issn, openalex_id)
    except Exception as exc:
        return FileDiff(
            path=path, issn=issn, diffs=[], error=f"{FETCH_FAILED}: {exc}"
        )

    own = entry_issns(content)
    shared = own & set(new_metrics.get("_issns") or [])
    if own and not shared:
        return FileDiff(
            path=path,
            issn=issn,
            diffs=[],
            error=(
                f"OpenAlex source {new_metrics.get('_id')} shares no ISSN with the entry "
                f"({', '.join(sorted(own))}); not refreshed"
            ),
        )

    diffs: list[MetricDiff] = []
    for field, pattern in METRIC_PATTERNS.items():
        match = pattern.search(content)
        if not match:
            continue
        old_value = match.group(2).strip()
        new_value = format_value(field, new_metrics.get(field))
        diffs.append(MetricDiff(
            field=field,
            old_value=old_value,
            new_value=new_value,
            other_source=is_other_source(old_value, match.group(4)),
            source_verified=bool(shared),
        ))

    return FileDiff(path=path, issn=issn, diffs=diffs, unread=unread_rows(content))


def apply_file_diff(file_diff: FileDiff, today: str) -> None:
    """Rewrite the file with new metric values, date the refresh, add a Changelog row."""
    if not file_diff.has_changes():
        return

    content = file_diff.path.read_text(encoding="utf-8")
    today_iso = today

    # Update each metric row
    for diff in file_diff.diffs:
        if not diff.to_write():
            continue
        pattern = METRIC_PATTERNS[diff.field]

        def replacement(m: re.Match, diff: MetricDiff = diff) -> str:
            value_cell = refresh_value_cell(m.group(2), diff.new_value)
            date_cell = refresh_date_cell(m.group(4), today_iso)
            return f"{m.group(1)}{value_cell}{m.group(3)}{date_cell}{m.group(5)}"

        content = pattern.sub(replacement, content, count=1)

    content = set_source_retrieved(set_metrics_refreshed(content, today_iso), today_iso)

    # Add Changelog row (insert before the closing of the Changelog table)
    changed_fields = ", ".join(d.field for d in file_diff.diffs if d.to_write())
    changelog_row = (
        f"| {today_iso} | Refreshed metrics from OpenAlex ({changed_fields}) | @bot |"
    )
    content = _append_changelog_row(content, changelog_row)

    file_diff.path.write_text(content, encoding="utf-8")


def _append_changelog_row(content: str, new_row: str) -> str:
    """Append a row to the Changelog table at the end of the file."""
    # Find the Changelog section
    match = re.search(
        r"(## +Changelog\s*\n\|[^|\n]+\|[^|\n]+\|[^|\n]+\|\s*\n\|[-\s|]+\|\s*\n)(.*?)(\Z)",
        content,
        re.DOTALL,
    )
    if not match:
        return content  # No changelog table found — skip
    header = match.group(1)
    existing_rows = match.group(2).rstrip()
    if new_row in existing_rows:
        return content  # Already present
    return content[: match.start()] + header + existing_rows + "\n" + new_row + "\n"


# ---------- Output rendering ----------


def render_human(diffs: list[FileDiff]) -> str:
    lines: list[str] = []
    for fd in diffs:
        rel = fd.path
        if fd.error:
            lines.append(f"\n  SKIP  {rel}")
            lines.append(f"        {fd.error}")
            continue
        if fd.unread:
            lines.append(f"\n  WARN  {rel}\n        metric row(s) not read, label unknown: {', '.join(fd.unread)}")
        if not fd.has_changes() and not fd.held():
            lines.append(f"\n  OK    {rel} (no changes)")
            continue
        lines.append(f"\n  DIFF  {rel}")
        for d in fd.diffs:
            if d.changed():
                mark = f"HELD ({d.held_reason()}, not written)" if d.held() else ""
                lines.append(
                    f"        {d.field:20s} {d.old_value!r:>15s}  ->  {d.new_value!r}  {mark}".rstrip()
                )
    return "\n".join(lines)


def render_json(diffs: list[FileDiff]) -> str:
    return json.dumps(
        [
            {
                "path": str(fd.path),
                "issn": fd.issn,
                "error": fd.error,
                "unread_rows": fd.unread,
                "diffs": [
                    {
                        "field": d.field,
                        "old": d.old_value,
                        "new": d.new_value,
                        "changed": d.changed(),
                        "held": d.held(),
                    }
                    for d in fd.diffs
                ],
            }
            for fd in diffs
        ],
        indent=2,
    )


# ---------- File discovery ----------


def collect_files(journals_root: Path, field: Optional[str]) -> list[Path]:
    if not journals_root.exists():
        return []
    if field:
        target = journals_root / field
        if not target.exists():
            return []
        return sorted(target.glob("*.md"))
    return sorted(
        p for p in journals_root.rglob("*.md")
        if p.name not in {"README.md", ".gitkeep"}
    )


# ---------- CLI ----------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Refresh OpenAlex-derived metrics in journal entries.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--journals-root",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "references" / "journals",
        help="Root directory of journal entries",
    )
    parser.add_argument("--field", type=str, help="Limit to one field directory")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually write changes (default: dry-run only)",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument(
        "--held-report",
        type=Path,
        help="Write a Markdown list of the values held back (large drops) to this file",
    )

    args = parser.parse_args()

    if Sources is None:
        print("ERROR: pyalex not installed. Run: pip install pyalex", file=sys.stderr)
        return 1

    files = collect_files(args.journals_root, args.field)
    if not files:
        msg = f"No journal files found under {args.journals_root}"
        if args.field:
            msg += f"/{args.field}"
        if args.json:
            print(json.dumps({"error": msg, "files": []}))
        else:
            print(msg, file=sys.stderr)
        return 1

    file_diffs: list[FileDiff] = []
    for path in files:
        file_diffs.append(compute_file_diff(path))

    # Always show the diff first
    if args.json:
        print(render_json(file_diffs))
    else:
        print(render_human(file_diffs))

    changed_count = sum(1 for fd in file_diffs if fd.has_changes())
    error_count = sum(1 for fd in file_diffs if fd.error)
    held = [(fd, d) for fd in file_diffs for d in fd.held()]
    big_written = [(fd, d) for fd in file_diffs for d in fd.diffs if d.to_write() and d.large_drop()]
    if args.held_report:
        pct = int(MAX_UNREVIEWED_DROP * 100)
        if held:
            report = (
                f"**{len(held)} value(s) held back** (the old value is kept until someone checks):\n\n"
                "| Entry | Field | Kept | OpenAlex now | Why |\n|---|---|---|---|---|\n"
                + "\n".join(
                    f"| `{fd.path.as_posix()}` | {d.field} | {d.old_value} | {d.new_value} | {d.held_reason()} |"
                    for fd, d in held
                )
                + "\n"
            )
        else:
            report = "No value held back.\n"
        if big_written:
            report += (
                f"\n**{len(big_written)} large drop(s) written** (more than {pct}%, "
                "on a source that shares an ISSN with the entry):\n\n"
                "| Entry | Field | Was | Now |\n|---|---|---|---|\n"
                + "\n".join(
                    f"| `{fd.path.as_posix()}` | {d.field} | {d.old_value} | {d.new_value} |"
                    for fd, d in big_written
                )
                + "\n"
            )
        args.held_report.write_text(report, encoding="utf-8")

    if not args.json:
        print()
        print("=" * 60)
        print(
            f"Summary: {len(files)} files | "
            f"{changed_count} with changes | "
            f"{len(held)} values held | "
            f"{error_count} errors/skips"
        )

    unread = sum(1 for fd in file_diffs if (fd.error or "").startswith(FETCH_FAILED))
    if args.apply and unread > MAX_UNREAD * len(files):
        # Half a refresh mixes years: on 1 January the citedness of every source
        # moves on to the year that has ended.
        print(f"ERROR: OpenAlex did not answer for {unread} of {len(files)} entries, so nothing was written. "
              "Run it again later.", file=sys.stderr)
        return 3

    if args.apply and changed_count:
        today = date.today().isoformat()
        for fd in file_diffs:
            if fd.has_changes():
                apply_file_diff(fd, today)
        if not args.json:
            print(f"\nApplied changes to {changed_count} files.")
            print("Review with `git diff` before committing.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
