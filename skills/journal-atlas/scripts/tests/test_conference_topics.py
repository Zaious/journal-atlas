"""spine/conference_topics.py: counting OpenAlex groups and writing the table the scorer reads."""

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "spine"))

import conference_topics as ct  # noqa: E402
import fit_score  # noqa: E402

CONFERENCES = SCRIPTS.parent / "references" / "journals" / "conferences"


def group(key, name, count):
    return {"key": f"https://openalex.org/{key}" if key.startswith("T") else key,
            "key_display_name": name, "count": count}


def test_editions_are_added_up_and_papers_without_a_topic_are_kept_apart():
    found, with_topic, topics = ct.tally([
        group("T1", "Topic Modeling", 30), group("unknown", "unknown", 5),
        group("T1", "Topic Modeling", 10), group("T2", "Speech and dialogue systems", 5)])
    assert (found, with_topic) == (50, 45)
    assert topics == {"Topic Modeling": 40, "Speech and dialogue systems": 5}


def test_topics_below_openalex_cut_count_in_the_total_but_get_no_row():
    _, with_topic, topics = ct.tally([group("T1", "Topic Modeling", 30), group("rest", "(rest)", 20)])
    assert with_topic == 50
    assert list(topics) == ["Topic Modeling"]


def test_scorer_reads_the_table_as_n_of_m():
    _, with_topic, topics = ct.tally([group("T1", "Social Media and Politics", 30), group("T2", "Speech (XAI)", 20),
                                      group("T3", "Third", 1)])
    entry = "## Subject Density\n\n### Top Topics (last 5 years)\n\n" + ct.table(topics, with_topic, rows=2)
    assert fit_score._extract_topic_shares(entry) == [
        ("Social Media and Politics", 30, 51), ("Speech (XAI)", 20, 51)]
    assert fit_score._extract_top_topics(entry) == [
        ("Social Media and Politics", 30), ("Speech (XAI)", 20)]


def test_filter_means_the_same_on_a_snapshot_extract():
    assert ct.where("doi_starts_with:10.1145/3544548") == (
        "(starts_with(doi, ?))", ["https://doi.org/10.1145/3544548"])
    assert ct.where("primary_location.source.id:S1,biblio.volume:35,biblio.issue:!18") == (
        "(source = ? and volume = ? and issue is distinct from ?)", ["S1", "35", "18"])


def test_every_conference_entry_has_editions():
    assert {p.stem for p in CONFERENCES.rglob("*.md")} <= set(ct.EDITIONS) | set(ct.BY_TITLE)
    assert all(e and all(e.values()) for e in ct.EDITIONS.values())


def test_the_topic_called_topic_modeling_is_not_a_table_header():
    table = """### Top Topics

| Topic | Article Count | Articles 2021–2025 |
|---|---|---|
| Topic Modeling | 121 | 121 of 2012 |

## Next
"""
    assert fit_score._extract_topic_shares(table) == [("Topic Modeling", 121, 2012)]
