#!/usr/bin/env python3
"""Build the cross-board people index from the editorial-board files.

Reads data/editorial-boards/<venue>.json and data/editorial-boards/aliases.json
and writes data/editorial-boards/people-index.json: one record per person, with
the boards that person sits on, the role as the board's page writes it and the
role class.

Same-person rule. Two listings on different boards are one person when their
normalized names are equal (case, accents, punctuation and titles such as
"Dr." or "PhD" ignored) AND one of these holds:
  - their normalized affiliations share an institution (an affiliation that
    names several institutions, separated by ";", matches on any of them);
  - both carry the same ORCID;
  - aliases.json lists them as the same person (a hand-reviewed merge; this is
    the only way to join listings whose names differ, e.g. a nickname).
The rule misses people who moved institution, abbreviated names and
nicknames until an alias is reviewed. It never guesses.

    python skills/journal-atlas/scripts/build_board_index.py           # rewrite the index
    python skills/journal-atlas/scripts/build_board_index.py --check   # exit 1 if the committed index is stale
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parents[2]
BOARDS = REPO / "data" / "editorial-boards"
INDEX_NAME = "people-index.json"
ALIASES_NAME = "aliases.json"
REMOVALS_NAME = "removals.json"
NON_VENUE = {INDEX_NAME, ALIASES_NAME, REMOVALS_NAME}

RANK = ["editor-in-chief", "editor", "associate-editor", "board", "advisory", "other"]

TITLES = re.compile(
    r"\b(prof|professor|dr|assoc|assist|asst|em|emeritus|mr|mrs|ms|sir|phd|dphil|md|jr|sr)\b\.?"
)


# Letters NFKD does not decompose into a base letter plus an accent.
TRANSLIT = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ß": "ss", "ł": "l", "Ł": "L",
                          "đ": "d", "Đ": "D", "þ": "th", "Þ": "Th", "ı": "i", "œ": "oe", "Œ": "OE"})


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.translate(TRANSLIT))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def norm_name(name: str) -> str:
    s = fold(name)
    s = s.replace("ph.d", "phd")
    s = TITLES.sub(" ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(s.split())


def norm_affs(aff: str | None) -> set[str]:
    if not aff:
        return set()
    out = set()
    for part in aff.split(";"):
        s = fold(part).replace("'", "").replace("\u2019", "")
        s = re.sub(r"[^a-z0-9 ]", " ", s)
        s = " ".join(s.split())
        s = re.sub(r"^the ", "", s)
        if s:
            out.add(s)
    return out


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")


def venue_files(boards: Path) -> list[Path]:
    return sorted(p for p in boards.glob("*.json") if p.name not in NON_VENUE)


def load_listings(boards: Path) -> list[dict]:
    listings = []
    for path in venue_files(boards):
        data = json.loads(path.read_text(encoding="utf-8"))
        for m in data.get("members", []):
            listings.append(
                {
                    "venue": data["venue"],
                    "name": m["name"],
                    "role": m["role"],
                    "role_class": m["role_class"],
                    "nname": norm_name(m["name"]),
                    "affs": norm_affs(m.get("affiliation")),
                    "orcid": m.get("orcid"),
                }
            )
    return listings


def load_aliases(boards: Path) -> list[dict]:
    path = boards / ALIASES_NAME
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("aliases", [])


def build(boards: Path = BOARDS) -> dict:
    listings = load_listings(boards)
    parent = list(range(len(listings)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    by_name = defaultdict(list)
    for i, li in enumerate(listings):
        by_name[li["nname"]].append(i)
    for idx in by_name.values():
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                a, b = listings[idx[x]], listings[idx[y]]
                if (a["affs"] & b["affs"]) or (a["orcid"] and a["orcid"] == b["orcid"]):
                    union(idx[x], idx[y])

    where = {(li["venue"], li["name"]): i for i, li in enumerate(listings)}
    for alias in load_aliases(boards):
        ids = []
        for ref in alias["listings"]:
            key = (ref["venue"], ref["name"])
            if key not in where:
                raise ValueError(f"aliases.json names a listing that is not on that board: {ref}")
            ids.append(where[key])
        for other in ids[1:]:
            union(ids[0], other)

    groups = defaultdict(list)
    for i in range(len(listings)):
        groups[find(i)].append(i)

    people = []
    for idx in groups.values():
        ls = [listings[i] for i in idx]
        names = sorted({li["name"] for li in ls}, key=lambda n: (-len(n), n))
        boards_ = sorted(
            ({"venue": li["venue"], "role": li["role"], "role_class": li["role_class"]} for li in ls),
            key=lambda b: (RANK.index(b["role_class"]), b["venue"]),
        )
        affs = sorted(set().union(*(li["affs"] for li in ls)))
        people.append({"name": names[0], "_nname": norm_name(names[0]), "_aff": affs[0] if affs else "", "boards": boards_})

    # Keys: the name slug; when two different people share it, add the affiliation slug.
    counts = defaultdict(int)
    for p in people:
        counts[slug(p["_nname"])] += 1
    index = {}
    for p in sorted(people, key=lambda p: (slug(p["_nname"]), p["_aff"], p["boards"][0]["venue"])):
        key = slug(p["_nname"])
        if counts[key] > 1:
            key = f"{key}--{slug(p['_aff']) or 'no-affiliation'}"
        n = 2
        base = key
        while key in index:
            key = f"{base}-{n}"
            n += 1
        index[key] = {"name": p["name"], "boards": p["boards"]}

    multi = sum(1 for p in index.values() if len({b["venue"] for b in p["boards"]}) >= 2)
    return {
        "generated": "Generated by skills/journal-atlas/scripts/build_board_index.py from the venue files and aliases.json. Do not edit by hand.",
        "venues": len(venue_files(boards)),
        "people": len(index),
        "people_on_two_or_more_boards": multi,
        "index": index,
    }


def render(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def check(boards: Path = BOARDS) -> list[str]:
    """Return problems; empty when the committed index matches a fresh build."""
    path = boards / INDEX_NAME
    want = render(build(boards))
    if not path.exists():
        return [f"{path.name} is missing; run build_board_index.py"]
    # Compare text, not bytes: a Windows checkout may carry CRLF line endings.
    if path.read_text(encoding="utf-8").replace("\r\n", "\n") != want:
        return [f"{path.name} is stale; run python skills/journal-atlas/scripts/build_board_index.py"]
    return []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if the committed index is stale")
    ap.add_argument("--dir", type=Path, default=BOARDS, help="editorial-boards directory")
    args = ap.parse_args()
    if args.check:
        problems = check(args.dir)
        for p in problems:
            print("FAIL", p)
        if not problems:
            print(f"OK   {INDEX_NAME} is current")
        return 1 if problems else 0
    data = build(args.dir)
    (args.dir / INDEX_NAME).write_text(render(data), encoding="utf-8", newline="\n")
    print(f"wrote {INDEX_NAME}: {data['people']} people from {data['venues']} boards, "
          f"{data['people_on_two_or_more_boards']} on two or more boards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
