#!/usr/bin/env python3
"""
Journal Atlas web demo backend — FastAPI, SSE streaming, no database.

Three-stage pipeline per request. Nothing of a request is kept; the only files
written are anonymous counts (usage.py, ratelimit.py), the time of the last model
success and failure (model_status.py), and contributions people send on purpose
(contribute.py).
  1. EXTRACT (small model, structured output) — freeform paper description ->
     the same `Paper` dataclass fit_score.py already scores against
     (paper_input.py reads every field of the answer).
  2. SCREEN (fit_score.py, no LLM) — deterministic pre-ranking across the
     curated corpus (parsed once at startup, corpus.py), reused as-is, not
     reimplemented. Each candidate's
     tier and top cited topic counts ride along in this stage's SSE event
     for the frontend's evidence cards.
  3. SYNTHESIZE (larger model, streamed) — inlines CONSUMPTION_CONTRACT.md's
     tier/evidence rules, then reads a trimmed Soft Metadata / Strategic
     Notes excerpt of the top candidates and writes the kind of reasoned
     recommendation SKILL.md's own workflow produces (not just a score
     table): a pick with reasoning, runners-up, eliminations, honest
     tier/uncertainty flags, a rejection fallback suggestion.

Every stage emits an SSE event so the frontend can show real progress
instead of a blank spinner. Every stream ends with a `done` event that says how
it ended; one without it was cut off on the way.

Abuse and cost controls live in ratelimit.py and are wired into both
LLM-calling endpoints: input size caps bound a single request, per-client
rate limits are friction, and a global daily cap is what actually bounds the
bill. See demo/README.md for what each one does and does not protect against.
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import os
import sys
import traceback
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Annotated, AsyncIterator, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from pydantic import BaseModel, Field, StringConstraints
from starlette.routing import Route

# Point at the .env beside this file rather than letting load_dotenv() search
# upward from the working directory. uvicorn is often started from the repo
# root with --app-dir, and the bare call then silently finds nothing: the
# server comes up reporting "API key not set" while the same code works when
# run from this directory.
load_dotenv(Path(__file__).resolve().parent / ".env")

# Reuse fit_score.py directly — no reimplementation of the scoring logic.
SKILL_SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "journal-atlas" / "scripts"
sys.path.insert(0, str(SKILL_SCRIPTS))
import author_fees  # noqa: E402
import fit_score  # noqa: E402

# Local modules, imported after sys.path is set.
import bodylimit  # noqa: E402
import calls  # noqa: E402
import contribute  # noqa: E402
import corpus  # noqa: E402
import explain  # noqa: E402
import mcp_server  # noqa: E402
import model_status  # noqa: E402
import paper_input  # noqa: E402
import providers  # noqa: E402
import ratelimit  # noqa: E402
import spend  # noqa: E402
import trim  # noqa: E402
import money  # noqa: E402
import usage  # noqa: E402
from corpus import identity_fields  # noqa: E402,F401 - part of this module's interface
from paper_input import (  # noqa: E402,F401
    METHOD_VOCABULARY, PAPER_SCHEMA, Reading, normalise_venue_type, unquote)

JOURNALS_ROOT = DEPLOYED_ROOT = SKILL_SCRIPTS.parent / "references" / "journals"
TOP_N_SCREEN = 10  # matches SKILL.md's own ">50 entries: read only top 10-15"

# fit_score.score_topic_density() matches Paper.topics against each journal's Top
# Topics table via bidirectional substring containment, not fuzzy overlap — so
# extraction has to phrase topics near-verbatim to real OpenAlex topic names to
# score anything but a neutral 50.0. Built by build_topic_vocabulary.py; re-run
# that script whenever references/journals/**/*.md changes.
TOPIC_VOCABULARY_PATH = Path(__file__).resolve().parent / "topic_vocabulary.json"
try:
    TOPIC_VOCABULARY: list[str] = json.loads(TOPIC_VOCABULARY_PATH.read_text(encoding="utf-8"))
except FileNotFoundError:
    TOPIC_VOCABULARY = []
    print(f"warning: {TOPIC_VOCABULARY_PATH} missing — run build_topic_vocabulary.py; "
          "topic extraction will fall back to unconstrained free text", file=sys.stderr)

# The canonical tier/evidence rules SKILL.md's checklist points to. A real skill
# session can just read that file; this synthesis call has no file-read tool, so
# the rules have to be inlined into its prompt directly rather than referenced.
CONSUMPTION_CONTRACT_PATH = SKILL_SCRIPTS.parent / "CONSUMPTION_CONTRACT.md"
try:
    CONSUMPTION_CONTRACT = CONSUMPTION_CONTRACT_PATH.read_text(encoding="utf-8")
except FileNotFoundError:
    CONSUMPTION_CONTRACT = ""
    print(f"warning: {CONSUMPTION_CONTRACT_PATH} missing — synthesis will run "
          "without the tier/evidence consumption rules", file=sys.stderr)

# Which corpus this process is serving, written by build_version.py before a
# deploy. The corpus grows and the paper's numbers do not, so a reader who
# finds different figures here needs to be able to tell "later version" from
# "that paper was wrong". Absent in a dev checkout, and absent is reported as
# absent rather than guessed.
VERSION_PATH = Path(__file__).resolve().parent / "version.json"
try:
    VERSION = json.loads(VERSION_PATH.read_text(encoding="utf-8"))
except (OSError, ValueError):
    VERSION = {}
    print(f"warning: {VERSION_PATH} missing or unreadable — run build_version.py; "
          "the demo will not be able to say which corpus it is serving", file=sys.stderr)

REQUEST_TIMEOUT_SECONDS = 60.0
MAX_RETRIES = 2

# Which LLM backend runs the extract and synthesize stages. See providers.py;
# selected by LLM_PROVIDER, defaults to gemini. Built once at import so a
# missing key or SDK surfaces in /api/health rather than on first request.
PROVIDER, PROVIDER_ERROR = providers.build_provider(REQUEST_TIMEOUT_SECONDS, MAX_RETRIES)
# Reads the sentences people type to find a call for papers. With a key of its
# own it can run out, or be stopped, without the recommender and the other way
# round; without one it is the provider above.
CALLS_PROVIDER = providers.build_calls_provider(REQUEST_TIMEOUT_SECONDS, MAX_RETRIES)


def warm_up() -> None:
    """What the first search would otherwise read from the files while somebody waits."""
    the_corpus()
    calls.menu(calls.today())
    if MCP.tools:
        MCP.tools.warm_up()


@contextlib.asynccontextmanager
async def lifespan(_app: FastAPI):
    """Parse the corpus and the calls off the event loop, so /healthz answers
    meanwhile and the first visitor does not wait for it, and start the daily
    model probe."""
    async with MCP.running():
        tasks = [asyncio.create_task(asyncio.to_thread(warm_up))]
        if PROVIDER is not None and model_status.probe_enabled():
            tasks.append(asyncio.create_task(model_status.probe_forever(PROVIDER, MODEL_STATUS)))
        yield
    for task in tasks:
        task.cancel()


app = FastAPI(title="Journal Atlas demo backend", lifespan=lifespan)
app.add_middleware(bodylimit.BodyLimit)
# Added last, so it is outermost and a browser can read the refusals above too.
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://localhost:5174,http://localhost:5175").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# One limiter for the whole process, shared by both LLM-calling endpoints so a
# client cannot spend its recommendation budget and then keep going on
# follow-ups. /api/coverage and /api/health are not counted: they cost nothing
# and blocking them would hide the very message explaining the block.
LIMITER = ratelimit.RateLimiter(path=ratelimit.default_path())
# What the model calls cost this month and the caps on it (spend.py). The calls
# search has a ledger of its own only when it has a key of its own.
LEDGER = spend.Ledger(spend.budget_env("MONTHLY_BUDGET_USD", 100), spend.default_path("spend.json"))
CALLS_LEDGER = spend.Ledger(spend.budget_env("CALLS_MONTHLY_BUDGET_USD", 10), spend.default_path("spend_calls.json"),
                            reserve=0.02, first_guess=0.001)
# Anonymous daily totals, saved to the data directory on the server so a deploy
# does not wipe them; see usage.py for exactly what is kept.
USAGE = usage.UsageCounter(usage.default_path())
# Contributions sent without GitHub (contribute.py): their own small per-client
# limit, separate from the LLM budget above, and a daily and size cap on disk.
CONTRIB_LIMITER = contribute.ClientLimiter()
CONTRIB_STORE = contribute.Store()
CONTRIB_NUMBERS = contribute.QueueNumbers()
# When the models last worked and failed; see model_status.py.
MODEL_STATUS = model_status.ModelStatus(model_status.default_path())
if PROVIDER is None:
    MODEL_STATUS.probe = "failing"


TOPIC_WORDS = fit_score.load_topic_words()


def the_corpus() -> corpus.Corpus:
    """The parsed entries. The deployed folder is read once per process; any
    other (a test's) is read again when a file in it changes."""
    return corpus.load(JOURNALS_ROOT, watch=JOURNALS_ROOT != DEPLOYED_ROOT)


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """FastAPI's own answer repeats the input it refused, whole."""
    errors = exc.errors()
    too_long = any(str(e.get("type", "")).endswith("too_long") for e in errors)
    return JSONResponse(status_code=422, content={
        "message": ("The text is too long for this demo. Send an abstract or a description, "
                    "not the manuscript." if too_long else "The request is not in the expected form."),
        "code": "too_long" if too_long else "invalid",
        "detail": [{"loc": [str(part)[:60] for part in e.get("loc", ())][:4], "type": e.get("type")}
                   for e in errors[:10]],
    })


# Input size caps. These bound the cost of a *single* request, which rate
# limiting cannot: without them one call can carry an arbitrary payload into a
# prompt the demo pays for. They also keep the demo honest about what it is for
# — an abstract or a description, not a whole manuscript.
MAX_DESCRIPTION_CHARS = 12_000
MAX_ANSWER_CHARS = 2_000
MAX_RECOMMENDATION_CHARS = 20_000
MAX_NAME_CHARS = 300  # the longest entry title has 195


# The languages of the site. Another client may leave the field out.
AnswerLanguage = Literal["en", "zh-Hant"]


def style_rule(language: str | None) -> str:
    """Which language to answer in, and in whose words."""
    if language == "zh-Hant":
        lang = ("Write the whole answer in Traditional Chinese as used in Taiwan (臺灣繁體中文), headings included. "
                "Keep venue names, publishers and quoted text as they are in the entries. ")
    elif language == "en":
        lang = "Write the whole answer in English. "
    else:
        lang = "Write in the language of the author's description. "
    return ("\n\n" + lang +
            "The reader is a researcher who has not seen the entries or these rules. Use plain words, not the "
            "names of this system's parts: no 'Soft Metadata', 'signal_quality', 'Hard Blocker', 'coverage', "
            "'scorer', 'WARNING line', 'candidate' or 'not shown to me'. Say 'the entry does not record it' "
            "or 'little is known about its reviewers' instead. The evidence tier names stay as they are.")


# What the visitor starts from. A direction is a subject without a paper yet.
StartingPoint = Literal["paper", "direction"]


MAX_TOPICS = 20  # a paper is read into 3 to 6, and the page lets a visitor have 10


class Conditions(BaseModel):
    """What was set on the page after a first result. The four limits are sent as
    a set that replaces what was read from the text: one left empty is not applied.

    The topics and the method are those the page showed, with the visitor's changes.
    The text is read again, and another reading would name other topics, so the list
    would change with a limit that has nothing to do with it. Left out, they are
    those of the new reading."""
    topics: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_NAME_CHARS)]] | None = Field(
        default=None, min_length=1, max_length=MAX_TOPICS)
    methodology: str | None = Field(default=None, max_length=MAX_ANSWER_CHARS)
    method_as_written: str | None = Field(default=None, max_length=MAX_ANSWER_CHARS)
    budget_usd: int | None = Field(default=None, ge=0, le=1_000_000)
    word_count: int | None = Field(default=None, ge=1, le=1_000_000)
    character_count: int | None = Field(default=None, ge=1, le=1_000_000)
    irb: bool | None = None


class RecommendRequest(BaseModel):
    paper_description: str = Field(max_length=MAX_DESCRIPTION_CHARS)
    # The user's reply to the one clarifying question, appended to the
    # description before re-extraction. None on the first pass.
    clarifications: str | None = Field(default=None, max_length=MAX_ANSWER_CHARS)
    # Set when the user chose to proceed without answering.
    skip_clarify: bool = False
    language: AnswerLanguage | None = None
    start: StartingPoint = "paper"
    conditions: Conditions | None = None


MAX_FOLLOWUPS = 2


class FollowupRequest(BaseModel):
    """A follow-up question about a recommendation already given.

    The prior turn's context comes back from the browser rather than from
    server-side session state, so the demo keeps its no-database property and
    the conversation lives where the user can see and discard it.
    """
    paper_description: str = Field(max_length=MAX_DESCRIPTION_CHARS)
    recommendation: str = Field(max_length=MAX_RECOMMENDATION_CHARS)
    question: str = Field(max_length=MAX_ANSWER_CHARS)
    language: AnswerLanguage | None = None
    start: StartingPoint = "paper"
    conditions: Conditions | None = None
    candidate_names: list[Annotated[str, Field(max_length=MAX_NAME_CHARS)]] = Field(
        default=[], max_length=TOP_N_SCREEN)
    # Client-supplied, so it caps an honest client and nothing else. A client
    # that always sends 0 gets unlimited follow-ups from this check alone —
    # what actually bounds that case is the rate limiter in ratelimit.py.
    asked_so_far: int = 0


# ---------- Stage 1: extraction ----------
#
# The schema and the reading of every field are in paper_input.py. How each
# provider is coaxed into schema-conforming JSON differs (forced tool-use vs a
# response schema) and lives in providers.py.


DIRECTION_RULE = (
    "The text below is a research direction: its author has no paper yet. Read the "
    "subject into `topics`, including the established topic names it falls under. Leave "
    "the method, the length and everything else that the text does not say empty; do not "
    "work out what such a paper would probably look like.\n\n")


def _build_extraction_prompt(freeform_text: str, start: StartingPoint = "paper") -> str:
    vocab_block = "\n".join(TOPIC_VOCABULARY)
    topics_guidance = (
        "For `topics`: our journal database indexes topic density using specific "
        "OpenAlex category names, matched by substring — so a topic only scores as "
        "a match when it is copied near-verbatim from the list below. When the "
        "paper's subject matches or closely overlaps with one of these names, copy "
        "that EXACT string into the topics array (do not paraphrase or shorten "
        "it). Some names are narrower than the text: they add a setting, sector or "
        "group of people that it does not mention, such as services, health care, "
        "schools, games or law. Do not copy a name like that, even if the rest of it "
        "fits; copy the broader names that cover the subject. "
        "When no name on the list stands for the subject itself, give the usual English "
        "name of the subject instead (it is looked up among the topics' keywords), and do "
        "not fill in with names that only belong to the same discipline."
        f"\n\nKnown topic names:\n{vocab_block}\n\n"
        if TOPIC_VOCABULARY else ""
    )
    methods_guidance = (
        "For `methodology`: our journal database rates methods under the names "
        "below, matched by substring. Copy the FIRST name on this list that fits "
        "the paper's main method, exactly as written; the list starts with the "
        "names most journals are rated on. Put the author's own wording in "
        "`methodology_as_written`.\n\nKnown method names:\n"
        + "\n".join(METHOD_VOCABULARY) + "\n\n"
        if METHOD_VOCABULARY else ""
    )
    calls_guidance = (
        "For `call_topics`: open calls for papers are filed under the labels below. "
        "Copy every label that the paper's own subject falls under, and none that is only "
        "loosely related.\n\nCall labels:\n" + providers.quoted("call_labels", "\n".join(calls.LABELS)) + "\n\n"
        if calls.LABELS else ""
    )
    return (
        "Extract structured attributes from this paper description for an "
        "academic-journal-matching tool. Do not invent facts not implied by "
        "the text — leave arrays empty / booleans at their conservative "
        f"default rather than guessing.\n\n{topics_guidance}{methods_guidance}{calls_guidance}"
        + (DIRECTION_RULE if start == "direction" else "") + providers.PAPER_FOLLOWS + providers.quoted("visitor_text", freeform_text)
    )


# A name that stands for more topics than this is said of many settings
# ("generative AI" is in education, health care, law and games).
PRECISE = 2


def with_subject_names(reading: Reading) -> list[str]:
    """The topics, with the subjects that the text names, for a direction.

    A short direction often names a subject that no topic on the list is called
    after, and a model asked for the nearest name picks another one each time:
    philosophy of mind became free will, then philosophical thought. The entries'
    keywords know the subject, so its own name is added when they place it. It
    never replaces the list's names: the keywords place "digital learning" too,
    but under one topic that education journals hardly use."""
    named = fit_score.Paper(topics=reading.subject_names[:3])
    fit_score.expand_topics(named, [e.data for e in the_corpus().entries if e.parsed], TOPIC_WORDS)
    precise = [name for name, topics in named.topic_aliases.items() if len(topics) <= PRECISE]
    have = {t.casefold() for t in reading.paper.topics}
    return reading.paper.topics + [name for name in precise if name.casefold() not in have]


def unlisted_topic(reading: Reading) -> bool:
    """Whether no venue lists one of the topics under any name."""
    asked = fit_score.Paper(topics=list(reading.paper.topics))
    report = fit_score.expand_topics(asked, [e.data for e in the_corpus().entries if e.parsed], TOPIC_WORDS)
    return any(not found["matches"] and not found.get("ignored") for found in report.values())


def refused_subjects() -> list[str]:
    """Every subject that some venue says it does not take."""
    return sorted({subject for e in the_corpus().entries if e.parsed for subject in e.data.get("subjects_not_taken") or {}})


def with_refused_subjects(reading: Reading, text: str) -> Reading:
    """The reading with the subjects that some venue refuses. Three subject names
    leave some out: a paper on feedback to writers in English as a foreign language
    was read as "second language writing". So the model answers yes or no for each
    refused subject, and the text itself is searched for them."""
    by_key = {paper_input.subject_key(name): name for name in refused_subjects()}
    found = [by_key[k] for k in reading.refused_subjects if k in by_key]
    found += [s for s in fit_score.subjects_in_text(text, [e.data for e in the_corpus().entries if e.parsed]) if s not in found]
    if not found:
        return reading
    named = reading.paper.subjects or reading.paper.topics
    return replace(reading, paper=replace(reading.paper, subjects=named + [s for s in found if s not in named]))


# How long the other reads of a paper may take after the first. Of 240 measured
# groups of three, the slowest read was done 0.1 seconds after a usual one.
READ_WAIT_SECONDS = 4.0


def with_topics(reading: Reading, topics: list[str]) -> Reading:
    """The reading with the topics the visitor left or wrote on the page. Words of
    their own, which are on no list, also name a subject that a venue may refuse."""
    kept: dict[str, str] = {}
    for topic in topics:
        topic = " ".join(topic.split())
        kept.setdefault(topic.casefold(), topic)
    topics, subjects = list(kept.values()), reading.paper.subjects
    if subjects:
        known = {t.casefold() for t in [*TOPIC_VOCABULARY, *subjects]}
        subjects = subjects + [t for t in topics if t.casefold() not in known]
    return replace(reading, paper=replace(reading.paper, topics=topics, subjects=subjects))


async def several_reads(provider, prompt: str, schema: dict) -> list[dict]:
    """The model's answers to the same question, at most `provider.reads` of them.
    One is enough: a read that fails or takes long is left out."""
    tasks = [asyncio.create_task(provider.extract(prompt, schema)) for _ in range(getattr(provider, "reads", 1))]
    try:
        waiting = set(tasks)
        while waiting and not any(t.done() and not t.exception() for t in tasks):
            _, waiting = await asyncio.wait(waiting, return_when=asyncio.FIRST_COMPLETED)
        if waiting:
            await asyncio.wait(waiting, timeout=READ_WAIT_SECONDS)
        answers = [t.result() for t in tasks if t.done() and not t.exception()]
        if not answers:
            raise tasks[0].exception()
        for t in tasks:
            if t.done() and t.exception():
                _log_failure(t.exception(), "in one of the reads of a paper", providers.classify(t.exception()))
        return answers
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def agreed_topics(readings: list[list[str]]) -> list[str]:
    """The topics that at least two of three reads name, the most named first. Two
    reads of one abstract share half their topics, and the list of venues changed
    with them (docs/status/READING_2027-01-01.md). With fewer reads, or when no
    topic is named twice, those of the first."""
    if len(readings) < 3:
        return readings[0]
    places: dict[str, list[int]] = {}
    for topics in readings:
        for place, topic in enumerate(dict.fromkeys(topics)):
            places.setdefault(topic, []).append(place)
    agreed = [topic for topic, found in places.items() if len(found) >= 2]
    return sorted(agreed, key=lambda t: (-len(places[t]), sum(places[t]) / len(places[t]))) or readings[0]


async def read_paper(provider, freeform_text: str, start: StartingPoint = "paper",
                     topics: list[str] | None = None) -> Reading:
    """What the text says. `topics` are those the visitor set; then one read is
    enough, because several only serve to agree on the topics."""
    prompt, schema = _build_extraction_prompt(freeform_text, start), paper_input.schema_with(refused_subjects())
    # Several reads were only tested on papers, so a direction is read once.
    several = start == "paper" and not topics
    answers = await several_reads(provider, prompt, schema) if several else [await provider.extract(prompt, schema)]
    readings = [paper_input.read_answer(answer, freeform_text) for answer in answers]
    reading = readings[0]
    reading = replace(reading, paper=replace(reading.paper, topics=agreed_topics([r.paper.topics for r in readings])))
    if topics:
        reading = with_topics(reading, topics)
    reading = with_refused_subjects(reading, freeform_text)
    if reading.budget is None and money.says_no_budget(freeform_text):
        budget = money.read_budget(0, None)
        reading = replace(reading, budget=budget, paper=replace(reading.paper, apc_budget=budget["usd"]))
    # For a paper the topics are enough, unless no venue lists one of them: "trust in
    # supplier-buyer relationships" finds nothing where "supplier relationships" does.
    # Topics the visitor set stay as they are; the page says which ones nobody lists.
    if not topics and (start == "direction" or await asyncio.to_thread(unlisted_topic, reading)):
        topics = await asyncio.to_thread(with_subject_names, reading)
        reading = replace(reading, paper=replace(reading.paper, topics=topics))
    # A method the text does not word is a guess about a paper that does not exist.
    if start == "direction" and "methodology_as_written" not in reading.stated:
        return replace(reading, paper=replace(reading.paper, methodology=None), method_as_written=None)
    return reading


# How much longer than the recommendation the choice of calls may take. It starts
# with the reading of the text, so it is usually done before.
PICK_WAIT_SECONDS = 8.0


async def pick_calls(provider, paper: str) -> list[calls.Pick]:
    """The open calls that a model chooses for the paper, from their titles. An
    extra below the recommendation: when it fails, the labels do the work."""
    day = calls.today()

    async def ask(prompt: str, schema: dict):
        try:
            return await provider.consider(prompt, schema)
        except Exception as exc:
            _log_failure(exc, "while choosing calls", providers.classify(exc))
            return None

    parts = await asyncio.to_thread(calls.parts, day)
    answers = await asyncio.gather(*(ask(calls.find_prompt(part, paper, day), calls.FIND_SCHEMA) for part in parts))
    found = calls.merge_found([*(calls.read_found(raw, part) for raw, part in zip(answers, parts)),
                               calls.sharing_a_word(paper, day)])
    if not found:
        return []
    groups = calls.to_judge(found)
    judged = await asyncio.gather(*(ask(calls.judge_prompt(group, paper, day), calls.JUDGE_SCHEMA) for group in groups))
    return calls.read_judged(judged, groups, found, day)


async def _in_time(task: asyncio.Task) -> list[calls.Pick]:
    done, _ = await asyncio.wait({task}, timeout=PICK_WAIT_SECONDS)
    return task.result() if done else []


def apply_conditions(reading: Reading, conditions: Conditions | None) -> Reading:
    """The reading with the limits the visitor set on the page, and the method
    that stood there. They are applied as they are and never pass through the model."""
    if conditions is None:
        return reading
    if "methodology" in conditions.model_fields_set:
        reading = replace(reading, method_as_written=conditions.method_as_written or conditions.methodology,
                          paper=replace(reading.paper, methodology=paper_input.match_method(conditions.methodology)))
    return replace(reading, budget=money.read_budget(conditions.budget_usd, "USD"), paper=replace(
        reading.paper, apc_budget=conditions.budget_usd, word_count=conditions.word_count,
        character_count=conditions.character_count, irb=conditions.irb))


def with_conditions(text: str, conditions: Conditions | None) -> str:
    """The description as the writing model reads it: what was set since is
    added, because the text may say something else."""
    if conditions is None:
        return text
    fee, words, chars = conditions.budget_usd, conditions.word_count, conditions.character_count
    ethics = {True: "obtained", False: "human participants, no approval", None: "not stated"}[conditions.irb]
    return (text + "\n\n--- The author then set these limits, which replace anything said above ---"
            + "\npublication fees: "
            + ("not stated" if fee is None else "cannot pay any" if fee == 0 else f"at most US${fee:,}")
            + "\nlength: "
            + (f"{words:,} words" if words else f"{chars:,} Chinese characters" if chars else "not stated")
            + f"\nethics approval: {ethics}"
            + ("\ntopics of the paper: " + "; ".join(conditions.topics) if conditions.topics else ""))


async def extract_paper(provider, freeform_text: str) -> tuple[fit_score.Paper, str | None]:
    """read_paper() for callers that need only the Paper and the venue type."""
    reading = await read_paper(provider, freeform_text)
    return reading.paper, reading.venue_type


def _budget_text(budget: dict) -> str:
    return f"{budget['amount']:,}" + (f" {budget['currency']}" if budget["currency"] else "")


def unstated_items(paper: fit_score.Paper, venue_type: str | None = None,
                   budget: dict | None = None) -> list[tuple[str, str]]:
    """(key, sentence) for each hard constraint the description never settled,
    so none was applied. The keys are those of paper_input.Reading.applied().

    A single-shot request cannot stop and ask, but it can say what it assumed.
    These are the constraints that ELIMINATE, and an eliminated venue never
    reaches the user to be overruled — so when one is unknown the honest move
    is to leave it unapplied and name it, rather than pick a default and
    silently narrow the field.
    """
    unstated = []
    if budget and budget["usd"] is None:
        unstated.append(("budget", f"You gave a publication-fee budget of {_budget_text(budget)}, but its currency "
                                   "could not be read, so no journal was ruled out on cost. Say which currency it "
                                   "is in, or give the amount in US dollars."))
    elif paper.apc_budget is None:
        unstated.append(("budget", "No publication-fee budget given, so no journal was ruled out on cost. "
                                   "If you cannot pay an APC, say so — it changes the list substantially."))
    if paper.irb is None:
        unstated.append(("irb", "No ethics/IRB status given, so no journal was ruled out on it. "
                                "Say if your study involves human participants without approval."))
    if paper.word_count is None and paper.character_count is None:
        unstated.append(("word_count", "No word count given, so no journal was ruled out on length."))
    if venue_type is None:
        unstated.append(("venue_type", "No venue type given, so both journals and conferences were "
                                       "searched. Say \"journals only\" if proceedings are no use to you."))
    return unstated


def unstated_constraints(paper: fit_score.Paper, venue_type: str | None = None) -> list[str]:
    return [text for _key, text in unstated_items(paper, venue_type)]


def open_questions(paper: fit_score.Paper, venue_type: str | None = None,
                   budget: dict | None = None) -> tuple[str, list[str]] | None:
    """(the one question, the keys it asks about), or None when nothing
    material is missing. Asked once, covering whatever would actually change
    the answer.

    Deliberately deterministic rather than model-generated: it costs nothing,
    it is testable, and it can only ask about gaps the scorer genuinely acts
    on. Everything is bundled into a single turn because a demo that
    interrogates the user three times before showing anything is worse than
    one that guesses.
    """
    asks = []
    if budget and budget["usd"] is None:
        asks.append(("budget", f"**Publication fees** \u2014 which currency is your budget of {_budget_text(budget)} in? "
                               "I could not read it."))
    elif paper.apc_budget is None:
        asks.append(("budget", "**Publication fees** \u2014 can you pay an APC, and roughly up to how much? "
                               "(Many journals have a free subscription route, so \u201cno budget\u201d "
                               "rarely means no options.)"))
    if paper.word_count is None and paper.character_count is None:
        asks.append(("word_count", "**Length** \u2014 roughly how many words?"))
    # Only worth asking when the work could plausibly involve human subjects.
    # A theoretical paper has no IRB question, and asking anyway makes the
    # tool look like it did not read the description.
    if paper.irb is None and not explain.is_theoretical(paper.methodology):
        asks.append(("irb", "**Ethics approval** \u2014 does the work involve human participants, and if "
                            "so do you have IRB/ethics approval?"))
    # Asked only when the description did not say. It used to be asked every
    # time, on the grounds that extraction reliably omitted venue type -- but
    # extraction omitted it because nothing asked for it, and asking a user to
    # repeat what they already wrote invites them to skip, which threw the
    # constraint away. Section 5 promises a question only where the
    # description leaves a constraint unstated; this is what makes that true.
    if venue_type is None:
        asks.append(("venue_type", "**Venue type** \u2014 journals only, or should conference proceedings "
                                   "(CHI, CSCW, NeurIPS, ACL and similar) be considered too?"))

    keys = [key for key, _text in asks]
    # Venue type alone is not worth a round trip: unlike a fee budget it
    # cannot silently eliminate everything, and the answer is visible in
    # the results either way.
    if keys in ([], ["venue_type"]):
        return None
    return ("Before I search, a few things that would change the answer:\n\n"
            + "\n".join("- " + text for _key, text in asks)
            + "\n\nAnswer what you can \u2014 anything you skip stays unconstrained, "
              "and I will say so."), keys


def clarifying_question(paper: fit_score.Paper, venue_type: str | None = None) -> str | None:
    asked = open_questions(paper, venue_type)
    return asked[0] if asked else None


def merge_clarifications(description: str, clarifications: str | None) -> str:
    if not clarifications or not clarifications.strip():
        return description
    return (description
            + "\n\n--- The author was asked for missing details and replied ---\n"
            + clarifications.strip())


# ---------- Stage 2: screening (fit_score.py, unmodified) ----------

# "Proceedings-Journal" is ACM's PACM titles: a journal that publishes a
# conference's papers. An author who said "journals only" wants these, and an
# author who said "conferences" is submitting to the conference, so both
# answers keep them.
VENUE_TYPE_EXCLUDES = {"journals": {"conference"}, "conferences": {"journal"}}


def _entry_at(path: Path) -> corpus.Entry:
    """The parsed entry for a path; one outside the corpus is read on the spot."""
    return the_corpus().by_path.get(corpus.path_key(path)) or corpus.read_entry(path)


def _venue_type_of(path: Path) -> str | None:
    return _entry_at(path).venue_type


def _score_all(paper: fit_score.Paper,
               venue_type: str | None = None) -> list[fit_score.JournalScore]:
    """Every entry scored, eliminated ones included (in no particular order)."""
    excluded = VENUE_TYPE_EXCLUDES.get(venue_type or "", set())
    entries = the_corpus().entries
    if paper.fields:
        wanted = {corpus.path_key(p) for p in fit_score.collect_journals(paper, JOURNALS_ROOT)}
        entries = [e for e in entries if corpus.path_key(e.path) in wanted]
    results = []
    for entry in entries:
        if not entry.parsed:
            continue
        journal_data = entry.data
        js = fit_score.JournalScore(
            path=entry.path, name=journal_data["name"],
            oa_model=journal_data.get("oa_model"),
            apc_subscription_usd=journal_data.get("apc_usd_subscription"),
            apc_oa_usd=journal_data.get("apc_usd_oa"),
        )
        js.set_publication_status(journal_data)
        js.set_language(paper, journal_data)
        js.set_length(paper, journal_data)
        elim = fit_score.check_hard_constraints(paper, journal_data)
        if excluded and (entry.venue_type or "") in excluded:
            # Not wanted in any language, so not one of the venues the reader
            # is told were left out for language.
            if js.language_exclusion:
                js.language_exclusion = elim = None
            elim = elim or "venue type: you asked for %s" % venue_type
        if elim:
            js.eliminated, js.elimination_reason = True, elim
        else:
            js.score, js.dimension_scores = fit_score.compute_score(
                paper, journal_data, fit_score.DEFAULT_WEIGHTS)
            js.warnings += [f"evidence_coverage={fit_score.score_coverage(js.dimension_scores, fit_score.DEFAULT_WEIGHTS):.2f}"]
        results.append(js)
    return results


def _score_against(paper: fit_score.Paper,
                   venue_type: str | None = None) -> list[fit_score.JournalScore]:
    """The venues that pass, best first."""
    return _passing(paper, _score_all(paper, venue_type))


def _passing(paper: fit_score.Paper,
             results: list[fit_score.JournalScore]) -> list[fit_score.JournalScore]:
    return sorted((r for r in results if not r.eliminated),
                  key=lambda r: fit_score.ranking_key(paper, r))


def screen_candidates(paper: fit_score.Paper,
                      venue_type: str | None = None) -> list[fit_score.JournalScore]:
    return screen(paper, venue_type).candidates


@dataclass
class Screening:
    candidates: list[fit_score.JournalScore]
    # fit_score.language_left_out(), with a language code beside each name.
    left_out_for_language: dict
    left_out: list[dict]              # [{"reason", "count"}], explain.LEFT_OUT_REASONS
    fallbacks: list[tuple]            # explain.fallback_venues()
    notes: list[dict]                 # explain.ranking_notes()
    report: dict[str, dict]           # fit_score.expand_topics()
    results: list[fit_score.JournalScore]  # every venue, those ruled out with their reason


# How many of the TOP_N_SCREEN places conferences may take when someone has only
# a direction. Ranked together, one kind can fill the whole list.
DIRECTION_CONFERENCES = 4


def _both_kinds(paper: fit_score.Paper, passing: list[fit_score.JournalScore]) -> list[fit_score.JournalScore]:
    """The best journals, then the best conferences."""
    journals, conferences = [], []
    for js in passing:
        if _venue_type_of(js.path) != "conference":
            journals.append(js)
        else:
            conferences.append(js)
    conferences = conferences[:DIRECTION_CONFERENCES if journals else TOP_N_SCREEN]
    return journals[:TOP_N_SCREEN - len(conferences)] + conferences


def screen(paper: fit_score.Paper, venue_type: str | None = None,
           start: StartingPoint = "paper") -> Screening:
    """The top candidates, and what was left out and why.

    The whole corpus is always scored. `fields` is kept as extracted metadata
    and shown to the user, but it does not filter: extraction picks which
    field directories to search, and it picks too narrowly on
    interdisciplinary papers. Measured on an autoethnographic paper about
    conference accessibility, the guess ("qualitative-methods") yielded 1
    candidate while the full corpus yielded 10 with a better top pick, and it
    kept the conference directories out of an HCI theory paper's search even
    after the author asked for conferences. The scorer already ranks
    irrelevant fields down; an omitted directory is invisible and cannot be
    ranked, or overruled, at all.
    """
    # "Philosophy of mind" is not the name of a topic in the entries: the words
    # that are not are looked up in their keywords, as the skill's command does.
    report = fit_score.expand_topics(paper, [e.data for e in the_corpus().entries if e.parsed], TOPIC_WORDS)
    results = _score_all(replace(paper, fields=[]), venue_type)
    left_out = fit_score.language_left_out(results)
    for group in left_out["groups"]:
        group["languages"] = language_items(group["languages"])
    passing = _passing(paper, results)
    if start == "direction" and paper.topics:
        # A subject is all a direction has. A venue that matches none of it would
        # be listed for nothing, so the page says that there is none instead.
        passing = [js for js in passing if fit_score.topic_basis(paper, js) == fit_score.TOPIC_MATCH]
    both = start == "direction" and venue_type != "conferences"
    top = _both_kinds(paper, passing) if both else fit_score.listed(paper, passing, TOP_N_SCREEN)
    notes = explain.ranking_notes(paper, results, top, report, {js.path: _entry_at(js.path).data for js in results},
                                  start == "direction") if top else []
    return Screening(top, left_out, explain.count_left_out(results),
                     explain.fallback_venues(the_corpus(), top, passing), notes, report, results)


def language_items(languages: list[str] | None) -> list[dict]:
    """Each language's name and BCP 47 code; the front end shows the name in
    the reader's language from the code."""
    return [{"name": name, "code": fit_score.language_code(name)} for name in languages or []]


def build_evidence_card(path: Path) -> dict:
    """Tier + top-cited topic rows for the screening SSE event — real,
    checkable evidence behind a fit_score number, not just the number."""
    entry = _entry_at(path)
    journal_data, ident = entry.data, entry.identity
    # A row that says "15 of 47" states an article count too: the 15.
    rows = journal_data.get("topics") or [
        (name, n) for name, n, _ in journal_data.get("topic_shares") or []]
    top_topics = sorted(rows, key=lambda t: -t[1])[:3]
    return {
        "tier": entry.tier,
        "disputes": entry.disputes,
        "slug": entry.slug,
        # "dormant" or "paused" for a candidate: the others with a status are
        # eliminated before this.
        "publication_status": journal_data.get("publication_status"),
        "top_topics": [{"name": name, "count": count} for name, count in top_topics],
        "venue_type": ident.get("Venue type"),
        "publisher": corpus.clean_publisher(ident.get("Publisher")),
        # Print ISSN first when both exist: it is the one a reader is most
        # likely to have seen on a call for papers. Absent for conferences,
        # correctly.
        "issn": corpus.clean_issn(ident.get("ISSN (Print)")) or corpus.clean_issn(ident.get("ISSN (Online)")),
        "url": corpus.clean_url(ident.get("URL")),
        "language_class": fit_score.language_class(journal_data.get("submission_languages")),
        "submission_languages": language_items(journal_data.get("submission_languages")),
        "english_share": fit_score.english_share(entry.content),
    }


def moved_back_for_topics(paper: fit_score.Paper, js: fit_score.JournalScore,
                          earlier: list[fit_score.JournalScore]) -> bool:
    """Whether one of the `earlier` venues is before this one only because this
    one matches part of the topics (fit_score.narrow_match()). A list in which
    every venue matches part of them has nothing to explain."""
    return any(e.narrow_match < js.narrow_match
               and fit_score.ranking_key(paper, replace(js, narrow_match=e.narrow_match)) < fit_score.ranking_key(paper, e)
               for e in earlier)


def candidate_card(paper: fit_score.Paper, js: fit_score.JournalScore, tied_with: int,
                   earlier: list[fit_score.JournalScore] | None = None) -> dict:
    return {
        "name": js.name, "score": round(js.score, 1),
        "coverage": fit_score.score_coverage(js.dimension_scores, fit_score.DEFAULT_WEIGHTS),
        "tied_with": tied_with,
        "topic_basis": fit_score.topic_basis(paper, js),
        **build_evidence_card(js.path),
        "fee": author_fees.read(_entry_at(js.path).content, _entry_at(js.path).data),
        # On the subscription route the paper is free and not open access.
        "wants_open_access": paper.oa_required,
        "needs_waiver": js.needs_waiver,
        "not_taken": js.not_taken,
        "partial_topics": moved_back_for_topics(paper, js, earlier or []),
        "warnings": explain.reader_warnings(paper, _entry_at(js.path), js),
    }


# ---------- Stage 3: synthesis (larger model, streamed) ----------

def tie_sizes(candidates: list[fit_score.JournalScore]) -> dict[str, int]:
    """How many candidates share each candidate's exact evidence profile.

    Measured 2026-09-03 on an HCI query restricted to the conference
    directories: three groups of 8, 7 and 3 venues, each group agreeing to the
    digit on all six dimensions. It is not a scoring defect. Those entries were
    built from one family template and none of the 20 conference entries
    carries topic data at all, so topic_density -- the heaviest dimension at
    0.25 -- is unknown for every one of them and the remaining five are
    family-level facts. They are the same record wearing different names.

    Ordering them anyway would manufacture a ranking out of nothing, and the
    reader has no way to see that the order is arbitrary. Reporting the tie is
    the same move the scorer already makes for a missing dimension: say that
    nothing is known rather than supply a number.
    """
    groups: dict[tuple, list[str]] = {}
    for c in candidates:
        key = (round(c.score, 1),
               tuple(sorted((k, v) for k, v in c.dimension_scores.items())))
        groups.setdefault(key, []).append(c.name)
    return {name: len(names) for names in groups.values() for name in names}


def _warning_lines(warnings: list[dict]) -> str:
    # The AI policy itself is in the digest right below, in full.
    return "".join("\nWARNING (ai_disclosure): the author mentioned AI-assisted writing; say what this venue's "
                   "AI policy asks for" if w["code"] == "ai_disclosure"
                   else f"\nWARNING ({w['code']}): {w['text']}" for w in warnings)


def _cost_line(js: fit_score.JournalScore) -> str:
    cost = js.cost_note()
    said = [] if cost == "unknown" or "?" in cost else [cost]
    said += [c.describe() for c in js.charges if not c.due]
    if js.needs_waiver:
        said.append("fits the author's budget only with a waiver, an agreement or an exemption, "
                    "so it is listed after the venues the author can afford without one")
    return f"\nCost as the scorer read it: {'; '.join(said)}" if said else ""


def _shown_attributes(paper: fit_score.Paper, reading: Reading | None) -> str:
    data = asdict(paper)
    if reading is not None:
        data["venue_type"] = reading.venue_type
        if "ai_usage" not in reading.stated:
            data["ai_usage"] = "not stated"
        data["method_as_the_author_wrote_it"] = reading.method_as_written
        if reading.budget:
            data["publication_fee_budget"] = reading.budget
            data["apc_budget_in_usd"] = data.pop("apc_budget")
    return json.dumps(data, ensure_ascii=False)


DIRECTION_NOTE = (
    "The author has no paper yet, so do not judge a method, a length or a finished argument: "
    "say what kind of work on this subject each venue takes and what the author would have to "
    "decide first. When both journals and conferences are among the candidates, name at least "
    "one of each. When there is no conference among them, say that none here matches the subject"
    ", unless the author wants journals only.\n\n")


NO_TOPIC_NOTE = (
    "None of these candidates matches the subject: they only passed the limits, and their order "
    "says nothing about fit. So do not recommend one and name no top pick. Say in the first "
    "sentence that no venue here matches the subject. Then, for at most two of them, say in one "
    "sentence each what the entry records that bears on this paper, if anything does, and end with "
    "what to change in the description to search again (a wider or a neighbouring subject). "
    "Keep it under 150 words")


ENTRY_TAGS = len(providers.quoted("entry", ""))


def build_synthesis_prompt(freeform_text: str, paper: fit_score.Paper, candidates: list[fit_score.JournalScore],
                           reading: Reading | None = None, fallbacks: list[tuple] = (),
                           language: str | None = None, start: StartingPoint = "paper",
                           notes: list[dict] = ()) -> str:
    direction = start == "direction"
    heads = []
    tied = tie_sizes(candidates)
    for c in candidates:
        entry = _entry_at(c.path)
        # State the tier outright instead of leaving it to be inferred from
        # the banner inside the excerpt. Observed with gemini-3.5-flash-lite:
        # asked to infer, it cited "Sourced evidence" for a journal in one
        # paragraph and then summarised all candidates as "AI-Researched or
        # Estimated" in the next — self-contradicting on the single field the
        # tier system exists to communicate. Removing the inference step
        # removes that failure.
        cov = fit_score.score_coverage(c.dimension_scores, fit_score.DEFAULT_WEIGHTS)
        header = (f"=== {c.name} (fit_score {c.score:.1f}/100 from {cov:.0%} of the scoring "
                  f"dimensions — the rest had no data | evidence tier: {entry.tier}")
        if tied.get(c.name, 1) > 1:
            header += (f" | TIED with {tied[c.name] - 1} other candidate(s) on an "
                       f"identical evidence profile — their order here is arbitrary")
        basis = fit_score.topic_basis(paper, c)
        if basis:
            header += f" | topic match: {fit_score.TOPIC_BASIS_NOTES[basis]}"
        if entry.disputes:
            header += f" | DISPUTED: {'; '.join(entry.disputes)}"
        heads.append(header + ") ===" + _warning_lines(explain.reader_warnings(paper, entry, c)) + _cost_line(c))
    fallback_block = ""
    if fallbacks:
        fallback_block = (
            "\n\n---\n\nFALLBACK VENUES. The candidates' entries name these as next stops after a "
            "rejection. They are not among the candidates above, but they were screened against the same "
            "limits and passed. You see only their policies:\n\n"
            + "\n\n".join(
                f"=== {entry.name} (fallback named in the entry for {source} | fit_score {js.score:.1f}/100 | "
                f"evidence tier: {entry.tier}) ==="
                + (f"\nWhy that entry names it: {why}" if why else "")
                + _warning_lines(explain.reader_warnings(paper, entry, js))
                + _cost_line(js) + "\n" + providers.quoted("entry", explain.policy_digest(entry))
                for entry, js, source, why in fallbacks))
    no_topic = bool(paper.topics) and all(fit_score.topic_basis(paper, c) != fit_score.TOPIC_MATCH for c in candidates)
    contract_block = f"{CONSUMPTION_CONTRACT}\n\n---\n\n" if CONSUMPTION_CONTRACT else ""
    before = (
        "You are the Journal Atlas skill. Follow the rules below when citing "
        f"anything from the candidate excerpts.\n\n{contract_block}"
        + ("A researcher has a direction but no paper yet; it has already been parsed and "
           if direction else "A researcher described their paper; it has already been parsed and ") +
        "pre-ranked by a deterministic scorer against a curated knowledge base. "
        f"Here is their original description:\n\n{providers.quoted('visitor_text', freeform_text)}\n\n"
        f"Parsed attributes:\n{providers.quoted('parsed_attributes', _shown_attributes(paper, reading))}\n\n"
        "Below are excerpts from the top pre-ranked candidates' curated entries "
        "(policy digest + Subject Density + Soft Metadata + Strategic Notes), in "
        + ("rank order within each kind, journals before conferences. " if direction else "rank order. ") +
        "Read them and write a real recommendation — not a "
        "restatement of the scores:\n\n")
    after = (
        fallback_block + "\n\n---\n\n" + explain.SHOWN_RULE +
        "When you name a venue that has a WARNING line, tell the reader what it warns of.\n\n"
        + ("The page already says this above the list; do not contradict it: "
           + providers.quoted("parsed_attributes", " ".join(note["text"] for note in notes)) + "\n\n" if notes else "")
        + (DIRECTION_NOTE if direction else "")
        + (NO_TOPIC_NOTE if no_topic else
        "Write: (1) your top pick, which is the first candidate in the order above or one marked as TIED "
        "with it. The order is the scorer's and is not yours to change; only when the first one's "
        "own entry shows that it does not take such work may you pass over it, and then you name it and say "
        "why. Give specific reasoning drawn from that venue's "
        "actual reviewer-culture/framing/sensitive-topics content, (2) "
        + ("1-2 runners-up " if len(candidates) > 1 else
           "that it is the only venue here that matches the subject, so there is no runner-up; where there are several, ") +
        "and why they rank below the top pick — but where a candidate is marked TIED, "
        "say it is tied and on what rather than inventing a reason to separate "
        "them, and where its topic match is none or unknown, never call it a topical fit "
        "and say it is listed on other criteria, (3) tier/uncertainty flags per the "
        "rules above for any candidate that isn't Sourced, (4) one rejection-fallback "
        "suggestion if the top pick doesn't work out, chosen only from the candidates"
        + (" and the fallback venues above" if fallbacks else " above") +
        "; name no other venue anywhere in your answer. Keep it under 400 words"
        + (" (about 700 Chinese characters)" if language == "zh-Hant" else ""))
        + "." + style_rule(language)
    )
    # What the visitor wrote is not counted: a long description must not cost
    # the entries their evidence.
    used = len(before) + len(after) + sum(len(h) + 3 + ENTRY_TAGS for h in heads) - len(freeform_text)
    texts = explain.excerpts([_entry_at(c.path) for c in candidates],
                             " ".join([*paper.topics, paper.methodology or "", *paper.sensitive_content, freeform_text]),
                             trim.PROMPT_CHARS - used)
    return before + "\n\n".join(f"{h}\n{providers.quoted('entry', t)}" for h, t in zip(heads, texts)) + after


def _field_of(path: Path) -> str:
    """Field directory of an entry, or 'other': a closed set, never free text."""
    try:
        field = path.relative_to(JOURNALS_ROOT).parent.as_posix()
    except ValueError:
        return "other"
    return field if field in FIELD_LABELS else "other"


# ---------- The streams ----------

def _event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


def _log_failure(exc: Exception, where: str, code: str) -> None:
    """To the server log, without anything a visitor pasted. Only a provider's
    own error, or ours, is quoted: any other exception may hold the text it
    failed on (Pydantic, KeyError and UnicodeError do), so it gives its type."""
    status, kind = providers.error_facts(exc)
    facts = "".join(f" {part}" for part in (status, kind) if part)
    quotable = bool(facts) or isinstance(exc, providers.ModelError)
    print(f"failure {where}: {code}{facts}: {type(exc).__name__}"
          + (f": {str(exc)[:300]}" if quotable else ""), file=sys.stderr)


FAILURE_MESSAGES = {
    # The provider enforces its own ceiling, separately from and possibly
    # below GLOBAL_DAILY_LIMIT, so exhausting it while this page still
    # believes it has budget left is a normal Tuesday rather than an edge case.
    "quota": ("The demo has used up its model quota for now. It runs on one person's "
              "API key, and the provider caps that separately from the limits shown "
              "on this page. Try again later, or install the skill to run the same "
              "thing on your own key with no cap."),
    "config": ("The demo's model access is misconfigured — that is the maintainer's "
               "problem, not anything you did. The skill runs locally against the "
               "same knowledge base in the meantime."),
    "overloaded": "The model provider is overloaded right now. Try again in a few minutes.",
    "timeout": "The model took too long while {stage}. This usually clears on a retry.",
    "unavailable": "The model provider could not be reached while {stage}. Try again in a few minutes.",
    "empty": "The model gave no usable answer while {stage}. Try again.",
    "cut_off": "The model stopped before it had finished {stage}, so the answer is incomplete. Try again.",
    # Never ask for what was pasted: the repository's issues are public.
    "internal": ("Something failed while {stage}. If it keeps happening, open an issue on the "
                 "repository with the time and this message; that is all we need. Please do not "
                 "include your paper."),
}


def provider_failure(exc: Exception, stage: str) -> tuple[str, str]:
    """(error code, what a visitor reads). The raw string is an SDK dump —
    `429 RESOURCE_EXHAUSTED {'error': {...}}` — which tells a researcher
    nothing and leaks internals to everyone else, so it goes to the server log
    and only the short version leaves."""
    code = providers.classify(exc)
    _log_failure(exc, f"while {stage}", code)
    return code, FAILURE_MESSAGES[code].format(stage=stage)


def describe_provider_failure(exc: Exception, stage: str) -> str:
    return provider_failure(exc, stage)[1]


async def _closing(stream: AsyncIterator[str], state: dict, stage: str) -> AsyncIterator[str]:
    """The stream, an error event if it broke in a way nobody foresaw, and
    always a last `done` event, whose absence tells the page it was cut off."""
    try:
        async for chunk in stream:
            yield chunk
    except Exception as exc:
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        print(f"failure at {Path(frame.filename).name}:{frame.lineno}: {type(exc).__name__}", file=sys.stderr)
        state["outcome"] = "error"
        yield _event("error", {"code": "internal", "message": FAILURE_MESSAGES["internal"].format(stage=stage)})
    yield _event("done", {"outcome": state["outcome"], **state.get("done", {})})


async def sse_recommend(req: RecommendRequest, tab: spend.Tab | None = None) -> AsyncIterator[str]:
    """Run the pipeline and record, anonymously, how it ended."""
    state = {"outcome": "abandoned", "top_field": None}
    tab = tab or spend.Tab(PROVIDER, LEDGER)
    try:
        async with contextlib.aclosing(_closing(_sse_recommend(req, state, tab), state, "searching")) as chunks:
            async for chunk in chunks:
                yield chunk
    finally:
        tab.close(finished_search=state["outcome"] == "completed")
        USAGE.record(state["outcome"], state["top_field"], start=req.start)


async def _write_answer(prompt: str, state: dict, stage: str, tab: spend.Tab) -> AsyncIterator[str]:
    """Stream the model's text; set the outcome, and end in an error event when
    the text is missing or unfinished."""
    wrote = False
    try:
        async with contextlib.aclosing(tab.stream(prompt)) as answer:
            async for text in answer:
                wrote = wrote or bool(text.strip())
                yield _event("text", {"delta": text})
        if not wrote:
            raise providers.ModelError("empty", "no text")
    except Exception as exc:
        code, message = provider_failure(exc, stage)
        MODEL_STATUS.failed("write", code)
        state["outcome"] = "error"
        yield _event("error", {"code": code, "message": message})
        return
    MODEL_STATUS.succeeded("write")
    state["outcome"] = "completed"


async def _sse_recommend(req: RecommendRequest, state: dict, tab: spend.Tab) -> AsyncIterator[str]:
    """The search, and beside it the choice of calls. The calls by label come with
    the candidates; those that were chosen replace them in an event of their own,
    so nobody waits for them."""
    picking = None if PROVIDER is None else asyncio.create_task(
        pick_calls(tab, merge_clarifications(req.paper_description, req.clarifications)))
    try:
        async with contextlib.aclosing(_search(req, state, tab)) as chunks:
            async for chunk in chunks:
                yield chunk
        # Set by the screening, so a search that ended before it has no calls.
        wanted = state.get("calls_for")
        picked = calls.of_kind(await _in_time(picking), wanted["venue_type"]) if wanted else []
        if picked:
            yield _event("calls", {
                "calls": calls.related([], wanted["slugs"], wanted["venue_type"], picked=picked),
                "entry_calls": await asyncio.to_thread(calls.related_entries, wanted["slugs"], None, picked)})
    finally:
        if picking is not None:
            picking.cancel()
            await asyncio.wait({picking})  # what it used is on the tab before the tab closes


async def _search(req: RecommendRequest, state: dict, tab: spend.Tab) -> AsyncIterator[str]:
    if PROVIDER is None:
        state["outcome"] = "error"
        yield _event("error", {"code": "config", "message": PROVIDER_ERROR})
        return

    freeform_text = merge_clarifications(req.paper_description, req.clarifications)

    # Both model stages are awaited/streamed natively, and screening runs in a
    # thread, so one search does not hold up everybody else's requests.

    yield _event("stage", {"stage": "parsing", "status": "start"})
    try:
        reading = apply_conditions(await read_paper(
            tab, freeform_text, req.start, req.conditions and req.conditions.topics), req.conditions)
    except Exception as exc:
        code, message = provider_failure(exc, "reading your paper")
        MODEL_STATUS.failed("extract", code)
        state["outcome"] = "error"
        yield _event("error", {"code": code, "message": message})
        return
    MODEL_STATUS.succeeded("extract")
    paper, venue_type = reading.paper, reading.venue_type
    unstated = unstated_items(paper, venue_type, reading.budget)
    yield _event("stage", {
        "stage": "parsing", "status": "done",
        # `methodology` in the author's words, for display; the name it was
        # matched under in the journals' tables stands beside it.
        "paper": {**asdict(paper), "methodology": reading.method_as_written,
                  "methodology_matched": paper.methodology, "applied": reading.applied()},
        "unstated": [text for _key, text in unstated],
        "unstated_keys": [key for key, _text in unstated],
        "venue_type": venue_type})

    # Ask once, before spending screening and synthesis on assumptions the
    # user could have corrected in one sentence. Skipped when they already
    # answered or explicitly chose to proceed.
    if req.clarifications is None and req.conditions is None and not req.skip_clarify:
        asked = open_questions(paper, venue_type, reading.budget)
        if asked:
            state["outcome"] = "clarified"
            yield _event("clarify", {"question": asked[0], "missing": asked[1]})
            return

    yield _event("stage", {"stage": "screening", "status": "start"})

    def screen_and_describe() -> tuple[Screening, list[dict], str]:
        found = screen(paper, venue_type, req.start)
        ties = tie_sizes(found.candidates)
        cards = [candidate_card(paper, c, ties.get(c.name, 1) - 1, [
            # A direction lists the journals first and then the conferences, each in its own order.
            e for e in found.candidates[:i] if req.start != "direction" or _venue_type_of(e.path) == _venue_type_of(c.path)])
            for i, c in enumerate(found.candidates)]
        prompt = (build_synthesis_prompt(with_conditions(freeform_text, req.conditions), paper, found.candidates,
                                         reading, found.fallbacks, req.language, req.start, found.notes)
                  if found.candidates else "")
        return found, cards, prompt

    found, cards, prompt = await asyncio.to_thread(screen_and_describe)
    state["top_field"] = _field_of(found.candidates[0].path) if found.candidates else None
    slugs = [c["slug"] for c in cards]
    state["calls_for"] = {"slugs": slugs, "venue_type": venue_type}
    related = calls.related(reading.call_topics, slugs, venue_type)
    entry_calls = await asyncio.to_thread(calls.related_entries, slugs)
    yield _event("stage", {"stage": "screening", "status": "done", "candidates": cards,
                           "calls": related, "entry_calls": entry_calls,
                           "left_out_for_language": found.left_out_for_language,
                           "left_out": found.left_out,
                           "ranking_notes": found.notes})

    if not found.candidates:
        state["outcome"] = "no_candidates"
        if req.start == "direction" and paper.topics:
            yield _event("error", {"code": "no_topic",
                                   "message": "No venue in the knowledge base has articles on this subject and fits what you said. "
                                              "Try a wider or a neighbouring subject."})
            return
        yield _event("error", {"code": "no_candidates",
                               "message": "No candidates passed hard constraints — try relaxing budget/word-count assumptions."})
        return

    yield _event("stage", {"stage": "synthesis", "status": "start"})
    async for chunk in _write_answer(prompt, state, "writing the recommendation", tab):
        yield chunk
    if state["outcome"] == "completed":
        yield _event("stage", {"stage": "synthesis", "status": "done"})


# Sent on every SSE response. Without these the demo streams correctly on
# localhost and appears to hang behind a CDN, which is the worst possible place
# to find out.
#
#   X-Accel-Buffering  nginx and Cloudflare both buffer text/event-stream by
#                      default — Cloudflare has been observed holding output
#                      until roughly 100 KB accumulates, which for this payload
#                      means the entire recommendation lands at once, or never.
#                      This is the header both honour to turn that off.
#   no-transform       stops a proxy applying compression or minification,
#                      which reintroduces buffering by another route.
#   keep-alive         the connection must survive the whole generation.
#
# The 100-second origin timeout (Cloudflare 524) is not a risk here for a
# different reason: it measures silence, and the first `stage` event is emitted
# before any model call, so bytes are always flowing within milliseconds.
SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "X-Accel-Buffering": "no",
    "Connection": "keep-alive",
}


class PaidStream(StreamingResponse):
    """A stream that ends its tab however it ends. A generator's own `finally`
    does not run when the visitor left before the first event was asked for."""

    def __init__(self, content: AsyncIterator[str], tab: spend.Tab) -> None:
        super().__init__(content, media_type="text/event-stream", headers=SSE_HEADERS)
        self._content, self._tab = content, tab

    async def __call__(self, scope, receive, send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            try:
                await self._content.aclose()
            finally:
                self._tab.close()


def _paid_by(start: str):
    """The provider a search uses and the ledger its cost goes to."""
    if start == "calls" and CALLS_PROVIDER is not None:
        return CALLS_PROVIDER, CALLS_LEDGER
    return PROVIDER, LEDGER


def _admit(request: Request, followup: bool = False, start: str = "paper") -> spend.Tab | JSONResponse:
    """The tab of a search that may go on, its amount already reserved, or a 429
    with a plain explanation. Whoever gets a tab has to close it.

    Returned as JSON rather than as an SSE `error` event because the refusal
    happens before the stream starts, and a 429 the browser can see is more
    useful to anyone deploying this than a 200 carrying bad news.
    """
    provider, ledger = _paid_by(start)
    # The money first: a search it refuses should not use up the visitor's own.
    token = ledger.reserve_one() if getattr(provider, "metered", False) else None
    refusal = token if isinstance(token, spend.Refusal) else LIMITER.check(ratelimit.client_key(request))
    if refusal is None:
        return spend.Tab(provider, ledger, token)
    if isinstance(token, int):
        ledger.release(token)
    if followup:
        USAGE.record_followup(refused=True)
    else:
        USAGE.record("refused", start=start)
    return JSONResponse(status_code=429, content=refusal.as_json())


@app.post("/api/recommend")
async def recommend(req: RecommendRequest, request: Request):
    tab = _admit(request, start=req.start)
    if isinstance(tab, JSONResponse):
        return tab
    return PaidStream(sse_recommend(req, tab), tab)


# ---------- Calls for papers ----------

class CallsRequest(BaseModel):
    query: str = Field(min_length=1, max_length=MAX_DESCRIPTION_CHARS)


@app.post("/api/calls")
async def find_calls(req: CallsRequest, request: Request):
    """Open calls that fit a sentence: what the entries record, then ids of
    /calls/data.json on the site.

    It counts as one search. When the sentence cannot be read the page falls
    back to its filters, so every failure answers with a code and never with a
    list that looks like a result."""
    tab = _admit(request, start="calls")
    if isinstance(tab, JSONResponse):
        return tab
    provider, ledger = _paid_by("calls")
    outcome = "error"
    try:
        if provider is None:
            return JSONResponse(status_code=503, content={"code": "config", "message": PROVIDER_ERROR})
        query = calls.read_query(await tab.extract(calls.query_prompt(req.query), calls.QUERY_SCHEMA), req.query)
        ids = calls.find(query)
        entries = await asyncio.to_thread(calls.find_entries, query)
        outcome = "completed" if ids or entries else "no_candidates"
        return {"ids": ids, "entries": entries, "read": query}
    except Exception as exc:
        code, message = provider_failure(exc, "reading your sentence")
        return JSONResponse(status_code=503, content={"code": code, "message": message})
    finally:
        # Only its own ledger counts in searches of this kind.
        tab.close(finished_search=ledger is CALLS_LEDGER and outcome != "error")
        USAGE.record(outcome, start="calls")


def build_followup_prompt(req: FollowupRequest) -> str:
    contract = CONSUMPTION_CONTRACT + "\n\n---\n\n" if CONSUMPTION_CONTRACT else ""
    # Follow-ups arrive carrying names rather than paths, because the browser
    # holds the state and a name is the only part of it a user could sensibly
    # inspect.
    known = the_corpus().by_name
    names = [name for name in dict.fromkeys(req.candidate_names[:TOP_N_SCREEN]) if name in known]
    heads = [f"=== {name} (evidence tier: {known[name].tier}) ==="
             + _warning_lines([{"code": code, "text": text} for code, text in
                               filter(None, [explain.status_note(known[name])])])
             for name in names]
    # A venue that the question or the recommendation names is shortened last.
    order = sorted(range(len(names)), key=lambda i: (names[i].lower() not in req.question.lower(),
                                                     names[i].lower() not in req.recommendation.lower(), i))
    fixed = len(contract) + len(explain.SHOWN_RULE) + 1500 + sum(len(h) + 3 + ENTRY_TAGS for h in heads)
    texts = explain.excerpts([known[name] for name in names], req.question + " " + req.paper_description,
                             trim.PROMPT_CHARS - fixed, order)
    entries = [f"{h}\n{providers.quoted('entry', t)}" for h, t in zip(heads, texts)]
    return (
        "You are the Journal Atlas skill, answering a follow-up about a recommendation "
        "you already gave. Follow these rules when citing anything.\n\n" + contract
        + ("The author's research direction (no paper yet):\n\n" if req.start == "direction"
           else "The author's paper:\n\n")
        + providers.quoted("visitor_text", with_conditions(req.paper_description, req.conditions)) + "\n\n"
        + "The recommendation you gave:\n\n" + providers.quoted("recommendation", req.recommendation) + "\n\n"
        + (("Curated entries for the candidates, to answer from:\n\n"
            + "\n\n".join(entries) + "\n\n") if entries else "")
        + "---\n\nTheir follow-up question:\n\n" + providers.quoted("question", req.question) + "\n\n"
        + "Answer it directly and briefly. Stay inside what the excerpts actually say \u2014 if "
          "the answer is not in them, say so rather than filling the gap from general "
          "knowledge, and name what would be needed to answer it properly. " + explain.SHOWN_RULE
        + "Suggest no venue that is neither a candidate nor named in the recommendation: nobody has "
          "screened it against this author's limits. For other venues, tell them to start a new search."
        + style_rule(req.language)
    )


async def sse_followup(req: FollowupRequest, tab: spend.Tab) -> AsyncIterator[str]:
    state = {"outcome": "error"}
    try:
        async with contextlib.aclosing(_closing(_sse_followup(req, state, tab), state, "answering the follow-up")) as chunks:
            async for chunk in chunks:
                yield chunk
    finally:
        tab.close()


async def _sse_followup(req: FollowupRequest, state: dict, tab: spend.Tab) -> AsyncIterator[str]:
    asked = max(0, req.asked_so_far)
    # A question that got no answer is not used up.
    state["done"] = {"remaining": max(0, MAX_FOLLOWUPS - asked)}
    if PROVIDER is None:
        yield _event("error", {"code": "config", "message": PROVIDER_ERROR})
        return
    # Enforced here as well as in the UI: the client is not trusted to cap its
    # own use of a key the server pays for.
    if asked >= MAX_FOLLOWUPS:
        yield _event("error", {"code": "quota",
                               "message": f"Follow-up limit reached ({MAX_FOLLOWUPS}). "
                                          "Start a new search to explore further."})
        return
    prompt = await asyncio.to_thread(build_followup_prompt, req)
    async for chunk in _write_answer(prompt, state, "answering the follow-up", tab):
        yield chunk
    if state["outcome"] == "completed":
        state["done"] = {"remaining": MAX_FOLLOWUPS - asked - 1}


@app.post("/api/followup")
async def followup(req: FollowupRequest, request: Request):
    tab = _admit(request, followup=True)
    if isinstance(tab, JSONResponse):
        return tab
    USAGE.record_followup()
    return PaidStream(sse_followup(req, tab), tab)


# ---------- Other people's assistants ----------

MCP = mcp_server.Endpoint(sys.modules[__name__])


@app.get("/mcp", include_in_schema=False)
async def mcp_in_a_browser(request: Request):
    """The address is for an assistant. Somebody who opens it gets the page that says how to use it."""
    if "text/html" in request.headers.get("accept", ""):
        return RedirectResponse(mcp_server.DOCS_URL)
    return JSONResponse(status_code=405, content={"message": f"POST only. How to connect: {mcp_server.DOCS_URL}"},
                        headers={"Allow": "POST"})


app.router.routes.append(Route("/mcp", endpoint=MCP, include_in_schema=False))


# ---------- Coverage disclosure ----------
#
# Computed from the corpus rather than written down, so the "what do you
# actually cover" panel cannot drift away from what is on disk. The prose
# framing lives in the frontend; the counts have to come from here.

FIELD_LABELS = {
    "psychology": "Psychology",
    "philosophy": "Philosophy",
    "hci": "HCI (journals)",
    "education": "Education",
    "ai-society": "AI and society",
    "economics": "Economics",
    "management": "Organization and management",
    "library-science": "Library and information science",
    "communication": "Communication and media",
    "sociology": "Sociology",
    "anthropology": "Anthropology",
    "political-science": "Political science",
    "linguistics": "Linguistics",
    "game-studies": "Game studies",
    "environment": "Environment and sustainability",
    "cognitive-science": "Cognitive science",
    "biology": "Biology",
    "conferences/hci": "HCI conferences",
    "multidisciplinary": "Multidisciplinary",
    "conferences/ml": "ML conferences",
    "medical": "Medical",
    "qualitative-methods": "Qualitative methods",
    "conferences/nlp": "NLP conferences",
    "physics": "Physics",
    "conferences/data-mining": "Data-mining conferences",
}

# Fields a visitor may well ask about and the corpus has nothing on. Not
# derivable from the corpus — absence of a directory is not proof nobody looked
# — so it is recorded by hand and dated. The home page prints each with "0
# entries": three of the first four had been given a directory and entries and
# were still listed (audit of 2026-12-22). A field listed here must have no
# directory and, unless its name says "beyond", no journal named after it, and every name needs its Chinese wording in the front end
# (ABSENT_ZH in locales/home.tsx); tests/test_coverage.py checks both.
ABSENT = {
    # the name shown: words that would be in the directory's name if it had one
    "Chemistry, and mathematics beyond mathematics education": ("chemistry", "mathematics"),
    "The earth sciences beyond one geoscience journal": ("earth", "geoscience", "geology"),
    "Law beyond one law-and-technology journal": ("law", "legal"),
    "Engineering beyond robotics and industrial engineering": ("engineering",),
}
ABSENT_CHECKED = "2026-12-30"


def compute_coverage() -> dict:
    """Per-field entry counts split by evidence tier, plus totals."""
    read = the_corpus()
    if read.coverage is not None:
        return read.coverage

    fields: dict[str, dict[str, int]] = {}
    first_hand = first_hand_public_log = 0
    for entry in sorted(read.entries, key=lambda e: e.path):
        key = "/".join(entry.path.relative_to(JOURNALS_ROOT).parts[:-1])
        tier = entry.tier
        first_hand += bool(entry.first_hand)
        first_hand_public_log += "public_log" in entry.first_hand
        bucket = fields.setdefault(key, {"tier1": 0, "tier2": 0, "ai": 0, "total": 0})
        if tier == fit_score.TIER_SOURCED:
            bucket["tier1"] += 1
        elif tier == fit_score.TIER_ESTIMATED:
            bucket["tier2"] += 1
        else:
            bucket["ai"] += 1
        bucket["total"] += 1

    rows = [
        {"field": key, "label": FIELD_LABELS.get(key, key), **counts}
        for key, counts in sorted(fields.items(), key=lambda kv: -kv[1]["total"])
    ]
    read.coverage = {
        "total": sum(r["total"] for r in rows),
        # Corpus-wide tier counts, so the front end states them from the
        # corpus instead of adding up the table (or typing the sum).
        "tiers": {key: sum(r[key] for r in rows) for key in ("tier1", "tier2", "ai")},
        "fields": rows,
        # The four adjacent fields the corpus actually grew out of. Reported as
        # a share so the concentration is visible without the reader adding up
        # the table themselves. HCI's conference directory counts toward HCI —
        # splitting a field by venue type here would understate the
        # concentration, which is the one thing this disclosure must not do.
        "core_fields": ["psychology", "philosophy", "hci", "conferences/hci",
                        "cognitive-science"],
        # Written out rather than joined from the labels above, which would
        # read "HCI (journals), HCI conferences" and count HCI twice.
        "core_label": "psychology, philosophy, HCI and cognitive science",
        "absent": list(ABSENT),
        "absent_checked": ABSENT_CHECKED,
        # How much of the corpus anyone who submitted to or reviewed for the
        # venue stands behind; a tier says how an entry was written, not that.
        # The first two counts are read off the entries (`### First-hand
        # reports`, fit_score.first_hand_kinds): entries with any first-hand
        # report, and how many of those quote an author's own public
        # submission log rather than a contributor. Nobody here has checked
        # either kind. `external_contributors` cannot be read off the files,
        # so it is recorded by hand and dated by `recorded`; update both in
        # the change that merges the first outside contribution.
        "human_evidence": {
            "first_hand_reports": first_hand,
            "first_hand_public_log": first_hand_public_log,
            "external_contributors": 0,
            "recorded": "2026-11-23",
        },
        # Same disclosure discipline the entries get: every number above is
        # read off a particular corpus, so say which one.
        "version": VERSION,
    }
    return read.coverage


@app.get("/api/coverage")
async def coverage():
    return await asyncio.to_thread(compute_coverage)


@app.get("/api/topics")
async def topic_names():
    """The topic names the entries use, for the page to suggest when a visitor adds one."""
    return JSONResponse(TOPIC_VOCABULARY, headers={"Cache-Control": "public, max-age=3600"})


@app.get("/api/usage")
async def usage_totals():
    """Anonymous daily totals (see usage.py). Public: it holds no visitor data."""
    return USAGE.snapshot()


@app.post("/api/contribute")
async def contribute_endpoint(request: Request):
    """Queue a contribution for review (contribute.py). Publishes nothing."""
    answer = await contribute.handle(request, CONTRIB_LIMITER, CONTRIB_STORE, ratelimit.client_key(request))
    if answer.status_code == 202:
        CONTRIB_NUMBERS.forget()
    return answer


@app.get("/healthz")
async def healthz():
    """Liveness probe.

    Separate from /api/health because deployment tooling probes this path by
    convention and wants a cheap, stable 200 — not the provider configuration
    and usage counters /api/health reports for a human debugging a deploy.
    """
    return {"status": "ok"}


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "journals_root_exists": JOURNALS_ROOT.exists(),
        "provider": PROVIDER.name if PROVIDER else None,
        "extraction_model": PROVIDER.extraction_model if PROVIDER else None,
        "synthesis_model": PROVIDER.synthesis_model if PROVIDER else None,
        "provider_ready": PROVIDER is not None,
        "provider_error": PROVIDER_ERROR,
        "limits": LIMITER.snapshot(),
        # Free searches left this month, for the page's meter; null without a cap.
        "budget": {kind: ledger.snapshot() if getattr(provider, "metered", False) else None
                   for kind, (provider, ledger) in (("search", _paid_by("paper")), ("calls", _paid_by("calls")))},
        # How many contributions wait for review: a number, never content. And
        # how long the oldest has waited, in whole days, flagged ones included:
        # nobody should have to remember to look. Up to a minute old.
        **await CONTRIB_NUMBERS.get(),
        "model": MODEL_STATUS.snapshot(),
        "version": VERSION,
    }
