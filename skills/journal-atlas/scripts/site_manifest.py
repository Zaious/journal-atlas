#!/usr/bin/env python3
"""Print the facts the website needs about every entry, as JSON on stdout.

The website builds one page per entry (demo/frontend/prerender.js). Which
tier an entry is, and so whether search engines may index its page, is
decided here by `fit_score.detect_tier` -- the same function the scorer, the
API and sync_counts use -- so the site cannot disagree with them about it.

Each item:
    slug          file name without .md (unique across folders; checked here)
    path          path under references/journals/, with forward slashes
    folder        the folder part of `path` ("psychology", "conferences/hci")
    name          the entry's H1
    tier          Sourced | AI-Researched | Estimated | Skeleton
    disputes      open disputes (docs/GOVERNANCE.md section 4), may be empty
    venue_type    "Journal", "Conference", ... from the Identity table, or null
    publisher     from the Identity table, or null when pending
    issn          print and online ISSNs that are filled in
    last_verified the "Last verified" date at the top of the entry, or null
    fields        how many rows carry a real value (see substantive_fields)
    facts         this venue's own submission facts, for the top of its page:
                  {label, value, links: [{text, url}], more} -- `links` are the
                  cell's sources, `more` says that the value was cut
    ai_text       "banned" | "editing_only" | "limited" | null (the entry records
                  none of them, which is not a permission): the same answer the
                  calls page and its filter go by (venue_terms.py)
    ai_leniency   the entry's own rating of the AI policy, 1 to 5, or null
    fee           what an author pays (author_fees.py)
    ai_notice     where ai_text is null: {kind: "disclose", by}, {kind: "silent"},
                  {kind: "not_a_target"}, {kind: "writing", by},
                  {kind: "unknown", by} or null (ai_notice.py)
    abbreviation  from the Identity table, or null
    publication_status  {status, note} from the entry's banner, or null
    language_class  english-only | english-and-other | non-english | unverified
    submission_languages  languages full manuscripts are accepted in, or null
    indexable     whether search engines may index the page (see MIN_FIELDS)

Usage: python scripts/site_manifest.py > manifest.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_notice  # noqa: E402
import fit_score  # noqa: E402
import venue_terms  # noqa: E402
from ai_notice import plain  # noqa: E402

JOURNALS = Path(__file__).resolve().parent.parent / "references" / "journals"
ISSN = re.compile(r"(?<![\d-])\d{4}-\d{3}[\dXx](?![\d-])")
PENDING = re.compile(r"^\*?\(pending\)\*?$|^pending$|^n/?a$|^—$|^-$", re.I)


ROW = re.compile(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.*?)\s*\|")
# A value that says there is no value: blank, pending, a placeholder in
# italics, "Not stated", "Unknown", "Blank. No source read", "N/A", a dash.
NO_VALUE = re.compile(
    r"^$|^\*\(.*\)\*$|^\*[^*]*\*$|^[—–-]+$|^n/?a\b|^(?:blank|pending|unknown|not stated|not found|not reported|"
    r"not assessed|not available|not publicly|no data|none found|none stated|none published|"
    r"subscription / unknown|the journal (?:publishes|states|gives|lists) no|no (?:percentage|figure|rate|number)\b)",
    re.I,
)
# A filled cell that only says the figure is not published or not available.
ABSENCE = re.compile(r"\b(?:as not available|not available|publishes no|no .{0,20}published|not published|n/a)\b", re.I)
# Rows every entry has from the automatic scaffold (OpenAlex, ISSN portal,
# national lists): they say what the venue is, not what submitting there is like.
SCAFFOLD = {
    "Abbreviation", "Venue type", "Publisher", "ISSN (Print)", "ISSN (Online)", "Series ID",
    "URL", "Founded", "h-index", "Articles per year (approx.)", "OpenAlex ID", "Country",
}


def template_values() -> dict[str, str]:
    """Label -> the TEMPLATE.md cell, so an untouched template row counts as empty."""
    out: dict[str, str] = {}
    for line in (JOURNALS.parent.parent / "TEMPLATE.md").read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            out.setdefault(m.group(1).strip(), m.group(2).strip())
    return out


# Which pages search engines may index. Only Sourced and AI-Researched
# entries, and of those only the ones with enough of their own content: a page
# that is mostly "(pending)" is the thin, mass-produced kind Google's scaled
# content abuse policy is about. Set 2026-12-18 from the distribution then:
# AI-Researched entries had a median of 11 substantive fields (p25 10) and most
# had 3 or more key facts; Sourced entries had at least 46 fields. Below either
# line a page opens with one or two facts and a column of blanks.
INDEXABLE_TIERS = {"Sourced", "AI-Researched"}
MIN_FIELDS = 10
MIN_FACTS = 3

# Sections whose rows describe how the entry was researched, not the venue.
PROCESS_SECTIONS = {"ai-research notes (sources, blanks, and cross-language checks)", "changelog"}


def _rows(text: str):
    """(h2, h3, line) for every line, with the headings it sits under (lowercased)."""
    h2 = h3 = ""
    for line in text.splitlines():
        if line.startswith("## "):
            h2, h3 = line[3:].strip().lower(), ""
        elif line.startswith("### "):
            h3 = line[4:].strip().lower()
        else:
            yield h2, h3, line


def _bullet_value(line: str) -> str | None:
    """The value of a bullet line ("- **Label**: value" or "- value"), or None."""
    m = re.match(r"^\s*[-*] (?:\*\*[^*]+\*\*:?\s*:?\s*)?(.*)$", line)
    return m.group(1).strip() if m else None


def substantive_fields(text: str, template: dict[str, str]) -> int:
    """How many rows carry a real value about this venue.

    Counted: table rows whose value cell is filled (not blank, pending, a
    placeholder, "Not stated", "Unknown" or the template's own text), leaving
    out the scaffold rows every entry gets automatically; filled bullet points
    (first-hand reports, editorial statements, framing notes, strategic notes);
    and "AI-research note" lines. Not counted: the notes on how the entry was
    researched (sources consulted, blanks left, searches that found nothing).
    """
    n = 0
    for h2, h3, line in _rows(text):
        if h3 in PROCESS_SECTIONS or h2 in PROCESS_SECTIONS:
            continue
        m = ROW.match(line)
        if m:
            label, value = m.group(1).strip(), m.group(2).strip()
            if label in SCAFFOLD or NO_VALUE.match(value) or value == template.get(label):
                continue
            n += 1
        elif h2 in ("soft metadata", "strategic notes") and (v := _bullet_value(line)) is not None:
            if not NO_VALUE.match(v) and not v.lower().startswith(("*(pending", "(pending")):
                n += 1
        elif line.startswith("> AI-research note"):
            n += 1
    return n


# The facts a page opens with, in this order: (section, row label, shown as).
KEY_FACTS = [
    ("peer review", "Type", "Peer review"),
    ("review format", "Anonymization", "Review"),
    ("format", "Word limit", "Word limit"),
    ("submission format", "Page limit (submission)", "Page limit"),
    ("format", "Abstract limit", "Abstract"),
    ("open access", "Model", "Access model"),
    ("open access", "APC (if OA chosen)", "APC"),
    ("review cycle time", "Time to first decision", "First decision"),
    ("review cycle time", "Time to acceptance (total)", "Time to acceptance"),
    ("metrics", "Acceptance Rate", "Acceptance rate"),
    ("submission cycle", "Acceptance rate (recent year)", "Acceptance rate"),
    ("metrics", "Desk Rejection Rate", "Desk rejection"),
    ("submission cycle", "Submission deadline pattern", "Deadlines"),
    ("submission cycle", "Rebuttal allowed?", "Rebuttal"),
    ("ai policy", "Summary", "AI policy"),
]


# Never cut: what follows the first figure can change what an author pays or may
# send (a second fee, a waiver, another page's limit).
WHOLE = {"Word limit", "Page limit (submission)", "Abstract limit", "APC (if OA chosen)"}


MD_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def source_links(value: str) -> list[dict[str, str]]:
    """The addresses a cell cites, in order, each once."""
    seen: dict[str, str] = {}
    for text, url in MD_LINK.findall(value):
        seen.setdefault(url, text)
    for url in re.findall(r"(?<!\()https?://[^\s)\]|;,]+", MD_LINK.sub(" ", value)):
        seen.setdefault(url.rstrip("."), "source")
    return [{"text": text, "url": url} for url, text in seen.items()]


def abbreviation(value: str | None) -> str | None:
    """The short name alone: the cell often goes on to say where it is used."""
    v = re.split(r"\s*[(;,\[]|\s+(?:is|as|used|and|or)\s|\s[—–/]\s", (value or "").replace("*", "").strip(), maxsplit=1)[0]
    v = v.strip(" \"“”")
    if not v or len(v) > 30 or re.match(r"(?:not?|none|crossref|blank|pending|unknown|n/a)\b", v, re.I):
        return None
    return v


# Where a value came from while the entry was being written: "the scaffold carried no APC value".
_WORKING_NOTE = re.compile(r"\b(?:scaffold|spine)(?:'s|ed)?\b|\bURL above\b|\bcurl\b", re.I)


def without_notes(value: str) -> str:
    """A cell without the sentences and clauses that are notes on the entry's own making."""
    value = re.sub(r"[,;:]?\s*(?:mirror |(?:Wayback|page) (?:\d{4}-\d{2}-\d{2} )?)?URL above(?=[,;)])", "", value)
    value = re.sub(r";[^();]*\bcurl\b[^();]*(?=\))", "", value)
    if not _WORKING_NOTE.search(value):
        return value
    kept = []
    for sentence in re.split(r"(?<=[.])\s+(?=[A-Z])", re.sub(r"\s*\([^()]*\b(?:scaffold|spine|URL above)\b[^()]*\)", "", value)):
        clauses = [c for c in re.split(r"(?<=;)\s+", sentence) if not _WORKING_NOTE.search(c)]
        if clauses:
            text = re.sub(r";$", ".", " ".join(clauses))
            kept.append(text[0].upper() + text[1:] if sentence[0].isupper() else text)
    return " ".join(kept)


def key_facts(text: str, template: dict[str, str]) -> list[dict[str, str]]:
    """This venue's own submission facts, for the top of its page."""
    found: dict[tuple[str, str], dict] = {}
    first_hand = 0
    for h2, h3, line in _rows(text):
        section = h3 or h2
        m = ROW.match(line)
        if m:
            label, value = m.group(1).strip(), m.group(2).strip()
            if NO_VALUE.match(value) or value == template.get(label):
                continue
            key = (section, label)
            if key in found or ABSENCE.search(value[:90]) or not (short := plain(without_notes(value), None if label in WHOLE else 300)):
                continue
            found[key] = {"value": short, "links": source_links(value), "more": short.endswith("…")}
            if key == ("ai policy", "Summary") and (words := ai_notice.supporting_words(text)):
                # The part that the verdict above it rests on, not the first 300 characters.
                links = source_links(ai_notice.supporting_text(text)["text"]) or source_links(value)
                found[key] = {"value": words, "links": links, "more": words.endswith("…") or words.startswith("…")}
        elif h3 == "first-hand reports" and (v := _bullet_value(line)) and not NO_VALUE.match(v) and "pending" not in v.lower()[:20]:
            first_hand += 1
    facts = []
    if languages := fit_score.submission_languages(text):
        facts.append({"label": "Submission languages", "value": ", ".join(languages)})
    if share := fit_score.english_share(text):
        facts.append({"label": "Articles in English", "value": share})
    seen_names: set[str] = set()
    for section, label, name in KEY_FACTS:
        value = found.get((section, label))
        if value and name not in seen_names:
            facts.append({"label": name, **value})
            seen_names.add(name)
    # A conference's two rows often say the same: "Double-blind".
    blind = {f["label"]: set(re.findall(r"\b(single|double|triple|open)\b", f["value"].lower())) for f in facts if f["label"] in ("Peer review", "Review")}
    if len(blind) == 2 and blind["Review"] and blind["Review"] == blind["Peer review"]:
        facts = [f for f in facts if f["label"] != "Review"]
    if first_hand:
        facts.append({"label": "First-hand reports", "value": f"{first_hand} in this entry"})
    return facts


def with_submission_fee(facts: list[dict], fee: str | None) -> list[dict]:
    """A fee to submit, before the APC: a card that says "APC: none" alone reads
    as free. The amount is the one the calls page shows."""
    if not fee:
        return facts
    at = next((i for i, f in enumerate(facts) if f["label"] == "APC"), len(facts))
    return [*facts[:at], {"label": "Submission fee", "value": fee}, *facts[at:]]


def ai_leniency(text: str) -> int | None:
    """The number in the entry's own row "Leniency (1-5)"."""
    m = re.search(r"^\|\s*\**Leniency\b[^|]*\|\W*([1-5])\b", text, re.M)
    return int(m.group(1)) if m else None


def identity_field(text: str, label: str) -> str | None:
    m = re.search(rf"^\|\s*\*\*{re.escape(label)}\*\*\s*\|\s*(.*?)\s*\|\s*$", text, re.M)
    if not m:
        return None
    value = m.group(1).strip()
    return None if not value or PENDING.match(value) else value


def main() -> int:
    items = []
    template = template_values()
    seen: dict[str, str] = {}
    for path in sorted(JOURNALS.rglob("*.md")):
        rel = path.relative_to(JOURNALS).as_posix()
        slug = path.stem
        if slug in seen:
            print(f"site_manifest: {rel} and {seen[slug]} share the slug {slug}", file=sys.stderr)
            return 1
        seen[slug] = rel
        text = path.read_text(encoding="utf-8")
        h1 = re.search(r"^# (.+)$", text, re.M)
        verified = re.search(r"\*\*Last verified\*\*:\s*(\d{4}-\d{2}-\d{2})", text)
        issn = [v for v in (identity_field(text, "ISSN (Print)"), identity_field(text, "ISSN (Online)")) if v]
        tier = fit_score.detect_tier(text).split(" ")[0]
        fields = substantive_fields(text, template)
        facts = key_facts(text, template)
        enough = fields >= MIN_FIELDS and len(facts) >= MIN_FACTS
        terms = venue_terms.terms_of(path)
        facts = with_submission_fee(facts, terms["fee"]["submission"])
        languages = fit_score.submission_languages(text)
        status, status_note = fit_score.publication_status(text)
        items.append({
            "slug": slug,
            "path": rel,
            "folder": rel.rsplit("/", 1)[0],
            "name": h1.group(1).strip() if h1 else slug,
            "tier": tier,
            "disputes": fit_score.detect_disputes(text),
            "venue_type": identity_field(text, "Venue type"),
            "publisher": identity_field(text, "Publisher"),
            "abbreviation": abbreviation(identity_field(text, "Abbreviation")),
            "publication_status": {"status": status, "note": status_note} if status else None,
            "issn": list(dict.fromkeys(m.upper() for v in issn for m in ISSN.findall(v))),
            "last_verified": verified.group(1) if verified else None,
            "fields": fields,
            "facts": facts,
            "fee": terms["fee"],
            "ai_text": terms["ai_text"],
            "ai_notice": terms["ai_notice"],
            "ai_leniency": ai_leniency(text),
            "language_class": fit_score.language_class(languages),
            "submission_languages": languages,
            "indexable": tier in INDEXABLE_TIERS and enough,
        })
    json.dump(items, sys.stdout)  # ASCII, so no console encoding can break it
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
