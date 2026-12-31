#!/usr/bin/env python3
"""Write the screening result shown in the home page's product shot.

The home page shows what the tool returns, the way the sibling product pages
show a real replay rather than a mock-up. This runs the real screening stage
(fit_score over the corpus on disk, no language model involved) for one fixed,
neutral example paper and writes the top candidates to
demo/frontend/src/sample/screening-sample.json, with the corpus version and the
date, so the page can caption exactly what the picture is.

The model's reading of the paper is a recorded one, hero_reading.json, with its
date and model. Readings of one text differ, so it holds the most frequent of
twenty. Those were not made with the search's own call (hero_reading.json says
how), and a search can read the text differently and give another list. The ranking, scores, tiers, coverage and topic
counts are the script's real output. Re-run it whenever the corpus changes, and
record the readings again when the text, the prompt or the model changes:

    python demo/backend/make_hero_sample.py
"""

from __future__ import annotations

import asyncio
import datetime as _dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import main  # noqa: E402
import fit_score  # noqa: E402

READING = json.loads((Path(__file__).resolve().parent / "hero_reading.json").read_text(encoding="utf-8"))
OUT = Path(__file__).resolve().parents[1] / "frontend" / "src" / "sample" / "screening-sample.json"
SHOWN = 3


class Recorded:
    """Answers with the recorded reading, so that it passes through the same
    steps as a live one."""

    async def consider(self, *args, **kwargs):
        return await self.extract(*args, **kwargs)

    async def extract(self, prompt: str, schema: dict) -> dict:
        return READING["answer"]


def read_example() -> fit_score.Paper:
    return asyncio.run(main.read_paper(Recorded(), READING["description"])).paper


def main_() -> None:
    paper = read_example()
    # A neutral example, unrelated to any manuscript of the maintainer; the
    # Chinese page shows the same text, translated.
    example = {
        "description": READING["description"],
        "description_zh": READING["description_zh"],
        "paper": {"topics": list(paper.topics), "methodology": paper.methodology,
                  "word_count": paper.word_count, "apc_budget": paper.apc_budget},
        "read": READING["date"],
    }
    ranked = main.screen_candidates(paper)
    ties = main.tie_sizes(ranked)
    cards = []
    for c in ranked[:SHOWN]:
        card = main.build_evidence_card(c.path)
        cards.append({
            "name": c.name,
            "score": round(c.score, 1),
            "coverage": fit_score.score_coverage(c.dimension_scores, fit_score.DEFAULT_WEIGHTS),
            "tied_with": ties.get(c.name, 1) - 1,
            # Only what the picture shows. The full evidence card carries
            # free-text identity fields (a publisher cell can quote source URLs),
            # and everything in this file is bundled into the page.
            "tier": card["tier"],
            "disputes": card["disputes"],
            "top_topics": card["top_topics"],
        })
    version = main.VERSION or {}
    out = {
        "generated": _dt.date.today().isoformat(),
        "corpus": version.get("corpus_describe") or version.get("corpus_commit"),
        "returned": len(ranked),  # the screening returns its top N; this is N, not the corpus size
        "example": example,
        "candidates": cards,
        # What the tool lists back as "not stated, so not applied" for this example,
        # in the backend's own words (it does not translate them).
        "unstated": main.unstated_constraints(paper),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(cards)} of {len(ranked)} candidates)")
    for c in cards:
        print(f"  {c['score']:5.1f}  {round(c['coverage'] * 100):3d}%  {c['tier'][:22]:22s}  {c['name']}")


if __name__ == "__main__":
    main_()
