"""The monthly spending ledger: what a call costs, when searches stop, and that
an amount spent is never lost or counted twice."""

from __future__ import annotations

import asyncio
import calendar
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))

import main  # noqa: E402
import providers  # noqa: E402
import spend  # noqa: E402
from test_events import COMPLETE, FOLLOWUP, Fake, fresh, recommend  # noqa: E402, F401

JAN_1 = calendar.timegm((2027, 1, 1, 0, 0, 0))
DAY = 86_400


def used(fresh_=0, written=0, read=0, out=0):
    return SimpleNamespace(input_tokens=fresh_, cache_creation_input_tokens=written,
                           cache_read_input_tokens=read, output_tokens=out)


class Metered(Fake):
    """Reports 40,000 tokens in and 1,000 out for the text, and little for the reading."""
    metered = True
    extraction_model, synthesis_model = "claude-haiku-5-5", "claude-sonnet-5-5"

    async def extract(self, prompt, schema, meter=None):
        answer = await super().extract(prompt, schema)
        meter(self.extraction_model, used(10_000, out=500))
        return answer

    async def stream(self, prompt, meter=None):
        async for text in super().stream(prompt):
            yield text
        meter(self.synthesis_model, used(40_000, out=1_000))


SEARCH = 0.00125 + 0.09


def test_cost_is_the_reported_tokens_at_list_price():
    million = 1_000_000
    assert spend.cost("claude-sonnet-5-5", used(million, million, million, million)) == pytest.approx(14.6)
    assert spend.cost("claude-haiku-5-5", used(100_000, out=1000)) == pytest.approx(0.0105)
    # Longer than 100,000 tokens, cached ones included: five times as much.
    assert spend.cost("claude-haiku-5-5", used(50_000, read=60_000)) == pytest.approx(0.028)
    assert spend.cost("a-model-nobody-priced", used(million)) == 10
    assert spend.cost("claude-sonnet-5-5", SimpleNamespace(input_tokens=None)) == 0


def test_searches_stop_before_the_cap_and_come_back_the_next_month():
    ledger = spend.Ledger(10)
    ledger.add(9.75, JAN_1 + 30 * DAY)
    assert ledger.refusal(JAN_1 + 30 * DAY) is None
    token = ledger.hold(JAN_1 + 30 * DAY)
    # One is running and may cost 0.20: another does not fit.
    refusal = ledger.refusal(JAN_1 + 30 * DAY)
    assert refusal.code == "budget_month" and refusal.as_json()["retry_after_minutes"] == 1441
    ledger.release(token)
    assert ledger.refusal(JAN_1 + 30 * DAY) is None
    ledger.add(0.1, JAN_1 + 30 * DAY)
    assert ledger.snapshot(JAN_1 + 30 * DAY)["left"] == 0
    assert ledger.refusal(JAN_1 + 31 * DAY) is None
    assert ledger.snapshot(JAN_1 + 31 * DAY)["left_share"] == 1


def test_no_run_of_searches_passes_the_cap():
    ledger = spend.Ledger(5)
    total = searches = 0
    for day in range(31):
        while ledger.refusal(JAN_1 + day * DAY) is None:
            ledger.add(0.14, JAN_1 + day * DAY)
            total, searches = total + 0.14, searches + 1
    assert 4.6 < total <= 5


def test_one_busy_day_cannot_use_up_the_month():
    ledger = spend.Ledger(100)
    while ledger.refusal(JAN_1) is None:
        ledger.add(0.1, JAN_1)
    assert ledger.refusal(JAN_1).code == "budget_day"
    snap = ledger.snapshot(JAN_1)
    assert snap["state"] == "day" and snap["left_share"] > 0.9 and snap["resets"] == "2027-02-01"
    assert ledger.refusal(JAN_1 + DAY) is None


def test_december_resets_in_january():
    assert spend.Ledger(1).snapshot(JAN_1 - DAY)["resets"] == "2027-01-01"


def test_a_search_that_never_ended_gives_its_place_back():
    ledger = spend.Ledger(0.2)
    ledger.hold(JAN_1)
    assert ledger.refusal(JAN_1).code == "budget_month"
    assert ledger.refusal(JAN_1 + spend.HOLD_SECONDS + 1) is None


def test_no_cap():
    ledger = spend.Ledger(0)
    ledger.add(1000)
    assert ledger.refusal() is None and ledger.snapshot() is None


def test_the_ledger_survives_a_restart_and_holds_only_amounts(tmp_path):
    path = tmp_path / "spend.json"
    spend.Ledger(10, path).add(1.5, JAN_1)
    assert set(json.loads(path.read_text())) == {"month", "usd", "day", "day_usd", "per_search", "least_left", "cap"}
    assert spend.Ledger(10, path).snapshot(JAN_1)["left_share"] == 0.85


@pytest.mark.parametrize("text", ["", "[]", '{"month": "2027-01"}',
                                  '{"month":"2027-01","usd":-5,"day":"","day_usd":0,"average":1}'])
def test_a_damaged_ledger_stops_spending_and_is_left_alone(tmp_path, text):
    path = tmp_path / "spend.json"
    path.write_text(text)
    ledger = spend.Ledger(10, path)
    assert ledger.refusal().code == "budget_month"
    ledger.add(1)
    assert path.read_text() == text


def test_the_number_left_never_goes_up_within_a_month(tmp_path):
    path = tmp_path / "spend.json"
    ledger = spend.Ledger(100, path, first_guess=0.11)
    seen = [ledger.snapshot(JAN_1)["left"]]
    for _ in range(40):  # searches much cheaper than the guess
        ledger.add(0.02, JAN_1)
        ledger.learn(0.02)
        seen.append(ledger.snapshot(JAN_1)["left"])
    assert seen == sorted(seen, reverse=True) and seen[0] == 909
    # Not after a restart either; the next month starts from what was measured.
    assert spend.Ledger(100, path).snapshot(JAN_1)["left"] == seen[-1]
    assert spend.Ledger(100, path).snapshot(JAN_1 + 31 * DAY)["left"] > 909
    # A cap that was changed is a new count.
    assert spend.Ledger(200, path).snapshot(JAN_1)["left"] > 909


def test_the_number_left_does_fall_as_money_is_spent():
    ledger = spend.Ledger(100)
    before = ledger.snapshot(JAN_1)["left"]
    ledger.add(1, JAN_1)
    assert ledger.snapshot(JAN_1)["left"] < before


def test_searches_still_running_do_not_leave_the_number_at_zero():
    ledger = spend.Ledger(1)
    holds = [ledger.hold(JAN_1) for _ in range(5)]
    assert ledger.snapshot(JAN_1)["left"] == 0
    for token in holds:
        ledger.release(token)
    assert ledger.snapshot(JAN_1)["left"] == int(1 / spend.FIRST_GUESS)


def test_a_ledger_from_before_keeps_its_amounts_and_drops_its_average(tmp_path):
    path = tmp_path / "spend.json"
    path.write_text('{"month": "2027-01", "usd": 0.5, "day": "2027-01-01", "day_usd": 0.25, "average": 0.1067}')
    ledger = spend.Ledger(100, path)
    assert (ledger._state["usd"], ledger._state["day_usd"]) == (0.5, 0.25)
    assert ledger.snapshot(JAN_1)["left"] == int(99.5 / spend.FIRST_GUESS)
    assert json.loads(path.read_text())["usd"] == 0.5


def test_a_budget_that_is_not_a_number_keeps_the_default(monkeypatch):
    monkeypatch.setenv("MONTHLY_BUDGET_USD", "a lot")
    assert spend.budget_env("MONTHLY_BUDGET_USD", 100) == 100
    monkeypatch.setenv("MONTHLY_BUDGET_USD", "")
    assert spend.budget_env("MONTHLY_BUDGET_USD", 100) == 100
    monkeypatch.setenv("MONTHLY_BUDGET_USD", "40")
    assert spend.budget_env("MONTHLY_BUDGET_USD", 100) == 40


# ---------- Wired into the API ----------

def test_a_search_and_a_follow_up_are_paid_from_the_same_ledger(monkeypatch):
    recommend(monkeypatch, Metered())
    assert main.LEDGER._state["usd"] == pytest.approx(SEARCH)
    assert main.LEDGER._state["per_search"] == pytest.approx(spend.FIRST_GUESS + (SEARCH - spend.FIRST_GUESS) * 0.1)
    TestClient(main.app).post("/api/followup", json=FOLLOWUP)
    assert main.LEDGER._state["usd"] == pytest.approx(SEARCH + 0.09)
    assert not main.LEDGER._holds


def test_a_call_that_was_refused_costs_nothing(monkeypatch):
    recommend(monkeypatch, Metered(extract_error=RuntimeError("no")))
    assert main.LEDGER._state["usd"] == 0 and not main.LEDGER._holds


def test_when_the_month_is_used_up_nothing_is_sent_and_no_turn_is_lost(monkeypatch):
    main.LEDGER.add(100)
    monkeypatch.setattr(main, "PROVIDER", Metered(extract_error=AssertionError("called")))
    monkeypatch.setattr(main, "CALLS_PROVIDER", None)
    client = TestClient(main.app)
    for path, body in (("/api/recommend", {"paper_description": "x"}), ("/api/followup", FOLLOWUP),
                       ("/api/calls", {"query": "x"})):
        res = client.post(path, json=body)
        assert (res.status_code, res.json()["code"]) == (429, "budget_month")
    assert main.LIMITER.snapshot()["global_used_today"] == 0
    budget = client.get("/api/health").json()["budget"]
    assert budget["search"]["state"] == "month" and "usd" not in json.dumps(budget)


def test_two_keys_have_two_ledgers_and_neither_stops_the_other(monkeypatch):
    reading = {"labels": [], "title_words": [], "kinds": [], "deadline_from": None, "deadline_to": None}
    monkeypatch.setattr(main, "PROVIDER", Metered())
    monkeypatch.setattr(main, "CALLS_PROVIDER", Metered(reading))
    client = TestClient(main.app)
    main.LEDGER.add(100)
    assert client.post("/api/calls", json={"query": "x"}).status_code == 200
    assert main.CALLS_LEDGER._state["usd"] == pytest.approx(0.00125)
    main.CALLS_LEDGER.add(10)
    monkeypatch.setattr(main, "LEDGER", spend.Ledger(100))
    assert client.post("/api/calls", json={"query": "x"}).json()["code"] == "budget_month"
    assert client.post("/api/recommend", json={"paper_description": "x"}).status_code == 200


def test_without_its_own_key_the_calls_search_pays_from_the_shared_ledger(monkeypatch):
    reading = {"labels": [], "title_words": [], "kinds": [], "deadline_from": None, "deadline_to": None}
    monkeypatch.setattr(main, "PROVIDER", Metered(reading))
    monkeypatch.setattr(main, "CALLS_PROVIDER", None)
    TestClient(main.app).post("/api/calls", json={"query": "x"})
    assert main.LEDGER._state["usd"] == pytest.approx(0.00125) and main.CALLS_LEDGER._state["usd"] == 0
    # A cheap calls search does not change what a recommendation is expected to cost.
    assert main.LEDGER._state["per_search"] == spend.FIRST_GUESS


def test_a_provider_that_reports_no_usage_has_no_meter(monkeypatch):
    main.LEDGER.add(100)
    recommend(monkeypatch, Fake())
    assert TestClient(main.app).get("/api/health").json()["budget"]["search"] is None


# ---------- What the Anthropic provider reports ----------

class Stream:
    def __init__(self, chunks, error=None):
        self.chunks, self.error = chunks, error

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    @property
    def text_stream(self):
        async def texts():
            for chunk in self.chunks:
                yield chunk
            if self.error:
                raise self.error
        return texts()

    async def get_final_message(self):
        return SimpleNamespace(usage=used(5, out=7), stop_reason="end_turn")


def provider_with(**messages):
    provider = providers.AnthropicProvider("test", "claude-haiku-5-5", "claude-sonnet-5-5", 5, 0)
    provider._client = SimpleNamespace(messages=SimpleNamespace(**messages))
    return provider


def test_the_stream_reports_its_usage_and_an_estimate_when_it_is_left():
    async def run(take):
        seen, chunks = [], provider_with(stream=lambda **_: Stream(["one", "two"])).stream(
            "p" * 3000, meter=lambda model, u: seen.append((model, u.input_tokens, u.output_tokens)))
        for _ in range(take):
            await anext(chunks, None)
        await chunks.aclose()
        return seen
    assert asyncio.run(run(3)) == [("claude-sonnet-5-5", 5, 7)]
    assert asyncio.run(run(1)) == [("claude-sonnet-5-5", 1000, 1)]


def test_a_stream_the_api_turned_away_reports_nothing():
    import anthropic
    import httpx
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    error = anthropic.RateLimitError("429", body=None, response=httpx.Response(429, request=request))

    async def run(chunks):
        seen = []
        with pytest.raises(anthropic.RateLimitError):
            async for _ in provider_with(stream=lambda **_: Stream(chunks, error)).stream(
                    "p" * 300, meter=lambda _model, u: seen.append(u.input_tokens)):
                pass
        return seen
    assert asyncio.run(run([])) == []
    assert asyncio.run(run(["begun"])) == [100]
