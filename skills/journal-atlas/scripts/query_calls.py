#!/usr/bin/env python3
"""
query_calls.py - Open calls for papers, by topic and deadline.

Reads data/calls-for-papers/calls.json, which is part of the repository and of
the plugin but not of the zip for claude.ai, where only the entries are
searched. A call is a notice that somebody
posted: it is not scored, and nothing here judges the event or the journal.

    python scripts/query_calls.py --words "generative AI,large language models,knowledge work"
    python scripts/query_calls.py --words "ethics" --within-days 60 --kind special-issue
    python scripts/query_calls.py --words "ethics" --no-fee --ai-drafting
    python scripts/query_calls.py --words "programming languages" --outcome journal
    python scripts/query_calls.py --venue synthese

Two places are searched. The entries record special issues and submission
deadlines that were read on the venue's own pages: cfp/official.py cuts them
into one item per call, and these are printed first, each with what the entry
says of fees, length and text written with AI. The dataset holds what
aggregators list.

--no-fee keeps the calls of venues where publishing is usually free: the entry
says so, or it names a subscription route and records no submission, publication
or page charge. A venue whose cost is not known is left out and counted.
--ai-drafting is for a paper with text written by AI: it leaves out the venues
that do not accept such text. A venue whose entry records no ban and no limit is
kept and says so, with the entry's words on the policy: most ask for
disclosure. That is not a permission.

--outcome keeps the conferences whose accepted papers go where you want them:
journal, proceedings, abstracts, selected (some papers are invited to a journal
afterwards and reviewed again) or none (nothing is published); cfp/outcome.py
says what each means. For most conferences nobody has read it yet: those are
left out and counted, which does not mean that they publish nothing.

A term matches when every word of it stands in the call's title, topics, venue
or series. A word of four letters or more also matches the start of a longer
one ("philosoph" finds "philosophy"); a shorter one must match exactly, so that
"AI" does not find "aid". Calls that match more terms come first, then the
nearest deadline.

The dataset holds only calls whose venue has an entry, whose journal a national
register puts at level 1 or above, or whose host is an institution or a society,
and conferences from three lists that people maintain by hand
(data/calls-for-papers/README.md). Calls whose deadline has passed on the day of
the search are left out and counted.

License: MIT
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402
import ai_notice  # noqa: E402
import author_fees  # noqa: E402
from cfp import model, official, outcome, publish  # noqa: E402
from cfp.official import dates_in  # noqa: E402,F401  (demo/backend and the tests read it here)

DATA = Path(__file__).resolve().parent / "../../../data/calls-for-papers"
SITE_NAMES = {"by-hand": "read by hand", "philevents": "PhilEvents", "wikicfp": "WikiCFP", "upenn": "UPenn CFP", "linguistlist": "LINGUIST List",
              "conference-map": "Conference Map", "hci-deadlines": "hci-deadlines", "ccfddl": "CCF Deadlines", "venue-radar": "Venue Radar",
              "springer": "Springer Nature Link", "taylor-francis": "Taylor & Francis", "elsevier": "ScienceDirect", "wiley": "Wiley Online Library",
              "sage": "Sage Journals", "oxford": "Oxford Academic", "cambridge": "Cambridge Core", "apa": "APA Journals",
              "informs": "INFORMS PubsOnLine", "aom": "Academy of Management", "aaa": "American Accounting Association"}
KINDS = ["special-issue", "journal-call", "publication", "book", "prize", "summer-school", "workshop", "conference", "other"]
CHECKED = {
    "entry": "its venue has an entry in Journal Atlas",
    "listed-host": "the listing names an institution as host; the host's own site was not seen",
    "register": "its journal is at level 1 or above in a national register (JUFO or the Norwegian Register)",
    "address": "its page is on a site of an institution or a society",
    "curated-list": "on a list of conferences that people maintain by hand, with the conference's own page; not each date was compared with it",
}


_ENTRY_ROW = re.compile(r"^\|\s*\*\*(Special issues\?|Submission deadline pattern)\*\*\s*\|(.*)\|\s*$", re.MULTILINE)


def words_of(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def term_matches(term: str, words: list[str]) -> bool:
    wanted = words_of(term)
    return bool(wanted) and all(
        any(w == have or (len(w) >= 4 and have.startswith(w)) for have in words) for w in wanted)


def checked(call: dict) -> str:
    """What the call rests on: a key of CHECKED, or "none"."""
    return publish.basis(call) or "none"


def entry_conditions(slug: str) -> dict | None:
    """The fees, length limit and AI rule of an entry; None when there is no such entry."""
    path = _paths(fit_score.JOURNALS_ROOT).get(slug)
    return _read_here(path) if path else None


@functools.lru_cache(maxsize=4)
def _paths(root: Path) -> dict[str, Path]:
    """The folder is listed once: a search asks for the entry of every call it finds."""
    return {p.stem: p for p in fit_score.entry_files(root)}


def conditions_of(content: str, journal: dict) -> dict:
    """What an entry asks of a paper: the fees (author_fees.py), the length limit, and the AI rule with the words it rests on."""
    found = official.conditions(journal, content)
    return {**found, **author_fees.as_conditions(content, journal),
            "ai_policy": found["ai_policy"] and ai_notice.supporting_words(content)}


@functools.lru_cache(maxsize=None)
def _read_here(path: Path) -> dict:
    return conditions_of(path.read_text(encoding="utf-8"), fit_score.parse_journal_file(path))


def search(calls: list[dict], today: dt.date, terms: list[str] = (), within_days: int | None = None,
           kinds: list[str] = (), venue: str | None = None, no_fee: bool = False, ai_drafting: bool = False,
           outcomes: list[str] = ()) -> tuple[list[dict], dict]:
    """(matching calls, how many matching ones were left out and why)."""
    found, left_out = [], {"passed": 0, "no_deadline": 0, "nothing_found": 0, "ai": 0, "fee": 0, "fee_unknown": 0, "outcome": 0, "outcome_unknown": 0}
    for call in calls:
        event = call.get("event") or {}
        words = words_of(" ".join([call.get("title") or "", *(call.get("topics") or []), call.get("venue_name") or "",
                                   call.get("series") or ""]))
        hits = [t for t in terms if term_matches(t, words)]
        if (terms and not hits) or (kinds and call.get("kind") not in kinds) or (venue and call.get("venue") != venue):
            continue
        if not call.get("deadline"):
            left_out["no_deadline"] += 1
            continue
        days = (dt.date.fromisoformat(call["deadline"]) - today).days
        if days < 0:
            left_out["passed"] += 1
            continue
        if within_days is not None and days > within_days:
            continue
        level = checked(call)
        if level == "none":  # not in the dataset; an older copy of the data can hold some
            left_out["nothing_found"] += 1
            continue
        terms_of = entry_conditions(call["venue"]) if call.get("venue") else None  # only an entry says what a venue asks
        if why := fits(terms_of or {}, no_fee, ai_drafting) or outcome_fits(call.get("outcome"), outcomes):
            left_out[why] += 1
            continue
        found.append({
            "id": call.get("id"), "title": call["title"], "kind": call.get("kind"), "deadline": call["deadline"], "days_left": days,
            "matched": hits, "entry": call.get("venue"), "venue_name": call.get("venue_name"),
            "organizer": call.get("organizer"), "submit": call.get("submit"), "outcome": call.get("outcome"), "dates": call.get("dates") or [],
            "area": call.get("area"), "note": call.get("note"),
            "place": ", ".join(p for p in (event.get("city"), event.get("country")) if p) or event.get("mode"),
            "conditions": terms_of, "checked": level, "checked_means": CHECKED.get(level, level), "official_url": call.get("official_url"),
            "sources": [{"name": urlsplit(s["url"]).netloc if s["site"] == "by-hand" else SITE_NAMES.get(s["site"], s["site"]), "url": s["url"], "read": s.get("read")}
                        for s in call.get("sources") or []],
        })
    found.sort(key=lambda c: (-len(c["matched"]), c["deadline"], c["title"]))
    return found, left_out


def matching_part(text: str, terms: list[str], today: dt.date) -> str:
    """"3 open calls: A (1 May 2027); B (2 May 2027); C (...)" -> the calls that
    match a term and are still open, when the row lists each with its own date."""
    label, colon, rest = text.partition(": ")
    parts = [p.strip() for p in (rest if re.search(r"\b(?:call|collection|issue|topic)s?$", label, re.I) else text).split("; ")]
    if not terms or len(parts) < 2 or not all(dates_in(p) for p in parts):
        return text
    kept = [p for p in parts if any(term_matches(t, words_of(p)) for t in terms) and max(dates_in(p)) >= today]
    return "; ".join(kept) or text


def topics_met(terms: list[str], journal: dict, hits: list[str]) -> list[str]:
    """The terms that a venue covers: `hits`, and those its topic table has under
    the same or another name ("human-AI": Innovative Human-Technology Interaction)."""
    rows = fit_score.topic_rows(journal)
    paper = fit_score.Paper(topics=list(terms))
    fit_score.expand_topics(paper, [journal])
    return [t for t in terms if t in hits or t in paper.topic_aliases
            or any(term_matches(t, words_of(row)) for row in rows)]


def search_entries(today: dt.date, terms: list[str] = (), within_days: int | None = None,
                   venue: str | None = None) -> list[dict]:
    """Special issues and conference deadlines that the entries record, with a
    date still to come. The text is the entry's own; `next_date` is the first
    date in it that has not passed, which may be an abstract or an event date."""
    found = []
    for path in fit_score.entry_files(fit_score.JOURNALS_ROOT):
        if venue and path.stem != venue:
            continue
        content = path.read_text(encoding="utf-8")
        head = next((line[2:].strip() for line in content.splitlines() if line.startswith("# ")), path.stem)
        for row, cell in _ENTRY_ROW.findall(content):
            links = re.findall(r"\]\((https?://[^)\s]+)\)", cell)
            read = re.search(r"\bread (\d{4}-\d\d-\d\d)", cell)
            text = re.sub(r"\s*\(\[[^\]]*\]\([^)]*\)(?:[^()]|\[[^\]]*\]\([^)]*\))*\)", "", cell)  # the source note
            text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).strip(" *")
            if row == "Special issues?":
                text = matching_part(text, terms, today)
            ahead = sorted(d for d in dates_in(text) if d >= today)
            if not ahead or (within_days is not None and (ahead[0] - today).days > within_days):
                continue
            words = words_of(f"{head} {text}")
            hits = [t for t in terms if term_matches(t, words)]
            if row != "Special issues?":  # a conference takes papers on all its topics
                hits = topics_met(terms, fit_score.parse_journal_file(path), hits)
            if terms and not hits:
                continue
            if fit_score.parse_journal_file(path).get("publication_status") in ("ceased", "closed"):
                break
            found.append({"venue": head, "entry": path.stem, "matched": hits, "next_date": ahead[0].isoformat(),
                          "days_left": (ahead[0] - today).days,
                          "kind": "special-issue" if row == "Special issues?" else "conference",
                          "text": text, "urls": links, "read": read.group(1) if read else None})
    found.sort(key=lambda c: (-len(c["matched"]), c["next_date"], c["venue"]))
    return found


FEES = {True: "usually free", False: "charged", None: "not known"}
AI_RULES = {"banned": "text written with AI is not accepted",
            "editing_only": "AI is accepted for language editing only, not for drafting",
            "limited": "text written with AI is limited; read the policy",
            None: "no ban or limit recorded, which is not a permission"}


def fee_line(call: dict) -> str:
    """What the entry says a paper costs, in one line."""
    parts = [FEES[call["no_fee"]] + (f", unless {call['fee_cover']}" if call["no_fee"] is False and call["fee_cover"] else "")]
    if call["no_fee"] and not call["no_fee_stated"]:
        parts.append("it has a subscription route, and the entry does not say whether there are page or other charges")
    if call["submission_fee"]:
        parts.append(f"submission fee {call['submission_fee']}")
    elif call["no_fee_stated"] and call["submission_fee_status"] is None:
        parts.append("whether there is a submission fee is not recorded")
    if call["publication_fee"]:
        parts.append(f"publication fee {call['publication_fee']}")
    if call["page_charge"]:
        parts.append(f"page charge {call['page_charge']}")
    if call["donation"]:
        parts.append("a donation is compulsory")
    parts += [f"in some cases also: {text}" for text in call.get("extra_charges") or ()]
    if call["apc"] and call["apc"] != "0":
        parts.append(f"open access {call['apc']}" + (" (optional)" if call["oa_model"] in ("hybrid", "subscription") else ""))
    elif call["oa_model"] == "hybrid" and call["apc"] is None:
        parts.append("optional open access, fee not known")
    if call.get("kind") == "conference":
        parts.append("registration to attend is not counted")
    return "; ".join(parts)


def ai_line(call: dict) -> str:
    line = AI_RULES[call["ai_text_rule"]]
    if call["ai_permission_needed"] and call["ai_text_rule"] != "banned":
        line += "; permission is asked for"
    return line + (f". Policy: {call['ai_policy']}" if call["ai_policy"] else ". No AI rule was found; ask the editors")


def fits(call: dict, no_fee: bool, ai_drafting: bool) -> str | None:
    """Why a filter leaves this call out, or None when it stays."""
    if ai_drafting and call.get("ai_text_rule") in fit_score.REFUSES_AI_DRAFTS:
        return "ai"
    if no_fee and call.get("no_fee") is not True:
        return "fee" if call.get("no_fee") is False else "fee_unknown"
    return None


def outcome_fits(found: dict | None, wanted: list[str]) -> str | None:
    """Why --outcome leaves this call out, or None when it stays."""
    types = outcome.types_of(found)
    if not wanted or set(types) & set(wanted):
        return None
    return "outcome" if types and types != ["unstated"] else "outcome_unknown"


@functools.lru_cache(maxsize=1)
def from_publishers(path: Path) -> dict[str, list[tuple[str, set[str]]]]:
    """{entry: [(title, dates)]} of the calls in the dataset that were read on a publisher's
    own list of them. That list is read again as a whole and an entry is not,
    so these stand for what the entry says about the same calls."""
    held: dict[str, list[tuple[str, set[str]]]] = {}
    calls = json.loads(path.read_text(encoding="utf-8"))["calls"] if path.is_file() else []
    for call in calls:
        if call.get("venue") and any(s.get("role") == "publisher" for s in call["sources"]):
            dates = {call.get("deadline"), *(d["date"] for d in call.get("dates") or [])}
            held.setdefault(call["venue"], []).append((model.title_key(call["title"]), dates))
    return held


_PLAIN = set("a an and at by call calls for from in issue its of on or papers special the to with".split())


def is_held(call: dict, held: list[tuple[str, set[str]]]) -> bool:
    """Whether one of the publisher's calls is this one of the same entry: the same
    title, or the same date and most of the words of the shorter title. An entry
    often has a title without its second half, or a few words for it."""
    key = model.title_key(call["title"])
    words = set(key.split()) - _PLAIN
    dates = {s["date"] for s in call.get("later") or []} | {call.get("deadline"), call.get("next_date")} - {None}
    for title, theirs in held:
        other = set(title.split()) - _PLAIN
        if key == title or (dates & theirs and words and other and len(words & other) > min(len(words), len(other)) / 2):
            return True
    return False


def search_official(today: dt.date, terms: list[str] = (), within_days: int | None = None, kinds: list[str] = (),
                    venue: str | None = None, no_fee: bool = False, ai_drafting: bool = False,
                    outcomes: list[str] = ()) -> tuple[list[dict], list[dict], dict]:
    """(single calls, rows kept whole, how many matching ones a filter left out)."""
    left_out = {"ai": 0, "fee": 0, "fee_unknown": 0, "outcome": 0, "outcome_unknown": 0}
    topics = {p.stem: p for p in fit_score.entry_files(fit_score.JOURNALS_ROOT)} if terms else {}

    def pick(items: list[dict]) -> list[dict]:
        kept = []
        for item in items:
            if (venue and item["entry"] != venue) or (kinds and item["kind"] not in kinds) \
                    or (within_days is not None and item["days_left"] > within_days):
                continue
            words = words_of(f"{item['venue']} {item.get('title') or item['text']}")
            hits = [t for t in terms if term_matches(t, words)]
            if item["kind"] == "conference" and terms:  # a conference takes papers on all its topics
                hits = topics_met(terms, fit_score.parse_journal_file(topics[item["entry"]]), hits)
            if terms and not hits:
                continue
            why = fits(item, no_fee, ai_drafting) or outcome_fits(item.get("outcome"), outcomes)
            if why:
                left_out[why] += 1
                continue
            kept.append({**item, "matched": hits})
        kept.sort(key=lambda c: (-len(c["matched"]), c.get("deadline") or c["next_date"], c["entry"]))
        return kept

    calls, whole = official.open_calls(today, fit_score.JOURNALS_ROOT)
    held = from_publishers(DATA / "calls.json")
    calls = [c for c in calls if c["kind"] != "special-issue" or not is_held(c, held.get(c["entry"], []))]
    whole = [w for w in whole if w["kind"] != "special-issue" or w["entry"] not in held]
    paths = {p.stem: p for p in fit_score.entry_files(fit_score.JOURNALS_ROOT)}
    calls, whole = ([{**item, **official.with_own_length(_read_here(paths[item["entry"]]), item.get("own_words"))} for item in items] for items in (calls, whole))
    return pick(calls), pick(whole), left_out


def _conditions_text(c: dict) -> list[str]:
    limit = f"{c['word_limit']:,} words" if c["word_limit"] else f"{c['character_limit']:,} characters" if c["character_limit"] else "not stated"
    return [f"  Fee: {fee_line(c)}", f"  Length limit: {limit}", f"  AI: {ai_line(c)}"]


def outcome_left_out(left_out: dict) -> list[str]:
    return [text for n, text in ((left_out["outcome"], f"{left_out['outcome']} whose accepted papers go elsewhere"),
                                 (left_out["outcome_unknown"], f"{left_out['outcome_unknown']} where it is not known what becomes of the papers")) if n]


def official_as_text(calls: list[dict], whole: list[dict], left_out: dict, limit: int) -> str:
    due = {"abstract": "abstract", "proposal": "proposal", "manuscript": "full paper"}
    lines = [f"{len(calls)} open calls read on the venues' own pages match" + (f", first {limit} shown" if len(calls) > limit else "") + "."]
    for c in calls[:limit]:
        later = "; then " + ", ".join(f"{due.get(s['for'], 'next date')} {s['date']}" for s in c["later"]) if c["later"] else ""
        lines += ["", f"- {c['title']}  [{c['kind']}]"]
        if c["title"] != c["venue"]:
            lines.append(f"  Venue: {c['venue']}")
        lines.append(f"  Deadline: {c['deadline']} ({c['days_left']} days left{', ' + due[c['deadline_for']] if c['deadline_for'] else ''}){later}")
        if c["kind"] == "conference":
            lines.append(f"  Accepted papers: {outcome.in_words(c['outcome'])}")
        lines += _conditions_text(c)
        lines.append(f"  Entry: {c['entry']}" + (f"; page read {c['read']}" if c["read"] else ""))
        lines += [f"  Page: {url}" for url in c["urls"][:3]]
    if whole:
        lines += ["", f"{len(whole)} more entries record calls in words that cannot be cut into single calls; as the entry has it:"]
        for c in whole[:limit]:
            text = c["text"] if len(c["text"]) <= 500 else c["text"][:500].rsplit(" ", 1)[0] + " ... (cut; see the entry)"
            lines += ["", f"- {c['venue']}  [{c['kind']}]", f"  {text}", *_conditions_text(c),
                      f"  Entry: {c['entry']}" + (f"; page read {c['read']}" if c["read"] else "")]
            lines += [f"  Page: {url}" for url in c["urls"][:3]]
    if any(left_out.values()):
        lines += ["", "Left out by the filters: " + ", ".join(text for text in (
            f"{left_out['ai']} at venues that do not accept text written with AI" if left_out["ai"] else "",
            f"{left_out['fee']} at venues that charge" if left_out["fee"] else "",
            f"{left_out['fee_unknown']} at venues whose cost is not known" if left_out["fee_unknown"] else "",
            *outcome_left_out(left_out)) if text) + "."]
    return "\n".join(lines)


SUBMIT = {"abstract": "an abstract; the source names no paper after it", "paper": "a paper", None: "abstract or paper: the source does not say",
          "late": "late-breaking or side formats only; the main deadline has passed"}
STEP = {"abstract": "abstract", "paper": "paper", "optional-paper": "optional paper", None: "date"}


def dates_after(call: dict) -> str:
    """What is due on the deadline and on every other date still to come, in brackets. A date for one part can be before the deadline."""
    today = (dt.date.fromisoformat(call["deadline"]) - dt.timedelta(days=call["days_left"])).isoformat()
    ahead = [d for d in call["dates"] if d["date"] >= today and d["track"] != "invited"]
    shown = [f"{STEP[d['for']]}{' for a ' + d['part'] if d.get('part') else ''}{'' if d['track'] == 'regular' else ' (' + d['track'] + ')'} {d['date']}" for d in ahead[:4]]
    return f" ({', '.join(shown)}{', ...' if len(ahead) > 4 else ''})"


def as_text(found: list[dict], left_out: dict, as_of: str, limit: int) -> str:
    lines = [f"{len(found)} open calls from aggregator sites match" + (f", first {limit} shown" if len(found) > limit else "")
             + f". Data read up to {as_of}."]
    for c in found[:limit]:
        lines += ["", f"- {c['title']}  [{c['kind']}]", f"  Deadline: {c['deadline']} ({c['days_left']} days left)"]
        if c["dates"]:
            lines.append(f"  To submit: {SUBMIT[c['submit']]}" + dates_after(c))
        if c["kind"] in ("conference", "workshop"):
            lines.append(f"  Accepted papers: {outcome.in_words(c['outcome'])}")
        if c["note"]:
            lines.append(f"  Note: {c['note']}")
        for label, value in (("Journal", c["venue_name"]), ("Entry", c["entry"]), ("Organizer", c["organizer"]),
                             ("Place", c["place"]), ("Call's own page", c["official_url"] or "not given by the source")):
            if value:
                lines.append(f"  {label}: {value}")
        lines += _conditions_text(c["conditions"]) if c["conditions"] else ["  Fee and AI rule: not known here; the venue has no entry"]
        lines.append(f"  Checked: {c['checked_means']}")
        lines.append("  Source: " + "; ".join(f"{s['name']} {s['url']}" for s in c["sources"]))
    lines += ["", f"Left out: {left_out['passed']} past their deadline, {left_out['no_deadline']} without a deadline"
                  + (f", {left_out['ai']} at venues that do not accept text written with AI" if left_out["ai"] else "")
                  + (f", {left_out['fee'] + left_out['fee_unknown']} that charge or whose cost is not known" if left_out["fee"] + left_out["fee_unknown"] else "")
                  + "".join(f", {text}" for text in outcome_left_out(left_out)) + ".",
              "Dates are as the source site gives them and can be wrong or changed; some calls also have an earlier "
              "abstract deadline. Confirm every date on the call's own page before planning around it."]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Open calls for papers, by topic and deadline.")
    ap.add_argument("--words", default="", help="terms separated by commas; a call matching any of them is listed")
    ap.add_argument("--within-days", type=int, default=None, help="only deadlines at most this many days away")
    ap.add_argument("--kind", default="", help="kinds separated by commas: " + ", ".join(KINDS))
    ap.add_argument("--venue", default=None, help="file name of an entry, without .md")
    ap.add_argument("--no-fee", action="store_true", help="only venues whose entry shows that nothing has to be paid to publish")
    ap.add_argument("--ai-drafting", action="store_true",
                    help="the paper has text written with AI: leave out venues that do not accept it")
    ap.add_argument("--outcome", default="", help="what becomes of accepted papers, separated by commas: "
                    + ", ".join(t for t in outcome.TYPES if t != "unstated") + "; conferences and workshops only")
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--today", type=dt.date.fromisoformat, default=None, help="search as on this date (YYYY-MM-DD)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    today = args.today or dt.date.today()
    terms = [t.strip() for t in args.words.split(",") if t.strip()]
    kinds = [k.strip() for k in args.kind.split(",") if k.strip()]
    if unknown := [k for k in kinds if k not in KINDS]:
        ap.error(f"unknown kind: {', '.join(unknown)}; choose from {', '.join(KINDS)}")
    outcomes = [o.strip() for o in args.outcome.split(",") if o.strip()]
    if unknown := [o for o in outcomes if o not in outcome.TYPES or o == "unstated"]:
        ap.error(f"unknown outcome: {', '.join(unknown)}; choose from {', '.join(t for t in outcome.TYPES if t != 'unstated')}")
    if outcomes:  # a question about conferences; a special issue is a journal's own
        kinds = [k for k in kinds or KINDS if k in ("conference", "workshop")]
        if not kinds:
            ap.error("--outcome is about conferences and workshops; leave out --kind or name one of them")
    recorded = [c for c in search_entries(today, terms, args.within_days, args.venue) if not kinds or c["kind"] in kinds]
    calls, whole, by_filter = search_official(today, terms, args.within_days, kinds, args.venue, args.no_fee, args.ai_drafting, outcomes)
    own = {"matches": len(calls), "calls": calls[:args.limit], "whole_rows": whole[:args.limit], "left_out": by_filter}
    path = DATA / "calls.json"
    if not path.is_file():
        note = ("Calls listed by aggregator sites are not part of this copy. They are in the repository, "
                "data/calls-for-papers/: https://github.com/Zaious/journal-atlas")
        print(json.dumps({"official": own, "from_entries": recorded[:args.limit], "calls": None, "note": note}, ensure_ascii=False, indent=2)
              if args.json else official_as_text(calls, whole, by_filter, args.limit) + "\n\n" + note)
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    found, left_out = search(data["calls"], today, terms, args.within_days, kinds, args.venue, args.no_fee, args.ai_drafting, outcomes)
    if args.json:
        print(json.dumps({"official": own, "from_entries": recorded[:args.limit], "as_of": data["as_of"], "matches": len(found), "left_out": left_out,
                          "calls": found[:args.limit]}, ensure_ascii=False, indent=2))
    else:
        print(official_as_text(calls, whole, by_filter, args.limit) + "\n")
        print(as_text(found, left_out, data["as_of"], args.limit))
    return 0


if __name__ == "__main__":
    sys.exit(main())
