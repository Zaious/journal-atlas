"""Which entry a call belongs to, and the names of venues that have no entry.

Most sites have no field for the journal: it is somewhere in the title
("Special Issue of X", "X Topical Collection: ...", "... [SI, X]"). The rules
here read a title as words and separators and accept a venue only in the
places where a title names one:

  marker   the entry's name stands next to "special issue (of|in|for)",
           "topical collection (in|of)", "thematic issue" or "SI";
  title    the whole title is the entry's name, or, for names of two words or
           more, one part of the title between separators is.
  series   (events) the series or the title equals a conference entry's name.

A one-word name ("Mind", "Ethics", "Analysis", "Philosophy") is accepted only
by the marker rule, because as a plain word in a title it is nearly always the
subject and not the journal. Two entries matching one title equally well give
no link. overrides.json can set or remove a link by hand.

`guess_venue_name` reads the same places for a name that matches no entry.
That name goes to the candidate list for the editors of the entries to judge;
no entry is ever created from it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .model import JOURNAL_WORDS, fold, name_key

SEP = "|"
_TOKEN = re.compile(r"[^\W_]+(?:['’][^\W_]+)*|&")
_SEP_IN_GAP = re.compile(r"[:;|/()\[\]{}\"“”«»‘!?—–_]|\s-+\s|\.\s|’(?:\s|$)|(?:^|\s)'|'(?:\s|$)")
ARTICLES = {"the", "a", "an"}

PREPOSITIONS = ("of", "in", "for")
MARKERS = (("special", "issue"), ("topical", "collection"), ("thematic", "issue"), ("themed", "issue"),
           ("special", "section"), ("SI",))  # "SI" in capitals only: "si" is a word in Spanish and Italian
STOP_AFTER_NAME = {"on", "about", "special", "topical", "thematic", "vol", "volume", "issue", "call"}
_ISSUE_WORDS = {"vol", "volume", "issue", "no", "n", "spring", "summer", "fall", "autumn", "winter"}
_ROMAN = re.compile(r"^(?=[ivxlcdm]+$)m{0,3}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})$")


@dataclass(frozen=True)
class Word:
    norm: str   # folded; SEP for a separator
    start: int = -1
    end: int = -1
    gap: str = ""   # for a separator: the punctuation it stands for


def words_of(text: str) -> list[Word]:
    """The text as folded words, with SEP wherever punctuation divides it.
    Commas do not divide ("Ethics, Policy & Environment" is one name)."""
    out: list[Word] = []
    last = 0
    for m in _TOKEN.finditer(text):
        if out and _SEP_IN_GAP.search(text[last:m.start()]) and out[-1].norm != SEP:
            out.append(Word(SEP, last, m.start(), text[last:m.start()]))
        norm = "and" if m.group() == "&" else "SI" if m.group() == "SI" else re.sub(r"['’]", "", fold(m.group()))
        out.append(Word(norm, m.start(), m.end()))
        last = m.end()
    return out


def _norms(words: list[Word]) -> list[str]:
    return [w.norm for w in words]


def _bare(norms: list[str]) -> tuple[str, ...]:
    return tuple(n for n in norms if n != SEP and n not in ARTICLES)


# ---------- entries ----------


@dataclass(frozen=True)
class Entry:
    slug: str
    title: str
    conference: bool
    names: tuple[tuple[str, ...], ...]   # full title, the part before a subtitle
    abbreviations: tuple[str, ...]       # written in capitals in the title or the Identity table


def _entry_names(title: str) -> tuple[list[tuple[str, ...]], list[str]]:
    words = words_of(title)
    norms = _norms(words)
    names = [_bare(norms)]
    first = norms[:norms.index(SEP)] if SEP in norms else norms
    while first and first[0] in ARTICLES:
        first = first[1:]
    if first:
        names.append(tuple(first))
    abbreviations = [fold(a) for a in re.findall(r"\(([A-Z][A-Za-z]*[A-Z])\)", title)]
    return [n for n in dict.fromkeys(names) if n], abbreviations


def _table_abbreviation(content: str) -> list[str]:
    m = re.search(r"^\|\s*\*\*Abbreviation\*\*\s*\|\s*([^|\n]*?)\s*\|", content, re.M)
    if not m:
        return []
    lead = re.split(r"[,;(]| is | as ", m.group(1), maxsplit=1)[0].strip(" .*")
    return [fold(lead)] if re.fullmatch(r"[A-Z][A-Za-z&]*[A-Z]", lead) and len(lead) >= 3 else []


def load_entries(journals_root: Path) -> list[Entry]:
    entries = []
    for path in sorted(journals_root.rglob("*.md")):
        if path.name == "README.md":
            continue
        content = path.read_text(encoding="utf-8")
        m = re.search(r"^# +(.+?)\s*$", content, re.M)
        if not m:
            continue
        names, abbreviations = _entry_names(m.group(1))
        abbreviations = list(dict.fromkeys(abbreviations + _table_abbreviation(content)))
        entries.append(Entry(path.stem, m.group(1), "conferences" in path.relative_to(journals_root).parts,
                             tuple(names), tuple(abbreviations)))
    return entries


# ---------- reading a title ----------


def _marker_before(norms: list[str], i: int) -> str | None:
    """"prep" when a marker with a preposition ends just before position i
    ("special issue of |X|"), "plain" for a marker alone ("special issue: |X|")."""
    k = i
    if k > 0 and norms[k - 1] == SEP:
        k -= 1
    for marker in MARKERS:
        n = len(marker)
        if k >= n + 1 and norms[k - 1] in PREPOSITIONS and tuple(norms[k - 1 - n:k - 1]) == marker and k == i:
            return "prep"
        if k >= n and tuple(norms[k - n:k]) == marker:
            return "plain"
    return None


def _marker_at(norms: list[str], j: int) -> bool:
    return any(tuple(norms[j:j + len(marker)]) == marker for marker in MARKERS)


def _marker_after(norms: list[str], j: int) -> bool:
    """A marker right after position j ("X special issue"), or after one
    separator ("X - Special Issue: ...") unless it goes on to name another
    journal ("X: special issue of Y")."""
    if _marker_at(norms, j):
        return True
    for marker in MARKERS:
        n = len(marker)
        if j < len(norms) and norms[j] == SEP and tuple(norms[j + 1:j + 1 + n]) == marker:
            if not (j + 1 + n < len(norms) and norms[j + 1 + n] in PREPOSITIONS):
                return True
    return False


def _ends_name(norms: list[str], j: int) -> bool:
    return j >= len(norms) or norms[j] == SEP or norms[j] in STOP_AFTER_NAME or norms[j].isdigit()


def _starts_segment(norms: list[str], i: int) -> bool:
    return i == 0 or norms[i - 1] == SEP


def _occurrences(norms: list[str], name: tuple[str, ...]):
    n = len(name)
    for i in range(len(norms) - n + 1):
        if tuple(norms[i:i + n]) == name:
            yield i, i + n


def _after_name_part(words: list[Word], i: int) -> bool:
    """True when what stands before position i is the first part of a longer
    name: "Voir Dire: Journal of Philosophy" is not The Journal of Philosophy."""
    return i > 0 and bool(re.search(r"[:.]", words[i - 1].gap))


def _accepts(words: list[Word], name: tuple[str, ...], abbreviation: bool) -> str | None:
    """The rule by which the title names this venue, or None."""
    norms = _norms(words)
    for i, j in _occurrences(norms, name):
        before = _marker_before(norms, i)
        if before == "prep" and _ends_name(norms, j):
            return "marker"
        if before == "plain" and (j >= len(norms) or norms[j] == SEP) and (len(name) >= 2 or norms[i - 1] != SEP):
            return "marker"
        if _marker_after(norms, j) and _starts_segment(norms, i):
            return "marker"
        if (not abbreviation and len(name) >= 2 and _starts_segment(norms, i) and not _after_name_part(words, i)
                and (j >= len(norms) or norms[j] == SEP)):
            return "title"
    if not abbreviation and len(name) >= 2:
        bare = _bare(norms)
        if bare == name or bare == name + ("journal",) or bare == ("journal",) + name:
            return "title"
    return None


def find_named(name: str, entries: list[Entry]) -> tuple[str, str] | None:
    """(entry slug, "field") for a journal that a site names in a field of its
    own. The name is taken at its word, so a one-word name links too. An entry
    with exactly this name goes before one whose title only begins with it:
    "Omega" is Omega, not "OMEGA - Journal of Death and Dying"."""
    wanted = _bare(_norms(words_of(name)))
    exact = {e.slug for e in entries if not e.conference and e.names and e.names[0] == wanted}
    if len(exact) == 1:
        return exact.pop(), "field"
    first = tuple(_entry_names(name)[0][-1])
    found = {e.slug for e in entries if not e.conference and ({wanted, first} & set(e.names))}
    return (found.pop(), "field") if len(found) == 1 else None


def _acronyms(title: str) -> set[str]:
    """"ACM CHI (Conference on ...)" is CHI; "... Transparency (ACM FAccT)" is FAccT."""
    before, _, inside = title.partition(" (")
    names = [before, inside.partition(")")[0]] + before.split(" / ")
    return {re.sub(r"^(?:(?:acm|ieee|cvf|ifip) )+", "", name_key(n)) for n in names if len(n.split()) <= 3} - {""}


def find_conference(title: str, entries: list[Entry]) -> tuple[str, str] | None:
    """(entry slug, "series") for "CHI 2028" on a list of computing conferences,
    by the acronym. Not for other fields, where the same letters mean another congress."""
    name = re.sub(r"^(?:(?:acm|ieee|cvf|ifip) )+", "", re.sub(r" \d{4}$", "", name_key(title)))
    found = {e.slug for e in entries if e.conference and name in _acronyms(e.title)}
    return (found.pop(), "series") if len(found) == 1 else None


def find_venue(title: str, listing: str, entries: list[Entry], series: str | None = None) -> tuple[str, str] | None:
    """(entry slug, rule) for the entry this call belongs to, or None."""
    if listing == "event":
        keys = {name_key(series), name_key(title)} - {""}
        found = {e.slug for e in entries if e.conference
                 and keys & ({" ".join(n) for n in e.names} | {name_key(e.title)})}
        return (found.pop(), "series") if len(found) == 1 else None
    # Entry names are compared without articles, so the title is read without them too.
    words = [w for w in words_of(title) if w.norm not in ARTICLES]
    best: dict[str, tuple[int, str]] = {}
    for entry in entries:
        if entry.conference:
            continue
        for name, abbreviation in [(n, False) for n in entry.names] + [((a,), True) for a in entry.abbreviations]:
            rule = _accepts(words, name, abbreviation)
            if rule and len(name) > best.get(entry.slug, (0, ""))[0]:
                best[entry.slug] = (len(name), rule)
    if not best:
        return None
    longest = max(n for n, _ in best.values())
    top = [(slug, rule) for slug, (n, rule) in best.items() if n == longest]
    return top[0] if len(top) == 1 else None


def _surface(title: str, words: list[Word]) -> str:
    return title[words[0].start:words[-1].end] if words else ""


def _trim_issue_numbers(words: list[Word]) -> list[Word]:
    while words and (words[-1].norm.isdigit() or (_ROMAN.match(words[-1].norm) and len(words[-1].norm) > 1)
                     or words[-1].norm in _ISSUE_WORDS):
        words = words[:-1]
    return words


def guess_venue_name(title: str) -> tuple[str, str] | None:
    """(name, rule) of the journal a publication call names, read from the
    places a title puts it. A guess for a reviewer, with the rule that made it."""
    words = words_of(title)
    norms = _norms(words)
    # "special issue of X", "topical collection in X", "SI X"
    for i in range(1, len(norms)):
        kind = _marker_before(norms, i)
        if norms[i] == SEP or norms[i] in STOP_AFTER_NAME | set(PREPOSITIONS) or kind is None:
            continue
        if kind == "plain" and norms[i - 1] == SEP:
            continue  # "Special Issue: ..." is followed by the theme as often as by the journal
        j = i
        while j < len(norms) and norms[j] != SEP and norms[j] not in STOP_AFTER_NAME:
            j += 1
        name = _trim_issue_numbers(words[i:j])
        if name:
            return _surface(title, name), "marker"
    # "X special issue", "X topical collection"
    for j in range(1, len(norms)):
        if _marker_at(norms, j) and norms[j - 1] != SEP:
            i = j
            while i > 0 and norms[i - 1] != SEP:
                i -= 1
            name = words[i:j]
            if name and name[-1].norm not in ARTICLES | set(PREPOSITIONS) | {"and", "on", "this"}:
                return _surface(title, name), "marker"
    # a part of the title that calls itself a journal
    segments: list[list[Word]] = [[]]
    for w in words:
        if w.norm == SEP:
            segments.append([])
        else:
            segments[-1].append(w)
    segments = [s for s in segments if s]
    for n, segment in enumerate(segments):
        ns = _norms(segment)
        hits = [k for k, x in enumerate(ns) if x in JOURNAL_WORDS]
        if not hits or any(k > 0 and ns[k - 1] == "book" for k in hits):
            continue
        name = _trim_issue_numbers(segment)
        if not name:
            continue
        # "Voir Dire: Journal of Philosophy", "Crítica. Revista Hispanoamericana de Filosofía":
        # the name begins in front of the colon, full stop or dash.
        if n > 0 and len(segments[n - 1]) <= 3:
            gap = title[segments[n - 1][-1].end:name[0].start]
            generic = name[0].norm in JOURNAL_WORDS | ARTICLES | {"international", "european"}
            if ":" in gap or (generic and re.search(r"[.–—-]", gap)):
                name = segments[n - 1] + name
        elif n > 0 and all(w.norm in JOURNAL_WORDS | ARTICLES | {"international"} for w in name) \
                and ":" in title[segments[n - 1][-1].end:name[0].start]:
            # "Machine Learning and Applications: An International Journal": these words are no name by themselves
            name = segments[n - 1] + name
        return _surface(title, name), "journal-word"
    # "Discipline Filosofiche, XXXVII, 1, 2027: ...", "Social Lens (Volume 3, issue 2, 2026)":
    # a name followed by the number of an issue
    first = segments[0] if segments else []
    name = _trim_issue_numbers(first)
    numbered = len(name) < len(first) or (len(segments) > 1 and segments[1][0].norm in ("vol", "volume", "issue"))
    if numbered and len(name) >= 2:
        return _surface(title, name), "issue-number"
    return None
