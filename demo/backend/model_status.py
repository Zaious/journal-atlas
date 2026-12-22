"""When the models last worked, when they last failed, and whether they exist.

A key being set says nothing about whether the model behind it answers: a
retired model id, a used-up balance or a revoked key all passed every health
check (audit of 2026-12-22, BO-8). Two signals are kept:

* the last success and the last failure of a real request, with the failure's
  code and never its text;
* a probe, once a day and at startup, that asks the provider for the two
  configured model ids. It runs no model and costs nothing, so it finds a
  retired model or a dead key on a day when nobody used the demo. It cannot see
  an empty balance; only a real request can.

Kept in `model_status.json` beside usage.json so a restart does not wipe a
failure. Without a path it is in memory only.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

import providers
import usage

CODES = ("quota", "config", "overloaded", "timeout", "empty", "cut_off", "internal", "unavailable")
STAGES = ("extract", "write")

PROBE_EVERY = 86_400
PROBE_AGAIN_AFTER_FAILURE = 3_600
PROBE_RETRY = 60          # one bad minute at the provider is not a finding
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")


def _iso(now: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))


def default_path() -> Path | None:
    path = usage.default_path()
    return path.with_name("model_status.json") if path else None


class ModelStatus:
    def __init__(self, path: Path | str | None = None) -> None:
        self._path = Path(path) if path else None
        self._lock = threading.Lock()
        self._state = {"last_success": None, "last_failure": None,
                       "last_failure_code": None, "failed_stage": None}
        self.probe = "unknown"
        self._load()

    def _load(self) -> None:
        if not self._path:
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(raw, dict):
            return
        for key in ("last_success", "last_failure"):
            if isinstance(raw.get(key), str) and _ISO.fullmatch(raw[key]):
                self._state[key] = raw[key]
        if raw.get("last_failure_code") in CODES:
            self._state["last_failure_code"] = raw["last_failure_code"]
        if raw.get("failed_stage") in STAGES:
            self._state["failed_stage"] = raw["failed_stage"]

    def _save(self) -> None:
        if not self._path:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._state), encoding="utf-8")
            os.replace(tmp, self._path)
        except OSError:
            pass

    def succeeded(self, stage: str, now: float | None = None) -> None:
        """`stage` is "extract" or "write". The two can be different models, so
        reading a paper does not clear a failure to write a recommendation."""
        now = time.time() if now is None else now
        with self._lock:
            if stage == "extract" and self._state["failed_stage"] == "write":
                return
            self._state["last_success"] = _iso(now)
            self._state["failed_stage"] = None
            self._save()

    def failed(self, stage: str, code: str, now: float | None = None) -> None:
        now = time.time() if now is None else now
        with self._lock:
            self._state.update(last_failure=_iso(now), failed_stage=stage,
                               last_failure_code=code if code in CODES else "internal")
            self._save()

    def snapshot(self) -> dict:
        with self._lock:
            return {k: self._state[k] for k in ("last_success", "last_failure", "last_failure_code")} | {
                "probe": self.probe}


async def probe_once(provider, status: ModelStatus, retry_after: float = PROBE_RETRY) -> bool:
    """Set `status.probe`. Asks a second time before calling it a failure."""
    for attempt in (1, 2):
        try:
            await provider.check_models()
            status.probe = "ok"
            return True
        except Exception as exc:
            code = providers.classify(exc)
            print(f"model probe {attempt}/2 failed: {code} ({type(exc).__name__})", file=sys.stderr)
            if attempt == 1:
                await asyncio.sleep(retry_after)
    status.probe = "failing"
    return False


async def probe_forever(provider, status: ModelStatus) -> None:
    while True:
        ok = await probe_once(provider, status)
        await asyncio.sleep(PROBE_EVERY if ok else PROBE_AGAIN_AFTER_FAILURE)


def probe_enabled() -> bool:
    """MODEL_PROBE=off keeps a local or test run from calling the provider."""
    return (os.environ.get("MODEL_PROBE") or "on").strip().lower() not in ("off", "0", "false", "no")
