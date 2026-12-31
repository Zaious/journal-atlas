"""The conditions that a call's own page states and a publisher's list does not."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_call_pages as check  # noqa: E402
from cfp import fetch  # noqa: E402

A, B, C = (f"https://link.springer.com/collections/{k}" for k in "abc")


@pytest.mark.parametrize("words", [
    "Abstracts of 150 words should be sent by June 1, 2026.",
    "Proposals (up to 1,000 words) are due on 30 May 2026.",
    "This special issue only invites participants of the meeting to submit.",
    "Only papers from the seminar are eligible.",
    "This is an invitation-only collection.",
    "Prospective contributors should first submit an abstract to the editors.",
    "Authors of selected papers presented at the workshop may extend them.",
])
def test_a_condition_is_shown(words):
    assert check.passages("Doors and windows. " + words)


@pytest.mark.parametrize("words", [
    "Papers on doors are welcome until 31 May 2027.",
    "Meaning in embodied and abstract processing of metaphors.",
    "The article has an abstract, tables and references.",
])
def test_ordinary_words_are_not(words):
    assert check.passages("Doors and windows. " + words) == []


def test_markup_and_scripts_are_left_out_and_a_page_shows_a_few_places():
    assert check.text_of("<script>abstracts due May 2027</script><p>Doors &amp;\n windows</p>") == "Doors & windows"
    assert len(check.passages("Abstracts are due on 1 May 2027. ".ljust(400) * 9)) == check.MAX_SHOWN


def call(key, url, status="open", site="springer"):
    return {"id": key, "title": key, "status": status, "deadline": "2027-05-01", "sources": [{"site": site, "url": url}]}


def test_only_open_calls_of_these_sites_without_a_correction_are_read():
    calls = [call("a", A), call("b", B), call("c", C, status="expired"), call("d", "https://example.org/d", site="elsevier")]
    assert [c["id"] for c, _ in check.to_read(calls, {B}, check.SITES)] == ["a"]


@pytest.fixture()
def data(tmp_path, monkeypatch):
    (tmp_path / "calls.json").write_text(json.dumps({"calls": [call("a", A), call("b", B)]}), encoding="utf-8")
    (tmp_path / "overrides.json").write_text(json.dumps({"calls": []}), encoding="utf-8")
    asked = []

    def web(url):
        asked.append(url)
        return web.answers.get(url, (200, "<p>User-agent: *</p>" if url.endswith("robots.txt") else "<p>Abstracts are due on 1 May 2026.</p>"))

    web.answers = {}
    real = fetch.Fetcher
    monkeypatch.setattr(check.fetch, "Fetcher", lambda cache_dir, delay: real(cache_dir=cache_dir, delay=delay, transport=web, sleep=lambda s: None))
    return ["--dir", str(tmp_path), "--cache-dir", str(tmp_path / "cache")], asked, web


def test_a_page_is_shown_once_and_again_only_when_asked(data, capsys):
    args, _asked, _web = data
    assert check.main(args) == 0 and "2 with something to look at" in capsys.readouterr().out
    assert check.main(args) == 0 and "0 with something to look at" in capsys.readouterr().out
    assert check.main([*args, "--all"]) == 0 and "2 with something to look at" in capsys.readouterr().out


def test_a_site_that_refuses_is_asked_nothing_more(data, capsys):
    args, asked, web = data
    web.answers = {A: (403, "no")}
    assert check.main(args) == 1
    assert B not in asked and "1 not read" in capsys.readouterr().out
