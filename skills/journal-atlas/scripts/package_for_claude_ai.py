#!/usr/bin/env python3
"""
package_for_claude_ai.py — Build the zip for claude.ai's Skills upload.

claude.ai (Settings > Customize > Skills > Upload) wants one zip with the skill
folder at its root, a name of at most 64 and a description of at most 200
characters. Its code sandbox may have no network, so the package holds only the
scripts that need nothing but the standard library and the entries.

What the package leaves out, SKILL.md inside it does not mention:
  - parts of SKILL.md between "claude-code-only:start" and ":end" comments are
    dropped;
  - ${CLAUDE_SKILL_DIR}, which only Claude Code fills in, is removed, so script
    paths are relative to the skill folder;
  - a link to a file that is not in the package becomes a link to that file on
    GitHub.
check_package() refuses a package in which a link or a script is missing.

Usage (from any folder):
    python package_for_claude_ai.py
    python package_for_claude_ai.py --out-dir my-folder
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO = SKILL_DIR.parents[1]
GITHUB = "https://github.com/Zaious/journal-atlas/blob/main/"
NAME_MAX = 64
DESCRIPTION_MAX = 200

INCLUDED_SCRIPTS = ["fit_score.py", "query_calls.py", "query_journals.py", "similar_journals.py", "validate_structure.py",
                    "ai_notice.py", "author_fees.py", "cfp/__init__.py", "cfp/model.py", "cfp/official.py", "cfp/outcome.py", "cfp/publish.py"]  # what query_calls.py imports
EXCLUDED_DIRS = {"__pycache__", "_soft_metadata_drafts"}

CLAUDE_CODE_ONLY = re.compile(
    r"<!-- claude-code-only:start -->.*?<!-- claude-code-only:end -->\n*", re.DOTALL)
LINK = re.compile(r"(\]\()([^)\s]+)(\))")


def entry_count() -> int:
    """Counted at packaging time: a number typed here went stale (it said 399
    while the corpus held 493)."""
    return sum(1 for p in (SKILL_DIR / "references" / "journals").rglob("*.md") if p.name != "TEMPLATE.md")


def chat_description() -> str:
    return ("Academic journal fit assessment. Recommends journals for a paper, compares journals, and "
            "suggests fallback options after rejection. "
            f"Covers {entry_count()} venues' reviewer culture, framing, and policies.")


def build_chat_skill_md(content: str) -> str:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", content, re.DOTALL)
    if not m:
        raise ValueError("SKILL.md has no YAML frontmatter")
    name_m = re.search(r"^name:\s*(.+)$", m.group(1), re.MULTILINE)
    if not name_m:
        raise ValueError("SKILL.md frontmatter has no 'name:' field")
    name, description = name_m.group(1).strip(), chat_description()
    if len(name) > NAME_MAX:
        raise ValueError(f"the name is {len(name)} characters, over claude.ai's {NAME_MAX}")
    if len(description) > DESCRIPTION_MAX:
        raise ValueError(f"the description is {len(description)} characters, over claude.ai's {DESCRIPTION_MAX}")

    body = CLAUDE_CODE_ONLY.sub("", m.group(2))
    if "claude-code-only" in body:
        raise ValueError("SKILL.md has a claude-code-only comment without its partner")
    body = body.replace("${CLAUDE_SKILL_DIR}/", "")
    if "${CLAUDE" in body:
        raise ValueError("a ${CLAUDE_...} variable is left in SKILL.md; claude.ai does not fill it in")
    note = (
        "\n> This is the claude.ai package of Journal Atlas. Paths are relative to this "
        "skill's folder; the scripts need no packages and no network. The Claude Code "
        f"plugin has more tools: {GITHUB.split('/blob')[0]}\n"
    )
    return f"---\nname: {name}\ndescription: {description}\n---\n{note}{body}"


def fix_links(text: str, source: Path, packaged: dict[Path, Path]) -> str:
    """Point every relative link at the packaged copy of its target, or at
    GitHub when the target is not in the package. `packaged` maps each source
    file to its place in the package."""
    here = packaged[source].parent

    def fix(m: re.Match) -> str:
        target, _, anchor = m.group(2).partition("#")
        if not target or re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
            return m.group(0)
        path = (source.parent / target).resolve()
        if path in packaged:
            new = Path(os.path.relpath(packaged[path], here)).as_posix()
        elif path.is_relative_to(REPO) and path.exists():
            new = GITHUB + path.relative_to(REPO).as_posix()
        else:  # broken in the repository too; check_package() reports it
            return m.group(0)
        return m.group(1) + new + ("#" + anchor if anchor else "") + m.group(3)

    return LINK.sub(fix, text)


def package_files() -> dict[Path, Path]:
    """{file in the repository: its place in the package}."""
    files = {p: Path(p.name) for p in SKILL_DIR.iterdir() if p.is_file()}
    files[REPO / "docs" / "GOVERNANCE.md"] = Path("GOVERNANCE.md")  # the contract links to it
    files |= {SKILL_DIR / "scripts" / n: Path("scripts") / n for n in INCLUDED_SCRIPTS}
    for p in (SKILL_DIR / "references").rglob("*"):
        rel = p.relative_to(SKILL_DIR)
        if p.is_file() and not EXCLUDED_DIRS & set(rel.parts):
            files[p] = rel
    return files


def check_package(root: Path) -> list[str]:
    """What the package's guide texts point to but do not contain."""
    problems = []
    for page in [*root.glob("*.md"), *(root / "references").glob("*.md")]:
        text = page.read_text(encoding="utf-8")
        for m in LINK.finditer(text):
            target = m.group(2).split("#")[0]
            if target == "URL":  # the template's placeholder
                continue
            if target and not re.match(r"[a-z][a-z0-9+.-]*:", target, re.I) and not (page.parent / target).exists():
                problems.append(f"{page.name}: link to {target}")
        if page.name == "SKILL.md":
            for script in sorted(set(re.findall(r"\b(\w+\.py)\b", text))):
                if not (root / "scripts" / script).exists():
                    problems.append(f"SKILL.md: script {script}")
    return problems


def build(staging: Path) -> int:
    """Write the package's files under `staging`; return how many."""
    files = package_files()
    for source, place in files.items():
        target = staging / place
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix != ".md":
            shutil.copyfile(source, target)
            continue
        text = source.read_text(encoding="utf-8")
        if place == Path("SKILL.md"):
            text = build_chat_skill_md(text)
        target.write_text(fix_links(text, source, files), encoding="utf-8", newline="\n")
    return len(files)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the zip for claude.ai's Skills upload.")
    ap.add_argument("--out-dir", type=Path, default=Path("dist"),
                    help="Output folder (default: dist under the current folder)")
    args = ap.parse_args()

    # Built in a temporary folder: <out-dir>/journal-atlas may be a clone.
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "journal-atlas"
        try:
            count = build(staging)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        problems = check_package(staging)
        if problems:
            print("ERROR: the package points to files that are not in it:\n  "
                  + "\n  ".join(problems), file=sys.stderr)
            return 1
        args.out_dir.mkdir(parents=True, exist_ok=True)
        zip_path = args.out_dir / "journal-atlas-claude-ai-skill.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(staging.rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(tmp).as_posix())  # keeps the "journal-atlas/" prefix
    print(f"Built {zip_path} ({zip_path.stat().st_size / 1024 / 1024:.1f} MB, {count} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
