"""A model that stops early, refuses, or no longer exists must be noticed
(BO-7, BO-8). No call leaves the machine: the SDK clients are replaced."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main  # noqa: E402
import model_status  # noqa: E402
import providers  # noqa: E402

anthropic = pytest.importorskip("anthropic")


# ---------- Why the model stopped ----------

def anthropic_provider(stop_reason, texts=("Some text.",), content=None):
    p = providers.AnthropicProvider("k", "claude-haiku-4-5", "claude-sonnet-5", 5.0, 0)

    class Stream:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return False

        @property
        async def text_stream(self):
            for t in texts:
                yield t

        async def get_final_message(self):
            return NS(stop_reason=stop_reason)

    async def create(**_):
        return NS(stop_reason=stop_reason, content=content or [])

    p._client = NS(messages=NS(stream=lambda **_: Stream(), create=create))
    return p


def gemini_provider(reason, texts=("Some text.",)):
    p = providers.GeminiProvider("k", "gemini-3.5-flash-lite", "gemini-3.5-flash-lite", 5.0, 0)

    def chunk(text, finish=None):
        return NS(text=text, candidates=[NS(finish_reason=NS(name=finish) if finish else None)])

    async def generate_content_stream(**_):
        async def go():
            for t in texts:
                yield chunk(t)
            yield chunk(None, reason)
        return go()

    async def generate_content(**_):
        return chunk("".join(texts), reason)

    p._client = NS(aio=NS(models=NS(generate_content_stream=generate_content_stream,
                                    generate_content=generate_content)))
    return p


async def collect(provider):
    return [t async for t in provider.stream("x")]


@pytest.mark.parametrize("make,reason,texts,code", [
    (anthropic_provider, "end_turn", ("a",), None),
    (anthropic_provider, "stop_sequence", ("a",), None),
    (anthropic_provider, "max_tokens", ("a",), "cut_off"),
    (anthropic_provider, "max_tokens", (), "cut_off"),
    (anthropic_provider, "model_context_window_exceeded", ("a",), "cut_off"),
    (anthropic_provider, "refusal", (), "empty"),
    (anthropic_provider, "refusal", ("a",), "cut_off"),
    (anthropic_provider, "end_turn", (), "empty"),
    (anthropic_provider, "end_turn", (" \n",), "empty"),
    (gemini_provider, "STOP", ("a",), None),
    (gemini_provider, None, ("a",), None),
    (gemini_provider, "MAX_TOKENS", ("a",), "cut_off"),
    (gemini_provider, "SAFETY", ("a",), "cut_off"),
    (gemini_provider, "SAFETY", (), "empty"),
    (gemini_provider, "STOP", (), "empty"),
])
def test_an_unfinished_answer_raises(make, reason, texts, code):
    if code is None:
        assert asyncio.run(collect(make(reason, texts))) == list(texts)
        return
    with pytest.raises(providers.ModelError) as e:
        asyncio.run(collect(make(reason, texts)))
    assert e.value.code == code


@pytest.mark.parametrize("reason,has_call,code", [
    ("tool_use", True, None), ("max_tokens", True, "cut_off"), ("end_turn", False, "empty"), ("refusal", False, "empty"),
])
def test_extraction_checks_the_stop_reason_too(reason, has_call, code):
    provider = anthropic_provider(reason, content=[NS(type="tool_use", input={"topics": []})] if has_call else [NS(type="text")])
    if code is None:
        assert asyncio.run(provider.extract("x", {})) == {"topics": []}
        return
    with pytest.raises(providers.ModelError) as e:
        asyncio.run(provider.extract("x", {}))
    assert e.value.code == code


def test_gemini_extraction_checks_its_finish_reason():
    assert asyncio.run(gemini_provider("STOP", ('{"a": 1}',)).extract("x", {})) == {"a": 1}
    with pytest.raises(providers.ModelError) as e:
        asyncio.run(gemini_provider("MAX_TOKENS", ('{"a": ',)).extract("x", {}))
    assert e.value.code == "cut_off"


# ---------- What a provider error means ----------

def api_error(status, kind, message="something about request 429401"):
    body = {"type": "error", "error": {"type": kind, "message": message}}
    response = httpx.Response(status, request=httpx.Request("POST", "https://example.invalid"), json=body)
    return anthropic.APIStatusError(message, response=response, body=body)


@pytest.mark.parametrize("status,kind,code", [
    (401, "authentication_error", "config"),
    (403, "permission_error", "config"),
    (404, "not_found_error", "config"),          # a retired model
    (402, "billing_error", "quota"),
    (429, "rate_limit_error", "quota"),
    (529, "overloaded_error", "overloaded"),
    (200, "overloaded_error", "overloaded"),     # in the middle of a stream
    (504, "timeout_error", "timeout"),
    (500, "api_error", "internal"),
    (400, "invalid_request_error", "internal"),
])
def test_anthropic_errors_by_status_and_type(status, kind, code):
    assert providers.classify(api_error(status, kind)) == code


def test_an_empty_balance_is_told_by_its_message():
    exc = api_error(400, "invalid_request_error", "Your credit balance is too low to access the API")
    assert providers.classify(exc) == "quota"


@pytest.mark.parametrize("status,kind,code", [
    (429, "RESOURCE_EXHAUSTED", "quota"), (404, "NOT_FOUND", "config"), (503, "UNAVAILABLE", "overloaded"),
    (504, "DEADLINE_EXCEEDED", "timeout"), (400, "INVALID_ARGUMENT", "config"),
])
def test_gemini_errors(status, kind, code):
    errors = pytest.importorskip("google.genai.errors")
    exc = errors.APIError(status, {"error": {"code": status, "status": kind, "message": "API key not valid"}})
    assert providers.classify(exc) == code


def test_network_errors():
    request = httpx.Request("POST", "https://example.invalid")
    assert providers.classify(anthropic.APITimeoutError(request=request)) == "timeout"
    assert providers.classify(anthropic.APIConnectionError(request=request)) == "unavailable"


# ---------- The probe ----------

class Probed:
    name, extraction_model, synthesis_model = "fake", "a", "b"

    def __init__(self, *results):
        self.results = list(results)

    async def check_models(self):
        result = self.results.pop(0)
        if result:
            raise result


@pytest.mark.parametrize("results,probe", [
    ([None], "ok"),
    ([TimeoutError(), None], "ok"),
    ([api_error(404, "not_found_error"), api_error(404, "not_found_error")], "failing"),
])
def test_probe(results, probe):
    status = model_status.ModelStatus()
    assert status.snapshot()["probe"] == "unknown"
    asyncio.run(model_status.probe_once(Probed(*results), status, retry_after=0))
    assert status.snapshot()["probe"] == probe


def test_the_probe_only_retrieves_the_two_configured_ids():
    asked = []

    async def retrieve(model):
        asked.append(model)

    p = providers.AnthropicProvider("k", "claude-haiku-4-5", "claude-sonnet-5", 5.0, 0)
    p._client = NS(models=NS(retrieve=retrieve))
    asyncio.run(p.check_models())

    async def get(*, model):
        asked.append(model)

    g = providers.GeminiProvider("k", "gemini-x", "gemini-x", 5.0, 0)
    g._client = NS(aio=NS(models=NS(get=get)))
    asyncio.run(g.check_models())
    assert asked == ["claude-haiku-4-5", "claude-sonnet-5", "gemini-x"]


def test_startup_warms_the_corpus_and_probes(monkeypatch):
    probed = Probed(None)
    monkeypatch.setenv("MODEL_PROBE", "on")
    monkeypatch.setattr(main, "PROVIDER", probed)
    monkeypatch.setattr(main, "MODEL_STATUS", model_status.ModelStatus())
    with TestClient(main.app) as client:
        for _ in range(50):
            if client.get("/api/health").json()["model"]["probe"] == "ok":
                break
    assert main.MODEL_STATUS.probe == "ok" and probed.results == []


def test_the_probe_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("MODEL_PROBE", "off")
    assert not model_status.probe_enabled()
    monkeypatch.setenv("MODEL_PROBE", "")
    assert model_status.probe_enabled()


# ---------- What is remembered ----------

def test_status_survives_a_restart_and_holds_no_text(tmp_path):
    path = tmp_path / "data" / "model_status.json"
    first = model_status.ModelStatus(path)
    first.succeeded("write", now=0)
    first.failed("write", "ZEBRA the text of an error", now=86_400)
    kept = model_status.ModelStatus(path).snapshot()
    assert kept == {"last_success": "1970-01-01T00:00:00Z", "last_failure": "1970-01-02T00:00:00Z",
                    "last_failure_code": "internal", "probe": "unknown"}
    path.write_text(json.dumps({"last_success": "ZEBRA", "last_failure": 5, "last_failure_code": "ZEBRA"}), encoding="utf-8")
    assert "ZEBRA" not in json.dumps(model_status.ModelStatus(path).snapshot())
    path.write_text("[1", encoding="utf-8")
    assert model_status.ModelStatus(path).snapshot()["last_success"] is None


def test_reading_a_paper_does_not_hide_a_dead_writing_model():
    status = model_status.ModelStatus()
    status.failed("write", "config", now=100)
    status.succeeded("extract", now=200)
    assert status.snapshot()["last_success"] is None
    status.succeeded("write", now=300)
    assert status.snapshot()["last_success"] == "1970-01-01T00:05:00Z"
    status.failed("extract", "timeout", now=400)
    status.succeeded("extract", now=500)
    assert status.snapshot()["last_success"] > status.snapshot()["last_failure"]


def test_health_reports_the_model_without_text():
    body = TestClient(main.app).get("/api/health").json()
    assert set(body["model"]) == {"last_success", "last_failure", "last_failure_code", "probe"}
    assert body["model"]["probe"] in ("ok", "failing", "unknown")
