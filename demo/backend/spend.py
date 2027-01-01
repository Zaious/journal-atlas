"""What the model calls cost this month, and the caps on it.

Every call adds the token counts the API returned, at list price, to a ledger
kept beside usage.json. The page's "searches left" and the refusals below read
the same ledger, so they cannot disagree. A call that failed without producing
anything costs nothing and adds nothing; a call that was cut off before the API
said what it used adds an estimate.

A search is let in only when the most it can cost still fits (RESERVE), counting
those still running, and that amount is reserved in the same step, so the cap is
not passed by the last ones. How many are running is saved too: a search that a
crash cut off is counted at its full reserve after the restart, because nobody
will say what it used. One day may use
at most DAY_SHARES times an even share of what the month has left: a busy day
cannot end the month, and a quiet one is not wasted.

The number of searches left is what remains divided by what a search has cost on
average. That average moves, so the page is given the lowest number reached this
month: one that went up after a search would look like a fault.

The ledger holds amounts, never who searched or for what. It counts what this
app spends, not what the key spends elsewhere: set a limit at the provider too.
Only Anthropic calls are priced; with another provider the ledger is off.
"""

from __future__ import annotations

import calendar
import json
import os
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import usage

# US$ per million tokens, https://platform.claude.com/docs/en/about-claude/pricing
# (read 2026-12-23): input, five-minute cache write, cache read, output.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),
    "claude-haiku-4-5": (1.00, 1.25, 0.10, 5.00),
    "claude-sonnet-5-6": (2.00, 2.50, 0.10, 10.00),
    "claude-sonnet-5-5": (2.00, 2.50, 0.10, 10.00),
    "claude-sonnet-5": (2.00, 2.50, 0.20, 10.00),
}
# Claude Haiku 5.5 costs five times as much when the prompt is longer than this.
LONG_PROMPT = {"claude-haiku-5-5": (100_000, 5)}
# A model that is not in the table is counted at a high price, never at none.
UNKNOWN = (10.00, 12.50, 1.00, 50.00)

RESERVE = 0.40        # above the most one search costs: about 60,000 tokens in and 2,048 out for a usual
                      # one, up to three times as many in when the pasted text is in a rarer script
FIRST_GUESS = 0.08    # a recommendation, until some have been measured; the first one cost 0.077
DAY_SHARES = 3
HOLD_SECONDS = 600    # a search that never reported its end


def cost(model: str, used) -> float:
    fresh, written, read, out = (getattr(used, name, None) or 0 for name in (
        "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    prices = PRICES.get(model, UNKNOWN)
    limit, factor = LONG_PROMPT.get(model, (None, 1))
    if limit is None or fresh + written + read <= limit:
        factor = 1
    return factor * sum(n * p for n, p in zip((fresh, written, read, out), prices)) / 1_000_000


def estimate(prompt: str, written: str = "") -> SimpleNamespace:
    """Token counts for a call that never said what it used, on the high side.
    From bytes: a letter of English is one, a Chinese character three, and a
    character of a rarer script up to four, which can be more than one token."""
    return SimpleNamespace(input_tokens=len(prompt.encode("utf-8", "replace")) // 3,
                           output_tokens=len(written.encode("utf-8", "replace")) // 2)


@dataclass
class Refusal:
    code: str
    text: str
    wait_seconds: float

    def as_json(self) -> dict:
        return {"code": self.code, "message": self.text, "retry_after_minutes": max(1, int(self.wait_seconds // 60) + 1)}


def budget_env(name: str, default: float) -> float:
    try:
        return max(0.0, float(os.environ.get(name) or default))
    except ValueError:
        print(f"warning: {name} is not a number; using {default}", file=sys.stderr)
        return default


def default_path(name: str) -> Path | None:
    path = usage.default_path()
    return path.with_name(name) if path else None


class Ledger:
    """One month's spending against one cap. A cap of 0 means no cap."""

    def __init__(self, cap: float, path: Path | str | None = None, reserve: float = RESERVE,
                 first_guess: float = FIRST_GUESS) -> None:
        self.cap, self.reserve = cap, reserve
        self._path = Path(path) if path else None
        self._lock = threading.Lock()
        self._holds: dict[int, float] = {}
        self._next = self._saved_holds = 0
        self._state = {"month": "", "usd": 0.0, "day": "", "day_usd": 0.0,
                       "per_search": first_guess, "least_left": None, "cap": cap}
        self._load()

    def _load(self) -> None:
        if not self._path:
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            for key, kind in {"month": str, "day": str, "usd": (int, float), "day_usd": (int, float)}.items():
                if not isinstance(raw[key], kind) or (kind is not str and not raw[key] >= 0):
                    raise ValueError(key)
                self._state[key] = raw[key]
            held = raw.get("held", 0)  # a file from before 2026-12-25 has none
            if type(held) is not int or held < 0:
                raise ValueError("held")
            # Only for the number on the page; a file from before they existed has none.
            if isinstance(raw.get("per_search"), (int, float)) and raw["per_search"] > 0:
                self._state["per_search"] = raw["per_search"]
            if isinstance(raw.get("least_left"), int) and raw.get("cap") == self.cap:
                self._state["least_left"] = raw["least_left"]
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError) as exc:
            # The amount spent is unknown, so nothing more is spent this month.
            print(f"warning: {self._path.name} cannot be read ({type(exc).__name__}); "
                  "searches stay off until it is repaired or removed", file=sys.stderr)
            now = time.time()
            self._state.update(month=time.strftime("%Y-%m", time.gmtime(now)), usd=float(self.cap))
            self._path = None  # leave the damaged file for a person to look at
            return
        # The searches that were running when the process ended.
        for key in ("usd", "day_usd"):
            self._state[key] += held * self.reserve

    def _save(self) -> None:
        if not self._path:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_suffix(".tmp")
            tmp.write_text(json.dumps({**self._state, "held": len(self._holds)}), encoding="utf-8")
            os.replace(tmp, self._path)
            self._saved_holds = len(self._holds)
        except OSError as exc:
            print(f"warning: {self._path.name} was not saved: {type(exc).__name__}", file=sys.stderr)

    def _roll(self, now: float) -> None:
        day = time.strftime("%Y-%m-%d", time.gmtime(now))
        if day[:7] != self._state["month"]:
            self._state.update(month=day[:7], usd=0.0, least_left=None)
        if day != self._state["day"]:
            self._state.update(day=day, day_usd=0.0)
        self._holds = {k: t for k, t in self._holds.items() if t > now - HOLD_SECONDS}

    def _closed(self, now: float) -> str | None:
        """"month" or "day" when no further search fits, else None."""
        self._roll(now)
        if not self.cap:
            return None
        s, held = self._state, len(self._holds) * self.reserve
        if s["usd"] + held + self.reserve > self.cap:
            return "month"
        t = time.gmtime(now)
        days_left = calendar.monthrange(t.tm_year, t.tm_mon)[1] - t.tm_mday + 1
        today = (self.cap - (s["usd"] - s["day_usd"])) * DAY_SHARES / days_left
        return "day" if s["day_usd"] + held + self.reserve > max(today, self.reserve) else None

    def refusal(self, now: float | None = None) -> Refusal | None:
        """Why no further search fits, or None. It reserves nothing."""
        now = time.time() if now is None else now
        with self._lock:
            return self._refusal(now)

    def _refusal(self, now: float) -> Refusal | None:
        closed = self._closed(now)
        if closed == "month":
            t = time.gmtime(now)
            end = calendar.timegm((t.tm_year + t.tm_mon // 12, t.tm_mon % 12 + 1, 1, 0, 0, 0))
            return Refusal("budget_month", "This month's free searches are used up. They come back on the 1st. "
                           "The skill runs the same search in your own AI, with no such limit.", end - now)
        if closed == "day":
            return Refusal("budget_day", "Today's share of the free searches is used up. More open at 00:00 UTC. "
                           "The skill runs the same search in your own AI, with no such limit.", 86_400 - now % 86_400)
        return None

    def reserve_one(self, now: float | None = None) -> int | Refusal:
        """Check that one more search fits and set its amount aside, in one step:
        a token for release(), or why it does not fit."""
        now = time.time() if now is None else now
        with self._lock:
            refusal = self._refusal(now)
            if refusal is not None:
                return refusal
            self._next += 1
            self._holds[self._next] = now
            return self._next

    def save_holds(self) -> None:
        """Before the first call of a search, so that a crash does not lose it.
        Not in reserve_one(): a visitor over their own limit needs no write."""
        with self._lock:
            if self._saved_holds != len(self._holds):
                self._save()

    def release(self, token: int) -> None:
        with self._lock:
            self._holds.pop(token, None)
            if self._saved_holds != len(self._holds):
                self._save()

    def add(self, usd: float, now: float | None = None) -> None:
        with self._lock:
            self._roll(time.time() if now is None else now)
            self._state["usd"] += usd
            self._state["day_usd"] += usd
            self._save()

    def learn(self, usd: float) -> None:
        """The cost of one finished search, for the number of searches left."""
        with self._lock:
            self._state["per_search"] += (usd - self._state["per_search"]) * 0.1
            self._save()

    def snapshot(self, now: float | None = None) -> dict | None:
        """For the page: no amounts. None when there is no cap."""
        if not self.cap:
            return None
        now = time.time() if now is None else now
        with self._lock:
            closed = self._closed(now)
            left = max(0.0, self.cap - self._state["usd"])
            count, least = int(left / max(self._state["per_search"], 1e-6)), self._state["least_left"]
            if least is None or count < least:
                self._state["least_left"] = least = count
                self._save()
            t = time.gmtime(now)
            return {
                "state": closed or "open",
                "left": 0 if closed == "month" else least,
                "left_share": round(left / self.cap, 3),
                "resets": f"{t.tm_year + t.tm_mon // 12}-{t.tm_mon % 12 + 1:02d}-01",
            }


class Tab:
    """A provider for one search: what it uses goes into the ledger. `token` is
    what reserve_one() gave; close() gives that amount back."""

    def __init__(self, provider, ledger: Ledger, token: int | None = None) -> None:
        self._provider, self._ledger, self.usd = provider, ledger, 0.0
        # Only a provider that reports what it used is asked to.
        self._meter = {"meter": self._add} if getattr(provider, "metered", False) else {}
        self._token = token
        self.reads = getattr(provider, "reads", 1)
        if token is not None:
            ledger.save_holds()

    def _add(self, model: str, used) -> None:
        usd = cost(model, used)
        self.usd += usd
        self._ledger.add(usd)

    async def extract(self, prompt: str, schema: dict) -> dict:
        return await self._provider.extract(prompt, schema, **self._meter)

    async def consider(self, prompt: str, schema: dict) -> dict:
        return await self._provider.consider(prompt, schema, **self._meter)

    def stream(self, prompt: str):
        return self._provider.stream(prompt, **self._meter)

    def close(self, finished_search: bool = False) -> None:
        if self._token is not None:
            self._ledger.release(self._token)
            self._token = None
            if finished_search and self.usd:
                self._ledger.learn(self.usd)
