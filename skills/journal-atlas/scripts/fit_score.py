#!/usr/bin/env python3
"""
fit_score.py — Compute fit scores for a paper against journal entries.

Reads paper attributes (JSON or CLI args), parses journal markdown files,
applies hard-constraint filters, and ranks remaining journals by weighted
soft-fit score.

Status: v0.1 — functional skeleton. The scoring weights and hard-constraint
detection rules are reasonable defaults, but they have NOT been validated
against ground-truth submission outcomes. Once we have seed data and real
backtest cases (real submissions with known outcomes), tune the weights and
extraction rules accordingly. See TODO markers below.

Usage:
    # From a JSON file describing the paper
    python scripts/fit_score.py --paper-json my-paper.json

    # From CLI args (subset of attributes)
    python scripts/fit_score.py \\
        --topics "embodied cognition,collaborative learning" \\
        --methodology theoretical \\
        --word-count 12000 \\
        --apc-budget 0

    # JSON output
    python scripts/fit_score.py --paper-json my-paper.json --json

Paper JSON schema:
    {
      "topics": ["embodied cognition", "collaborative learning"],
      "methodology": "theoretical" | "autoethnography" | "mixed" | ...,
      "word_count": 12000,
      "apc_budget": 0,
      "ai_usage": true,
      "ai_disclosed": true,
      "sensitive_content": ["BDSM", "drug use"],
      "irb": false,
      "opsec_concerns": false,
      "preprint_intent": true,
      "timeline_priority": "fast" | "normal" | "flexible",
      "fields": ["psychology", "hci"],
      "manuscript_languages": ["English"],
      "multilingual_venues": "include" | "last" | "exclude"
    }

    manuscript_languages: every language the author would submit in; English
    when absent. multilingual_venues: what to do with venues that take English
    and other languages; "include" when absent.

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

# Titles may be in any script; a cp950 or cp1252 console cannot print them all.
if __name__ == "__main__" and (sys.stdout.encoding or "").lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass


# ---------- Default scoring weights ----------
# TODO: Validate these against backtest cases with known submission outcomes.
# Current values are educated guesses informed by submission experience, not
# fitted to data.

DEFAULT_WEIGHTS: dict[str, float] = {
    "topic_density": 0.25,
    "methodology_fit": 0.20,
    "reviewer_pool": 0.15,
    "sensitive_topic_tolerance": 0.15,
    "voice_compatibility": 0.10,
    "strategic_factors": 0.15,
}

# Score range per dimension: 0-100. Total weighted score also 0-100.

# Where a score is pulled when evidence is missing — see compute_score().
# Deliberately mid-scale: with no evidence a candidate should land in the
# middle of the pack, neither promoted nor buried.
SHRINKAGE_PRIOR = 50.0

# How a matched topic is scored; see topic_match_score(). How the three numbers
# were chosen and tested: docs/status/TOPIC_SHARE_2026-12.md.
TOPIC_FULL_SHARE = 0.10    # this share of the venue's articles gives full marks
TOPIC_FULL_COUNT = 500     # so does this many articles, whatever the share
TOPIC_PRIOR_ARTICLES = 50  # with this many articles, evidence and neutral weigh equally

# What a matched topic scores when nothing says how many articles it has: the
# name came from a source that stores names only. Small tables are pulled
# towards the same value.
NAME_ONLY_TOPIC_MATCH = 50.0


# ---------- Data structures ----------


@dataclass
class Paper:
    """A paper described by its attributes — input to scoring."""
    topics: list[str] = field(default_factory=list)
    methodology: Optional[str] = None
    word_count: Optional[int] = None
    # Length of a Chinese manuscript in characters (字). Never converted to
    # words or compared with a limit in words.
    character_count: Optional[int] = None
    apc_budget: Optional[int] = None
    oa_required: bool = False  # True = author needs immediate OA (no paywall acceptable)
    ai_usage: bool = False
    ai_disclosed: bool = True
    sensitive_content: list[str] = field(default_factory=list)
    # True = has approval, False = explicitly none, None = not stated.
    # Only an explicit False may eliminate: an unstated IRB status is a
    # question to ask, not grounds to remove a venue the user never sees.
    irb: Optional[bool] = None
    opsec_concerns: bool = False
    preprint_intent: bool = False
    timeline_priority: str = "normal"  # fast / normal / flexible
    fields: list[str] = field(default_factory=list)
    # Languages the author would submit the manuscript in.
    manuscript_languages: list[str] = field(default_factory=lambda: ["English"])
    # What to do with venues that take English and other languages. Only the
    # user's own statement may change it from "include".
    multilingual_venues: str = "include"  # include / last / exclude

    @classmethod
    def from_dict(cls, data: dict) -> "Paper":
        languages = data.get("manuscript_languages") or []
        if isinstance(languages, str):
            languages = languages.split(",")
        languages = [name.strip() for name in languages if isinstance(name, str) and name.strip()]
        multilingual = data.get("multilingual_venues") or "include"
        if multilingual not in MULTILINGUAL_CHOICES:
            raise ValueError(f"multilingual_venues must be one of {', '.join(MULTILINGUAL_CHOICES)}, "
                             f"not {multilingual!r}")
        return cls(
            topics=data.get("topics", []),
            methodology=data.get("methodology"),
            word_count=data.get("word_count"),
            character_count=data.get("character_count"),
            apc_budget=data.get("apc_budget"),
            oa_required=data.get("oa_required", False),
            ai_usage=data.get("ai_usage", False),
            ai_disclosed=data.get("ai_disclosed", True),
            sensitive_content=data.get("sensitive_content", []),
            irb=data.get("irb"),
            opsec_concerns=data.get("opsec_concerns", False),
            preprint_intent=data.get("preprint_intent", False),
            timeline_priority=data.get("timeline_priority", "normal"),
            fields=data.get("fields", []),
            manuscript_languages=languages or ["English"],
            multilingual_venues=multilingual,
        )


@dataclass
class JournalScore:
    path: Path
    name: str
    score: float = 0.0
    # None for a dimension the entry has no evidence for — see compute_score().
    dimension_scores: dict[str, Optional[float]] = field(default_factory=dict)
    eliminated: bool = False
    elimination_reason: Optional[str] = None
    warnings: list[str] = field(default_factory=list)
    # Cost annotation for hybrid journals — surfaced in output so user sees both paths
    oa_model: Optional[str] = None
    apc_subscription_usd: Optional[int] = None
    apc_oa_usd: Optional[int] = None
    # Languages the venue accepts manuscripts in; None = not verified.
    submission_languages: Optional[list[str]] = None
    # Why it was left out for language ("language" / "preference"), else None.
    language_exclusion: Optional[str] = None
    # "ceased" / "dormant" from the entry's Publication status banner, else None.
    publication_status: Optional[str] = None

    @property
    def language_class(self) -> str:
        return language_class(self.submission_languages)

    def set_language(self, paper: Paper, journal: dict[str, Any]) -> None:
        """Record the venue's languages, and a note when nobody checked them."""
        self.submission_languages = journal.get("submission_languages")
        excluded = language_exclusion(paper, journal)
        # A title that is no longer published was not left out for its language.
        self.language_exclusion = excluded[0] if excluded and self.publication_status != CEASED else None
        if not self.submission_languages:
            self.warnings.append(LANGUAGE_UNVERIFIED_NOTE)

    def set_publication_status(self, journal: dict[str, Any]) -> None:
        """Record a ceased or dormant venue, with a note when it is dormant."""
        self.publication_status = journal.get("publication_status")
        if self.publication_status == DORMANT:
            self.warnings.append(DORMANT_NOTE)

    def set_length(self, paper: Paper, journal: dict[str, Any]) -> None:
        """Record a note when a length limit could not be compared."""
        note = check_length(paper, journal)[1]
        if note:
            self.warnings.append(note)

    def cost_note(self) -> str:
        """Short human-readable cost annotation."""
        if self.oa_model == "hybrid":
            oa = f"${self.apc_oa_usd:,}" if self.apc_oa_usd else "?"
            return f"$0 via subscription / {oa} via OA"
        if self.oa_model == "subscription":
            return "$0 (subscription only — paywalled)"
        if self.oa_model == "full_oa":
            oa = f"${self.apc_oa_usd:,}" if self.apc_oa_usd is not None else "?"
            return f"{oa} (full OA)"
        return "unknown"

    def as_dict(self) -> dict:
        return {
            "path": str(self.path),
            "name": self.name,
            "score": round(self.score, 2),
            # null, not a number, where there was no evidence — a consumer
            # must be able to tell "we don't know" from "we scored it low".
            "dimensions": {k: (None if v is None else round(v, 2))
                           for k, v in self.dimension_scores.items()},
            "evidence_coverage": round(score_coverage(self.dimension_scores, DEFAULT_WEIGHTS), 2),
            "eliminated": self.eliminated,
            "elimination_reason": self.elimination_reason,
            "warnings": self.warnings,
            "oa_model": self.oa_model,
            "apc_subscription_usd": self.apc_subscription_usd,
            "apc_oa_usd": self.apc_oa_usd,
            "cost_note": self.cost_note(),
            "language_class": self.language_class,
            "submission_languages": self.submission_languages,
            "publication_status": self.publication_status,
        }


# ---------- Markdown parsing helpers ----------


CEASED = "ceased"
DORMANT = "dormant"
DORMANT_NOTE = ("may be dormant: no recent issue was found, so confirm that it takes "
                "submissions before preparing one")
_PUBLICATION_STATUS = re.compile(r"^>\s*\*\*Publication status:\*\*\s*(.+)$", re.M)


def publication_status(content: str) -> tuple[Optional[str], Optional[str]]:
    """(status, note) from the entry's Publication status banner.

    "ceased" (the title can no longer take a manuscript; the note says what
    became of it, usually its successor), "dormant" (nobody could confirm
    either way), or (None, None) for the venues with no banner. A banner in
    any other wording counts as dormant: it was put there as a warning."""
    m = _PUBLICATION_STATUS.search(content)
    if not m:
        return None, None
    text = m.group(1)
    if not re.match(r"appears to have ceased", text, re.I):
        return DORMANT, DORMANT_NOTE
    after = re.search(r"live submission target\*\*\.\s*(.*?)\s*(?:If this is an OpenAlex|$)", text)
    return CEASED, (after.group(1).replace("*", "") if after else None) or None


def parse_journal_file(path: Path) -> dict[str, Any]:
    """Extract structured data from a journal markdown file.

    Returns a dict with keys like 'name', 'word_limit', 'apc_usd',
    'topics' (list), 'sensitive_topics' (dict), etc. Best-effort parsing —
    falls back to None for fields it can't find.

    TODO: This parser is regex-based and brittle. Once seed data lands,
    replace with a proper structured markdown parser.
    """
    content = path.read_text(encoding="utf-8")

    name = _extract_h1(content) or path.stem

    status, status_note = publication_status(content)
    listed_apc = _extract_listed_apc(content)
    has_subscription_path = _detect_subscription_path(content)
    oa_model = _detect_oa_model(content, has_subscription_path)

    return {
        "name": name,
        "word_limit": _extract_word_limit(content),
        "character_limit": extract_character_limit(content),
        "apc_usd_oa": listed_apc,  # Cost if OA path is chosen
        "apc_usd_subscription": 0 if has_subscription_path else None,  # $0 if available
        "oa_model": oa_model,  # "subscription" / "hybrid" / "full_oa" / "unknown"
        "has_subscription_path": has_subscription_path,
        "has_ai_permission_gate": _detect_ai_permission_gate(content),
        "irb_strictness": _extract_irb_strictness(content),
        "topics": _extract_top_topics(content),
        "topic_shares": _extract_topic_shares(content),
        "topic_names": _extract_topic_names(content),
        "methodology_scores": _extract_methodology_scores(content),
        "sensitive_topics": _extract_sensitive_topics(content),
        "first_person_acceptance": _extract_first_person_score(content),
        "review_time_months": _extract_review_time(content),
        "quant_bias": _extract_quant_bias(content),
        "hard_blockers": _extract_strategic_text(content, "Hard Blockers"),
        "not_recommended_for": _extract_strategic_text(content, "Not Recommended For"),
        "best_suited_for": _extract_strategic_text(content, "Best Suited For"),
        "submission_languages": submission_languages(content),
        "publication_status": status,
        "publication_status_note": status_note,
    }


# Ordered most-severe first so the first match wins: "Very High" must be
# tested before "High", and "Low-Medium" before "Low".
_QUANT_BIAS_LEVELS = [
    (r"very\s+high", 1.0),
    (r"yes\s*\(\s*strong", 1.0),
    (r"\bstrong\b", 0.85),
    (r"\bhigh\b", 0.85),
    (r"medium[-\s]*high", 0.7),
    (r"\byes\b", 0.7),
    (r"\bmixed\b", 0.5),
    (r"\bmoderate\b", 0.5),
    (r"low[-\s]*medium", 0.3),
    (r"\bmedium\b", 0.5),
    (r"\blow\b", 0.15),
    (r"\bno\b", 0.0),
    (r"\bnone\b", 0.0),
]


def _extract_quant_bias(content: str) -> Optional[float]:
    """How strongly the reviewer pool judges qualitative work by quantitative
    standards, 0.0 (not at all) to 1.0 (very strongly), or None if unstated.

    The entries record this as free text with a severity word in front —
    "Very High", "Yes (strong)", "Mixed", "Low-Medium — qualitative methods
    are routine" — so the severity is read from the leading term and the
    prose after it is left to the human reader. 163 of 399 entries state it
    (2026-07-30); the rest return None rather than a guessed midpoint.
    """
    section = _extract_subsection(content, "Reviewer Pool Characteristics")
    if not section:
        return None
    row = re.search(r"\|\s*\*\*Quantitative mindset bias[^*]*\*\*\s*\|([^|]*)\|", section)
    if not row:
        return None
    cell = row.group(1).strip()
    if not cell or re.match(r"\*?\(?(pending|fill manually|n/?a)", cell, re.IGNORECASE):
        return None
    for pattern, level in _QUANT_BIAS_LEVELS:
        if re.search(pattern, cell, re.IGNORECASE):
            return level
    return None


def _extract_strategic_text(content: str, heading: str) -> Optional[str]:
    """Body text of a Strategic Notes subsection, or None when it is only a
    placeholder. These are hand-written and are the least reproducible part
    of an entry, so an empty one should read as absent, not as 'no blockers'."""
    section = _extract_subsection(content, heading)
    if not section:
        return None
    stripped = re.sub(r"\*\(pending\)\*|\*\(fill manually\)\*|community contribution welcome",
                      "", section, flags=re.IGNORECASE)
    stripped = re.sub(r"[\s|*\-]", "", stripped)
    return section.strip() if len(stripped) > 40 else None


def _extract_h1(content: str) -> Optional[str]:
    match = re.search(r"^# +(.+?)\s*$", content, re.MULTILINE)
    return match.group(1).strip() if match else None


_WORD_LIMIT_ROW = re.compile(
    r"^\|\s*\*\*Word limit(?! negotiability)[^*]*\*\*\s*\|([^|]*)\|", re.IGNORECASE | re.MULTILINE)
# "20,000字", "15,000-30,000 characters (字)", "20,000 Chinese characters". The
# plain word "characters" does not match: in this corpus it counts the letters
# and spaces of a text in Latin script ("60,000 characters, spaces excluded").
_CHARACTER_FIGURE = re.compile(
    r"([\d,]*\d)\s*(萬)?\s*(?:characters?\s*[(（]\s*字\s*[)）]|Chinese\s+characters?\b|[(（]?字)",
    re.IGNORECASE)


def extract_character_limit(content: str) -> Optional[int]:
    """Length limit counted in Chinese characters (字), or None. The highest
    figure in the Word limit row, for the reason _extract_word_limit() gives."""
    row = _WORD_LIMIT_ROW.search(content)
    if not row or re.search(r"no (?:strict|explicit|formal|hard)\b|unlimited", row.group(1), re.IGNORECASE):
        return None
    cell = row.group(1)
    values = [int(m.group(1).replace(",", "")) * (10_000 if m.group(2) else 1)
              for m in _CHARACTER_FIGURE.finditer(cell)
              if not re.search(r"abstract|summary|title|keyword|摘要|提要",
                               re.split("[;；。]", cell[:m.start()])[-1][-40:], re.IGNORECASE)]
    value = max(values, default=0)
    return value if value >= MIN_PLAUSIBLE_WORD_LIMIT else None


def format_characters(n: int) -> str:
    return f"{n:,} characters (字)"


def describe_length_limit(journal: dict[str, Any]) -> Optional[str]:
    """"10,000 words" / "20,000 characters (字) in Chinese; 7,500 words"."""
    words, characters = journal.get("word_limit"), journal.get("character_limit")
    parts = [f"{format_characters(characters)} in Chinese"] if characters else []
    if words:
        parts.append(f"{words:,} words")
    return "; ".join(parts) or None


# A figure with a unit that is not words, also as the lower end of a range
# ("20,000-30,000 characters", "8 to 12 pages").
_OTHER_UNIT = re.compile(
    r"\s*(?:(?:[-–—]|to\b)\s*[\d,]+\s*)?(?:(?:double|single)[- ]spaced\s+|(?:printed|journal|manuscript|A4)\s+)*"
    r"(?:pages?|pp\.?|figures?|tables?|references|Chinese\s+characters?|char(?:acter)?s?|signs?)\b", re.IGNORECASE)
_NO_LENGTH_LIMIT = re.compile(
    r"no (?:strict|explicit|formal|hard)\b|not specified|unlimited|"
    r"no (?:word|page|length)(?: or (?:word|page))? (?:count )?limits?", re.IGNORECASE)
_LIMIT_IN_PAGES = re.compile(
    r"(?:stated|counted|given) (?:as|in) pages|pages, not words|one limit, in pages", re.IGNORECASE)
_NOT_THE_MANUSCRIPT = re.compile(r"abstract|summary|title|keyword|highlight", re.IGNORECASE)
_SHORT_FORM = re.compile(r"\W*(?:commentar(?:y|ies)|brief (?:communication|report)s?|book reviews?|"
                         r"editorials?)\b", re.IGNORECASE)


def _extract_word_limit(content: str) -> Optional[int]:
    """Word limit in words, or None when the entry doesn't state one.

    The only reader of the Word limit row: query_journals.py,
    similar_journals.py and lint_content.py call it too. Until 2026-12-22 the
    first two took the first number in the cell, which could be a page count
    (MIS Quarterly, 55) or the year in "read 2026-12-22".

    Returning None matters more than returning a number. A word limit is a
    HARD constraint: check_hard_constraints() eliminates the journal outright,
    and an elimination is invisible to the user, who never sees the venue in
    order to overrule it. So anything ambiguous resolves to None. Pages are
    not converted to words: the ratio depends on format and template, so any
    factor would be invented.
    """
    # Anchor on the bolded label at the start of a table row, which is
    # TEMPLATE's convention (a few entries use "**Word limit (Standard
    # papers)**"). A loose search for the phrase anywhere matches prose in
    # other rows. Explicitly not "negotiability", a separate row.
    row = _WORD_LIMIT_ROW.search(content)
    if not row:
        return None
    # Source notes and dates first: their digits (a year, a number in a file
    # name) are not limits.
    cell = _drop_source_notes(row.group(1))
    cell = re.sub(r"\b(?:19|20)\d\d-\d\d(?:-\d\d)?\b", "", cell)
    # What the cell itself marks as replaced: 'The earlier "8,000-10,000,
    # estimated" is replaced', "An older checklist copy gives 12,000".
    cell = re.sub(r"\b(?:an older|the earlier|older, kept as older)\b[^.]*", "", cell, flags=re.IGNORECASE).strip()

    # A cell that opens by recording a blank, an absence or a page-based limit
    # states no word limit, whatever figures its explanation goes on to quote
    # ("Blank. ... its only length figure being the 250-word abstract"). "No
    # more than 8,000 words" is a limit.
    if _LIMIT_IN_PAGES.search(cell) or re.match(
            r"\W*(?:blank|none\b|no\b(?! (?:more|longer) than)|n/a|"
            r"not (?:stated|specified|given|found)|unknown|counted in pages)", cell, re.IGNORECASE):
        return None

    # Discouraged is not refused, so it must not eliminate.
    if re.search(r"\bwords?\b[^.;]{0,20}\bdiscouraged\b", cell, re.IGNORECASE):
        return None

    def about_the_manuscript(m: re.Match) -> bool:
        """Not the length of an abstract, a title or the keywords."""
        before = re.split("[;；。]", cell[:m.start()])[-1][-40:]
        return not _NOT_THE_MANUSCRIPT.search(before + " " + cell[m.end():m.end() + 15])

    worded = [m for m in
              re.finditer(r"([\d,]*\d)\s*(?:\([^)]{0,15}\)\s*)?(?:\+|-|–|\s|)?\s*words?\b", cell, re.IGNORECASE)
              if about_the_manuscript(m)]
    # "No limit" beats the figures that follow it. After the figure it is about
    # something else ("... No limit is stated for Book Reviews").
    no_limit = _NO_LENGTH_LIMIT.search(cell)
    if no_limit and not (worded and worded[0].start() < no_limit.start()):
        return None

    # When any figure is labelled as words, unlabelled ones count only if they
    # continue the list with a thousands comma ("Reports 4,000 words; research
    # articles 7,000"). Beside a figure in Chinese characters none does, and a
    # cell with only such figures is for extract_character_limit().
    unlabelled = [] if _CHARACTER_FIGURE.search(cell) else [
        m for m in re.finditer(r"(?<![\d,.])(\d{1,3}(?:,\d{3})+|\d+)(?!,?\d)", cell)
        if ("," in m.group(1) if worded else not re.fullmatch(r"(?:19|20)\d\d", m.group(1)))
        and not _OTHER_UNIT.match(cell, m.end()) and about_the_manuscript(m)]

    # A figure stated only for a commentary, a brief report or a book review
    # says nothing about an article.
    figures = [m for m in worded + unlabelled
               if not _SHORT_FORM.match(re.split(r"[;.]\s", cell[:m.start()])[-1])]

    # The HIGHEST figure, not the first: the row feeds a constraint that
    # eliminates, so it reads as the journal's own ceiling. Theory & Psychology
    # says "5,000-8,000 standard; up to 10,000 permitted"; reading 5,000 threw
    # out papers the journal explicitly accepts.
    value = max((int(m.group(1).replace(",", "")) for m in figures), default=0)
    # Below this no figure in the corpus is a full article's word limit.
    return value if value >= MIN_PLAUSIBLE_WORD_LIMIT else None


# The smallest number read as a manuscript word limit. Anything lower is
# treated as unknown rather than eliminating every realistic manuscript.
MIN_PLAUSIBLE_WORD_LIMIT = 1500


# "$90" and "US$90", but not "NT$2,000" or "HK$500": the figure is compared with
# a budget in US dollars.
USD_AMOUNT = r"(?:(?<![A-Za-z])|(?<=US))\$\s*([\d,]+)"


def _extract_listed_apc(content: str) -> Optional[int]:
    """Find the listed OA APC (the price an author pays if they choose OA).

    For hybrid journals this is the OA-path cost; for full-OA journals this
    is the only price. Subscription-only journals have no listed APC.
    """
    oa_section = _extract_subsection(content, "Open Access")
    text = oa_section or content
    pattern = re.search(r"APC.*?" + USD_AMOUNT, text, re.IGNORECASE)
    if not pattern:
        return None
    try:
        return int(pattern.group(1).replace(",", ""))
    except ValueError:
        return None


def _detect_subscription_path(content: str) -> bool:
    """True if the journal offers a $0 subscription submission path.

    Recognized phrasings:
      "Subscription submission cost | $0"
      "subscription publishing model, no APC charges apply"
      "Model | Subscription" / "Model | Hybrid"
    """
    oa_section = _extract_subsection(content, "Open Access")
    text = oa_section or content
    return bool(
        re.search(
            r"(subscription[^|]*\|\s*\$?\s*0\b"
            r"|subscription[^.]*no APC"
            r"|\bModel\b[^|]*\|\s*Subscription\b"
            r"|\bModel\b[^|]*\|\s*Hybrid\b)",
            text,
            re.IGNORECASE,
        )
    )


def _detect_oa_model(content: str, has_subscription_path: bool) -> str:
    """Classify the journal's OA model.

    Returns: "subscription" / "hybrid" / "full_oa" / "unknown"
    """
    oa_section = _extract_subsection(content, "Open Access") or content
    if re.search(r"\bModel\b[^|]*\|\s*Full OA", oa_section, re.IGNORECASE):
        return "full_oa"
    if re.search(r"\bModel\b[^|]*\|\s*Hybrid", oa_section, re.IGNORECASE):
        return "hybrid"
    if re.search(r"\bModel\b[^|]*\|\s*Subscription", oa_section, re.IGNORECASE):
        return "subscription"
    # Heuristic fallback when explicit Model row is missing
    if has_subscription_path:
        return "hybrid"
    return "unknown"


def effective_apc(journal: dict, oa_required: bool) -> Optional[int]:
    """Compute the price the user would actually pay given their OA preference.

    - subscription journals: $0 (regardless of oa_required, but flagged elsewhere)
    - hybrid + oa_required=False: $0 via subscription path
    - hybrid + oa_required=True: listed OA APC (must pay)
    - full_oa: listed APC regardless
    """
    model = journal.get("oa_model", "unknown")
    listed = journal.get("apc_usd_oa")
    sub = journal.get("apc_usd_subscription")

    if model == "subscription":
        return 0
    if model == "hybrid":
        return 0 if not oa_required else listed
    if model == "full_oa":
        return listed
    # Unknown model: be conservative — if subscription path exists, use it
    if sub is not None and not oa_required:
        return sub
    return listed


def _detect_ai_permission_gate(content: str) -> Optional[bool]:
    """Does the AI Policy require explicit permission? None = couldn't determine.

    Must read the "Explicit permission gate?" answer cell specifically, not
    search the whole section for that phrase — the TEMPLATE's own row label is
    "**Explicit permission gate?**", so a whole-section search matches on every
    journal's label text regardless of its actual Yes/No answer (verified:
    399/399 curated files tripped the old heuristic to True; only 2 actually
    answer Yes). Mirrors query_journals.py's/similar_journals.py's parsing.
    """
    ai_section = _extract_subsection(content, "AI Policy")
    if not ai_section:
        return None
    match = re.search(
        r"\|\s*\*\*Explicit permission gate\??\*\*\s*\|\s*([^|]+)",
        ai_section, re.IGNORECASE,
    )
    if match:
        value = match.group(1).strip().lower()
        if value.startswith("yes"):
            return True
        if value.startswith("no"):
            return False
    return None


def _extract_irb_strictness(content: str) -> Optional[str]:
    """Returns 'hard', 'soft', 'flexible', or None."""
    section = _extract_subsection(content, "Practical Concerns")
    if not section:
        return None
    if re.search(r"IRB.*hard", section, re.IGNORECASE):
        return "hard"
    if re.search(r"IRB.*soft", section, re.IGNORECASE):
        return "soft"
    if re.search(r"IRB.*flexible", section, re.IGNORECASE):
        return "flexible"
    return None


def _extract_top_topics(content: str) -> list[tuple[str, int]]:
    """Extract (topic, count) tuples from Subject Density > Top Topics."""
    section = _extract_subsection(content, "Top Topics")
    if not section:
        return []
    topics: list[tuple[str, int]] = []
    for line in section.splitlines():
        match = re.match(r"\|\s*([^|]+?)\s*\|\s*([\d,]+)\s*\|", line)
        if match:
            topic = match.group(1).strip()
            try:
                count = int(match.group(2).replace(",", ""))
                if topic and not topic.startswith("-") and topic.lower() != "topic":
                    topics.append((topic, count))
            except ValueError:
                continue
    return topics


# The count cell of a row that names a sourced topic but gives no count. Only
# these two spellings: a cell like "*(community estimate)*" marks an invented
# topic, which is not evidence and must stay out.
_NAME_ONLY_COUNT = re.compile(r"^(n/?a\b|not stated\b)", re.I)
# Placeholder rows that sit in the topic column but are not topics.
_NOT_A_TOPIC = re.compile(r"^(\*|\(|not (tabulated|available)\b|topic\b)", re.I)


# "15 of 47": the topic is on 15 of the 47 articles that were read.
_N_OF_M = re.compile(r"([\d,]+)\s+of\s+([\d,]+)\b", re.I)


def _extract_topic_shares(content: str) -> list[tuple[str, int, int]]:
    """(topic, articles, articles read) from Top Topics rows with an "N of M"
    cell in any column after the topic."""
    shares: list[tuple[str, int, int]] = []
    for line in (_extract_subsection(content, "Top Topics") or "").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if _NOT_A_TOPIC.match(cells[0]):
            continue
        found = next(filter(None, map(_N_OF_M.match, cells[1:])), None)
        if found:
            count, total = (int(g.replace(",", "")) for g in found.groups())
            if 0 < count <= total:
                shares.append((cells[0], count, total))
    return shares


def _extract_topic_names(content: str) -> list[str]:
    """Topic names from Subject Density > Top Topics whose count is blank by
    design ('n/a (name only)', 'not stated'). Such a row may still state its
    size as "N of M" in another column; score_topic_density() then uses that.

    Added 2026-11-25. Entries written while OpenAlex was out of quota list the
    venue's topics by name with no count. _extract_top_topics() needs a count,
    so those tables were read as 'no topic data' and the venue's relevance to
    any paper became unknown. That is not neutral: an unrelated venue with an
    unknown topic dimension ranked above related ones on the dimensions every
    venue passes (see compute_score()). The names are evidence of what the
    venue publishes; this keeps them.
    """
    section = _extract_subsection(content, "Top Topics")
    if not section:
        return []
    names: list[str] = []
    for line in section.splitlines():
        match = re.match(r"\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|", line)
        if not match:
            continue
        topic, cell = match.group(1).strip(), match.group(2).strip()
        if topic.startswith("-") or _NOT_A_TOPIC.match(topic):
            continue
        if _NAME_ONLY_COUNT.match(cell):
            names.append(topic)
    return names


def _extract_methodology_scores(content: str) -> dict[str, int]:
    """Extract methodology receptiveness scores (0-5)."""
    section = _extract_subsection(content, "Methodological Preferences")
    if not section:
        return {}
    scores: dict[str, int] = {}
    for line in section.splitlines():
        match = re.match(r"\|\s*([^|]+?)\s*\|\s*([0-5])\s*\|", line)
        if match:
            method = match.group(1).strip().lower()
            try:
                scores[method] = int(match.group(2))
            except ValueError:
                continue
    return scores


def _extract_sensitive_topics(content: str) -> dict[str, str]:
    """Extract sensitive topic receptiveness labels."""
    section = _extract_subsection(content, "Sensitive Topics")
    if not section:
        return {}
    topics: dict[str, str] = {}
    for line in section.splitlines():
        # Format: | Topic | Receptiveness | Evidence |
        match = re.match(r"\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line)
        if match:
            topic = match.group(1).strip().lower()
            receptiveness = match.group(2).strip().lower()
            if topic and receptiveness and topic != "topic category" and not re.fullmatch(r"-+", topic):
                topics[topic] = receptiveness
    return topics


def _extract_first_person_score(content: str) -> Optional[int]:
    """Extract first-person voice acceptance score (0-5)."""
    section = _extract_subsection(content, "Voice & Style")
    if not section:
        return None
    match = re.search(r"First-person.*?\|\s*([0-5])", section, re.IGNORECASE)
    if match:
        try:
            return int(match.group(1))
        except ValueError:
            pass
    return None


def _extract_review_time(content: str) -> Optional[float]:
    """Extract typical time-to-acceptance in months."""
    section = _extract_subsection(content, "Review Cycle Time")
    if not section:
        return None
    # Look for "Time to acceptance" row
    match = re.search(
        r"Time to acceptance.*?\|\s*([^|]+)\|",
        section, re.IGNORECASE
    )
    if not match:
        return None
    return review_time_from_cell(match.group(1))


def review_time_from_cell(cell: str) -> Optional[float]:
    """Months from a "Time to acceptance" cell, or None. query_journals.py
    reads the same cell through this function."""
    text = cell.strip().lower()
    if re.match(r"\W*(?:blank|none\b|no\b|n/a|not |unknown)", text):
        return None
    # Only a number that carries its own unit is a duration. The first bare
    # number in the cell was often a sample size ("n = 3", "n=2,779"), which
    # turned a 245-day median into "2 months" (2026-12-13: 48 entries read
    # under one month).
    num_match = re.search(r"(\d+(?:\.\d+)?)\s*(months?|mo\b|weeks?|wks?\b|days?)", text)
    if not num_match:
        return None
    try:
        n = float(num_match.group(1))
    except ValueError:
        return None
    unit = num_match.group(2)
    if unit.startswith("w"):
        n = n / 4.345  # weeks -> months
    elif unit.startswith("d"):
        n = n / 30.44  # days -> months
    return n


def _extract_subsection(content: str, name: str) -> Optional[str]:
    """Extract content under an H2 or H3 section by name.

    Matches headings with a trailing suffix too, e.g. "### Top Topics
    (last 5 years)" for a lookup of "Top Topics" — TEMPLATE.md's actual
    convention includes such suffixes on several headings.
    """
    pattern = re.compile(
        rf"^#{{2,3}} +{re.escape(name)}\b[^\n]*\n(.*?)(?=^#{{2,3}} +|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(content)
    return match.group(1) if match else None


def extract_h2_block(content: str, name: str) -> str:
    """Whole ## section incl. its ### children, stopping only at the next ##
    heading — unlike _extract_subsection() (which stops at the next ## OR
    ### and is meant for pulling one named subsection), this is for pulling
    an entire top-level block intact, e.g. all of Soft Metadata's children.

    Single canonical implementation — previously duplicated ad hoc in
    demo/backend/main.py as `_extract_h2_section`.
    """
    match = re.search(
        rf"^## +{re.escape(name)}\b[^\n]*\n(.*?)(?=^## +|\Z)",
        content, re.MULTILINE | re.DOTALL,
    )
    return match.group(1).strip() if match else ""


# User-facing tier labels. Defined once here; every other module imports these
# constants instead of repeating the literals. Until 2026-11-24 they were
# "Tier 1 (evidence-backed)" and "Tier 2 (community estimate)"; those names
# implied a human check that never happened, so they were renamed (scoring is
# unchanged). The JCDL 2026 paper (tag jcdl2026) still uses the old names.
TIER_SOURCED = "Sourced"
TIER_ESTIMATED = "Estimated"
TIER_AI_RESEARCHED = "AI-Researched"
TIER_SKELETON = "Skeleton"

# What a first-hand human report looks like in an entry: the exact markers the
# contribution skill (journal-atlas-contribute) writes. None of the tiers above
# means a person verified anything; this is the only thing that does.
FIRST_HAND_MARKERS = (
    re.compile(r"personal experience\s+(?:19|20)\d\d", re.IGNORECASE),
    re.compile(r"contributed by\s+@\w", re.IGNORECASE),
    re.compile(r"confirmed by personal experience", re.IGNORECASE),
)


# The structured section, one line per reporter (TEMPLATE.md, "### First-hand
# reports"). `via` says how the report reached the Atlas: the reporter wrote it
# here themself ("contributor"), or it is quoted from a submission log the
# author keeps in public ("public log <URL>"). Both are first-hand; nobody here
# has checked either, so they are counted apart, not ranked.
FIRST_HAND_ITEM = re.compile(r"^-\s*year:\s*(?:19|20)\d\d\b", re.IGNORECASE)
VIA_CONTRIBUTOR = "contributor"
VIA_PUBLIC_LOG = re.compile(r"public log\s+https?://\S+", re.IGNORECASE)


def first_hand_lines(content: str) -> list[str]:
    """Every list line under ### First-hand reports, well-formed or not."""
    section = _extract_subsection(content, "First-hand reports") or ""
    return [line for line in section.splitlines() if re.match(r"^\s*[-*+]\s", line)]


def report_fields(line: str) -> dict[str, str]:
    """'- year: 2026 | role: author | ...' -> {'year': '2026', 'role': 'author', ...}."""
    fields = {}
    for part in line.lstrip("-*+ ").split("|"):
        key, sep, value = part.partition(":")
        if sep:
            fields[key.strip().lower()] = value.strip()
    return fields


def reporter_key(value: str) -> str:
    """The same person compares equal across case, '@' and spacing."""
    return re.sub(r"\s+", " ", value.strip().lstrip("@").casefold())


def first_hand_items(content: str) -> list[dict[str, str]]:
    """The well-formed report lines, as field dicts with 'reporter' normalised."""
    items = []
    for line in first_hand_lines(content):
        if FIRST_HAND_ITEM.match(line):
            fields = report_fields(line)
            if fields.get("reporter"):
                fields["reporter"] = reporter_key(fields["reporter"])
            items.append(fields)
    return items


def via_kind(value: str | None) -> str | None:
    """'contributor', 'public_log', or None for a missing or malformed via."""
    value = (value or "").strip()
    if value.lower() == VIA_CONTRIBUTOR:
        return "contributor"
    if VIA_PUBLIC_LOG.fullmatch(value):
        return "public_log"
    return None


def first_hand_kinds(content: str) -> set[str]:
    """How the entry's first-hand reports reached the Atlas: a subset of
    {'contributor', 'public_log'}. The older free-text markers count as
    'contributor': the contribution skill writes them for the person it is
    interviewing."""
    kinds = {via_kind(item.get("via")) for item in first_hand_items(content)} - {None}
    if any(m.search(content) for m in FIRST_HAND_MARKERS):
        kinds.add("contributor")
    return kinds


def has_first_hand_report(content: str) -> bool:
    """True if the entry carries a first-hand report, from a contributor or
    quoted from an author's public submission log."""
    return bool(first_hand_kinds(content))


def detect_tier(content: str) -> str:
    """Tier label from Soft Metadata's banner — see CONSUMPTION_CONTRACT.md's
    table for the full rationale. Estimated -> [!WARNING], AI-Researched ->
    [!NOTE] + "AI-Researched" text, Skeleton -> [!NOTE] alone (0 entries in
    the corpus today, kept for completeness), no banner -> Sourced.

    Single canonical implementation — previously duplicated ad hoc in
    demo/backend/main.py; import it from here instead of redefining it, so a
    future fix doesn't have to land in two places to actually take effect.
    """
    banner = (_extract_subsection(content, "Soft Metadata") or "")[:400]
    if "[!WARNING]" in banner:
        return TIER_ESTIMATED
    if "AI-Researched" in banner:
        return TIER_AI_RESEARCHED
    if "[!NOTE]" in banner:
        return TIER_SKELETON
    return TIER_SOURCED


# Disputed-claim marker, per docs/GOVERNANCE.md §4. Deliberately a distinct
# admonition type from the tier banners ([!WARNING] / [!NOTE]) so a dispute
# can sit on top of ANY tier without the two being confusable: a dispute is
# about one claim's accuracy, not about which method gathered the evidence.
#
#   > [!CAUTION]
#   > **Disputed** — Soft Metadata > Reviewer Pool Characteristics. See #42.
#
DISPUTED_PATTERN = re.compile(
    r">\s*\[!CAUTION\]\s*\n>\s*\*\*Disputed\*\*\s*(?:—|-|:)?\s*([^\n]*)",
    re.MULTILINE,
)


def detect_disputes(content: str) -> list[str]:
    """Open disputes on this entry — one string per marker, describing which
    field(s) are contested. Empty list = nothing disputed.

    A disputed claim must never be presented as confidently as an
    undisputed one; callers surfacing tier information are expected to
    surface this alongside it.
    """
    return [m.group(1).strip() for m in DISPUTED_PATTERN.finditer(content)]


# ---------- Submission language ----------
#
# The entry stores one fact, Identity > Submission Languages: the languages in
# which the venue accepts full manuscripts. The class is derived here and never
# written into an entry, so the two cannot disagree. The classes are neutral
# groups by accepted language, not a ranking (maintainer, 2026-12-21).

LANG_ENGLISH_ONLY = "english-only"
LANG_ENGLISH_AND_OTHER = "english-and-other"
LANG_NON_ENGLISH = "non-english"
LANG_UNVERIFIED = "unverified"
LANGUAGE_CLASSES = (LANG_ENGLISH_ONLY, LANG_ENGLISH_AND_OTHER, LANG_NON_ENGLISH, LANG_UNVERIFIED)
LANGUAGE_CLASS_LABELS = {
    LANG_ENGLISH_ONLY: "English only",
    LANG_ENGLISH_AND_OTHER: "English and other languages",
    LANG_NON_ENGLISH: "Non-English",
    LANG_UNVERIFIED: "Not verified",
}
LANGUAGE_UNVERIFIED_NOTE = "submission language not verified"

MULTILINGUAL_CHOICES = ("include", "last", "exclude")

# English name -> ISO 639 code. A closed list, so that a typo or a sentence in
# the cell fails validation instead of silently becoming a language nobody
# writes in. Add a name here when a venue needs it.
LANGUAGE_CODES = {
    "Afrikaans": "af", "Albanian": "sq", "Amharic": "am", "Arabic": "ar", "Armenian": "hy",
    "Azerbaijani": "az", "Basque": "eu", "Belarusian": "be", "Bengali": "bn", "Bosnian": "bs",
    "Bulgarian": "bg", "Burmese": "my", "Catalan": "ca", "Chinese": "zh", "Croatian": "hr",
    "Czech": "cs", "Danish": "da", "Dutch": "nl", "English": "en", "Estonian": "et",
    "Filipino": "fil", "Finnish": "fi", "French": "fr", "Galician": "gl", "Georgian": "ka",
    "German": "de", "Greek": "el", "Hebrew": "he", "Hindi": "hi", "Hungarian": "hu",
    "Icelandic": "is", "Indonesian": "id", "Irish": "ga", "Italian": "it", "Japanese": "ja",
    "Kazakh": "kk", "Khmer": "km", "Korean": "ko", "Lao": "lo", "Latin": "la", "Latvian": "lv",
    "Lithuanian": "lt", "Macedonian": "mk", "Malay": "ms", "Maltese": "mt", "Mongolian": "mn",
    "Nepali": "ne", "Norwegian": "no", "Persian": "fa", "Polish": "pl", "Portuguese": "pt",
    "Romanian": "ro", "Russian": "ru", "Serbian": "sr", "Sinhala": "si", "Slovak": "sk",
    "Slovenian": "sl", "Spanish": "es", "Swahili": "sw", "Swedish": "sv", "Tamil": "ta",
    "Thai": "th", "Turkish": "tr", "Ukrainian": "uk", "Urdu": "ur", "Uzbek": "uz",
    "Vietnamese": "vi", "Welsh": "cy",
}
_LANGUAGE_BY_KEY = {name.casefold(): name for name in LANGUAGE_CODES}
_LANGUAGE_BY_KEY.update({code: name for name, code in LANGUAGE_CODES.items()})
# Other names a person (or the demo's extraction model) may use for their own
# manuscript. Not accepted in entries, which use the English name above.
_LANGUAGE_BY_KEY.update({
    "mandarin": "Chinese", "中文": "Chinese", "華文": "Chinese",
    "繁體中文": "Chinese", "簡體中文": "Chinese", "简体中文": "Chinese", "英文": "English",
    "日文": "Japanese", "日本語": "Japanese", "한국어": "Korean", "farsi": "Persian",
})
# "Chinese (Traditional)", "Portuguese (Brazilian)": a variety, capitalised.
# "English (abstract only)" does not fit, on purpose.
_LANGUAGE_ITEM = re.compile(r"^([A-Z][a-z]+)(?: \(([A-Z][\w'-]*(?: [A-Z][\w'-]*)*)\))?$")
_NOT_A_VARIETY = re.compile(r"abstract|summar|title|keyword|only", re.IGNORECASE)
_LANGUAGE_ROW = re.compile(r"^\|\s*\*\*Submission Languages\*\*\s*\|([^|\n]*)", re.MULTILINE)
_LANGUAGE_NO_VALUE = re.compile(
    r"^[\W_]*(?:$|pending\b|blank\b|unknown\b|tbd\b|n/a\b|fill manually\b|none stated\b|"
    r"not (?:verified|stated|found|available|recorded|checked|given|specified|reported)\b)",
    re.IGNORECASE)


def _drop_source_notes(cell: str) -> str:
    """The cell without its "([source](URL), read YYYY-MM-DD)" groups. Only a
    parenthesis that holds a link or a read date is dropped; what stands before
    and after it is kept, so nothing the entry states is lost."""
    text = re.sub(r"\[([^\]]*)\]\((?:[^()\s]|\([^()\s]*\))*\)", "\x00\\1\x00", cell)
    text = re.sub(r"https?://[^\s()]+", "\x00", text)
    out, i = "", 0
    while i < len(text):
        if text[i] != "(":
            out += text[i]
            i += 1
            continue
        depth, j = 0, i
        while j < len(text):
            depth += (text[j] == "(") - (text[j] == ")")
            j += 1
            if depth == 0:
                break
        group = text[i:j]
        if "\x00" not in group and not re.search(r"\bread \d{4}", group):
            out += group
        i = j
    return re.sub(r"\s+", " ", out.replace("\x00", "")).strip()


def parse_submission_languages(cell: str) -> Optional[list[str]]:
    """Languages named in a Submission Languages cell, in order; None when the
    cell records no value. Raises ValueError when it says something that is not
    a comma-separated list of languages (validate_structure.py reports it)."""
    if re.fullmatch(r"\s*\*\(.*\)\*\s*", cell):  # the template's own placeholder
        return None
    value = _drop_source_notes(cell)
    if _LANGUAGE_NO_VALUE.match(value):
        return None
    languages: list[str] = []
    for item in (part.strip() for part in value.split(",")):
        m = _LANGUAGE_ITEM.match(item)
        if not m or m.group(1) not in LANGUAGE_CODES or _NOT_A_VARIETY.search(m.group(2) or ""):
            raise ValueError(f"cannot read {item!r} as a language")
        if item not in languages:
            languages.append(item)
    return languages


def submission_languages_cell(content: str) -> Optional[str]:
    """The raw Submission Languages cell from the Identity table, or None."""
    m = _LANGUAGE_ROW.search(extract_h2_block(content, "Identity"))
    return m.group(1).strip() if m else None


def submission_languages(content: str) -> Optional[list[str]]:
    """Languages an entry says the venue accepts full manuscripts in, or None
    when that is not verified. An unreadable cell is None too: the validator
    rejects it, and until it is fixed it must not eliminate anything."""
    cell = submission_languages_cell(content)
    if cell is None:
        return None
    try:
        return parse_submission_languages(cell)
    except ValueError:
        return None


def english_share(content: str) -> Optional[str]:
    """The optional English Share of Research Articles row without its source
    note ("20 of 47 (43%), 2021–2025, counted from ..."), or None; also None for
    a venue that takes only English. Information for the reader, never scored."""
    if language_class(submission_languages(content)) == LANG_ENGLISH_ONLY:
        return None
    m = re.search(r"^\|\s*\*\*English Share of Research Articles\*\*\s*\|([^|\n]*)",
                  extract_h2_block(content, "Identity"), re.MULTILINE)
    if not m or re.fullmatch(r"\s*\*?\(.*\)\*?\s*", m.group(1)):
        return None
    return _drop_source_notes(m.group(1)) or None


def base_language(name: str) -> str:
    """"Chinese (Traditional)", "Traditional Chinese", "zh-TW" -> "Chinese".
    Varieties are matched together: an author can convert between them. An
    unknown name comes back trimmed, and matches only itself."""
    text = re.sub(r"\s*[(（].*$", "", name).strip()
    key = text.casefold()
    if key in _LANGUAGE_BY_KEY:
        return _LANGUAGE_BY_KEY[key]
    code = re.match(r"^([a-z]{2,3})[-_]\w+", key)
    if code and code.group(1) in _LANGUAGE_BY_KEY:
        return _LANGUAGE_BY_KEY[code.group(1)]
    last = key.split()[-1] if key else ""
    return _LANGUAGE_BY_KEY.get(last, text) if len(last) > 2 else text


def language_code(name: str) -> Optional[str]:
    """BCP 47 code of a language as an entry writes it, for localised names."""
    script = {"Chinese (Traditional)": "zh-Hant", "Chinese (Simplified)": "zh-Hans"}
    return script.get(name) or LANGUAGE_CODES.get(base_language(name))


def language_class(languages: Optional[list[str]]) -> str:
    """The class of a venue, derived from its Submission Languages."""
    if not languages:
        return LANG_UNVERIFIED
    bases = {base_language(name) for name in languages}
    if bases == {"English"}:
        return LANG_ENGLISH_ONLY
    return LANG_ENGLISH_AND_OTHER if "English" in bases else LANG_NON_ENGLISH


def describe_languages(languages: Optional[list[str]]) -> str:
    """"English and other languages: English, French" / "Not verified"."""
    label = LANGUAGE_CLASS_LABELS[language_class(languages)]
    return f"{label}: {', '.join(languages)}" if languages else label


def language_exclusion(paper: "Paper", journal: dict[str, Any]) -> Optional[tuple[str, str]]:
    """(kind, reason) when the venue is left out for language, else None.

    kind is "language" (it accepts none of the paper's languages) or
    "preference" (the user asked to leave out venues that take English and
    other languages). A venue whose languages are not verified is never left
    out.
    """
    languages = journal.get("submission_languages")
    if not languages:
        return None
    if not ({base_language(name) for name in languages}
            & {base_language(name) for name in paper.manuscript_languages}):
        return "language", (f"takes manuscripts in {', '.join(languages)}; "
                            f"paper can be in {', '.join(paper.manuscript_languages)}")
    if paper.multilingual_venues == "exclude" and language_class(languages) == LANG_ENGLISH_AND_OTHER:
        return "preference", (f"accepts English and other languages ({', '.join(languages)}); "
                              "user asked to leave such venues out")
    return None


TOPIC_MATCH, TOPIC_NONE, TOPIC_NO_DATA = "match", "none", "no-data"
TOPIC_BASIS_NOTES = {
    TOPIC_MATCH: "matches the paper",
    TOPIC_NONE: "none; the entry's listed topics do not match, so it is listed on other criteria",
    TOPIC_NO_DATA: "unknown; the entry has no topic data, so it is listed on other criteria",
}


def topic_basis(paper: "Paper", js: "JournalScore") -> Optional[str]:
    """Whether the venue is listed for its topics: "match", "none" (its topic
    table matches none of the paper's topics) or "no-data" (no topic table).
    None when the paper names no topics or the venue was not scored. Read off
    score_topic_density()'s result, so it cannot disagree with the score."""
    if not paper.topics or "topic_density" not in js.dimension_scores:
        return None
    density = js.dimension_scores["topic_density"]
    if density is None:
        return TOPIC_NO_DATA
    return TOPIC_MATCH if density > 0 else TOPIC_NONE


def ranking_key(paper: "Paper", js: "JournalScore") -> tuple[bool, bool, float]:
    """Sort key for passing venues: score, with two exceptions.

    multilingual_venues "last" moves venues taking English and other languages
    behind the rest. And a venue whose topic table matches at least one of the
    paper's topics comes before every venue without a match: compute_score()
    lets the latter reach 50 on its other dimensions, and a weak match can end
    below that (docs/status/TOPIC_SHARE_2026-12.md). Venues with no topic table
    stay among those without a match, by score. Scores are not changed.
    """
    return (paper.multilingual_venues == "last" and js.language_class == LANG_ENGLISH_AND_OTHER,
            topic_basis(paper, js) != TOPIC_MATCH,
            -js.score)


def language_left_out(results: list["JournalScore"]) -> dict[str, Any]:
    """How many venues were left out for language, so they never vanish
    silently: {"count", "groups": [{"kind", "languages", "count"}], "note"}."""
    groups: dict[tuple[str, tuple[str, ...]], int] = {}
    for r in results:
        if not r.language_exclusion:
            continue
        bases: tuple[str, ...] = ()
        if r.language_exclusion == "language":
            bases = tuple(sorted({base_language(name) for name in r.submission_languages or []}))
        key = (r.language_exclusion, bases)
        groups[key] = groups.get(key, 0) + 1
    ordered = sorted(groups.items(), key=lambda kv: (kv[0][0], -kv[1], kv[0][1]))
    parts = []
    for (kind, bases), n in ordered:
        s = "s" if n == 1 else ""
        # Not "accept only": some venues name one language and say nothing of others.
        parts.append(f"{n} more take{s} manuscripts in {' or '.join(bases)}, with no mention of "
                     "the language you would submit in" if kind == "language" else
                     f"{n} more accept{s} English and other languages, left out as you asked")
    return {
        "count": sum(groups.values()),
        "groups": [{"kind": kind, "languages": list(bases), "count": n} for (kind, bases), n in ordered],
        "note": "; ".join(parts) or None,
    }


# ---------- Hard constraint checks ----------


def check_length(paper: Paper, journal: dict[str, Any]) -> tuple[Optional[str], Optional[str]]:
    """(elimination reason, note), each None when there is nothing to say.

    Words are compared with a limit in words and Chinese characters with a
    limit in characters, never one with the other: any conversion factor would
    be invented. A paper's length is in characters when `character_count` gives
    it, or when Chinese is its only manuscript language, because `word_count`
    is then a count of 字. A limit that cannot be compared eliminates nothing;
    the note says so.
    """
    languages = {base_language(name) for name in paper.manuscript_languages}
    chinese_only = languages == {"Chinese"}
    words = None if chinese_only else paper.word_count
    characters = paper.character_count or (paper.word_count if chinese_only else None)
    if "Chinese" not in languages:
        characters = None
    word_limit, character_limit = journal.get("word_limit"), journal.get("character_limit")

    over_words = over_characters = None
    if words and word_limit and words > word_limit:
        over_words = f"word_limit too low ({word_limit:,} < paper {words:,})"
    if characters and character_limit and characters > character_limit:
        over_characters = (f"length limit too low ({format_characters(character_limit)} < "
                           f"paper {characters:,})")

    if over_words or over_characters:
        # Ruled out only when the paper is too long in every language it could
        # be submitted in there.
        accepted = {base_language(name) for name in journal.get("submission_languages") or languages}
        usable = languages & accepted
        if over_words and character_limit and "Chinese" in usable and not over_characters:
            return None, (f"over the limit in words ({word_limit:,}); the limit for a manuscript in "
                          f"Chinese is {format_characters(character_limit)}")
        if over_characters and usable - {"Chinese"} and not over_words:
            return None, f"over the limit for a manuscript in Chinese ({format_characters(character_limit)})"
        return over_words or over_characters, None

    if words and character_limit and not word_limit and not characters:
        return None, (f"length limit is {format_characters(character_limit)} for manuscripts in Chinese; "
                      "not compared with a count in words")
    if characters and word_limit and not character_limit:
        return None, f"length limit is {word_limit:,} words; not compared with a count in characters"
    return None, None


def check_hard_constraints(paper: Paper, journal: dict[str, Any]) -> Optional[str]:
    """Return elimination reason if hard constraint fails, else None."""
    if journal.get("publication_status") == CEASED:
        note = journal.get("publication_status_note")
        return "no longer published" + (f": {note}" if note else "")

    # Next, so that every venue in another language is counted as such by
    # language_left_out(), whatever else it would have failed on.
    excluded = language_exclusion(paper, journal)
    if excluded:
        return excluded[1]

    too_long = check_length(paper, journal)[0]
    if too_long:
        return too_long

    if paper.apc_budget is not None:
        eff_apc = effective_apc(journal, paper.oa_required)
        if eff_apc is not None and eff_apc > paper.apc_budget:
            reason = f"APC ${eff_apc:,} exceeds budget ${paper.apc_budget:,}"
            if paper.oa_required and journal.get("oa_model") == "hybrid":
                reason += " (hybrid OA path required — subscription path unavailable per user preference)"
            return reason

    if paper.ai_usage and journal.get("has_ai_permission_gate"):
        return "AI policy requires explicit permission (user did not indicate willingness to email ahead)"

    # `is False`, not falsiness: None means "not stated", and treating that as
    # "no IRB" eliminated 33 journals — including TOCHI, IJHCS and Human-
    # Computer Interaction — for a purely theoretical paper that never raised
    # the question. The user never sees an eliminated venue, so it cannot be
    # overruled. Unknown must not eliminate.
    if paper.irb is False and journal.get("irb_strictness") == "hard":
        return "IRB hard requirement; paper has no IRB"

    return None


# ---------- Scoring ----------


def topic_match_score(count: float, total: float) -> float:
    """0-100 for a matched topic on `count` of the venue's `total` articles.

    Full marks when the topic makes up a tenth of the articles, or reaches 500
    articles whatever the share; less in proportion. The fewer articles the
    table covers, the closer the share result stays to the neutral 50, so 5 of
    10 scores 58 and 250 of 500 scores 95.
    """
    if total <= 0:
        return NAME_ONLY_TOPIC_MATCH
    by_share = 100.0 * min(1.0, count / total / TOPIC_FULL_SHARE)
    by_share = ((total * by_share + TOPIC_PRIOR_ARTICLES * NAME_ONLY_TOPIC_MATCH)
                / (total + TOPIC_PRIOR_ARTICLES))
    return max(by_share, 100.0 * min(1.0, count / TOPIC_FULL_COUNT))


def score_topic_density(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 topic overlap, or None when there is nothing to compare.

    The mean over the paper's topics of topic_match_score() for the best
    matching row of the venue's Top Topics table; a topic with no match is 0.
    Until 2026-12-22 a match scored count x 2: 85% of all rows had full marks,
    and a venue whose largest topic has under 50 articles could never get them.

    `total` is M where a row says "N of M", and the sum of the table's counts
    otherwise. The sum is used rather than the entry's Total Works because
    works cover all years while many tables cover five, and because every
    counted table has one. It leaves out topics below the table's cut, so the
    shares of a very broad venue are overstated. A name without any number
    scores the neutral 50.

    None, not a neutral 50, when there is no topic table: a neutral would rank
    an entry with no table above one whose real counts are a weak match, which
    rewards missing data. compute_score() handles a None dimension.
    """
    counted = journal.get("topics") or []
    shares = journal.get("topic_shares") or []
    named = journal.get("topic_names") or []
    if not paper.topics or not (counted or shares or named):
        return None

    # A row that states "N of M" is scored by that alone.
    stated = {topic for topic, _, _ in shares}
    listed = sum(count for _, count in counted)
    rows = [(topic, topic_match_score(count, total)) for topic, count, total in shares]
    rows += [(topic, topic_match_score(count, listed)) for topic, count in counted
             if topic not in stated]
    rows += [(topic, NAME_ONLY_TOPIC_MATCH) for topic in named if topic not in stated]

    def overlaps(a: str, b: str) -> bool:
        a, b = a.lower(), b.lower()
        return a in b or b in a

    # A paper topic that matches none of the listed topics scores 0; that is
    # evidence the venue's main topics do not include it.
    return sum(
        max((score for topic, score in rows if overlaps(paper_topic, topic)), default=0.0)
        for paper_topic in paper.topics
    ) / len(paper.topics)


def score_methodology(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 methodology receptiveness (0-5 in TEMPLATE), or None if unknown."""
    if not paper.methodology or not journal.get("methodology_scores"):
        return None
    for method_key, score in journal["methodology_scores"].items():
        if paper.methodology.lower() in method_key:
            return (score / 5.0) * 100
    # The entry has a methodology table but no row for this method: that is a
    # genuine absence of evidence about this method, not a middling rating.
    return None


def score_sensitive_topics(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 sensitive-topic tolerance, or None when it cannot be judged."""
    if not paper.sensitive_content:
        return 100.0  # Nothing sensitive to accommodate: a real full pass.
    if not journal.get("sensitive_topics"):
        # Previously 30.0, which punished entries for having an unfilled
        # table. Not knowing whether a journal tolerates a topic is not the
        # same as knowing it does not.
        return None
    total = 0.0
    for topic in paper.sensitive_content:
        receptiveness = "untested"
        for journal_topic, level in journal["sensitive_topics"].items():
            if topic.lower() in journal_topic or journal_topic in topic.lower():
                receptiveness = level
                break
        score_map = {
            "high": 100, "medium": 60, "low": 20, "untested": 30, "": 30,
        }
        total += score_map.get(receptiveness, 30)
    return total / len(paper.sensitive_content)


def score_voice(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 first-person acceptance, or None if the entry does not say.

    Unfilled for 59.6% of the corpus (2026-07-30), so a fabricated neutral
    here was one of the largest sources of invented score.
    """
    fp_score = journal.get("first_person_acceptance")
    return None if fp_score is None else (fp_score / 5.0) * 100


CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uac00-\ud7af]")


def _mentions_any(text: Optional[str], needles: list[str]) -> bool:
    if not text or not needles:
        return False
    lowered = text.lower()
    # Short needles match by accident in alphabetic text ("AI", "art"), but two
    # Chinese, Japanese or Korean characters are already a whole word.
    return any(n.lower() in lowered for n in needles
               if len(n) > 3 or (len(n) > 1 and CJK.search(n)))


def score_strategic(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 combining review speed with the hand-written Strategic Notes.

    Previously this read only review time, and only when the author was in a
    hurry, so it contributed nothing to most queries. Meanwhile the entries'
    Hard Blockers and Not Recommended For sections — the most human, least
    reproducible content in the knowledge base — went unused by every
    dimension.

    Each component contributes only when it has something to say, and the
    result is the mean of whatever spoke. None when nothing did.
    """
    parts: list[float] = []

    if paper.timeline_priority == "fast":
        review_time = journal.get("review_time_months")
        if review_time is not None:
            # 3 months or less → 100; 12 months → 0
            parts.append(max(0.0, min(100.0, 100 - (review_time - 3) * (100.0 / 9.0))))

    # A stated blocker or exclusion naming this paper's methodology or topic
    # is a strong negative — these are the entry author saying, in their own
    # words, who should not submit. The stronger of the two counts.
    signals = ([paper.methodology] if paper.methodology else []) + list(paper.topics)
    signals = [s for s in signals if s]
    if signals:
        # A restriction that does not name this paper says nothing about it, so
        # it adds nothing. Until 2026-12-22 it added 85 (blockers) or 80 (not
        # recommended for), and a venue scored higher for stating one.
        if _mentions_any(journal.get("hard_blockers"), signals):
            parts.append(0.0)
        elif _mentions_any(journal.get("not_recommended_for"), signals):
            parts.append(15.0)
        best = journal.get("best_suited_for")
        if best is not None:
            parts.append(100.0 if _mentions_any(best, signals) else 55.0)

    if not parts:
        return None
    return sum(parts) / len(parts)


QUALITATIVE_METHODS = (
    "autoethnograph", "qualitative", "ethnograph", "narrative", "phenomenolog",
    "grounded theory", "discourse", "interview", "case study", "arts-based",
    "performative", "participatory", "interpretive", "hermeneutic",
)
QUANTITATIVE_METHODS = (
    "quantitative", "experimental", "meta-analysis", "statistical", "survey",
    "psychometric", "computational", "modeling", "modelling", "rct",
)


NON_EMPIRICAL_METHODS = ("theoretical", "conceptual", "philosophical", "critical")


def _methodology_leaning(methodology: Optional[str]) -> Optional[str]:
    """'non-quantitative', 'quantitative', or None when unstated or unclear.

    Theoretical and conceptual work is grouped with qualitative rather than
    excluded. The recorded field names qualitative work specifically, but the
    friction it describes — reviewers reaching for quantitative standards —
    lands on a theory paper as the same "where is your data?" objection.
    Excluding theory papers also cost them this dimension entirely, and
    theoretical submissions are a substantial share of what this knowledge
    base is consulted about.
    """
    if not methodology:
        return None
    m = methodology.lower()
    # Quantitative first: "mixed methods" and similar hybrids read as
    # quantitative-compatible, and the qualitative list would otherwise claim
    # anything containing "qualitative".
    if any(k in m for k in QUANTITATIVE_METHODS):
        return "quantitative"
    if any(k in m for k in QUALITATIVE_METHODS + NON_EMPIRICAL_METHODS):
        return "non-quantitative"
    return None


def score_reviewer_pool(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 on how much friction this reviewer pool is likely to create for
    this paper's methodology, or None when that cannot be judged.

    Scored from the entry's "Quantitative mindset bias on qualitative work?"
    row, which is the one part of Reviewer Pool Characteristics that carries
    a comparable signal rather than prose. The reading is symmetric: a pool
    that judges by quantitative standards is friction for a qualitative
    manuscript and alignment for a quantitative one.

    Returns None in the cases where the field genuinely says nothing about
    this paper — no bias recorded, or a methodology the field does not speak
    to (theoretical work, or none given). The rest of the section stays prose
    for the human to read; compressing "dominant tradition" or "discourse
    community signals" into a number would be inventing precision.
    """
    bias = journal.get("quant_bias")
    if bias is None:
        return None
    leaning = _methodology_leaning(paper.methodology)
    if leaning is None:
        return None
    if leaning == "non-quantitative":
        return round((1.0 - bias) * 100, 1)
    return round(bias * 100, 1)


def compute_score(
    paper: Paper, journal: dict[str, Any], weights: dict[str, float]
) -> tuple[float, dict[str, Optional[float]]]:
    """Weighted score over the dimensions that actually have evidence.

    A dimension returning None is dropped and its weight redistributed across
    the rest, rather than contributing an invented neutral. Measured on this
    corpus (2026-07-30), the neutrals were most of the score for a typical
    entry: reviewer_pool was a constant 50 for all 399 with 0.15 of the
    weight, first-person acceptance is unrecorded for 59.6%, review time for
    56.6%, methodology scores for 33.6%. Candidates consequently clustered
    within a point or two of each other, because they were largely being
    scored on the same fabricated numbers.

    Use score_coverage() alongside the total: a score computed from one
    dimension is not the same claim as one computed from five, and the
    number alone cannot show the difference.
    """
    dims: dict[str, Optional[float]] = {
        "topic_density": score_topic_density(paper, journal),
        "methodology_fit": score_methodology(paper, journal),
        "reviewer_pool": score_reviewer_pool(paper, journal),
        "sensitive_topic_tolerance": score_sensitive_topics(paper, journal),
        "voice_compatibility": score_voice(paper, journal),
        "strategic_factors": score_strategic(paper, journal),
    }
    known = {k: v for k, v in dims.items() if v is not None}
    if not known:
        return 0.0, dims
    total_weight = sum(weights[k] for k in known)
    if total_weight <= 0:
        return 0.0, dims
    observed = sum(known[k] * weights[k] for k in known) / total_weight

    # Shrink toward a neutral prior in proportion to how much evidence is
    # missing, but only when doing so LOWERS the score. Renormalising alone
    # swapped one bias for another: with the invented neutrals gone, entries
    # scored on very little data floated to the top, because "the two things
    # we know look good" beat "all six things are known and mostly good".
    # Conference entries at 45% coverage outranked journals at 70%.
    #
    # The one-sidedness is the whole point and was missing until 2026-08-14.
    # Symmetric shrinkage fixes the good-but-unknown case and creates its
    # mirror: a venue whose known dimensions score 0 on 20% coverage lands at
    # 0.2*0 + 0.8*50 = 40, above a venue known across every dimension to
    # score 35. "Almost certainly wrong for you, but nobody checked" would
    # outrank "checked, and mediocre". Uncertainty would be promoting a
    # candidate, which is the one thing it must never do here: acting on a
    # recommendation costs the author a submission cycle, while missing one
    # costs a candidate they can still see ranked below. So the prior may
    # pull a score down and may never push one up.
    #
    # This is not the old neutral by another name. It applies once, at the
    # aggregate, in proportion to measured coverage, and leaves a
    # fully-evidenced entry untouched — whereas the old constants were baked
    # into each dimension and applied equally no matter how much was known.
    coverage = score_coverage(dims, weights)
    shrunk = coverage * observed + (1 - coverage) * SHRINKAGE_PRIOR
    total = min(observed, shrunk)

    # No topic evidence, no promotion (2026-11-25). When the paper names topics
    # and a journal has no topic table, topic_density is dropped like any other
    # unknown dimension. What is left can be two dimensions that do not depend
    # on the paper's subject at all (sensitive_topic_tolerance is 100 for every
    # journal when the paper has no sensitive content; strategic_factors is
    # cost and word limit), so an unrelated journal with 30% coverage scored 61
    # and outranked journals that had a topic match. On the 2026-11-24 corpus
    # that put seven journals unrelated to "older adults and voice assistants"
    # in the top eight. The prior may pull a score down and never push one up,
    # and a journal about which we cannot say whether it publishes on the
    # paper's subject is exactly that case: it may rank no higher than the
    # neutral prior.
    #
    # The same holds when the topic table exists and none of its topics is the
    # paper's (topic_density 0). With unknowns held at the prior, those rose
    # instead: topic is a quarter of the weight and family-level estimates fill
    # the rest at full marks, so Computers and Composition scored 71 for a
    # paper on teacher feedback (docs/status/SCORING_2026-11.md). So the ceiling
    # is the prior plus half the topical relevance: no evidence of relevance
    # (unknown or zero) keeps a journal at or below the prior, partial
    # relevance lifts the ceiling part way (33 -> 66.5), full relevance removes
    # it. It only ever lowers a score. When the paper names no topics, the topic
    # dimension is unknown for every journal for a query reason and says
    # nothing about any one of them, so no ceiling applies.
    if paper.topics:
        topic = dims["topic_density"]
        total = min(total, SHRINKAGE_PRIOR + (topic / 2.0 if topic is not None else 0.0))
    return total, dims


def score_coverage(dims: dict[str, Optional[float]], weights: dict[str, float]) -> float:
    """Fraction of the total weight that was backed by real data (0.0-1.0).

    Surfacing this is what keeps the renormalisation honest: without it, a
    journal scored on a single dimension is indistinguishable from one scored
    on all six.
    """
    total = sum(weights.values())
    if total <= 0:
        return 0.0
    return sum(weights[k] for k, v in dims.items() if v is not None) / total


# ---------- File discovery ----------


def collect_journals(paper: Paper, journals_root: Path) -> list[Path]:
    """Find candidate journals based on the paper's field preference."""
    if not journals_root.exists():
        return []
    if paper.fields:
        files: list[Path] = []
        for f in paper.fields:
            field_dir = journals_root / f
            if field_dir.exists():
                files.extend(field_dir.glob("*.md"))
        return sorted(p for p in files if p.name not in {"README.md"})
    # All fields
    return sorted(
        p for p in journals_root.rglob("*.md")
        if p.name not in {"README.md", ".gitkeep"}
    )


# ---------- CLI ----------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compute fit scores for a paper against journal entries.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--paper-json", type=Path, help="Path to JSON describing the paper")
    group.add_argument("--topics", type=str, help="Comma-separated topic keywords")

    parser.add_argument("--methodology", type=str, help="e.g. theoretical, autoethnography")
    parser.add_argument("--word-count", type=int)
    parser.add_argument("--character-count", type=int,
                        help="Length of a Chinese manuscript in characters (字)")
    parser.add_argument("--apc-budget", type=int)
    parser.add_argument(
        "--require-oa",
        action="store_true",
        help=(
            "Require immediate Open Access (no paywall acceptable). Without this flag, "
            "hybrid journals are treated as $0-cost via their subscription path."
        ),
    )
    parser.add_argument("--fields", type=str, help="Comma-separated field directories to search")
    parser.add_argument(
        "--manuscript-languages", type=str,
        help="Comma-separated languages the author would submit in (default: English)",
    )
    parser.add_argument(
        "--multilingual-venues", choices=MULTILINGUAL_CHOICES,
        help=("Venues that take English and other languages: include (default), list them last, "
              "or exclude them. Set only when the user asks for it."),
    )
    parser.add_argument(
        "--journals-root", type=Path, default=Path("references/journals")
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument(
        "--top-n", type=int, default=5, help="Show top N recommendations (default 5)"
    )

    return parser.parse_args()


def build_paper(args: argparse.Namespace) -> Paper:
    if args.paper_json:
        data = json.loads(args.paper_json.read_text(encoding="utf-8"))
        if args.manuscript_languages:
            data["manuscript_languages"] = args.manuscript_languages
        if args.multilingual_venues:
            data["multilingual_venues"] = args.multilingual_venues
        return Paper.from_dict(data)
    return Paper(
        manuscript_languages=[name.strip() for name in (args.manuscript_languages or "").split(",")
                              if name.strip()] or ["English"],
        multilingual_venues=args.multilingual_venues or "include",
        topics=[t.strip() for t in (args.topics or "").split(",") if t.strip()],
        methodology=args.methodology,
        word_count=args.word_count,
        character_count=args.character_count,
        apc_budget=args.apc_budget,
        oa_required=args.require_oa,
        fields=[f.strip() for f in (args.fields or "").split(",") if f.strip()],
    )


def main() -> int:
    args = parse_args()
    paper = build_paper(args)

    candidate_paths = collect_journals(paper, args.journals_root)
    if not candidate_paths:
        msg = (
            f"No journal files found under {args.journals_root}. "
            "Has the knowledge base been seeded yet?"
        )
        if args.json:
            print(json.dumps({"error": msg, "results": []}))
        else:
            print(msg, file=sys.stderr)
        return 1

    results: list[JournalScore] = []
    limits: dict[Path, Optional[str]] = {}
    for path in candidate_paths:
        try:
            journal_data = parse_journal_file(path)
        except Exception as exc:
            print(f"Skipping {path}: parse error: {exc}", file=sys.stderr)
            continue

        js = JournalScore(
            path=path,
            name=journal_data["name"],
            oa_model=journal_data.get("oa_model"),
            apc_subscription_usd=journal_data.get("apc_usd_subscription"),
            apc_oa_usd=journal_data.get("apc_usd_oa"),
        )
        js.set_publication_status(journal_data)
        js.set_language(paper, journal_data)
        js.set_length(paper, journal_data)
        limits[path] = describe_length_limit(journal_data)

        elim = check_hard_constraints(paper, journal_data)
        if elim:
            js.eliminated = True
            js.elimination_reason = elim
            results.append(js)
            continue

        total, dims = compute_score(paper, journal_data, DEFAULT_WEIGHTS)
        js.score = total
        js.dimension_scores = dims
        results.append(js)

    # Sort: passing first by score desc, then eliminated
    passing = sorted(
        (r for r in results if not r.eliminated), key=lambda r: ranking_key(paper, r)
    )
    eliminated = [r for r in results if r.eliminated]
    left_out = language_left_out(results)

    if args.json:
        print(json.dumps({
            "paper": paper.__dict__,
            "weights": DEFAULT_WEIGHTS,
            "passing": [{**r.as_dict(), "topic_basis": topic_basis(paper, r)}
                        for r in passing[:args.top_n]],
            "eliminated": [r.as_dict() for r in eliminated],
            "all_passing_count": len(passing),
            "left_out_for_language": left_out,
        }, indent=2))
    else:
        oa_note = " [OA REQUIRED]" if paper.oa_required else ""
        print(
            f"=== Top {min(args.top_n, len(passing))} of {len(passing)} "
            f"candidates{oa_note} ==="
        )
        for i, r in enumerate(passing[:args.top_n], 1):
            print(f"\n{i}. {r.name}  ({r.score:.1f}/100)")
            if topic_basis(paper, r):
                print(f"     Topic match: {TOPIC_BASIS_NOTES[topic_basis(paper, r)]}")
            print(f"     Cost: {r.cost_note()}")
            print(f"     Submission languages: {describe_languages(r.submission_languages)}")
            if limits[r.path]:
                print(f"     Length limit: {limits[r.path]}")
            for note in r.warnings:
                if note != LANGUAGE_UNVERIFIED_NOTE:  # the language line says it
                    print(f"     Note: {note}")
            for dim, score in r.dimension_scores.items():
                shown = "no data" if score is None else f"{score:.1f}"
                print(f"     {dim:30s} {shown:>8s}")
            coverage = score_coverage(r.dimension_scores, DEFAULT_WEIGHTS)
            print(f"     {'evidence coverage':30s} {coverage * 100:7.0f}%")
        if left_out["count"]:
            print(f"\nLeft out for language: {left_out['note']}.")
        if eliminated:
            print(f"\n=== Eliminated ({len(eliminated)}) ===")
            for r in eliminated:
                print(f"  - {r.name}: {r.elimination_reason}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
