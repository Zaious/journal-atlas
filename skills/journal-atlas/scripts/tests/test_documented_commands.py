"""Every command printed in the skill's texts must exist: the script, each flag,
and each value that the flag restricts to a list.

The scripts are not run and not imported. Their `add_argument` calls are read
from the source, so this needs no network and no optional package. On
2026-12-22 the documents named a script that did not exist, flags that worked
only from one folder, and an abbreviation that no script understood.
"""
from __future__ import annotations

import ast
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
SKILL = SCRIPTS.parent
REPO = SKILL.parents[1]
sys.path.insert(0, str(SCRIPTS))
import lint_content  # noqa: E402

TEXTS = [
    "skills/journal-atlas/SKILL.md",
    "skills/journal-atlas-contribute/SKILL.md",
    "skills/journal-atlas/scripts/README.md",
    *(f"{folder}/{name}.md" for folder in ("docs", "docs/zh-Hant")
      for name in ("SCRIPTS", "COMMANDS", "WORKFLOWS")),
    *(p.relative_to(REPO).as_posix() for p in sorted((REPO / "commands").glob("*.md"))),
]
SCRIPT = re.compile(r"((?:[\w.${}-]+/)*)(\w+\.py)\b")
FLAG = re.compile(r"(?<![\w!-])--[a-z][a-z-]*")


def script_path(name: str) -> Path | None:
    return next((p for p in (SCRIPTS / name, SCRIPTS / "spine" / name, REPO / "demo" / "backend" / name) if p.is_file()), None)


def options(script: Path) -> dict[str, list | None]:
    """{"--flag": its list of allowed values, or None when it takes any}."""
    found: dict[str, list | None] = {"--help": None}
    for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument":
            choices = next((k.value for k in node.keywords if k.arg == "choices"), None)
            try:
                allowed = ast.literal_eval(choices) if choices else None
            except ValueError:  # a name, such as fit_score.LANGUAGE_CLASSES
                allowed = None
            for arg in node.args:
                if isinstance(arg, ast.Constant) and str(arg.value).startswith("--"):
                    found[arg.value] = allowed
    return found


def problems_in(text: str) -> tuple[list[str], int]:
    """(what does not exist, how many flags were checked).

    A flag belongs to the script named last before it: on the same line, in the
    heading of its table ("Use `query_journals.py` flags"), or in the text above."""
    problems, checked, current = [], 0, None
    for line in re.sub(r"\\\n\s*", " ", text).splitlines():
        if re.search(r"\b(pip|git|curl|claude|npm) ", line):
            line = re.sub(r"\b(?:pip|git|curl|claude|npm) .*", "", line)
        spots = sorted([(m.start(), m) for m in SCRIPT.finditer(line)] + [(m.start(), m) for m in FLAG.finditer(line)],
                       key=lambda spot: spot[0])
        # "Add `--x` to `y.py`": a flag before the only script of its line is that script's.
        names = {m.group(2) for _, m in spots if m.re is SCRIPT}
        for _, m in spots:
            if m.re is SCRIPT:
                current = script_path(m.group(2))
                if current is None:
                    problems.append(f"no script {m.group(2)}: {line.strip()[:120]}")
                continue
            script = script_path(next(iter(names))) if len(names) == 1 else current
            if script is None:
                continue
            checked += 1
            known = options(script)
            if m.group(0) not in known:
                problems.append(f"{script.name} has no {m.group(0)}: {line.strip()[:120]}")
                continue
            value = re.match(r"[ =]([\w-]+)", line[m.end():])
            if known[m.group(0)] and value and value.group(1) not in known[m.group(0)]:
                problems.append(f"{script.name} {m.group(0)} does not take {value.group(1)}: {line.strip()[:120]}")
    return problems, checked


@pytest.mark.parametrize("rel", TEXTS)
def test_every_script_and_flag_exists(rel):
    problems, _ = problems_in((REPO / rel).read_text(encoding="utf-8"))
    assert not problems, f"{rel}:\n" + "\n".join(problems)


def test_the_check_has_work_and_finds_faults():
    """A gate that extracts nothing passes forever."""
    for rel, least in (("skills/journal-atlas/SKILL.md", 25), ("docs/SCRIPTS.md", 20), ("docs/WORKFLOWS.md", 3)):
        assert problems_in((REPO / rel).read_text(encoding="utf-8"))[1] >= least, rel
    assert problems_in("python scripts/fitscore.py --topics x")[0]
    assert problems_in("python fit_score.py --topic x")[0]
    assert problems_in("python query_journals.py --format xml")[0]


def code_blocks(text: str) -> list[str]:
    return re.findall(r"^\s*```(?:bash|sh)\n(.*?)^\s*```", text, re.M | re.S)


@pytest.mark.parametrize("rel", TEXTS)
def test_the_printed_paths_lead_to_the_scripts(rel):
    """A command in a skill or a slash command starts from the plugin, not from
    the user's folder; one in docs/ starts from the root of a clone."""
    text = (REPO / rel).read_text(encoding="utf-8")
    base = SKILL if rel.endswith("scripts/README.md") else REPO
    for block in code_blocks(text):
        for line in re.sub(r"\\\n\s*", " ", block).splitlines():
            if not line.strip().startswith("python ") or " -c " in line:
                continue
            path = shlex.split(line)[1]
            if rel.startswith(("skills/", "commands/")) and not rel.endswith("README.md"):
                assert path.startswith("${CLAUDE_"), f"{rel}: works only from one folder: {line}"
                path = (path.replace("${CLAUDE_PLUGIN_ROOT}", str(REPO))
                        .replace("${CLAUDE_SKILL_DIR}", str((REPO / rel).parent)))
            assert (base / path).is_file() or script_path(Path(path).name) and rel.endswith("README.md"), f"{rel}: {line}"


def test_no_text_names_an_old_script():
    for rel in TEXTS:
        assert not re.search(r"scripts/[a-z]+-[a-z-]+\.py", (REPO / rel).read_text(encoding="utf-8")), rel


def test_scripts_find_the_entries_from_any_folder(tmp_path):
    done = subprocess.run([sys.executable, str(SCRIPTS / "validate_structure.py"), "--json"], cwd=tmp_path,
                          capture_output=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["summary"]["total"] > 400
    for name in ("import_openalex.py", "update_metrics.py", "related_papers.py", "topic_trend_scan.py",
                 "bundle_for_upload.py"):
        assert 'Path("references/journals")' not in (SCRIPTS / name).read_text(encoding="utf-8"), name


@pytest.mark.parametrize("args", [["--repo-root", "."], ["not-there.md"], ["not-there.md", "--json"]])
def test_a_validator_with_nothing_to_check_fails(tmp_path, args):
    done = subprocess.run([sys.executable, str(SCRIPTS / "validate_structure.py"), *args], cwd=tmp_path,
                          capture_output=True, encoding="utf-8")
    assert done.returncode == 1 and "ERROR" in done.stderr


# ---------- plugin files ----------


def test_commands_are_where_claude_code_looks():
    """They were in .claude-plugin/commands/ until 2026-12-22, which Claude Code
    does not read, so no install ever had them."""
    names = {p.stem for p in (REPO / "commands").glob("*.md")}
    assert len(names) == 8 and all(n.startswith("ja-") for n in names)
    assert not (REPO / ".claude-plugin" / "commands").exists()
    assert "commands" not in json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    for doc in ("docs/COMMANDS.md", "docs/zh-Hant/COMMANDS.md"):
        named = set(re.findall(r"^#### `/journal-atlas:(ja-\w+)`", (REPO / doc).read_text(encoding="utf-8"), re.M))
        assert named == names, doc


# ---------- claims in the evals and the interview protocol ----------


def test_the_absent_journal_of_the_evals_is_still_absent():
    titles = [p.read_text(encoding="utf-8")[:300].lower() for p in (SKILL / "references" / "journals").rglob("*.md")]
    assert titles and not any("# international journal of retail & distribution management\n" in t for t in titles)


def test_the_report_line_of_the_interview_passes_the_lint():
    text = (REPO / "skills/journal-atlas-contribute/INTERVIEW_PROTOCOL.md").read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.startswith("- year:")]
    assert lines
    for line in lines:
        assert lint_content.check_first_hand_items(
            f"## Soft Metadata\n\n### First-hand reports\n\n{line}\n") == []
