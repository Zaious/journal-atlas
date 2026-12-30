"""What the extraction model is asked for, and what is made of its answer.

One normaliser reads every field. A model answers "8,000", "false", "urgent" or
["none"] where a number, a boolean, a fixed word or an empty list was meant;
until 2026-12-22 some of those broke the search and others were quietly ignored
or read as their opposite. Here an answer is either understood or dropped, and
a dropped one is an unstated one: the reader is told that the constraint was not
applied. The log names the field that was dropped, never its content, because
the content is the visitor's text.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import fit_score
import money
import providers

# fit_score.score_methodology() matches a paper's method against the row names
# of a journal's method table. Built by build_method_vocabulary.py; re-run that
# script whenever references/journals/**/*.md changes.
METHOD_VOCABULARY_PATH = Path(__file__).resolve().parent / "method_vocabulary.json"
try:
    METHOD_VOCABULARY: list[str] = json.loads(METHOD_VOCABULARY_PATH.read_text(encoding="utf-8"))
except FileNotFoundError:
    METHOD_VOCABULARY = []
    print(f"warning: {METHOD_VOCABULARY_PATH} missing — run build_method_vocabulary.py; "
          "method names will be free text and often match no journal", file=sys.stderr)

PAPER_SCHEMA = {
    "type": "object",
    "properties": {
        "topics": {"type": "array", "items": {"type": "string"}, "description": "3-6 topic strings; prefer exact matches from the provided vocabulary, verbatim"},
        "subject_names": {"type": "array", "items": {"type": "string"}, "description": "1-3 subjects that the text itself names, each by its usual English name (\"philosophy of mind\", \"open science\"). Translate what the text says; do NOT use the list of topic names here, and add no subject that the text does not name."},
        "refused_subjects": {"type": "object", "properties": {}, "description": "Subjects that some journals refuse. Answer each one: true if the paper is about it, or studies its learners, patients or material, in whatever language the text says so; false if the text only mentions it or sets itself apart from it."},
        "methodology": {"type": ["string", "null"], "description": "The paper's main method, copied verbatim from the provided list of method names. Your own words only if nothing on the list fits; null if the text gives no method."},
        "methodology_as_written": {"type": ["string", "null"], "description": "The method in the author's own words, a short phrase from the text. null if the text gives none."},
        "word_count": {"type": ["integer", "null"], "description": "Length in words. A length in 字 of a manuscript written in English is in words. For a Chinese manuscript whose length is given in characters (字), use character_count instead."},
        "character_count": {"type": ["integer", "null"], "description": "Length in Chinese characters (字), ONLY when the text gives the length of a Chinese manuscript that way (\"2萬字\" is 20000). Never convert between words and characters. null otherwise."},
        "budget_amount": {"type": ["number", "null"], "description": "The most the author can pay in publication fees, as the number in the text; 0 when the text says there is no budget for fees (沒有出版費預算). Do NOT convert it to another currency. Use null when the text does not say — null means 'not stated' and leaves the constraint unapplied, whereas 0 means 'explicitly cannot pay anything' and eliminates every journal with a fee."},
        "budget_currency": {"type": ["string", "null"], "description": "Three-letter ISO code of the currency budget_amount is in, e.g. USD, EUR, GBP, TWD (\"NT$\"). A bare \"$\" or \"dollars\" without a country is USD. null if the text gives an amount but the currency is unclear, or gives no amount."},
        "oa_required": {"type": "boolean", "description": "true only if the author explicitly needs immediate open access"},
        "ai_usage": {"type": "string", "enum": ["none", "editing", "drafting", "unstated"], "description": "How AI was used in writing the paper: \"editing\" if AI only polished the authors' own wording (grammar, style, translation of their text), \"drafting\" if it wrote text, \"none\" ONLY if the author says that no AI was used, \"unstated\" otherwise. A paper ABOUT AI says nothing about this."},
        "sensitive_content": {"type": "array", "items": {"type": "string"}, "description": "any sensitive topics the paper covers, empty if none"},
        "irb": {"type": ["boolean", "null"], "description": "true if ethics approval was obtained, false ONLY if the text explicitly says there is none, null when the text is silent or the question does not arise (e.g. a purely theoretical paper). false eliminates every journal with a hard IRB requirement, so do not infer it from silence."},
        "preprint_intent": {"type": "boolean", "description": "true only if the text says that the paper is already posted as a preprint, or will be"},
        "timeline_priority": {"type": "string", "enum": ["fast", "normal", "flexible"], "description": "\"fast\" if the text says the author needs a quick decision, \"flexible\" if it says time does not matter, otherwise \"normal\""},
        "manuscript_languages": {"type": ["array", "null"], "items": {"type": "string"}, "description": "English names of the languages the author will submit the manuscript in, ONLY when the text says so (e.g. \"the paper is in Chinese\", \"I can write in English or French\"); list every one it names. null when the text does not state it. The language the description itself is written in is NOT a statement: do not infer it from that."},
        "multilingual_venues": {"type": ["string", "null"], "description": "What the author wants done with journals that accept English AND other languages, ONLY when the text says so: \"exclude\" if it rules them out, \"last\" if it wants them after the rest, \"include\" if it says they are fine. null when the text is silent."},
        "venue_type": {"type": ["string", "null"], "description": "Which venue types the author will submit to, but ONLY when the text says so: \"journals\" if it rules conferences out (e.g. \"journals only\"), \"conferences\" if it rules journals out, \"either\" if it says both are fine. null when the text is silent. null leaves the constraint unapplied and the interface asks once; do not infer a preference from the subject matter."},
        "call_topics": {"type": "array", "items": {"type": "string"}, "description": "Labels from the provided list of call labels that the paper's subject falls under, verbatim; empty if none fits"},
        "fields": {"type": "array", "items": {"type": "string"}, "description": "Which curated directories to search. Journals: psychology, hci, philosophy, education, ai-society (AI and technology studies, philosophy and sociology of technology), economics, management (organization studies and management), library-science (library and information science, digital libraries, scientometrics), communication (communication and media studies), sociology, anthropology, political-science, linguistics, game-studies (video-game and games research), environment (environmental science, water, climate and sustainability), cognitive-science, biology, medical, physics, multidisciplinary, qualitative-methods. Conferences (include these whenever conference proceedings are a plausible venue, which for HCI/ML/NLP work they usually are): conferences/hci, conferences/ml, conferences/nlp, conferences/data-mining. Prefer listing several over guessing one, and leave empty to search everything — a directory you omit is never seen by the user."},
    },
    # What rules venues out is asked for by name: left optional, the small model
    # skipped a budget and a length that the text gave.
    "required": ["word_count", "character_count", "budget_amount", "budget_currency", "irb", "venue_type",
                 "methodology_as_written", "topics", "subject_names", "refused_subjects", "methodology", "sensitive_content", "fields", "timeline_priority", "oa_required", "ai_usage", "preprint_intent"],
    "additionalProperties": False,
}


# ---------- One value at a time ----------
#
# Each reader returns the value, None for "nothing was said", or UNREADABLE for
# an answer that says something this module cannot use.

UNREADABLE = object()

_NOTHING = {"", "null", "none", "n/a", "na", "nil", "unknown", "not stated", "not specified",
            "unspecified", "not given", "not mentioned", "undefined", "-", "\u2014", "無", "沒有"}


def unquote(value):
    """The extracted value without quotation marks around its strings. The
    field descriptions quote their choices, and the model often copies the
    marks: it answered '"exclude"' where 'exclude' was meant, which every
    comparison then rejected as unreadable (2026-12-22)."""
    if isinstance(value, dict):
        return {k: unquote(v) for k, v in value.items()}
    if isinstance(value, list):
        return [unquote(v) for v in value]
    if isinstance(value, str):
        return value.strip().strip("\"'\u201c\u201d").strip()
    return value


def _nothing(value) -> bool:
    return value is None or (isinstance(value, str) and value.strip().lower() in _NOTHING) or value == []


def read_number(value):
    """8000, "8,000", "about 8,000 words", "8k", "2萬字". Two different figures
    ("6,000 to 8,000") are not one answer, so they are unreadable."""
    if _nothing(value):
        return None
    if isinstance(value, bool):
        return UNREADABLE
    if isinstance(value, (int, float)):
        return value if 0 <= value < 1e12 else UNREADABLE  # NaN fails both
    if not isinstance(value, str):
        return UNREADABLE
    found = re.findall(r"(-?)(\d[\d,]*(?:\.\d+)?)\s*(k\b|thousand\b|[萬万千])?", value, re.I)
    if len(found) != 1 or found[0][0]:
        return UNREADABLE
    number = float(found[0][1].replace(",", ""))
    unit = found[0][2].lower()
    return number * (10_000 if unit in ("萬", "万") else 1_000 if unit else 1)


def read_length(value):
    """A length in whole words or characters. Zero is not a length."""
    number = read_number(value)
    if number is None or number is UNREADABLE:
        return number
    return round(number) or UNREADABLE


def read_bool(value):
    if _nothing(value):
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        word = value.strip().lower().rstrip(".")
        if word in ("true", "yes", "y", "1"):
            return True
        if word in ("false", "no", "n", "0"):
            return False
    return UNREADABLE


def read_text(value):
    if isinstance(value, list) and len(value) == 1:
        value = value[0]
    if _nothing(value):
        return None
    return value.strip() if isinstance(value, str) else UNREADABLE


def read_list(value):
    """A list of strings, its placeholders ("none", null) left out."""
    if _nothing(value):
        return None
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or not all(v is None or isinstance(v, str) for v in value):
        return UNREADABLE
    return [v.strip() for v in value if not _nothing(v)] or None


def read_languages(value):
    if isinstance(value, str):
        value = re.split(r"\s*(?:,|/|;|&|\band\b|\bor\b)\s*", value)
    return read_list(value)


_TIMELINE = {
    "fast": "fast", "urgent": "fast", "quick": "fast", "quickly": "fast", "asap": "fast", "rapid": "fast",
    "soon": "fast", "high": "fast", "short": "fast", "as soon as possible": "fast", "tight": "fast",
    "normal": "normal", "standard": "normal", "medium": "normal", "average": "normal", "typical": "normal",
    "flexible": "flexible", "slow": "flexible", "low": "flexible", "relaxed": "flexible", "no rush": "flexible",
    "not urgent": "flexible", "no hurry": "flexible", "any": "flexible",
}


def read_timeline(value):
    text = read_text(value)
    if text is None or text is UNREADABLE:
        return text
    return _TIMELINE.get(text.lower().rstrip("."), UNREADABLE)


# The words a model uses for a venue type. An answer naming both kinds, or
# saying what it is not ("no conferences"), is read only when it is one of the
# whole phrases here; anything else is unreadable, not a licence to guess which
# way the author meant it.
_VENUE_PHRASES = {
    "either": "either", "both": "either", "any": "either", "all": "either", "no preference": "either",
    "both are fine": "either", "either is fine": "either",
    "journals and conferences": "either", "journals or conferences": "either",
    "journal or conference": "either", "journal and conference": "either", "conferences and journals": "either",
    "conferences or journals": "either", "journals, conferences": "either",
    "no conferences": "journals", "not conferences": "journals", "no journals": "conferences",
}
_JOURNALS = re.compile(r"(?:only )?(?:academic |scholarly |peer-reviewed )?journals?(?: articles?| papers?| publications?| venues?)?(?: only)?")
_CONFERENCES = re.compile(r"(?:only )?(?:academic )?(?:conferences?(?: proceedings?| papers?| publications?| venues?)?|proceedings?(?: papers?)?)(?: only)?")


def read_venue_type(value):
    text = read_text(value)
    if text is None or text is UNREADABLE:
        return text
    text = text.lower().rstrip(".")
    if _JOURNALS.fullmatch(text):
        return "journals"
    if _CONFERENCES.fullmatch(text):
        return "conferences"
    return _VENUE_PHRASES.get(text, UNREADABLE)


def normalise_venue_type(raw) -> str | None:
    value = read_venue_type(raw)
    return None if value is UNREADABLE else value


def read_multilingual(value):
    text = read_text(value)
    if text is None or text is UNREADABLE:
        return text
    return text.lower() if text.lower() in fit_score.MULTILINGUAL_CHOICES else UNREADABLE


def read_flags(value):
    """The names answered with yes. The answer is an object of true and false."""
    if _nothing(value):
        return None
    if not isinstance(value, dict):
        return UNREADABLE
    return [name for name, flag in value.items() if read_bool(flag) is True]


def read_ai_use(value):
    """One of fit_score.AI_USES. A plain "yes" counts as drafting, as in
    fit_score: the stricter reading is the one that warns."""
    if isinstance(value, str):
        word = value.strip().lower()
        if word in fit_score.AI_USES:
            return word
        if word == "unstated":
            return None
    used = read_bool(value)
    if used is None or used is UNREADABLE:
        return used
    return fit_score.AI_DRAFTING if used else fit_score.AI_NONE


_READERS = {
    "topics": read_list,
    "subject_names": read_list,
    "refused_subjects": read_flags,
    "methodology": read_text,
    "methodology_as_written": read_text,
    "word_count": read_length,
    "character_count": read_length,
    "budget_amount": read_number,
    "budget_currency": read_text,
    "oa_required": read_bool,
    "ai_usage": read_ai_use,
    "sensitive_content": read_list,
    "irb": read_bool,
    "preprint_intent": read_bool,
    "timeline_priority": read_timeline,
    "manuscript_languages": read_languages,
    "multilingual_venues": read_multilingual,
    "venue_type": read_venue_type,
    "call_topics": read_list,
    "fields": read_list,
}
assert set(_READERS) == set(PAPER_SCHEMA["properties"])


def normalise(raw: dict) -> dict:
    """Every field of the schema, read or None. Names the unreadable ones in
    the log, by field name only."""
    raw = unquote(raw)
    out, dropped = {}, []
    for name, reader in _READERS.items():
        value = reader(raw.get(name))
        if value is UNREADABLE:
            dropped.append(name)
            value = None
        out[name] = value
    if dropped:
        print(f"extraction: dropped unreadable field(s): {', '.join(dropped)}", file=sys.stderr)
    return out


# ---------- Subjects that some journals refuse ----------

# How a text may say them, for the model that reads it. A subject without a hint
# is asked for by its name alone.
REFUSED_HINTS = {
    "English as a foreign language": "EFL; 英語作為外語、以英語為外語、非英語國家的英語教學或英語學習者",
    "modern foreign language education": "外語教育、外語教學",
    "language teaching": "語言教學", "language learning": "語言學習",
    "applied linguistics": "應用語言學", "translation": "翻譯、譯本",
    "bilingual education": "schooling in two languages, not bilingualism at large; 雙語教育",
    "language policy": "語言政策", "language planning": "語言規劃",
    "stylistics": "文體學", "forensic linguistics": "司法語言學",
    "teaching of anthropology": "人類學教學", "corporate governance": "公司治理",
    "history of political thought": "政治思想史",
    "radiation oncology": "radiotherapy; 放射腫瘤、放射治療",
    "dentistry": "牙科", "dental radiology": "牙科影像", "dental surgery": "牙科手術、植牙",
    "healthcare financing": "醫療財務", "cost containment": "醫療費用控制",
    "health insurance": "as the subject, not as the source of the data; 健康保險制度、健保給付",
    "cost-of-illness studies": "疾病成本",
}


def subject_key(name: str) -> str:
    """The name as a property of a tool's schema, which takes no spaces."""
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:64]


def schema_with(refused: list[str]) -> dict:
    """PAPER_SCHEMA with one required yes or no for each refused subject. Asked
    for a list, the model left out what a Chinese text was plainly about; it
    cannot leave out a question."""
    asked = {subject_key(name): {"type": "boolean", "description": f"{name} ({REFUSED_HINTS[name]})" if name in REFUSED_HINTS else name}
             for name in refused}
    if not asked:
        properties = {k: v for k, v in PAPER_SCHEMA["properties"].items() if k != "refused_subjects"}
        return {**PAPER_SCHEMA, "properties": properties, "required": [k for k in PAPER_SCHEMA["required"] if k != "refused_subjects"]}
    field_ = {**PAPER_SCHEMA["properties"]["refused_subjects"], "properties": asked, "required": list(asked), "additionalProperties": False}
    return {**PAPER_SCHEMA, "properties": {**PAPER_SCHEMA["properties"], "refused_subjects": field_}}


# ---------- Method names ----------

def match_method(text: str | None) -> str | None:
    """The method as the journals' tables name it, or the text unchanged when
    none of their names is in it. Works on the model's own phrase when it did
    not choose from the list: "qualitative semi-structured interviews" holds
    the name "interviews"."""
    if not text:
        return None
    wanted = re.sub(r"\s+", " ", text.strip().lower())
    if wanted in METHOD_VOCABULARY:
        return wanted
    # The list is ordered by how many journals a name reaches.
    inside = next((name for name in METHOD_VOCABULARY
                   if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", wanted)), None)
    if inside or any(wanted in name for name in METHOD_VOCABULARY):
        return inside or wanted
    return text


# ---------- A length the model left out ----------
#
# The small model sometimes returns no length for "about 9,500 words", and then
# no venue is ruled out on it. The text settles it only when it states one
# figure and says it of the manuscript: the figure is all that its clause says
# ("About 9,500 words, no budget"), or it stands beside a word for the
# manuscript ("a 9,500-word paper"). In doubt there is no length, and the page
# says so.

_ZI = r"(?:個)?(?:英文)?字(?![元彙型體母典義面數串頻形幕詞])"
_LENGTH = re.compile(
    r"(?<![A-Za-z\d.,])(?P<number>\d[\d,]*(?:\.\d+)?)\s*(?P<unit>k\b|thousand\b|[萬万千])?\s*[-\u2010\u2011]?\s*(?:多|餘)?"
    rf"(?P<of>k?[- ]?words?\b(?!\s+per\b)|{_ZI})", re.I)
# "8,000 to 9,500 words" is two figures, and only the second has the unit.
_RANGE = re.compile(r"\d\s*(?:k|thousand|words?|[萬万千字])?\s*(?:[-\u2010-\u2015~～至到或]|to|and|or)\s*(?:about\s+|約\s*)?$", re.I)
_CLAUSE_END = re.compile(r"[，。；;！？!?\n]|[,.](?!\d)")
_SENTENCE_END = re.compile(r"[。；;！？!?\n]|\.(?!\d)")
_ELSEWHERE = re.compile(
    r"\b(?:abstract|summary|limits?|maximum|max|at most|up to|no more than|allows?|accepts?|cut|reduced|shortened|"
    r"trimmed|originally|corpus|corpora|data ?sets?|transcripts?)\b"
    r"|摘要|上限|限制|字限|以內|以下|不超過|最多|至多|刪|縮|減到|減至|原本|原稿|原來|語料|逐字稿|資料集", re.I)
_OTHERS = re.compile(
    r"\b(?:read|wrote|write|rated|given|each|every|per|their|his|her|students?|participants?|pupils?|readers?|children)\b"
    r"|讀|每|平均|學生|受試|參與者|孩子|兒童", re.I)
_NOUN = r"(?:paper|manuscript|article|essay|draft)"
# Nothing else may come first in the clause: "a close reading of a 3,000-word
# essay" gives the length of what the paper is about.
_LEAD = (r"\s*(?:(?:this|it) is |i have |we have |i wrote |we wrote |i(?:'ve| have) written |we(?:'ve| have) written )?"
         r"(?:(?:my|our|the|this|a|an|full|complete|finished|current)\s+)*")
_ABOUT = r"(?:(?:about|around|approximately|roughly|some|~|ca\.?)\s*)?"
_LEAD_ZH = r"\s*(?:我們?(?:的|有|寫了)?|這是|這篇|整篇|一篇)*"
_ABOUT_ZH = r"(?:總共|共計|目前|大約|大概|約|共|有|為|是|[:：（(\s])*"
_BEFORE = re.compile(rf"{_LEAD}{_NOUN}\s*(?:is|of|has|runs? to|comes? to|\(|:|at|with)?\s*(?:now\s+|currently\s+)?{_ABOUT}"
                     rf"|{_LEAD_ZH}(?:論文|文章|全文|稿子|稿件|手稿|初稿|本文|篇幅|字數){_ABOUT_ZH}", re.I)
_FIRST = re.compile(rf"{_LEAD}{_ABOUT}|{_LEAD_ZH}{_ABOUT_ZH}", re.I)
_AFTER = re.compile(rf"\s*(?:(?!(?:from|of|in|to|for|on|about|with|and|or|by|per|the|a|an)\b)[\w-]+\s+){{0,2}}{_NOUN}\b"
                    r"|\s*的?(?:英文|中文)?(?:論文|文章|稿)", re.I)
# What may stand beside the figure in a clause that says nothing else.
_ALONE = re.compile(
    r"(?:\s|[~≈:：()（）\-]|\b(?:it|this|the|my|our|a|an|is|are|has|now|currently|about|around|approximately|approx|"
    r"roughly|some|circa|ca|nearly|almost|just|total|in|length|long|word|count|full|complete|finished|text|draft|"
    r"paper|manuscript|article|essay|and|with|including|excluding|references|notes|footnotes|written|English|Chinese)\b"
    r"|全文|全篇|本文|論文|文章|稿子|稿件|手稿|初稿|這篇|這是|我的|一篇|篇幅|字數|長度|總共|共計|共|目前|現在|大約|大概|"
    r"約略|約|將近|近|為|是|有|已|寫了|寫成|撰寫|寫|完成|長|左右|上下|的|不含|含|註腳|註釋|參考文獻|參考書目|以|用|英文|中文|投稿|稿)*", re.I)
# No manuscript is this short; a list of test words may be.
_SHORTEST = 500
# A text that gives lengths this often is about lengths.
_MOST_MENTIONS = 5


def _around(text: str, start: int, end: int, boundary: re.Pattern) -> tuple[str, str]:
    """What stands before and after text[start:end] up to the nearest boundary."""
    before = text[:start]
    marks = [m.end() for m in boundary.finditer(before)]
    after = boundary.search(text, end)
    return before[marks[-1] if marks else 0:], text[end:after.start() if after else len(text)]


def stated_length(text: str) -> tuple[str, int] | None:
    """("word_count" or "character_count", figure) when the text gives exactly
    one length and gives it for the manuscript, else None."""
    found = []
    for m in _LENGTH.finditer(text):
        number = read_length(m["number"] + (m["unit"] or ("k" if m["of"][0] in "kK" else "")))
        found.append((m, number))
        if len(found) > _MOST_MENTIONS:
            return None
    if len({number for _, number in found}) != 1 or not isinstance(found[0][1], int) or found[0][1] < _SHORTEST:
        return None
    of_manuscript = False
    for m, _ in found:
        before, after = _around(text, *m.span(), _CLAUSE_END)
        if _RANGE.search(text[max(0, m.start() - 40):m.start()]) or _ELSEWHERE.search(" ".join(_around(text, *m.span(), _SENTENCE_END))):
            return None
        alone = _ALONE.fullmatch(before) and _ALONE.fullmatch(after)
        beside = ((_BEFORE.fullmatch(before) or (_FIRST.fullmatch(before) and _AFTER.match(after)))
                  and not _OTHERS.search(before + " " + after))
        of_manuscript = of_manuscript or bool(alone or beside)
    if not of_manuscript:
        return None
    in_words = any("word" in m["of"].lower() for m, _ in found)
    return "word_count" if in_words else "character_count", found[0][1]


# ---------- The whole answer ----------

@dataclass
class Reading:
    """What was understood from the text: the Paper the scorer takes, and what
    it has no field for. venue_type decides which venues may be recommended at
    all, so it eliminates like a hard constraint, but fit_score.Paper is the
    skill's schema and the demo does not get to widen it."""
    paper: fit_score.Paper
    venue_type: str | None = None
    budget: dict | None = None              # money.read_budget()
    method_as_written: str | None = None
    stated: set[str] = field(default_factory=set)  # fields the text gave a value for
    call_topics: list[str] = field(default_factory=list)  # calls.LABELS, lower case
    subject_names: list[str] = field(default_factory=list)  # as the text names them, in English
    refused_subjects: list[str] = field(default_factory=list)  # subject_key() of each answered with yes

    def applied(self) -> list[dict]:
        """Every attribute read from the text that affects the result. `fields`
        is not among them: it is shown, but the whole corpus is searched."""
        p, out = self.paper, []

        def add(key, value):
            out.append({"key": key, "value": value})

        if self.venue_type:
            add("venue_type", self.venue_type)
        if p.word_count is not None:
            add("word_count", p.word_count)
        if p.character_count is not None:
            add("character_count", p.character_count)
        if self.budget:
            add("budget", self.budget)
        if p.oa_required:
            add("oa_required", True)
        if "ai_usage" in self.stated:
            add("ai_usage", p.ai_use)
        if p.irb is not None:
            add("irb", p.irb)
        if p.preprint_intent:
            add("preprint", True)
        if "timeline_priority" in self.stated and p.timeline_priority != "normal":
            add("timeline", p.timeline_priority)
        if "manuscript_languages" in self.stated:
            add("languages", p.manuscript_languages)
        if "multilingual_venues" in self.stated:
            add("multilingual_venues", p.multilingual_venues)
        return out


_IN_ENGLISH = re.compile(r"英文(?:來|所)?(?:撰寫|寫|稿|投稿|發表)|(?:written|write|manuscript|paper is) in English", re.IGNORECASE)


def read_answer(raw, text: str = "") -> Reading:
    """The model's answer to PAPER_SCHEMA as a Reading. The text itself settles
    the unit of a length, when the model names no language, and the length, when
    the model gives none."""
    if not isinstance(raw, dict):
        raise providers.ModelError("empty", "extraction did not return an object")
    data = normalise(raw)
    if data["budget_amount"] is None and "apc_budget" in raw:
        # The field's name before budgets had a currency; it was US dollars.
        old = read_number(unquote(raw["apc_budget"]))
        if old is not None and old is not UNREADABLE:
            data["budget_amount"], data["budget_currency"] = old, "USD"
    if all(_nothing(unquote(raw.get(k))) for k in ("word_count", "character_count")) and (length := stated_length(text)):
        data[length[0]] = length[1]
        print("extraction: no length from the model, read from the text", file=sys.stderr)
    languages = data["manuscript_languages"] or (["English"] if _IN_ENGLISH.search(text) else None)
    if (languages and data["character_count"] and data["word_count"] is None
            and not any("chinese" in name.lower() for name in languages)):
        # "7,000 字, written in English": 字 counts the words of an English text.
        data["word_count"], data["character_count"] = data["character_count"], None
    budget = money.read_budget(data["budget_amount"], data["budget_currency"])
    method = match_method(data["methodology"] or data["methodology_as_written"])
    paper = fit_score.Paper.from_dict({
        "topics": data["topics"] or [],
        "subjects": data["subject_names"] or [],
        "methodology": method,
        "word_count": data["word_count"],
        "character_count": data["character_count"],
        "apc_budget": budget["usd"] if budget else None,
        "oa_required": bool(data["oa_required"]),
        "ai_usage": data["ai_usage"] or fit_score.AI_NONE,
        "sensitive_content": data["sensitive_content"] or [],
        "irb": data["irb"],
        "preprint_intent": bool(data["preprint_intent"]),
        "timeline_priority": data["timeline_priority"] or "normal",
        "fields": data["fields"] or [],
        "manuscript_languages": data["manuscript_languages"],
        "multilingual_venues": data["multilingual_venues"],
    })
    return Reading(paper, data["venue_type"], budget,
                   data["methodology_as_written"] or data["methodology"],
                   {k for k, v in data.items() if v is not None},
                   [t.lower() for t in data["call_topics"] or []],
                   data["subject_names"] or [],
                   data["refused_subjects"] or [])
