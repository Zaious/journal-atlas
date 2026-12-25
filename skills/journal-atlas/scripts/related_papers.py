#!/usr/bin/env python3
"""
related_papers.py — Find papers within a target journal that are most relevant
                    to a topic / set of keywords.

Useful when:
  - Writing a cover letter: "We engage with [PCS's recent X, Y, Z papers]"
  - Pre-submission: "Has this journal published similar work in the last 5 years?"
  - Validating a journal fit before submission: "Are my themes actually being
    published here recently, or am I drawn by historical reputation?"

Output: ranked list of papers from the target journal, sorted by recency
+ citation count + topic relevance to the user's keywords.

Usage (from any folder):
    # Recent embodied-cognition papers in one venue. The venue can be a file
    # name, an abbreviation from its entry, or its title.
    python related_papers.py --journal PCS --keywords "embodied cognition,enactivism"

    # Last 3 years, top 5
    python related_papers.py --journal PCS --keywords "self" --years 3 --top-n 5

    # Markdown for a cover letter draft
    python related_papers.py --journal PCS --keywords "self" --format markdown

    # By ISSN, for a venue that has no entry
    python related_papers.py --issn 1568-7759 --keywords "phenomenology,embodiment"

No key is needed. If OPENALEX_API_KEY is set it is used, and gives a larger
daily allowance (free: https://openalex.org/settings/api).

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_common as common  # noqa: E402
import fit_score  # noqa: E402

# UTF-8 stdout on Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass


# The most works read per question; the newest are kept.
MAX_WORKS = 5_000


@dataclass
class PaperHit:
    title: str
    year: Optional[int]
    citations: int
    doi: Optional[str]
    url: Optional[str]
    abstract: Optional[str]
    authors: list[str]
    matched_keywords: list[str]
    relevance_score: float

    def as_dict(self) -> dict:
        return {
            "title": self.title,
            "year": self.year,
            "citations": self.citations,
            "doi": self.doi,
            "url": self.url,
            "authors": self.authors,
            "matched_keywords": self.matched_keywords,
            "relevance_score": round(self.relevance_score, 3),
            "abstract": self.abstract,
        }


# ---------- OpenAlex query ----------


def reconstruct_abstract(inverted_index: Optional[dict]) -> Optional[str]:
    """OpenAlex stores abstracts as inverted index; reconstruct flat text."""
    if not inverted_index:
        return None
    positions: dict[int, str] = {}
    for word, pos_list in inverted_index.items():
        for pos in pos_list:
            positions[pos] = word
    if not positions:
        return None
    max_pos = max(positions)
    return " ".join(positions.get(i, "") for i in range(max_pos + 1)).strip()


# ---------- Scoring ----------


def score_paper(
    work: dict, keywords: list[str], year_cutoff: int
) -> tuple[float, list[str]]:
    """Compute relevance score and return list of matched keywords.

    Score components:
      - Keyword match count (title + abstract): up to 0.6
      - Recency (linear decay over 5 years): up to 0.25
      - Citation count (log-scaled): up to 0.15

    All weighted to keep score in [0, 1] roughly.
    """
    # Whole words in one form, as fit_score.py compares topics: until 2026-12-25
    # "AI" was found in "chain", and a typographic dash hid a match.
    title = fit_score._words(work.get("title") or "")
    abstract = fit_score._words(reconstruct_abstract(work.get("abstract_inverted_index")) or "")

    def found_in(keyword: str, *texts: list[str]) -> bool:
        wanted = fit_score._words(keyword)
        return bool(wanted) and any(fit_score.phrase_in(wanted, text) for text in texts)

    matched = [kw for kw in keywords if found_in(kw, title, abstract)]

    keyword_score = 0.0
    if keywords:
        keyword_score = min(1.0, len(matched) / max(1, len(keywords) * 0.5)) * 0.60
        # Bonus for title hits
        title_hits = sum(1 for kw in keywords if found_in(kw, title))
        if title_hits:
            keyword_score = min(0.60, keyword_score + 0.10 * title_hits)

    # Recency
    year = work.get("publication_year")
    recency_score = 0.0
    if year:
        years_ago = max(0, date.today().year - year)
        if years_ago <= 5:
            recency_score = (1.0 - years_ago / 5.0) * 0.25

    # Citation (log scale)
    citations = work.get("cited_by_count") or 0
    citation_score = min(0.15, math.log1p(citations) / 10.0 * 0.15)

    total = keyword_score + recency_score + citation_score
    return total, matched


# ---------- Main ----------


def find_related(
    issn: str, keywords: list[str], years: int, top_n: int
) -> tuple[list[PaperHit], Optional[str]]:
    """(papers, note). The note says so when not every paper was read."""
    today = date.today()
    start = (today - timedelta(days=365 * years)).isoformat()

    source = common.openalex_source(issn=issn)
    where = common.works_filter(source["id"], start, today.isoformat())
    in_window = common.openalex_get("works", filter=where, select="id", **{"per-page": 1})["meta"]["count"]
    if in_window > MAX_WORKS:
        # A very large journal: let OpenAlex pick the papers that contain a
        # keyword, instead of reading the window. "|" is its "or"; a comma or a
        # quotation mark inside a keyword would end the filter early.
        phrases = "|".join('"' + re.sub(r'[",|]', " ", kw) + '"' for kw in keywords)
        where += f",title_and_abstract.search:{phrases}"
    works, total = common.openalex_works(
        where,
        select="id,title,doi,publication_year,cited_by_count,abstract_inverted_index,authorships",
        limit=MAX_WORKS,
    )
    note = None
    if len(works) < total:
        note = (f"Read the newest {len(works):,} of {total:,} papers in this window; "
                "use fewer --years to cover a window completely.")

    hits: list[PaperHit] = []
    for w in works:
        score, matched = score_paper(w, keywords, today.year)
        if score < 0.05 or not matched:
            continue
        authors = []
        for au in (w.get("authorships") or [])[:4]:
            name = (au.get("author") or {}).get("display_name")
            if name:
                authors.append(name)
        hits.append(
            PaperHit(
                title=w.get("title") or "(no title)",
                year=w.get("publication_year"),
                citations=w.get("cited_by_count") or 0,
                doi=w.get("doi"),
                url=(w.get("doi") and w["doi"]) or w.get("id"),
                abstract=reconstruct_abstract(w.get("abstract_inverted_index")),
                authors=authors,
                matched_keywords=matched,
                relevance_score=score,
            )
        )

    hits.sort(key=lambda h: -h.relevance_score)
    return hits[:top_n], note


# ---------- Output ----------


def render_human(hits: list[PaperHit], journal_label: str, keywords: list[str]) -> str:
    if not hits:
        return f"\nNo papers in '{journal_label}' matched the keywords {keywords}."
    lines = [
        f"\nMost related papers in {journal_label}",
        f"  Keywords: {', '.join(keywords)}",
        f"  Showing top {len(hits)}",
        "",
    ]
    for i, h in enumerate(hits, 1):
        authors_str = ", ".join(h.authors[:3])
        if len(h.authors) > 3:
            authors_str += " et al."
        lines.append(f"{i}. [{h.year}] {h.title}")
        if authors_str:
            lines.append(f"   {authors_str}")
        lines.append(
            f"   Score: {h.relevance_score:.2f}  "
            f"Citations: {h.citations}  "
            f"Matched: {', '.join(h.matched_keywords)}"
        )
        if h.doi:
            lines.append(f"   DOI: {h.doi}")
        lines.append("")
    return "\n".join(lines)


def render_markdown(hits: list[PaperHit], journal_label: str, keywords: list[str]) -> str:
    if not hits:
        return f"*No papers in {journal_label} matched.*"
    lines = [
        f"## Related papers in {journal_label}",
        f"**Keywords**: {', '.join(keywords)}",
        "",
    ]
    for i, h in enumerate(hits, 1):
        authors_str = ", ".join(h.authors[:3])
        if len(h.authors) > 3:
            authors_str += " et al."
        link = f"[DOI]({h.doi})" if h.doi else ""
        lines.append(f"{i}. **{h.title}** ({h.year}) — {authors_str}. Citations: {h.citations}. {link}")
        lines.append(f"   - Matched: {', '.join(h.matched_keywords)}")
        lines.append("")
    return "\n".join(lines)


def render_json(hits: list[PaperHit], journal_label: str, keywords: list[str]) -> str:
    return json.dumps(
        {
            "journal": journal_label,
            "keywords": keywords,
            "results": [h.as_dict() for h in hits],
        },
        indent=2,
    )


# ---------- CLI ----------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Find papers in a target journal most relevant to keywords.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--journal", type=str,
                       help="File name, abbreviation or title of the entry (a part is enough if it is unique)")
    group.add_argument("--issn", type=str, help="ISSN, for a venue without an entry")

    parser.add_argument("--keywords", required=True, type=str, help="Comma-separated keywords")
    parser.add_argument("--years", type=int, default=5, help="Years to look back (default 5)")
    parser.add_argument("--top-n", type=int, default=8)
    parser.add_argument(
        "--journals-root",
        type=Path,
        default=common.JOURNALS_ROOT,
    )
    parser.add_argument("--format", choices=["text", "markdown", "json"], default="text")

    args = parser.parse_args()
    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    if not keywords:
        print("ERROR: --keywords cannot be empty", file=sys.stderr)
        return 2

    if args.issn:
        issn = args.issn
        label = f"ISSN {issn}"
    else:
        try:
            entry = common.find_entry(args.journal, args.journals_root)
            issn = common.entry_issn(entry)
        except common.LookupFailed as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        label = entry.stem

    try:
        hits, note = find_related(issn, keywords, args.years, args.top_n)
    except (RuntimeError, ValueError) as exc:
        print(f"Query failed: {exc}", file=sys.stderr)
        return 1
    if note:
        print(f"Note: {note}", file=sys.stderr)

    if args.format == "json":
        print(render_json(hits, label, keywords))
    elif args.format == "markdown":
        print(render_markdown(hits, label, keywords))
    else:
        print(render_human(hits, label, keywords))

    return 0


if __name__ == "__main__":
    sys.exit(main())
