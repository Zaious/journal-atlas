"""Anonymous usage totals: what they count, and what they must never hold.

Decision 4 of docs/status/SITE_SPEC.md lets the maintainer see whether the demo
is used, on the condition that nothing identifying or free-form is kept. These
tests are the condition: a closed set of outcomes, a closed set of field names,
and a full run that proves the pasted text and the client address do not end up
in what `/api/usage` serves.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main  # noqa: E402
import ratelimit  # noqa: E402
import usage  # noqa: E402

TODAY = usage._day(time.time())
SECRET_TEXT = "ZEBRA-MANUSCRIPT-9431 an autoethnography of embodied cognition in design teams"


def test_unknown_outcomes_are_refused_so_text_cannot_be_smuggled_in():
    counter = usage.UsageCounter()
    with pytest.raises(ValueError):
        counter.record("whatever the visitor typed")


def test_days_roll_over_at_utc_midnight_and_old_days_are_dropped():
    counter = usage.UsageCounter()
    day = 86400
    start = 1000 * day
    counter.record("completed", "psychology", now=start)
    counter.record("refused", now=start + day + 5)
    last = start + (usage.KEEP_DAYS + 4) * day
    for i in range(2, usage.KEEP_DAYS + 5):
        counter.record("completed", now=start + i * day)
    dates = [row["date"] for row in counter.snapshot(days=100, now=last)["days"]]
    assert len(dates) == usage.KEEP_DAYS
    assert usage._day(start) not in dates


def test_days_are_dropped_by_date_not_by_how_many_were_busy():
    """With a search every fourth day, 30 rows used to reach back 116 days."""
    counter = usage.UsageCounter()
    start = 1000 * 86400
    for i in range(0, 120, 4):
        counter.record("completed", now=start + i * 86400)
    dates = [row["date"] for row in counter.snapshot(days=100, now=start + 119 * 86400)["days"]]
    assert dates and min(dates) >= usage._day(start + (119 - usage.KEEP_DAYS + 1) * 86400)
    # Nobody has to visit for a day to expire.
    assert counter.snapshot(days=100, now=start + 400 * 86400)["days"] == []


def test_overlong_field_names_are_ignored():
    counter = usage.UsageCounter()
    counter.record("completed", "x" * 500)
    row = counter.snapshot()["days"][0]
    assert row["top_field"] == {}


class _FakeProvider:
    name = "fake"
    extraction_model = "fake-extract"
    synthesis_model = "fake-synth"

    async def consider(self, *args, **kwargs):
        return await self.extract(*args, **kwargs)

    async def extract(self, prompt, schema):
        return {"topics": ["qualitative research", "embodied cognition"],
                "methodology": "qualitative", "word_count": 8000}

    async def stream(self, prompt):
        yield "A recommendation."


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "LIMITER",
                        ratelimit.RateLimiter(per_hour=50, per_day=50, global_per_day=100))
    monkeypatch.setattr(main, "USAGE", usage.UsageCounter())
    monkeypatch.setattr(main, "PROVIDER", _FakeProvider())
    return TestClient(main.app)


def test_a_full_run_is_counted_without_the_text_or_the_address(client):
    res = client.post("/api/recommend",
                      json={"paper_description": SECRET_TEXT, "skip_clarify": True})
    assert res.status_code == 200
    assert "event: text" in res.text

    served = client.get("/api/usage")
    assert served.status_code == 200
    body = served.json()
    today = body["days"][-1]
    assert today["searches"] == 1
    assert today["outcomes"]["completed"] == 1
    assert set(today["top_field"]) <= set(main.FIELD_LABELS) | {"other"}

    blob = json.dumps(body)
    assert "ZEBRA" not in blob and "autoethnography" not in blob
    assert "testclient" not in blob.lower()


def test_a_refusal_is_counted_as_refused(client, monkeypatch):
    monkeypatch.setattr(main, "LIMITER", ratelimit.RateLimiter(per_hour=0, per_day=0, global_per_day=1))
    client.post("/api/recommend", json={"paper_description": "first", "skip_clarify": True})
    res = client.post("/api/recommend", json={"paper_description": "second"})
    assert res.status_code == 429
    today = client.get("/api/usage").json()["days"][-1]
    assert today["outcomes"]["refused"] == 1


def test_a_dropped_connection_is_counted_as_abandoned(monkeypatch):
    """The visitor closing the tab mid-stream must not vanish from the totals."""
    import asyncio

    monkeypatch.setattr(main, "USAGE", usage.UsageCounter())
    monkeypatch.setattr(main, "PROVIDER", _FakeProvider())

    async def run():
        gen = main.sse_recommend(main.RecommendRequest(paper_description=SECRET_TEXT, skip_clarify=True))
        await gen.__anext__()  # first event only, then the client goes away
        await gen.aclose()

    asyncio.run(run())
    today = main.USAGE.snapshot()["days"][-1]
    assert today["outcomes"]["abandoned"] == 1


def test_totals_survive_a_restart_when_a_file_is_given(tmp_path):
    path = tmp_path / "data" / "usage.json"
    first = usage.UsageCounter(path)
    first.record("completed", "psychology")
    first.record("completed", "conferences/data-mining")
    first.record_followup()
    first.record_followup(refused=True)
    second = usage.UsageCounter(path)
    row = second.snapshot()["days"][0]
    assert row["searches"] == 2
    # A "/" in the name used to lose the conference counts at every restart.
    assert row["top_field"] == {"psychology": 1, "conferences/data-mining": 1}
    assert row["followups"] == 1 and row["followups_refused"] == 1
    assert second.snapshot()["since"] == first.snapshot()["since"]
    assert "survive restarts" in second.snapshot()["note"]


def test_the_file_holds_only_the_closed_sets(tmp_path):
    path = tmp_path / "usage.json"
    usage.UsageCounter(path).record("completed", "psychology")
    stored = json.loads(path.read_text(encoding="utf-8"))
    assert set(stored) == {"since", "days"}
    assert set(stored["days"][TODAY]) == {"outcomes", "top_field", "starts", "followups", "followups_refused", "tools"}


def test_a_tampered_or_damaged_file_cannot_put_text_into_the_output(tmp_path):
    path = tmp_path / "usage.json"
    path.write_text(json.dumps({"since": 0, "days": {
        TODAY: {"outcomes": {"completed": 2, SECRET_TEXT: 5},
                       "top_field": {SECRET_TEXT: 1, "psychology": "9", "hci": 3},
                       "followups": -4},
        "not a date": {"outcomes": {"completed": 1}},
    }}), encoding="utf-8")
    counter = usage.UsageCounter(path)
    blob = json.dumps(counter.snapshot())
    assert "ZEBRA" not in blob and "not a date" not in blob
    row = counter.snapshot()["days"][0]
    assert row["searches"] == 2 and row["top_field"] == {"hci": 3} and row["followups"] == 0

    path.write_text("{broken", encoding="utf-8")
    assert usage.UsageCounter(path).snapshot()["days"] == []


@pytest.mark.parametrize("days", [
    [], "text", {TODAY: []}, {TODAY: {"outcomes": ["completed"], "top_field": "x", "followups": {}}},
    {TODAY: {"outcomes": None}}, {"2026-99-99": {}},
])
def test_a_damaged_file_never_stops_the_api(tmp_path, days):
    path = tmp_path / "usage.json"
    path.write_text(json.dumps({"since": "x", "days": days}), encoding="utf-8")
    counter = usage.UsageCounter(path)
    counter.record("completed")
    assert counter.snapshot()["days"][-1]["outcomes"]["completed"] == 1


def test_every_field_name_survives_the_name_check():
    assert all(usage._closed_name(name) for name in main.FIELD_LABELS)


def test_default_path_prefers_usage_file_then_app_db(monkeypatch, tmp_path):
    monkeypatch.delenv("USAGE_FILE", raising=False)
    monkeypatch.delenv("APP_DB", raising=False)
    assert usage.default_path() is None
    monkeypatch.setenv("APP_DB", str(tmp_path / "data" / "x.db"))
    assert usage.default_path() == tmp_path / "data" / "usage.json"
    monkeypatch.setenv("USAGE_FILE", str(tmp_path / "u.json"))
    assert usage.default_path() == tmp_path / "u.json"
