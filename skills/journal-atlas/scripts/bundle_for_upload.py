#!/usr/bin/env python3
"""
bundle_for_upload.py — Merge every journal entry into a few files for ChatGPT.

ChatGPT reads uploaded files but limits how many a project holds. This script
packs all entries, conferences included, into at most --max-files files (20 by
default) in one folder:

    00-index.md            every venue, with its folder, status and file
    journal-atlas-NN.md    the entries themselves
    INSTRUCTIONS.txt       a short text to paste into the instructions field

Limits, read in OpenAI's help pages on 2026-12-22:
  - Files per project: 5 on Free, 25 on Go and Plus, 40 on Pro, Business,
    Enterprise and Edu. At most 10 can be uploaded at the same time.
    https://help.openai.com/en/articles/10169521-projects-in-chatgpt
  - Files per GPT: 20. New GPTs cannot be made on personal accounts (Free, Go,
    Plus, Pro), so a project is the route for most people.
    https://help.openai.com/en/articles/8843948-knowledge-in-gpts
  - Text files: at most 2 million tokens each.
    https://help.openai.com/en/articles/8555545-file-uploads-faq
  - No limit is stated for a project's or a GPT's instructions field. The
    nearest stated figure is for custom instructions: 1,500 characters on Free
    and Go, 5,000 on the other plans. INSTRUCTIONS.txt stays below 1,500.
    https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions

Usage (from any folder):
    # Default: at most 20 files, in dist/chatgpt/ under the current folder
    python bundle_for_upload.py

    # For the Free plan
    python bundle_for_upload.py --max-files 5

    # Another output folder
    python bundle_for_upload.py --out-dir my-bundles

The same entries always give the same split.

Author: Cardinal (架構師), Journal Atlas project
License: MIT
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402 - the one reader of tiers and publication status

JOURNALS_ROOT = Path(__file__).resolve().parents[1] / "references" / "journals"
MAX_FILES = 20
MAX_INSTRUCTION_CHARS = 1_500
# A token is at least one byte, so a file below this is surely within 2 million tokens.
MAX_FILE_BYTES = 2_000_000
INDEX_NAME = "00-index.md"
INSTRUCTIONS_NAME = "INSTRUCTIONS.txt"

INSTRUCTIONS = """\
Help researchers choose where to submit a paper, using only the uploaded Journal Atlas files.

1. If not given, ask for topic, method, length, language, fee budget, open-access need, AI use and ethics approval.
2. Find candidates in 00-index.md, then read each full entry in the file it names. Never recommend a venue whose entry you have not read in this chat. If a venue is not in the files, say so; do not answer from memory.
3. Rule out venues that break a stated limit (length, language, fee, AI policy, ethics approval). Never recommend one with status "ceased" (name its successor) or "closed". For "dormant", tell the user to confirm that it takes submissions.
4. For each recommendation quote the row that supports it, name the risks, and give its Rejection Fallback Chain, checked against the same limits.
5. "(pending)", "(fill manually)", blank or "not stated" means unknown. Say so; never fill it in.
6. Give the evidence level from the index. Sourced and AI-Researched entries were compiled by AI from cited pages, not checked by a person. Skeleton entries say nothing about reviewers.
7. Do not rank by impact factor alone. If "Last verified" is over 18 months old, say policies may have changed. Ask the user to confirm fees and policies on the venue's own site.
8. If the user tells of their own submission or review at a venue, answer first. Then ask once: report it at https://journal-atlas.chroniclecore.com/contribute/? Give their words on the venue to paste, not on the paper.
"""


def collect_entries(journals_root: Path) -> list[Path]:
    """Every entry in every folder, conferences/<area> included, in a fixed order."""
    return sorted(
        (p for p in journals_root.rglob("*.md") if p.name not in {"README.md", "TEMPLATE.md"}),
        key=lambda p: p.relative_to(journals_root).as_posix(),
    )


def section(path: Path, journals_root: Path) -> str:
    """One entry with markers around it, so that it can be found in its file."""
    rel = path.relative_to(journals_root).with_suffix("").as_posix()
    text = path.read_text(encoding="utf-8").strip()
    return f"<!-- BEGIN ENTRY: {rel} -->\n\n{text}\n\n<!-- END ENTRY: {rel} -->\n\n---\n\n"


def pack(sizes: list[int], parts: int) -> list[range]:
    """Cut the list into at most `parts` runs of neighbours, with the largest
    run as small as possible."""
    def cut(limit: int) -> list[range]:
        runs, start, used = [], 0, 0
        for i, size in enumerate(sizes):
            if i > start and used + size > limit:
                runs.append(range(start, i))
                start, used = i, 0
            used += size
        return runs + [range(start, len(sizes))]

    low, high = max(sizes), sum(sizes)
    while low < high:
        middle = (low + high) // 2
        if len(cut(middle)) <= parts:
            high = middle
        else:
            low = middle + 1
    return cut(low)


def index_row(path: Path, journals_root: Path, file_name: str) -> str:
    text = path.read_text(encoding="utf-8")
    title = re.search(r"^# +(.+?)\s*$", text, re.M)
    status = fit_score.publication_status(text)[0] or ""
    folder = path.relative_to(journals_root).parent.as_posix()
    return (f"| {title.group(1) if title else path.stem} | {folder} | "
            f"{fit_score.detect_tier(text)} | {status} | {file_name} |")


def build(journals_root: Path, max_files: int) -> dict[str, str]:
    """{file name: text} for the whole upload folder, at most max_files of them."""
    entries = collect_entries(journals_root)
    if not entries:
        raise ValueError(f"no journal entries under {journals_root}")
    sections = [section(p, journals_root) for p in entries]
    runs = pack([len(s.encode("utf-8")) for s in sections], max_files - 2)

    today = date.today().isoformat()
    files: dict[str, str] = {}
    rows: list[str] = []
    for number, run in enumerate(runs, 1):
        name = f"journal-atlas-{number:02d}.md"
        folders = sorted({entries[i].relative_to(journals_root).parent.as_posix() for i in run})
        files[name] = (
            f"# Journal Atlas, file {number} of {len(runs)}\n\n"
            f"> {len(run)} entries from: {', '.join(folders)}\n"
            f"> Bundled {today} from https://github.com/Zaious/journal-atlas (CC BY-SA 4.0)\n\n---\n\n"
            + "".join(sections[i] for i in run)
        )
        rows += [index_row(entries[i], journals_root, name) for i in run]
    index = (
        "# Journal Atlas: index of venues\n\n"
        f"> {len(entries)} venues. Bundled {today}. Status \"ceased\" = no longer published, \"closed\" = "
        "not open to submissions: never recommend either. \"dormant\" = may not take submissions, "
        "confirm first.\n\n"
        "| Venue | Folder | Evidence level | Status | File |\n|---|---|---|---|---|\n"
        + "\n".join(rows) + "\n"
    )
    return {INDEX_NAME: index, **files, INSTRUCTIONS_NAME: INSTRUCTIONS}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pack all journal entries into a few files for a ChatGPT project.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--journals-root", type=Path, default=JOURNALS_ROOT,
                        help="Folder of the journal entries (default: this skill's references/journals)")
    parser.add_argument("--out-dir", type=Path, default=Path("dist/chatgpt"),
                        help="Output folder (default: dist/chatgpt under the current folder)")
    parser.add_argument("--max-files", type=int, default=MAX_FILES,
                        help=f"Most files to write, index and instructions included (default {MAX_FILES})")
    args = parser.parse_args()
    if args.max_files < 3:
        parser.error("--max-files must be 3 or more: an index, the instructions and the entries")

    try:
        files = build(args.journals_root, args.max_files)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    args.out_dir.mkdir(parents=True, exist_ok=True)
    # A smaller split must not leave files of an earlier, larger one behind.
    for old in args.out_dir.glob("journal-atlas-[0-9][0-9].md"):
        old.unlink()
    for name, text in files.items():
        (args.out_dir / name).write_text(text, encoding="utf-8", newline="\n")
        size = len(text.encode("utf-8"))
        print(f"Wrote {args.out_dir / name} ({size / 1000:,.0f} kB)")
        if size > MAX_FILE_BYTES:
            print("  Note: a large file. If ChatGPT refuses it (its limit is 2 million tokens for "
                  "one file), allow more files with --max-files.")
    print(f"\n{len(files)} files in {args.out_dir}. In ChatGPT, make a project, then:")
    print(f"  1. paste {INSTRUCTIONS_NAME} into the project's instructions (Project settings)")
    print("  2. upload the .md files, at most 10 at a time")
    return 0


if __name__ == "__main__":
    sys.exit(main())
