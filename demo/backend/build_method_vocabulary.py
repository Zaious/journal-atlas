#!/usr/bin/env python3
"""Build the list of method names the demo's extraction may answer with.

fit_score.score_methodology() looks for the paper's method inside the names of
a journal's Methodological Preferences rows. Without this list the model wrote
its own phrase ("qualitative semi-structured interviews"), which is inside no
row name, and the method silently did not count (2026-12-22). The list is the
rows' own names, the ones that reach the most journals first, so that "the
first one that fits" is also the most useful answer.

Run whenever references/journals/**/*.md changes:
    python build_method_vocabulary.py
tests/test_paper_input.py fails while the committed file is stale.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SKILL_SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "journal-atlas" / "scripts"
sys.path.insert(0, str(SKILL_SCRIPTS))
import fit_score  # noqa: E402 - reuse its table parser, don't reimplement

JOURNALS_ROOT = SKILL_SCRIPTS.parent / "references" / "journals"
OUTPUT_PATH = Path(__file__).resolve().parent / "method_vocabulary.json"

# A longer name is a sentence about one journal, not a method to choose.
MAX_NAME = 60
# A name that one journal alone uses says little and is sent with every search.
MIN_JOURNALS = 2


def collect_methods() -> list[str]:
    tables = []
    for path in sorted(JOURNALS_ROOT.rglob("*.md")):
        if path.name != "TEMPLATE.md":
            tables.append(list(fit_score._extract_methodology_scores(path.read_text(encoding="utf-8"))))
    names = {re.sub(r"\s*\(added row\)$", "", key).strip() for table in tables for key in table}
    names = {n for n in names if n and len(n) <= MAX_NAME}
    reach = {n: sum(any(n in key for key in table) for table in tables) for n in names}
    return sorted((n for n in names if reach[n] >= MIN_JOURNALS), key=lambda n: (-reach[n], n))


def main() -> None:
    methods = collect_methods()
    OUTPUT_PATH.write_text(json.dumps(methods, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(methods)} method names to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
