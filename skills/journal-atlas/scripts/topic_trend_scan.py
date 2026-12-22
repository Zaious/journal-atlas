#!/usr/bin/env python3
"""
topic_trend_scan.py — What a journal has published recently, by OpenAlex topic.

Counts the works of one journal in a time window per topic, and can check
whether given keywords appear in their titles, keywords or topics.

Usage (from any folder):
    # By file name, abbreviation or title of the entry; last 3 years (default)
    python topic_trend_scan.py --journal PCS

    # By ISSN, longer window
    python topic_trend_scan.py --issn 0959-3543 --years 5

    # "Is this journal still publishing X?"
    python topic_trend_scan.py --issn 0959-3543 --keywords "autoethnography,self-state"

    # JSON output for tooling
    python topic_trend_scan.py --issn 0959-3543 --json

No key is needed. If OPENALEX_API_KEY is set it is used, and gives a larger
daily allowance (free: https://openalex.org/settings/api).

Cache:
    Topic counts are kept in ~/.cache/journal-atlas/topic-scans for 30 days.
    Use --refresh to fetch again. Keyword checks are never cached.

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_common as common  # noqa: E402

if (sys.stdout.encoding or "").lower() != "utf-8":  # titles are not always Latin-1
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass


CACHE_DIR = Path.home() / ".cache" / "journal-atlas" / "topic-scans"
CACHE_TTL_DAYS = 30
DEFAULT_YEARS = 3
DEFAULT_TOP_N = 15


# ---------- Data structures ----------


@dataclass
class TopicScanResult:
    journal_name: str
    openalex_id: str
    issn: Optional[str]
    window_years: int
    window_start: str  # YYYY-MM-DD
    window_end: str
    total_works: int
    topic_counts: dict[str, int] = field(default_factory=dict)
    keyword_hits: dict[str, int] = field(default_factory=dict)
    fetched_at: str = ""
    # Works the keyword check read; fewer than total_works for a very large journal.
    keyword_works_read: Optional[int] = None

    def as_dict(self) -> dict:
        return {
            "journal_name": self.journal_name,
            "openalex_id": self.openalex_id,
            "issn": self.issn,
            "window_years": self.window_years,
            "window_start": self.window_start,
            "window_end": self.window_end,
            "total_works": self.total_works,
            "topic_counts": self.topic_counts,
            "keyword_hits": self.keyword_hits,
            "fetched_at": self.fetched_at,
            "keyword_works_read": self.keyword_works_read,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TopicScanResult":
        return cls(**data)


# ---------- Cache helpers ----------


def cache_path(issn_or_id: str, years: int) -> Path:
    safe = issn_or_id.replace("/", "_").replace(":", "_")
    return CACHE_DIR / f"{safe}-{years}y.json"


def load_cache(path: Path) -> Optional[TopicScanResult]:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        fetched = datetime.fromisoformat(data["fetched_at"])
        if (datetime.now() - fetched).days > CACHE_TTL_DAYS:
            return None
        return TopicScanResult.from_dict(data)
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        return None


def save_cache(result: TopicScanResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result.as_dict(), indent=2), encoding="utf-8")


# ---------- OpenAlex queries ----------


def count_topics(where: str) -> tuple[dict[str, int], int]:
    """(works per topic, all works in the window). OpenAlex does the counting,
    so one request is enough for a journal of any size; it returns the 200
    most frequent topics."""
    data = common.openalex_get("works", filter=where, group_by="topics.id")
    counts = {g["key_display_name"]: g["count"] for g in data["group_by"] if g.get("key_display_name")}
    return dict(sorted(counts.items(), key=lambda kv: -kv[1])), data["meta"]["count"]


def check_keywords(works: list[dict], keywords: list[str]) -> dict[str, int]:
    hits: dict[str, int] = {kw: 0 for kw in keywords}
    if not keywords:
        return hits
    lowered_keywords = [(kw, kw.lower()) for kw in keywords]
    for work in works:
        # Search in title + keywords + topic names
        text_blob = (work.get("title") or "").lower()
        for kw in work.get("keywords") or []:
            text_blob += " " + (kw.get("display_name") or "").lower()
        for t in work.get("topics") or []:
            text_blob += " " + (t.get("display_name") or "").lower()
        for kw_orig, kw_lower in lowered_keywords:
            if kw_lower in text_blob:
                hits[kw_orig] += 1
    return hits


# ---------- Main scan ----------


def scan(
    issn: Optional[str],
    openalex_id: Optional[str],
    years: int,
    keywords: list[str],
    refresh: bool = False,
) -> TopicScanResult:
    cache_key = issn or openalex_id
    cpath = cache_path(cache_key, years)

    if not refresh and not keywords:
        cached = load_cache(cpath)
        if cached:
            return cached

    source = common.openalex_source(issn, openalex_id)
    source_id = source["id"]
    journal_name = source.get("display_name", "Unknown Journal")
    issn_list = source.get("issn") or []

    today = date.today()
    start_date = (today - timedelta(days=365 * years)).isoformat()
    end_date = today.isoformat()

    where = common.works_filter(source_id, start_date, end_date)
    topics, total = count_topics(where)
    works: list[dict] = []
    if keywords:
        works, _ = common.openalex_works(where, select="id,title,topics,keywords")
    keyword_hits = check_keywords(works, keywords)

    result = TopicScanResult(
        journal_name=journal_name,
        openalex_id=source_id,
        issn=issn_list[0] if issn_list else issn,
        window_years=years,
        window_start=start_date,
        window_end=end_date,
        total_works=total,
        topic_counts=topics,
        keyword_hits=keyword_hits,
        fetched_at=datetime.now().isoformat(timespec="seconds"),
        keyword_works_read=len(works) if keywords else None,
    )

    if not keywords:
        save_cache(result, cpath)
    return result


# ---------- Output ----------


def render_human(result: TopicScanResult, top_n: int) -> str:
    lines: list[str] = [
        f"\nTopic Trend Scan: {result.journal_name}",
        f"  ISSN: {result.issn or '(none)'}",
        f"  Window: {result.window_start} -> {result.window_end} ({result.window_years} years)",
        f"  Total works in window: {result.total_works}",
        f"  Fetched: {result.fetched_at}",
        "",
        f"  Top {top_n} topics:",
    ]
    items = list(result.topic_counts.items())[:top_n]
    if not items:
        lines.append("    (no topics found)")
    else:
        max_topic_len = max(len(t) for t, _ in items)
        max_count = max(c for _, c in items)
        bar_width = 30
        for topic, count in items:
            bar = "#" * int(bar_width * count / max_count)
            lines.append(f"    {topic:<{max_topic_len}}  {count:>5}  {bar}")

    if result.keyword_hits:
        lines.append("")
        lines.append("  Keyword hits:")
        for kw, count in result.keyword_hits.items():
            status = "found" if count > 0 else "NOT FOUND"
            lines.append(f"    {kw:<30s}  {count:>5}  ({status})")
        if (result.keyword_works_read or 0) < result.total_works:
            lines.append(f"    (checked the newest {result.keyword_works_read:,} works; "
                         "use fewer --years to cover a window completely)")

    return "\n".join(lines)


def render_json(result: TopicScanResult, top_n: int) -> str:
    data = result.as_dict()
    data["topic_counts"] = dict(list(data["topic_counts"].items())[:top_n])
    return json.dumps(data, indent=2)


# ---------- CLI ----------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Count a journal's recent works by OpenAlex topic; check for keywords.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--journal", help="File name, abbreviation or title of the entry")
    group.add_argument("--issn", help="Journal ISSN (e.g. 0959-3543)")
    group.add_argument("--openalex-id", help="OpenAlex source ID (e.g. S12345678)")

    parser.add_argument("--journals-root", type=Path, default=common.JOURNALS_ROOT)
    parser.add_argument("--years", type=int, default=DEFAULT_YEARS)
    parser.add_argument(
        "--top-n",
        type=int,
        default=DEFAULT_TOP_N,
        help=f"Number of top topics to show (default {DEFAULT_TOP_N})",
    )
    parser.add_argument(
        "--keywords",
        type=str,
        help="Comma-separated keywords to specifically check for presence",
    )
    parser.add_argument(
        "--refresh", action="store_true", help="Ignore cache, re-fetch from OpenAlex"
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output")

    args = parser.parse_args()
    keywords = [k.strip() for k in (args.keywords or "").split(",") if k.strip()]

    try:
        issn = args.issn
        if args.journal:
            issn = common.entry_issn(common.find_entry(args.journal, args.journals_root))
        result = scan(
            issn=issn,
            openalex_id=args.openalex_id,
            years=args.years,
            keywords=keywords,
            refresh=args.refresh,
        )
    except (RuntimeError, ValueError) as exc:
        msg = f"Scan failed: {exc}"
        if args.json:
            print(json.dumps({"error": msg}))
        else:
            print(msg, file=sys.stderr)
        return 1

    if args.json:
        print(render_json(result, args.top_n))
    else:
        print(render_human(result, args.top_n))

    return 0


if __name__ == "__main__":
    sys.exit(main())
