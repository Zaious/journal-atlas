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
    # From a JSON file describing the paper; a flag given as well wins
    python scripts/fit_score.py --paper-json my-paper.json
    python scripts/fit_score.py --paper-json my-paper.json --apc-budget 0

    # From CLI args (subset of attributes)
    python scripts/fit_score.py \\
        --topics "nursing,technology adoption" \\
        --methodology qualitative \\
        --word-count 7000 \\
        --apc-budget 0

    # JSON output
    python scripts/fit_score.py --paper-json my-paper.json --json

Paper JSON schema:
    {
      "topics": ["nursing", "technology adoption"],
      "methodology": "qualitative" | "theoretical" | "mixed-methods" | ...,
      "word_count": 7000,
      "apc_budget": 0,
      "oa_required": false,
      "ai_usage": "none" | "editing" | "drafting",
      "ai_disclosed": true,
      "sensitive_content": ["mental health"],
      "irb": true,
      "opsec_concerns": false,
      "preprint_intent": false,
      "timeline_priority": "fast" | "normal" | "flexible",
      "fields": ["medical", "hci"],
      "manuscript_languages": ["English"],
      "multilingual_venues": "include" | "last" | "exclude"
    }

    The example is an invented 7,000-word interview study of how nurses use a
    scheduling app, with no budget for fees. "fields" limits the search to
    those folders; leave it out to search all.

    ai_disclosed, opsec_concerns and preprint_intent are kept with the paper
    but change no score here; check them against the entry by hand.

    ai_usage: "editing" = AI only polished the author's own wording; "drafting"
    = AI wrote some of the text. true means "drafting", false or absent "none".

    manuscript_languages: every language the author would submit in; English
    when absent. multilingual_venues: what to do with venues that take English
    and other languages; "include" when absent.

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import difflib
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Optional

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

# The most that weak support may add to a score; see compute_score(). With 12 or 16,
# venues whose list named the topic fell out of the first ten in searches by keyword;
# how it was chosen: docs/status/SCORING_2026-12-30b.md.
WEAK_SUPPORT_GAIN = 20.0

# How far a score may lie above its topic part when the venue has a topic match;
# see compute_score(). How it was chosen: docs/status/SCORING_2027-01-01.md.
BESIDE_TOPIC_GAIN = 20.0

# The part of the topic score that comes from how near the rest of the venue's articles
# are to the paper's topics; see score_nearness(). How the three numbers were chosen:
# docs/status/SCORING_2027-01-01b.md.
NEARNESS_PART = 0.375
NEARNESS_FULL = 0.4     # this nearness gives full marks
NEARNESS_VENUES = 50    # with fewer venues, which topics go together cannot be told
LINKED = 0.01           # two topics below this have nothing to do with each other
LONE_MATCH = 0.5        # what a match is worth on a topic that goes with no other of the paper

# How a matched topic is scored; see topic_match_score(). How the three numbers
# were chosen and tested: docs/status/TOPIC_SHARE_2026-12.md.
TOPIC_FULL_SHARE = 0.10    # this share of the venue's articles gives full marks
TOPIC_FULL_COUNT = 500     # this many articles give TOPIC_COUNT_MARKS, whatever the share
TOPIC_COUNT_MARKS = 90.0   # below full marks: a large venue is not a specialised one
TOPIC_PRIOR_ARTICLES = 50  # with this many articles, evidence and neutral weigh equally

# Below both of these a topic row is not a match; see is_trace().
TRACE_COUNT = 30
TRACE_SHARE = 0.015
TRACE_MIN_ARTICLES = 1000

# What a matched topic scores when nothing says how many articles it has: the
# name came from a source that stores names only. Small tables are pulled
# towards the same value.
NAME_ONLY_TOPIC_MATCH = 50.0


# ---------- Data structures ----------


# What AI did to the paper's text.
AI_NONE = "none"
AI_EDITING = "editing"
AI_DRAFTING = "drafting"
AI_USES = (AI_NONE, AI_EDITING, AI_DRAFTING)


def _list_of(data: dict, key: str) -> list[str]:
    """A list of names, given as a list or as one comma-separated string."""
    value = data.get(key) or []
    if isinstance(value, str):
        value = value.split(",")
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{key} must be a list of names, not {value!r}")
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _whole_number(data: dict, key: str) -> Optional[int]:
    """A count or an amount, also when it is given as text ("7,000")."""
    value = data.get(key)
    if isinstance(value, str):
        text = value.replace(",", "").strip()
        value = float(text) if re.fullmatch(r"\d+(?:\.\d+)?", text) else value if text else None
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"{key} must be a number of 0 or more, not {data[key]!r}")
    return int(value)


@dataclass
class Paper:
    """A paper described by its attributes — input to scoring."""
    topics: list[str] = field(default_factory=list)
    # What the text itself says it is about, in ordinary English names. Compared
    # only with the subjects a venue says it does not take; empty = use topics.
    subjects: list[str] = field(default_factory=list)
    methodology: Optional[str] = None
    word_count: Optional[int] = None
    # False = word_count is the text without references and notes. None = not
    # stated; it is then taken to hold them.
    word_count_includes_references: Optional[bool] = None
    # Length of a Chinese manuscript in characters (字). Never converted to
    # words or compared with a limit in words.
    character_count: Optional[int] = None
    apc_budget: Optional[int] = None
    oa_required: bool = False  # True = author needs immediate OA (no paywall acceptable)
    ai_usage: Any = AI_NONE  # AI_USES; True (the older form) means drafting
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
    # OpenAlex topic names an ordinary word stands for ("embodied cognition" ->
    # "Embodied and Extended Cognition"). Set by expand_topics(), which the
    # command line and the website call before they score.
    topic_aliases: dict[str, list[str]] = field(default_factory=dict)
    # Those of topic_aliases that were found by keyword although the author's own
    # word stands in some topic names: related, but not the subject itself, so
    # they count LOOSE_MATCH of a full match. Set by expand_topics().
    loose_aliases: dict[str, list[str]] = field(default_factory=dict)
    # Set by expand_topics() for narrow_match(): the listed topics, one of each group
    # that reads as the same topic names, and those too broad or too thinly covered
    # to carry a venue alone.
    distinct_topics: list[str] = field(default_factory=list)
    minor_topics: list[str] = field(default_factory=list)
    # For each of distinct_topics, how often the same venues list it and each other
    # topic name, 0-1. Set by expand_topics() for score_nearness().
    near_topics: dict[str, dict[str, float]] = field(default_factory=dict)
    # What to do with venues that take English and other languages. Only the
    # user's own statement may change it from "include".
    multilingual_venues: str = "include"  # include / last / exclude

    @classmethod
    def from_dict(cls, data: dict) -> "Paper":
        """Raises ValueError, with a message for the user, for a value that
        cannot be meant. A list may be given as one comma-separated string:
        until 2026-12-25 "topics": "nursing" was read as seven topics."""
        languages = _list_of(data, "manuscript_languages")
        multilingual = data.get("multilingual_venues") or "include"
        if multilingual not in MULTILINGUAL_CHOICES:
            raise ValueError(f"multilingual_venues must be one of {', '.join(MULTILINGUAL_CHOICES)}, "
                             f"not {multilingual!r}")
        ai_usage = data.get("ai_usage") or AI_NONE
        if ai_usage is not True and ai_usage not in AI_USES:
            raise ValueError(f"ai_usage must be true, false or one of {', '.join(AI_USES)}, not {ai_usage!r}")
        return cls(
            topics=_list_of(data, "topics"),
            subjects=_list_of(data, "subjects"),
            methodology=data.get("methodology"),
            word_count=_whole_number(data, "word_count"),
            word_count_includes_references=data.get("word_count_includes_references"),
            character_count=_whole_number(data, "character_count"),
            apc_budget=_whole_number(data, "apc_budget"),
            oa_required=data.get("oa_required", False),
            ai_usage=ai_usage,
            ai_disclosed=data.get("ai_disclosed", True),
            sensitive_content=_list_of(data, "sensitive_content"),
            irb=data.get("irb"),
            opsec_concerns=data.get("opsec_concerns", False),
            preprint_intent=data.get("preprint_intent", False),
            timeline_priority=data.get("timeline_priority", "normal"),
            fields=_list_of(data, "fields"),
            manuscript_languages=languages or ["English"],
            multilingual_venues=multilingual,
        )

    @property
    def ai_use(self) -> str:
        """ai_usage as one of AI_USES. A plain True does not say what the AI
        did, so it counts as drafting."""
        return AI_DRAFTING if self.ai_usage is True else self.ai_usage or AI_NONE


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
    apc_other: Optional[str] = None  # a price in another currency, "CHF 1,795"
    charges: tuple["Charge", ...] = ()  # owed beside the open access fee
    submission_fee_status: Optional[str] = None  # "charged" / "none" / None: not recorded
    needs_waiver: bool = False  # above the budget unless somebody else pays, see needs_waiver()
    narrow_match: int = 0       # see narrow_match()
    not_taken: Optional[str] = None  # the paper's subject that the venue says it does not take
    # Languages the venue accepts manuscripts in; None = not verified.
    submission_languages: Optional[list[str]] = None
    # Why it was left out for language ("language" / "preference"), else None.
    language_exclusion: Optional[str] = None
    # "ceased" / "closed" / "paused" / "dormant" from the entry's Publication status banner, else None.
    publication_status: Optional[str] = None

    @property
    def language_class(self) -> str:
        return language_class(self.submission_languages)

    def set_language(self, paper: Paper, journal: dict[str, Any]) -> None:
        """Record the venue's languages, and a note when nobody checked them."""
        self.submission_languages = journal.get("submission_languages")
        excluded = language_exclusion(paper, journal)
        # A venue nobody can submit to was not left out for its language.
        self.language_exclusion = excluded[0] if excluded and self.publication_status not in NOT_A_TARGET else None
        if not self.submission_languages:
            self.warnings.append(LANGUAGE_UNVERIFIED_NOTE)

    def set_publication_status(self, journal: dict[str, Any]) -> None:
        """Record the venue's status, with a note when it is dormant or paused."""
        self.publication_status = journal.get("publication_status")
        if self.publication_status in (DORMANT, PAUSED):
            self.warnings.append(journal.get("publication_status_note") or DORMANT_NOTE)

    def set_length(self, paper: Paper, journal: dict[str, Any]) -> None:
        """Record what could not be decided from the entry: length, cost,
        ethics approval, AI text, and what ranking_key() needs of the entry. The
        name is older than all but the first, and demo/backend/main.py calls it."""
        self.apc_other = journal.get("apc_other")
        self.charges = tuple(journal.get("charges") or ())
        self.submission_fee_status = journal.get("submission_fee_status")
        self.needs_waiver = needs_waiver(paper, journal)
        self.narrow_match = narrow_match(paper, journal)
        self.not_taken = subject_not_taken(paper, journal)
        if self.not_taken:
            self.warnings.append(NOT_TAKEN_NOTE.format(self.not_taken))
        self.warnings.extend(constraint_notes(paper, journal))

    def cost_note(self) -> str:
        """What a paper costs here, in one line: the open access fee, then what
        an ordinary paper owes beside it."""
        owed = [c.describe() for c in self.charges if c.due]
        unread = [DONATION if c.kind == "donation" else f"may charge a {c.kind}, amount not read" for c in self.charges if c.applies == CHARGE_UNREAD]
        if DONATION in unread and self.apc_oa_usd is None and not self.apc_other:  # the entry says that nothing else is due
            return "; ".join([*owed, *unread])
        first = self._open_access_note()
        if first == "unknown" and owed:
            first = "; plus ".join(owed) + " (open access model not on record)"
        else:
            first = "; plus ".join([first, *owed])
        return "; ".join([first, *unread])

    def _open_access_note(self) -> str:
        if self.oa_model == "hybrid":
            oa = f"${self.apc_oa_usd:,}" if self.apc_oa_usd else self.apc_other or "?"
            return f"$0 via subscription / {oa} via OA"
        if self.oa_model == "subscription":
            return "$0 (subscription only — paywalled)"
        if self.oa_model == "full_oa":
            oa = f"${self.apc_oa_usd:,}" if self.apc_oa_usd is not None else self.apc_other or "?"
            if self.apc_oa_usd and self.apc_other:
                oa = f"{self.apc_other}, or {oa} for some authors"
            return f"{oa} (full OA)"
        if self.apc_oa_usd == 0:
            return "no fee to publish"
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
            "apc_other": self.apc_other,
            "charges": [c.as_dict() for c in self.charges],
            "submission_fee_status": self.submission_fee_status,
            "cost_note": self.cost_note(),
            "needs_waiver": self.needs_waiver,
            "not_taken": self.not_taken,
            "language_class": self.language_class,
            "submission_languages": self.submission_languages,
            "publication_status": self.publication_status,
        }


# ---------- Markdown parsing helpers ----------


CEASED = "ceased"
CLOSED = "closed"  # still published, but takes no unsolicited manuscripts now
PAUSED = "paused"  # closed for now: until a stated date, or for some manuscripts only
DORMANT = "dormant"
NOT_A_TARGET = {CEASED, CLOSED}
DORMANT_NOTE = ("may be dormant: no recent issue was found, so confirm that it takes "
                "submissions before preparing one")
_PUBLICATION_STATUS = re.compile(r"^>\s*\*\*Publication status:\*\*\s*(.+)$", re.M)


def publication_status(content: str, today: Optional[date] = None) -> tuple[Optional[str], Optional[str]]:
    """(status, note) from the entry's Publication status banner.

    "ceased" (the title can no longer take a manuscript; the note says what
    became of it, usually its successor), "closed" (it takes no unsolicited
    manuscripts at present; the note says why), "paused" (closed until a date
    the banner states; from that date on the banner no longer counts; or, with no date, for the
    manuscripts the note names), "dormant" (nobody could confirm
    either way), or (None, None) for the venues with no banner. A banner in
    any other wording counts as dormant: it was put there as a warning."""
    m = _PUBLICATION_STATUS.search(content)
    if not m:
        return None, None
    text = m.group(1)
    closed = re.match(r"not open to submissions\s*[—:-]*\s*(.*)", text, re.I)
    if closed:
        return CLOSED, re.sub(r"\[([^\]]+)\]\([^)]+\)|\*", r"\1", closed.group(1)).strip() or None
    paused = re.match(r"paused\b.*?\buntil (\d{4}-\d{2}-\d{2})", text, re.I)
    if paused:
        if (today or date.today()).isoformat() >= paused.group(1):
            return None, None
        return PAUSED, f"closed to new submissions until {paused.group(1)}"
    paused = re.match(r"paused\s*[—:-]+\s*(.+)", text, re.I)
    if paused:
        return PAUSED, re.sub(r"\s*\(\[[^\]]+\]\([^)]+\)[^)]*\)|\*", "", paused.group(1)).strip()
    uncertain = re.match(r"uncertain\W+(.+)", text, re.I)
    if uncertain:
        return DORMANT, "its future is uncertain: " + re.sub(r"\s*\(\[[^\]]+\]\([^)]+\)[^)]*\)|\*", "", uncertain.group(1)).strip()
    if not re.match(r"(?:appears to have )?ceased", text, re.I):
        return DORMANT, DORMANT_NOTE
    after = re.search(r"live submission target\*\*\.\s*(.*?)\s*(?:If this is an OpenAlex|$)", text)
    return CEASED, (after.group(1).replace("*", "") if after else None) or None


# Text that a rendered page does not show. A comment that is never closed hides
# everything after it. Joiners (U+200C, U+200D) stay: some scripts need them.
HTML_COMMENT = re.compile(r"<!--(.*?)(?:-->|\Z)", re.S)
INVISIBLE = re.compile("[\u00ad\u200b\u200e\u200f\u202a-\u202e\u2060-\u206f\ufeff\U000e0000-\U000e007f]")


def visible_text(content: str) -> str:
    """An entry as a reader of the rendered page sees it."""
    return INVISIBLE.sub("", HTML_COMMENT.sub("", content))


def parse_journal_file(path: Path) -> dict[str, Any]:
    """Extract structured data from a journal markdown file.

    Returns a dict with keys like 'name', 'word_limit', 'apc_usd',
    'topics' (list), 'sensitive_topics' (dict), etc. Best-effort parsing —
    falls back to None for fields it can't find.

    TODO: This parser is regex-based and brittle. Once seed data lands,
    replace with a proper structured markdown parser.
    """
    content = visible_text(path.read_text(encoding="utf-8"))

    name = _extract_h1(content) or path.stem

    status, status_note = publication_status(content)
    access = read_open_access(content)
    charges, submission_fee_status = read_charges(content, access.model)

    return {
        "name": name,
        "word_limit": _extract_word_limit(content),
        "character_limit": extract_character_limit(content),
        "limit_leaves_out": words_left_out(content, _extract_word_limit(content)),
        "article_word_limit": article_limit(content, _extract_word_limit(content)),
        "longer_papers": longer_papers(content),
        "apc_usd_oa": access.apc_usd,  # Cost if OA path is chosen
        "apc_other": access.apc_other,  # "CHF 1,795": known, but not in US dollars
        "apc_usd_subscription": 0 if access.subscription_path else None,  # $0 if available
        "oa_model": access.model,  # "subscription" / "hybrid" / "full_oa" / "unknown"
        "charges": charges,  # Charge objects: what is owed beside the open access fee
        "submission_fee_status": submission_fee_status,  # "charged" / "none" / None: not recorded
        "no_oa_route": access.no_oa_route,
        "fee_cover": access.fee_cover,  # full open access only
        "fee_cover_open": access.fee_cover_open,
        "has_subscription_path": access.subscription_path,
        "has_ai_permission_gate": _detect_ai_permission_gate(content),
        "ai_text_rule": _extract_ai_text_rule(content),
        "ai_editing_banned": _bans_ai_editing(content),
        "irb_strictness": _extract_irb_strictness(content),
        "topics": _extract_top_topics(content),
        "topic_shares": _extract_topic_shares(content),
        "topic_names": _extract_topic_names(content),
        "methodology_scores": _extract_methodology_scores(content),
        "firm_methodology_scores": _extract_methodology_scores(content, firm_only=True),
        "sensitive_topics": _extract_sensitive_topics(content),
        "first_person_acceptance": _extract_first_person_score(content),
        "review_time_months": _extract_review_time(content),
        "quant_bias": _extract_quant_bias(content),
        "hard_blockers": _extract_strategic_text(content, "Hard Blockers"),
        "subjects_not_taken": read_subjects_not_taken(content),
        "not_recommended_for": _extract_strategic_text(content, "Not Recommended For"),
        "best_suited_for": _extract_strategic_text(content, "Best Suited For"),
        "submission_languages": submission_languages(content),
        "english_share": english_share(content),
        "publication_status": status,
        "publication_status_note": status_note,
    }


# "- **Subjects not taken:** English as a foreign language (also EFL); translation ([source](...), read ...)"
SUBJECTS_NOT_TAKEN = re.compile(r"^[-*] +\*\*Subjects not taken:\*\* *(.+)$", re.MULTILINE)
_SUBJECT_ITEM = re.compile(r"([^()]+?)(?: \(also ([^()]+)\))?")


def read_subjects_not_taken(content: str) -> dict[str, list[str]]:
    """{subject: [its names]} from the "Subjects not taken" line under Hard
    Blockers. Raises ValueError for a line it cannot read.

    A line of its own, and not the prose beside it, because most exclusions have
    a condition: "case studies without a theoretical contribution" does not turn
    away case studies. The line is only for what the venue refuses whatever the
    paper does with it (2026-12-31)."""
    line = SUBJECTS_NOT_TAKEN.search(_extract_subsection(content, "Hard Blockers") or "")
    if not line:
        return {}
    found = {}
    for item in re.sub(r"\s*\(\[.*$", "", line.group(1)).split(";"):
        match = _SUBJECT_ITEM.fullmatch(item.strip())
        if not match:
            raise ValueError(f"Subjects not taken: cannot read {item.strip()!r}")
        others = [name.strip() for name in (match.group(2) or "").split(",") if name.strip()]
        found[match.group(1)] = [match.group(1), *others]
    return found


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
    prose after it is left to the human reader. An entry that states nothing
    returns None rather than a guessed midpoint, and a cell that opens with
    "Blank" or "No source" states nothing: until 2026-12-22 the "No" of "No
    source" was read as "no bias", which was the value of 70 of the 79 entries
    that had one. "Not applicable" states nothing either: it was read as "no
    bias" until 2026-12-30. Today no entry has a sourced value.
    """
    section = _extract_subsection(content, "Reviewer Pool Characteristics")
    if not section:
        return None
    row = re.search(r"\|\s*\*\*Quantitative mindset bias[^*]*\*\*\s*\|([^|]*)\|", section)
    if not row:
        return None
    cell = _drop_source_notes(row.group(1))
    if _TEMPLATE_CELL.fullmatch(cell) or _NO_VALUE_CELL.match(cell):
        return None
    if cell.strip(" *_").lower().startswith("not applicable"):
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
    """"10,000 words" / "20,000 characters (字) in Chinese; 7,500 words" /
    "9,000 words for research articles, 12,000 at most, references not counted"."""
    words, characters = journal.get("word_limit"), journal.get("character_limit")
    parts = [f"{format_characters(characters)} in Chinese"] if characters else []
    if words:
        article = journal.get("article_word_limit")
        text = f"{article:,} words for research articles, {words:,} at most" if article else f"{words:,} words"
        left_out = journal.get("limit_leaves_out")
        parts.append(text + (f", {' and '.join(left_out)} not counted" if left_out else ""))
    return "; ".join(parts) or None


# A figure with a unit that is not words, also as the lower end of a range
# ("20,000-30,000 characters", "8 to 12 pages").
_OTHER_UNIT = re.compile(
    r"\s*(?:(?:[-–—]|to\b)\s*[\d,]+\s*)?(?:(?:double|single)[- ]spaced\s+|(?:printed|journal|manuscript|A4)\s+)*"
    r"(?:pages?|pp\.?|figures?|tables?|references|Chinese\s+characters?|char(?:acter)?s?|signs?)\b", re.IGNORECASE)
_LIMIT_OF_PAGES = re.compile(
    r"\d\s+(?:(?:double|single)[- ]spaced\s+|(?:manuscript|journal|printed)\s+)*pages\b", re.IGNORECASE)
_NO_LENGTH_LIMIT = re.compile(
    r"no (?:strict|explicit|formal|hard)\b|not specified|unlimited|no limit on words|"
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

    # "At least 5,000 words; no maximum found": the figure is the lower end.
    if re.search(r"\bno (?:maximum|upper limit)\b", cell, re.IGNORECASE):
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

    # "Research Articles at most 50 double-spaced pages; Research Reports less
    # than 4,000 words": the main article type, named first, is limited in
    # pages, and the words are another type's.
    first = re.split(r"[;.]\s", cell)[0]
    if worded and _LIMIT_OF_PAGES.search(first) and worded[0].start() > len(first):
        return None

    # When any figure is labelled as words, unlabelled ones count only if they
    # continue the list in thousands ("Reports 4,000 words; research articles
    # 7,000", "Article 3500 words, randomised trials 4500"). Beside a figure in Chinese characters none does, and a
    # cell with only such figures is for extract_character_limit().
    unlabelled = [] if _CHARACTER_FIGURE.search(cell) else [
        m for m in re.finditer(r"(?<![\d,.])(\d{1,3}(?:,\d{3})+|\d+)(?!,?\d)", cell)
        if (not worded or "," in m.group(1) or len(m.group(1)) in (4, 5))
        and not re.fullmatch(r"(?:19|20)\d\d", m.group(1))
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

# What a limit may leave out that an author's own count usually holds. Tables
# and the abstract are not here: they are short.
_COUNTED_APART = r"(?:referenc\w*(?: lists?)?|bibliograph\w*|works cited|endnotes?|footnotes?|\bnotes|\bMethods)\b"
_LEAVES_OUT = re.compile(
    rf"(?:exclud\w+|exclusive of|without|not (?:counting|including))\b"
    rf"((?:(?!includ|inclusive|\bwith\b)[^.;(])){{0,140}}?{_COUNTED_APART}[^.;()\d]*", re.IGNORECASE)
_NOT_COUNTED = re.compile(
    rf"{_COUNTED_APART}(?:(?: (?:and|or) \w+)? (?:not counted|not included|excluded)"
    rf"|(?:,? (?:(?:and|or) )?[\w/]+(?: \w+)?){{0,5}} (?:(?:are|is) (?:not counted|not included|excluded)"
    rf"|(?:do|does) not(?: count\b|\s*(?:$|[.;)]))))", re.IGNORECASE)
_LEFT_OUT_ITEM = re.compile(_COUNTED_APART, re.IGNORECASE)
_THE_REFERENCES = r"(?:referenc\w*|bibliograph\w*|works cited)\b"
_COUNTS_IT = re.compile(
    rf"(?:includ\w+|inclusive|with|counting)\b[^.;]{{0,140}}?{_THE_REFERENCES}|"
    rf"{_THE_REFERENCES}[\w ,]{{0,40}}(?:included|counted|count\b)|all-inclusive|everything (?:included|counted)", re.IGNORECASE)
_MAIN_ARTICLE = re.compile(
    r"\W*(?:full[- ]length |full |major |main |general |regular |standard |original )*"
    r"(?:(?:research|original|regular|empirical) (?:articles?|papers?)|(?:articles?|papers?|research)\b)", re.IGNORECASE)


def _limit_cell(content: str) -> str:
    row = _WORD_LIMIT_ROW.search(content)
    return _drop_source_notes(row.group(1)).strip() if row else ""


def _figures_in(text: str) -> list[int]:
    return [int(f.replace(",", "")) for f in re.findall(r"(?<![\d,.])(\d{1,3}(?:,\d{3})+|\d{4,5})(?![\d-])", text)
            if not re.fullmatch(r"(?:19|20)\d\d", f)]


def words_left_out(content: str, limit: Optional[int]) -> tuple[str, ...]:
    """What the word limit does not count, of references, notes and a Methods
    section: ("references", "endnotes"). Empty when the limit counts them or
    the entry does not say. The clause with the figure decides; a clause
    without any figure ("References are not counted") applies to every limit;
    what is said of another figure does not apply."""
    if not limit:
        return ()
    clauses = re.split(r";\s|\.\s", _limit_cell(content))
    own = [c for c in clauses if limit in _figures_in(c)]
    general = [c for c in clauses if not _figures_in(c) or re.search(r"\bboth exclud", c, re.IGNORECASE)]
    for group in (own, general):
        for clause in group:
            if re.search(r"\bwhether\b|not stated|does not say", re.sub(r"\([^)]*\)?", "", clause), re.IGNORECASE):
                continue
            found = _LEAVES_OUT.search(clause) or _NOT_COUNTED.search(clause)
            if found:
                return tuple(dict.fromkeys(item.lower() for item in _LEFT_OUT_ITEM.findall(found.group(0))))
            if _COUNTS_IT.search(clause):
                return ()
    return ()


_LONGER_PAPERS = re.compile(
    r"(?<!no )(?<!not )(?<!normally )(?<!generally )\blonger\b[^.;]{0,70}?\b(?:considered|accepted|published|allowed|welcome|"
    r"possible|discretion|permission|approval|arrangement|justif\w+|appropriate)\b|"
    r"(?:permission|approval|rationale|case)\b[^.;]{0,50}\blonger\b|\bno (?:strict|fixed)\b|not impose a strict|"
    r"\bexceptions are considered", re.IGNORECASE)
_NOT_LONGER_PAPERS = re.compile(
    r"\bnone\b|\bnot (?:considered|sent|reviewed|accepted)|\bcannot\b|\breturned?\b|no exception|older copy|unsolicited|only the\b|later stage|editorials may", re.IGNORECASE)
_NEGOTIABILITY_ROW = re.compile(
    r"^\|\s*\*\*Word limit negotiability[^*]*\*\*\s*\|([^|]*)\|", re.IGNORECASE | re.MULTILINE)


def longer_papers(content: str) -> Optional[str]:
    """The entry's own words when it says that a paper over the limit may still
    be taken ("longer and shorter papers both welcome"), else None. Read from
    the Word limit row and from Word limit negotiability."""
    row = _NEGOTIABILITY_ROW.search(content)
    for cell in (_limit_cell(content), _drop_source_notes(row.group(1)).strip() if row else ""):
        for clause in re.split(r";\s|\.\s", cell):
            if _LONGER_PAPERS.search(clause) and not _NOT_LONGER_PAPERS.search(clause):
                return clause.strip(" .")
    return None


def article_limit(content: str, limit: Optional[int]) -> Optional[int]:
    """The highest figure of the clause that names the main article type first,
    when it is below `limit`, which is the highest in the cell: 9,000 for
    "Research Articles 9,000 words; Keynote and Review Articles 12,000"."""
    first = re.split(r";\s|\.\s", _limit_cell(content))[0]
    if not limit or not _MAIN_ARTICLE.match(first):
        return None
    figures = [n for n in _figures_in(first) if n >= MIN_PLAUSIBLE_WORD_LIMIT]
    return max(figures) if figures and max(figures) < limit else None


# "$90" and "US$90", but not "NT$2,000" or "HK$500": the figure is compared with
# a budget in US dollars.
USD_AMOUNT = r"(?:(?<![A-Za-z])|(?<=US))\$\s*([\d,]+)"


# ---------- Open access and fees ----------
#
# The one reader of the Open Access section. fit_score.py, query_journals.py
# and similar_journals.py each had their own until 2026-12-22 and disagreed:
# query_journals.py never read a fee at all, because it looked for a row
# labelled "APC" and the rows say "APC (if OA chosen)".

OA_SUBSCRIPTION, OA_HYBRID, OA_FULL, OA_UNKNOWN = "subscription", "hybrid", "full_oa", "unknown"
_MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
                "October", "November", "December")

_TEMPLATE_CELL = re.compile(r"\s*\*\(.*\)\*\s*", re.DOTALL)  # "*(pending)*"
_NO_VALUE_CELL = re.compile(
    r"^[\W_]*(?:$|blank\b|pending\b|unknown\b|tbd\b|n/?a\b|fill manually\b|"
    r"none (?:stated|found|recorded|given|described|through)\b|"
    r"not (?!accepted|allowed|permitted|required|considered|welcome|applicable)\w+|"
    r"no (?:source|figure|value|data|information|statement|rule|policy|apc is described)\b)", re.IGNORECASE)


def table_cell(section: Optional[str], label: str) -> Optional[str]:
    """The value cell of the first `| **label…** | value |` row that has a
    value, without its source notes; None when no such row states one. `label`
    is a regular expression for the start of the label."""
    for m in re.finditer(rf"^\|\s*\**\s*(?:{label})[^|\n]*\|([^|\n]*)\|", section or "",
                         re.IGNORECASE | re.MULTILINE):
        if _TEMPLATE_CELL.fullmatch(m.group(1)):
            continue
        cell = _drop_source_notes(m.group(1))
        if cell:
            return cell
    return None


def _oa_model_from_cell(cell: str) -> str:
    text = re.sub(r"\b(?:was|were|earlier|formerly)\W+(?:a\s+)?hybrid\b", "", cell, flags=re.IGNORECASE)
    # Counts of OpenAlex records by status ("closed 104, hybrid 77") are not the model.
    text = re.sub(r"\bOpenAlex (?:open-access status|source record)\b[^.]*", "", text)
    text = re.sub(r"\bopen-access\b", "open access", text, flags=re.IGNORECASE)
    if re.search(r"/\s*unknown|verify manually", text, re.IGNORECASE) or _NO_VALUE_CELL.match(text):
        return OA_UNKNOWN
    head = re.match(r"\W*(subscription|hybrid|delayed|optional|open access (?:is )?available for a fee|"
                    r"two routes|choice between)", text, re.IGNORECASE)
    if not head and re.match(
            r"\W*(?:free open access\b|non-profit, open access|(?:full(?:y)?|wholly|entirely|immediate|platinum|diamond|online-only)\b.{0,20}\b(?:OA|open access|gold)|"
            r"fully gold|gold\b|diamond\b|platinum\b|open access\b|subscribe to open|S2O\b|"
            r"all (?:research )?(?:papers|articles) are published open access)", text, re.IGNORECASE):
        return OA_FULL
    if re.search(r"subscribe to open|\bS2O\b", text, re.IGNORECASE):
        return OA_FULL
    if re.match(r"\W*(?:primarily )?subscription", text, re.IGNORECASE):
        if re.search(r"no (?:article-level )?(?:open access|OA|hybrid|gold)", text, re.IGNORECASE):
            return OA_SUBSCRIPTION
        if re.search(r"hybrid|optional (?:gold )?(?:open access|OA)|gold (?:open access|OA|option)|"
                     r"(?:open access|OA) (?:(?:publishing |publication )?(?:option|agreement)|route|choice|on request)|"
                     r"(?:may|can) (?:choose|opt|pay)", text, re.IGNORECASE):
            return OA_HYBRID
        return OA_SUBSCRIPTION
    if head or re.search(r"\bhybrid\b", text, re.IGNORECASE):
        return OA_HYBRID
    return OA_UNKNOWN


# An amount with its currency on either side: "$2,390", "US$ 2,390", "USD
# 2,390", "2,390 USD", "GBP 2390, USD 3290". Not "NT$2,000" or "HK$500", which
# are neither US dollars nor any currency read here.
_CURRENCY = r"US\s?\$|\$|USD|US dollars|£|GBP|€|EUR|CHF"
_FEE = re.compile(
    rf"(?<![A-Za-z$])(?P<c1>{_CURRENCY})\s*(?P<n1>\d[\d,]*(?:\.\d+)?)"
    rf"|(?<![\d,.])(?P<n2>\d[\d,]*(?:\.\d+)?)\s*(?P<c2>US\$|\$|USD|US dollars|£|GBP|€|EUR|CHF)(?![A-Za-z\d])",
    re.IGNORECASE)
_CURRENCY_CODE = {"$": "USD", "US$": "USD", "USD": "USD", "USDOLLARS": "USD",
                  "£": "GBP", "GBP": "GBP", "€": "EUR", "EUR": "EUR", "CHF": "CHF",
                  "NT$": "TWD", "TWD": "TWD"}
# A segment about one of these does not state the price of open access.
_NOT_THE_APC = re.compile(
    r"submission fee|to submit|processing fee|processing charge of [^.;]{0,20} per submission|"
    r"per (?:\w+ )?(?:page|figure)|page (?:charge|fee)|each (?:additional|extra|further) page|over-?length|overage|"
    r"excess page|colou?r|proof|line change|discount|reduced|separate from the open access fee|"
    r"per \d+ words|\bspine\b|openalex|scaffold|earlier|\bolder\b|superseded|replaced|\bstale\b|rate was|previously", re.IGNORECASE)
_MEMBER_PRICE = re.compile(r"^(?!\s*if no )[^.;]{0,40}?(?<!non-)\bmembers?\b", re.IGNORECASE)
_UNCHECKED_FEE = re.compile(
    r"\bunverified\b|\bnot (?:re-?)?(?:verified|confirmed|checked)\b", re.IGNORECASE)
_NO_FEE = re.compile(
    r"^\W*(?:none\b(?! (?:described|stated|found|given|recorded|through))|no (?:general )?(?:APC|author|publication|article|fee|charge)s?\b"
    r"(?! (?:fees? )?(?:is |are )?(?:described|stated|found|given|recorded|page|figure|amount|information))|"
    r"(?:US)?\$\s?0\b|0 USD|USD 0\b|zero\b|free\b|waived\b|not applicable\b|n/a\W+(?:diamond|no (?:APC|fee)))", re.IGNORECASE)
_NO_FEE_MODEL = re.compile(
    r"\b(?:diamond|platinum)\b|subscribe to open|\bS2O\b|"
    r"no (?:author |publication |article processing |submission or publication )?(?:fees?|charges?|APCs?)\b|"
    r"without (?:author )?(?:fees|charges|APCs?)|free (?:of charge )?(?:for|to) authors", re.IGNORECASE)


def parse_fee(cell: Optional[str]) -> tuple[Optional[int], Optional[str]]:
    """(US dollars, other currency) an APC cell gives for open access.

    ("CHF 1,795 -> (None, "CHF 1,795")"; nothing is converted.) Both None when
    the cell states no fee that can be used. Submission, page, colour, member,
    discounted and superseded figures are not the APC, and a cell that calls its
    own figure unverified states none.
    """
    if not cell or _TEMPLATE_CELL.fullmatch(cell):
        return None, None
    text = _drop_source_notes(cell)
    text = re.split(r"\bEarlier note, kept as older", text)[0]
    if _UNCHECKED_FEE.search(text):
        return None, None
    if _NO_FEE.match(text):
        return 0, None
    opens_blank = bool(_NO_VALUE_CELL.match(text) or re.match(r"\W*(?:[\w-]+ )?amount not\b", text, re.IGNORECASE))
    other = None
    for segment in re.split(r"[.;]\s", text):
        if opens_blank and not re.search(r"third-party", segment, re.IGNORECASE):
            continue
        end, usable = 0, True
        for m in _FEE.finditer(segment):
            before, start = segment[end:m.start()], end
            following = _FEE.search(segment, m.end())
            after = segment[m.end():following.start() if following else len(segment)]
            end = m.end()
            # In "£2,390 / $3,290 / €2,690" all share what was said before the first.
            if start and len(before) <= 9:
                usable = usable and not _MEMBER_PRICE.match(after)
            else:
                about = before + " " + re.split(r"[,;(]|\band\b|\bplus\b", after)[0]
                usable = not (_NOT_THE_APC.search(about) or _MEMBER_PRICE.match(after)
                              or "separate from the open access fee" in after
                              or re.search(r"(?<!non-)\bmembers?:?\s*$", before, re.IGNORECASE))
            if not usable:
                continue
            code = _CURRENCY_CODE[re.sub(r"\s", "", m.group("c1") or m.group("c2")).upper()]
            amount = int(float((m.group("n1") or m.group("n2")).replace(",", "")))
            if code == "USD":
                return amount, None
            other = other or f"{code} {amount:,}"
    return None, other


_NT_DOLLARS = re.compile(r"\b(?:NT\s?\$|TWD)\s*(\d[\d,]*)", re.IGNORECASE)


def parse_nt_fee(cell: Optional[str]) -> Optional[str]:
    """The publication fee an APC cell gives in New Taiwan dollars, as "TWD
    3,000", or None. Read apart from parse_fee() because such a cell often has a
    second price, in US dollars, for authors abroad, and both count. Two amounts
    that every author pays ("NT$2,000 ..., plus NT$3,000 for typesetting") are
    added up. Review, page and editing charges are for read_charges()."""
    text = _drop_source_notes(cell or "")
    if _NO_FEE.match(text) or _NO_VALUE_CELL.match(text):
        return None
    for sentence in re.split(r"[.;]\s", text):
        total = end = 0
        for m in _NT_DOLLARS.finditer(sentence):
            before = sentence[end:m.start()]
            after = re.split(r",|\bNT\$", sentence[m.end():])[0]
            end = m.end()
            if re.search(r"\ba page\b|\beach\b|\bif the\b|\bup to\b|\bediting\b|review fee|handling",
                         before.split(",")[-1] + " " + after, re.IGNORECASE):
                continue
            if total and not re.search(r"\bplus\b", before):
                break
            total += int(m.group(1).replace(",", ""))
        if total:
            return f"TWD {total:,}"
    return None


@dataclass(frozen=True)
class OpenAccess:
    """What an entry's Open Access section says about routes and price."""
    model: str = OA_UNKNOWN
    apc_usd: Optional[int] = None    # price of open access in US dollars; 0 = none is charged
    apc_other: Optional[str] = None  # the same in another currency, "CHF 1,795"; never converted
    no_oa_route: bool = False        # the entry says that no article can be made open access
    fee_cover: Optional[str] = None  # who may pay it instead: "your institution has an ACM Open agreement"
    fee_cover_open: bool = False     # the entry records that every author who cannot pay is let off

    @property
    def subscription_path(self) -> bool:
        return self.model in (OA_SUBSCRIPTION, OA_HYBRID)


_NO_OA_ROUTE = re.compile(
    r"(?<!states )(?<!state )(?:does not (?:support|offer|provide)\W+(?:gold|(?:an? )?open access|(?:an? )?OA\b)|"
    r"no (?:article-level )?(?:open[- ]access|OA|gold)(?: OA| open access)? (?:option|route)\b"
    r"(?! (?:or [\w ]{1,15} )?(?:is |was )?(?:stated|found|described|recorded|given|mentioned)))", re.IGNORECASE)


_AGREEMENT = re.compile(
    r"\b(?:agreements?|partnerships?|institutions?)\b[^;|]{0,120}\bcover|covered by institutional|"
    r"covered in (?:full|most cases)|institutional partnerships", re.IGNORECASE)
_WAIVER = re.compile(r"\bwaive[rds]*\b", re.IGNORECASE)
_NO_WAIVER = re.compile(r"\b(?:no|not|without)\b[^.;]{0,25}\bwaive\w*", re.IGNORECASE)


# A waiver that every author without money gets, not one that has to be granted
# or that is kept for some countries. "Can request a full waiver" is not enough.
_OPEN_WAIVER = re.compile(
    r"\bno author will face a financial barrier\b|"
    r"\b(?:charges?|fees?|APCs?) (?:will be|(?:is|are) (?:always|automatically)) waived\b|"
    r"\bwaived (?:automatically )?for (?:all|every|any) authors?\b", re.IGNORECASE)
_FOR_SOME_COUNTRIES = re.compile(r"\bcountr(?:y|ies)\b|\beconom(?:y|ies)\b|\bincome\b|Research4Life", re.IGNORECASE)


def _waiver_is_open(section: str) -> bool:
    return any(_OPEN_WAIVER.search(clause) and not _FOR_SOME_COUNTRIES.search(clause)
               for clause in re.split(r"[.;|]\s", section))


def _read_fee_cover(content: str, section: str) -> Optional[str]:
    """Who may pay the fee instead of the author, when the entry states an
    agreement or a waiver. ACM Open is one agreement for all ACM journals, so
    there the publisher is enough. "Publisher-level; check institutional
    library" is the template's own text and states nothing."""
    cells = [cell for cell in re.findall(r"^\|(?!\s*\**Model\b)[^|\n]*\|([^|\n]*)\|", section, re.MULTILINE)
             if not _TEMPLATE_CELL.fullmatch(cell) and not _NO_VALUE_CELL.match(cell)]
    routes = []
    publisher = table_cell(content, r"Publisher\b") or ""
    if re.match(r"\W*(?:Association for Computing Machinery|ACM\b)", publisher):
        routes.append("your institution has an ACM Open agreement")
    elif any(_AGREEMENT.search(cell) for cell in cells):
        routes.append("your institution has an open access agreement with the publisher")
    if any(_WAIVER.search(_NO_WAIVER.sub(" ", cell)) for cell in cells):
        routes.append("a waiver applies to you")
    return " or ".join(routes) or None


def read_open_access(content: str) -> OpenAccess:
    section = _extract_subsection(content, "Open Access")
    if not section:
        return OpenAccess()
    model_cell = table_cell(section, r"Model\b") or ""
    model = _oa_model_from_cell(model_cell) if model_cell else OA_UNKNOWN
    if model == OA_UNKNOWN and re.match(r"\$?\s*0\b", table_cell(section, "Subscription submission cost") or ""):
        model = OA_HYBRID
    usd = other = None
    for m in re.finditer(r"^\|\s*\**\s*(?:Standard )?APC\b[^|\n]*\|([^|\n]*)\|", section, re.IGNORECASE | re.MULTILINE):
        usd, other = parse_fee(m.group(1))
        other = parse_nt_fee(m.group(1)) or other
        if usd is not None or other:
            break
    if usd == 0 and model in (OA_HYBRID, OA_SUBSCRIPTION):
        # "None" on a subscription journal is the price of the subscription route.
        # Where no model is on record the 0 stays: no route costs the author anything.
        usd = None
    if model == OA_FULL and usd is None and not other and _NO_FEE_MODEL.search(model_cell):
        usd = 0
    return OpenAccess(model, usd, other,
                      model == OA_SUBSCRIPTION and bool(_NO_OA_ROUTE.search(section)),
                      _read_fee_cover(content, section) if model == OA_FULL else None,
                      model == OA_FULL and _waiver_is_open(section))


# ---------- Charges beside the open access fee ----------
#
# A journal can be free to publish in on the subscription route and still ask
# for money at submission or for every page. Until 2026-12-25 only
# cfp/official.py read those rows, so the scorer called the Journal of Financial
# Economics (USD 850 to submit) "$0 via subscription".

_MONEY = re.compile(
    r"(?<![A-Za-z$])(?P<c1>NT\s?\$|TWD|US\s?\$|\$|USD|£|GBP|€|EUR|CHF)\s*(?P<n1>\d[\d,]*)"
    r"|(?<![\d,.])(?P<n2>\d[\d,]*)\s*(?P<c2>TWD|USD|GBP|EUR|CHF)(?![A-Za-z\d])", re.IGNORECASE)

CHARGE_ALWAYS = "always"            # every author of a new paper pays it
CHARGE_UNLESS = "unless"            # the entry names authors who do not
CHARGE_CONDITIONAL = "conditional"  # only for extra length, colour or another choice
CHARGE_UNREAD = "unread"            # there is a charge, but its amount could not be read

# Sentences in a fee cell about something other than the price of a new paper.
_NOT_THE_PRICE = re.compile(
    r"(?<!not )\brefund(?:ed|s)?\b|(?<!not )\breturned\b|\breferees?\b|\breviewers\b|\breferee reports\b|donation|voluntary", re.IGNORECASE)
_STARTS_ON = re.compile(rf"\bfrom (\d{{1,2}}) ({'|'.join(_MONTH_NAMES)}) (\d{{4}})", re.IGNORECASE)
_NOBODY_PAYS = re.compile(
    r"\W*(?:none\b(?! (?:when|if|for|with|up to|stated)\b)|free\b(?! (?:for|to)\b)|"
    r"no (?:charge|fee|submission|general|separate|publication|author|article|processing|APC)\b)", re.IGNORECASE)
_NOT_RECORDED = re.compile(r"\W*(?:no fee is stated|no page charges; the page read does not name)", re.IGNORECASE)
_SOME_DO_NOT_PAY = re.compile(
    r"\bnone\b|\bfree (?:for|to)\b|\bwaive(?:d|rs?)\b|\bnot charged to\b|\bno fee for\b|\bexcept when\b|"
    r"\bunless all\b|authors outside the association", re.IGNORECASE)
_WHO = re.compile(
    r"member|low-income|low- |middle-income|student|hardship|unable to pay|subscription\b|"
    r"when the first author|its authors|outside the association", re.IGNORECASE)
_ONLY_SOMETIMES = re.compile(
    r"\b(?:over|beyond|above|further|additional(?! tax)|extra|exceed\w*|overage|over-?length|colou?r|"
    r"romanis\w+|editing|translation|proof)\b", re.IGNORECASE)


OVER_LENGTH = "over-length page charge"
DONATION = "a compulsory donation after acceptance, of an amount the author chooses"


@dataclass(frozen=True)
class Charge:
    """Money an author may owe beside the open access fee."""
    kind: str  # "submission fee", "publication fee", "page charge", "colour charge", "other charge", "donation", OVER_LENGTH
    applies: str
    text: str  # what the entry says, shortened
    currency: Optional[str] = None  # ISO code; None when no amount was read
    low: Optional[int] = None       # the lowest and the highest rate, equal when there is one
    high: Optional[int] = None
    per_page: bool = False
    free_pages: Optional[int] = None  # the charge starts after this many pages

    @property
    def due(self) -> bool:
        """Whether an ordinary paper owes it, unless its author is exempt."""
        return self.applies in (CHARGE_ALWAYS, CHARGE_UNLESS)

    @property
    def amount(self) -> str:
        if self.low is None:
            return "of an amount that was not read"
        spread = f"{self.currency} {self.low:,}" + (f" to {self.high:,}" if self.high != self.low else "")
        return spread + (" a page" if self.per_page else "")

    def describe(self) -> str:
        """"submission fee USD 100 to 300, not for every author"."""
        if self.applies == CHARGE_CONDITIONAL:
            if self.free_pages and self.low is not None:
                return (f"no page charge up to {self.free_pages} pages, then {self.currency} {self.low:,} "
                        "for each page beyond")
            if self.kind == OVER_LENGTH:
                return f"no page charge within the page limit; above it: {self.text}"
            return f"may charge in some cases: {self.text}"
        if self.kind == "donation":
            return f"{DONATION}: {self.text}"
        if self.applies == CHARGE_UNREAD:
            return f"may charge a {self.kind}: {self.text}"
        return f"{self.kind} {self.amount}" + (", not for every author" if self.applies == CHARGE_UNLESS else "")

    def as_dict(self) -> dict:
        return {"kind": self.kind, "applies": self.applies, "currency": self.currency, "low": self.low,
                "high": self.high, "per_page": self.per_page, "free_pages": self.free_pages, "text": self.text}


def _amounts(text: str, today: Optional[date] = None) -> dict[str, list[int]]:
    """{currency: [amounts]} that a charge cell gives for a new paper today."""
    # "USD 200 for each page over 10, imposed if the voluntary charge is not paid" does state a price.
    clauses = [re.sub(r"\([^()]*\bbefore\)", "", c)
               for c in re.split(r"[.;]\s", text)
               if not _NOT_THE_PRICE.search(re.sub("voluntary", "", c) if _PAGES_BEYOND.search(c) else c)]

    def started(clause: str) -> bool:
        m = _STARTS_ON.search(clause)
        return not m or date(int(m.group(3)), _MONTH_NAMES.index(m.group(2).capitalize()) + 1,
                             int(m.group(1))) <= (today or date.today())

    # A rate that starts later counts only when the cell gives no other.
    now = [c for c in clauses if started(c)]
    found: dict[str, list[int]] = {}
    for clause in now if any(_MONEY.search(c) for c in now) else clauses:
        for m in _MONEY.finditer(clause):
            code = _CURRENCY_CODE[re.sub(r"\s", "", m.group("c1") or m.group("c2")).upper()]
            value = int((m.group("n1") or m.group("n2")).replace(",", ""))
            if value:
                found.setdefault(code, []).append(value)
    return found


def _charge(kind: str, cell: str, applies: Optional[str] = None, per_page: bool = False) -> Charge:
    amounts = _amounts(cell)
    # US dollars when the cell has them, except beside New Taiwan dollars: there
    # they are the price for authors abroad.
    code = "USD" if "USD" in amounts and "TWD" not in amounts else next(iter(amounts), None)
    if applies is None:
        exempt = any(_SOME_DO_NOT_PAY.search(c) and _WHO.search(c) and "cannot be waived" not in c
                     for c in re.split(r"[.;]\s", cell) if not _NOT_THE_PRICE.search(c))
        applies = CHARGE_UNLESS if exempt else CHARGE_ALWAYS
    if code is None and applies != CHARGE_CONDITIONAL:
        applies = CHARGE_UNREAD
    values = amounts.get(code or "", [])
    beyond = _PAGES_BEYOND.findall(cell)
    # "over 10 (full papers), 15 (survey)": more than one limit, so the entry's words are shown.
    one_limit = len(beyond) == len(values) == 1 and not re.search(
        r"\bover \d+\b.*(?:\bover\b|,|\bor\b) \d+ (?:\(|for a )", cell, re.IGNORECASE)
    free_pages = int(beyond[0]) if applies == CHARGE_CONDITIONAL and one_limit else None
    return Charge(kind, applies, shorten(cell, 200), code, min(values, default=None),
                  max(values, default=None), per_page, free_pages)


_PAGES_BEYOND = re.compile(
    r"\bpages?\b[^.;,\d]{0,20}\b(?:over|beyond|above|after|exceeding|in excess of)\s+(?:the first\s+)?(\d+)\b", re.IGNORECASE)
_FREE_TO_BEGIN_WITH = re.compile(r"\b(?:none|free|no charge)\s+(?:for\s+)?(?:up to|the first)\s+\d+", re.IGNORECASE)


def _only_beyond_a_length(cell: str) -> bool:
    """Whether a page charge starts only after a number of free pages, in
    whatever order the cell says so ("none up to 12 pages; USD 175 a page after
    that"). "USD 15 a page; USD 100 for each page beyond 40" has no free page."""
    if _FREE_TO_BEGIN_WITH.search(cell):
        return True
    priced = [c for c in re.split(r"[.;]\s", cell) if _MONEY.search(c)]
    return bool(priced) and all(_PAGES_BEYOND.search(c) for c in priced)


def _without_voluntary(cell: str) -> str:
    """The cell without the clauses that price a charge nobody has to pay. "USD 200
    for each page over 10, imposed if the voluntary charge is not paid" stays:
    its price is the compulsory one."""
    clauses = [c for c in re.split(r"(?<=[.;])\s", cell)
               if not (_MONEY.search(c) and re.search(r"\b(?:voluntary|optional)\b", c, re.IGNORECASE)
                       and not _PAGES_BEYOND.search(c))]
    return " ".join(clauses).rstrip(" ;")


_EVERY_PAPER = re.compile(r"every accepted (?:manuscript|paper|article)", re.IGNORECASE)
_AT_SUBMISSION = re.compile(r"submission fee|(?:processing|handling|review) fee\b", re.IGNORECASE)
_PUBLICATION_FEE = re.compile(
    r"publication fee|(?:after|on|at) acceptance|\ban article\b|when the paper goes to", re.IGNORECASE)
# PNAS: a paper on the subscription route owes a fee of its own.
_DELAYED_ACCESS = re.compile(r"^\W*delayed open access\b", re.IGNORECASE)
_NOT_WITH_OPEN_ACCESS = re.compile(r"not for articles that pay the open access charge|^delayed open access", re.IGNORECASE)
_MUST_DONATE = re.compile(r"\bdonation is compulsory\b", re.IGNORECASE)
_PLUS_PER_PAGE = re.compile(r"\bplus (?=\S+ ?[\d,]+ for each (?:[\w-]+ )?page (?:over|beyond) \d)", re.IGNORECASE)
_NOT_THIS_ROWS_CHARGE = re.compile(
    r"\bno (?:submission|review)\b[^.;]*\bfees?\b|print colou?r|colou?r (?:figures|print\w*|in print)|"
    r"fees? (?:of [^.;]{1,12})?is separate\b", re.IGNORECASE)


# "Neither Submission Charges nor Article Processing Charges are required": said
# in the rows on open access. "No submission charge is stated" is no such statement.
_FREE_TO_SUBMIT = re.compile(
    r"\b(?:no|neither|without)\b[^.;|]{0,60}\b(?:submission|submit)\b|"
    r"\b(?:does not|do not|doesn't) charge\b[^.;|]{0,40}\bsubmission\b", re.IGNORECASE)
_ABOUT_MONEY = re.compile(r"\b(?:fees?|charges?|cost|payment)\b", re.IGNORECASE)
_NOT_FOUND_ONLY = re.compile(
    r"\b(?:is|was|are|were) (?:stated|mentioned|found|named|read|recorded)\b|\bdoes not (?:name|mention|say|state)\b|"
    r"\blists no\b|\bnone stated\b|\bstatement was\b", re.IGNORECASE)


def _states_free_submission(section: str) -> bool:
    return any(_FREE_TO_SUBMIT.search(clause) and _ABOUT_MONEY.search(clause) and not _NOT_FOUND_ONLY.search(clause)
               for clause in re.split(r"[.;|]", section))


def read_charges(content: str, model: str = OA_UNKNOWN) -> tuple[tuple[Charge, ...], Optional[str]]:
    """(charges, submission fee status). The status is "charged", "none", or
    None when the entry does not record whether a submission fee is asked for.

    Read from the rows "Submission fee", "Page charge", "Over-length page
    charge", "Other charges" and "Colour in print", and from the sentences of the APC row that name a charge
    which is not the price of open access.
    """
    charges: list[Charge] = []
    status = None
    cell = table_cell(content, r"Submission fee\b")
    if cell and re.match(r"\W*none stated\b", cell, re.IGNORECASE):
        status = "none"
    elif cell and not _NO_VALUE_CELL.match(cell) and not _NOT_RECORDED.match(cell):
        status = "none" if _NOBODY_PAYS.match(cell) else "charged"
        if status == "charged":
            charges.append(_charge("submission fee", cell))

    for label, kind in ((r"Page charges?\b", "page charge"), (r"Over-?length (?:page )?charges?\b", OVER_LENGTH),
                        (r"Other charges?\b", "other charge"), (r"Colou?r(?: in print)?\s*\*", "colour charge")):
        cell = table_cell(content, label)
        if not cell or _NO_VALUE_CELL.match(cell) or _NOBODY_PAYS.match(cell):
            continue
        required = _without_voluntary(cell)
        if _MONEY.search(cell) and not _MONEY.search(required):
            continue  # every price in the cell is voluntary
        cell = required
        sometimes = (kind in ("colour charge", OVER_LENGTH) or _ONLY_SOMETIMES.search(re.split(r"[;,]", cell)[0])
                     or kind == "page charge" and _only_beyond_a_length(cell))
        charges.append(_charge(kind, "colour in print, " + cell if kind == "colour charge" else cell,
                               CHARGE_CONDITIONAL if sometimes else None, kind in ("page charge", OVER_LENGTH)))

    apc = table_cell(_extract_subsection(content, "Open Access"), r"(?:Standard )?APC\b") or ""
    has_page = any(c.kind == "page charge" for c in charges)
    apc = re.sub(r"\ba voluntary\b[^,;.]*,\s*and\b", "", apc.replace("*", ""))
    for sentence in re.split(r"[.;]\s", apc):
        if _MUST_DONATE.search(sentence):
            charges.append(_charge("donation", sentence))
        if (not _MONEY.search(sentence) or _NOT_THE_PRICE.search(sentence)
                or _NOT_THIS_ROWS_CHARGE.search(sentence)):
            continue
        if len(parts := _PLUS_PER_PAGE.split(sentence)) == 2:  # "NT$3,000 on acceptance, plus NT$600 for each page beyond 18"
            sentence = parts[0].rstrip(" ,")
            charges.append(_charge("page charge", parts[1], CHARGE_CONDITIONAL, per_page=True))
        if _EVERY_PAPER.search(sentence) or _DELAYED_ACCESS.search(sentence):
            charges.append(_charge("publication fee", sentence))
        elif re.search(r"\bpage charge of\b", sentence, re.IGNORECASE):
            if not has_page:
                charges.append(_charge("page charge", sentence, per_page=True))
        elif _AT_SUBMISSION.search(sentence) and not re.search(r"publication fee|\bin all\b", sentence, re.IGNORECASE):
            if status is None:
                status = "charged"
                charges.append(_charge("submission fee", sentence))
        elif model == OA_UNKNOWN and _PUBLICATION_FEE.search(sentence):
            # A fee on every accepted paper is no option an author can decline.
            if re.search(r"\bin all\b", sentence):  # "US$290 in all for funded work or US$190 for unfunded: ..."
                charges.append(replace(_charge("publication fee", sentence.split(":")[0]), text=shorten(sentence, 200)))
                continue
            fee = parse_nt_fee(sentence) or parse_fee(sentence)
            if isinstance(fee, tuple):
                fee = f"USD {fee[0]:,}" if fee[0] else fee[1]
            if fee:
                amount = int(fee.split()[1].replace(",", ""))
                charges.append(Charge("publication fee", CHARGE_ALWAYS, shorten(sentence, 200),
                                      fee.split()[0], amount, amount))
        elif _ONLY_SOMETIMES.search(sentence) and re.search(
                r"\b(?:pages?|words|editing|translation)\b", sentence, re.IGNORECASE) and not re.search(
                r"\bpublication fee\b|article types?", sentence, re.IGNORECASE):
            charges.append(_charge("other charge", sentence, CHARGE_CONDITIONAL))
    if status is None and _states_free_submission(_extract_subsection(content, "Open Access") or ""):
        status = "none"
    return tuple(charges), status


def _extract_listed_apc(content: str) -> Optional[int]:
    """The price of open access in US dollars, or None."""
    return read_open_access(content).apc_usd


def effective_apc(journal: dict, oa_required: bool) -> Optional[int]:
    """What the author would pay in US dollars, or None when that is not known.

    - subscription, and hybrid when open access is not required: $0
    - hybrid when it is required, and full open access: the listed APC
    - unknown model: the listed APC only when open access is required, because
      nothing says that the fee is compulsory
    """
    model = journal.get("oa_model", OA_UNKNOWN)
    listed = journal.get("apc_usd_oa")
    if model == OA_SUBSCRIPTION:
        return 0
    if model == OA_HYBRID:
        return listed if oa_required else 0
    if model == OA_FULL:
        return listed
    if journal.get("apc_usd_subscription") is not None and not oa_required:
        return journal["apc_usd_subscription"]
    if listed == 0:  # "no fees or charges for publishing", whatever the model
        return 0
    return listed if oa_required else None


LISTED_LATER = "so it is listed after the venues you can afford without that"
# IJCAI's fee falls on nobody who submits one paper.
_EXEMPT_BY_DEFAULT = re.compile(r"except when none of its authors appears on another", re.IGNORECASE)


def _fee_needs_cover(paper: "Paper", journal: dict[str, Any]) -> bool:
    """The open access fee is above the budget, and the venue is kept only
    because an agreement or a waiver may pay it."""
    budget, other = paper.apc_budget, journal.get("apc_other")
    if (budget is None or journal.get("oa_model") != OA_FULL or not journal.get("fee_cover")
            or journal.get("fee_cover_open")):
        return False
    cost = effective_apc(journal, paper.oa_required)
    if cost is None:
        return budget == 0 and bool(re.search(r"[1-9]", other or ""))
    return cost > budget and not (other and budget)


def _charge_needs_exemption(paper: "Paper", charge: "Charge") -> bool:
    """The same for a submission fee or page charge that some authors do not pay."""
    if charge.applies != CHARGE_UNLESS or paper.apc_budget is None or _EXEMPT_BY_DEFAULT.search(charge.text):
        return False
    return paper.apc_budget == 0 or (charge.currency == "USD" and not charge.per_page and charge.low > paper.apc_budget)


def needs_waiver(paper: "Paper", journal: dict[str, Any]) -> bool:
    """Whether the budget is enough only when somebody else pays or lets the
    author off. Such a venue is kept, and ranking_key() puts it after those
    that fit the budget: until 2026-12-25 it was ranked as if it were free."""
    return _fee_needs_cover(paper, journal) or any(
        _charge_needs_exemption(paper, charge) for charge in journal.get("charges") or ())


def check_cost(paper: "Paper", journal: dict[str, Any]) -> tuple[Optional[str], Optional[str]]:
    """(elimination reason, note) for the budget and the open-access wish, each
    None when there is nothing to say. A price that is not known never
    eliminates, and never passes in silence."""
    model = journal.get("oa_model") or OA_UNKNOWN
    other = journal.get("apc_other")
    if paper.oa_required and model == OA_SUBSCRIPTION:
        if journal.get("no_oa_route"):
            return "no open access route; paper needs open access", None
        return None, "subscription journal; no open access option is recorded, ask before you submit"
    cost = effective_apc(journal, paper.oa_required)
    if cost and other and paper.apc_budget:
        # Two prices for two groups of authors ("NT$3,000 for authors living in
        # Taiwan, US$100 elsewhere"): which one applies is not known here.
        return None, f"fee {other}, or USD {cost:,} for some authors; only the second can be compared with your budget"
    if paper.apc_budget is not None and cost is not None and cost > paper.apc_budget:
        if model == OA_FULL and journal.get("fee_cover"):
            return None, (f"fee USD {cost:,} unless {journal['fee_cover']}; your budget is ${paper.apc_budget:,}"
                          + _after_fee_cover(journal))
        reason = f"APC {other or f'${cost:,}'} exceeds budget ${paper.apc_budget:,}"
        if paper.oa_required and model == OA_HYBRID:
            reason += " (hybrid OA path required — subscription path unavailable per user preference)"
        return reason, None
    if cost is not None:
        if model == OA_UNKNOWN and paper.oa_required and cost == 0:
            return None, "no fee to publish; the entry does not say whether open access is offered"
        return None, None
    if model == OA_UNKNOWN and not paper.oa_required:
        if paper.apc_budget is None or any(c.kind != "colour charge" for c in journal.get("charges") or ()):
            return None, None  # check_charges() says what is charged
        listed = journal.get("apc_usd_oa")
        fee = f"${listed:,}" if listed else other
        return None, (f"an open access fee of {fee} is listed, but not whether open access is optional; check it"
                      if fee else "cost not known; the entry does not say whether authors pay")
    if other:
        # No exchange rate is needed to see that a fee is more than nothing.
        if paper.apc_budget == 0 and re.search(r"[1-9]", other):
            if model == OA_FULL and journal.get("fee_cover"):
                return None, f"fee {other} unless {journal['fee_cover']}; your budget is $0" + _after_fee_cover(journal)
            return f"APC {other} exceeds budget $0", None
        return None, f"open access fee in {other.split()[0]} ({other}), not compared with a budget in US dollars"
    if model == OA_FULL:
        return None, "open access; fee not read, check it"
    return None, "open access fee not known, check it" + (
        "" if model == OA_HYBRID else "; the entry does not say whether open access is offered")


def _after_fee_cover(journal: dict[str, Any]) -> str:
    return ("; the entry records that authors who cannot pay do not have to" if journal.get("fee_cover_open")
            else f", {LISTED_LATER}")


def check_charges(paper: "Paper", journal: dict[str, Any]) -> tuple[Optional[str], list[str]]:
    """(elimination reason, notes) for submission fees, page charges and the
    like, which are owed whichever route to publication is chosen.

    A charge that every author pays counts against the budget. One that the
    entry waives for some authors, one that depends on length or on a choice,
    and one whose amount was not read are notes: nothing here says whether they
    apply to this author. The reasons begin with "APC", as check_cost()'s do,
    because the website sorts the reasons by how they begin.
    """
    budget = paper.apc_budget
    notes: list[str] = []
    fixed: list[Charge] = []  # what every author pays, in US dollars
    for charge in journal.get("charges") or ():
        if paper.oa_required and _NOT_WITH_OPEN_ACCESS.search(charge.text):
            continue
        if not charge.due:
            notes.append(charge.describe())
        elif budget is None:
            notes.append(charge.describe())
        elif charge.applies == CHARGE_UNLESS:
            if charge.currency != "USD" or charge.per_page or charge.high > budget:
                notes.append(f"{charge.kind} {charge.amount}, but not for every author; "
                             f"check whether you must pay it: {charge.text}")
                if _charge_needs_exemption(paper, charge):
                    notes.append(f"your budget is ${budget:,} and the {charge.kind} is {charge.amount} unless you are "
                                 f"exempt, {LISTED_LATER}")
        elif budget == 0:
            return f"APC aside, the {charge.kind} of {charge.amount} exceeds budget $0", []
        elif charge.currency != "USD" or charge.per_page:
            notes.append(f"{charge.kind} {charge.amount}, not compared with your budget of ${budget:,}")
        else:
            fixed.append(charge)
    if fixed:
        cost = effective_apc(journal, paper.oa_required) or 0
        if cost > budget:  # check_cost() has decided about this one
            cost = 0
        owed = " and the ".join(f"{c.kind} of {c.amount}" for c in fixed)
        if cost + sum(c.low for c in fixed) > budget:
            return (f"APC ${cost:,} plus the {owed} exceeds budget ${budget:,}" if cost else
                    f"APC aside, the {owed} exceeds budget ${budget:,}"), []
        if cost + sum(c.high for c in fixed) > budget:
            notes.append(f"{owed}; the highest rate is above your budget of ${budget:,}")
    return None, notes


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
        if value.startswith("yes") or re.match(
                r"conditional\b[^.]*\bnot allowed unless\b[^.]*\bpermission\b[^.]*\bgranted", value):
            return True
        if value.startswith("no"):
            return False
    return None


_NOT_ABOUT_THE_AUTHORS_TEXT = re.compile(
    r"\b(?:reviewers?|editors?)\b[^.;]{0,25}\b(?:must|may|should|can|cannot|are|is|use)\b|to prepare reviews|review reports?|"
    r"not in the live text|\b20\d\d (?:archive|wording)\b", re.IGNORECASE)
# The venue does not take text that an AI tool wrote, whether disclosed or not.
_AI_TEXT_BANNED = re.compile(
    r"may not be used to (?:create, )?(?:draft|write|generate)[^.;]{0,30}\bany part|"
    r"AI may not (?:write or draft major intellectual parts|"
    r"generate (?:substantive content|submission content|theories, arguments))|"
    r"should not use AI to draft the paper|AI may not write the paper in the author's place|"
    r"may not generate data[^.;]{0,30}\bcreate academic content|"
    r"writing with (?:LLMs|large language models|generative AI)[^.;]{0,50}\bnot allowed|"
    r"using (?:generative )?AI to (?:author|write) (?:articles|original text) is not permitted|"
    r"prohibited:[^.]{0,120}\b(?:producing written text|write main text)|"
    r"(?<!not )AI must not generate text\b|"
    r"(?:does not allow|prohibits) (?:the use of|using) AI to create article content|"
    r"forbids the use of (?:AI|artificial intelligence) in any|"
    r"with generative AI to generate new material is not permitted|"
    r"cannot consider papers that are composed by|"
    r"not used generative AI to contribute to the content|forbids AI drafting|"
    r"\bflat prohibition\b|(?<!not an )(?<!not )(?<!no )\boutright ban\b(?!(?:ned)? (?:found|stated))(?=, not conditional)",
    re.IGNORECASE)
# It takes AI for polishing the author's own wording and for nothing else in the text.
_AI_EDITING_ONLY = re.compile(
    r"AI use (?:is allowed )?only for copy ?editing or proofing|restricted to copyediting/readability only|"
    r"use AI only for correcting language|used solely to improve readability and language of the text|"
    r"used only to polish the language|used only for copyediting and readability|"
    r"\bonly to polish (?:the )?language\b[^.;]{0,40}\bnot to generate\b|"
    r"allowed only for organising literature, wording and English polishing|"
    r"not prohibited but only to improve the language|In the writing, AI may only improve|"
    r"AI played a significant role in any step[^.;]{0,40} except for translation and copyediting|"
    r"permitted for light editing only|restricts AI to checking completeness/readability", re.IGNORECASE)
# It limits such text without banning it: only when disclosed or revised, not a
# whole paper, or only to polish the author's own wording in a policy that is
# not clear or not current enough to say that nothing else is accepted.
_AI_TEXT_LIMITED = re.compile(
    r"(?:manuscripts|papers) substantively written by AI|content created by (?:generative )?AI is discouraged|"
    r"using AI to generate content is generally discouraged|use of AI to write sections of the manuscript is discouraged|"
    r"AI for substantial editing, rewriting or reorganising is strongly discouraged|"
    r"Using AI for arguments, proofs, examples or summaries of the literature is strongly discouraged|"
    r"not permitted to hand over to AI the development of theory|core authorial content generation|"
    r"take on primary authorship (?:responsibility|duties)|use is allowed only in the listed categories|"
    r"(?:papers|content|manuscripts)\W+(?:entirely |primarily |purely )?'?generated (?:by|using|with)'? (?:AI|an AI)[^.;]{0,60}not accepted|"
    r"(?:purely|entirely|primarily) (?:AI-)?generated|does not accept manuscripts primarily generated|"
    r"(?:without|not) (?:rigorous|proper) revision|without rigorous|unrevised AI|raw AI output|"
    r"may not be used to draft papers[^.;]{0,80}from a prompt|substantial portions of (?:the )?text|substitutive AI writing|write entire manuscripts|writing a first draft|"
    r"generating (?:primary manuscript text|manuscript sections)|AI-generated text[^.;]{0,60}not allowed unless|"
    r"substantially written by generative AI|uses AI too extensively|text is mostly made by AI|"
    r"text, figures or images made by AI tools cannot be used without|"
    r"In the writing, AI may only improve|may not write the whole paper|"
    r"entirely (?:developed or )?written by (?:AI|generative AI)|"
    r"may be used only for copyediting|allowed only for organising literature|should not be copied in full|"
    r"should not copy generative AI output straight|AI text may not be taken over without|"
    r"text produced by AI[^.;]{0,120}unless|to write the literature review|"
    r"AI-generated text[^.;]{0,60} usually be inappropriate|"
    r"writing (?:the )?results or (?:discussion|interpretations)|"
    r"\b(?:only|solely) (?:to|for) (?:improv\w+|correct\w+|polish\w*) (?:the |their )?(?:language|readability|English)", re.IGNORECASE)


# The rules under which a text drafted with AI is not accepted. The calls page
# (REFUSES_DRAFTS in demo/frontend/src/calls.ts) says "not allowed" for the same ones.
REFUSES_AI_DRAFTS = ("banned", "editing_only")


def _extract_ai_text_rule(content: str) -> Optional[str]:
    """"banned" when the AI Policy does not accept text written by AI at all,
    "editing_only" when it takes AI for language editing and not for drafting,
    "limited" when it accepts such text on conditions, None when it states none
    of these. What the entry quotes from an older copy of the policy is left out.

    A Leniency of 1 is the entry's own word for a ban. Sentences about what
    reviewers and editors may do, and bans on images or on AI as an author, are
    not about the author's text. Until 2026-12-22 no tool read any of this, so
    a paper written with AI was recommended to journals that refuse it.
    """
    section = _extract_subsection(content, "AI Policy")
    if not section:
        return None
    if re.match(r"1\b", table_cell(section, r"Leniency\b") or ""):
        return "banned"
    text = " ".join(re.split(r"\bOlder copy\b", cell)[0] for label in
                    (r"Summary\b", r"Explicit permission gate\b", r"Leniency\b") if (cell := table_cell(section, label)))
    clauses = [c for c in re.split(r"(?<=[.;])\s", text) if not _NOT_ABOUT_THE_AUTHORS_TEXT.search(c)]
    # Joined again: "Prohibited: a; b; producing written text" is one statement.
    text = " ".join(clauses)
    if _AI_TEXT_BANNED.search(text):
        return "banned"
    if _AI_EDITING_ONLY.search(text):
        return "editing_only"
    return "limited" if _AI_TEXT_LIMITED.search(text) else None


_AI_EDITING_BANNED = re.compile(
    r"not used generative AI to contribute to the content, style|"
    r"productive phase \(writing, revising, editing\)|"
    r"forbids the use of (?:AI|artificial intelligence) in any|"
    r"tools\b[^;]{0,140}\bare not permitted in preparing submissions", re.IGNORECASE)


def _bans_ai_editing(content: str) -> bool:
    """Whether the AI Policy refuses even AI that only polishes the author's
    wording. Most venues that refuse AI-written text allow that."""
    summary = table_cell(_extract_subsection(content, "AI Policy"), r"Summary\b")
    return bool(_AI_EDITING_BANNED.search(summary or ""))


_APPROVAL = re.compile(r"\bapprov\w*|\bIRBs?\b|review board|ethics clearance|ethics committee|ethical oversight", re.IGNORECASE)
_NO_APPROVAL_RULE = re.compile(
    r"\bno\b[^.;]{0,60}\b(?:rule|requirement|statement|wording|section|threshold|procedure)\b|contains no\b|"
    r"\bnot (?:found|required|present|asked|stated|read|located)\b|\boptional\b|has no separate|\bno such\b", re.IGNORECASE)


def _extract_irb_strictness(content: str) -> Optional[str]:
    """What the entry says about ethics approval for work with human subjects:
    "hard" when the cell says that work without approval is not considered,
    "strict" when approval or a statement of it is required, None otherwise."""
    cell = table_cell(_extract_subsection(content, "Practical Concerns"), r"IRB\b")
    if not cell or _NO_VALUE_CELL.match(cell):
        return None
    if re.search(r"(?:without|lacking|no) (?:\w+ ){0,3}approval[^.;]{0,60}"
                 r"(?:not (?:be )?(?:considered|reviewed|accepted)|(?:will be|are|is) rejected)", cell, re.IGNORECASE):
        return "hard"
    for clause in re.split(r"[.;]\s", cell):
        if _APPROVAL.search(clause) and not _NO_APPROVAL_RULE.search(clause) and re.search(
                r"\b(?:must|required?|requires?|needs?|strict|firm)\b|have been obtained|authors state that|should be approved", clause, re.IGNORECASE):
            return "strict"
    return "strict" if re.match(r"\W*(?:strict|hard|firm|required)\b", cell, re.IGNORECASE) else None


CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uac00-\ud7af]")


# Forms that no ending rule gives, and British spellings of words in the topic
# names. "nursing" is here because OpenAlex names the field by the work and
# authors name it by the people; -ing is not cut in general ("learning",
# "meaning" and "housing" are not "learn", "mean" and "house").
_WORD_FORMS = {
    "children": "child", "women": "woman", "men": "man", "people": "person", "lives": "life", "selves": "self",
    "wives": "wife", "mice": "mouse", "analyses": "analysis", "crises": "crisis", "theses": "thesis",
    "hypotheses": "hypothesis", "diagnoses": "diagnosis", "psychoses": "psychosis", "syntheses": "synthesis",
    "criteria": "criterion", "phenomena": "phenomenon", "curricula": "curriculum", "indices": "index",
    "matrices": "matrix", "viruses": "virus", "statuses": "status", "campuses": "campus", "biases": "bias",
    "movies": "movie", "cookies": "cookie", "calories": "calorie", "selfies": "selfie", "headaches": "headache",
    "series": "series", "species": "species", "news": "news", "lens": "lens",
    "behaviour": "behavior", "behavioural": "behavioral", "colour": "color", "labour": "labor",
    "neighbourhood": "neighborhood", "tumour": "tumor", "humour": "humor", "ageing": "aging",
    "modelling": "modeling", "counselling": "counseling", "programme": "program", "centre": "center",
    "defence": "defense", "paediatric": "pediatric", "paediatrics": "pediatric", "judgement": "judgment",
    "nursing": "nurse", "banking": "bank", "parenting": "parent", "engineer": "engineering",
    "adolescence": "adolescent",
}


def _word(w: str) -> str:
    """One lower-case word without its plural ending or its other spelling."""
    if w in _WORD_FORMS:
        return _WORD_FORMS[w]
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 4 and w.endswith(("sses", "ches", "shes", "xes")):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    if w.endswith("isation"):
        w = w[:-7] + "ization"
    return _WORD_FORMS.get(w, w)


def _words(text: str) -> list[str]:
    """Lower-case words in one form: "Older Adults" -> [older, adult], and
    "families" is "family" (until 2026-12-25 it was a word of its own, which no
    venue had). Every Chinese, Japanese or Korean character is a word of its
    own, because those scripts put no space between words."""
    return [_word(w) for w in re.findall(rf"{CJK.pattern}|(?:(?!{CJK.pattern})[^\W_])+", text.lower())]


def phrase_in(needle: list[str], haystack: list[str]) -> bool:
    """Whether the words of `needle` stand in `haystack`, whole and in order.
    Letters inside a word do not count: until 2026-12-22 "AI" matched "chain"
    and "age" matched 185 venues."""
    n = len(needle)
    return n > 0 and any(haystack[i:i + n] == needle for i in range(len(haystack) - n + 1))


def topics_overlap(a: str, b: str) -> bool:
    first, second = _words(a), _words(b)
    return phrase_in(first, second) or phrase_in(second, first)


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
_NOT_A_TOPIC = re.compile(r"^(\*|\(|not (tabulated|available)\b|topic\s*$)", re.I)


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


# scripts/spine/enrich_methodology_evidence.py rated some methods by counting a
# keyword in five years of a venue's articles. The count can show that a method
# is absent or rare (0, 1). Its 2 and 3 are capped and, in the entries' own
# words, "only rule out near-absence": weak support, see compute_score().
_AUTOMATED_RATING = "automated evidence-only estimate"


def _extract_methodology_scores(content: str, firm_only: bool = False) -> dict[str, int]:
    """Extract methodology receptiveness scores (0-5); with firm_only, without the
    automated ratings that are weak support."""
    section = _extract_subsection(content, "Methodological Preferences")
    if not section:
        return {}
    scores: dict[str, int] = {}
    for line in section.splitlines():
        match = re.match(r"\|\s*([^|]+?)\s*\|\s*([0-5])\s*\|", line)
        if match:
            if firm_only and _AUTOMATED_RATING in line and int(match.group(2)) > 1:
                continue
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


# What the labels in the entries' Sensitive Topics tables mean on the scale the
# scorer had: high 100, medium 60, low 20, looked for and not seen 30. The
# first pattern that matches the start of the label wins. How often each label
# is used: docs/status/PARSERS_2026-12.md.
_RECEPTIVENESS = [
    (r"not (?:accepted|welcome|considered|published)|refused|excluded|unwelcome", 0.0),
    (r"not counted|unclear|other\b", None),
    (r"untested|not (?:seen|observed|found|present)|none (?:in|seen|found)|absent", 30.0),
    (r"high|very high|(?:regularly|frequently|often|routinely) published|frequent\b|regular\b|"
     r"present\W+(?:frequent|substantial)|common|core\b|central|welcomed?|has its own special|special (?:issue|track)|strong", 100.0),
    (r"low|very low|rare|few\b|[^;]*\b(?:rarely published|absent)\b|present\b[^;]*\b(?:small(?:er)?|few(?:er)?|rare|low|once)\b|seldom|minor|marginal|"
     r"medium[- ]low|low[- ]medium", 20.0),
    (r"medium|moderate|mixed|occasional|present|sometimes|some\b|published|mentioned|invited|"
     r"named in|in (?:the )?(?:stated )?scope|in aims|stated in", 60.0),
]


def receptiveness_score(label: str) -> Optional[float]:
    """0-100 for a Sensitive Topics label, None when it records no answer."""
    text = _drop_source_notes(label).strip(" *").lower()
    if not text or _TEMPLATE_CELL.fullmatch(label):
        return None
    for pattern, score in _RECEPTIVENESS:
        if re.match(rf"\W*(?:{pattern})", text):
            return score
    return None  # pending, blank, not checked, or a wording nobody has mapped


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


_DURATION = re.compile(r"(\d+(?:\.\d+)?)\+?\s*(months?|mo\b|weeks?|wks?\b|days?)", re.IGNORECASE)
_WHOLE_REVIEW = re.compile(r"\btotal\b|accepted|\bmedian\b|\bto(?: the)? acceptance|submission[- ]to[- ]acceptance|acceptances", re.IGNORECASE)
_NOT_WHOLE_REVIEW = re.compile(
    r"first[- ](?:review|round|decision|editorial|response)|first \w+ (?:round|decision)|rounds? (?:of review )?~?$|desk|immediate|"
    r"initial|response|reject|publication|screening|\btarget\b|\bvolume\b|after acceptance|from (?:final )?acceptance|acceptance to\b|"
    r"to (?:first )?review\b|review phase|interquartile|\bIQR\b|\brange\b|withdraw|reviewer reports?$|r&r", re.IGNORECASE)


# "154 days, median for the previous 12 months": the window, not the review.
_TIME_WINDOW = re.compile(r"\b(?:previous|last|past|preceding|prior|over(?: the)?)\s*$", re.IGNORECASE)
# What the entry itself says about a figure it does not trust.
_DOUBTED_FIGURE = re.compile(
    r"\b(?:do(?:es)?|did) not fit\b|not the journal's own|without a traceable|forum commentary|"
    r"\b(?:implausib|unreliab)\w*", re.IGNORECASE)


def review_time_from_cell(cell: str) -> Optional[float]:
    """Months from submission to acceptance in a "Time to acceptance" cell, or
    None. query_journals.py reads the same cell through this function.

    Only a number that carries its own unit is a duration: the first bare
    number was often a sample size ("n = 3"). When the cell gives several
    durations, the one called total or tied to acceptance counts; a first
    round, a desk decision or the wait for publication never does. Until
    2026-12-22 the first duration was taken, so Mind had 6.3 months, its first
    round, and not its 14.4 in total.
    """
    text = _drop_source_notes(cell)
    if re.match(r"\W*(?:blank|pending|none\b|no\b|n/a|not |unknown)", text, re.IGNORECASE) or "no longer relied on" in text:
        return None
    text = " ".join(s for s in re.split(r"(?<=\.)\s+(?=[A-Z])", text) if not _DOUBTED_FIGURE.search(s))
    text = re.sub(r"\((?![^)]*\d\s*(?:month|mo\b|week|wk|day))[^()]*\)", " ", text)
    neutral, end, kind = None, 0, None
    for m in _DURATION.finditer(text):
        if _TIME_WINDOW.search(text[:m.start()]):
            continue
        gap, start = text[end:m.start()], end
        end = m.end()
        months = float(m.group(1)) / {"w": 4.345, "d": 30.44}.get(m.group(2)[0].lower(), 1.0)
        if not (start and len(gap.strip(" ~≈('\"")) == 0):  # "6.3 months (27 weeks)" is one figure
            before = re.split(r"[;,]\s|\.\s|\s/\s|\band\b", gap)[-1]
            after = re.split(r"[;,(]|\.\s|\.$|\s/\s|\band\b", re.sub(r"^\s*\([^)]*\)", "", text[m.end():]))[0]
            following = _DURATION.search(after)
            context = before + " " + (after[:following.start()] if following else after)
            kind = ("part" if _NOT_WHOLE_REVIEW.search(context) else
                    "whole" if _WHOLE_REVIEW.search(context) else "neutral")
        if kind == "whole":
            return months
        if kind == "neutral" and neutral is None:
            neutral = months
    return neutral


# ---------- Metrics and embargo ----------

def methodology_scores(content: str) -> dict[str, int]:
    """The 0-5 receptiveness of every row of Methodological Preferences."""
    return _extract_methodology_scores(content)


_CITEDNESS = r"2[- ]?y(?:ea)?r Mean Citedness"


def _leading_number(cell: Optional[str]) -> Optional[float]:
    """The number a cell opens with. A number further on belongs to a source or
    a note ("not collected 2026-12-16", "ATLAS_V2_DESIGN.md §6.1")."""
    if not cell or _NO_VALUE_CELL.match(cell):
        return None
    m = re.match(r"[\W_]*(\d[\d,]*(?:\.\d+)?)(?![-/]\d)", cell)
    return float(m.group(1).replace(",", "")) if m else None


def read_metrics(content: str) -> dict[str, Any]:
    """impact_factor, h_index, two_yr_citedness and quartile, None when the
    entry gives no value."""
    section = extract_h2_block(content, "Metrics") or content
    h = _leading_number(table_cell(section, r"h-index\b"))
    quartile = table_cell(section, r"(?:\w+ )?Quartile\b")
    if quartile and (_NO_VALUE_CELL.match(quartile) or re.search(r"unverified|not verified|SciRev", quartile, re.IGNORECASE)):
        quartile = None
    q = re.match(r"\W*(?:(?:Scopus|JCR|ESCI|SCImago|SJR|WoS|SSCI|SCIE|AHCI)[\s,:]*(?:\d{4}[\s,:]*)?)*Q([1-4])\b", quartile or "", re.IGNORECASE)
    return {
        "impact_factor": _leading_number(table_cell(section, r"(?:JCR |Journal )?Impact Factor\b")),
        "h_index": None if h is None else int(h),
        "two_yr_citedness": _leading_number(table_cell(section, _CITEDNESS)),
        "quartile": f"Q{q.group(1)}" if q else None,
    }


_ZERO_EMBARGO = re.compile(
    r"(?<!states )\bno embargo\b(?! (?:length|wording|figure)| (?:period )?(?:is |was |has been )?(?:stated|found|listed|given|appears|disclosed))|"
    r"without (?:an |any )?(?:restriction or )?embargo|zero[- ]embargo|embargo:\s*(?:0\b|none\b(?! stated))|free of payment and embargo",
    re.IGNORECASE)
_HAS_EMBARGO = re.compile(
    r"\b[1-9]\d?(?:\s*[-–]\s*\d+| to \d+)?[- ]month|after (?:an|the|\d+)\b[^.;]{0,20}\b(?:embargo|months)|yes, (?:with|after) (?:an )?embargo|"
    r"embargo:\s*[1-9]|(?:embargo|delayed)[^.;]{0,60}\b[1-9]\d? months|(?:an )?embargo of \d", re.IGNORECASE)


def zero_embargo(content: str) -> Optional[bool]:
    """Whether the ACCEPTED version may be public at once: True, False, or None
    when the entry does not say. "The submitted version has no embargo" is not
    an answer; nearly every publisher allows that."""
    section = _extract_subsection(content, "Preprint Policy") or ""
    rows = re.findall(r"^\|([^|\n]*(?:Post-acceptance|AAM|Accepted)[^|\n]*\|[^\n]*)$", section, re.IGNORECASE | re.MULTILINE)
    text = " ; ".join(_drop_source_notes(cell).strip(" *") for row in rows for cell in row.split("|")[1:])
    text = re.sub(r"\bearlier\b[^.;]*", "", text, flags=re.IGNORECASE)
    if not text or re.search(r"conflict, unresolved|varies by publisher|0-12 months", text, re.IGNORECASE):
        return None
    # "On a personal website with no embargo, in repositories after 12 months".
    if _HAS_EMBARGO.search(text):
        return False
    return True if _ZERO_EMBARGO.search(text) else None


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


# What `reporter` says when the report comes from a public log. The person is
# not named: their paper may be in anonymous review. The log's host tells two
# such reporters apart.
UNNAMED_REPORTER = "an author's public submission log"


def reporter_of(fields: dict[str, str]) -> str:
    """The reporter of one report line, as a key."""
    key = reporter_key(fields.get("reporter", ""))
    host = re.search(r"https?://([^/\s]+)", fields.get("via", ""))
    return f"{key} ({host.group(1).casefold()})" if key == UNNAMED_REPORTER and host else key


# An outcome that is not a decision yet.
OPEN_OUTCOME = re.compile(r"\b(?:under (?:review|revision|consideration)|with (?:the )?editor)\b|^\s*submitted\b", re.IGNORECASE)


def first_hand_items(content: str) -> list[dict[str, str]]:
    """The well-formed report lines, as field dicts with 'reporter' normalised."""
    items = []
    for line in first_hand_lines(content):
        if FIRST_HAND_ITEM.match(line):
            fields = report_fields(line)
            if fields.get("reporter"):
                fields["reporter"] = reporter_of(fields)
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


def language_unconfirmed(paper: "Paper", js: "JournalScore") -> bool:
    """The paper is in none but languages other than English, and nobody checked
    which languages the venue takes. It is never left out for that, but it comes
    after the venues known to take the paper."""
    return (js.language_class == LANG_UNVERIFIED
            and "English" not in {base_language(name) for name in paper.manuscript_languages})


# A topic listed by fewer venues than this counts as if so many listed it.
RAREST_COUNTED = 5
# Among three topics or more, one below this share of their mean rarity is a broad
# word beside narrow ones: "women" beside "maternal health" and "midwifery". Until
# 2027-01-01 it was a fifth of their sum: the same for three topics, but of four it
# took one a little commoner than the rest, and Labour Economics came last for a
# paper on the minimum wage.
BROAD_SHARE = 0.6
# Of two topics, one that this share of all venues lists is broad when the other is not.
BROAD_VENUES = 0.1


def _minor_topics(paper: "Paper", journals: list[dict[str, Any]], listed_by: dict[str, int]) -> list[str]:
    """The topics that say little about a venue which matches no other one."""
    topics = list(listed_by)
    if len(topics) > 2:
        rarity = {t: math.log(len(journals) / max(n, RAREST_COUNTED)) for t, n in listed_by.items()}
        return [t for t in topics if rarity[t] < BROAD_SHARE * sum(rarity.values()) / len(topics)]
    if len(topics) < 2:
        return []
    active = [j for j in journals if j.get("publication_status") not in NOT_A_TARGET | {DORMANT}]
    thin = {t for t in topics if sum((score_topic_density(replace(paper, topics=[t]), j) or 0) >= COVERED
                                     for j in active) < COVERING_VENUES}
    broad = {t for t in topics if listed_by[t] >= BROAD_VENUES * len(journals)}
    return [t for t in topics if any(t in group and len(group) == 1 for group in (thin, broad))]


def narrow_match(paper: "Paper", journal: dict[str, Any]) -> int:
    """How much later than the others of its group a venue comes because it
    matches little of the subject: 0 not, 1 later, 2 last.

    Two topics: 1 when the venue matches only the one that is broad or thinly
    covered. "Trust" has three venues, and one on social networks led for
    human-robot interaction and trust. Three or more: 1 when the strengths of its
    matches add up to no more than one topic can give, and 2 when it matches one
    broad topic only. The matches are added up and not counted, because two weak
    ones would beat a strong one: 4% of its articles on each of two topics put a
    journal on teaching first for older adults and voice assistants.

    The topic score is a mean and a quarter of the total, so without this a venue
    leads on one topic of three. How it was tested: docs/status/TOPIC_SHARE_2026-12.md.
    """
    if len(paper.distinct_topics) < 2:
        return 0
    strengths = topic_strengths(paper, journal)
    matched = {t: strengths[t] for t in paper.distinct_topics if strengths.get(t)}
    only_minor = len(matched) == 1 and set(matched) <= set(paper.minor_topics)
    if len(paper.distinct_topics) == 2:
        return int(only_minor)
    if not matched or sum(matched.values()) > 100.0:
        return 0
    return 2 if only_minor else 1


NOT_TAKEN_NOTE = "says that it does not take papers on {}, so it comes after the other venues on the subject"


def subject_not_taken(paper: "Paper", journal: dict[str, Any]) -> Optional[str]:
    """The subject of the paper that the venue says it does not take, or None.

    The venue's words must stand in the paper's: "translation" turns away
    "literary translation", and "foreign language teaching" does not turn away
    "language teaching", which is wider. A name that joins two subjects ("EFL/ESL
    Teaching and Learning") counts only when both are refused, because a journal
    that refuses English as a foreign language may well take English as an
    additional language."""
    refused = journal.get("subjects_not_taken") or {}
    for name in (paper.subjects or paper.topics) if refused else ():
        joined = re.search(r"\w+(?:/\w+)+", name)
        forms = [_words(name.replace(joined.group(), part)) for part in joined.group().split("/")] if joined else [_words(name)]
        found = [next((subject for subject, names in refused.items() if any(phrase_in(_words(n), form) for n in names)), None)
                 for form in forms]
        if all(found):
            return found[0]
    return None


MENTIONS = 2
# "Health insurance database" is where the data come from, not the subject.
SOURCES = {w for name in ("database", "claims", "data", "research database") for w in _words(name)}


def subjects_in_text(text: str, journals: Iterable[dict[str, Any]]) -> list[str]:
    """The names of refused subjects in a description or an abstract, when it
    says one subject at least twice in any of its names. Once is often said in
    passing: of 1,416 articles in the journals that refuse a subject, 12 name
    one, and 4 twice. The names found are returned, not the subject: one journal
    counts EFL as language teaching, and another that refuses language teaching
    does not say so."""
    words = _words(text)

    def mentions(name: str) -> int:
        wanted = _words(name)
        ends = (i + len(wanted) for i in range(len(words) - len(wanted) + 1) if words[i:i + len(wanted)] == wanted)
        return sum(end == len(words) or words[end] not in SOURCES for end in ends) if wanted else 0

    found: list[str] = []
    for names in {tuple(names) for journal in journals for names in (journal.get("subjects_not_taken") or {}).values()}:
        counts = {name: mentions(name) for name in names}
        if sum(counts.values()) >= MENTIONS:
            found += [name for name, n in counts.items() if n and name not in found]
    return sorted(found)


def moved_down(paper: "Paper", passing: list["JournalScore"], shown: int) -> list["JournalScore"]:
    """The venues that would be among the first `shown` if they took the subject.
    They are named to the reader: some would have gone there on their own."""
    if not any(js.not_taken for js in passing):
        return []
    before = sorted(passing, key=lambda js: ranking_key(paper, replace(js, not_taken=None)))
    return [js for js in before[:shown] if js.not_taken]


def ranking_key(paper: "Paper", js: "JournalScore") -> tuple[bool, bool, bool, bool, bool, bool, int, float, bool]:
    """Sort key for passing venues: score, with these exceptions.

    multilingual_venues "last" moves venues taking English and other languages
    behind the rest. And a venue whose topic table matches at least one of the
    paper's topics comes before every venue without a match: compute_score()
    lets the latter reach 50 on its other dimensions, and a weak match can end
    below that (docs/status/TOPIC_SHARE_2026-12.md). Venues with no topic table
    stay among those without a match, by score. A venue about which nothing is
    known has the neutral 50 and comes after the others that have it. Within each
    of these groups a venue that may be dormant comes after the active ones.
    Among the venues that match, and among those that do not, a venue of
    language_unconfirmed() comes after those known to take the paper, and one that
    fits the budget only with a waiver, an agreement or an exemption after those
    that fit it. For part of 2026-12-25 the language came before the subject, and
    a paper in Chinese on human-computer interaction was sent to a sports journal.
    Within all of these, a narrow_match() comes after a venue that matches more
    of the subject. A venue that says it does not take the subject comes after
    all the others that match it (subject_not_taken()).
    Scores are not changed.
    """
    return (paper.multilingual_venues == "last" and js.language_class == LANG_ENGLISH_AND_OTHER,
            topic_basis(paper, js) != TOPIC_MATCH,
            js.not_taken is not None,
            language_unconfirmed(paper, js),
            js.needs_waiver,
            js.publication_status == DORMANT,
            js.narrow_match,
            -js.score,
            not dimensions_with_data(js.dimension_scores))


def listed(paper: "Paper", passing: list["JournalScore"], count: int) -> list["JournalScore"]:
    """The first `count` of the ranked venues, without filling the list up. When
    fewer match the paper's topics, only those are given: in 466 searches for
    published papers 120 lists were filled up with 732 venues that matched
    nothing, and none was the journal of the paper (docs/status/SCORING_2026-12-31.md).
    When none matches, the list is as before and says so."""
    return ([js for js in passing if topic_basis(paper, js) == TOPIC_MATCH] or passing)[:count]


# A venue publishes much on a topic when topic_match_score() gives it this much,
# and a topic is covered when so many active venues do. Measured on 113 queries,
# labelled by docs/COVERAGE.md before their scores were seen. Of those with a topic
# that some entry lists, the warning is given for 1 of 64 on covered subjects and
# for 15 of 21 on subjects not covered. The first rule, a mean of 50 over the
# topics at the best venue, gave it for 4 and 8.
COVERED = 50.0
COVERING_VENUES = 3


def topic_strengths(paper: "Paper", journal: dict[str, Any]) -> dict[str, float]:
    """score_topic_density() for each of the paper's topics alone."""
    return {topic: score_topic_density(replace(paper, topics=[topic]), journal) or 0.0 for topic in paper.topics}


def ranking_warnings(paper: "Paper", results: list["JournalScore"], strengths: dict[Path, dict[str, float]],
                     topic_found: bool = True) -> list[str]:
    """What the reader must know before trusting the first places: that the
    subject is not covered here, that the paper's own limits removed the venues
    that cover it, and that a language was not confirmed. `results` holds the
    eliminated venues too, and `strengths` topic_strengths() by path.
    `topic_found` False: topic_messages() has said that no topic matched."""
    lines = []
    passing = [js for js in results if not js.eliminated]
    if not paper.topics:
        if topic_found:
            lines.append("WARNING: no topic was given, so this ranking says nothing about subject fit.")
    elif topic_found:
        active = [js for js in results if js.publication_status not in NOT_A_TARGET | {DORMANT}]
        left = [js for js in active if not js.eliminated]

        # A topic that no entry lists has its own warning, in topic_messages().
        listed = [t for t in paper.topics if any(strengths[js.path][t] > 0 for js in results)]

        def covering(topic: str, venues: list["JournalScore"]) -> int:
            return sum(strengths[js.path][topic] >= COVERED for js in venues)

        def covers(venues: list["JournalScore"]) -> bool:
            """At least half of the topics."""
            return 2 * sum(covering(t, venues) >= COVERING_VENUES for t in listed) >= len(listed)

        thin = [t for t in listed if covering(t, active) < COVERING_VENUES]
        named = ", ".join(f'"{t}" ({covering(t, active)})' for t in thin)
        strong = [js for js in active if max(strengths[js.path].values()) >= COVERED]
        lost = [js for js in strong if js not in left]
        kinds = Counter(elimination_kind(js.elimination_reason or "") for js in lost)
        why = f"{len(lost)} of the {len(strong)} venues that publish much on it (" + "; ".join(
            f"{kind}: {n}" for kind, n in kinds.most_common()) + ")"
        if not covers(active):
            lines.append("WARNING: the entries searched do not cover the subject well. Venues that publish much on "
                         f"each topic: {named}. Treat the first places as leads and not as recommendations.")
        elif not covers(left):
            lines.append(f"WARNING: the entries cover the subject, but the paper's limits ruled out {why}. Changing "
                         "a limit brings them back; the first places are what is left.")
        else:
            if thin:
                lines.append(f"Note: few venues here publish much on {named}, so the ranking rests on the other topics.")
            if 2 * len(lost) > len(strong):
                lines.append(f"Note: the paper's limits ruled out {why}.")

        # The venues that match more may come later for their language or cost.
        def matched(js: "JournalScore") -> int:
            return sum(strengths[js.path][t] > 0 for t in listed)

        ranked = sorted((js for js in left if matched(js)), key=lambda js: ranking_key(paper, js))
        if ranked and 2 * matched(ranked[0]) < len(listed):
            broader = [js.name for js in ranked if 2 * matched(js) >= len(listed)][:3]
            if broader:
                lines.append(f"Note: the first place matches {matched(ranked[0])} of the {len(listed)} topics. "
                             f"Venues that match more of them: {'; '.join(broader)}.")
    unconfirmed = [js for js in passing if language_unconfirmed(paper, js)]
    if unconfirmed:
        on_subject = [js.name for js in unconfirmed if topic_basis(paper, js) == TOPIC_MATCH]
        lines.append(f"WARNING: nobody has checked whether {len(unconfirmed)} of the {len(passing)} venues take "
                     f"manuscripts in {' or '.join(paper.manuscript_languages)}, and many of them publish in English "
                     "only. On the same subject they come after the venues known to take the paper; check the "
                     "journal's own page first."
                     + (f" {len(on_subject)} of them match the subject, the best being {'; '.join(on_subject[:3])}."
                        if on_subject else "")
                     + (" No venue on the subject is known to take the paper's language."
                        if on_subject and not any(topic_basis(paper, js) == TOPIC_MATCH and js not in unconfirmed
                                                  for js in passing) else ""))
    return lines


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


LEFT_OUT_AT_MOST = 2
# A venue that considers longer papers is kept for one up to a quarter too long.
SOFT_LIMIT_MARGIN = 1.25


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

    over_words = over_characters = scope_note = None
    left_out = " and ".join(journal.get("limit_leaves_out") or ())
    if words and word_limit and words > word_limit:
        # The author's count may hold what the venue does not count. Unknown must
        # not eliminate, but a paper over LEFT_OUT_AT_MOST times the limit would
        # need references longer than its text.
        if left_out and paper.word_count_includes_references is not False and words <= LEFT_OUT_AT_MOST * word_limit:
            scope_note = (f"word limit {word_limit:,} without {left_out}; the paper has {words:,} words, "
                          f"so check that it has at most {word_limit:,} when {left_out} are left out")
        elif journal.get("longer_papers") and words <= SOFT_LIMIT_MARGIN * word_limit:
            scope_note = (f"over the word limit ({word_limit:,}; the paper has {words:,}), but the entry says: "
                          f"\"{shorten(journal['longer_papers'], 160)}\"; ask before you submit")
        else:
            over_words = f"word_limit too low ({word_limit:,} < paper {words:,})"
    elif words and journal.get("article_word_limit") and words > journal["article_word_limit"]:
        scope_note = (f"over the {journal['article_word_limit']:,} words the entry gives for research articles; "
                      f"{word_limit:,} is its highest figure, so check that it applies to this paper")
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
    if scope_note:
        return None, scope_note

    if words and character_limit and not word_limit and not characters:
        return None, (f"length limit is {format_characters(character_limit)} for manuscripts in Chinese; "
                      "not compared with a count in words")
    if characters and word_limit and not character_limit:
        return None, f"length limit is {word_limit:,} words; not compared with a count in characters"
    return None, None


def constraint_notes(paper: Paper, journal: dict[str, Any]) -> list[str]:
    """What the user must check because the entry could not decide it: length,
    cost, ethics approval, AI text. None of these eliminates a venue."""
    notes = [check_length(paper, journal)[1], check_cost(paper, journal)[1], *check_charges(paper, journal)[1]]
    if paper.irb is False and journal.get("irb_strictness") == "strict":
        notes.append("asks for ethics approval for work with human participants; the paper has none, "
                     "so check whether an exemption applies")
    rule = journal.get("ai_text_rule")
    if paper.ai_use == AI_EDITING and rule == "banned" and not journal.get("ai_editing_banned"):
        notes.append("AI policy does not accept text written with AI; check that it allows language editing")
    elif paper.ai_use != AI_NONE and rule == "limited":
        notes.append("AI policy limits text written with AI; read it before you submit")
    if paper.ai_use == AI_EDITING and rule != "banned" and journal.get("has_ai_permission_gate"):
        notes.append("AI policy asks for permission; check whether language editing needs it")
    return [note for note in notes if note]


def check_hard_constraints(paper: Paper, journal: dict[str, Any]) -> Optional[str]:
    """Return elimination reason if hard constraint fails, else None."""
    status = journal.get("publication_status")
    if status in NOT_A_TARGET:
        note = journal.get("publication_status_note")
        reason = "no longer published" if status == CEASED else "not open to submissions"
        return reason + (f": {note}" if note else "")

    # Next, so that every venue in another language is counted as such by
    # language_left_out(), whatever else it would have failed on.
    excluded = language_exclusion(paper, journal)
    if excluded:
        return excluded[1]

    too_long = check_length(paper, journal)[0]
    if too_long:
        return too_long

    too_dear = check_cost(paper, journal)[0]
    if too_dear:
        return too_dear
    charged = check_charges(paper, journal)[0]
    if charged:
        return charged

    if paper.ai_use == AI_EDITING and journal.get("ai_editing_banned"):
        return "AI policy does not accept AI use, not even for language editing"
    if paper.ai_use == AI_DRAFTING and journal.get("has_ai_permission_gate"):
        return "AI policy requires explicit permission (user did not indicate willingness to email ahead)"
    if paper.ai_use == AI_DRAFTING and journal.get("ai_text_rule") in REFUSES_AI_DRAFTS:
        if journal["ai_text_rule"] == "editing_only":
            return "AI policy accepts AI for language editing only; AI drafted part of this paper"
        return "AI policy does not accept text written with AI; paper uses AI"

    # `is False`, not falsiness: None means "not stated", and treating that as
    # "no IRB" eliminated 33 journals — including TOCHI, IJHCS and Human-
    # Computer Interaction — for a purely theoretical paper that never raised
    # the question. The user never sees an eliminated venue, so it cannot be
    # overruled. Unknown must not eliminate.
    if paper.irb is False and journal.get("irb_strictness") == "hard":
        return "IRB hard requirement; paper has no IRB"

    return None


# ---------- Scoring ----------


def is_trace(count: int, total: int) -> bool:
    """A topic on so few of a large venue's articles that it is no evidence of
    what the venue publishes: OpenAlex put 28 articles of Phronesis, a journal
    of ancient philosophy, under organic chemistry. All three limits must be met,
    so that every row of a small journal counts, and so do 400 of 40,000.
    What this changes: docs/status/PARSERS_2026-12.md."""
    return total >= TRACE_MIN_ARTICLES and count < TRACE_COUNT and count < TRACE_SHARE * total


def topic_match_score(count: float, total: float) -> float:
    """0-100 for a matched topic on `count` of the venue's `total` articles.

    Full marks when the topic makes up a tenth of the articles; 90 when it
    reaches 500 articles whatever the share; less in proportion. The fewer
    articles the table covers, the closer the share result stays to the neutral
    50, so 5 of 10 scores 58 and 250 of 500 scores 95. Until later on 2026-12-22
    500 articles gave full marks too, so AAAI (4.8% of its papers) tied with ACL
    (35%) on a language-technology topic.
    """
    if total <= 0:
        return NAME_ONLY_TOPIC_MATCH
    by_share = 100.0 * min(1.0, count / total / TOPIC_FULL_SHARE)
    by_share = ((total * by_share + TOPIC_PRIOR_ARTICLES * NAME_ONLY_TOPIC_MATCH)
                / (total + TOPIC_PRIOR_ARTICLES))
    return max(by_share, min(TOPIC_COUNT_MARKS, 100.0 * count / TOPIC_FULL_COUNT))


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
    rows += [(topic, 0.0 if is_trace(count, listed) else topic_match_score(count, listed))
             for topic, count in counted if topic not in stated]
    rows += [(topic, NAME_ONLY_TOPIC_MATCH) for topic in named if topic not in stated]

    listed_words = [(_words(topic), score) for topic, score in rows]

    def best_of(names: list[str]) -> float:
        wanted = [_words(name) for name in names]
        return max((score for topic, score in listed_words
                    if any(phrase_in(w, topic) or phrase_in(topic, w) for w in wanted)), default=0.0)

    def best(paper_topic: str) -> float:
        """The best row for the topic as written, or for a name it stands for."""
        loose = paper.loose_aliases.get(paper_topic, [])
        close = [name for name in paper.topic_aliases.get(paper_topic, ()) if name not in loose]
        return max(best_of([paper_topic, *close]), LOOSE_MATCH * best_of(loose))

    # A paper topic that matches none of the listed topics scores 0; that is
    # evidence the venue's main topics do not include it.
    return sum(map(best, paper.topics)) / len(paper.topics)


def topic_portions(journal: dict[str, Any]) -> dict[str, float]:
    """What part of the articles in the venue's table each topic has; the parts add up to 1."""
    shares = {topic: count / total for topic, count, total in journal.get("topic_shares") or [] if total}
    counted = journal.get("topics") or []
    listed = sum(count for _, count in counted)
    shares.update({topic: count / listed for topic, count in counted
                   if topic not in shares and not is_trace(count, listed)} if listed else {})
    for topic in journal.get("topic_names") or []:
        shares.setdefault(topic, TOPIC_FULL_SHARE)
    whole = sum(shares.values())
    return {topic: share / whole for topic, share in shares.items()} if whole else {}


def set_near_topics(paper: Paper, journals: list[dict[str, Any]], names: dict[str, set[str]]) -> None:
    """Work out paper.near_topics. `names`: the topic names that each of the
    paper's topics stands for.

    Two topic names are near when the same venues publish on both, measured as the
    cosine of their shares. Of three topics or more, one is left at nothing when the
    venues that list it publish nothing near any other topic of the paper, and two
    others do go together: it is often one that was read into the paper by its wording.
    "Water Governance and Infrastructure", for a field experiment on a water tax, is
    listed by three journals of anthropology, and they came before journals of
    environmental economics."""
    paper.near_topics = {}
    if len(journals) < NEARNESS_VENUES:
        return
    tables = [topic_portions(journal) for journal in journals]
    lengths: Counter = Counter()
    for table in tables:
        lengths.update(table)
    by_topic = {topic: [table for table in tables if not wanted.isdisjoint(table)] for topic, wanted in names.items()}
    for topic, wanted in names.items():
        near: dict[str, float] = {}
        for name in wanted:
            together: dict[str, float] = {}
            for table in by_topic[topic]:
                if name in table:
                    root = math.sqrt(table[name])
                    for other, share in table.items():
                        together[other] = together.get(other, 0.0) + root * math.sqrt(share)
            for other, amount in together.items():
                near[other] = max(near.get(other, 0.0), amount / math.sqrt(lengths[name] * lengths[other]))
        paper.near_topics[topic] = near

    def reach(topic: str, other: str) -> float:
        """How near the venues that list `topic` are to `other`, in all they publish."""
        weights = [max(table.get(name, 0.0) for name in names[topic]) for table in by_topic[topic]]
        found = [nearness_of(table, paper.near_topics[other]) for table in by_topic[topic]]
        return sum(w * n for w, n in zip(weights, found)) / sum(weights) if weights else 0.0

    linked = {topic for topic in names for other in names
              if topic != other and max(reach(topic, other), reach(other, topic)) >= LINKED}
    if len(linked) >= 2:
        paper.near_topics.update({topic: {} for topic in names if topic not in linked})


def nearness_of(portions: dict[str, float], near: dict[str, float]) -> float:
    """The mean over a venue's articles of how near their topics are to one topic, 0-1."""
    return sum(share * near.get(topic, 0.0) for topic, share in portions.items())


def score_nearness(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 for how near all that the venue publishes is to the paper's topics, or
    None when that was not worked out. A table of topics names about ten, and a
    paper's topic may miss it by a name: this sees that a journal of labour
    economics is near "Employment and Welfare Studies" although it does not list it."""
    if not paper.near_topics:
        return None
    portions = topic_portions(journal)
    found = (nearness_of(portions, near) for near in paper.near_topics.values())
    return 100.0 * sum(min(1.0, value / NEARNESS_FULL) for value in found) / len(paper.near_topics)


def score_methodology(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 methodology receptiveness (0-5 in TEMPLATE), or None if unknown."""
    if not paper.methodology or not journal.get("methodology_scores"):
        return None
    # No row for this method is a genuine absence of evidence about it, not a
    # middling rating.
    score = methodology_level(journal["methodology_scores"], paper.methodology)
    return None if score is None else (score / 5.0) * 100


# Names authors use -> names the entries use for the same method.
METHOD_NAMES = {
    "phenomenology": ("phenomenological",), "phenomenological": ("phenomenology",),
    "rct": ("randomized controlled trial", "quantitative experimental", "experiment"),
    "randomised controlled trial": ("quantitative experimental", "experiment"),
    "randomized controlled trial": ("quantitative experimental", "experiment"),
    "clinical trial": ("quantitative experimental", "experiment"),
    "philosophical": ("philosophical argument", "conceptual"), "interview": ("qualitative interviews",),
    "questionnaire": ("survey",), "scoping review": ("systematic review", "literature review"),
}


def methodology_level(scores: dict[str, int], method: str) -> Optional[int]:
    """The 0-5 rating of the row for `method`: the row with exactly that name,
    else one with it as a whole word, else one with a word that begins with it,
    else the same for its other names in METHOD_NAMES. The first row merely
    containing the letters used to win, so an ethnography was scored by the row
    for autoethnography."""
    rows = [(_words(label), score) for label, score in scores.items()]
    others = next((names for name, names in METHOD_NAMES.items() if _words(name) == _words(method)), ())
    for name in (method, *others):
        wanted = _words(name)
        for fits in (lambda label: label == wanted,
                     lambda label: phrase_in(wanted, label),
                     lambda label: len(wanted) == 1 and any(w.startswith(wanted[0]) for w in label)):
            for label, score in rows:
                if wanted and fits(label):
                    return score
    return None


def method_warning(paper: Paper, journals: Iterable[dict[str, Any]]) -> list[str]:
    """A sentence when no entry rates the paper's method under that name, so
    that "no data" at every venue is not taken for a gap in the entries."""
    if not paper.methodology:
        return []
    rated = [j["methodology_scores"] for j in journals if j.get("methodology_scores")]
    if not rated or any(methodology_level(scores, paper.methodology) is not None for scores in rated):
        return []
    return [f'WARNING: no entry rates the method "{paper.methodology}" by that name, so the method counts for '
            "nothing here. Names in use: qualitative interviews, case study, ethnography, mixed methods, survey, "
            "quantitative experimental, meta-analysis, theoretical."]


def score_sensitive_topics(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 sensitive-topic tolerance: the mean over the paper's sensitive
    topics for which the entry records an answer. None when it records none,
    and None when the paper has nothing sensitive in it. The latter was a
    constant 100 for every venue until 2026-12-22, which said nothing about any
    of them and counted as evidence.
    """
    levels = journal.get("sensitive_topics") or {}
    found = []
    for topic in paper.sensitive_content:
        # The exact row first, then any row the words overlap with.
        rows = sorted(levels, key=lambda label: _words(label) != _words(topic))
        scores = (receptiveness_score(levels[label]) for label in rows if topics_overlap(topic, label))
        found.append(next((score for score in scores if score is not None), None))
    known = [score for score in found if score is not None]
    return sum(known) / len(known) if known else None


def score_voice(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 first-person acceptance, or None if the entry does not say.

    Unfilled for 59.6% of the corpus (2026-07-30), so a fabricated neutral
    here was one of the largest sources of invented score.
    """
    fp_score = journal.get("first_person_acceptance")
    return None if fp_score is None else (fp_score / 5.0) * 100




def _mentions_any(text: Optional[str], needles: list[str]) -> bool:
    if not text or not needles:
        return False
    # A search pattern the entry quotes (`well-being|burnout|emotion`) is how
    # something was counted, not whom the venue suits.
    text = re.sub(r"`[^`\n]*`", " ", text)
    words = _words(text)
    # Whole words, so that "theoretical" is not found in "atheoretical". Chinese,
    # Japanese and Korean have no spaces between words, so there the letters are
    # compared, from two characters on.
    return any((n.lower() in text.lower() and len(n) > 1) if CJK.search(n)
               else len(n) > 3 and phrase_in(_words(n), words) for n in needles)


def _excludes_any(text: Optional[str], needles: list[str]) -> bool:
    """Whether a Not Recommended For list names one of the needles as what is
    not recommended. Each item says that first and explains it after a colon,
    and what follows "without" is what the venue wants: "Case studies without a
    theoretical contribution: ..." does not turn away theoretical work."""
    subjects = [re.split(r":\s|\b(?:without|with (?:no|little)|lacking|that lacks?|unless|rather than|instead of|has no|have no)\b",
                         line, maxsplit=1, flags=re.IGNORECASE)[0]
                for line in (text or "").splitlines()]
    return _mentions_any("\n".join(subjects), needles)


def score_strategic(paper: Paper, journal: dict[str, Any]) -> Optional[float]:
    """0-100 combining review speed with the hand-written Strategic Notes.

    Each component contributes only when it has something to say, and the
    result is the mean of whatever spoke. None when nothing did.
    """
    parts: list[float] = []

    if paper.timeline_priority == "fast":
        review_time = journal.get("review_time_months")
        if review_time is not None:
            # 3 months or less → 100; 12 months → 0
            parts.append(max(0.0, min(100.0, 100 - (review_time - 3) * (100.0 / 9.0))))

    # An exclusion naming this paper's methodology or topic is a strong
    # negative: the entry saying in so many words who should not submit.
    signals = ([paper.methodology] if paper.methodology else []) + list(paper.topics)
    signals = [s for s in signals if s]
    if signals:
        # A restriction that does not name this paper says nothing about it, so
        # it adds nothing.
        #
        # Hard Blockers are not searched for words: in all 14 that contain
        # "theoretical" the sentence asks for theory. Their text is passed on
        # for the reader instead (2026-12-22).
        if _excludes_any(journal.get("not_recommended_for"), signals):
            parts.append(15.0)
        # Best Suited For speaks only when it names one of the paper's topics
        # (2026-12-30). It also gave 100 for the method alone and 55 for naming
        # neither, so venues that merely had the list passed venues that publish
        # more on the topic: docs/status/SCORING_2026-12-30.md.
        topics = [t for t in paper.topics if t]
        if topics and _mentions_any(journal.get("best_suited_for") or "", topics):
            parts.append(100.0)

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
    # A match on a topic that goes with no other one of the paper counts in part.
    lone = [topic for topic, near in paper.near_topics.items() if not near] if dims["topic_density"] else []
    if lone:
        strengths = topic_strengths(replace(paper, topics=lone), journal)
        dims["topic_density"] -= (1 - LONE_MATCH) * sum(strengths.values()) / len(paper.topics)
    # A venue that matches one of the topics is also judged by the rest of what it
    # publishes (2027-01-01). One that matches none stays at 0: nearness orders the
    # venues on the subject and does not make one.
    nearness = score_nearness(paper, journal) if dims["topic_density"] else None
    if nearness is not None:
        dims["topic_density"] = (1 - NEARNESS_PART) * dims["topic_density"] + NEARNESS_PART * nearness
    known = {k: v for k, v in dims.items() if v is not None}
    if not known:  # nothing for it and nothing against it
        return SHRINKAGE_PRIOR, dims
    if sum(weights[k] for k in known) <= 0:
        return 0.0, dims
    total = _shrunk_mean(dims, weights)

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
    #
    # Weak support may lower a score by any amount and raise it by a little
    # (2026-12-30). It is the strategic part (one topic found in a list, or a
    # review time) and a method rating that only counted a keyword. Beside a weak
    # topic match alone the first made up 38% of the score and the second 44%: a
    # venue with 1 article in 200 on the topic went from 14 to 46.
    firm = {**dims, "strategic_factors": None}
    if "firm_methodology_scores" in journal:
        firm["methodology_fit"] = score_methodology(
            paper, {**journal, "methodology_scores": journal["firm_methodology_scores"]})
    if firm != dims and sum(weights[k] for k, v in firm.items() if v is not None) > 0:
        total = min(total, _shrunk_mean(firm, weights) + WEAK_SUPPORT_GAIN)

    # The same limit for all that is not the topic (2027-01-01). Most entries have
    # no rating of methods, and a good one beside a weak topic match came before a
    # specialist without: a journal with a topic part of 5 scored 38 for a paper on
    # the minimum wage, and Labour Economics, with 24, scored 24.
    # A venue without a match is held back below, and by ranking_key().
    if dims["topic_density"] and weights["topic_density"] > 0:
        total = min(total, dims["topic_density"] + BESIDE_TOPIC_GAIN)

    # No topic evidence, no promotion (2026-11-25). When the paper names topics
    # and a journal has no topic table, topic_density is dropped like any other
    # unknown dimension. What is left can be two dimensions that do not depend
    # on the paper's subject at all (sensitive_topic_tolerance is 100 for every
    # journal when the paper has no sensitive content; strategic_factors was
    # then cost and word limit), so an unrelated journal with 30% coverage scored 61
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


def _shrunk_mean(dims: dict[str, Optional[float]], weights: dict[str, float]) -> float:
    """The weighted mean of the known dimensions, pulled down towards the prior
    by the share that is unknown; compute_score() says why only down."""
    known = {k: v for k, v in dims.items() if v is not None}
    observed = sum(v * weights[k] for k, v in known.items()) / sum(weights[k] for k in known)
    coverage = score_coverage(dims, weights)
    return min(observed, coverage * observed + (1 - coverage) * SHRINKAGE_PRIOR)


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


def dimensions_with_data(dims: dict[str, Optional[float]]) -> int:
    """How many of the six dimensions the entry had data for."""
    return sum(v is not None for v in dims.values())


# ---------- File discovery ----------


JOURNALS_ROOT = Path(__file__).resolve().parents[1] / "references" / "journals"


def field_of(path: Path, journals_root: Path) -> str:
    """The folder an entry is in, below the root: "hci", "conferences/hci"."""
    try:
        return path.resolve().parent.relative_to(journals_root.resolve()).as_posix()
    except ValueError:
        return path.parent.name


def in_field(entry_field: str, wanted: str) -> bool:
    """"conferences" takes in "conferences/hci"; "hci" is the journals only."""
    wanted = wanted.strip().strip("/").replace("\\", "/")
    return entry_field == wanted or entry_field.startswith(wanted + "/")


def entry_files(journals_root: Path, fields: Optional[list[str]] = None) -> list[Path]:
    """The entries under the root, or those in the given folders. The one
    collector of fit_score.py, query_journals.py and similar_journals.py."""
    files = sorted(p for p in journals_root.rglob("*.md") if p.name != "README.md")
    if fields:
        files = [p for p in files if any(in_field(field_of(p, journals_root), f) for f in fields)]
    return files


def unknown_fields(journals_root: Path, fields: list[str]) -> Optional[str]:
    """A message naming the fields that have no entries, or None."""
    folders = sorted({field_of(p, journals_root) for p in entry_files(journals_root)})
    missing = [f for f in fields if not any(in_field(folder, f) for folder in folders)]
    if not missing:
        return None
    folders += sorted({f.split("/")[0] for f in folders if "/" in f} - set(folders))
    return f"No entries in {', '.join(missing)}. Fields: {', '.join(sorted(folders))}"


def collect_journals(paper: Paper, journals_root: Path) -> list[Path]:
    """Find candidate journals based on the paper's field preference."""
    return entry_files(journals_root, paper.fields)


# ---------- Ordinary topic words (command line only) ----------

TOPIC_WORDS_PATH = Path(__file__).resolve().parents[1] / "references" / "topic_words.json"


# Words that join a topic's own words and say nothing about its subject.
_JOINING_WORDS = frozenset("a an and at by for from in of on or the to with".split())


# A topic name that fewer venues than this list may be an accident of wording, so
# the keywords are searched too.
FEW_VENUES = 10
# With fewer venues than this, the topic names that hold the word are no guide at all.
ACCIDENTAL_VENUES = 5
LOOSE_MATCH = 0.5
# So many of a topic's 25 keywords or so hold the author's word when the topic is about it.
KEYWORDS_AROUND = 3


def load_topic_words() -> dict[str, Any]:
    """{"synonyms": {phrase: [names]}, "topics": {topic name: "keyword; ..."}},
    empty when the file is not there: matching by name still works then."""
    try:
        return json.loads(TOPIC_WORDS_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"synonyms": {}, "topics": {}}


def topic_rows(journal: dict[str, Any]) -> list[str]:
    """The topic names of a venue that can count as a match."""
    counted = journal.get("topics") or []
    listed = sum(count for _, count in counted)
    return ([topic for topic, count in counted if not is_trace(count, listed)]
            + [topic for topic, _, _ in journal.get("topic_shares") or []]
            + list(journal.get("topic_names") or []))


def expand_topics(paper: Paper, journals: list[dict[str, Any]],
                  words: Optional[dict[str, Any]] = None) -> dict[str, dict[str, list[str]]]:
    """Find what the paper's own words are called in the entries.

    Sets paper.topic_aliases and returns, for every topic of the paper,
    {"read_as": topic names used as well, "nearest": suggestions, "venues": how
    many venues list it}. A word that stands in the topic names of FEW_VENUES
    venues needs nothing. Otherwise the topics that have it as an OpenAlex
    keyword are used as well: those with exactly that keyword, else those with a
    longer one around it. Until 2026-12-25 a single direct match switched this
    off, and "women" stood for two venues. When ACCIDENTAL_VENUES or more list the
    word itself, the topics found by keyword are kept below them
    (paper.loose_aliases): "nursing" also finds medical ethics. Topic names that hold all the words in
    another order are used too: "philosophy of education" stands for "Pragmatism
    in Philosophy and Education". "nearest" is filled only when no venue matches.
    """
    words = load_topic_words() if words is None else words
    listings = [set(topic_rows(journal)) for journal in journals]
    names = {name: _words(name) for listing in listings for name in listing}
    synonyms = {" ".join(_words(key)): value for key, value in words["synonyms"].items()}
    keywords = {name: [_words(k) for k in words["topics"].get(name, "").split(";")] for name in names}

    def named(phrase: str) -> list[str]:
        wanted = _words(phrase)
        return [name for name, listed in names.items() if phrase_in(wanted, listed) or phrase_in(listed, wanted)]

    def venues(found: list[str]) -> int:
        return sum(not listing.isdisjoint(found) for listing in listings)

    report = {}
    same: set[tuple[frozenset, frozenset]] = set()
    stands_for: dict[str, set[str]] = {}
    paper.distinct_topics, paper.minor_topics = [], []
    given, paper.topics = paper.topics, [t for t in paper.topics if set(_words(t)) - _JOINING_WORDS]
    for topic in given:
        wanted = _words(topic)
        if topic not in paper.topics:  # "and" stood in 300 topic names
            report[topic] = {"read_as": [], "loose": [], "nearest": [], "matches": False, "venues": 0,
                             "ignored": True}
            continue
        direct = named(topic)
        read_as = [name for phrase in synonyms.get(" ".join(wanted), []) for name in named(phrase)]
        # One venue is asked about at a time by query_calls.py: there "few" is none.
        few = min(FEW_VENUES, len(journals))
        established = venues(direct + read_as) >= ACCIDENTAL_VENUES
        by_keyword: list[str] = []
        if venues(direct + read_as) < few:
            by_keyword = [name for name in names if wanted in keywords[name]]
        if venues(direct + read_as + by_keyword) < few and wanted:
            # A longer keyword around one word says little; several do.
            needed = 1 if len(wanted) > 1 and not direct else KEYWORDS_AROUND
            by_keyword += [name for name in names
                           if sum(phrase_in(wanted, k) for k in keywords[name]) >= needed]
        loose = sorted(set(by_keyword) - set(direct) - set(read_as)) if established else []
        read_as += by_keyword
        subject = set(wanted) - _JOINING_WORDS
        if not direct and len(subject) > 1:
            read_as += [name for name, listed in names.items() if subject <= set(listed)]
            if not read_as:
                read_as = [name for name in names if any(subject <= set(k) for k in keywords[name])]
        read_as = sorted(set(read_as) - set(direct))
        if read_as:
            paper.topic_aliases[topic] = read_as
        if loose:
            paper.loose_aliases[topic] = loose
        nearest: list[str] = []
        if not direct and not read_as:
            def closeness(name: str) -> tuple[int, float]:
                about = set(names[name]).union(*map(set, keywords[name]))
                return (len(set(wanted) & about),
                        difflib.SequenceMatcher(None, topic.lower(), name.lower()).ratio())
            nearest = sorted(names, key=closeness, reverse=True)[:3]
        listed_by = venues(direct + read_as)
        if listed_by and (frozenset(direct + read_as), frozenset(loose)) not in same:
            same.add((frozenset(direct + read_as), frozenset(loose)))
            paper.distinct_topics.append(topic)
            stands_for[topic] = {*direct, *read_as}
        report[topic] = {"read_as": read_as, "loose": loose, "nearest": nearest, "matches": bool(direct or read_as),
                         "venues": listed_by}
    paper.minor_topics = _minor_topics(paper, journals, {t: report[t]["venues"] for t in paper.distinct_topics})
    set_near_topics(paper, journals, stands_for)
    return report


def topic_messages(report: dict[str, dict[str, Any]]) -> list[str]:
    """expand_topics()'s report in sentences."""
    lines = []
    for topic, found in report.items():
        close = [name for name in found["read_as"] if name not in found.get("loose", ())]
        if close:
            lines.append(f'"{topic}" read as: {"; ".join(close)}')
        if found.get("loose"):
            lines.append(f'"{topic}" also looked for, at half the marks, in: {"; ".join(found["loose"])}')
    ignored = [topic for topic, found in report.items() if found.get("ignored")]
    if ignored:
        lines.append(f"WARNING: left out, because it names no subject: {', '.join(map(repr, ignored))}")
        report = {topic: found for topic, found in report.items() if topic not in ignored}
    unmatched = [topic for topic, found in report.items() if not found["matches"]]
    if unmatched:
        lines.append(f"WARNING: no venue lists {len(unmatched)} of the {len(report)} topics, so every venue "
                     "scores 0 for them. Use a topic name of the entries instead:")
        lines += [f'  "{topic}": nearest names: {"; ".join(report[topic]["nearest"]) or "none"}'
                  for topic in unmatched]
        if any(CJK.search(topic) for topic in unmatched):
            lines.append("  Most entries list their topics in English; give the topics in English, "
                         "whatever language the paper is in.")
        if len(unmatched) == len(report):
            lines.append("WARNING: no topic matched, so this ranking says nothing about subject fit.")
    return lines


TOO_GENERAL = 1 / 3


def topic_counts(report: dict[str, dict[str, Any]], total: int) -> list[str]:
    """How many venues each topic finds, so that a word that finds two, or half
    of all, is noticed."""
    if not report:
        return []
    lines = [f"Venues found by topic, of {total}: "
             + "; ".join(f'"{topic}" {found["venues"]}' for topic, found in report.items())]
    general = [topic for topic, found in report.items() if found["venues"] > TOO_GENERAL * total]
    if general and total >= 100:
        lines.append(f"WARNING: too general to tell venues apart: {', '.join(general)}. Name the subject more closely.")
    return lines


# ---------- CLI ----------


SHOWN_ELIMINATED = 10


def elimination_kind(reason: str) -> str:
    """The reason without its figures and names, for counting."""
    if reason.startswith("takes manuscripts in"):
        return "language"
    if reason.startswith("APC "):
        return "over the budget"
    return re.sub(r"\s*(?:\(|:|;).*$", "", reason)


def shorten(text: str, width: int) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= width else text[:width - 1].rstrip() + "…"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compute fit scores for a paper against journal entries.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument("--paper-json", type=Path,
                        help="Path to JSON describing the paper; a flag given as well wins over the file")
    parser.add_argument("--topics", type=str, help="Comma-separated topic keywords")
    parser.add_argument("--subjects", type=str,
                        help="Comma-separated subjects in the paper's own words, to compare with what venues say "
                             "they do not take; the topics are used when this is left out")

    parser.add_argument("--methodology", type=str, help="e.g. qualitative, theoretical")
    parser.add_argument("--word-count", type=int)
    parser.add_argument("--word-count-without-references", action="store_true",
                        help="The word count leaves out references and notes, so limits that leave them out "
                             "too can be compared strictly")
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
    parser.add_argument(
        "--ai-usage", choices=AI_USES,
        help=("What AI did to the text: none (default), editing (it only polished the author's own "
              "wording) or drafting (it wrote some of the text)"),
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
        "--journals-root", type=Path, default=JOURNALS_ROOT
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument(
        "--top-n", type=int, default=5, help="Show top N recommendations (default 5)"
    )

    args = parser.parse_args()
    if args.paper_json is None and args.topics is None:
        parser.error("one of the arguments --paper-json --topics is required")
    return args


# Flag -> the paper attribute it sets.
FLAG_ATTRIBUTES = {
    "topics": "topics", "subjects": "subjects", "methodology": "methodology", "word_count": "word_count",
    "character_count": "character_count", "apc_budget": "apc_budget", "ai_usage": "ai_usage",
    "fields": "fields", "manuscript_languages": "manuscript_languages",
    "multilingual_venues": "multilingual_venues",
}
_SET_BY_THE_SCORER = {"topic_aliases", "loose_aliases", "distinct_topics", "minor_topics", "near_topics"}


def build_paper(args: argparse.Namespace) -> Paper:
    """The paper in --paper-json, with every flag that was given on top of it.
    Until 2026-12-25 most flags were dropped without a word when there was a file."""
    data: dict[str, Any] = {}
    if args.paper_json:
        data = json.loads(args.paper_json.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"{args.paper_json} must hold one JSON object")
        unknown = sorted(set(data) - (set(Paper.__dataclass_fields__) - _SET_BY_THE_SCORER))
        if unknown:
            print(f"WARNING: not read from {args.paper_json.name}: {', '.join(unknown)}. "
                  "--help lists the names.", file=sys.stderr)
    for flag, attribute in FLAG_ATTRIBUTES.items():
        value = getattr(args, flag, None)
        if value is not None:
            data[attribute] = value
    if args.require_oa:  # a switch: leaving it out says nothing
        data["oa_required"] = True
    if args.word_count_without_references:
        data["word_count_includes_references"] = False
    return Paper.from_dict(data)


def main() -> int:
    args = parse_args()
    try:
        paper = build_paper(args)
    except (ValueError, OSError) as exc:  # a JSON error is a ValueError
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    candidate_paths = collect_journals(paper, args.journals_root)
    problem = unknown_fields(args.journals_root, paper.fields) if paper.fields else None
    if problem and candidate_paths:
        print(f"WARNING: {problem}", file=sys.stderr)
    if not candidate_paths:
        msg = problem or f"No journal files found under {args.journals_root}."
        if args.json:
            print(json.dumps({"error": msg, "results": []}))
        else:
            print(msg, file=sys.stderr)
        return 1

    parsed: dict[Path, dict[str, Any]] = {}
    for path in candidate_paths:
        try:
            parsed[path] = parse_journal_file(path)
        except Exception as exc:
            print(f"Skipping {path}: parse error: {exc}", file=sys.stderr)
    topic_report = expand_topics(paper, list(parsed.values()))

    results: list[JournalScore] = []
    for path, journal_data in parsed.items():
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
    shown_venues = listed(paper, passing, args.top_n)
    left_out = language_left_out(results)
    strengths = {path: topic_strengths(paper, journal) for path, journal in parsed.items()}
    warnings = [*ranking_warnings(paper, passing + eliminated, strengths,
                                  not topic_report or any(f["matches"] for f in topic_report.values())),
                *method_warning(paper, parsed.values())]
    refusing = moved_down(paper, passing, args.top_n)
    if refusing:
        warnings.append("Note: moved down, because they say that they do not take the subject: "
                        + "; ".join(f"{js.name} ({js.not_taken})" for js in refusing) + ".")

    if args.json:
        print(json.dumps({
            "paper": paper.__dict__,
            "weights": DEFAULT_WEIGHTS,
            "topic_reading": topic_report,
            "ranking_warnings": warnings,
            "passing": [{**r.as_dict(), "topic_basis": topic_basis(paper, r),
                         "topics_matched": [topic for topic, s in strengths[r.path].items() if s > 0],
                         "hard_blockers": parsed[r.path]["hard_blockers"]}
                        for r in shown_venues],
            "eliminated": [{"name": r.name, "path": str(r.path), "eliminated": True,
                            "elimination_reason": r.elimination_reason} for r in eliminated],
            "all_passing_count": len(passing),
            "left_out_for_language": left_out,
        }, indent=2))
    else:
        for line in (*topic_messages(topic_report), *topic_counts(topic_report, len(parsed)), *warnings):
            print(line)
        oa_note = " [OA REQUIRED]" if paper.oa_required else ""
        print(
            f"=== Top {len(shown_venues)} of {len(passing)} "
            f"candidates{oa_note} ==="
        )
        if len(shown_venues) < min(args.top_n, len(passing)):
            print("No other venue matches the topics, so the list is shorter than asked.")
        for i, r in enumerate(shown_venues, 1):
            scored = any(score is not None for score in r.dimension_scores.values())
            shown = f"({r.score:.1f}/100)" if scored else "(not scored: the entry has no data to score)"
            print(f"\n{i}. {r.name}  {shown}" + ("  [MAY BE DORMANT]" if r.publication_status == DORMANT else ""))
            if topic_basis(paper, r):
                matched = [topic for topic, s in strengths[r.path].items() if s > 0]
                print(f"     Topic match: {TOPIC_BASIS_NOTES[topic_basis(paper, r)]}"
                      + (f" on {len(matched)} of {len(paper.topics)} topics ({', '.join(matched)})"
                         if matched and len(paper.topics) > 1 else ""))
            print(f"     Cost: {r.cost_note()}"
                  + ("" if r.submission_fee_status else " (whether there is a submission fee is not recorded)"))
            share = parsed[r.path].get("english_share") if not r.submission_languages else None
            print(f"     Submission languages: {describe_languages(r.submission_languages)}"
                  + (f"; ask whether it takes {' or '.join(paper.manuscript_languages)}"
                     if language_unconfirmed(paper, r) else "")
                  + (f" (research articles in English: {share})" if share else ""))
            limit = describe_length_limit(parsed[r.path])
            if limit:
                print(f"     Length limit: {limit}")
            for note in r.warnings:
                # The language line and the cost line have said these.
                if note != LANGUAGE_UNVERIFIED_NOTE and note not in r.cost_note():
                    print(f"     Note: {note}")
            for dim, score in r.dimension_scores.items():
                shown = "no data" if score is None else f"{score:.1f}"
                print(f"     {dim:30s} {shown:>8s}")
            coverage = score_coverage(r.dimension_scores, DEFAULT_WEIGHTS)
            print(f"     {'evidence coverage':30s} {coverage * 100:7.0f}%  "
                  f"({dimensions_with_data(r.dimension_scores)} of {len(r.dimension_scores)} dimensions had data)")
            blockers = parsed[r.path]["hard_blockers"]
            if blockers:
                print(f"     Hard blockers (not scored, read them): {shorten(blockers, 400)}")
        if left_out["count"]:
            print(f"\nLeft out for language: {left_out['note']}.")
        if eliminated:
            print(f"\n=== Eliminated ({len(eliminated)}) ===")
            kinds = Counter(elimination_kind(r.elimination_reason or "") for r in eliminated)
            print("; ".join(f"{kind}: {n}" for kind, n in kinds.most_common()))
            for r in eliminated[:SHOWN_ELIMINATED]:
                print(f"  - {r.name}: {shorten(r.elimination_reason or '', 160)}")
            if len(eliminated) > SHOWN_ELIMINATED:
                print(f"  ... and {len(eliminated) - SHOWN_ELIMINATED} more; --json lists them all")

    return 0


if __name__ == "__main__":
    sys.exit(main())
