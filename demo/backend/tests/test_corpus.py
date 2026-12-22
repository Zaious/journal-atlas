"""The entries are parsed once, and what a card prints from them is clean."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import corpus  # noqa: E402
import fit_score  # noqa: E402
import main  # noqa: E402


def test_the_corpus_is_parsed_once(monkeypatch):
    """Screening, cards, coverage and follow-ups read no file after the first
    parse; each used to read all of them, on the event loop."""
    main.the_corpus()

    def no_reading(*_a, **_k):
        raise AssertionError("read a corpus file during a request")

    monkeypatch.setattr(Path, "read_text", no_reading)
    monkeypatch.setattr(fit_score, "parse_journal_file", no_reading)
    paper = fit_score.Paper(topics=["Embodied and Extended Cognition"], methodology="qualitative")
    found = main.screen(paper)
    assert len(found.candidates) == main.TOP_N_SCREEN
    for c in found.candidates:
        main.candidate_card(paper, c, 0)
    main.build_synthesis_prompt("x", paper, found.candidates, None, found.fallbacks)
    main.build_followup_prompt(main.FollowupRequest(
        paper_description="x", recommendation="y", question="z",
        candidate_names=[c.name for c in found.candidates]))
    main.compute_coverage()


def test_another_root_is_read_again_when_a_file_changes(tmp_path):
    (tmp_path / "a.md").write_text("# One\n", encoding="utf-8")
    assert corpus.load(tmp_path, watch=True).entries[0].name == "One"
    assert corpus.load(tmp_path, watch=True) is corpus.load(tmp_path, watch=True)
    (tmp_path / "a.md").write_text("# Another\n", encoding="utf-8")
    assert corpus.load(tmp_path, watch=True).entries[0].name == "Another"


def test_every_card_shows_a_clean_publisher_issn_and_address():
    """W6: 32 cards linked to an address with a note in it, 169 printed research
    notes as the publisher and 99 as the ISSN."""
    bad = []
    for e in main.the_corpus().entries:
        card = main.build_evidence_card(e.path)
        p = card["publisher"]
        if p is not None and (re.search(r"https?:|\]\(|[*`|\[\]]|crossref|openalex|\bread 20|\bsource\b", p, re.I)
                              or not p or p != p.strip() or p.count("(") != p.count(")")):
            bad.append((e.slug, "publisher", p))
        if card["issn"] is not None and not re.fullmatch(r"\d{4}-\d{3}[\dX]", card["issn"]):
            bad.append((e.slug, "issn", card["issn"]))
        if card["url"] is not None and (not re.fullmatch(r"https?://[^\s|<>*\[\]]+", card["url"])
                                        or card["url"].count("(") != card["url"].count(")")):
            bad.append((e.slug, "url", card["url"]))
        # Cleaning must not empty a cell that names something.
        for key, raw in (("publisher", e.identity.get("Publisher")), ("url", e.identity.get("URL"))):
            if raw and card[key] is None:
                bad.append((e.slug, key, f"lost: {raw[:80]}"))
    assert not bad, bad[:20]


@pytest.mark.parametrize("cell,shown", [
    ("Wiley. Crossref names Blackwell ([source](https://api.crossref.org/x), read 2026-11-24)", "Wiley"),
    ("Association for Computing Machinery (ACM)", "Association for Computing Machinery (ACM)"),
    ("**Sage** (https://journals.sagepub.com/x)", "Sage"),
    ("[Elsevier](https://elsevier.com); acquired 2019", "Elsevier"),
    ('Crossref publisher string "American Anthropological Association"', "American Anthropological Association"),
    (None, None),
])
def test_publisher_cells(cell, shown):
    assert corpus.clean_publisher(cell) == shown


@pytest.mark.parametrize("cell,shown", [
    ("1234-567x (Crossref)", "1234-567X"),
    ("None: the print ISSN 1234-5678 belongs to the older title", None),
    ("\u2014", None),
])
def test_issn_cells(cell, shown):
    assert corpus.clean_issn(cell) == shown


@pytest.mark.parametrize("cell,shown", [
    ("https://a.example/x (returned 403, see notes)", "https://a.example/x"),
    ("<https://a.example/x>.", "https://a.example/x"),
    ("https://a.example/(S(1))/x)", "https://a.example/(S(1))/x"),
    ("no site found", None),
    ("https://localhost", None),
])
def test_url_cells(cell, shown):
    assert corpus.clean_url(cell) == shown


PREPRINT = "## Policies\n\n### Preprint Policy\n\n| Stage | Allowed? | Notes |\n|---|---|---|\n| Pre-submission | %s | |\n| Under review | No updates | |\n"


@pytest.mark.parametrize("cell,stance", [
    ("No", "refused"),
    ("**No** for this journal, per its own guidelines", "refused"),
    ("No, by the wording", "refused"),
    ("Not permitted", "refused"),
    ("Not prohibited", None),
    ("No statement found", None),
    ("No rule on the page", None),
    ("Yes", None),
    ("*(pending)*", None),
    ("Discouraged", "conditions"),
])
def test_only_a_clear_no_is_a_refusal(tmp_path, cell, stance):
    path = tmp_path / "x.md"
    path.write_text("# X\n\n" + PREPRINT % cell, encoding="utf-8")
    assert corpus.read_entry(path).preprint_stance == stance


def test_the_known_refusals_are_found_and_no_flood_of_others():
    refused = {e.slug for e in main.the_corpus().entries if e.preprint_stance == "refused"}
    assert {"ratio", "game-studies"} <= refused
    assert len(refused) < 20, sorted(refused)


def test_fallback_chains_lead_to_entries():
    read = main.the_corpus()
    links = [f for e in read.entries for f in e.fallbacks if f.target]
    assert len(links) > 200
    assert all(f.target in read.by_path for f in links)
