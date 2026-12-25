#!/usr/bin/env python3
"""
lint_content.py — Content-semantics checks beyond validate_structure.py's
schema checks: does the DATA make sense, not just the file's SHAPE.

validate_structure.py confirms every required section/field exists; it
can't tell an honestly-blank cell from a confidently-wrong one, or a
disclosed-thin-evidence AI-Researched entry from one that quietly dropped
its confidence score. This is a stdlib-only, offline check (no pyalex) so
it can run in CI on every push.

Checks:
  1. **Uncited high score.** A Methodological Preferences row scored 4-5, or
     a Sensitive Topics row rated "High", with no digit or URL in its
     Evidence column — an unsupported high-confidence claim, exactly what
     enrich_methodology_evidence.py's asymmetric-capping discipline (never
     auto-assign 4-5/High from a count alone) is designed to prevent from
     being introduced in the first place. Mirrors that script's own
     is_uncited() heuristic.
  2. **Unfilled placeholder inside a Sourced entry.** Sourced means deep
     evidence harvesting — a literal "*(pending)*" / "*(fill manually)*"
     surviving in one means the entry is presented as complete but isn't.
  3. **AI-Researched entry with no signal_quality score.** The entire point
     of that lineage label is a stated, checkable confidence number; a file
     carrying the banner without one is indistinguishable from a banner
     that was copy-pasted without the substance behind it.
  4. **Bare contact address.** No third-party email addresses in prose.
  5. **Experiential score above its written evidence.** An experiential
     signal_quality of 3-5 needs the source counts that put it in that band
     (docs/ATLAS_V2_DESIGN.md, Confidence labeling) written next to it.
  6. **Number in a no-value cell.** A cell that says it has no value
     ("pending", "not a ... figure") must not hold a number that fit_score.py
     or query_journals.py would read as the value.
  7. **First-hand reports, one reporter one item.** Each item under
     `### First-hand reports` is one line, `- year: ... | role: ... | outcome:
     ... | reporter: ... | via: ... | public: ...`, and a reporter appears
     once (several submissions go in `submissions: N`). Check 5 counts
     reporters, so one person's ten submissions are n=1, not n=10. `via` is
     `contributor` or `public log <URL>`. A report that cannot inform the
     choice of venue (a bare publication announcement, a withdrawal or
     retirement by the author) is not written. The author of a public log is
     not named, no manuscript number is given, and a paper that has no
     decision yet is left out: its review may be anonymous.
  8. **Editorial statements score on its own 0-4 scale.** What an editor
     says is not what a journal does, so the score of `### Editorial
     Statements` stops at 4 and is written as N/4, never N/5.
  9. **No Impact Factor figures.** The Journal Impact Factor is Clarivate's
     Journal Citation Reports data, sold by subscription. Entries link to
     the publisher's journal page, which may display it, and copy no figure:
     not in the Impact Factor rows, not quoted from an aggregator in notes.
     JCR quartiles and ranks are the same data and fail too; SCImago and
     CiteScore quartiles and the CAS list pass.
 10. **No long quotations.** A quotation of 200 characters or more fails.
     Summarise the source in your own words, link it, and quote only the
     few words that have to be exact.
 11. **No local drive path.** A path on somebody's own drive names a folder
     that no reader has. Checked in every text file git tracks, not only in
     entries, and only when no paths are given. Folders that every Windows
     machine has (Windows, Program Files) pass.
 12. **No hidden text.** What an entry holds must be on the rendered page,
     where a reviewer reads it. HTML comments may stand only above the title
     and say how the file was made; no invisible characters, link titles,
     link definitions or HTML tags with attributes.
 13. **AI rule of another publisher.** The AI Policy section must not cite a
     policy page of a large publisher that the Publisher row does not name.
 14. **Pointers that lead nowhere.** "(see note above)" with an empty note, one
     ISSN given as both print and online, and references to saved files that
     are not in this repository.
 15. **Impossible dates.** "31 June 2027" and "2027-02-29" are typing errors,
     and the readers of deadlines skip them without a word.
 16. **An open call that was over when the page was read.** A "Special
     issues?" row that announces open calls holds no call whose last date is
     before the read date in the same row.
 17. **Publication status wording.** The banner opens with a phrase that
     fit_score.publication_status() knows. Any other wording is read as
     "dormant", so a closed journal would still be recommended.
 18. **Unit of the word limit.** Chinese is counted in characters (字), not
     words, and an article limit of a few thousand "characters" is a limit in
     words with the wrong unit.

Usage:
    python lint_content.py [--json] [paths...]
Exit code 1 if any violation found (CI-friendly); 0 otherwise.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, os.path.dirname(__file__))
import fit_score  # noqa: E402 - reuse its section/tier parsing, don't reimplement
from cfp import official  # noqa: E402 - the one reader of the calls an entry records

JOURNALS_ROOT = os.path.join(os.path.dirname(__file__), "..", "references", "journals")


CONTENTLESS_WORD_LIMIT = 3


def is_uncited(evidence_cell: str) -> bool:
    """True if the evidence cell has no checkable citation (no digit, no
    URL). Mirrors enrich_methodology_evidence.py's helper of the same name —
    duplicated here (not imported) so this linter stays pyalex-free and can
    run in CI without network access."""
    if not evidence_cell or evidence_cell in ("", "*(pending)*", "(pending)"):
        return True
    return not re.search(r"\d", evidence_cell) and "http" not in evidence_cell.lower()


def is_contentless(evidence_cell: str) -> bool:
    """True if the justification is a template default rather than a reason.

    Stricter than is_uncited() on purpose. enrich_methodology_evidence.py
    already learned (and documented) that a bare no-digit/no-URL test can't
    tell a hand-authored, checkable prose claim — "Methodology and Research
    Practice section explicitly welcomes critical work", which names a
    specific journal section anyone can go read — from a contentless
    template default like "Family norm". Flagging the former produces noise
    that trains people to ignore the linter.

    So: uncited AND under a handful of content words. Measured against this
    corpus (2026-07-27), that splits 536 raw uncited-high-score hits into
    377 genuinely contentless ("Family norm", "Welcomed", "Core") and 159
    that say something specific enough to check or argue with.
    """
    if not is_uncited(evidence_cell):
        return False
    # Chinese, Japanese and Korean evidence has no spaces to count words by; two
    # characters are taken as one word.
    words = len(re.findall(r"[A-Za-z0-9'-]+", evidence_cell)) + len(fit_score.CJK.findall(evidence_cell)) // 2
    return words <= CONTENTLESS_WORD_LIMIT


def check_uncited_high_scores(content: str) -> list[str]:
    """High-confidence scores (4-5 / "High") justified by a template default
    rather than a reason. See is_contentless() for why the bar is
    "contentless", not merely "no digit"."""
    violations = []
    methodology = fit_score._extract_subsection(content, "Methodological Preferences") or ""
    for line in methodology.splitlines():
        m = re.match(r"\|\s*([^|]+?)\s*\|\s*([0-5])\s*\|([^|]*)\|", line)
        if m and int(m.group(2)) >= 4 and is_contentless(m.group(3).strip()):
            violations.append(f"Methodological Preferences > {m.group(1).strip()}: "
                               f"scored {m.group(2)}, justified only by {m.group(3).strip()!r}")

    sensitive = fit_score._extract_subsection(content, "Sensitive Topics") or ""
    for line in sensitive.splitlines():
        m = re.match(r"\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|([^|]*)\|", line)
        if not m:
            continue
        topic, receptiveness = m.group(1).strip(), m.group(2).strip()
        if topic.lower() in ("topic category",) or re.fullmatch(r"-+", topic):
            continue
        if receptiveness.lower() == "high" and is_contentless(m.group(3).strip()):
            violations.append(f"Sensitive Topics > {topic}: rated High, "
                               f"justified only by {m.group(3).strip()!r}")
    return violations


def check_tier1_placeholders(content: str) -> list[str]:
    if fit_score.detect_tier(content) != fit_score.TIER_SOURCED:
        return []
    soft_metadata = fit_score.extract_h2_block(content, "Soft Metadata")
    hits = re.findall(r"\*\(pending\)\*|\*\(fill manually\)\*", soft_metadata)
    if hits:
        return [f"Sourced entry but Soft Metadata still has {len(hits)} unfilled placeholder(s)"]
    return []


def check_ai_researched_has_signal_quality(content: str) -> list[str]:
    if fit_score.detect_tier(content) != fit_score.TIER_AI_RESEARCHED:
        return []
    if not re.search(r"signal_quality", content, re.IGNORECASE):
        return ["AI-Researched banner present but no signal_quality score found anywhere in the file"]
    return []


_EMAIL = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-z]{2,}")


def check_no_bare_contact_addresses(content: str) -> list[str]:
    """No third-party email addresses in prose.

    A journal publishing its editorial address on its own site is not the same
    act as this repo shipping that address inside a bulk data file, where it is
    harvestable at scale and goes stale with no one to notice. The requirement
    is the fact worth recording — "send a presubmission inquiry rather than a
    full manuscript" — and the address behind it is a lookup.

    Addresses that are structurally part of a cited source URL are exempt: a
    mailing-list archive path like `.../list/hcitaly@isti.cnr.it/thread/...` is
    provenance, not a contact detail, and stripping it would break the citation
    it belongs to.
    """
    problems = []
    for match in _EMAIL.finditer(content):
        preceding = content[:match.start()]
        if re.search(r"https?://\S*$", preceding):
            continue
        problems.append(
            f"bare contact address '{match.group(0)}' in prose — record the "
            f"requirement, not the address (source URLs are exempt)")
    return problems


# --- Check 5: experiential signal_quality backed by the counts written next to it

# "experiential 3/5", "experiential layer 3", "Experiential signal_quality 0/5 → 2/5".
# Not "Experiential Soft Metadata from AI research (signal_quality 3/5)": that
# older line scores policy, positioning and experience together, so it says
# nothing about the experiential layer alone.
_EXPERIENTIAL_SCORE = re.compile(
    r"\bexperiential(?:[ -](?:layer|signal[_ ]quality))?\s*:?\s*\**([0-5])(?:/5)?\**(?![\d/]|[.,-]\d)"
    r"(?:\s*(?:→|->)\s*\**([0-5])(?:/5)?\**(?![\d/]|[.,-]\d))?",
    re.IGNORECASE)

# Sources whose every record is one person's report of one submission.
FIRST_HAND_SOURCES = r"SciRev|APA Journal Survey(?: Project)?|first-hand (?:reports?|accounts?)|submission reports?"
# Public discussion that is not a per-submission record.
DISCUSSION_SOURCES = r"LetPub|小木虫|muchong|知乎|Zhihu|Reddit"
_SOURCE = re.compile(rf"(?P<src>{FIRST_HAND_SOURCES}|{DISCUSSION_SOURCES})", re.IGNORECASE)
_NUMBER_WORDS = {"no": 0, "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
_COUNT_AFTER = re.compile(
    r"^[^;()]{0,40}?(?:\bn\s*=\s*(\d[\d,]*)|\b(\d[\d,]*)\s+(?:visible\s+)?(?:reviews?|reports?|ratings?|responses?)\b)",
    re.IGNORECASE)
_COUNT_BEFORE = re.compile(r"\b(\d[\d,]*|no|zero|one|two|three|four|five)\s+$", re.IGNORECASE)
FIRST_HAND_FIELDS = ("year", "role", "outcome", "reporter", "via", "public")
_SCORE_EXCEPTION = re.compile(r"<!--\s*lint-exception:\s*experiential-score:\s*(\S.{19,}?)\s*-->", re.DOTALL)
FIRST_HAND_N_FOR_TOP_BAND = 5
DISCUSSION_N_FOR_MIDDLE_BAND = 2


def _clause_after(line: str, pos: int) -> str:
    """The evidence written right after a score: the parenthesis that follows
    it (balanced), else the rest of the sentence."""
    rest = line[pos:]
    stripped = rest.lstrip()
    if stripped.startswith("("):
        depth = 0
        for i, ch in enumerate(stripped):
            depth += ch == "("
            depth -= ch == ")"
            if depth == 0:
                return stripped[1:i]
        return stripped[1:]
    end = re.search(r"\.(?:\s|$)|;", rest)
    return rest[:end.start()] if end else rest


def experiential_evidence(clause: str) -> list[tuple[str, int]]:
    """(source, n) pairs written in an evidence clause: "SciRev n=7",
    "APA Journal Survey n = 65", "LetPub 2 reviews", "one SciRev review"."""
    found = []
    mentions = list(_SOURCE.finditer(clause))
    for i, m in enumerate(mentions):
        nxt = mentions[i + 1].start() if i + 1 < len(mentions) else len(clause)
        after = _COUNT_AFTER.match(clause[m.end():nxt])
        n = None
        if after:
            n = int((after.group(1) or after.group(2)).replace(",", ""))
        else:
            before = _COUNT_BEFORE.search(clause[max(0, m.start() - 12):m.start()])
            if before:
                word = before.group(1).lower()
                n = _NUMBER_WORDS[word] if word in _NUMBER_WORDS else int(word.replace(",", ""))
        if n is not None:
            found.append((m.group("src"), n))
    return found


def _is_first_hand(source: str) -> bool:
    return bool(re.fullmatch(FIRST_HAND_SOURCES, source, re.IGNORECASE))


def experiential_ceiling(evidence: list[tuple[str, int]]) -> int:
    """Highest experiential score the written counts support, per the
    signal_quality table in docs/ATLAS_V2_DESIGN.md ("Confidence labeling"):
    5 is first-hand experience (SciRev n>=5, submission reports); 3-4 is
    several public discussions synthesized; 1-2 is anything thinner."""
    if any(_is_first_hand(src) and n >= FIRST_HAND_N_FOR_TOP_BAND for src, n in evidence):
        return 5
    sources = {src.lower() for src, n in evidence if n >= DISCUSSION_N_FOR_MIDDLE_BAND}
    if len(sources) >= 2:
        return 4
    return 2


def check_experiential_score_backed(content: str) -> list[str]:
    """An experiential signal_quality of 3 or more must carry, in the text
    next to it, the counts that put it in that band.

    Scores are written by whoever researched the entry, and nothing else
    checks them against the table, so the same evidence drifted to different
    scores (2026-12-16: APA Journal Survey n=3 scored 3 in one entry while
    n=65 scored 2 in another; a SciRev page with 0 reviews raised a score).
    This check reads only what is written: it cannot tell a true count from
    a wrong one, which stays the reviewer's job.
    """
    if _SCORE_EXCEPTION.search(content):
        return []
    claimed, clauses = 0, []
    for line in content.splitlines():
        if line.lstrip().startswith("|"):  # changelog rows restate old scores
            continue
        for m in _EXPERIENTIAL_SCORE.finditer(line):
            claimed = max(claimed, int(m.group(2) or m.group(1)))
            clauses.append(_clause_after(line, m.end()))
    if claimed < 3:
        return []
    evidence = [pair for clause in clauses for pair in experiential_evidence(clause)]
    # Reporters, not items: one person's several submissions are one report
    # source (check 7 keeps each reporter to one item).
    human = len({item.get("reporter") or f"item {i}"
                 for i, item in enumerate(first_hand_items(content))})
    if human:
        evidence.append(("first-hand reports", human))
    ceiling = experiential_ceiling(evidence)
    if claimed <= ceiling:
        return []
    written = ", ".join(f"{src} n={n}" for src, n in evidence) or "no source count"
    return [
        f"experiential signal_quality {claimed}/5, but the counts written next to it ({written}) "
        f"support at most {ceiling}/5. Per docs/ATLAS_V2_DESIGN.md (Confidence labeling): 5 needs "
        f"first-hand reports (SciRev or APA Journal Survey n>={FIRST_HAND_N_FOR_TOP_BAND}, or submission "
        f"reports); 3-4 needs that, or two named sources with n>={DISCUSSION_N_FOR_MIDDLE_BAND} each. "
        f"Fix: write each verified count next to the score as '<Source> n=<count>', or lower the score. "
        f"Each reporter under '### First-hand reports' counts once. If the score is right for a reason this check "
        f"cannot see, add '<!-- lint-exception: experiential-score: <reason> -->' to the entry."]


# --- Check 6: a cell marked as having no value gives the scorer no number

# Cell openings that say "there is no value here", after any markup.
_NO_VALUE_OPENING = re.compile(
    r"^[\s*_(\[]*(?:pending|blank|unknown|tbd\b|n/a\b|not (?:reported|stated|available|published|"
    r"recorded|found|known|given|disclosed|listed|specified))",
    re.IGNORECASE)
# "... is a survey average, not a time-to-acceptance figure"
_NOT_THIS_FIGURE = re.compile(r"\bnot an? (?:[\w-]+ ){0,4}(?:figure|value|measure)\b", re.IGNORECASE)


def _marked_no_value(cell: str) -> bool:
    return bool(_NO_VALUE_OPENING.search(cell) or _NOT_THIS_FIGURE.search(cell))


def check_no_value_cell_not_read(content: str) -> list[str]:
    """A cell that says it has no value must not hold a number the scorer or
    the query tool would read as that value.

    2026-12-16: a Time to acceptance cell read "(pending — APA avg
    publication 13 months ... not a time-to-acceptance figure)", and
    fit_score.py read 13 months from it as the journal's review time.
    """
    import query_journals  # local import: keeps the module light for other checks

    problems = []

    def report(field: str, cell: str, reader: str, value) -> None:
        problems.append(
            f"{field}: the cell says it has no value ({cell.strip()[:90]!r}) but {reader} reads "
            f"{value} from it. Move the figure to the notes column or its own row, or state it as the value.")

    review = fit_score._extract_subsection(content, "Review Cycle Time")
    if review:
        m = re.search(r"Time to acceptance.*?\|\s*([^|]+)\|", review, re.IGNORECASE)
        if m and _marked_no_value(m.group(1)):
            cell = m.group(1)
            value = fit_score._extract_review_time(content)
            if value is not None:
                report("Time to acceptance", cell, "fit_score.py", f"{value:.1f} months")
            value = query_journals._parse_review_time_cell(cell)
            if value is not None:
                report("Time to acceptance", cell, "query_journals.py", f"{value:g} months")

    row = re.search(r"^\|\s*\*\*Word limit(?! negotiability)[^*]*\*\*\s*\|([^|]*)\|",
                    content, re.IGNORECASE | re.MULTILINE)
    if row and _marked_no_value(row.group(1)):
        value = fit_score._extract_word_limit(content)
        if value is not None:
            report("Word limit", row.group(1), "fit_score.py", f"{value} words")
        value = fit_score.extract_character_limit(content)
        if value is not None:
            report("Word limit", row.group(1), "fit_score.py", fit_score.format_characters(value))

    oa = fit_score._extract_subsection(content, "Open Access") or content
    apc = re.search(r"\|\s*\*?\*?APC\*?\*?\s*\|\s*([^|]+?)\s*\|", oa, re.IGNORECASE)
    if apc and _marked_no_value(apc.group(1)):
        value = query_journals._parse_apc(apc.group(1))
        if value is not None:
            report("APC", apc.group(1), "query_journals.py", f"${value}")
        # fit_score.py reads the first "APC ... $<n>" on any line of the
        # section; it reads this cell when the first such line is this row.
        first = re.search(r"APC.*?" + fit_score.USD_AMOUNT, oa, re.IGNORECASE)
        if first and apc.start() <= first.start() < apc.end():
            report("APC", apc.group(1), "fit_score.py", f"${first.group(1)}")
    return problems


# --- Check 7: first-hand reports, one line per reporter

# The parser lives in fit_score.py, which the counts (sync_counts.py, the
# demo API) also read, so the lint and the published numbers see the same items.
first_hand_items = fit_score.first_hand_items

# 2026-12-18 (maintainer): first-hand material that cannot inform the choice of
# venue stays out of the Atlas. A bare publication announcement or the author
# withdrawing or retiring a paper says nothing about the venue's handling.
NO_VENUE_SIGNAL = re.compile(
    r"announcement only|outcome:\s*(?:withdrawn by (?:the )?author|retired"
    r"|transferred in, then retired)\s*\|",
    re.IGNORECASE)


# "TECHIS-D-26-02486", "SYNT-26-1869": the number a submission system gives a paper.
MANUSCRIPT_ID = re.compile(r"\b[A-Z]{2,8}-(?:D-)?(?:20)?\d\d-\d{4,6}\b")


def check_first_hand_items(content: str) -> list[str]:
    """Each first-hand report is one line with the six fields, one per reporter.

    2026-12-16: a public submission log listed one author's three
    submissions to the same journal; written as three items, check 5 would
    have counted three reports where there is one person. The same day `via`
    was added, so a report quoted from an author's public log can be told
    apart from one a contributor wrote here.
    """
    problems, seen = [], {}
    for line in fit_score.first_hand_lines(content):
        if not fit_score.FIRST_HAND_ITEM.match(line):
            problems.append(
                f"First-hand reports: {line.strip()[:80]!r} is not a report line. Write each report as one "
                "unindented line, '- year: YYYY | role: author | outcome: desk rejection | reporter: <who> "
                "| via: contributor | public: yes', with any further detail as more '| key: value' fields "
                "on that line.")
            continue
        fields = fit_score.report_fields(line)
        missing = [f for f in FIRST_HAND_FIELDS if not fields.get(f)]
        if missing:
            problems.append(f"First-hand reports: {line.strip()[:80]!r} lacks {', '.join(missing)}.")
        if fields.get("via") and fit_score.via_kind(fields["via"]) is None:
            problems.append(
                f"First-hand reports: via must be 'contributor' (the reporter wrote it here) or "
                f"'public log <URL>' (quoted from the author's own public submission log), got {fields['via']!r}.")
        if NO_VENUE_SIGNAL.search(line):
            problems.append(
                f"First-hand reports: {line.strip()[:80]!r} says nothing about how the venue handled the "
                "submission (a publication announcement, a withdrawal or retirement by the author). A report "
                "goes in only if it can inform the choice of venue; leave it out and mark the ledger row "
                "'not used: <reason>'.")
        if (fit_score.via_kind(fields.get("via")) == "public_log" and
                fit_score.reporter_key(fields.get("reporter", "")) not in ("", "anonymous", fit_score.UNNAMED_REPORTER)):
            problems.append(
                f"First-hand reports: do not name the author of a public log beside a submission. Write "
                f"'reporter: {fit_score.UNNAMED_REPORTER}' and keep the link in `via`.")
        if fit_score.OPEN_OUTCOME.search(fields.get("outcome", "")):
            problems.append(
                f"First-hand reports: outcome {fields['outcome'][:60]!r} includes a paper that has no decision "
                "yet. Its review may be anonymous; report it once it is decided.")
        n = fields.get("submissions")
        if n is not None and not re.fullmatch(r"[1-9]\d*", n):
            problems.append(f"First-hand reports: submissions must be a whole number, got {n!r}.")
        if fields.get("reporter"):
            key = fit_score.reporter_of(fields)
            seen[key] = seen.get(key, 0) + 1
    for key, count in seen.items():
        if count > 1:
            problems.append(
                f"First-hand reports: reporter {key!r} has {count} items. One reporter is one item: put the "
                "number of submissions in '| submissions: N' and the decisions in 'outcome'.")
    for found in sorted(set(MANUSCRIPT_ID.findall(re.sub(r"https?://\S+", "", content)))):
        problems.append(f"manuscript number {found!r}: it identifies one paper to its reviewers; leave it out.")
    return problems


# --- Check 8: editorial statements scored on 0-4

# "**signal_quality (0-4)**: 3/4" or "signal_quality 3/4"; the "(0-4)" label is skipped.
_EDITORIAL_SCORE = re.compile(r"signal[_ ]quality\b(?:[^:\n]{0,30}:\s*\**\s*|\s+)(\d+)(?:\s*/\s*(\d+))?",
                              re.IGNORECASE)


def check_editorial_statements_score(content: str) -> list[str]:
    """The score of ### Editorial Statements is 0-4, written N/4 or bare N.

    An editor's stated stance is a declaration, not observed behaviour, so it
    never reaches the top band that first-hand reports can reach.
    """
    section = fit_score._extract_subsection(content, "Editorial Statements")
    if not section:
        return []
    problems = []
    for m in _EDITORIAL_SCORE.finditer(section):
        score, scale = int(m.group(1)), m.group(2)
        if score > 4 or (scale is not None and scale != "4"):
            problems.append(
                f"Editorial Statements: {m.group(0).strip()!r} — this score is on its own 0-4 scale "
                "(0 no public statement; 1 scope page only; 2 one dated statement; 3 several, or one long "
                "interview; 4 the editor's statements plus other corroboration). Write it as N/4.")
    return problems


# --- Check 9: no Impact Factor figures

_IF_NAME = r"(?:impact[- ]factor|(?<![a-z])j?if(?![a-z])|影[響响]因子|五年期)"
_IF_FIGURE = re.compile(rf"(?i){_IF_NAME}[^|\n]{{0,12}}?\d+\.\d+")
# A whole number needs a sign or word that makes it a value ("IF ~5",
# "影響因子約3"), so that "if 2 reviewers agree" is left alone.
_IF_WHOLE_FIGURE = re.compile(
    rf"(?i){_IF_NAME}\s*(?:[=:：~≈約约為为]|of |is |about |around )\s*(?:about |around |[~≈約约])?\d{{1,3}}(?![\d-])")
# "Impact-factor figures differ slightly by source: publisher 18.8 (2025)"
_IF_FIGURE_LIST = re.compile(r"(?i)impact[- ]factor (?:figures?|values?)\b[^|\n]*?\d+\.\d+")
_IF_ROW = re.compile(r"^\|\s*\*\*(?:Impact Factor|5-Year IF)[^*|]*\*\*\s*\|\s*([^|]*)\|")
_IF_RANK = re.compile(rf"(?i){_IF_NAME}[^|\n]{{0,30}}?\branked?\s+#?\d+")
_JCR_NAME = re.compile(r"(?<![A-Za-z])JCR(?![A-Za-z])|\bClarivate\b|Journal Citation Reports")
_JCR_STANDING = re.compile(
    r"\bQ[1-4](?![\w])|(?i:\brank(?:ed)?\s+#?\d+)|\b\d{1,3}\s*/\s*\d{2,3}\b|\b[Tt]ier[ -]?[1-4]\b|[一二三四]\s?[區区]")
_OTHER_INDEX = re.compile(r"(?i)CiteScore|Scopus|SCImago|\bSJR\b|中科院|\bCAS\b")


def _jcr_standings(line: str):
    """Clauses that give a JCR quartile, rank or tier. A standing named after
    CiteScore, Scopus, SCImago or the CAS list is that list's own."""
    for clause in re.split(r"[|;；。]", line):
        if not _JCR_NAME.search(clause):
            continue
        for m in _JCR_STANDING.finditer(clause):
            names = [(n.start(), True) for n in _JCR_NAME.finditer(clause) if n.start() < m.start()]
            names += [(n.start(), False) for n in _OTHER_INDEX.finditer(clause) if n.start() < m.start()]
            if not names or max(names)[1]:
                yield clause.strip()
                break


def check_no_impact_factor_figures(content: str) -> list[str]:
    """No Journal Impact Factor figure, JCR quartile or JCR rank in an entry.

    They are Clarivate's Journal Citation Reports data, sold by subscription;
    the Atlas links to the publisher's journal page instead of copying them.
    The Impact Factor rows may hold a link, a pending marker or prose, but no
    number other than a date or one inside a URL; elsewhere, no figure may
    follow "impact factor", "IF", "JIF" or "影響因子" closely. SCImago and
    CiteScore quartiles and the CAS list are public and allowed.

    2026-12-22: an audit found ten entries that the first version let through:
    a whole number ("IF ~5"), a quartile ("JCR Q2"), a rank and a list of
    figures some words after "Impact-factor figures".
    """
    problems = []
    for line in content.split("\n## Changelog")[0].splitlines():
        row = _IF_ROW.match(line)
        if row:
            cell = re.sub(r"\]\([^)]*\)|https?://\S+|\S+\.md|§[\d.]+|\bQ[1-4]\b|\b(?:19|20)\d{2}(?:-\d{2}){0,2}\b", "", row.group(1))
            if re.search(r"\d", cell):
                problems.append(f"Impact Factor row holds a figure: '{row.group(1).strip()[:60]}' — "
                                f"link the publisher's journal page instead (JCR is subscription data)")
                continue
        text = re.sub(r"https?://[^\s)]+", "", line)
        for pattern in (_IF_FIGURE, _IF_WHOLE_FIGURE, _IF_FIGURE_LIST, _IF_RANK):
            m = pattern.search(text)
            if m:
                problems.append(f"impact factor figure in prose: '{m.group(0)[:60]}' — drop the number "
                                f"(JCR is subscription data)")
                break
        for clause in _jcr_standings(text):
            problems.append(f"JCR quartile or rank: '{clause[:60]}' — drop it (JCR is subscription data; "
                            f"a SCImago or CiteScore quartile is allowed)")
    return problems


# --- Check 10: no long quotations

MAX_QUOTE_CHARS = 200


def quotations(line: str):
    """Quoted passages in one line. Straight double quotes pair in order
    (first opens, second closes), outside `code`; curly quotes and 「」『』
    pair by shape."""
    code_free = re.sub(r"`[^`]*`", lambda m: " " * len(m.group(0)), line)
    marks = [i for i, c in enumerate(code_free) if c == '"']
    for a, b in zip(marks[0::2], marks[1::2]):
        yield line[a + 1:b]
    for opening, closing in (("“", "”"), ("「", "」"), ("『", "』")):
        for m in re.finditer(re.escape(opening) + "([^" + closing + "]*)" + re.escape(closing), line):
            yield m.group(1)


def check_no_long_quotations(content: str) -> list[str]:
    """No quotation of MAX_QUOTE_CHARS characters or more.

    Entries describe what a journal's pages say; they do not reproduce them.
    A long passage is summarised in the contributor's words with its source
    linked, and only the phrase that must be exact stays in quotation marks.
    """
    problems = []
    for line in content.splitlines():
        for quoted in quotations(line):
            if len(quoted) >= MAX_QUOTE_CHARS:
                problems.append(f"quotation of {len(quoted)} characters: '{quoted[:50]}…' — summarise it, "
                                f"link the source, quote only the words that must be exact")
    return problems


# --- Check 12: no hidden text

# How the comments above the title begin (import_openalex.py and
# merge_soft_metadata.py write the first three; the rest were written by hand).
HEADER_COMMENTS = ("schema: ", "Generated by ", "AI-researched entry", "Scaffold", "Written ", "Phase ")
_HIDDEN_FORMS = (
    (re.compile(r"\]\([^()\s]*(?:\([^()\s]*\)[^()\s]*)*\s+[\"'(]"), "a link title"),
    (re.compile(r"(?m)^ {0,3}\[[^\]\n]+\]:\s*\S"), "a link definition"),
    (re.compile(r"<[A-Za-z][\w-]*\s+[\w:-]+\s*=[^>]*>"), "an HTML tag with attributes"),
)


def check_no_hidden_text(content: str) -> list[str]:
    """Nothing in an entry that its rendered page does not show."""
    problems = []
    title = re.search(r"(?m)^# ", content)
    for m in fit_score.HTML_COMMENT.finditer(content):
        text = m.group(1).strip()
        header = title and m.start() < title.start() and "\n" not in text and text.startswith(HEADER_COMMENTS)
        if not header and not _SCORE_EXCEPTION.fullmatch(m.group(0)):
            problems.append(f"HTML comment: '{text[:50]}' \u2014 write it as visible text or remove it. Comments may stand "
                            f"only above the title, on one line, starting with one of: {', '.join(s.strip() for s in HEADER_COMMENTS)}")
    found = sorted({f"U+{ord(c):04X}" for c in fit_score.INVISIBLE.findall(content)})
    if found:
        problems.append(f"invisible characters ({', '.join(found)}) \u2014 remove them")
    for pattern, what in _HIDDEN_FORMS:
        m = pattern.search(content)
        if m:
            problems.append(f"{what}: '{m.group(0).strip()[:50]}' \u2014 the rendered page does not show it; write it as visible text")
    return problems


# --- Check 13: the AI rule belongs to the entry's own publisher

# Hosts of publisher-wide policy pages, and the names an entry may use for
# that publisher in its Publisher row.
_POLICY_HOSTS = [
    (r"elsevier\.com|sciencedirect\.com", r"Elsevier|Cell Press|Academic Press|KeAi"),
    (r"wiley\.com", r"Wiley"),
    (r"springer(?:nature)?\.com|(?<![\w-])nature\.com|biomedcentral\.com",
     r"Springer|Nature|BioMed|BMC|Palgrave"),
    (r"tandfonline\.com|taylorandfrancis\.com", r"Taylor|Routledge|T&F|Informa"),
    (r"sagepub\.com", r"Sage"),
    (r"mdpi\.com", r"MDPI|Multidisciplinary Digital"),
    (r"frontiersin\.org", r"Frontiers"),
]


def check_ai_rule_of_own_publisher(content: str) -> list[str]:
    """The AI Policy section cites no policy page of another large publisher.

    Only the part of the Publisher row before its source and notes counts: a
    note may name a publisher that the journal does not belong to.
    """
    row = re.search(r"^\|\s*\*\*Publisher\*\*\s*\|([^|\n]*)", content, re.MULTILINE)
    section = fit_score._extract_subsection(content, "AI Policy")
    if not row or not section:
        return []
    publisher = re.split(r"\.\s|\bSource\b|\bNote\b|\bCorrection\b", row.group(1))[0].strip()
    if not publisher or publisher.startswith("*("):
        return []
    problems = []
    for host, names in _POLICY_HOSTS:
        link = re.search(rf"https?://[\w.-]*(?:{host})[^\s)|]*", section)
        if link and not re.search(names, publisher, re.IGNORECASE):
            problems.append(f"AI Policy cites {link.group(0)[:80]}, but the publisher is '{publisher[:60]}'")
    return problems


# --- Check 14: pointers that lead nowhere

_EMPTY_NOTE = re.compile(r"^> AI-research note \(not broken down per-stage\): \*\(pending\)\*\s*$", re.MULTILINE)
_NOTE_POINTER = re.compile(r"^\| Pre-submission \| \*\(see note above\)\*", re.MULTILINE)
_FILES_ELSEWHERE = re.compile(r"\bscratch (?:folder|directory|file)s?\b|\bindependent verifier\b|\bassignment note\b",
                              re.IGNORECASE)


def check_pointers_lead_somewhere(content: str) -> list[str]:
    """A reader can follow what an entry points to: the note, the ISSN, the source."""
    problems = []
    if _EMPTY_NOTE.search(content) and _NOTE_POINTER.search(content):
        problems.append("Pre-submission says '(see note above)' and the note is empty: write *(pending)*")
    issn = {kind: re.search(rf"^\|\s*\*\*ISSN \({kind}\)\*\*\s*\|\s*(\d{{4}}-\d{{3}}[\dXx])", content, re.MULTILINE)
            for kind in ("Print", "Online")}
    if all(issn.values()) and issn["Print"].group(1) == issn["Online"].group(1):
        problems.append(f"print and online ISSN are both {issn['Print'].group(1)}: leave blank the one that does not exist")
    for m in _FILES_ELSEWHERE.finditer(content):
        problems.append(f"'{m.group(0)}' refers to files outside this repository: cite the page and the date instead")
    return problems


# --- Check 15: impossible dates

_MONTH = "|".join(official.MONTHS)
_FULL_DATE = re.compile(
    rf"\b(?P<d>\d{{1,2}})(?:st|nd|rd|th)? (?P<m>{_MONTH}),? (?P<y>(?:19|20)\d\d)\b"
    rf"|\b(?P<m2>{_MONTH}) (?P<d2>\d{{1,2}})(?:st|nd|rd|th)?,? (?P<y2>(?:19|20)\d\d)\b"
    r"|(?<![\d-])(?P<y3>(?:19|20)\d\d)-(?P<m3>\d\d)-(?P<d3>\d\d)(?![\d-])", re.IGNORECASE)
_ADDRESS = re.compile(r"\]\([^)\s]*\)|https?://\S+")


def impossible_dates(text: str) -> list[str]:
    """The complete dates in a text that no calendar has. Addresses are not read."""
    found = []
    for m in _FULL_DATE.finditer(_ADDRESS.sub(" ", text)):
        g = m.groupdict()
        month = g["m"] or g["m2"]
        try:
            dt.date(int(g["y"] or g["y2"] or g["y3"]),
                    official.MONTHS[month.capitalize()] if month else int(g["m3"]), int(g["d"] or g["d2"] or g["d3"]))
        except ValueError:
            found.append(m.group(0))
    return found


def check_dates_exist(content: str) -> list[str]:
    return [f"'{found}' is not a date: read the source again and correct it" for found in impossible_dates(content)]


# --- Check 16: an open call that was over when the page was read

_READ_ON = re.compile(r"\b(?:read|retrieved)(?: in a real browser)?(?: on)? (\d{4}-\d\d-\d\d)")
# "2 open calls: ...", "Open: ...", "Yes, one open call".
_SAYS_OPEN = re.compile(r"^\W*open\b|\bopen (?:calls?|collections?|special issues?)\b", re.IGNORECASE)
_SAYS_OVER = re.compile(r"\b(?:no|none|not|last|latest|past|passed|closed|expired|over)\b", re.IGNORECASE)


def check_open_calls_open_when_read(content: str) -> list[str]:
    """The comparison is with the row's own read date, never with today: a call
    that has passed since is no error, and the monthly report lists it. With
    several read dates the earliest counts, and a call counts by its last date,
    so one whose abstract date has passed is left alone."""
    problems = []
    for row, cell in official._ROW.findall(content):
        read = sorted(d for d in _READ_ON.findall(cell) if not impossible_dates(d))
        text = official._plain(cell)
        if row != "Special issues?" or not read or not _SAYS_OPEN.search(text):
            continue
        read_on = dt.date.fromisoformat(read[0])
        calls, why_whole = official.read_row(cell)
        if why_whole:  # the row could not be cut into calls, so only its last date can be compared
            dates = official.dates_in(text)
            last = [("the last date in it", max(dates))] if dates and not _SAYS_OVER.search(text) else []
        else:
            last = [(repr(c["title"][:60]), c["stages"][-1]["date"]) for c in calls
                    if not c["closed"] and not _SAYS_OVER.search(c["title"])]
        problems += [f"Special issues: the row announces an open call, but {what}, {day.isoformat()}, is before the day "
                     f"the page was read ({read_on.isoformat()}). Correct the date, or say that the call is closed."
                     for what, day in last if day < read_on]
    return problems


# --- Check 17: wording of the Publication status banner

_STATUS_LINE = re.compile(r"^[ \t]*>?[ \t]*\**publication status\b.*$", re.IGNORECASE | re.MULTILINE)


def check_publication_status_wording(content: str) -> list[str]:
    """fit_score.publication_status() decides by the first words of the banner
    whether a venue is recommended at all. It is asked here too, so a wording
    it learns is accepted at once: what it does not know gets DORMANT_NOTE."""
    problems = []
    for line in _STATUS_LINE.findall(content):
        banner = fit_score._PUBLICATION_STATUS.match(line)
        if not banner:
            problems.append(f"{line.strip()[:80]!r} is not read as a banner: write '> **Publication status:** ...'")
        elif (fit_score.publication_status(line) == (fit_score.DORMANT, fit_score.DORMANT_NOTE)
              and not banner.group(1).lower().startswith("dormant")):
            problems.append(
                f"Publication status opens with {banner.group(1)[:50]!r}, which fit_score.py does not know. Open with "
                "'Not open to submissions', 'Ceased publication', 'Appears to have ceased', 'Paused — ...', "
                "'Dormant or uncertain' or 'Uncertain — ...'. A venue that takes submissions has no banner.")
    return problems


# --- Check 18: unit of the word limit

_WORDS_IN_CHINESE = re.compile(r"\d\s*(?:words? (?:in|of) Chinese\b|Chinese words?\b)", re.IGNORECASE)
_FIRST_LIMIT = re.compile(r"([\d,]*\d)\s*\+?\s*(words?|pages?|char(?:acter)?s?)\b(.{0,60})", re.IGNORECASE)
_KIND_OF_CHARACTER = re.compile(r"字|\bspaces?\b|\b(?:Chinese|Japanese|Korean)\b", re.IGNORECASE)
MIN_LETTERS_OF_AN_ARTICLE = 20_000  # about 3,000 words


def check_word_limit_unit(content: str) -> list[str]:
    row = fit_score._WORD_LIMIT_ROW.search(content)
    if not row:
        return []
    cell = fit_score._drop_source_notes(row.group(1))
    if _WORDS_IN_CHINESE.search(cell):
        return [f"Word limit: '{cell[:80]}' counts Chinese in words. Write 'characters (字)', the unit such journals use."]
    first = _FIRST_LIMIT.search(cell)
    if (first and first.group(2).lower().startswith("char") and not _KIND_OF_CHARACTER.search(first.group(3))
            and int(first.group(1).replace(",", "")) < MIN_LETTERS_OF_AN_ARTICLE):
        return [f"Word limit: '{cell[:80]}' is too short for an article if it counts letters. Write 'words' if the "
                "source does; if it counts characters, say whether spaces are included, or write 'characters (字)'."]
    return []


CHECKS = [check_uncited_high_scores, check_tier1_placeholders,
          check_ai_researched_has_signal_quality, check_no_bare_contact_addresses,
          check_experiential_score_backed, check_no_value_cell_not_read,
          check_first_hand_items, check_editorial_statements_score,
          check_no_impact_factor_figures, check_no_long_quotations, check_no_hidden_text,
          check_ai_rule_of_own_publisher, check_pointers_lead_somewhere,
          check_dates_exist, check_open_calls_open_when_read,
          check_publication_status_wording, check_word_limit_unit]


# --- Check 11: no local drive paths, in any tracked file

REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
# A capital drive letter and at least two names, with either slash, single or
# doubled as in JSON. A single name is left alone: a letter, a colon and a
# slash also turn up in regular expressions and shorthand.
_DRIVE_PATH = re.compile(
    r"(?<![A-Za-z0-9])[A-Z]:(?:\\{1,2}|/)(?!Windows\b|Program Files)"
    r"[A-Za-z0-9_.][^\s`\"'<>|*?:\\/]*(?:\\{1,2}|/)[A-Za-z0-9_.]")


def check_no_local_paths(content: str) -> list[str]:
    """No path on somebody's own drive. The message gives the line, not the path."""
    return [f"line {n}: local drive path — write it relative to the repository"
            for n, line in enumerate(content.splitlines(), 1) if _DRIVE_PATH.search(line)]


def lint_local_paths(root: str = REPO_ROOT) -> dict[str, list[str]]:
    """The check above over every text file git tracks; {path from root: problems}.
    Empty outside a git checkout."""
    try:
        listed = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    results = {}
    for rel in filter(None, listed.decode("utf-8").split("\0")):
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                problems = check_no_local_paths(f.read())
        except (OSError, UnicodeDecodeError):
            continue  # deleted in the working copy, or not text
        if problems:
            results[rel] = problems
    return results


def lint_file(path: str) -> list[str]:
    content = open(path, encoding="utf-8").read()
    violations = []
    for check in CHECKS:
        violations.extend(check(content))
    return violations


def collect_files(paths: list[str]) -> list[str]:
    if not paths:
        paths = [os.path.join(JOURNALS_ROOT, "**", "*.md")]
    files = []
    for p in paths:
        if os.path.isdir(p):
            files.extend(glob.glob(os.path.join(p, "**", "*.md"), recursive=True))
        elif any(ch in p for ch in "*?["):
            files.extend(glob.glob(p, recursive=True))
        else:
            files.append(p)
    return sorted(f for f in files if not f.endswith("TEMPLATE.md"))


def relkey(path: str) -> str:
    """Path relative to references/journals/, forward-slashed — stable across
    machines and OSes so the baseline file is portable (not tied to a
    particular absolute path or Windows-vs-POSIX separator)."""
    return os.path.relpath(path, JOURNALS_ROOT).replace(os.sep, "/")


DEFAULT_BASELINE_PATH = os.path.join(os.path.dirname(__file__), "lint_baseline.json")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", help="Files, directories, or globs (default: all of references/journals/)")
    ap.add_argument("--json", action="store_true", help="Emit JSON output for CI tooling")
    ap.add_argument("--baseline", default=DEFAULT_BASELINE_PATH,
                    help=f"Baseline JSON path (default: {DEFAULT_BASELINE_PATH}). "
                         "Fail only on violations beyond it — see --update-baseline.")
    ap.add_argument("--no-baseline", action="store_true", help="Ignore the baseline; fail on ANY violation")
    ap.add_argument("--update-baseline", action="store_true",
                    help="Write current per-file violation counts as the new baseline, then exit 0")
    args = ap.parse_args()

    files = collect_files(args.paths)
    results: dict[str, list[str]] = {}
    for path in files:
        violations = lint_file(path)
        if violations:
            results[relkey(path)] = violations
    if not args.paths:
        results.update(lint_local_paths())  # keys start at the repository's root, so none collide

    if args.update_baseline:
        baseline = {key: len(v) for key, v in results.items()}
        with open(args.baseline, "w", encoding="utf-8") as f:
            json.dump(baseline, f, indent=2, sort_keys=True)
        total = sum(baseline.values())
        print(f"Baseline written to {args.baseline}: {len(baseline)} files, {total} known violations "
              "(pre-existing debt, not newly introduced — see docs/ATLAS_V2_DESIGN.md §9 on evidence quality)",
              file=sys.stderr)
        return 0

    baseline = {} if args.no_baseline else _load_baseline(args.baseline)
    newly_bad = {
        key: violations for key, violations in results.items()
        if len(violations) > baseline.get(key, 0)
    }

    if args.json:
        print(json.dumps({"all": results, "newly_bad": newly_bad}, indent=2, ensure_ascii=False))
    else:
        for key, violations in results.items():
            marker = " [NEW/WORSE]" if key in newly_bad else ""
            print(f"\n{key}{marker}")
            for v in violations:
                print(f"  - {v}")
        total = sum(len(v) for v in results.values())
        new_total = sum(len(v) for v in newly_bad.values())
        print(f"\n=== {len(files)} files checked | {len(results)} files with violations ({total} total) | "
              f"{len(newly_bad)} files newly bad vs baseline ({new_total} new/worse violations) ===",
              file=sys.stderr)

    return 1 if newly_bad else 0


def _load_baseline(path: str) -> dict[str, int]:
    if not os.path.exists(path):
        return {}
    return json.loads(open(path, encoding="utf-8").read())


if __name__ == "__main__":
    sys.exit(main())
