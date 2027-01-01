"""The address for other people's assistants: what it says, what it refuses, and
what it must never keep or give away.

Most tests speak JSON-RPC over HTTP as a client does, so the route, the host
check and the SDK are part of what is tested.
"""

from __future__ import annotations

import datetime as dt
import json
import re

import pytest
from fastapi.testclient import TestClient

import main
import mcp_server
import usage

HEADERS = {"Accept": "application/json, text/event-stream"}
SECRET = "ZEBRA manuscript 9431"
PAPER = {"topics": ["Ethics and Social Impacts of AI"], "methodology": None, "word_count": None, "character_count": None,
         "budget_amount": None, "budget_currency": None, "ai_usage": "not_stated", "venue_type": "not_stated"}


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app, base_url="http://127.0.0.1:8000") as c:
        yield c


@pytest.fixture(autouse=True)
def counted(monkeypatch):
    counter = usage.UsageCounter()
    monkeypatch.setattr(main, "USAGE", counter)
    return counter


@pytest.fixture(autouse=True)
def open_gate(monkeypatch, client):
    monkeypatch.setattr(main.MCP.tools, "gate", mcp_server.Gate(per_minute=10_000))


def rpc(client, method: str, params: dict | None = None, **headers):
    return client.post("/mcp", headers={**HEADERS, **headers}, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


def call(client, tool: str, **arguments) -> dict:
    res = rpc(client, "tools/call", {"name": tool, "arguments": arguments})
    assert res.status_code == 200, res.text
    result = res.json()["result"]
    assert not result.get("isError"), result["content"]
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"], "text and data must be the same answer"
    return result["structuredContent"]


def refused(client, tool: str, **arguments) -> str:
    result = rpc(client, "tools/call", {"name": tool, "arguments": arguments}).json()["result"]
    assert result["isError"] is True
    return result["content"][0]["text"]


# ---------- The connection ----------

def test_a_client_can_introduce_itself_and_is_told_how_to_read(client):
    res = rpc(client, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})
    result = res.json()["result"]
    assert result["serverInfo"]["name"] == "journal-atlas"
    assert "not a chance of acceptance" in result["instructions"]
    assert len(result["instructions"].split("\n\n")[0]) <= 520, "clients may show only the beginning"


def test_every_tool_only_reads_and_says_so(client):
    tools = {t["name"]: t for t in rpc(client, "tools/list").json()["result"]["tools"]}
    assert set(tools) == set(usage.TOOLS)
    for tool in tools.values():
        hints = tool["annotations"]
        assert tool["title"] and hints["readOnlyHint"] is True and hints["destructiveHint"] is False and hints["openWorldHint"] is False
        assert tool["outputSchema"]["type"] == "object"
        assert not re.search(r"\b\d{3,}\b", tool["description"]), "a count in a description goes out of date"
    required = tools["match_venues"]["inputSchema"]["required"]
    assert set(required) == set(PAPER), "what a small model must answer, if only with null"


def test_another_host_name_or_a_web_page_is_refused(client):
    assert rpc(client, "tools/list", Host="evil.example").status_code == 421
    assert rpc(client, "tools/list", Origin="https://evil.example").status_code == 403


def test_the_public_address_is_among_the_hosts(client):
    assert rpc(client, "tools/list", Host="api.journal-atlas.chroniclecore.com").status_code == 200


def test_opened_in_a_browser_it_leads_to_the_page_about_it(client):
    res = client.get("/mcp", headers={"Accept": "text/html"}, follow_redirects=False)
    assert res.status_code == 307 and res.headers["location"] == mcp_server.DOCS_URL
    res = client.get("/mcp", headers={"Accept": "text/event-stream"})
    assert res.status_code == 405 and res.headers["allow"] == "POST"


def test_the_other_addresses_still_answer(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/no-such-page").json() == {"detail": "Not Found"}


def test_without_a_start_it_says_that_it_is_starting():
    res = TestClient(main.app, base_url="http://127.0.0.1:8000")  # no lifespan
    held, main.MCP._serve = main.MCP._serve, None
    try:
        assert rpc(res, "tools/list").status_code == 503
    finally:
        main.MCP._serve = held


# ---------- What is kept, and what is given away ----------

def test_only_the_number_of_answers_is_kept(client, counted, capfd):
    call(client, "search", query=SECRET)
    refused(client, "match_venues", **{**PAPER, "topics": [SECRET], "budget_amount": 5})
    held = json.dumps(counted.snapshot())
    assert counted.snapshot()["days"][-1]["tools"] == {"search": {"answered": 1, "failed": 0}, "match_venues": {"answered": 0, "failed": 1}}
    out = capfd.readouterr()
    assert "ZEBRA" not in held + out.out + out.err


def test_an_unforeseen_error_gives_its_kind_and_not_what_was_sent(client, monkeypatch, capfd):
    def broken(*_args, **_kw):
        raise ValueError(SECRET)
    monkeypatch.setattr(main, "screen", broken)
    said = refused(client, "match_venues", **PAPER)
    out = capfd.readouterr()
    assert "ZEBRA" not in said + out.out + out.err and "ValueError" in out.err


def test_counts_survive_a_restart_and_a_damaged_file(tmp_path):
    path = tmp_path / "usage.json"
    usage.UsageCounter(path).record_tool("fetch", True)
    assert usage.UsageCounter(path).snapshot()["days"][-1]["tools"] == {"fetch": {"answered": 1, "failed": 0}}
    data = json.loads(path.read_text(encoding="utf-8"))
    next(iter(data["days"].values()))["tools"] = {"fetch": {"answered": "x", SECRET: 1}, SECRET: {"answered": 2}}
    path.write_text(json.dumps(data), encoding="utf-8")
    assert usage.UsageCounter(path).snapshot()["days"][-1]["tools"] == {}
    with pytest.raises(ValueError):
        usage.UsageCounter().record_tool(SECRET, True)


def test_no_answer_holds_a_path_of_the_server(client):
    answers = [call(client, "filter_venues", field="philosophy", no_fee=True), call(client, "match_venues", **PAPER),
               call(client, "fetch", id="venue:synthese")]
    root = main.JOURNALS_ROOT.as_posix()
    said = json.dumps(answers).replace("\\\\", "/")
    assert root not in said and "references/journals" not in said


def test_too_many_requests_are_told_when_to_come_back(client, monkeypatch):
    monkeypatch.setattr(main.MCP.tools, "gate", mcp_server.Gate(per_minute=1))
    call(client, "search", query="synthese")
    assert re.search(r"Try again in \d+ seconds", refused(client, "search", query="synthese"))


def test_a_third_match_at_the_same_time_waits_and_then_is_refused():
    gate = mcp_server.Gate(matches_at_once=1, wait=0.01)
    with gate.slot():
        with pytest.raises(mcp_server.Busy):
            with gate.slot():
                pass
    with gate.slot():
        pass


# ---------- Topics ----------

def test_topic_names_are_exact_read_as_or_not_found(client):
    found = {r["phrase"]: r for r in call(client, "find_topic_names", phrases=[
        "Ethics and Social Impacts of AI", "algorithmic management", "quantum basket weaving", "護理倫理"])["results"]}
    assert found["Ethics and Social Impacts of AI"]["status"] == "exact"
    assert found["algorithmic management"]["status"] == "read_as" and found["algorithmic management"]["names"][0]["venue_count"] > 0
    none = found["quantum basket weaving"]
    assert none["status"] == "none" and none["names"] == [] and none["nearest"]
    assert found["護理倫理"]["status"] == "not_english"


# ---------- Matching ----------

def test_the_list_is_the_one_the_website_gives(client):
    given = call(client, "match_venues", **{**PAPER, "word_count": 9000, "budget_amount": 0, "venue_type": "journals"})
    paper = main.fit_score.Paper(topics=PAPER["topics"], word_count=9000, apc_budget=0)
    page = main.screen(paper, "journals").candidates
    assert [v["name"] for v in given["venues"]] == [js.name for js in page][:len(given["venues"])]
    assert given["status"] == "ranked" and len(given["venues"]) == 10


def test_every_venue_says_how_much_to_trust_it(client):
    for venue in call(client, "match_venues", **PAPER)["venues"]:
        assert venue["tier_meaning"].endswith("Not verified by a person.")
        assert venue["last_verified"] and venue["fee"] and venue["length"] and venue["ai_rule"]
        assert 0 <= venue["coverage"] <= 1 and venue["tied_with"] >= 0 and venue["topic_basis"] == "match"


def test_nothing_stated_means_nothing_applied_and_each_gap_has_a_question(client):
    given = call(client, "match_venues", **PAPER)
    assert given["limits_applied"] == []
    assert {q["attribute"] for q in given["not_stated"]} == {
        "budget_amount", "word_count", "ai_usage", "ethics_approval", "venue_type", "methodology"}
    assert "fee" not in " ".join(row["reason"] for row in given["left_out"])


def test_no_money_and_no_answer_about_money_are_different(client):
    silent = call(client, "match_venues", **PAPER)
    nothing = call(client, "match_venues", **{**PAPER, "budget_amount": 0})
    assert "Fee: the author cannot pay" in nothing["limits_applied"]
    assert any("budget" in row["reason"] for row in nothing["left_out"])
    assert not any("budget" in row["reason"] for row in silent["left_out"])


def test_a_budget_in_another_currency_is_converted_and_one_without_is_refused(client):
    given = call(client, "match_venues", **{**PAPER, "budget_amount": 30000, "budget_currency": "TWD"})
    assert re.search(r"30,000 TWD \(about USD [\d,]+", " ".join(given["limits_applied"]))
    assert "currency" in refused(client, "match_venues", **{**PAPER, "budget_amount": 500})


def test_words_and_characters_are_never_both(client):
    assert "characters" in refused(client, "match_venues", **{**PAPER, "word_count": 8000, "character_count": 15000})


def test_chinese_topics_are_sent_back_to_be_translated(client):
    assert "in English" in refused(client, "match_venues", **{**PAPER, "topics": ["護理倫理"]})


def test_a_theory_paper_is_not_asked_about_participants(client):
    given = call(client, "match_venues", **{**PAPER, "methodology": "conceptual analysis"})
    assert "ethics_approval" not in {q["attribute"] for q in given["not_stated"]}


def test_a_subject_nobody_covers_gives_no_list(client):
    given = call(client, "match_venues", **{**PAPER, "topics": ["quantum basket weaving"]})
    assert given["status"] == "no_topic_match" and given["venues"] == [] and given["topic_readings"][0]["nearest"]


def test_limits_that_leave_nothing_are_not_called_a_missing_subject(client):
    given = call(client, "match_venues", **{**PAPER, "word_count": 900_000, "budget_amount": 0, "venue_type": "conferences",
                                            "topics": ["Hermeneutics and Narrative Identity"]})
    assert given["status"] == "none_left" and given["venues"] == [] and given["left_out"]


def test_why_is_it_not_there(client):
    given = call(client, "match_venues", **{**PAPER, "word_count": 15_000, "check_venues": [
        "venue:information-communication-and-society", "venue:synthese", "venue:no-such-journal"]})
    too_long, off_topic, missing = given["checked"]
    assert too_long["passes"] is False and "word_limit" in too_long["reasons"][0]
    assert off_topic["passes"] is True and "topics" in off_topic["reasons"][0] and off_topic["place"] is None
    assert missing["found"] is False


def test_old_policies_carry_a_warning():
    class Old:
        last_verified = "2025-06-30"
    assert "18 months" in mcp_server._stale(Old, dt.date(2027, 1, 1))
    assert mcp_server._stale(Old, dt.date(2026, 11, 30)) is None
    Old.last_verified = None
    assert mcp_server._stale(Old, dt.date(2027, 1, 1)) is None


# ---------- Filters ----------

def test_filters_need_a_criterion_and_count_what_they_cannot_judge(client):
    assert "at least one" in refused(client, "filter_venues")
    given = call(client, "filter_venues", field="philosophy", no_fee=True, limit=5)
    assert given["total"] > 5 and given["next_offset"] == 5 and len(given["venues"]) == 5
    assert {"criterion": "cost for authors"}.items() <= given["unknown_left_out"][0].items()
    names = [v["name"].casefold() for v in given["venues"]]
    assert names == sorted(names) and "score" not in given["venues"][0]
    assert all(v["field"] == "philosophy" and v["fee"].startswith("usually free") for v in given["venues"])


def test_pages_of_a_list_do_not_overlap(client):
    first = call(client, "filter_venues", field="philosophy", limit=40)
    second = call(client, "filter_venues", field="philosophy", limit=40, offset=40)
    assert not {v["id"] for v in first["venues"]} & {v["id"] for v in second["venues"]}


# ---------- Calls ----------

def test_open_calls_are_open_and_say_where_they_were_read(client):
    given = call(client, "find_calls", limit=25)
    rows = given["venue_page_calls"] + given["listing_site_calls"]
    assert rows and len(rows) <= 25
    for row in rows:
        assert max(d["days_left"] for d in row["deadlines"]) >= 0
        assert row["source_url"].startswith("http") and row["fee"] and row["ai_rule"]
    assert call(client, "fetch", id=rows[0]["id"])["title"][:40] == rows[0]["title"][:40]


def test_a_list_of_calls_is_short_enough_to_be_read(client):
    """An assistant read six pages of 25 in a trial, each of them mostly policy text."""
    given = call(client, "find_calls", terms=["ethics", "technology"], limit=25)
    rows = given["venue_page_calls"] + given["listing_site_calls"]
    assert len(rows) == 25
    assert all(len(row["ai_rule"]) <= 250 for row in rows)


def test_free_venues_only(client):
    given = call(client, "find_calls", no_fee=True, limit=25)
    for row in given["venue_page_calls"] + given["listing_site_calls"]:
        assert row["fee"].startswith("usually free")


def test_a_call_that_has_passed_is_not_given(client):
    gone = next(c for c in main.calls.CALLS if c["deadline"] < main.calls.today())
    assert "no longer listed" in refused(client, "fetch", id=f"call:{gone['id']}")


# ---------- Search and fetch ----------

@pytest.mark.parametrize("query, first", [
    ("Synthese", "venue:synthese"), ("0039-7857", "venue:synthese"), ("BIT", "venue:behaviour-and-information-technology"),
    ("philosophy of science", "venue:philosophy-of-science"), ("臺灣社會學刊", "venue:taiwanese-journal-of-sociology")])
def test_a_venue_is_found_by_what_people_call_it(client, query, first):
    results = call(client, "search", query=query)["results"]
    assert results[0]["id"] == first and set(results[0]) == {"id", "title", "url"}


def test_a_venue_that_ended_says_so_everywhere(client):
    entry = next(e for e in main.the_corpus().entries if e.data.get("publication_status") == "ceased")
    results = call(client, "search", query=entry.name)["results"]
    assert next(r for r in results if r["id"] == f"venue:{entry.slug}")["title"].endswith("(ceased publication)")
    record = call(client, "fetch", id=f"venue:{entry.slug}")
    assert "PUBLICATION STATUS: ceased" in record["text"][:600] and record["metadata"]["publication_status"] == "ceased"


def test_a_record_begins_with_what_it_rests_on_and_names_its_blanks(client):
    record = call(client, "fetch", id="venue:behaviour-and-information-technology")
    text = record["text"]
    assert text.index("Evidence tier:") < text.index("Fee for authors:") < text.index("### Peer Review") < text.index("## Blank in the entry")
    assert "desk rejections included" in text, "a figure keeps what qualifies it"
    assert "https://" in text and "*(pending)*" not in text and "Changelog" not in text


def test_no_record_is_longer_than_promised():
    tools = main.MCP.tools or mcp_server.Tools(main)
    longest = max((len(mcp_server.venue_text(e, main.the_corpus(), dt.date(2027, 1, 1))[0]), e.slug) for e in main.the_corpus().entries if e.parsed)
    assert longest[0] <= mcp_server.TEXT_CHARS, longest
    assert tools.index()["by_slug"]


def test_an_unknown_id_is_explained(client):
    said = refused(client, "fetch", id="venue:no-such-journal")
    assert "search returns them" in said and "has no entry" in said
