"""Contributions sent without a GitHub account: a review queue, never a publisher.

Decided by the maintainer on 2026-12-19 (docs/status/SITE_SPEC.md, decision 14):
the site's form sends to ``POST /api/contribute``. The contribute skill sent there
too until 2026-12-23; copies installed before that still do, so ``source: skill``
and ``kind: patch`` stay accepted.
Each accepted submission is one JSON line in a file per UTC day on the server.
Claude checks a submission against sources, the maintainer decides, and only
then is anything written into an entry, by an ordinary commit to the public
repository. Nothing here publishes anything, ever.

What is kept is exactly what the sender typed into the fields below, plus a
random id and the time it arrived. The address, the headers and the user agent
are never written; the per-client rate limit holds the address in memory only,
like ``ratelimit.py`` does for the demo.

Layout of the directory (``contrib_dir``)::

    2026-12-19.jsonl        pending submissions received that UTC day
    suspect/2026-12-19.jsonl
                            submissions whose trap field was filled; same
                            format, own daily cap, not in the pending count
    reviewed/2026-12-19.jsonl
                            submissions with a verdict, one line each, the
                            original record plus ``verdict`` and ``reviewed``

The server only ever appends to today's pending file. ``review_contributions.py``
writes verdicts into ``reviewed/`` and removes reviewed lines from past days'
pending files, never from today's, so it cannot race an append.
"""

from __future__ import annotations

import asyncio
import calendar
import json
import os
import secrets
import threading
import time
import unicodedata
from collections import deque
from pathlib import Path

from fastapi import Request
from fastapi.responses import JSONResponse

from ratelimit import Refusal

HOUR = 3600
DAY = 86400

KINDS = ("experience", "correction", "new_venue", "patch", "other")
SOURCES = ("site", "skill")
# The form's trap field. Its label says "Leave this field empty", so a person's
# AI agent reading the page knows not to fill it; a filled one is kept apart in
# suspect/ rather than dropped, because the sender may be a real person whose
# agent filled it anyway. There is no user-agent, header or timing check: an
# agent filling the form for someone is fine (maintainer, 2026-12-19).
HONEYPOT = "leave_this_empty"

MAX_VENUE = 200
MAX_MESSAGE = 4_000
MAX_PATCH = 20_000
MAX_EVIDENCE = 1_000
MAX_CONTACT = 200
# The largest valid body is a 20,000-character patch plus small fields; JSON
# escaping can double it and UTF-8 can triple a CJK character. Anything past
# this is not a submission.
MAX_BODY_BYTES = 128 * 1024


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name) or default)
    except ValueError:
        return default


def contrib_dir() -> Path | None:
    """Where submissions are kept: ``CONTRIB_DIR``, else ``contributions/``
    beside the usage file or the service database, else None (not configured).

    Read on every call so a test or a restart with new settings sees it.
    """
    explicit = os.environ.get("CONTRIB_DIR")
    if explicit:
        return Path(explicit)
    for name in ("USAGE_FILE", "APP_DB"):
        value = os.environ.get(name)
        if value:
            return Path(value).parent / "contributions"
    return None


def _day(now: float) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now))


def _clean(text: str) -> str:
    """Drop control characters except line breaks and tabs; CRLF becomes LF."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return "".join(c for c in text if c in "\n\t" or unicodedata.category(c) != "Cc").strip()


class ClientLimiter:
    """Sliding windows per client address, in memory only. Never written out."""

    def __init__(self, per_hour: int | None = None, per_day: int | None = None) -> None:
        self.per_hour = per_hour if per_hour is not None else _int_env("CONTRIB_PER_HOUR", 5)
        self.per_day = per_day if per_day is not None else _int_env("CONTRIB_PER_DAY", 20)
        self._clients: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, now: float | None = None) -> Refusal | None:
        now = time.time() if now is None else now
        with self._lock:
            stamps = self._clients.setdefault(key, deque())
            while stamps and stamps[0] <= now - DAY:
                stamps.popleft()
            if self.per_day and len(stamps) >= self.per_day:
                return Refusal(f"You have sent {self.per_day} contributions today, the daily limit. Please try again tomorrow.",
                               "rate_day", stamps[-self.per_day] + DAY - now)
            if self.per_hour and sum(1 for s in stamps if s > now - HOUR) >= self.per_hour:
                return Refusal(f"You have sent {self.per_hour} contributions in the last hour. Please try again later.",
                               "rate_hour", stamps[-self.per_hour] + HOUR - now)
            stamps.append(now)
            if len(self._clients) > 10_000:
                for k in [k for k, v in self._clients.items() if not v]:
                    del self._clients[k]
            return None


class Store:
    """Appends submissions to the day's file and answers the queue's size."""

    def __init__(self, global_per_day: int | None = None, max_bytes: int | None = None,
                 suspect_per_day: int | None = None) -> None:
        self.global_per_day = global_per_day if global_per_day is not None else _int_env("CONTRIB_GLOBAL_PER_DAY", 300)
        self.suspect_per_day = suspect_per_day if suspect_per_day is not None else _int_env("CONTRIB_SUSPECT_PER_DAY", 50)
        self.max_bytes = max_bytes if max_bytes is not None else _int_env("CONTRIB_MAX_BYTES", 50 * 1024 * 1024)
        self._lock = threading.Lock()

    @staticmethod
    def _size(root: Path) -> int:
        total = 0
        for dirpath, _dirs, files in os.walk(root):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(dirpath, f))
                except OSError:
                    pass
        return total

    @staticmethod
    def _lines(path: Path) -> int:
        try:
            with path.open("rb") as fh:
                return sum(1 for line in fh if line.strip())
        except FileNotFoundError:
            return 0

    def append(self, root: Path, record: dict, now: float, suspect: bool = False) -> str | None:
        """Write one record, or return why not (the caller answers 503)."""
        with self._lock:
            folder = root / "suspect" if suspect else root
            folder.mkdir(parents=True, exist_ok=True)
            today = folder / f"{_day(now)}.jsonl"
            cap = self.suspect_per_day if suspect else self.global_per_day
            if cap and self._lines(today) >= cap:
                return "The contribution queue has taken all it can for today. Please try again tomorrow."
            if self.max_bytes and self._size(root) >= self.max_bytes:
                return "The contribution queue is full until the maintainer reviews it. Please try again later."
            line = json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
            with today.open("a", encoding="utf-8") as fh:
                fh.write(line)
            return None


def reviewed_ids(root: Path) -> set[str]:
    ids: set[str] = set()
    for f in sorted((root / "reviewed").glob("*.jsonl")):
        for rec in read_jsonl(f):
            if isinstance(rec.get("id"), str):
                ids.add(rec["id"])
    return ids


def read_jsonl(path: Path) -> list[dict]:
    out = []
    try:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if isinstance(rec, dict):
                    out.append(rec)
    except FileNotFoundError:
        pass
    return out


def pending(root: Path, done: set[str] | None = None) -> list[dict]:
    """Submissions with no verdict yet, oldest first."""
    done = reviewed_ids(root) if done is None else done
    return [rec for f in sorted(root.glob("*.jsonl")) for rec in read_jsonl(f) if rec.get("id") not in done]


def pending_count() -> int | None:
    """A number, never content. None when not configured."""
    root = contrib_dir()
    if root is None:
        return None
    if not root.exists():
        return 0
    try:
        return len(pending(root))
    except OSError:
        return None


def oldest_pending_days(now: float | None = None) -> int | None:
    """Whole days the oldest unreviewed submission has waited, suspect ones
    included (they may be a person's), or None when nothing waits."""
    root = contrib_dir()
    if root is None or not root.exists():
        return None
    now = time.time() if now is None else now
    try:
        waiting = pending(root) + pending(root / "suspect", reviewed_ids(root))
    except OSError:
        return None
    ages = []
    for rec in waiting:
        try:
            received = calendar.timegm(time.strptime(str(rec.get("received")), "%Y-%m-%dT%H:%M:%SZ"))
        except ValueError:
            continue
        ages.append(int((now - received) // DAY))
    return max(0, *ages) if ages else None


class QueueNumbers:
    """pending_count() and oldest_pending_days() for /api/health, kept for
    KEEP_SECONDS. Anyone may ask for them, and each reads the whole queue: one
    reading at a time, in a thread, and those who ask meanwhile wait for it."""

    KEEP_SECONDS = 60

    def __init__(self) -> None:
        self._known: tuple[Path | None, float, dict] | None = None
        self._reading: asyncio.Task | None = None

    def forget(self) -> None:
        """A submission came in: the next reading shows it."""
        self._known = None

    async def get(self) -> dict:
        root = contrib_dir()
        known = self._known
        if known and known[0] == root and time.monotonic() - known[1] < self.KEEP_SECONDS:
            return known[2]
        if self._reading is None or self._reading.done():
            self._reading = asyncio.create_task(self._read(root))
        # A visitor who leaves does not stop the reading that others wait for.
        return await asyncio.shield(self._reading)

    async def _read(self, root: Path | None) -> dict:
        numbers = await asyncio.to_thread(
            lambda: {"contributions_pending": pending_count(), "contributions_oldest_days": oldest_pending_days()})
        self._known = (root, time.monotonic(), numbers)
        return numbers


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"message": message})


class Invalid(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _text(body: dict, name: str, limit: int, required: bool) -> str | None:
    value = body.get(name)
    if value is None or value == "":
        if required:
            raise Invalid(422, f"'{name}' is required.")
        return None
    if not isinstance(value, str):
        raise Invalid(422, f"'{name}' must be text.")
    if len(value) > limit:
        raise Invalid(413, f"'{name}' is longer than {limit:,} characters.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        # Half of an emoji, which JSON can carry and a file cannot.
        raise Invalid(422, f"'{name}' has a character that is not valid text.") from None
    cleaned = _clean(value)
    if all(unicodedata.category(c)[0] in "CZ" for c in cleaned):
        cleaned = ""  # only spaces, zero-width characters and the like
    if required and not cleaned:
        raise Invalid(422, f"'{name}' is required.")
    return cleaned or None


def validate(body: object) -> dict:
    """The record to store, or raise Invalid. Unknown fields are ignored and not kept."""
    if not isinstance(body, dict):
        raise Invalid(422, "Send a JSON object.")
    kind = body.get("kind")
    if kind not in KINDS:
        raise Invalid(422, f"'kind' must be one of: {', '.join(KINDS)}.")
    source = body.get("source")
    if source not in SOURCES:
        raise Invalid(422, "'source' must be 'site' or 'skill'.")
    if body.get("consent") is not True:
        raise Invalid(422, "'consent' must be true: the text may be published under CC BY-SA 4.0 after review.")
    # A second, optional agreement, apart from the one to publish: only an
    # experience can carry it, and leaving it out never refuses a submission.
    research = body.get("research_use", False)
    if not isinstance(research, bool) and research is not None:
        raise Invalid(422, "'research_use' must be true or false.")
    return {
        "kind": kind,
        "source": source,
        "venue": _text(body, "venue", MAX_VENUE, required=kind != "other"),
        "message": _text(body, "message", MAX_PATCH if kind == "patch" else MAX_MESSAGE, required=True),
        "evidence": _text(body, "evidence", MAX_EVIDENCE, required=False),
        "contact": _text(body, "contact", MAX_CONTACT, required=False),
        "consent": True,
        "research_use": research is True and kind == "experience",
    }


def _new_id() -> str:
    return "c-" + secrets.token_hex(6)


def _received(now: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))


async def _read_body(request: Request) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_BODY_BYTES:
        raise Invalid(413, "The submission is too large.")
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_BODY_BYTES:
            raise Invalid(413, "The submission is too large.")
        chunks.append(chunk)
    return b"".join(chunks)


def _is_json(request: Request) -> bool:
    return request.headers.get("content-type", "").split(";")[0].strip().lower() == "application/json"


async def handle(request: Request, limiter: ClientLimiter, store: Store, client_key: str) -> JSONResponse:
    now = time.time()
    root = contrib_dir()
    if root is None:
        return _error(503, "Contributions are not configured on this server.")
    if not _is_json(request):
        # What the site's form and the older copies of the skill send. The CORS
        # rules in main.py apply to it in full.
        return _error(415, "Send the contribution as JSON, with the header Content-Type: application/json.")
    try:
        raw = await _read_body(request)
        try:
            body = json.loads(raw or b"null")
        except (ValueError, RecursionError):
            raise Invalid(422, "The body is not valid JSON.") from None
        suspect = isinstance(body, dict) and bool(body.get(HONEYPOT))
        fields = validate(body)
    except Invalid as e:
        return _error(e.status, e.message)

    refusal = limiter.check(client_key, now)
    if refusal:
        return JSONResponse(status_code=429, content=refusal.as_json())
    record = {"id": _new_id(), "received": _received(now), **fields}
    try:
        problem = store.append(root, record, now, suspect=suspect)
    except OSError:
        return _error(503, "The contribution could not be saved. Please try again later.")
    if problem:
        # For a suspect one too: a 202 with a reference number for something
        # that was not kept would mislead the person it may have come from.
        return _error(503, problem)
    return JSONResponse(status_code=202, content={"id": record["id"], "received": record["received"]})
