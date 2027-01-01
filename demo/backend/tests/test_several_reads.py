"""A paper is read three times, and the topics that two reads share are kept."""

from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import main  # noqa: E402
import providers  # noqa: E402
import spend  # noqa: E402
from test_events import COMPLETE  # noqa: E402

WATER, TAX, FARMS, TOWNS = ("Water resources management and optimization", "Environmental law and policy",
                            "Agricultural Innovations and Practices", "Water Governance and Infrastructure")


class Reader:
    """Gives one prepared answer a call: topics, an error, or topics after some seconds."""
    name, extraction_model, synthesis_model, reads = "fake", "fake-model", "fake-model", 3

    def __init__(self, *answers):
        self.answers, self.asked, self.stopped = list(answers), 0, 0

    async def extract(self, prompt, schema, meter=None):
        self.asked += 1
        answer = self.answers[self.asked - 1]
        try:
            if isinstance(answer, tuple):
                await asyncio.sleep(answer[0])
                answer = answer[1]
        except asyncio.CancelledError:
            self.stopped += 1
            raise
        if isinstance(answer, Exception):
            raise answer
        return {**COMPLETE, "topics": answer}


def topics_of(provider, **how) -> list[str]:
    return asyncio.run(main.read_paper(provider, "A paper on a water tax.", **how)).paper.topics


def test_a_topic_that_only_one_read_names_is_left_out():
    provider = Reader([WATER, TOWNS, TAX], [TAX, WATER], [WATER, FARMS])
    assert topics_of(provider) == [WATER, TAX] and provider.asked == 3


def test_a_topic_named_twice_in_one_read_is_one_vote():
    assert main.agreed_topics([[WATER, TOWNS, TOWNS], [WATER], [WATER]]) == [WATER]


def test_reads_that_share_nothing_leave_the_first():
    assert main.agreed_topics([[WATER], [TAX], [FARMS]]) == [WATER]


def test_two_reads_are_no_majority():
    assert main.agreed_topics([[WATER, TAX], [WATER]]) == [WATER, TAX]


def test_a_read_that_fails_costs_the_visitor_nothing(capsys):
    provider = Reader(providers.ModelError("empty", "no text"), [WATER, TAX], [WATER])
    assert topics_of(provider) == [WATER, TAX]
    assert "in one of the reads of a paper: empty" in capsys.readouterr().err


def test_when_every_read_fails_the_search_fails():
    with pytest.raises(providers.ModelError):
        topics_of(Reader(*[providers.ModelError("empty")] * 3))


def test_a_slow_read_is_not_waited_for(monkeypatch):
    monkeypatch.setattr(main, "READ_WAIT_SECONDS", 0.05)
    provider = Reader([WATER, TAX], [WATER], (30, [FARMS]))
    began = time.monotonic()
    assert topics_of(provider) == [WATER, TAX]
    assert time.monotonic() - began < 15 and provider.stopped == 1


def test_a_visitor_who_leaves_stops_every_read():
    provider = Reader(*[(30, [WATER])] * 3)

    async def leave():
        task = asyncio.create_task(main.read_paper(provider, "A paper."))
        while provider.asked < 3:
            await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(leave())
    assert provider.stopped == 3


def test_a_direction_is_read_once():
    provider = Reader([WATER, TAX])
    topics_of(provider, start="direction")
    assert provider.asked == 1


def test_who_is_asked_how_often(monkeypatch):
    assert providers.AnthropicProvider.reads == 3 and not hasattr(providers.GeminiProvider, "reads")
    assert spend.Tab(Reader(), spend.Ledger(1)).reads == 3
