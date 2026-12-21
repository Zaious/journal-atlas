"""The submission-language rules as the demo applies them. The rules themselves
are fit_score's and tested there; this checks the extraction default, the
pass-through, and what each result and the left-out line carry. Fixture entries
only: no real entry has a Submission Languages row yet (2026-12-21)."""

import asyncio
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main  # noqa: E402
import providers  # noqa: E402

ENTRY = """# %s

## Identity

| Field | Value |
|---|---|
| **Venue type** | %s |
%s
## Subject Density

### Top Topics

| Topic | Article Count |
|---|---|
| Embodied Cognition | %d |
"""


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    folder = tmp_path / "education"
    folder.mkdir()
    row = "| **Submission Languages** | %s ([source](https://example.org), read 2026-12-21) |\n"
    for slug, args in {
        "zh": ("測試教育研究集刊", "Journal", row % "Chinese (Traditional)", 50),
        "zh-conf": ("測試研討會", "Conference", row % "Chinese (Traditional)", 50),
        "fr": ("Revue Test", "Journal", row % "English, French", 45),
        "en": ("English Test", "Journal", row % "English", 30),
        "none": ("Unverified Test", "Journal", "", 20),
    }.items():
        (folder / f"{slug}.md").write_text(ENTRY % args, encoding="utf-8")
    monkeypatch.setattr(main, "JOURNALS_ROOT", tmp_path)


class FakeProvider:
    def __init__(self, **extracted):
        self.data = {"topics": ["Embodied Cognition"], "methodology": None, **extracted}

    async def extract(self, prompt, schema):
        return self.data

    async def stream(self, prompt):
        self.prompt = prompt
        yield "ok"


def screening_event(monkeypatch, provider) -> dict:
    monkeypatch.setattr(main, "PROVIDER", provider)

    async def run():
        req = main.RecommendRequest(paper_description="一篇論文", skip_clarify=True)
        return [chunk async for chunk in main._sse_recommend(req, {})]

    for chunk in asyncio.run(run()):
        data = json.loads(chunk.split("data: ", 1)[1])
        if data.get("stage") == "screening" and data.get("status") == "done":
            return data
    raise AssertionError("no screening result")


@pytest.mark.parametrize("extracted", [
    {}, {"manuscript_languages": None, "multilingual_venues": None}, {"manuscript_languages": []},
    {"manuscript_languages": "null", "multilingual_venues": "no idea"}, {"manuscript_languages": 7},
])
def test_an_unstated_language_means_english(extracted):
    paper, _ = asyncio.run(main.extract_paper(FakeProvider(**extracted), "一篇論文"))
    assert paper.manuscript_languages == ["English"]
    assert paper.multilingual_venues == "include"


def test_stated_languages_pass_through():
    paper, _ = asyncio.run(main.extract_paper(
        FakeProvider(manuscript_languages=["English", "Chinese"], multilingual_venues="Last"), "x"))
    assert paper.manuscript_languages == ["English", "Chinese"]
    assert paper.multilingual_venues == "last"


def test_the_schema_leaves_the_fields_optional_and_nullable():
    assert not {"manuscript_languages", "multilingual_venues"} & set(main.PAPER_SCHEMA["required"])
    out = providers.to_gemini_schema(main.PAPER_SCHEMA)["properties"]["manuscript_languages"]
    assert (out["type"], out["nullable"], out["items"]) == ("array", True, {"type": "string"})


def test_default_leaves_out_and_counts_and_labels(corpus, monkeypatch):
    provider = FakeProvider()
    data = screening_event(monkeypatch, provider)
    assert [c["name"] for c in data["candidates"]] == ["Revue Test", "English Test", "Unverified Test"]
    assert [c["language_class"] for c in data["candidates"]] == ["english-and-other", "english-only", "unverified"]
    assert data["candidates"][0]["submission_languages"] == [
        {"name": "English", "code": "en"}, {"name": "French", "code": "fr"}]
    assert data["left_out_for_language"]["count"] == 2
    assert data["left_out_for_language"]["groups"] == [
        {"kind": "language", "languages": [{"name": "Chinese", "code": "zh"}], "count": 2}]
    assert "English and other languages: English, French" in provider.prompt


def test_a_venue_type_the_author_ruled_out_is_not_counted(corpus, monkeypatch):
    data = screening_event(monkeypatch, FakeProvider(venue_type="journals"))
    assert data["left_out_for_language"]["count"] == 1


def test_writing_in_both_languages_leaves_nothing_out(corpus, monkeypatch):
    data = screening_event(monkeypatch, FakeProvider(manuscript_languages=["English", "Chinese"]))
    assert len(data["candidates"]) == 5
    assert data["left_out_for_language"]["count"] == 0


@pytest.mark.parametrize("choice,last,count", [("last", "Revue Test", 2), ("exclude", "Unverified Test", 3)])
def test_multilingual_preference_passes_through(corpus, monkeypatch, choice, last, count):
    data = screening_event(monkeypatch, FakeProvider(multilingual_venues=choice))
    assert data["candidates"][-1]["name"] == last
    assert data["left_out_for_language"]["count"] == count
