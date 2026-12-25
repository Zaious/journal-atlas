"""POST /api/contribute: a review queue that keeps only what the sender typed.

The conditions of decision 14 in docs/status/SITE_SPEC.md, as tests: no address,
header or user agent is written; consent is required; a bot that fills the
honeypot is answered like anyone else and nothing is kept; sizes, kinds and
rates are bounded; an unconfigured server refuses instead of keeping things
somewhere nobody looks; and /api/health shows a count, never content.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contribute  # noqa: E402
import main  # noqa: E402
import review_contributions  # noqa: E402

GUIDE = Path(__file__).resolve().parents[2] / "DEPLOY_SERVER.md"
UA = "Mozilla/5.0 UNIQUE-AGENT-7731"
ADDR = "203.0.113.77"

VALID = {
    "kind": "experience",
    "venue": "theory-and-psychology",
    "message": "Desk decision in 9 days; the editor asked for a shorter theoretical section.",
    "evidence": "My own submission, March 2026",
    "contact": "someone@example.org",
    "consent": True,
    "source": "site",
}


@pytest.fixture
def contrib(tmp_path, monkeypatch):
    root = tmp_path / "contributions"
    monkeypatch.setenv("CONTRIB_DIR", str(root))
    monkeypatch.setenv("TRUST_PROXY", "1")
    monkeypatch.setattr(main, "CONTRIB_LIMITER", contribute.ClientLimiter(per_hour=5, per_day=20))
    monkeypatch.setattr(main, "CONTRIB_STORE", contribute.Store(global_per_day=300, max_bytes=50 * 1024 * 1024))
    monkeypatch.setattr(main, "CONTRIB_NUMBERS", contribute.QueueNumbers())
    monkeypatch.setattr(main, "PROVIDER", None)
    client = TestClient(main.app)
    return client, root


def post(client, body, addr=ADDR, **kw):
    return client.post("/api/contribute", json=body,
                       headers={"user-agent": UA, "x-forwarded-for": addr}, **kw)


def stored(root: Path) -> list[dict]:
    return [r for f in sorted(root.glob("*.jsonl")) for r in contribute.read_jsonl(f)]


def test_valid_submission_is_stored_without_address_or_agent(contrib):
    client, root = contrib
    r = post(client, {**VALID, "extra_field": "not kept"})
    assert r.status_code == 202
    body = r.json()
    assert set(body) == {"id", "received"}
    records = stored(root)
    assert len(records) == 1
    rec = records[0]
    assert rec["id"] == body["id"]
    assert set(rec) == {"id", "received", "kind", "source", "venue", "message", "evidence", "contact", "consent", "research_use"}
    assert rec["research_use"] is False  # not asked for, so not agreed
    raw = "".join(f.read_text(encoding="utf-8") for f in root.rglob("*") if f.is_file())
    assert ADDR not in raw and "UNIQUE-AGENT" not in raw and "extra_field" not in raw


def test_control_characters_are_stripped(contrib):
    client, root = contrib
    assert post(client, {**VALID, "message": "line one\r\nline\x00 two\x07\tend"}).status_code == 202
    assert stored(root)[0]["message"] == "line one\nline two\tend"


def test_consent_false_is_refused(contrib):
    client, root = contrib
    for consent in (False, None, "true", 1):
        r = post(client, {**VALID, "consent": consent})
        assert r.status_code == 422, consent
    assert stored(root) == []


def test_filled_trap_field_is_kept_apart_not_dropped(contrib):
    """A person whose agent filled the trap field is not lost: the submission
    goes to suspect/, out of the main queue and its count, with a normal 202."""
    client, root = contrib
    r = post(client, {**VALID, "leave_this_empty": "filled by an agent"})
    assert r.status_code == 202 and r.json()["id"].startswith("c-")
    assert stored(root) == []
    suspect = stored(root / "suspect")
    assert [s["id"] for s in suspect] == [r.json()["id"]]
    assert "leave_this_empty" not in suspect[0]
    assert client.get("/api/health").json()["contributions_pending"] == 0


def test_suspect_folder_has_its_own_cap(contrib, monkeypatch):
    client, root = contrib
    monkeypatch.setattr(main, "CONTRIB_STORE", contribute.Store(suspect_per_day=1))
    assert post(client, {**VALID, "leave_this_empty": "x"}, addr="10.1.0.1").status_code == 202
    # It used to answer 202 with a reference number and keep nothing.
    r = post(client, {**VALID, "leave_this_empty": "x"}, addr="10.1.0.2")
    assert r.status_code == 503 and set(r.json()) == {"message"}
    assert len(stored(root / "suspect")) == 1


@pytest.mark.parametrize("body", [
    b'{"kind": "other", "source": "site", "consent": true, "message": "half \\ud83d"}',
    b"[" * 100_000,
    b'{"a": ' * 20_000,
])
def test_malformed_bodies_are_422_not_500(contrib, body):
    client, root = contrib
    r = client.post("/api/contribute", content=body, headers={"content-type": "application/json"})
    assert r.status_code == 422
    assert stored(root) == []


def test_a_message_of_invisible_characters_is_empty(contrib):
    client, root = contrib
    assert post(client, {**VALID, "message": "\u200b \u200d\ufeff"}).status_code == 422
    # Joiners inside real text stay: some scripts and emoji need them.
    assert post(client, {**VALID, "message": "a\u200db"}).status_code == 202
    assert stored(root)[0]["message"] == "a\u200db"


def test_health_says_how_long_the_oldest_has_waited(contrib):
    client, root = contrib
    assert client.get("/api/health").json()["contributions_oldest_days"] is None
    post(client, VALID)
    assert client.get("/api/health").json()["contributions_oldest_days"] == 0
    # A flagged one counts as well: it may be a person's.
    (root / "suspect").mkdir()
    old = {"id": "c-old", "received": "2020-01-01T00:00:00Z", "message": "x"}
    (root / "suspect" / "2020-01-01.jsonl").write_text(json.dumps(old) + "\n", encoding="utf-8")
    main.CONTRIB_NUMBERS.forget()  # written past the API, as the review script does
    assert client.get("/api/health").json()["contributions_oldest_days"] > 2000
    assert review_contributions.main(["--dir", str(root), "verdict", "c-old", "reject"]) == 0
    main.CONTRIB_NUMBERS.forget()
    assert client.get("/api/health").json()["contributions_oldest_days"] == 0


def count_readings(monkeypatch) -> list:
    readings, real = [], contribute.pending
    monkeypatch.setattr(contribute, "pending", lambda *a: readings.append(1) or real(*a))
    return readings


def test_health_reads_the_queue_once_a_minute(contrib, monkeypatch):
    client, root = contrib
    post(client, VALID)
    readings = count_readings(monkeypatch)
    first = client.get("/api/health").json()
    once = len(readings)
    assert once and first["contributions_pending"] == 1
    for _ in range(5):
        assert client.get("/api/health").json()["contributions_pending"] == 1
    assert len(readings) == once
    # A new submission shows at once; what the review script changes, a minute later.
    post(client, {**VALID, "message": "second"})
    assert client.get("/api/health").json()["contributions_pending"] == 2
    for path in root.glob("*.jsonl"):
        path.unlink()
    assert client.get("/api/health").json()["contributions_pending"] == 2
    monkeypatch.setattr(contribute.QueueNumbers, "KEEP_SECONDS", 0)
    assert client.get("/api/health").json()["contributions_pending"] == 0


def test_those_who_ask_together_share_one_reading(contrib, monkeypatch):
    client, root = contrib
    post(client, VALID)
    readings = count_readings(monkeypatch)

    async def ask():
        return await asyncio.gather(*(main.health() for _ in range(20)))
    answers = asyncio.run(ask())
    assert {a["contributions_pending"] for a in answers} == {1}
    assert len(readings) == 3  # the count, and the oldest in both folders


@pytest.mark.parametrize("kind", ["text/plain", "text/plain; charset=utf-8", "application/x-www-form-urlencoded",
                                  "multipart/form-data; boundary=x", "text/plain; note=application/json", None])
def test_only_json_is_accepted(contrib, kind):
    client, root = contrib
    r = client.post("/api/contribute", content=json.dumps(VALID).encode(), headers={"content-type": kind} if kind else {})
    assert r.status_code == 415 and "application/json" in r.json()["message"]
    assert stored(root) == []
    # Nothing is counted against the sender either.
    assert not main.CONTRIB_LIMITER._clients


@pytest.mark.parametrize("kind", ["application/json", "application/json; charset=utf-8", "Application/JSON"])
def test_json_is_accepted_however_it_is_written(contrib, kind):
    client, root = contrib
    r = client.post("/api/contribute", content=json.dumps(VALID).encode(), headers={"content-type": kind})
    assert r.status_code == 202 and len(stored(root)) == 1


def test_the_form_on_the_site_sends_json():
    form = Path(__file__).resolve().parents[2] / "frontend" / "src" / "components" / "ContributeForm.tsx"
    call = form.read_text(encoding="utf-8").split("/api/contribute`, {")[1].split("body:")[0]
    assert '"Content-Type": "application/json"' in call


def test_no_user_agent_is_needed(contrib):
    """No header or timing checks: a bare script or agent call is accepted."""
    client, root = contrib
    r = client.post("/api/contribute", json=VALID, headers={"user-agent": ""})
    assert r.status_code == 202 and len(stored(root)) == 1


def test_oversize_is_413(contrib):
    client, root = contrib
    assert post(client, {**VALID, "message": "x" * 4_001}).status_code == 413
    assert post(client, {**VALID, "evidence": "x" * 1_001}).status_code == 413
    assert post(client, {**VALID, "venue": "x" * 201}).status_code == 413
    # A patch may be longer, up to 20,000.
    assert post(client, {**VALID, "kind": "patch", "source": "skill", "message": "x" * 20_000}).status_code == 202
    assert post(client, {**VALID, "kind": "patch", "message": "x" * 20_001}).status_code == 413
    # A body far past any valid submission is refused before it is parsed.
    r = client.post("/api/contribute", content=b"{" + b" " * (contribute.MAX_BODY_BYTES + 10) + b"}",
                    headers={"content-type": "application/json"})
    assert r.status_code == 413
    assert len(stored(root)) == 1


def test_kind_outside_the_set_and_wrong_types_are_422(contrib):
    client, root = contrib
    assert post(client, {**VALID, "kind": "complaint"}).status_code == 422
    assert post(client, {**VALID, "source": "bot"}).status_code == 422
    assert post(client, {**VALID, "message": ["a", "list"]}).status_code == 422
    assert post(client, {**VALID, "venue": 42}).status_code == 422
    assert post(client, {**VALID, "message": "   \x00 "}).status_code == 422
    assert post(client, {**VALID, "venue": ""}).status_code == 422
    assert post(client, [VALID]).status_code == 422
    r = client.post("/api/contribute", content=b"not json", headers={"content-type": "application/json"})
    assert r.status_code == 422
    # 'other' needs no venue.
    assert post(client, {**VALID, "kind": "other", "venue": None}).status_code == 202
    assert len(stored(root)) == 1


def test_per_client_rate_limit(contrib):
    client, root = contrib
    for _ in range(5):
        assert post(client, VALID).status_code == 202
    r = post(client, VALID)
    assert r.status_code == 429
    assert r.json()["code"] == "rate_hour" and 1 <= r.json()["retry_after_minutes"] <= 60
    # Another address has its own bucket.
    assert post(client, VALID, addr="198.51.100.9").status_code == 202
    assert len(stored(root)) == 6


def test_global_daily_cap_and_size_cap(contrib, monkeypatch):
    client, root = contrib
    monkeypatch.setattr(main, "CONTRIB_STORE", contribute.Store(global_per_day=2, max_bytes=50 * 1024 * 1024))
    assert post(client, VALID, addr="10.0.0.1").status_code == 202
    assert post(client, VALID, addr="10.0.0.2").status_code == 202
    assert post(client, VALID, addr="10.0.0.3").status_code == 503
    monkeypatch.setattr(main, "CONTRIB_STORE", contribute.Store(global_per_day=300, max_bytes=10))
    assert post(client, VALID, addr="10.0.0.4").status_code == 503
    assert len(stored(root)) == 2


def test_not_configured_is_503(monkeypatch):
    for name in ("CONTRIB_DIR", "USAGE_FILE", "APP_DB"):
        monkeypatch.delenv(name, raising=False)
    client = TestClient(main.app)
    r = client.post("/api/contribute", json=VALID)
    assert r.status_code == 503
    assert client.get("/api/health").json()["contributions_pending"] is None


def test_default_directory_sits_beside_the_usage_file(tmp_path, monkeypatch):
    monkeypatch.delenv("CONTRIB_DIR", raising=False)
    monkeypatch.delenv("APP_DB", raising=False)
    monkeypatch.setenv("USAGE_FILE", str(tmp_path / "data" / "usage.json"))
    assert contribute.contrib_dir() == tmp_path / "data" / "contributions"


def test_health_shows_only_the_pending_count(contrib):
    client, root = contrib
    assert client.get("/api/health").json()["contributions_pending"] == 0
    post(client, VALID)
    post(client, {**VALID, "message": "second"})
    health = client.get("/api/health")
    assert health.json()["contributions_pending"] == 2
    assert "Desk decision" not in health.text and "someone@example.org" not in health.text


def test_skill_call_without_origin_works_and_browser_origin_gets_cors(contrib, monkeypatch):
    client, _ = contrib
    r = client.post("/api/contribute", json={**VALID, "kind": "patch", "source": "skill"})
    assert r.status_code == 202
    origin = main.app.user_middleware[0].kwargs["allow_origins"][0]
    pre = client.options("/api/contribute", headers={
        "origin": origin, "access-control-request-method": "POST",
        "access-control-request-headers": "content-type"})
    assert pre.status_code == 200 and pre.headers["access-control-allow-origin"] == origin


def test_review_script_moves_a_submission_and_purges(contrib, capsys):
    client, root = contrib
    first = post(client, VALID).json()["id"]
    second = post(client, {**VALID, "message": "another"}).json()["id"]
    assert review_contributions.main(["--dir", str(root), "list"]) == 0
    assert first in capsys.readouterr().out
    assert review_contributions.main(["--dir", str(root), "verdict", first, "reject", "--note", "no source"]) == 0
    assert contribute.pending_count() == 1
    assert review_contributions.main(["--dir", str(root), "verdict", second, "accept"]) == 0
    assert contribute.pending_count() == 0
    reviewed = [r for f in (root / "reviewed").glob("*.jsonl") for r in contribute.read_jsonl(f)]
    assert {r["verdict"] for r in reviewed} == {"rejected", "accepted"}
    # An accepted one is deleted once it is written into the repository.
    assert review_contributions.main(["--dir", str(root), "written", second]) == 0
    reviewed = [r for f in (root / "reviewed").glob("*.jsonl") for r in contribute.read_jsonl(f)]
    assert [r["id"] for r in reviewed if "message" in r] == [first]
    # Its original line is still in today's pending file, so a content-free
    # marker keeps it out of the queue until a later day's run removes both.
    assert contribute.pending_count() == 0
    # A rejected one older than 90 days is purged.
    f = next((root / "reviewed").glob("*.jsonl"))
    recs = contribute.read_jsonl(f)
    for rec in recs:
        if rec["id"] == first:
            rec["reviewed"] = "2020-01-01T00:00:00Z"
    f.write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    assert review_contributions.main(["--dir", str(root), "purge"]) == 0
    assert [r for f in (root / "reviewed").glob("*.jsonl") for r in contribute.read_jsonl(f) if "message" in r] == []
    assert contribute.pending_count() == 0


def test_a_daily_purge_keeps_the_ninety_day_promise(tmp_path, monkeypatch):
    """Simulates the cron job. Monthly, with a 90-day cutoff, a submission
    rejected on 2 January was still there on day 118."""
    day = 86_400
    start = 1_798_848_000  # 2027-01-02
    reviewed = tmp_path / "reviewed"
    reviewed.mkdir()
    rec = {"id": "c-1", "received": "2027-01-01T00:00:00Z", "message": "text", "verdict": "rejected",
           "reviewed": review_contributions._stamp(start)}
    (reviewed / "2027-01-02.jsonl").write_text(json.dumps(rec) + "\n", encoding="utf-8")

    def text_left() -> bool:
        return any("message" in r for f in reviewed.glob("*.jsonl") for r in contribute.read_jsonl(f))

    gone = None
    for n in range(1, 91):
        monkeypatch.setattr(review_contributions.time, "time", lambda n=n: start + n * day)
        assert review_contributions.main(["--dir", str(tmp_path), "purge"]) == 0
        if not text_left():
            gone = n
            break
    assert gone == review_contributions.PURGE_AFTER_DAYS
    # Room for a cron job that fails for a week before anyone sees it.
    assert gone + 7 < review_contributions.PROMISED_DAYS


def test_the_deployment_guide_runs_the_purge_every_day():
    assert re.search(r"^\d+ \d+ \* \* \* \S+ .*review_contributions\.py .*purge", GUIDE.read_text(encoding="utf-8"), re.M)


def test_the_deployment_guide_names_only_example_machines():
    text = GUIDE.read_text(encoding="utf-8")
    assert set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text)) == {"127.0.0.1"}
    assert set(re.findall(r"https?://([^/\s`)]+)", text)) == {"api.example.org", "www.example.org"}
    assert not re.search(r"\b[A-Z]:[\\/]", text)


def test_research_use_is_separate_optional_and_only_for_an_experience(contrib):
    client, root = contrib
    assert post(client, {**VALID, "research_use": True}).status_code == 202
    assert post(client, {**VALID, "research_use": None}).status_code == 202
    assert post(client, {**VALID, "kind": "correction", "research_use": True}).status_code == 202
    assert [r["research_use"] for r in stored(root)] == [True, False, False]
    assert post(client, {**VALID, "research_use": "yes"}).status_code == 422
    # It never stands in for the agreement to publish.
    assert post(client, {**VALID, "consent": False, "research_use": True}).status_code == 422


def test_research_agreement_outlives_the_text_and_can_be_withdrawn(contrib):
    import review_contributions as review
    client, root = contrib
    yes = post(client, {**VALID, "research_use": True}).json()["id"]
    no = post(client, VALID).json()["id"]
    for ident in (yes, no):
        assert review.main(["--dir", str(root), "verdict", ident, "accept"]) == 0
        assert review.main(["--dir", str(root), "written", ident]) == 0
    path = root / "research" / "agreements.jsonl"
    kept = contribute.read_jsonl(path)
    assert [r["id"] for r in kept] == [yes]
    assert set(kept[0]) == {"id", "venue", "received", "written"}
    assert contribute.pending(root) == []
    assert review.main(["--dir", str(root), "research-withdraw", yes]) == 0
    assert contribute.read_jsonl(path) == []
    assert review.main(["--dir", str(root), "research-withdraw", yes]) == 1
