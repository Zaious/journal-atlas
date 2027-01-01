"""Anonymous daily totals of how the demo is used.

Decided by the maintainer on 2026-11-23 (docs/status/SITE_SPEC.md, decision 4):
the site collects no visitor data and loads no third-party script, but the
maintainer may learn *whether the demo is used and where it comes up empty*.
That is all this module records, and it is deliberately narrow:

* A UTC date, how many searches started, and how each ended (a fixed set of
  words, see OUTCOMES).
* For searches that reached a ranking: the field directory of the best match
  (``psychology``, ``philosophy`` ...), which is one of about a dozen values the
  corpus itself defines, never free text.
* Which of the page's starting points was chosen (see STARTS).
* How many follow-up questions were asked, and how many were refused by a limit.
* For assistants that connect over MCP (mcp_server.py): how often each tool
  answered and how often it did not. Never what was asked.

It never sees an address, a header, a user agent, or any part of what was
pasted. The totals are written to one small JSON file (``usage.json`` next to
the service's data directory, see ``default_path``) after each change, so a
deploy or restart does not wipe them; the backend is redeployed several times a
day, and in memory alone nothing ever accumulated (maintainer, 2026-12-19). The
file holds exactly what ``/api/usage`` serves and nothing else; on load every
value is checked against the same closed sets, so a hand-edited or damaged file
cannot put text into the public output. Without a path the counter stays in
memory, which is what the tests and a local run use.

The one signal that matters for the maintainer is ``no_candidates`` plus a top
field that is thin: that is where people ask and the corpus has nothing to say.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections import Counter
from pathlib import Path

# A closed set, so an unexpected string can never be used to smuggle text in.
OUTCOMES = (
    "completed",      # parsed, ranked, recommendation written
    "clarified",      # stopped to ask one clarifying question
    "no_candidates",  # no entry passed the hard constraints
    "error",          # a provider or screening failure
    "refused",        # turned away by the rate or daily limit
    "abandoned",      # the visitor left before the stream ended
)

# What the visitor said they start from.
STARTS = ("paper", "direction", "calls")

# The tools of mcp_server.py, and whether a request to one got an answer.
TOOLS = ("find_topic_names", "match_venues", "filter_venues", "find_calls", "search", "fetch")

KEEP_DAYS = 30
_FIELD_MAX_LEN = 40


def _day(now: float) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now))


def default_path() -> Path | None:
    """Where the totals live on the server.

    ``USAGE_FILE`` if set; otherwise ``usage.json`` beside the service's
    ``APP_DB`` (the service's data directory, which deploys never overwrite);
    otherwise None, meaning memory only.
    """
    explicit = os.environ.get("USAGE_FILE")
    if explicit:
        return Path(explicit)
    db = os.environ.get("APP_DB")
    if db:
        return Path(db).parent / "usage.json"
    return None


def _valid_day(key: object) -> bool:
    return (isinstance(key, str) and len(key) == 10
            and time.strptime(key, "%Y-%m-%d") is not None)


def _closed_name(name: object) -> bool:
    """A corpus directory name such as "psychology" or "conferences/data-mining"."""
    return (isinstance(name, str) and len(name) <= _FIELD_MAX_LEN
            and re.fullmatch(r"[a-z0-9]+(?:[-_/][a-z0-9]+)*", name) is not None)


def _table(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _count(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


class UsageCounter:
    def __init__(self, path: Path | str | None = None) -> None:
        self._days: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._since = time.time()
        self._path = Path(path) if path else None
        if self._path:
            self._load()

    def _load(self) -> None:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        except (OSError, ValueError):
            # A damaged file must not stop the API; start over beside it.
            return
        if not isinstance(raw, dict):
            return
        since = raw.get("since")
        if isinstance(since, (int, float)) and 0 < since <= time.time():
            self._since = float(since)
        for key, b in _table(raw.get("days")).items():
            try:
                if not _valid_day(key) or not isinstance(b, dict):
                    continue
            except ValueError:
                continue
            outcomes = Counter({o: _count(_table(b.get("outcomes")).get(o)) for o in OUTCOMES})
            fields = Counter()
            for name, n in _table(b.get("top_field")).items():
                if _closed_name(name):
                    fields[name] = _count(n)
            starts = Counter({s: _count(_table(b.get("starts")).get(s)) for s in STARTS})
            self._days[key] = {"outcomes": +outcomes, "top_field": +fields, "starts": +starts,
                               "followups": _count(b.get("followups")),
                               "followups_refused": _count(b.get("followups_refused")),
                               "tools": +Counter({(t, ok): _count(_table(_table(b.get("tools")).get(t)).get(ok))
                                                  for t in TOOLS for ok in ("answered", "failed")})}
        self._prune(time.time())

    def _prune(self, now: float) -> None:
        """Drop every day more than KEEP_DAYS calendar days old, today included
        in the count. By date: counting rows kept a quiet month's days for
        much longer than the privacy page says."""
        oldest = _day(now - (KEEP_DAYS - 1) * 86400)
        for old in [d for d in self._days if d < oldest]:
            del self._days[old]

    def _save(self) -> None:
        """Write the totals atomically. Called with the lock held."""
        if not self._path:
            return
        data = {
            "since": self._since,
            "days": {k: {"outcomes": dict(b["outcomes"]), "top_field": dict(b["top_field"]),
                         "starts": dict(b["starts"]),
                         "followups": b["followups"],
                         "followups_refused": b["followups_refused"],
                         "tools": self._tools(b)} for k, b in self._days.items()},
        }
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, sort_keys=True), encoding="utf-8")
            os.replace(tmp, self._path)
        except OSError:
            # Counting must never break a search; the next change tries again.
            pass

    @staticmethod
    def _tools(bucket: dict) -> dict:
        return {t: {ok: bucket["tools"][t, ok] for ok in ("answered", "failed")}
                for t in TOOLS if bucket["tools"][t, "answered"] or bucket["tools"][t, "failed"]}

    def _bucket(self, now: float) -> dict:
        day = _day(now)
        bucket = self._days.get(day)
        if bucket is None:
            bucket = {"outcomes": Counter(), "top_field": Counter(), "starts": Counter(), "followups": 0,
                      "followups_refused": 0, "tools": Counter()}
            self._days[day] = bucket
            self._prune(now)
        return bucket

    def record(self, outcome: str, top_field: str | None = None, now: float | None = None,
               start: str = "paper") -> None:
        if outcome not in OUTCOMES:
            raise ValueError(f"unknown outcome {outcome!r}")
        if start not in STARTS:
            raise ValueError("unknown starting point")
        now = time.time() if now is None else now
        with self._lock:
            bucket = self._bucket(now)
            bucket["outcomes"][outcome] += 1
            bucket["starts"][start] += 1
            if top_field and len(top_field) <= _FIELD_MAX_LEN:
                bucket["top_field"][top_field] += 1
            self._save()

    def record_followup(self, now: float | None = None, refused: bool = False) -> None:
        """One follow-up asked, or one turned away by a limit. The second is
        not a search and not a follow-up either."""
        now = time.time() if now is None else now
        with self._lock:
            self._bucket(now)["followups_refused" if refused else "followups"] += 1
            self._save()

    def record_tool(self, tool: str, answered: bool, now: float | None = None) -> None:
        if tool not in TOOLS:
            raise ValueError("unknown tool")
        now = time.time() if now is None else now
        with self._lock:
            self._bucket(now)["tools"][tool, "answered" if answered else "failed"] += 1
            self._save()

    def snapshot(self, days: int = 14, now: float | None = None) -> dict:
        with self._lock:
            self._prune(time.time() if now is None else now)
            keys = sorted(self._days)[-days:]
            rows = []
            for key in keys:
                b = self._days[key]
                rows.append({
                    "date": key,
                    "searches": sum(b["outcomes"].values()),
                    "outcomes": {o: b["outcomes"].get(o, 0) for o in OUTCOMES},
                    "top_field": dict(b["top_field"].most_common()),
                    # Counted since 2026-12-23: earlier days show zeros.
                    "starts": {s: b["starts"].get(s, 0) for s in STARTS},
                    "followups": b["followups"],
                    "followups_refused": b["followups_refused"],
                    # Only the tools that were used.
                    "tools": self._tools(b),
                })
            return {
                "days": rows,
                "since": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self._since)),
                "note": ("Anonymous daily totals, saved to a file on the server so "
                         "they survive restarts: no address, no text, no identifier. "
                         "Counting began at 'since', so the first day can be partial."
                         if self._path else
                         "Anonymous totals kept in memory: no address, no text, no "
                         "identifier. They restart from zero when the server restarts, "
                         "so a day can be partial."),
            }
