#!/usr/bin/env python3
"""
similar_journals.py — Find journals most similar to a given target.

Useful when:
  - "Computers & Education rejected me — what's most like it?" (broader than the curated
    Rejection Fallback Chain)
  - "I'm considering it but want to see comparable venues" (lateral discovery)
  - "Show me journals topically and structurally close to Theory & Psychology"

Similarity is computed across three signals:
  1. Topic Jaccard — overlap of OpenAlex top-topics sets (Subject Density)
  2. Methodology — cosine similarity over methodology receptiveness vectors
  3. Structural — same publisher, same OA model, h-index proximity, word-limit
                  proximity, AI policy alignment

Venues that share at least one topic with the target always come first.

The output is a ranked list with score breakdown so users can see WHY a
journal is similar — not just that the model thinks so.

Usage:
    # Find journals like Computers & Education
    python scripts/similar_journals.py --target computers-and-education

    # Limit search to one field
    python scripts/similar_journals.py --target theory-and-psychology --field psychology

    # Show top 10 with full score breakdown
    python scripts/similar_journals.py --target qualitative-inquiry --top-n 10

    # JSON for tooling
    python scripts/similar_journals.py --target review-of-general-psychology --format json

Filename matching:
    --target can be a partial filename (slug) or a substring of the journal
    title. The script picks the unambiguous match; if multiple match,
    the candidates are listed and the script exits with code 2.

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import io
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402 - the one reader of every entry field

# UTF-8 stdout on Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass


# ---------- Data structures ----------


@dataclass
class JournalProfile:
    path: Path
    slug: str  # filename stem
    name: str
    field: str
    publisher: Optional[str] = None
    oa_model: Optional[str] = None
    h_index: Optional[int] = None
    word_limit: Optional[int] = None
    has_ai_permission_gate: Optional[bool] = None
    has_zero_embargo: Optional[bool] = None
    topics: set[str] = field(default_factory=set)
    methodology_scores: dict[str, int] = field(default_factory=dict)
    submission_languages: Optional[list[str]] = None  # None = not verified
    publication_status: Optional[str] = None  # "ceased" / "closed" / "paused" / "dormant" / None


@dataclass
class SimilarityScore:
    target: str
    candidate: str
    candidate_path: Path
    total: float = 0.0
    breakdown: dict[str, float] = field(default_factory=dict)
    shared_topics: list[str] = field(default_factory=list)
    submission_languages: Optional[list[str]] = None

    def as_dict(self) -> dict:
        return {
            "candidate": self.candidate,
            "candidate_path": str(self.candidate_path),
            "total_score": round(self.total, 3),
            "breakdown": {k: round(v, 3) for k, v in self.breakdown.items()},
            "shared_topics": self.shared_topics,
            "language_class": fit_score.language_class(self.submission_languages),
            "submission_languages": self.submission_languages,
        }


# ---------- Parsing ----------


def parse_profile(path: Path, journals_root: Optional[Path] = None) -> JournalProfile:
    """Read an entry with fit_score.py's readers. This file had its own copies
    until 2026-12-22, and its heading search missed the topics of 253 entries."""
    content = path.read_text(encoding="utf-8")
    access = fit_score.read_open_access(content)
    counted = fit_score._extract_top_topics(content)
    listed = sum(count for _, count in counted)
    topics = ([name for name, count in counted if not fit_score.is_trace(count, listed)]
              or [name for name, _, _ in fit_score._extract_topic_shares(content)]
              or fit_score._extract_topic_names(content))
    return JournalProfile(
        path=path,
        slug=path.stem,
        name=fit_score._extract_h1(content) or path.stem,
        field=fit_score.field_of(path, journals_root or fit_score.JOURNALS_ROOT),
        publisher=fit_score.table_cell(content, r"Publisher\b"),
        oa_model=None if access.model == fit_score.OA_UNKNOWN else access.model,
        h_index=fit_score.read_metrics(content)["h_index"],
        word_limit=fit_score._extract_word_limit(content),
        has_ai_permission_gate=fit_score._detect_ai_permission_gate(content),
        has_zero_embargo=fit_score.zero_embargo(content),
        topics={name.lower() for name in topics},
        methodology_scores=fit_score.methodology_scores(content),
        submission_languages=fit_score.submission_languages(content),
        publication_status=fit_score.publication_status(content)[0],
    )


# ---------- Similarity scoring ----------

# Tunable weights. Sum should be ~= 1.0 (raw outputs in [0,1]).
WEIGHTS = {
    "topic_jaccard": 0.40,
    "methodology_cosine": 0.20,
    "publisher_match": 0.10,
    "oa_model_match": 0.10,
    "h_index_proximity": 0.10,
    "word_limit_proximity": 0.05,
    "ai_policy_match": 0.03,
    "embargo_match": 0.02,
}


def topic_jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    inter = a & b
    union = a | b
    if not union:
        return 0.0
    return len(inter) / len(union)


def methodology_cosine(a: dict[str, int], b: dict[str, int]) -> float:
    keys = set(a) | set(b)
    if not keys:
        return 0.0
    va = [a.get(k, 0) for k in keys]
    vb = [b.get(k, 0) for k in keys]
    dot = sum(x * y for x, y in zip(va, vb))
    na = math.sqrt(sum(x * x for x in va))
    nb = math.sqrt(sum(y * y for y in vb))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def numeric_proximity(a: Optional[float], b: Optional[float], max_diff: float) -> float:
    """Returns 1.0 when equal, 0.0 when >= max_diff apart."""
    if a is None or b is None:
        return 0.0
    diff = abs(a - b)
    if diff >= max_diff:
        return 0.0
    return 1.0 - (diff / max_diff)


# Houses written in more than one way, and imprints of one house.
_PUBLISHERS = [
    ("springer nature", r"springer|nature portfolio|nature publishing|palgrave|biomed central|bmc\b"),
    ("elsevier", r"elsevier|cell press|academic press"),
    ("wiley", r"(?:john )?wiley|blackwell"),
    ("taylor & francis", r"taylor (?:&|and) francis|routledge|informa\b"),
    ("sage", r"sage\b"),
    ("acm", r"association for computing machinery|acm\b"),
    ("ieee", r"ieee\b|institute of electrical"),
    ("mit press", r"(?:the )?mit press"),
    ("frontiers", r"frontiers"),
    ("mdpi", r"mdpi\b|multidisciplinary digital"),
    ("apa", r"american psychological association|apa\b"),
    ("bmj", r"bmj\b"),
    ("emerald", r"emerald"),
]


def normalize_publisher(cell: Optional[str]) -> Optional[str]:
    """The publishing house a Publisher cell opens with, without its notes:
    "Wiley, on behalf of the ..." and "Wiley. Source: ..." are both "wiley"."""
    text = re.sub(r"^crossref publisher string\W*|\"", "", (cell or "").strip(" *").lower()).strip()
    if not text or text.startswith("(") or text.startswith("not "):
        return None
    for house, pattern in _PUBLISHERS:
        if re.match(pattern, text):
            return house
    if re.match(r"department|college|institute|society\b|center|published", text):
        return text  # the name goes on after the comma, and there is one of each
    text = re.split(r"\s*[(.;:—,]|\s+(?:on behalf of|/|-)\s", text)[0]
    return re.sub(r"(?<=press|shing|tions) for .*", "", text).strip() or None


def publisher_match(a: Optional[str], b: Optional[str]) -> float:
    return equal_or_zero(normalize_publisher(a), normalize_publisher(b))


def equal_or_zero(a: Any, b: Any) -> float:
    if a is None or b is None:
        return 0.0
    return 1.0 if a == b else 0.0


def compute_similarity(target: JournalProfile, candidate: JournalProfile) -> SimilarityScore:
    score = SimilarityScore(
        target=target.slug,
        candidate=candidate.slug,
        candidate_path=candidate.path,
        shared_topics=sorted(target.topics & candidate.topics),
        submission_languages=candidate.submission_languages,
    )

    score.breakdown["topic_jaccard"] = topic_jaccard(target.topics, candidate.topics)
    score.breakdown["methodology_cosine"] = methodology_cosine(
        target.methodology_scores, candidate.methodology_scores
    )
    score.breakdown["publisher_match"] = publisher_match(target.publisher, candidate.publisher)
    score.breakdown["oa_model_match"] = equal_or_zero(target.oa_model, candidate.oa_model)
    score.breakdown["h_index_proximity"] = numeric_proximity(
        target.h_index, candidate.h_index, max_diff=150
    )
    score.breakdown["word_limit_proximity"] = numeric_proximity(
        target.word_limit, candidate.word_limit, max_diff=10000
    )
    score.breakdown["ai_policy_match"] = equal_or_zero(
        target.has_ai_permission_gate, candidate.has_ai_permission_gate
    )
    score.breakdown["embargo_match"] = equal_or_zero(
        target.has_zero_embargo, candidate.has_zero_embargo
    )

    score.total = sum(score.breakdown[k] * WEIGHTS[k] for k in score.breakdown)
    return score


def ranking_key(score: SimilarityScore) -> tuple[bool, float]:
    """Venues that share a topic with the target come first, then by score.
    Publisher, open access model and h-index alone reach 0.3, so Personality and
    Individual Differences stood second for Computers & Education, with which it
    shares no topic (2026-12-22)."""
    return (not score.shared_topics, -score.total)


def in_reach(target: JournalProfile, candidate: JournalProfile) -> bool:
    """False for a venue that takes no English and shares no language with the
    target: someone asking what resembles an English journal did not ask for
    venues they cannot write for. main() reports how many were left out."""
    if fit_score.language_class(candidate.submission_languages) != fit_score.LANG_NON_ENGLISH:
        return True
    own = {fit_score.base_language(name) for name in target.submission_languages or ["English"]}
    return any(fit_score.base_language(name) in own for name in candidate.submission_languages)


# ---------- File discovery ----------


def collect_profiles(journals_root: Path, field: Optional[str] = None) -> list[JournalProfile]:
    profiles = []
    for f in fit_score.entry_files(journals_root, [field] if field else None):
        try:
            profiles.append(parse_profile(f, journals_root))
        except Exception as exc:
            print(f"Skipping {f}: {exc}", file=sys.stderr)
    return profiles


def find_target(profiles: list[JournalProfile], query: str) -> JournalProfile:
    """Find a single profile matching the query string (slug or name substring)."""
    q = query.lower().replace("_", "-")
    # Exact slug
    for p in profiles:
        if p.slug.lower() == q:
            return p
    # "journal-of-philosophy" for the-journal-of-philosophy
    without_the = [p for p in profiles if p.slug.lower().removeprefix("the-") == q.removeprefix("the-")]
    if len(without_the) == 1:
        return without_the[0]
    # Slug substring
    slug_matches = [p for p in profiles if q in p.slug.lower()]
    if len(slug_matches) == 1:
        return slug_matches[0]
    # Name substring
    name_matches = [p for p in profiles if q in p.name.lower()]
    if len(name_matches) == 1:
        return name_matches[0]
    # Combined ambiguity
    candidates = list({p.slug for p in slug_matches + name_matches})
    if not candidates:
        raise ValueError(f"No journal matches '{query}'")
    raise ValueError(
        f"Ambiguous query '{query}'. Candidates:\n  " + "\n  ".join(sorted(candidates))
    )


# ---------- Output ----------


def render_human(target: JournalProfile, scores: list[SimilarityScore], top_n: int) -> str:
    lines: list[str] = [f"\nMost similar to: {target.name}  ({target.slug})", ""]
    top = scores[:top_n]
    if not top:
        return f"No comparable journals found for {target.slug}."

    for i, s in enumerate(top, 1):
        # Find the candidate name from path
        cname = fit_score._extract_h1(s.candidate_path.read_text(encoding="utf-8")) or s.candidate
        lines.append(f"{i}. {cname}  ({s.candidate})")
        lines.append(f"   Total similarity: {s.total:.3f}")
        if fit_score.language_class(s.submission_languages) in (
                fit_score.LANG_ENGLISH_AND_OTHER, fit_score.LANG_NON_ENGLISH):
            lines.append(f"   {fit_score.describe_languages(s.submission_languages)}")
        # Show top 3 contributing breakdown items
        breakdown_sorted = sorted(s.breakdown.items(), key=lambda kv: -kv[1] * WEIGHTS[kv[0]])
        for k, v in breakdown_sorted[:4]:
            contribution = v * WEIGHTS[k]
            lines.append(f"     {k:25s} raw={v:.2f}  weighted={contribution:.3f}")
        if s.shared_topics:
            shared_preview = ", ".join(s.shared_topics[:3])
            more = f" (+{len(s.shared_topics) - 3} more)" if len(s.shared_topics) > 3 else ""
            lines.append(f"     shared topics: {shared_preview}{more}")
        else:
            lines.append("     shared topics: none; similar in other respects only"
                         if target.topics else "     shared topics: unknown, the target has no topic data")
        lines.append("")
    return "\n".join(lines)


def render_json(target: JournalProfile, scores: list[SimilarityScore], top_n: int) -> str:
    return json.dumps(
        {
            "target": {"slug": target.slug, "name": target.name, "field": target.field},
            "weights": WEIGHTS,
            "results": [s.as_dict() for s in scores[:top_n]],
        },
        indent=2,
    )


# ---------- CLI ----------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Find journals most similar to a given target.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--target", required=True, help="Slug or name substring of the target journal")
    parser.add_argument(
        "--field",
        type=str,
        help='Compare only with entries of one folder: "hci" (journals only), "conferences", "conferences/hci"',
    )
    parser.add_argument("--top-n", type=int, default=5)
    parser.add_argument(
        "--journals-root",
        type=Path,
        default=fit_score.JOURNALS_ROOT,
    )
    parser.add_argument("--format", choices=["text", "json"], default="text")

    args = parser.parse_args()

    profiles = collect_profiles(args.journals_root, field=None)  # parse all
    if not profiles:
        print(f"No journals under {args.journals_root}", file=sys.stderr)
        return 1

    try:
        target = find_target(profiles, args.target)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    # A ceased or closed title can be the target (what else is there?), never an answer.
    candidates = [p for p in profiles
                  if p.slug != target.slug and p.publication_status not in fit_score.NOT_A_TARGET]
    if args.field:
        problem = fit_score.unknown_fields(args.journals_root, [args.field])
        if problem:
            print(problem, file=sys.stderr)
            return 1
        candidates = [p for p in candidates if fit_score.in_field(p.field, args.field)]
    left_out = [p for p in candidates if not in_reach(target, p)]
    if left_out:
        candidates = [p for p in candidates if in_reach(target, p)]
        print(f"Left out for language: {len(left_out)} that accept no manuscripts in English.",
              file=sys.stderr)
    if not candidates:
        print(f"No comparison candidates available.", file=sys.stderr)
        return 1

    scores = sorted(
        (compute_similarity(target, c) for c in candidates),
        key=ranking_key,
    )

    if args.format == "json":
        print(render_json(target, scores, args.top_n))
    else:
        print(render_human(target, scores, args.top_n))

    return 0


if __name__ == "__main__":
    sys.exit(main())
