"""The curated entries, read and parsed once per process.

Screening, coverage, evidence cards and follow-ups all need the same 500-odd
Markdown files. Until 2026-12-22 each of them read and parsed the files again on
every request, inside the async handler, so one search held up every other
request for seconds. The corpus only changes on a deploy, and a deploy restarts
the process, so the corpus the service runs on is parsed once and kept.

Any other root (a test's folder) is watched for changes instead.
"""

from __future__ import annotations

import os
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

import fit_score

# The corpus records a missing value as an italicised parenthetical --
# *(pending)*, *(N/A -- conference proceedings)*, *(varies by year)*. Those
# are recorded blanks, not values, and a card that printed them would be
# doing the one thing the corpus rule exists to prevent.
_RECORDED_BLANK = re.compile(r"^\*+\(.*\)\*+$|^\(.*\)$|^(?:n/?a|-{1,2}|\u2014)$",
                             re.I | re.S)
_IDENTITY_ROW = re.compile(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.*?)\s*\|\s*$", re.M)


def identity_fields(content: str) -> dict:
    """The Identity table, minus its recorded blanks.

    Not in fit_score.parse_journal_file() because none of it scores: the
    scorer reads only fields a dimension acts on. It is here because a reader
    who is shown a venue name and a number cannot check either without a
    publisher, an ISSN or a link.
    """
    block = re.search(r"^## Identity\s*$(.*?)^## ", content, re.S | re.M)
    if not block:
        return {}
    out = {}
    for key, value in _IDENTITY_ROW.findall(block.group(1)):
        value = value.strip()
        if value and not _RECORDED_BLANK.match(value):
            out[key.strip()] = value
    return out


# ---------- Identity cells as a reader should see them ----------
#
# The cells carry their own research notes: "Wiley. Crossref names Blackwell
# ([source](https://...), read 2026-11-24)". Printed on a card they are noise,
# and one was used as a link.

_LINK = re.compile(r"\[([^\]\n]*)\]\((?:[^()\s]|\([^()\s]*\))*\)")
_NOTE_LINK = re.compile(r"(?:source|link|here|\d+|archived?|wayback)\b", re.I)
_HTTP = re.compile(r"https?://[^\s|<>\"'`*\]]+")
# Where a cell stops naming the publisher and starts explaining itself.
_NOTE_BRACKET = re.compile(
    r"\s*\([^()]*\b(?:crossref|footer|spine|copyright|archived?|call for papers|openalex)\b[^()]*\)", re.I)
_NOTE_STARTS = re.compile(
    r"\s*(?:;|\(\s*(?:https?:|source\b|per\b|read\b|as\b|according\b|see\b|verified\b|checked\b|confirmed\b)"
    r"|https?:|\u2014\s|\s--?\s|[.,:]\s+(?:Crossref|OpenAlex|The\b|Source|Per\b|According|It\b|Its\b|Previously|Formerly"
    r"|Until|Since|Verified|Confirmed|Read\b|In\s+\d{4}|From\s+\d{4}|This\b|Note|Published\b|A\s)|\bSources?:)", re.I)


def strip_markdown(text: str) -> str:
    """Plain words: links become their text, emphasis marks go."""
    text = _LINK.sub(lambda m: "" if _NOTE_LINK.match(m.group(1)) else m.group(1), text)
    text = re.sub(r"[*`]+", "", text)
    text = re.sub(r"(?<!\w)_+|_+(?!\w)", "", text)
    text = re.sub(r"\(\s*[,;.\s]*(?:(?:both |all )?(?:read|retrieved|checked)(?: on)? \d{4}-\d{2}-\d{2})?[,;.\s]*\)", "", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_publisher(cell: str | None) -> str | None:
    if not cell:
        return None
    text = strip_markdown(cell)
    quoted = re.match(r'crossref publisher \w+ "([^"]+)"', text, re.I)
    if quoted:
        return quoted.group(1)
    text = _NOTE_BRACKET.sub("", text)
    cut = _NOTE_STARTS.search(text)
    if cut:
        text = text[:cut.start()]
    # A bracket the cut left open belongs to the note.
    while text.count("(") > text.count(")"):
        text = text[:text.rindex("(")]
    text = text.strip(" .,;:-\u2014")
    return text if re.search(r"\w", text) and len(text) <= 160 else None


def clean_issn(cell: str | None) -> str | None:
    """The ISSN a cell opens with. One further in is usually another title's,
    or stands in a sentence that says why this one has none."""
    m = re.match(r"\W*(\d{4})-(\d{3}[\dXx])\b", cell or "")
    return f"{m.group(1)}-{m.group(2).upper()}" if m else None


def clean_url(cell: str | None) -> str | None:
    m = _HTTP.search(cell or "")
    if not m:
        return None
    url = m.group(0)
    while url and (url[-1] in ".,;:!?" or (url[-1] == ")" and url.count(")") > url.count("("))):
        url = url[:-1]
    return url if re.match(r"https?://[^/\s]+\.[^/\s]+", url) else None


# ---------- Policy cells the recommendation has to be able to quote ----------

def table_rows(section: str | None) -> list[list[str]]:
    rows = []
    for line in (section or "").splitlines():
        line = line.strip()
        if line.startswith("|") and not re.match(r"^\|[\s:|-]+\|?$", line):
            rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows


def cell_text(cell: str | None, limit: int = 500) -> str | None:
    """A cell as plain words, cut at `limit`, or None for a recorded blank."""
    if not cell or _RECORDED_BLANK.match(cell.strip()):
        return None
    text = strip_markdown(cell)
    if not re.search(r"\w", text):
        return None
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + " [cut]"
    return text


def _row(section: str | None, label: str) -> str | None:
    """The value cell of the first row whose label matches."""
    for row in table_rows(section):
        if len(row) >= 2 and re.match(label, row[0].strip("* "), re.I):
            return row[1]
    return None


# "Not prohibited" opens like a refusal and is the opposite, so a refusal is a
# plain "No" (not "No rule", "No statement"), or one of a few set phrases.
_PREPRINT_REFUSED = re.compile(
    r"^\W*(?:no\b(?!\s*(?:-|\u2014)?\s*(?:rule|statement|policy|mention|restriction|objection|information|source|"
    r"explicit|stated|specific|updates?|problem|data|guidance|page|journal|evidence|preprint policy|position))"
    r"|not (?:permitted|allowed|accepted)\b|prohibited\b|refused\b)", re.I)
_PREPRINT_REFUSED_NOTE = re.compile(
    r"reported as not permitted|\u4e0d\u5141\u8a31\u5148\u884c\u516c\u958b\u767c\u8868", re.I)
_PREPRINT_CONDITIONS = re.compile(
    r"^\W*(?:restrict|condition|discourag|conflict|contradict|not by the stated rule|yes, with a caution|may be accepted)",
    re.I)

_FALLBACK_LINK = re.compile(r"^\W*\[([^\]]+)\]\(([^)\s]+\.md)\)")


def path_key(path: Path) -> str:
    """One spelling per file, without asking the disk (Path.resolve() does,
    and at 500 entries a request that takes longer than scoring them)."""
    return os.path.normcase(os.path.abspath(path))


@dataclass(frozen=True)
class Fallback:
    """One row of an entry's Rejection Fallback Chain."""
    name: str
    target: str | None    # path_key() of the entry it links to
    why: str


@dataclass
class Entry:
    path: Path
    content: str
    data: dict                      # fit_score.parse_journal_file()
    parsed: bool                    # False when that raised; the entry is then not scored
    name: str | None
    identity: dict
    venue_type: str | None          # lower case
    tier: str
    disputes: list[str]
    first_hand: set[str]
    last_verified: str | None
    apc: str | None                 # the raw fee cell, in plain words
    apc_blank: bool                 # the row is there and says nothing yet
    ai_summary: str | None
    ai_blank: bool
    preprint: str | None
    preprint_stance: str | None     # "refused", "conditions" or None
    fallbacks: list[Fallback] = field(default_factory=list)

    @property
    def slug(self) -> str:
        return self.path.stem


def _preprint(section: str | None) -> tuple[str | None, str | None]:
    parts, stance = [], None
    for row in table_rows(section):
        label = row[0].strip("* ")
        if not re.match(r"pre-submission|under review", label, re.I) or len(row) < 2:
            continue
        cells = [cell_text(c, 300) for c in row[1:3]]
        cells = [c for c in cells if c and not re.match(r"\(?see note above", c, re.I)]
        if cells:
            parts.append(f"{label}: " + " \u2014 ".join(cells))
        if re.match(r"pre-submission", label, re.I):
            value = row[1]
            if _PREPRINT_REFUSED.match(value.strip("* ")):
                stance = "refused"
            elif _PREPRINT_CONDITIONS.match(value.strip("* ")):
                stance = "conditions"
    note = re.search(r"^>\s*AI-research note[^:\n]*:\s*(.+)$", section or "", re.M | re.I)
    if note:
        text = cell_text(note.group(1), 400)
        if text:
            parts.append(text)
        if stance is None and _PREPRINT_REFUSED_NOTE.search(note.group(1)):
            stance = "refused"
    return "; ".join(parts) or None, stance


def _fallbacks(path: Path, content: str) -> list[Fallback]:
    out = []
    for row in table_rows(fit_score._extract_subsection(content, "Rejection Fallback Chain")):
        if len(row) < 2 or not re.match(r"^\W*\d+", row[0]):
            continue
        why = cell_text(row[2], 200) if len(row) > 2 else None
        link = _FALLBACK_LINK.match(row[1])
        if link:
            out.append(Fallback(strip_markdown(link.group(1)), path_key(path.parent / link.group(2)), why or ""))
        else:
            name = cell_text(row[1], 200)
            if name:
                out.append(Fallback(name, None, why or ""))
    return out


def read_entry(path: Path) -> Entry:
    # As the rendered page shows it: this text goes into prompts, and a reviewer
    # of an entry reads the page.
    content = fit_score.visible_text(path.read_text(encoding="utf-8"))
    try:
        data, parsed = fit_score.parse_journal_file(path), True
    except Exception:
        data, parsed = {}, False
    identity = identity_fields(content)
    verified = re.search(r"^>?\s*\*\*Last verified\*\*:?\s*(\d{4}-\d{2}(?:-\d{2})?)", content, re.M | re.I)
    apc = _row(fit_score._extract_subsection(content, "Open Access"), r"(?:standard )?APC\b")
    ai = _row(fit_score._extract_subsection(content, "AI Policy"), r"summary\b")
    preprint, stance = _preprint(fit_score._extract_subsection(content, "Preprint Policy"))
    return Entry(
        path=path, content=content, data=data, parsed=parsed,
        name=fit_score._extract_h1(content), identity=identity,
        venue_type=(identity.get("Venue type") or "").lower() or None,
        tier=fit_score.detect_tier(content), disputes=fit_score.detect_disputes(content),
        first_hand=fit_score.first_hand_kinds(content),
        last_verified=verified.group(1) if verified else None,
        apc=cell_text(apc), apc_blank=apc is not None and cell_text(apc) is None,
        ai_summary=cell_text(ai, 1200), ai_blank=ai is not None and cell_text(ai) is None,
        preprint=preprint, preprint_stance=stance,
        fallbacks=_fallbacks(path, content),
    )


class Corpus:
    def __init__(self, entries: list[Entry]) -> None:
        self.entries = entries
        self.by_path = {path_key(e.path): e for e in entries}
        self.by_name: dict[str, Entry] = {}
        self._folded: dict[str, Entry] = {}
        for e in entries:
            if e.name:
                self.by_name.setdefault(e.name, e)
                self._folded.setdefault(e.name.casefold(), e)
        self.coverage: dict | None = None  # filled by main.compute_coverage()

    def fallback_entries(self, entry: Entry) -> list[tuple[Fallback, Entry]]:
        """The venues of its fallback chain that have an entry here."""
        out = []
        for f in entry.fallbacks:
            target = self.by_path.get(f.target) if f.target else self._folded.get(f.name.casefold())
            if target and target is not entry:
                out.append((f, target))
        return out


_ALL = fit_score.Paper(topics=[], fields=[])
_lock = threading.Lock()
_cache: dict[Path, tuple[tuple | None, Corpus]] = {}


def _paths(root: Path) -> list[Path]:
    return [p for p in fit_score.collect_journals(_ALL, root) if p.name != "TEMPLATE.md"]


def _signature(root: Path) -> tuple:
    stats = ((p, p.stat()) for p in _paths(root))
    return tuple((str(p), s.st_mtime_ns, s.st_size) for p, s in stats)


def load(root: Path, watch: bool = False) -> Corpus:
    """The corpus under `root`. With `watch`, it is read again when a file has
    changed; without, the first reading is kept for the life of the process.
    Blocks while another thread is doing the first reading."""
    with _lock:
        signature = _signature(root) if watch else None
        cached = _cache.get(root)
        if cached is None or (watch and cached[0] != signature):
            cached = (signature, Corpus([read_entry(p) for p in _paths(root)]))
            _cache[root] = cached
        return cached[1]
