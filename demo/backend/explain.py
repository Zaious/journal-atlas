"""What the page and the recommendation say about a venue besides its score:
why others were left out, what to watch for, and the entry's own policy cells.

fit_score.py decides; this module only words it. Two rules hold throughout. A
gap is named, never filled: a fee that could not be read is a warning, not a
pass. And the recommendation model gets the entry's own words, not a reading of
them: it once told visitors that "none of the entries states a figure" because
the figures had been left out of what it was shown (audit of 2026-12-22, BO-3).
"""

from __future__ import annotations

import re

import fit_score
import money
import trim
from corpus import Corpus, Entry, path_key

# ---------- Venues that were ruled out ----------

LEFT_OUT_REASONS = ("ceased", "closed", "fee", "length", "ai", "ethics", "venue_type", "language",
                    "preprint", "other")

# How each elimination reason of fit_score.check_hard_constraints() (and the
# venue-type one of main._score_all) begins. Language comes from the result
# itself, because its sentences start with the venue's languages.
_REASON_STARTS = (
    ("no longer published", "ceased"),
    ("not open to submissions", "closed"),
    ("venue type", "venue_type"),
    ("word_limit", "length"),
    ("length limit", "length"),
    ("apc", "fee"),
    ("ai policy", "ai"),
    ("irb", "ethics"),
    ("preprint", "preprint"),
)


def left_out_reason(js: fit_score.JournalScore) -> str:
    text = (js.elimination_reason or "").lower()
    for start, code in _REASON_STARTS:
        if text.startswith(start):
            return code
    return "language" if js.language_exclusion else "other"


def count_left_out(results: list[fit_score.JournalScore]) -> list[dict]:
    counts: dict[str, int] = {}
    for js in results:
        if js.eliminated:
            code = left_out_reason(js)
            counts[code] = counts.get(code, 0) + 1
    return [{"reason": r, "count": counts[r]} for r in LEFT_OUT_REASONS if r in counts]


# ---------- Warnings on a venue that stayed in ----------

def is_theoretical(methodology: str | None) -> bool:
    """A paper with no participants, as far as its method says."""
    m = (methodology or "").lower()
    return (any(k in m for k in fit_score.NON_EMPIRICAL_METHODS)
            and not any(k in m for k in fit_score.QUALITATIVE_METHODS + fit_score.QUANTITATIVE_METHODS))


def status_note(entry: Entry) -> tuple[str, str] | None:
    """("dormant" or "paused", its sentence) for a venue with such a banner."""
    status = entry.data.get("publication_status")
    if not status or status == fit_score.CEASED:
        return None
    return status, entry.data.get("publication_status_note") or fit_score.DORMANT_NOTE


def _short(text: str, limit: int = 260) -> str:
    """The start of an entry's cell for a card, without its source brackets."""
    text = re.sub(r"\s*\([^()]*(?:https?://|\bread (?:on |in |20))[^()]*\)", "", text)
    text = re.sub(r"\s*https?://\S+", "", text).replace(" [cut]", "\u2026").strip()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "\u2026"


def _in_other_currency(journal: dict) -> str | None:
    """"CHF 1,795, about US$2,072 at the rate of 2026-12-21" for a fee that
    fit_score read in another currency (`apc_other`), else None."""
    fee = journal.get("apc_other")
    match = re.fullmatch(r"([A-Z]{3}) ([\d,]+)", fee or "")
    usd = money.to_usd(int(match.group(2).replace(",", "")), match.group(1)) if match else None
    return f"{fee}, about US${usd:,} at the rate of {money.RATE_DATE}" if usd is not None else fee


def fee_warning(paper: fit_score.Paper, entry: Entry) -> dict | None:
    """What is not known about the cost for this author, or None."""
    journal = entry.data
    note = fit_score.check_cost(paper, journal)[1]
    if not note:
        return None
    if journal.get("fee_cover") and note.startswith("fee USD"):
        fee = fit_score.effective_apc(journal, paper.oa_required)
        return {"code": "fee_agreement", "text": f"The open access fee is US${fee:,} unless {journal['fee_cover']}; "
                                                 f"your budget comes to US${paper.apc_budget:,}."
                + (" The entry records that authors who cannot pay do not have to." if journal.get("fee_cover_open") else "")}
    other = _in_other_currency(journal)
    if other and (paper.oa_required or journal.get("oa_model") == "full_oa"):
        budget = f"; your budget comes to US${paper.apc_budget:,}" if paper.apc_budget is not None else ""
        return {"code": "fee_other_currency", "text": f"The open access fee is {other}{budget}. Check the current price."}
    text = note[0].upper() + note[1:] + "."
    if entry.apc:
        text += f" The entry's fee row says: \u201c{_short(entry.apc)}\u201d"
    return {"code": "fee_unread", "text": text}


def reader_warnings(paper: fit_score.Paper, entry: Entry, js: fit_score.JournalScore) -> list[dict]:
    """[{"code", "text"}] for the visitor. The scorer's internal notes stay out."""
    out = []
    handled = {fit_score.LANGUAGE_UNVERIFIED_NOTE}  # the card has its own language label

    status = status_note(entry)
    if status:
        out.append({"code": status[0], "text": status[1]})
        handled |= {status[1], fit_score.DORMANT_NOTE}

    if js.not_taken:
        out.append({"code": "not_taken", "text": f"This venue says that it does not take papers on {js.not_taken}, so it "
                    "is listed after the others on your subject. If that is only a small part of your paper, read its scope first."})
        handled.add(fit_score.NOT_TAKEN_NOTE.format(js.not_taken))

    fee = fee_warning(paper, entry)
    if fee:
        out.append(fee)
    handled.add(fit_score.check_cost(paper, entry.data)[1])

    # The card gives the other charges as its fee, and says of a venue that needs
    # a waiver that it is listed later. What is left is the comparison with the budget.
    charged = fit_score.check_charges(paper, entry.data)[1]
    handled |= set(charged)
    if any("the highest rate is above your budget" in note for note in charged):
        out.append({"code": "fee_highest", "text": "The highest rate is above your budget; check which rate applies to you."})
    if any("not compared with your budget" in note for note in charged):
        out.append({"code": "fee_not_compared", "text": "What it charges could not be compared with your budget."})

    length = fit_score.check_length(paper, entry.data)[1]
    if length:
        out.append({"code": "length", "text": length})
        handled.add(length)

    # "strict": approval, an exemption or a statement of either is asked for.
    if (paper.irb is not True and entry.data.get("irb_strictness") in ("hard", "strict")
            and not is_theoretical(paper.methodology)):
        out.append({"code": "ethics", "text": "This venue asks for ethics approval for research with human participants. "
                    + ("You said there is none, so check whether an exemption applies." if paper.irb is False
                       else "You did not say whether you have it.")})

    if paper.ai_use != fit_score.AI_NONE:
        said = ("You said that AI polished your wording." if paper.ai_use == fit_score.AI_EDITING
                else "You said that AI wrote some of the text.")
        # The scorer's own notes: "AI policy limits text written with AI; read it before you submit"
        said += "".join(f" This venue's {note}." for note in js.warnings if note.startswith("AI policy"))
        out.append({"code": "ai_disclosure", "text": said + (
            f" The policy as recorded: \u201c{_short(entry.ai_summary)}\u201d" if entry.ai_summary else
            " No AI policy is recorded for this venue, so ask before you submit.")})

    if paper.preprint_intent and entry.preprint_stance:
        lead = ("The entry records that this venue does not accept papers already posted as a preprint."
                if entry.preprint_stance == "refused" else
                "The entry records conditions on papers already posted as a preprint.")
        out.append({"code": "preprint", "text": f"{lead} \u201c{_short(entry.preprint or '')}\u201d"})

    # Ethics and AI notes of the scorer are worded for this reader above.
    said = ("evidence_coverage=", "asks for ethics approval", "AI policy")
    for note in js.warnings:
        if note not in handled and not note.startswith(said):
            out.append({"code": "other", "text": note})
    return out


# ---------- The list as a whole ----------

# fit_score.ranking_warnings() writes for an agent that reads all of it. The page
# has room for what a reader can act on. Its sentence on languages is not here:
# unconfirmed_language() counts the venues that are shown.
_RANKING = (
    ("no_topic", re.compile(r"WARNING: no topic was given")),
    ("not_covered", re.compile(r"WARNING: the entries searched do not cover the subject well\.")),
    ("limits", re.compile(r"(?:WARNING: the entries cover the subject, but|Note:) the paper's limits ruled out "
                          r"(?P<count>\d+) of the (?P<of>\d+) ")),
    ("narrow", re.compile(r"Note: the first place matches (?P<count>\d+) of the (?P<of>\d+) topics\. "
                          r"[^:]*: (?P<venues>.*)\.$")),
    ("few_on_topic", re.compile(r"Note: few venues here publish much on ")),
    ("language", re.compile(r"WARNING: nobody has checked whether ")),
)
_TOPIC_NAMED = re.compile(r'"([^"]+)" \(\d+\)')


def _quoted(names: list[str]) -> str:
    return ", ".join(f"\u201c{name}\u201d" for name in names)


def _ranking_text(note: dict) -> str:
    topics = _quoted(note.get("topics", []))
    return {
        "not_taken": f"Moved down, because they say that they do not take the subject: {'; '.join(note.get('venues', []))}.",
        "no_topic": "Your description names no subject that could be used, so the order says nothing about fit. Add the subject and search again.",
        "unmatched": f"No venue here lists {topics}, so it did not count. Try another word for it.",
        "not_covered": f"Few venues here publish much on {topics}. Take these as leads, and look beyond this list as well.",
        "limits": f"Your limits ruled out {note.get('count')} of the {note.get('of')} venues that publish much on this subject. Changing a limit brings them back.",
        "narrow": f"The first venue matches {note.get('count')} of your {note.get('of')} topics. These match more: {'; '.join(note.get('venues', []))}.",
        "few_on_topic": f"Few venues here publish much on {topics}, so the order rests on your other topics.",
        "general": f"{topics} is too broad to tell venues apart. Name the subject more closely.",
        "language": f"Nobody has confirmed that {note.get('count')} of these venues take manuscripts in {' or '.join(note.get('languages', []))}. Check their own pages first.",
    }[note["code"]]


def ranking_note(line: str) -> dict | None:
    """One line of fit_score.ranking_warnings() as {"code", ...}, without its text."""
    for code, pattern in _RANKING:
        if m := pattern.match(line):
            note: dict = {"code": code}
            for key, value in m.groupdict().items():
                note[key] = value.split("; ") if key == "venues" else int(value)
            if code in ("not_covered", "few_on_topic"):
                note["topics"] = _TOPIC_NAMED.findall(line)
            return note
    return None


def ranking_notes(paper: fit_score.Paper, results: list[fit_score.JournalScore], shown: list[fit_score.JournalScore],
                  report: dict[str, dict], data: dict, direction: bool = False) -> list[dict]:
    """[{"code", "text", and what the text names}] above the list: what to know
    before trusting its order. `results` holds the venues ruled out too, `report`
    is expand_topics()'s, `data` each venue's parsed entry by path."""
    matched = not report or any(found["matches"] for found in report.values())
    notes = [ranking_note(line) for line in fit_score.ranking_warnings(
        paper, results, {js.path: fit_score.topic_strengths(paper, data[js.path]) for js in results}, matched)]
    # With journals and conferences apart there is no one first place.
    notes = [n for n in notes if n and n["code"] != "language" and not (direction and n["code"] == "narrow")]
    if matched:  # the page says it by itself when nothing matches
        unknown = [topic for topic, found in report.items() if not found["matches"] and not found.get("ignored")]
        if unknown:
            notes.insert(0, {"code": "unmatched", "topics": unknown})
        broad = [topic for topic, found in report.items() if found["venues"] > fit_score.TOO_GENERAL * len(results)]
        if broad and len(results) >= 100:
            notes.append({"code": "general", "topics": broad})
    refusing = fit_score.moved_down(paper, [js for js in results if not js.eliminated], len(shown))
    if refusing:
        notes.append({"code": "not_taken", "venues": [f"{js.name} ({js.not_taken})" for js in refusing]})
    unconfirmed = sum(fit_score.language_unconfirmed(paper, js) for js in shown)
    if unconfirmed:
        notes.append({"code": "language", "count": unconfirmed, "languages": list(paper.manuscript_languages)})
    return [{**note, "text": _ranking_text(note)} for note in notes]


# ---------- What the recommendation model is shown ----------

BLANK = "blank in the entry"
AI_TEXT_RULES = {"banned": "Text written with AI: NOT ACCEPTED, disclosed or not",
                 "editing_only": "AI: accepted for language editing only, NOT for drafting text",
                 "limited": "Text written with AI: accepted only on the conditions in the policy above"}


def policy_digest(entry: Entry) -> str:
    """The entry's own policy cells, one per line. A cell the entry leaves empty
    says so, so that "the entry does not say" is only ever written about one."""
    d = entry.data
    lines = [f"Last verified: {entry.last_verified or BLANK}"]
    if d.get("submission_languages"):
        lines.append("Submission languages: " + fit_score.describe_languages(d["submission_languages"]))
    model = d.get("oa_model")
    lines.append("Open access model: " + (model.replace("full_oa", "full open access")
                                          if model and model != "unknown" else "not clear from the entry")
                 + (" (there is a $0 subscription route)" if d.get("apc_usd_subscription") == 0 else ""))
    if entry.apc:
        lines.append(f"Open access fee, as the entry words it: {entry.apc}")
    elif entry.apc_blank:
        lines.append(f"Open access fee: {BLANK}")
    if d.get("apc_other"):
        lines.append(f"Open access fee in another currency: {_in_other_currency(d)}")
    if d.get("fee_cover"):
        lines.append(f"The author does not pay that fee when: {d['fee_cover']}")
    if d.get("character_limit"):
        lines.append(f"Length limit: {fit_score.describe_length_limit(d)} "
                     "(characters are not words; do not convert or compare them)")
    elif d.get("word_limit"):
        lines.append(f"Word limit: {d['word_limit']}")
    if d.get("review_time_months") is not None:
        lines.append(f"Review time: ~{d['review_time_months']} months")
    if entry.ai_summary:
        lines.append(f"AI policy, as the entry words it: {entry.ai_summary}")
    elif entry.ai_blank:
        lines.append(f"AI policy: {BLANK}")
    if d.get("ai_editing_banned"):
        lines.append("AI use of any kind, language editing included: NOT ACCEPTED")
    elif d.get("ai_text_rule") in AI_TEXT_RULES:
        lines.append(AI_TEXT_RULES[d["ai_text_rule"]])
    if d.get("has_ai_permission_gate"):
        lines.append("AI use needs the journal's explicit permission")
    if entry.preprint:
        lines.append(f"Preprints: {entry.preprint}")
    if d.get("irb_strictness"):
        lines.append(f"Ethics approval requirement: {d['irb_strictness']}")
    return "\n".join(lines)


def excerpts(entries: list[Entry], focus: str, room: int, order: list[int] | None = None) -> list[str]:
    """What the model is shown of each entry: the policy cells whole, then
    Subject Density, Soft Metadata and Strategic Notes as far as they fit in
    `room` characters together (trim.py). `focus` is the text whose subjects
    decide which table rows keep their evidence."""
    digests = [policy_digest(e) for e in entries]
    texts = trim.fit([e.content for e in entries], trim.words(focus),
                     room - sum(len(d) + 2 for d in digests), order)
    return [d + "\n\n" + t if t else d for d, t in zip(digests, texts)]


def excerpt(entry: Entry) -> str:
    return excerpts([entry], "", trim.PROMPT_CHARS)[0]


def fallback_venues(corpus: Corpus, candidates: list[fit_score.JournalScore],
                    passing: list[fit_score.JournalScore], per_candidate: int = 2,
                    limit: int = 5) -> list[tuple[Entry, fit_score.JournalScore, str, str]]:
    """(entry, result, the candidate whose chain names it, why) for venues that
    are not candidates but passed the same screening."""
    survivors = {path_key(js.path): js for js in passing}
    taken = {path_key(c.path) for c in candidates}
    out = []
    for c in candidates:
        source = corpus.by_path.get(path_key(c.path))
        added = 0
        for fallback, target in corpus.fallback_entries(source) if source else []:
            key = path_key(target.path)
            if (key in taken or key not in survivors or survivors[key].not_taken
                    or added == per_candidate or len(out) == limit):
                continue
            taken.add(key)
            added += 1
            out.append((target, survivors[key], c.name, fallback.why))
    return out


# The model used to turn "I was not given this" into "the entry lacks it".
SHOWN_RULE = (
    "You see excerpts, not whole entries: \"(shortened)\" marks a part that was cut, and most source links "
    "are left out. Counts and most 0-5 scores say how often a method or topic is named in what the journal "
    "published, which is not a statement of what it accepts. "
    "When a fact is not in what you were given, say that it was "
    "not shown to you; never say that the entry, or the knowledge base, does not have it or does not "
    f"state it. Only a line marked \"{BLANK}\" may be described as not recorded in the entry. "
)
