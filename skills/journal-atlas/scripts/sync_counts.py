#!/usr/bin/env python3
"""Keep the corpus counts that the documentation states as current in step
with the corpus.

The documents say "493 entries", "114 Sourced" and so on in prose, and every
batch of new entries left some of those sentences behind: on 2026-11-25 the
README still said "current 399 entries" and "163 entries (Sourced +
Estimated)" a month after both had changed, after several manual "update the
numbers" passes. A count that is stated as *current* is therefore wrapped in an
invisible marker and written by this script, never by hand:

    scales from current <!--n:total-->493<!--/n--> entries

Dated, historical figures ("deployed 2026-07-30 with 399 entries", the paper's
Table 1) are deliberately NOT marked: they describe a past state and must not
move.

    python skills/journal-atlas/scripts/sync_counts.py           # rewrite the marked counts
    python skills/journal-atlas/scripts/sync_counts.py --check   # exit 1 if any is stale (CI)

tests/test_sync_counts.py runs the check, so a stale or unknown marker fails CI.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import fit_score  # noqa: E402

SKILL = SCRIPTS.parent
REPO = SKILL.parents[1]
JOURNALS = SKILL / "references" / "journals"

# Every document that states current counts. A marker in any other file is not
# checked, so add the file here when you add a marker to it.
DOCUMENTS = [
    "README.md",
    "README.zh-Hant.md",
    "SEED_DATA_QUALITY.md",
    "docs/status/PROJECT_COMPLETION.md",
    # Sections moved out of the READMEs on 2026-12-18 that still carry counts.
    "docs/COMMANDS.md",
    "docs/COVERAGE.md",
    "docs/HISTORY.md",
    "docs/zh-Hant/COVERAGE.md",
    "docs/zh-Hant/HISTORY.md",
    "docs/zh-Hant/COMMANDS.md",
    "docs/CONTRIBUTING_PATHS.md",
    "docs/zh-Hant/CONTRIBUTING_PATHS.md",
    "skills/journal-atlas/SKILL.md",
    "skills/journal-atlas-contribute/SKILL.md",
]

# Files that cannot hold a marker: JSON has no comments, and these texts are
# shown to people as they are. Each pattern must match at least once, and its
# one group is the number.
PLAIN_COUNTS = {
    ".claude-plugin/plugin.json": [("total", re.compile(r"over ([\d,]+) venue profiles"))],
    ".claude-plugin/marketplace.json": [("total", re.compile(r"over ([\d,]+) venue profiles"))],
}

MARKER = re.compile(r"<!--n:([a-z_]+)-->(.*?)<!--/n-->")

# Per-folder counts for the README's per-field table. A row's key is the
# folder under references/journals/ with "/" and "-" turned into "_", so
# conferences/data-mining gives entries_conferences_data_mining.
FOLDER_METRICS = ("entries", "sourced", "estimated", "ai", "first_hand")

# The README's concentration sentence ("N% of the corpus (n of total)") was
# typed by hand and went stale with every batch of new entries (seven manual
# fixes before it became a marker). Same folders as `core_fields` in
# demo/backend/main.py; test_frontend_and_readme_report_the_same_concentration
# fails if the two disagree.
CORE_FOLDERS = ("psychology", "philosophy", "hci", "conferences/hci", "cognitive-science")


def folder_key(folder: str) -> str:
    return folder.replace("/", "_").replace("-", "_")


def folders() -> list[str]:
    """Every folder that holds entries, as a path relative to the corpus root."""
    return sorted({
        p.relative_to(JOURNALS).parent.as_posix()
        for p in JOURNALS.rglob("*.md")
        if p.name != "TEMPLATE.md"
    })


def compute() -> dict[str, int]:
    """Counts read off the corpus on disk, by the same tier detector the scorer uses."""
    tiers: Counter[str] = Counter()
    kind: Counter[str] = Counter()
    by_tier_kind: Counter[tuple[str, str]] = Counter()
    fields: set[str] = set()
    philosophy: Counter[str] = Counter()
    first_hand = 0
    first_hand_public_log = 0
    per_folder: Counter[str] = Counter()
    for path in JOURNALS.rglob("*.md"):
        if path.name == "TEMPLATE.md":
            continue
        text = path.read_text(encoding="utf-8")
        tier = fit_score.detect_tier(text).split(" ")[0]
        rel = path.relative_to(JOURNALS).parent.as_posix()
        k = "conference" if rel.startswith("conferences") else "journal"
        tiers[tier] += 1
        kind[k] += 1
        by_tier_kind[(tier, k)] += 1
        if k == "journal":
            fields.add(rel.split("/")[0])
        if rel == "philosophy":
            philosophy[tier] += 1
        kinds = fit_score.first_hand_kinds(text)
        first_hand += bool(kinds)
        first_hand_public_log += "public_log" in kinds
        fk = folder_key(rel)
        per_folder[f"entries_{fk}"] += 1
        tier_metric = {"Sourced": "sourced", "Estimated": "estimated", "AI-Researched": "ai"}.get(tier)
        if tier_metric:
            per_folder[f"{tier_metric}_{fk}"] += 1
        per_folder[f"first_hand_{fk}"] += bool(kinds)
    for rel in folders():
        for metric in FOLDER_METRICS:
            per_folder.setdefault(f"{metric}_{folder_key(rel)}", 0)
    total = sum(tiers.values())
    core = sum(per_folder[f"entries_{folder_key(f)}"] for f in CORE_FOLDERS)
    return dict(per_folder) | {
        "core": core,
        "core_pct": round(core / total * 100) if total else 0,
        "total": total,
        "journals": kind["journal"],
        "conferences": kind["conference"],
        "journal_fields": len(fields),
        "sourced": tiers["Sourced"],
        "estimated": tiers["Estimated"],
        "ai": tiers["AI-Researched"],
        "skeleton": tiers["Skeleton"],
        "curated": tiers["Sourced"] + tiers["Estimated"],
        "estimated_journals": by_tier_kind[("Estimated", "journal")],
        "estimated_conferences": by_tier_kind[("Estimated", "conference")],
        "first_hand": first_hand,
        "first_hand_public_log": first_hand_public_log,
        "philosophy": sum(philosophy.values()),
        "philosophy_ai": philosophy["AI-Researched"],
        "philosophy_sourced": philosophy["Sourced"],
    }


def sync(check: bool) -> list[str]:
    counts = compute()
    problems: list[str] = []
    for rel in DOCUMENTS:
        path = REPO / rel
        text = path.read_text(encoding="utf-8")

        def replace(m: re.Match) -> str:
            key, shown = m.group(1), m.group(2)
            if key not in counts:
                problems.append(f"{rel}: unknown count <!--n:{key}--> (known: {', '.join(sorted(counts))})")
                return m.group(0)
            want = f"{counts[key]:,}" if "," in shown else str(counts[key])
            if shown != want:
                problems.append(f"{rel}: {key} says {shown}, the corpus has {want}")
            return f"<!--n:{key}-->{want}<!--/n-->"

        new = MARKER.sub(replace, text)
        if not check and new != text:
            path.write_text(new, encoding="utf-8")
    for rel, patterns in PLAIN_COUNTS.items():
        path = REPO / rel
        text = new = path.read_text(encoding="utf-8")
        for key, pattern in patterns:
            found = pattern.findall(text)
            if not found:
                problems.append(f"{rel}: the sentence with the {key} count is gone; "
                                "update PLAIN_COUNTS in sync_counts.py")
            for shown in found:
                if shown.replace(",", "") != str(counts[key]):
                    problems.append(f"{rel}: {key} says {shown}, the corpus has {counts[key]}")
            new = pattern.sub(lambda m: m.group(0).replace(m.group(1), str(counts[key])), new)
        if not check and new != text:
            path.write_text(new, encoding="utf-8")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="report stale counts and exit 1; change nothing")
    args = ap.parse_args()
    problems = sync(check=args.check)
    unknown = [p for p in problems if "unknown count" in p or "count is gone" in p]
    if args.check and problems:
        print("sync_counts: stale counts (run: python skills/journal-atlas/scripts/sync_counts.py)")
        print("\n".join(f"  - {p}" for p in problems))
        return 1
    if unknown:
        print("\n".join(unknown))
        return 1
    print("sync_counts: " + ("all marked counts current" if args.check else f"{len(problems)} count(s) updated"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
