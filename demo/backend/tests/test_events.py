"""What the page reads from the API: every event, code and warning. With a fake
provider and, where a venue's text matters, fixture entries."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bodylimit  # noqa: E402
import explain  # noqa: E402
import fit_score  # noqa: E402
import main  # noqa: E402
import model_status  # noqa: E402
import money  # noqa: E402
import providers  # noqa: E402
import ratelimit  # noqa: E402
import spend  # noqa: E402
import usage  # noqa: E402

COMPLETE = {"topics": ["Embodied Cognition"], "methodology": "interviews", "word_count": 8000,
            "budget_amount": 5000, "budget_currency": "USD", "irb": True, "venue_type": "either"}


class Fake:
    name = "fake"
    extraction_model = synthesis_model = "fake-model"

    def __init__(self, answer=None, chunks=("A recommendation.",), extract_error=None, stream_error=None):
        self.answer = COMPLETE if answer is None else answer
        self.chunks, self.extract_error, self.stream_error = chunks, extract_error, stream_error
        self.prompt = None

    async def consider(self, *args, **kwargs):
        return await self.extract(*args, **kwargs)

    async def extract(self, prompt, schema):
        if self.extract_error:
            raise self.extract_error
        return self.answer

    async def stream(self, prompt):
        self.prompt = prompt
        for chunk in self.chunks:
            yield chunk
        if self.stream_error:
            raise self.stream_error


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(main, "LIMITER", ratelimit.RateLimiter(per_hour=100, per_day=100, global_per_day=100))
    monkeypatch.setattr(main, "USAGE", usage.UsageCounter())
    monkeypatch.setattr(main, "LEDGER", spend.Ledger(100))
    monkeypatch.setattr(main, "CALLS_LEDGER", spend.Ledger(10, reserve=0.02, first_guess=0.001))
    monkeypatch.setattr(main, "MODEL_STATUS", model_status.ModelStatus())


def events(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n", 1)
        out.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out


def recommend(monkeypatch, provider, text="A paper.", **body):
    monkeypatch.setattr(main, "PROVIDER", provider)
    res = TestClient(main.app).post("/api/recommend", json={"paper_description": text, **body})
    assert res.status_code == 200
    return events(res.text)


FOLLOWUP = {"paper_description": "x", "recommendation": "y", "question": "z"}


def follow_up(monkeypatch, provider, **body):
    monkeypatch.setattr(main, "PROVIDER", provider)
    return events(TestClient(main.app).post("/api/followup", json={**FOLLOWUP, **body}).text)


def stage(evs, name) -> dict:
    return next(d for n, d in evs if n == "stage" and d["stage"] == name and d["status"] == "done")


# ---------- Fixture entries ----------

ENTRY = """# {name}

> **Last verified**: 2026-12-01
{banner}
## Identity

| Field | Value |
|---|---|
| **Venue type** | Journal |

## Policies

### Open Access

| Field | Value |
|---|---|
| **Model** | {model} |
| **APC (if OA chosen)** | {apc} |

### AI Policy

| Field | Value |
|---|---|
| **Summary** | {ai} |
| **Explicit permission gate?** | No |

### Preprint Policy

| Stage | Allowed? | Notes |
|---|---|---|
| Pre-submission | {preprint} | |

## Subject Density

### Top Topics

| Topic | Article Count |
|---|---|
| Embodied Cognition | {count} |

## Soft Metadata

### Practical Concerns

{practical}

## Strategic Notes

### Rejection Fallback Chain

| Order | Venue | Why |
|---|---|---|
{chain}

### Hard Blockers

- None known.
"""


@pytest.fixture
def write(tmp_path, monkeypatch):
    folder = tmp_path / "psychology"
    folder.mkdir()
    monkeypatch.setattr(main, "JOURNALS_ROOT", tmp_path)

    def add(slug, **values):
        fields = {"name": slug.title(), "banner": "", "model": "Hybrid", "apc": "*(pending)*", "ai": "*(pending)*",
                  "preprint": "Yes", "count": 100, "practical": "Nothing.", "chain": "", **values}
        (folder / f"{slug}.md").write_text(ENTRY.format(**fields), encoding="utf-8")
    return add


# ---------- The end of every stream ----------

@pytest.mark.parametrize("provider,body,outcome,code", [
    (Fake(), {}, "completed", None),
    (Fake({"topics": ["x"], "methodology": None}), {}, "clarified", None),
    (Fake(extract_error=RuntimeError("boom")), {}, "error", "internal"),
    (Fake(extract_error=TimeoutError()), {}, "error", "timeout"),
    (Fake(answer=[]), {}, "error", "empty"),
    (Fake(chunks=()), {}, "error", "empty"),
    (Fake(chunks=("  \n",)), {}, "error", "empty"),
    (Fake(stream_error=providers.ModelError("cut_off", "max_tokens")), {}, "error", "cut_off"),
    (None, {}, "error", "config"),
])
def test_every_recommend_stream_ends_with_done(monkeypatch, provider, body, outcome, code):
    evs = recommend(monkeypatch, provider, **body)
    assert evs[-1] == ("done", {"outcome": outcome})
    assert [n for n, _ in evs].count("done") == 1
    assert [d["code"] for n, d in evs if n == "error"] == ([code] if code else [])
    assert main.USAGE.snapshot()["days"][-1]["outcomes"][outcome] == 1


def test_an_unforeseen_failure_still_ends_the_stream(monkeypatch, capsys):
    def broken(*_a):
        raise RuntimeError("ZEBRA text of the paper")

    monkeypatch.setattr(main, "screen", broken)
    evs = recommend(monkeypatch, Fake())
    assert evs[-2][0] == "error" and evs[-2][1]["code"] == "internal"
    assert evs[-1] == ("done", {"outcome": "error"})
    assert "ZEBRA" not in capsys.readouterr().err + json.dumps(evs)


def test_nothing_left_is_its_own_outcome(monkeypatch, write):
    write("dear", model="Full OA", apc="$9,000")
    evs = recommend(monkeypatch, Fake({**COMPLETE, "budget_amount": 10}))
    assert stage(evs, "screening")["left_out"] == [{"reason": "fee", "count": 1}]
    assert evs[-2][1]["code"] == "no_candidates" and evs[-1][1] == {"outcome": "no_candidates"}


@pytest.mark.parametrize("provider,asked,outcome,remaining,code", [
    (Fake(), 0, "completed", 1, None),
    (Fake(), 1, "completed", 0, None),
    (Fake(chunks=()), 0, "error", 2, "empty"),
    (Fake(), 2, "error", 0, "quota"),
    (Fake(), -5, "completed", 1, None),
    (None, 0, "error", 2, "config"),
])
def test_every_followup_stream_ends_with_done(monkeypatch, provider, asked, outcome, remaining, code):
    evs = follow_up(monkeypatch, provider, asked_so_far=asked)
    assert evs[-1] == ("done", {"outcome": outcome, "remaining": remaining})
    assert [d["code"] for n, d in evs if n == "error"] == ([code] if code else [])


# ---------- What was understood ----------

def test_parsing_says_what_it_applied_and_what_it_did_not(monkeypatch):
    evs = recommend(monkeypatch, Fake({
        "topics": ["x"], "methodology": "interviews", "methodology_as_written": "long interviews",
        "budget_amount": 30000, "budget_currency": "TWD"}))
    parsed = stage(evs, "parsing")
    assert parsed["paper"]["applied"] == [{"key": "budget", "value": {
        "amount": 30000, "currency": "TWD", "usd": 908, "rate_date": money.RATE_DATE}}]
    assert parsed["paper"]["methodology"] == "long interviews"
    assert parsed["unstated_keys"] == ["irb", "word_count", "venue_type"]
    assert len(parsed["unstated"]) == 3
    assert dict(evs)["clarify"]["missing"] == ["word_count", "irb", "venue_type"]


# ---------- Venues left out ----------

@pytest.mark.parametrize("reason,code", [
    ("no longer published: now X", "ceased"),
    ("not open to submissions: by invitation", "closed"),
    ("APC $3,000 exceeds budget $0", "fee"),
    ("word_limit too low (5,000 < paper 8,000)", "length"),
    ("length limit too low (x)", "length"),
    ("AI policy requires explicit permission", "ai"),
    ("IRB hard requirement; paper has no IRB", "ethics"),
    ("venue type: you asked for journals", "venue_type"),
    ("something new", "other"),
])
def test_elimination_reasons_have_a_code(reason, code):
    js = fit_score.JournalScore(path=Path("x"), name="x", eliminated=True, elimination_reason=reason)
    assert explain.left_out_reason(js) == code
    assert code in explain.LEFT_OUT_REASONS


def test_every_reason_the_scorer_gives_today_is_known():
    """A reworded reason in fit_score would otherwise fall into "other"."""
    paper = fit_score.Paper(topics=["x"], word_count=20_000, apc_budget=0, oa_required=True, ai_usage=True, irb=False)
    for js in main._score_all(paper, "journals"):
        if js.eliminated and explain.left_out_reason(js) == "other":
            assert "open access" in js.elimination_reason, js.elimination_reason


def test_left_out_adds_up(monkeypatch):
    paper = fit_score.Paper(topics=["x"], word_count=20_000, apc_budget=0, irb=False)
    results = main._score_all(paper, "journals")
    counts = explain.count_left_out(results)
    assert sum(c["count"] for c in counts) == sum(js.eliminated for js in results)
    assert all(c["count"] > 0 for c in counts)


# ---------- Warnings ----------

def cards(monkeypatch, provider) -> dict:
    return {c["name"]: c for c in stage(recommend(monkeypatch, provider, skip_clarify=True), "screening")["candidates"]}


def codes(card) -> list[str]:
    return [w["code"] for w in card["warnings"]]


def test_a_paid_venue_with_an_unread_fee_is_flagged_on_the_card_and_in_the_prompt(monkeypatch, write):
    write("gold", model="Full OA", apc="See the publisher's price list")
    write("free", model="Hybrid", apc="$3,000")
    provider = Fake({**COMPLETE, "budget_amount": 0})
    got = cards(monkeypatch, provider)
    assert codes(got["Gold"]) == ["fee_unread"] and codes(got["Free"]) == []
    assert "price list" in got["Gold"]["warnings"][0]["text"]
    assert "WARNING (fee_unread)" in provider.prompt


def test_a_fee_in_another_currency_is_converted_for_the_reader(monkeypatch, write):
    write("swiss", model="Full OA", apc="CHF 1,795")
    provider = Fake({**COMPLETE, "budget_amount": 30000, "budget_currency": "TWD"})
    card = cards(monkeypatch, provider)["Swiss"]
    assert codes(card) == ["fee_other_currency"]
    text = card["warnings"][0]["text"]
    assert "CHF 1,795" in text and "US$2,072" in text and "US$908" in text and money.RATE_DATE in text
    assert text in provider.prompt


def test_a_ban_on_ai_text_is_told_and_applied(monkeypatch, write):
    """The digest said "disclosure-based, no gate" for venues that refuse it."""
    write("strict", ai="Writing with LLMs is not allowed")
    write("mild", ai="Papers entirely generated by AI are not accepted")
    provider = Fake()
    recommend(monkeypatch, provider, skip_clarify=True)
    assert "NOT ACCEPTED, disclosed or not" in provider.prompt
    # Polishing the wording is not drafting: the first venue stays, with a note.
    got = cards(monkeypatch, Fake({**COMPLETE, "ai_usage": "editing"}))
    assert "check that it allows language editing" in got["Strict"]["warnings"][0]["text"]
    evs = recommend(monkeypatch, Fake({**COMPLETE, "ai_usage": "drafting"}), skip_clarify=True)
    assert stage(evs, "screening")["left_out"] == [{"reason": "ai", "count": 1}]
    (card,) = stage(evs, "screening")["candidates"]
    assert codes(card) == ["ai_disclosure"] and "limits text written with AI" in card["warnings"][0]["text"]


def test_a_fee_that_an_agreement_may_pay_is_a_warning(monkeypatch, write):
    write("covered", model="Full OA", apc="$2,000")
    write("closed", ai="No AI")
    real = fit_score.parse_journal_file
    cover = "your institution has an agreement with the publisher"
    monkeypatch.setattr(fit_score, "parse_journal_file", lambda p: {
        **real(p), **({"fee_cover": cover} if p.stem == "covered" else {"ai_editing_banned": True})})
    provider = Fake({**COMPLETE, "budget_amount": 100})
    got = cards(monkeypatch, provider)
    assert got["Covered"]["warnings"] == [{"code": "fee_agreement", "text":
        f"The open access fee is US$2,000 unless {cover}; your budget comes to US$100."}]
    assert f"does not pay that fee when: {cover}" in provider.prompt
    assert "language editing included: NOT ACCEPTED" in provider.prompt
    evs = recommend(monkeypatch, Fake({**COMPLETE, "ai_usage": "editing"}), skip_clarify=True)
    assert {"reason": "ai", "count": 1} in stage(evs, "screening")["left_out"]


def test_a_stated_preprint_warns_and_does_not_eliminate(monkeypatch, write):
    write("strict", preprint="No for this journal, per its own guidelines")
    write("open", preprint="Yes")
    provider = Fake({**COMPLETE, "preprint_intent": True})
    got = cards(monkeypatch, provider)
    assert codes(got["Strict"]) == ["preprint"] and codes(got["Open"]) == []
    assert "WARNING (preprint)" in provider.prompt
    assert codes(cards(monkeypatch, Fake())["Strict"]) == []


IRB_ROW = ("| Concern | Notes |\n|---|---|\n| **IRB / ethics** | Hard rule: work without ethics approval "
           "will not be considered |")


def test_ethics_and_ai_warnings(monkeypatch, write):
    write("careful", ai="Any AI use must be declared (https://a.example/ai, read 2026-12-01).", practical=IRB_ROW)
    got = cards(monkeypatch, Fake({**COMPLETE, "irb": None, "ai_usage": True}))["Careful"]
    assert codes(got) == ["ethics", "ai_disclosure"]
    assert "must be declared" in got["warnings"][1]["text"] and "http" not in got["warnings"][1]["text"]
    # A theory paper has no participants to ask about.
    assert codes(cards(monkeypatch, Fake({**COMPLETE, "irb": None, "methodology": "theoretical"}))["Careful"]) == []


@pytest.mark.parametrize("status,note", [
    ("dormant", fit_score.DORMANT_NOTE),
    ("paused", "closed to new submissions until 2027-05-15"),
])
def test_a_status_banner_warns_with_its_own_note(monkeypatch, write, status, note):
    write("quiet")
    real = fit_score.parse_journal_file
    monkeypatch.setattr(fit_score, "parse_journal_file", lambda p: {
        **real(p), "publication_status": status, "publication_status_note": note})
    provider = Fake()
    card = cards(monkeypatch, provider)["Quiet"]
    assert card["publication_status"] == status
    assert card["warnings"] == [{"code": status, "text": note}]
    assert f"WARNING ({status}): {note}" in provider.prompt
    follow_up(monkeypatch, provider, candidate_names=["Quiet"])
    assert f"WARNING ({status}): {note}" in provider.prompt


def test_internal_notes_do_not_reach_the_reader(monkeypatch):
    evs = recommend(monkeypatch, Fake(), skip_clarify=True)
    for card in stage(evs, "screening")["candidates"]:
        assert all(set(w) == {"code", "text"} and w["text"] for w in card["warnings"])
        assert "evidence_coverage" not in json.dumps(card["warnings"])
        assert card["slug"]


# ---------- What the model is shown ----------

def test_the_prompt_holds_the_policy_cells_and_the_not_shown_rule(monkeypatch, write):
    write("vr", apc="2890 USD, per the journal page", ai="AI images are not allowed", preprint="Yes, any server")
    write("blank")
    provider = Fake()
    recommend(monkeypatch, provider, skip_clarify=True)
    for text in ("Last verified: 2026-12-01", "2890 USD, per the journal page", "AI images are not allowed",
                 "Yes, any server", "Open access fee: blank in the entry", "AI policy: blank in the entry",
                 "not shown to you"):
        assert text in provider.prompt, text
    assert "disclosure-based" not in provider.prompt


def test_every_real_entry_has_its_date_and_recorded_fee_in_the_excerpt():
    for e in main.the_corpus().entries:
        text = explain.excerpt(e)
        assert f"Last verified: {e.last_verified}" in text and e.last_verified, e.slug
        assert not e.apc or e.apc in text, e.slug


def test_only_screened_fallback_venues_are_passed_on(monkeypatch, write, tmp_path):
    chain = ("| 1 | [Dear](dear.md) | same readers |\n| 2 | [Cheap](cheap.md) | same method |\n"
             "| 3 | Unknown Quarterly | |")
    write("top", chain=chain)
    write("dear", model="Full OA", apc="$9,000", count=1)
    write("cheap", count=1)
    monkeypatch.setattr(main, "TOP_N_SCREEN", 1)
    provider = Fake()
    recommend(monkeypatch, provider, skip_clarify=True)
    assert "=== Cheap (fallback named in the entry for Top" in provider.prompt
    assert "same method" in provider.prompt
    assert "=== Dear" not in provider.prompt and "[Dear]" not in provider.prompt
    assert "Unknown Quarterly" not in provider.prompt
    assert "name no other venue" in provider.prompt
    follow_up(monkeypatch, provider, candidate_names=["Top"])
    assert "=== Top" in provider.prompt and "[Dear]" not in provider.prompt


# ---------- Failure messages and the log ----------

def test_no_message_asks_for_the_paper(monkeypatch):
    for code, message in main.FAILURE_MESSAGES.items():
        assert "you pasted" not in message, code
    message = main.describe_provider_failure(RuntimeError("x"), "reading your paper")
    assert "do not include your paper" in message and "time and this message" in message


@pytest.mark.parametrize("code", ["quota", "config", "overloaded", "timeout", "unavailable", "empty", "cut_off", "internal"])
def test_every_code_has_a_message(code):
    assert "{" not in main.FAILURE_MESSAGES[code].format(stage="reading your paper")


def test_the_log_never_holds_the_text(monkeypatch, capsys):
    paper = "ZEBRA-9431 manuscript"
    try:
        (paper + "\ud83d").encode("utf-8")
    except UnicodeError as exc:
        recommend(monkeypatch, Fake(extract_error=exc), text=paper)
    recommend(monkeypatch, Fake(extract_error=KeyError(paper)), text=paper)
    recommend(monkeypatch, Fake(extract_error=ValueError(f"cannot read {paper}")), text=paper)
    recommend(monkeypatch, Fake({**COMPLETE, "word_count": paper, "topics": [paper]}), text=paper)
    out = capsys.readouterr()
    assert "ZEBRA" not in out.err + out.out


# ---------- HTTP errors ----------

@pytest.mark.parametrize("limits,code", [
    ({"per_hour": 1, "per_day": 9, "global_per_day": 9}, "rate_hour"),
    ({"per_hour": 9, "per_day": 1, "global_per_day": 9}, "rate_day"),
    ({"per_hour": 9, "per_day": 9, "global_per_day": 1}, "global_day"),
])
def test_a_refusal_says_which_limit_and_how_long(monkeypatch, limits, code):
    monkeypatch.setattr(main, "PROVIDER", None)
    monkeypatch.setattr(main, "LIMITER", ratelimit.RateLimiter(**limits))
    client = TestClient(main.app)
    client.post("/api/recommend", json={"paper_description": "x"})
    res = client.post("/api/followup", json=FOLLOWUP)
    body = res.json()
    assert res.status_code == 429 and body["code"] == code and body["message"]
    assert body["retry_after_minutes"] == (60 if code == "rate_hour" else 1440) or body["retry_after_minutes"] in (61, 1439)
    today = main.USAGE.snapshot()["days"][-1]
    assert today["followups_refused"] == 1 and today["outcomes"]["refused"] == 0 and today["searches"] == 1


def test_a_huge_body_is_refused_before_it_is_read():
    """Counts what the app takes from the connection: not the whole body."""
    taken = 0

    async def receive():
        nonlocal taken
        taken += 1
        return {"type": "http.request", "body": b"x" * 65536, "more_body": taken < 1000}

    sent = []

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/api/recommend", "headers": [], "query_string": b"",
             "http_version": "1.1", "scheme": "http", "server": ("x", 80), "client": ("x", 1), "root_path": ""}
    asyncio.run(main.app(scope, receive, send))
    assert sent[0]["status"] == 413 and taken <= 5
    assert json.loads(sent[1]["body"])["code"] == "too_large"

    taken = 0
    sent.clear()
    scope["headers"] = [(b"content-length", str(bodylimit.MAX_BODY_BYTES + 1).encode())]
    asyncio.run(main.app(scope, receive, send))
    assert sent[0]["status"] == 413 and taken == 0


def test_the_largest_valid_request_passes_and_a_refused_one_is_not_echoed(monkeypatch):
    monkeypatch.setattr(main, "PROVIDER", Fake())
    client = TestClient(main.app)
    wide = "\u5b57"
    full = {"paper_description": wide * main.MAX_DESCRIPTION_CHARS, "question": wide * main.MAX_ANSWER_CHARS,
            "recommendation": wide * main.MAX_RECOMMENDATION_CHARS}
    assert client.post("/api/followup", json=full).status_code == 200  # json= escapes each as \uXXXX
    res = client.post("/api/recommend", json={"paper_description": "ZEBRA" * 4000})
    assert res.status_code == 422 and res.json()["code"] == "too_long"
    assert "ZEBRA" not in res.text and len(res.text) < 1000
    res = client.post("/api/followup", json={**FOLLOWUP, "candidate_names": ["ZEBRA" * 1000]})
    assert res.status_code == 422 and "ZEBRA" not in res.text
    origin = main.app.user_middleware[0].kwargs["allow_origins"][0]
    res = client.post("/api/recommend", content=b"x" * (bodylimit.MAX_BODY_BYTES + 1), headers={"origin": origin})
    assert res.status_code == 413 and res.headers["access-control-allow-origin"] == origin


def test_half_an_emoji_does_not_break_the_server(monkeypatch):
    monkeypatch.setattr(main, "PROVIDER", Fake())
    res = TestClient(main.app).post("/api/recommend", content=b'{"paper_description": "a \\ud83d"}',
                                    headers={"content-type": "application/json"})
    assert res.status_code == 422
