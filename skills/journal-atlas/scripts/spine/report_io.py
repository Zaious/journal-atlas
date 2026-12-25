"""Write and read the scan reports in references/_soft_metadata_drafts/.

A report names each entry by its path from the repository's root, with forward
slashes, so that a committed report says nothing about the machine it was made
on and `--write` can apply it from any clone.
"""
from __future__ import annotations

import json
import os

REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def save_report(path: str, results: list[dict]) -> None:
    portable = [{**r, "path": os.path.relpath(r["path"], REPO_ROOT).replace(os.sep, "/")} if "path" in r else r
                for r in results]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(portable, f, indent=2, ensure_ascii=False)


def load_report(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        results = json.load(f)
    return [{**r, "path": os.path.join(REPO_ROOT, *r["path"].split("/"))} if "path" in r else r for r in results]
