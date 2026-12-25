#!/usr/bin/env python3
"""
query_journals.py — Deterministic filter queries over the journal knowledge base.

Unlike fit_score.py (which computes weighted soft-fit scores for paper-vs-journal
matching), this script handles structured boolean queries:

  - "All philosophy journals that accept qualitative work"
  - "Open Access journals with h-index >= 100"
  - "Journals without AI permission gates"
  - "Sage journals with zero-embargo Green OA"

This is the right tool when the user asks deterministic questions that don't
require AI semantic reasoning. It scales to 1000+ entries; fit_score's 6-dim
soft scoring saturates context above ~50 entries.

Usage:
    # All OA-only journals in psychology
    python scripts/query_journals.py --oa-model full_oa --field psychology

    # h-index >= 100 (uses OpenAlex h-index, more reliable than JCR IF for our seed)
    python scripts/query_journals.py --min-h-index 100

    # Q1 or Q2 journals (very few entries state a quartile; the output says how many)
    python scripts/query_journals.py --quartile Q1,Q2

    # Conferences: all of them, or one folder; "hci" alone means the journals
    python scripts/query_journals.py --field conferences
    python scripts/query_journals.py --field conferences/hci

    # No AI permission gate
    python scripts/query_journals.py --no-ai-permission-gate

    # Sage journals (publisher substring match)
    python scripts/query_journals.py --publisher Sage

    # Combine filters: psychology hybrid journals with no AI gate
    python scripts/query_journals.py --field psychology --oa-model hybrid --no-ai-permission-gate

    # Venues that accept manuscripts in Chinese; venues that take only English
    python scripts/query_journals.py --submission-language Chinese
    python scripts/query_journals.py --language-class english-only

    # JSON output for tooling
    python scripts/query_journals.py --field psychology --min-h-index 50 --format json

Pending fields:
    Many entries have fields marked *(pending)*. Pending fields are treated as
    UNKNOWN and excluded from matches — a "Q1 query" only returns journals
    that explicitly state Q1. This is the honest behavior; we never assume.
    For every filter in use the output says how many entries have no value for
    it, so that few matches are not mistaken for few such journals.

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, NamedTuple, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402 - the one reader of every entry field

# Ensure UTF-8 stdout on Windows (default cp950 chokes on em-dashes, arrows, etc.)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass


PENDING_MARKERS = {"*(pending)*", "(pending)", "*(not disclosed by publisher)*"}


@dataclass
class JournalRecord:
    """Structured record parsed from a journal .md file."""

    path: Path
    name: str
    field: str  # folder below the root: "hci", "conferences/hci"
    publisher: Optional[str] = None
    issn_print: Optional[str] = None
    impact_factor: Optional[float] = None
    h_index: Optional[int] = None
    two_yr_citedness: Optional[float] = None
    quartile: Optional[str] = None
    oa_model: Optional[str] = None  # subscription / hybrid / full_oa / unknown
    apc_usd: Optional[int] = None  # price of open access; 0 = none is charged
    apc_other: Optional[str] = None  # the same in another currency, not converted
    charges: tuple[Any, ...] = ()  # fit_score.Charge: submission fees, page charges and the like
    submission_fee_status: Optional[str] = None  # "charged" / "none" / None: not recorded
    has_subscription_path: bool = False
    has_ai_permission_gate: Optional[bool] = None  # None = unknown
    ai_text_rule: Optional[str] = None  # "banned" / "editing_only" / "limited" / None
    word_limit: Optional[int] = None
    character_limit: Optional[int] = None  # in Chinese characters (字), never words
    review_time_months: Optional[float] = None
    has_zero_embargo: Optional[bool] = None
    methodology_scores: dict[str, int] = field(default_factory=dict)
    last_verified: Optional[str] = None
    submission_languages: Optional[list[str]] = None  # None = not verified
    publication_status: Optional[str] = None  # "ceased" / "closed" / "paused" / "dormant" / None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def language_class(self) -> str:
        return fit_score.language_class(self.submission_languages)

    @property
    def other_fees(self) -> Optional[str]:
        """What an ordinary paper owes beside the open access fee, in one cell."""
        return "; ".join(c.describe() for c in self.charges
                         if c.applies != fit_score.CHARGE_CONDITIONAL) or None

    @property
    def fees_usd(self) -> Optional[int]:
        """The open access fee and what every author pays beside it, in US
        dollars at the lowest rate; None when a part of it is not known."""
        fixed = [c for c in self.charges if c.applies in (fit_score.CHARGE_ALWAYS, fit_score.CHARGE_UNREAD)]
        if any(c.kind == "publication fee" for c in fixed) and self.oa_model == fit_score.OA_UNKNOWN:
            base: Optional[int] = 0  # the publication fee is the whole price
        else:
            base = self.apc_usd
        if base is None or any(c.currency != "USD" or c.per_page for c in fixed):
            return None
        return base + sum(c.low for c in fixed)

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "field": self.field,
            "path": str(self.path),
            "publisher": self.publisher,
            "impact_factor": self.impact_factor,
            "h_index": self.h_index,
            "two_yr_citedness": self.two_yr_citedness,
            "quartile": self.quartile,
            "oa_model": self.oa_model,
            "apc_usd": self.apc_usd,
            "apc_other": self.apc_other,
            "charges": [c.as_dict() for c in self.charges],
            "submission_fee_status": self.submission_fee_status,
            "has_subscription_path": self.has_subscription_path,
            "has_ai_permission_gate": self.has_ai_permission_gate,
            "ai_text_rule": self.ai_text_rule,
            "word_limit": self.word_limit,
            "character_limit": self.character_limit,
            "review_time_months": self.review_time_months,
            "has_zero_embargo": self.has_zero_embargo,
            "last_verified": self.last_verified,
            "language_class": self.language_class,
            "submission_languages": self.submission_languages,
            "publication_status": self.publication_status,
        }


# ---------- Parsing ----------


def parse_journal_file(path: Path, journals_root: Optional[Path] = None) -> JournalRecord:
    """Read an entry with fit_score.py's readers, so that this tool and the
    scorer cannot disagree about a venue."""
    content = path.read_text(encoding="utf-8")
    field_name = fit_score.field_of(path, journals_root or fit_score.JOURNALS_ROOT)

    rec = JournalRecord(
        path=path,
        name=_extract_h1(content) or path.stem,
        field=field_name,
    )

    # Identity
    rec.publisher = _extract_table_value(content, "Publisher")
    rec.submission_languages = fit_score.submission_languages(content)
    rec.publication_status = fit_score.publication_status(content)[0]
    rec.issn_print = _extract_table_value(content, r"ISSN \(Print\)")

    # Metrics
    for name, value in fit_score.read_metrics(content).items():
        setattr(rec, name, value)

    # Format
    rec.character_limit = fit_score.extract_character_limit(content)
    rec.word_limit = fit_score._extract_word_limit(content)

    # Open Access / APC
    access = fit_score.read_open_access(content)
    rec.has_subscription_path = access.subscription_path
    rec.oa_model = access.model
    rec.apc_usd = access.apc_usd
    rec.apc_other = access.apc_other
    rec.charges, rec.submission_fee_status = fit_score.read_charges(content, access.model)

    # Policies ("conditional" or pending = unknown)
    rec.has_ai_permission_gate = fit_score._detect_ai_permission_gate(content)
    rec.ai_text_rule = fit_score._extract_ai_text_rule(content)
    rec.has_zero_embargo = fit_score.zero_embargo(content)

    # For queries like "where is ethnography >= 3"
    rec.methodology_scores = fit_score.methodology_scores(content)
    rec.review_time_months = fit_score._extract_review_time(content)

    # Last verified
    m = re.search(r"\*\*Last verified\*\*:?\s*(\d{4}-\d{2}-\d{2})", content)
    if m:
        rec.last_verified = m.group(1)

    return rec


def _extract_h1(content: str) -> Optional[str]:
    match = re.search(r"^# +(.+?)\s*$", content, re.MULTILINE)
    return match.group(1).strip() if match else None


def _extract_table_value(content: str, label_pattern: str) -> Optional[str]:
    """Find a table row like `| **<label>** | <value> |` and return <value>."""
    pattern = re.compile(
        rf"\|\s*\*?\*?{label_pattern}\*?\*?\s*\|\s*([^|]+?)\s*\|",
        re.IGNORECASE,
    )
    match = pattern.search(content)
    if not match:
        return None
    value = match.group(1).strip()
    if value in PENDING_MARKERS or not value or value.lower() == "tbd":
        return None
    return value


def _parse_review_time_cell(cell: str) -> Optional[float]:
    """Months read from a "Time to acceptance" cell, by the same reader the
    scorer uses. This used to take the cell's first number, so "Blank. SciRev
    lists no reviews (retrieved 2026-11-23)" filtered as 2026 months
    (2026-12-16: 28 entries); fit_score.py had been fixed on 2026-12-13, this
    copy had not. lint_content.py calls this too."""
    return fit_score.review_time_from_cell(cell)


def _parse_apc(s: Optional[str]) -> Optional[int]:
    """US dollars in an APC cell; lint_content.py calls this."""
    return fit_score.parse_fee(s)[0]


# ---------- Filtering ----------


class Filter(NamedTuple):
    """One filter in use. An entry whose value is None is left out and counted."""
    label: str
    value: Callable[[JournalRecord], Any]
    test: Callable[[Any], bool]


def _impact(rec: JournalRecord) -> Optional[float]:
    """The Impact Factor, or the 2-year citedness when there is none."""
    return rec.impact_factor if rec.impact_factor is not None else rec.two_yr_citedness


def active_filters(args: argparse.Namespace) -> list[Filter]:
    filters: list[Filter] = []

    def add(wanted: Any, label: str, value: Callable, test: Callable) -> None:
        if wanted is not None and wanted is not False:
            filters.append(Filter(label, value, test))

    add(args.publisher, "publisher", lambda r: r.publisher, lambda v: args.publisher.lower() in v.lower())
    known_class = args.language_class if args.language_class != fit_score.LANG_UNVERIFIED else None
    add(known_class, "submission languages",
        lambda r: r.language_class if r.submission_languages else None, lambda v: v == args.language_class)
    add(args.submission_language, "submission languages", lambda r: r.submission_languages,
        lambda v: args.submission_language in {fit_score.base_language(name) for name in v})
    add(args.oa_model if args.oa_model != fit_score.OA_UNKNOWN else None, "open access model",
        lambda r: None if r.oa_model == fit_score.OA_UNKNOWN else r.oa_model, lambda v: v == args.oa_model)
    # Nobody who asks for venues without a permission gate wants one that
    # refuses AI-written text outright.
    add(args.has_ai_permission_gate is not None or None, "AI permission gate",
        lambda r: None if r.has_ai_permission_gate is None else (r.has_ai_permission_gate, r.ai_text_rule),
        lambda v: v[0] == args.has_ai_permission_gate and (v[0] or v[1] != "banned"))
    add(args.min_if, "Impact Factor or 2-year citedness", _impact, lambda v: v >= args.min_if)
    add(args.max_if, "Impact Factor or 2-year citedness", _impact, lambda v: v <= args.max_if)
    add(args.min_h_index, "h-index", lambda r: r.h_index, lambda v: v >= args.min_h_index)
    add(args.max_h_index, "h-index", lambda r: r.h_index, lambda v: v <= args.max_h_index)
    add(args.quartile, "quartile", lambda r: r.quartile,
        lambda v: v in {q.strip().upper() for q in args.quartile.split(",")})
    add(args.min_word_limit, "word limit", lambda r: r.word_limit, lambda v: v >= args.min_word_limit)
    add(args.min_character_limit, "character limit", lambda r: r.character_limit,
        lambda v: v >= args.min_character_limit)
    # What every author pays beside the open access fee counts: a budget does not care.
    add(args.max_apc, "fee in US dollars", lambda r: r.fees_usd, lambda v: v <= args.max_apc)
    add(args.min_apc, "fee in US dollars", lambda r: r.apc_usd, lambda v: v >= args.min_apc)
    add(args.zero_embargo, "embargo on the accepted version", lambda r: r.has_zero_embargo, bool)
    add(args.max_review_months, "time to acceptance", lambda r: r.review_time_months,
        lambda v: v <= args.max_review_months)
    add(args.methodology, f'receptiveness to "{args.methodology}"',
        lambda r: fit_score.methodology_level(r.methodology_scores, args.methodology),
        lambda v: v >= args.min_methodology_score)
    return filters


def in_scope(rec: JournalRecord, args: argparse.Namespace) -> bool:
    """The filters every entry can answer: field, still published, unverified."""
    return ((args.include_ceased or rec.publication_status not in fit_score.NOT_A_TARGET)
            and (not args.field or fit_score.in_field(rec.field, args.field))
            and (args.oa_model != fit_score.OA_UNKNOWN or rec.oa_model == fit_score.OA_UNKNOWN)
            and (args.language_class != fit_score.LANG_UNVERIFIED
                 or rec.language_class == fit_score.LANG_UNVERIFIED))


def _passes(rec: JournalRecord, f: Filter) -> bool:
    value = f.value(rec)
    return value is not None and f.test(value)


def matches(rec: JournalRecord, args: argparse.Namespace) -> bool:
    """Return True if record passes all active filters."""
    return in_scope(rec, args) and all(_passes(rec, f) for f in active_filters(args))


def unknown_messages(records: list[JournalRecord], args: argparse.Namespace) -> list[str]:
    """For each filter in use, how many entries could not be judged by it, and
    how many venues are missing from the answer for no other reason."""
    scope = [r for r in records if in_scope(r, args)]
    filters = active_filters(args)
    lines = []
    for label, value in {f.label: f.value for f in filters}.items():
        missing = [r for r in scope if value(r) is None]
        if missing:
            line = f"{label}: {len(missing)} of {len(scope)} entries have no value and are left out"
            other = sum(bool(r.apc_other) or any(c.currency not in (None, "USD") for c in r.charges if c.due)
                        for r in missing) if label == "fee in US dollars" else 0
            lines.append(line + (f" ({other} of them give a fee in another currency)" if other else ""))
    unknown = sum(not all(_passes(r, f) for f in filters)
                  and all(f.value(r) is None or f.test(f.value(r)) for f in filters) for r in scope)
    if unknown:
        lines.append(f"{unknown} venues are left out only because a value is unknown; they may fit")
    if args.has_ai_permission_gate is False:
        banned = sum(r.has_ai_permission_gate is False and r.ai_text_rule == "banned" for r in scope)
        if banned:
            lines.append(f"AI permission gate: {banned} without a gate refuse AI-written text and are left out")
    return lines


# ---------- Output ----------


DEFAULT_COLUMNS = ["name", "field", "publisher", "h_index", "oa_model", "apc_usd", "word_limit"]
LANGUAGE_COLUMNS = ["language_class", "submission_languages"]


def default_columns(records: list[JournalRecord], args: argparse.Namespace) -> list[str]:
    """The default columns, plus the language ones when a listed venue takes
    other languages than English (or the query is about language), so such a
    venue is never listed without saying so."""
    columns = list(DEFAULT_COLUMNS)
    if any(r.character_limit for r in records):
        columns.append("character_limit")
    if any(r.other_fees for r in records):
        columns.insert(columns.index("apc_usd") + 1, "other_fees")
    labelled = {fit_score.LANG_ENGLISH_AND_OTHER, fit_score.LANG_NON_ENGLISH}
    if args.language_class or args.submission_language or any(
            r.language_class in labelled for r in records):
        return columns + LANGUAGE_COLUMNS
    return columns


def _width(text: str) -> int:
    """Terminal columns: a CJK character takes two."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def _pad(text: str, width: int) -> str:
    return text + " " * (width - _width(text))


MAX_CELL = 34


def _cut(text: str) -> str:
    """One long publisher note used to widen every row of the table."""
    return text if len(text) <= MAX_CELL else text[:MAX_CELL - 1].rstrip() + "…"


def render_table(records: list[JournalRecord], columns: list[str]) -> str:
    """Pretty-print as aligned columns."""
    if not records:
        return "(no matches)"

    # Compute column widths
    headers = columns
    rows = [[_cut(_fmt_field(r, c)) for c in columns] for r in records]
    widths = [max(_width(headers[i]), *(_width(row[i]) for row in rows)) for i in range(len(headers))]

    lines = []
    sep = "  ".join("-" * w for w in widths)
    lines.append("  ".join(_pad(h, w) for h, w in zip(headers, widths)))
    lines.append(sep)
    for row in rows:
        lines.append("  ".join(_pad(cell, w) for cell, w in zip(row, widths)).rstrip())
    return "\n".join(lines)


def _fmt_field(rec: JournalRecord, column: str) -> str:
    value = getattr(rec, column, None)
    if column == "character_limit" and value is not None:
        return fit_score.format_characters(value)
    return _fmt_cell(value)


def _fmt_cell(v: Any) -> str:
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.2f}"
    if isinstance(v, list):
        return ", ".join(v)
    return str(v)


def render_csv(records: list[JournalRecord], columns: list[str]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(columns)
    for r in records:
        writer.writerow([_fmt_field(r, c) for c in columns])
    return out.getvalue()


def render_json(records: list[JournalRecord]) -> str:
    return json.dumps([r.as_dict() for r in records], indent=2)


def render_markdown(records: list[JournalRecord], columns: list[str]) -> str:
    if not records:
        return "*(no matches)*"
    header = "| " + " | ".join(columns) + " |"
    sep = "|" + "|".join("---" for _ in columns) + "|"
    rows = ["| " + " | ".join(_cut(_fmt_field(r, c)) for c in columns) + " |" for r in records]
    return "\n".join([header, sep] + rows)


# ---------- CLI ----------


def _language_arg(value: str) -> str:
    name = fit_score.base_language(value)
    if name not in fit_score.LANGUAGE_CODES:
        raise argparse.ArgumentTypeError(f"unknown language {value!r}; use its English name, e.g. Chinese")
    return name


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Deterministic filter queries over the journal knowledge base.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Field / publisher / OA model
    parser.add_argument("--field", type=str, help='Folder of entries: "hci" (journals only), "conferences", "conferences/hci"')
    parser.add_argument("--publisher", type=str, help="Substring match on publisher")
    parser.add_argument(
        "--oa-model",
        type=str,
        choices=["subscription", "hybrid", "full_oa", "unknown"],
        help="Open Access model",
    )

    # Submission language
    parser.add_argument("--include-ceased", action="store_true",
                   help="Also list venues that are no longer published or closed to submissions (left out by default)")
    parser.add_argument(
        "--language-class", choices=fit_score.LANGUAGE_CLASSES,
        help="By accepted manuscript language (unverified = nobody has checked)",
    )
    parser.add_argument(
        "--submission-language", type=_language_arg,
        help="Only venues that accept manuscripts in this language, e.g. Chinese",
    )

    # AI policy
    ai_group = parser.add_mutually_exclusive_group()
    ai_group.add_argument("--has-ai-permission-gate", action="store_const",
                          dest="has_ai_permission_gate", const=True,
                          help="Only journals requiring AI permission")
    ai_group.add_argument("--no-ai-permission-gate", action="store_const",
                          dest="has_ai_permission_gate", const=False,
                          help="Exclude journals requiring AI permission, and those that refuse AI-written text")
    parser.set_defaults(has_ai_permission_gate=None)

    # Metrics
    parser.add_argument("--min-if", type=float, help="Min Impact Factor (falls back to 2yr citedness)")
    parser.add_argument("--max-if", type=float, help="Max Impact Factor")
    parser.add_argument("--min-h-index", type=int)
    parser.add_argument("--max-h-index", type=int)
    parser.add_argument(
        "--quartile",
        type=str,
        help="Quartile(s) — single (Q1) or CSV (Q1,Q2)",
    )

    # Format
    parser.add_argument("--min-word-limit", type=int, help="Min word ceiling")
    parser.add_argument("--min-character-limit", type=int,
                        help="Min ceiling in Chinese characters (字), for venues that state one")

    # OA / APC
    parser.add_argument("--max-apc", type=int,
                        help="Max open access fee (USD), with the submission fee and any other charge every author pays")
    parser.add_argument("--min-apc", type=int)
    parser.add_argument("--zero-embargo", action="store_true",
                        help="Only journals with zero-embargo Green OA")

    # Review speed
    parser.add_argument("--max-review-months", type=float,
                        help="Max time to acceptance (months)")

    # Methodology
    parser.add_argument("--methodology", type=str,
                        help="Methodology label (e.g. 'ethnography') — match if receptiveness >= threshold")
    parser.add_argument("--min-methodology-score", type=int, default=3,
                        help="Min methodology receptiveness (default 3)")

    # I/O
    parser.add_argument(
        "--journals-root",
        type=Path,
        default=fit_score.JOURNALS_ROOT,
        help="Root directory of journal entries",
    )
    parser.add_argument(
        "--format",
        choices=["table", "csv", "json", "markdown"],
        default="table",
    )
    parser.add_argument(
        "--columns",
        type=str,
        help=(f"Output columns CSV (default: {','.join(DEFAULT_COLUMNS)}; plus "
              f"{','.join(LANGUAGE_COLUMNS)} when a match takes other languages than English)"),
    )
    parser.add_argument(
        "--sort-by",
        type=str,
        default="name",
        help="Sort by field (default: name)",
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    files = fit_score.entry_files(args.journals_root)
    if not files:
        print(f"No journal files under {args.journals_root}", file=sys.stderr)
        return 1
    problem = fit_score.unknown_fields(args.journals_root, [args.field]) if args.field else None
    if problem:
        print(problem, file=sys.stderr)
        return 1

    records: list[JournalRecord] = []
    for path in files:
        try:
            records.append(parse_journal_file(path, args.journals_root))
        except Exception as exc:
            print(f"Skipping {path}: {exc}", file=sys.stderr)

    filtered = [r for r in records if matches(r, args)]

    # Sort
    if args.sort_by:
        def sort_key(r: JournalRecord) -> Any:
            v = getattr(r, args.sort_by, None)
            return (v is None, v if v is not None else "")
        filtered.sort(key=sort_key, reverse=args.sort_by in {"h_index", "impact_factor", "two_yr_citedness"})

    notes = unknown_messages(records, args)
    if args.format != "table":
        for note in notes:
            print(f"NOTE: {note}", file=sys.stderr)

    columns = ([c.strip() for c in args.columns.split(",") if c.strip()] if args.columns
               else default_columns(filtered, args))

    if args.format == "json":
        print(render_json(filtered))
    elif args.format == "csv":
        print(render_csv(filtered, columns))
    elif args.format == "markdown":
        print(render_markdown(filtered, columns))
    else:
        print(f"=== {len(filtered)} of {len(records)} journals match ===")
        for note in notes:
            print(note)
        print()
        print(render_table(filtered, columns))

    return 0


if __name__ == "__main__":
    sys.exit(main())
