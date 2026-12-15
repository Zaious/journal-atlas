#!/usr/bin/env python3
"""
update_metrics.py — Refresh quantitative metrics from OpenAlex.

For each existing journal entry, fetch the latest h-index, 2yr citedness,
i10-index, and works count from OpenAlex, then emit a unified diff showing
what would change. Does NOT modify files by default — proposes changes for
human review.

Usage:
    # Dry-run: show diffs for all entries (default)
    python scripts/update_metrics.py

    # Dry-run a specific field
    python scripts/update_metrics.py --field psychology

    # Apply changes (writes files after confirmation)
    python scripts/update_metrics.py --apply

    # JSON output
    python scripts/update_metrics.py --json

Design notes:
    - Only touches the Metrics section (rows for h-index / 2-yr citedness /
      i10-index / Total Works). Never touches Soft Metadata, Strategic Notes,
      Policies, Format, or Identity — those are not OpenAlex-derived.
    - Skips entries without a recognizable ISSN or OpenAlex ID.
    - Bumps the "Last verified" date and adds a Changelog row when --apply.

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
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
    if email := os.environ.get("OPENALEX_EMAIL"):
        config.email = email


METRIC_PATTERNS: dict[str, re.Pattern] = {
    "h_index": re.compile(
        r"(\|\s*\*\*h-index\*\*\s*\|\s*)([^|]*?)(\s*\|\s*)([^|]*?)(\s*\|)"
    ),
    "two_yr_citedness": re.compile(
        r"(\|\s*\*\*2-yr Mean Citedness \(OpenAlex IF proxy\)\*\*\s*\|\s*)([^|]*?)(\s*\|\s*)([^|]*?)(\s*\|)"
    ),
    "i10_index": re.compile(
        r"(\|\s*\*\*i10-index\*\*\s*\|\s*)([^|]*?)(\s*\|\s*)([^|]*?)(\s*\|)"
    ),
    "works_count": re.compile(
        r"(\|\s*\*\*Total Works\*\*\s*\|\s*)([^|]*?)(\s*\|\s*)([^|]*?)(\s*\|)"
    ),
}

LAST_VERIFIED_PATTERN = re.compile(
    r"(\*\*Last verified\*\*:?\s*)(\d{4}-\d{2}-\d{2})"
)

DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}")
# The July spine pass wrote this after the date. It names where the OLD value
# came from; a value fetched from the API now is no longer "via spine".
SPINE_TAG = re.compile(r"\(\s*OpenAlex\s*,\s*via spine\s*\)", re.IGNORECASE)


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
    rest = SPINE_TAG.sub("(OpenAlex)", rest)
    return f"{today} {rest}".strip()


# The number a value cell starts with. Whatever follows it is a note about the
# number ("(OpenAlex)", "(OpenAlex proxy, not JCR; ...)") and is kept.
LEADING_NUMBER = re.compile(r"^\s*([0-9][0-9,]*(?:\.[0-9]+)?)")

# A refreshed value more than this much below the old one is held back, not
# written: an h-index or a total-works count does not fall by a tenth in a
# month, so a drop that size usually means OpenAlex matched a different source
# record. The first refresh run after this was added (2026-12-15) would have
# lowered 20 h-indexes, 20 i10-indexes and 21 total-works counts by more than
# 10%. Held values are listed for a person to check, and the old value stays.
MAX_UNREVIEWED_DROP = 0.10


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
    rest = SPINE_TAG.sub("(OpenAlex)", old_cell[m.end():].strip())
    return f"{new_value} {rest}".strip()


@dataclass
class MetricDiff:
    field: str
    old_value: str
    new_value: str

    def changed(self) -> bool:
        """The number differs. A note next to it is not a change, and an empty
        value from the API never erases a number that is there."""
        new = number_in(self.new_value)
        if new is None:
            return False
        return number_in(self.old_value) != new

    def held(self) -> bool:
        """A drop too large to write without a person looking (see MAX_UNREVIEWED_DROP)."""
        old, new = number_in(self.old_value), number_in(self.new_value)
        return self.changed() and bool(old) and new is not None and (old - new) / old > MAX_UNREVIEWED_DROP

    def to_write(self) -> bool:
        return self.changed() and not self.held()


@dataclass
class FileDiff:
    path: Path
    issn: Optional[str]
    diffs: list[MetricDiff]
    error: Optional[str] = None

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
        results = Sources().filter(issn=issn).get()
        if not results:
            raise ValueError(f"No source found for ISSN {issn}")
        source = results[0]
    else:
        raise ValueError("No ISSN or OpenAlex ID found in file")

    stats = source.get("summary_stats") or {}
    return {
        "h_index": stats.get("h_index"),
        "two_yr_citedness": stats.get("2yr_mean_citedness"),
        "i10_index": stats.get("i10_index"),
        "works_count": source.get("works_count"),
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

    try:
        new_metrics = fetch_current_metrics(issn, openalex_id)
    except Exception as exc:
        return FileDiff(
            path=path, issn=issn, diffs=[], error=f"OpenAlex fetch failed: {exc}"
        )

    diffs: list[MetricDiff] = []
    for field, pattern in METRIC_PATTERNS.items():
        match = pattern.search(content)
        if not match:
            continue
        old_value = match.group(2).strip()
        new_value = format_value(field, new_metrics.get(field))
        diffs.append(MetricDiff(field=field, old_value=old_value, new_value=new_value))

    return FileDiff(path=path, issn=issn, diffs=diffs)


def apply_file_diff(file_diff: FileDiff, today: str) -> None:
    """Rewrite the file with new metric values, bump Last verified, add Changelog row."""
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

    # Bump Last verified date
    content = LAST_VERIFIED_PATTERN.sub(
        lambda m: f"{m.group(1)}{today_iso}", content
    )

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
        if not fd.has_changes() and not fd.held():
            lines.append(f"\n  OK    {rel} (no changes)")
            continue
        lines.append(f"\n  DIFF  {rel}")
        for d in fd.diffs:
            if d.changed():
                mark = "HELD (drop > 10%, not written)" if d.held() else ""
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
        default=Path("references/journals"),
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
        return 0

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
    if args.held_report:
        rows = [
            f"| `{fd.path.as_posix()}` | {d.field} | {d.old_value} | {d.new_value} |"
            for fd, d in held
        ]
        args.held_report.write_text(
            (
                f"**{len(held)} value(s) held back** (dropped more than "
                f"{int(MAX_UNREVIEWED_DROP * 100)}%; the old value is kept until someone checks):\n\n"
                "| Entry | Field | Kept | OpenAlex now |\n|---|---|---|---|\n" + "\n".join(rows) + "\n"
            )
            if held
            else "No value dropped by more than 10%.\n",
            encoding="utf-8",
        )

    if not args.json:
        print()
        print("=" * 60)
        print(
            f"Summary: {len(files)} files | "
            f"{changed_count} with changes | "
            f"{len(held)} values held (drop > {int(MAX_UNREVIEWED_DROP * 100)}%) | "
            f"{error_count} errors/skips"
        )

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
