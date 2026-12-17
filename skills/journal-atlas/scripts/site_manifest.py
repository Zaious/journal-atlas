#!/usr/bin/env python3
"""Print the facts the website needs about every entry, as JSON on stdout.

The website builds one page per entry (demo/frontend/prerender.js). Which
tier an entry is, and so whether search engines may index its page, is
decided here by `fit_score.detect_tier` -- the same function the scorer, the
API and sync_counts use -- so the site cannot disagree with them about it.

Each item:
    slug          file name without .md (unique across folders; checked here)
    path          path under references/journals/, with forward slashes
    folder        the folder part of `path` ("psychology", "conferences/hci")
    name          the entry's H1
    tier          Sourced | AI-Researched | Estimated | Skeleton
    disputes      open disputes (docs/GOVERNANCE.md section 4), may be empty
    venue_type    "Journal", "Conference", ... from the Identity table, or null
    publisher     from the Identity table, or null when pending
    issn          print and online ISSNs that are filled in
    last_verified the "Last verified" date at the top of the entry, or null

Usage: python scripts/site_manifest.py > manifest.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402

JOURNALS = Path(__file__).resolve().parent.parent / "references" / "journals"
ISSN = re.compile(r"(?<![\d-])\d{4}-\d{3}[\dXx](?![\d-])")
PENDING = re.compile(r"^\*?\(pending\)\*?$|^pending$|^n/?a$|^—$|^-$", re.I)


def identity_field(text: str, label: str) -> str | None:
    m = re.search(rf"^\|\s*\*\*{re.escape(label)}\*\*\s*\|\s*(.*?)\s*\|\s*$", text, re.M)
    if not m:
        return None
    value = m.group(1).strip()
    return None if not value or PENDING.match(value) else value


def main() -> int:
    items = []
    seen: dict[str, str] = {}
    for path in sorted(JOURNALS.rglob("*.md")):
        rel = path.relative_to(JOURNALS).as_posix()
        slug = path.stem
        if slug in seen:
            print(f"site_manifest: {rel} and {seen[slug]} share the slug {slug}", file=sys.stderr)
            return 1
        seen[slug] = rel
        text = path.read_text(encoding="utf-8")
        h1 = re.search(r"^# (.+)$", text, re.M)
        verified = re.search(r"\*\*Last verified\*\*:\s*(\d{4}-\d{2}-\d{2})", text)
        issn = [v for v in (identity_field(text, "ISSN (Print)"), identity_field(text, "ISSN (Online)")) if v]
        items.append({
            "slug": slug,
            "path": rel,
            "folder": rel.rsplit("/", 1)[0],
            "name": h1.group(1).strip() if h1 else slug,
            "tier": fit_score.detect_tier(text).split(" ")[0],
            "disputes": fit_score.detect_disputes(text),
            "venue_type": identity_field(text, "Venue type"),
            "publisher": identity_field(text, "Publisher"),
            "issn": list(dict.fromkeys(m.upper() for v in issn for m in ISSN.findall(v))),
            "last_verified": verified.group(1) if verified else None,
        })
    json.dump(items, sys.stdout)  # ASCII, so no console encoding can break it
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
