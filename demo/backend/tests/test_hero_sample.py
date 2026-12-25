"""The home page's example is ranked from a recorded reading, not from topics set by hand."""

import json
from pathlib import Path

import make_hero_sample as hero

SAMPLE = json.loads(hero.OUT.read_text(encoding="utf-8"))


def test_the_recorded_reading_is_the_most_frequent_one():
    times = [r["times"] for r in hero.READING["readings"]]
    assert times[0] == max(times) and times.count(times[0]) == 1
    assert hero.READING["readings"][0]["topics"] == hero.READING["answer"]["topics"]
    assert hero.READING["date"] and hero.READING["model"]


def test_the_page_shows_the_text_and_the_reading_that_were_recorded():
    example = SAMPLE["example"]
    assert example["description"] == hero.READING["description"]
    assert example["description_zh"] == hero.READING["description_zh"]
    assert example["paper"]["topics"] == hero.read_example().topics == hero.READING["answer"]["topics"]
    assert example["read"] == hero.READING["date"]
    assert SAMPLE["generated"] >= example["read"]


def test_the_page_names_no_model():
    assert hero.READING["model"] not in Path(hero.OUT).read_text(encoding="utf-8")
