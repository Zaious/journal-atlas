"""The submission-language rules as the demo applies them. The rules themselves
are fit_score's and tested there; this checks the extraction default, the
pass-through, and what each result and the left-out line carry. Fixture entries
only."""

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
        "both": ("測試季刊", "Journal", row % "Chinese (Traditional), English"
                 + "| **English Share of Research Articles** | 2 of 40 (5%), 2021–2025 |\n", 10),
        "none": ("Unverified Test", "Journal", "", 20),
    }.items():
        (folder / f"{slug}.md").write_text(ENTRY % args, encoding="utf-8")
    monkeypatch.setattr(main, "JOURNALS_ROOT", tmp_path)


class FakeProvider:
    def __init__(self, **extracted):
        self.data = {"topics": ["Embodied Cognition"], "methodology": None, **extracted}

    async def consider(self, *args, **kwargs):
        return await self.extract(*args, **kwargs)

    async def extract(self, prompt, schema):
        return self.data

    async def stream(self, prompt):
        self.prompt = prompt
        yield "ok"


def screening_event(monkeypatch, provider) -> dict:
    monkeypatch.setattr(main, "PROVIDER", provider)

    async def run():
        req = main.RecommendRequest(paper_description="一篇論文", skip_clarify=True)
        return [chunk async for chunk in main._sse_recommend(req, {}, main.spend.Tab(provider, main.spend.Ledger(0)))]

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
    assert [c["name"] for c in data["candidates"]] == ["Revue Test", "English Test", "Unverified Test", "測試季刊"]
    assert [c["language_class"] for c in data["candidates"]] == [
        "english-and-other", "english-only", "unverified", "english-and-other"]
    assert data["candidates"][0]["submission_languages"] == [
        {"name": "English", "code": "en"}, {"name": "French", "code": "fr"}]
    assert [c["english_share"] for c in data["candidates"]] == [None, None, None, "2 of 40 (5%), 2021–2025"]
    assert data["left_out_for_language"]["count"] == 2
    assert data["left_out_for_language"]["groups"] == [
        {"kind": "language", "languages": [{"name": "Chinese", "code": "zh"}], "count": 2}]
    assert "English and other languages: English, French" in provider.prompt


def test_each_candidate_says_whether_its_topics_match(corpus, monkeypatch):
    folder = main.JOURNALS_ROOT / "education"
    other = ENTRY % ("Logic Test", "Journal", "", 40)
    (folder / "logic.md").write_text(other.replace("Embodied Cognition", "Logic"), encoding="utf-8")
    (folder / "bare.md").write_text(other.split("## Subject")[0].replace("Logic Test", "Bare Test"), encoding="utf-8")

    def bases_and_headers(**answer):
        provider = FakeProvider(**answer)
        data = screening_event(monkeypatch, provider)
        lines = [line for line in provider.prompt.splitlines() if line.startswith("=== ")]
        return ({c["name"]: c["topic_basis"] for c in data["candidates"]},
                lambda name: next(line for line in lines if line.startswith(f"=== {name} ")), provider.prompt)

    # Venues match, so those that do not are not listed beside them.
    basis, header, prompt = bases_and_headers()
    assert basis and set(basis.values()) == {"match"} and not {"Logic Test", "Bare Test"} & set(basis)
    assert "topic match: matches" in header("English Test") and "never call it a topical fit" in prompt
    basis, header, _ = bases_and_headers(topics=["zzz nothing here"])
    assert (basis["Logic Test"], basis["Bare Test"]) == ("none", "no-data")
    assert "topic match: none" in header("Logic Test") and "topic match: unknown" in header("Bare Test")


def test_a_character_limit_keeps_its_unit_and_rules_nothing_out(corpus, monkeypatch):
    path = main.JOURNALS_ROOT / "education" / "both.md"
    path.write_text(path.read_text(encoding="utf-8") + "\n## Format\n\n| Aspect | Detail |\n|---|---|\n"
                    "| **Word limit** | 20,000字 |\n", encoding="utf-8")
    provider = FakeProvider(word_count=30_000)
    data = screening_event(monkeypatch, provider)
    assert "測試季刊" in [c["name"] for c in data["candidates"]]
    assert "20,000 characters (字) in Chinese" in provider.prompt
    data = screening_event(monkeypatch, FakeProvider(character_count=30_000, manuscript_languages=["Chinese"]))
    assert "測試季刊" not in [c["name"] for c in data["candidates"]]


def test_a_length_in_characters_is_a_stated_length():
    paper, _ = asyncio.run(main.extract_paper(
        FakeProvider(character_count=18_000, manuscript_languages=["Chinese"]), "x"))
    assert not any("word count" in line for line in main.unstated_constraints(paper))


def test_a_venue_type_the_author_ruled_out_is_not_counted(corpus, monkeypatch):
    data = screening_event(monkeypatch, FakeProvider(venue_type="journals"))
    assert data["left_out_for_language"]["count"] == 1


def test_writing_in_both_languages_leaves_nothing_out(corpus, monkeypatch):
    data = screening_event(monkeypatch, FakeProvider(manuscript_languages=["English", "Chinese"]))
    assert len(data["candidates"]) == 6
    assert data["left_out_for_language"]["count"] == 0


@pytest.mark.parametrize("choice,last,count", [("last", "測試季刊", 2), ("exclude", "Unverified Test", 4)])
def test_multilingual_preference_passes_through(corpus, monkeypatch, choice, last, count):
    data = screening_event(monkeypatch, FakeProvider(multilingual_venues=choice))
    assert data["candidates"][-1]["name"] == last
    assert data["left_out_for_language"]["count"] == count


def test_quotation_marks_copied_by_the_model_are_dropped():
    class Quoting:
        async def consider(self, *args, **kwargs):
            return await self.extract(*args, **kwargs)

        async def extract(self, prompt, schema):
            return {"topics": ['"Kantian Philosophy"', "Hume's philosophy"], "methodology": '"theoretical"',
                    "multilingual_venues": '"exclude"', "venue_type": '"journals"',
                    "manuscript_languages": ['"English"'], "sensitive_content": [], "fields": ['"philosophy"'],
                    "word_count": 8000}

    paper, venue_type = asyncio.run(main.extract_paper(Quoting(), "text"))
    assert paper.multilingual_venues == "exclude"
    assert venue_type == "journals"
    assert paper.manuscript_languages == ["English"]
    assert paper.topics == ["Kantian Philosophy", "Hume's philosophy"]
    assert paper.methodology == "theoretical"
    assert paper.word_count == 8000
