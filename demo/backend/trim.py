"""How much of the entries the writing model is shown.

Every search sends ten entries to a model that is paid per token, and entries
have grown with their evidence. This module leaves out what a recommendation
does not use, in a fixed order, until the candidates fit:

  always    where a number was looked up, links after the first of a section,
            notes on how the research was done, rows with nothing in them
  level 1   tables: the evidence of rows that this paper does not touch
  level 2   the first sentence of each row, bullet and paragraph
  level 3+  whole parts, the least useful for a choice first

Lower-ranked candidates are shortened before the first three. Never cut: the
policy cells and warnings (explain.py writes those), the tier and dispute
banners, first-hand reports, Practical Concerns and Hard Blockers. Nothing is
cut inside a sentence, and a part that lost text says "(shortened)".
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

import fit_score

# Characters of a whole prompt, without what the visitor wrote. Before
# 2026-12-22 an average prompt had 140,000 and the largest of six 271,000
# (demo/README.md, "Cost control").
PROMPT_CHARS = 120_000
SHORTENED = "(shortened)"

PROTECTED = ("First-hand reports", "Practical Concerns", "Hard Blockers")
# What goes first when whole parts have to go. A part not named here goes before them.
DROP_ORDER = ("Voice & Style", "Epistemological & Political Leanings", "Orientation", "Soft Tax",
              "Not Recommended For", "Best Suited For", "Sensitive Topics", "Reviewer Pool Characteristics",
              "Top Topics", "What the journal publishes now", "Framing Requirements",
              "Methodological Preferences")
_SPLIT_TABLES = ("Methodological Preferences", "Sensitive Topics")
_TOPIC_ROWS_KEPT = 5
_FIRST_RANKS = 3


@dataclass(frozen=True)
class Part:
    title: str
    lines: tuple[str, ...]
    cut: bool = False

    @property
    def protected(self) -> bool:
        return self.title == "" or self.title.startswith(PROTECTED)

    def text(self) -> str:
        head = f"### {self.title}\n" if self.title else ""
        return head + "\n".join(self.lines) + (f"\n{SHORTENED}" if self.cut else "")


# ---------- Always: provenance, repeated links, research notes, blanks ----------

_LINK = re.compile(r"<?(?:https?://|\bdoi\.org/)[^\s|<>()]*(?:\([^\s()]*\)[^\s|<>()]*)*>?")
_NEEDS_NOUN = re.compile(r"\b(?:at|on|from|see|in|via|and|of|by|to)\s+$", re.I)
_NAMED_LINK = re.compile(r"\[([^\[\]]+)\]\([^()\s]*\)")
_DATE = r"(?:\d{4}-\d{2}(?:-\d{2})?|\d{4})"
# Only where a comma or bracket sets it off: "the page was read 2026-11-24" is a sentence.
_LOOKED_UP = re.compile(
    rf"(?:[,;]\s*|(?<=\())(?:retrieved|accessed|last checked|re-?read|read)(?: live)?(?: on| in)? {_DATE}(?=[\s).,;|]|$)", re.I)
# A bracket that holds nothing but where something was read.
_SOURCE_ONLY = re.compile(
    r"\s*\((?:[\s,;.:&\[\]]|\b(?:link|source|sources|see|same|url|urls|above|page|pages|copy|live|crossref|openalex|retrieved|read|and|the|at|via|"
    r"guide|guidelines|aims|editors|journal|archive|archived|snapshot|doi|dois|e\.g\.)\b|" + _DATE + r")*\)", re.I)
_BLANK_CELL = re.compile(r"^\W*(?:\(?\s*(?:pending|community estimate|not assessed)\b.*|blank\.?)?\W*$", re.I | re.S)
_BASIS = re.compile(r"^(?:Counts?|Counting basis|Scores?|Evidence (?:base|layers?)|Sources?|Based on|These are OpenAlex|"
                    r"Match = |All counts|(?:Overall )?`?signal_quality)\b", re.I)
_KEEP_NOTE = re.compile(r"^\*\*(?:AI-research finding \(|Current positioning|Methods noted as welcome)", re.I)
_PERSONAL = re.compile(r"\(personal experience \d{4}\)", re.I)


def _without_sources(line: str, links_left: int) -> tuple[str, int]:
    """The line with at most `links_left` links, and without lookup dates."""
    if not re.search(r"https?://|\bdoi|10\.\d{4}|retrieved|accessed|read |same ", line, re.I):
        return line, links_left
    line = _NAMED_LINK.sub(lambda m: m.group(1), line)

    def link(match: re.Match) -> str:
        nonlocal links_left
        links_left -= 1
        if links_left >= 0:
            return match.group(0)
        # "appears at https://...": the sentence needs a word there.
        return "[link]" if _NEEDS_NOUN.search(match.string[:match.start()]) else ""

    line = _LINK.sub(link, line)
    line = _LOOKED_UP.sub("", line)
    line = _SOURCE_ONLY.sub("", line)
    line = re.sub(r"\(\s*[,;:]\s*", "(", line)
    line = re.sub(r"[\s,;:]+\)", ")", line)
    line = re.sub(r"\s*(?:[;,]\s*){2,}", "; ", line)
    line = re.sub(r"\s+([.,;])(?=\s|$)", r"\1", line)
    line = re.sub(r"\s*[;,]\s*(\||$)", r" \1", line).rstrip()
    return re.sub(r"(?<=\S)[ \t]{2,}", " ", line), max(links_left, 0)


def _cells(row: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]


def _is_row(line: str) -> bool:
    return line.lstrip().startswith("|")


def _is_rule(line: str) -> bool:
    return _is_row(line) and not re.sub(r"[\s|:-]", "", line)


_NEW_BLOCK = re.compile(r"[|>#]|[-*+]\s|\d+[.)]\s|---$")


def _paragraphs(body: str) -> list[str]:
    """Its lines, with hard-wrapped paragraphs and bullets put back on one line:
    what is left out or shortened below is always a whole sentence."""
    out = [""]
    for line in body.splitlines():
        text, before = line.strip(), out[-1]
        label = text.startswith("**") and before.endswith((".", "!", "?", ":", ")", "*", "|"))
        if text and before and not before.startswith(("|", ">", "#", "---")) and not _NEW_BLOCK.match(text) and not label:
            out[-1] = f"{before} {text}"
        else:
            out.append(text)
    return out


def _clean(title: str, body: str) -> tuple[Part | None, list[str]]:
    """One part without provenance, and the names of what is blank in it."""
    notes = title.startswith("AI-Research Notes")
    lines: list[str] = []
    blank: list[str] = []
    links, cut, banner, keeping = 1, False, False, not notes
    for text in _paragraphs(body):
        if not text or text == "---":
            banner = False
            continue
        if text.startswith(">"):
            # `> [!NOTE]` and `> [!CAUTION]` are the tier and dispute banners.
            banner = banner or text.startswith("> [!")
            if banner:
                lines.append(_without_sources(text, 0)[0])
            continue
        banner = False
        if notes:
            if text.startswith("**"):
                keeping = bool(_KEEP_NOTE.match(text))
            if not keeping:
                cut = True
                continue
        elif (_BASIS.match(text.lstrip("*`")) and not title.startswith(PROTECTED) and not _PERSONAL.search(text)):
            # Paragraphs only: a bullet "Source files: ..." is a rule of the journal.
            continue
        if _is_row(text) and not _is_rule(text):
            cells = _cells(text)
            if len(cells) > 1 and all(_BLANK_CELL.match(c) for c in cells[1:]):
                blank.append(re.sub(r"[*`]", "", cells[0]))
                continue
        elif not _is_rule(text) and _BLANK_CELL.match(text):
            continue
        if not title.startswith("First-hand reports"):
            text, links = _without_sources(text, links)
        if text.strip(" -*"):
            lines.append(text)
    lines = _without_empty_tables(lines)
    if not lines:
        return None, [title] if title and not notes else []
    name = "What the journal publishes now" if notes else title
    return Part(name, tuple(lines), cut and bool(lines)), [f"{title}: {', '.join(blank)}"] if blank else []


def _without_empty_tables(lines: list[str]) -> list[str]:
    """A header and its rule with no row left below them go too."""
    out = []
    for i, line in enumerate(lines):
        rule = i + 1 if _is_row(line) and i + 1 < len(lines) and _is_rule(lines[i + 1]) else i if _is_rule(line) else None
        if rule is not None and not (rule + 1 < len(lines) and _is_row(lines[rule + 1])):
            continue
        out.append(line)
    return out


@lru_cache(maxsize=1024)
def parts(content: str) -> tuple[tuple[str, tuple[Part, ...]], ...]:
    """(H2 name, its parts) for the sections a recommendation is written from.

    The entry's fallback chain is left out: it names venues that nobody has
    compared with this author's limits, and the model passed them on (BO-4 of
    the audit of 2026-12-22). explain.fallback_venues() lists those that pass.
    """
    out = []
    for name in ("Subject Density", "Soft Metadata", "Strategic Notes"):
        block = fit_score.extract_h2_block(content, name)
        if not block:
            continue
        kept, blank = [], []
        # Text before the first H3 has no title of its own.
        pieces = re.split(r"(?m)^###\s+(.+)$", block)
        for title, body in zip([""] + pieces[1::2], pieces[0::2]):
            title = title.strip()
            if title.startswith("Rejection Fallback Chain"):
                continue
            part, empty = _clean(title, body)
            blank += empty
            if part:
                kept.append(part)
        if blank:
            kept.append(Part("", ("Blank in the entry: " + "; ".join(blank),)))
        if kept:
            out.append((name, tuple(kept)))
    return tuple(out)


# ---------- Levels ----------

# "e.g. X", "et al. X", "vs. X", "No. 5" and initials do not end a sentence.
_SENTENCE_END = re.compile(
    r"(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\bal\.)(?<!\bvs\.)(?<!\bNo\.)(?<!\bcf\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bpp\.)(?<!\bed\.)"
    r"(?<!\b[A-Z]\.)(?<=[.!?])[\"\u201d')]*\s+(?=[\"\u201c'(\[*]*[A-Z0-9\u4e00-\u9fff])|(?<=[\u3002\uff01\uff1f])")


def first_sentence(text: str) -> str:
    """Its first sentence, and any later one that is a person's own report."""
    ends = [m.end() for m in _SENTENCE_END.finditer(text)]
    if not ends or text[ends[0]:].strip(" *") == "":
        return text
    spans = [text[a:b].strip() for a, b in zip([0] + ends, ends + [len(text)])]
    return " ".join([spans[0]] + [s for s in spans[1:] if _PERSONAL.search(s)])


def words(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z]{4,}", text.lower())} - {
        "and", "with", "from", "other", "study", "studie", "research", "journal", "paper"}


def _table_rows(part: Part, focus: set[str]) -> Part:
    """Rows that this paper does not touch, without their evidence."""
    topics = part.title.startswith("Top Topics")
    if not topics and not part.title.startswith(_SPLIT_TABLES):
        return part
    lines, cut, seen = [], part.cut, 0
    for i, line in enumerate(part.lines):
        head = i + 1 < len(part.lines) and _is_rule(part.lines[i + 1])
        if not _is_row(line) or _is_rule(line) or head or _PERSONAL.search(line):
            lines.append(line)
            continue
        seen += 1
        cells = _cells(line)
        if words(cells[0]) & focus or (topics and seen <= _TOPIC_ROWS_KEPT):
            lines.append(line)
        elif topics:
            cut = True
        elif len(cells) > 2 and any(cells[2:]):
            lines.append("| " + " | ".join(cells[:2] + [""] * (len(cells) - 2)) + " |")
            cut = True
        else:
            lines.append(line)
    return Part(part.title, tuple(lines), cut)


def _condensed(part: Part) -> Part:
    lines = []
    for line in part.lines:
        if _is_rule(line):
            lines.append(line)
        elif _is_row(line):
            cells = _cells(line)
            lines.append("| " + " | ".join([cells[0]] + [first_sentence(c) for c in cells[1:]]) + " |")
        else:
            lines.append(first_sentence(line))
    return Part(part.title, tuple(lines), part.cut or lines != list(part.lines))


MAX_LEVEL = 3 + len(DROP_ORDER)


def _drop_rank(title: str) -> int:
    """The level at which a part goes: 3 for the parts nobody ranked."""
    return next((i for i, name in enumerate(DROP_ORDER, 4) if title.startswith(name)), 3)


def excerpt(content: str, focus: set[str] = frozenset(), level: int = 0) -> str:
    """Subject Density, Soft Metadata and Strategic Notes of an entry."""
    blocks = []
    for name, section in parts(content):
        shown, dropped = [], []
        for part in section:
            if not part.protected:
                if _PERSONAL.search("\n".join(part.lines)):
                    pass  # holds a first-hand claim: shortened below, never dropped
                elif level >= _drop_rank(part.title):
                    dropped.append(part.title)
                    continue
                if level >= 1:
                    part = _table_rows(part, focus)
                if level >= 2:
                    part = _condensed(part)
            shown.append(part.text())
        if dropped:
            shown.append(f"{SHORTENED} Not shown to you: {', '.join(dropped)}")
        blocks.append(f"#### {name}\n" + "\n\n".join(shown))
    return "\n\n".join(blocks)


def fit(contents: list[str], focus: set[str], room: int, order: list[int] | None = None) -> list[str]:
    """An excerpt per entry, together at most `room` characters if the text that
    is never cut allows it. `order` lists the entries, most important first."""
    order = list(range(len(contents))) if order is None else order
    levels = [0] * len(contents)
    texts = [excerpt(c) for c in contents]
    first, later = order[:_FIRST_RANKS], order[_FIRST_RANKS:]
    everyone = order[::-1]
    steps = ([(i, 1) for i in everyone] + [(i, 2) for i in later[::-1]]
             + [(i, level) for level in (3, 4, 5, 6) for i in later[::-1]]
             + [(i, 2) for i in first[::-1]]
             + [(i, level) for level in range(7, MAX_LEVEL + 1) for i in later[::-1]]
             + [(i, level) for level in range(3, MAX_LEVEL + 1) for i in first[::-1]])
    size = sum(map(len, texts))
    for i, level in steps:
        if size <= room:
            break
        levels[i] = level
        size -= len(texts[i])
        texts[i] = excerpt(contents[i], focus, level)
        size += len(texts[i])
    return texts
