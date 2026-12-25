#!/usr/bin/env python3
"""
compare_entries.py - What a change to an entry changes for an author.

Reads every changed entry twice, as it was and as it is, with the readers that
the scorer, the call search and the site use, and prints a table of the results
that differ: whether a paper can be recommended there at all, the publication
status, languages, fees, the AI rule, the length limit and the deadlines.

A closed journal shown as open, or a fee turned to "none", is well-formed, so
the validators pass it. This does not say which version is right. It shows the
change to whoever reviews it, and it fails in one case only: a result differs
and the entry's Changelog has no new row to say why.

    python scripts/compare_entries.py                 # against the merge base with origin/main
    python scripts/compare_entries.py --base HEAD^1   # in CI: a pull request's merge commit against its base

Only changed entries are read, uncommitted edits included. No network. Both
versions go through the readers of the working copy, so a change to the readers
themselves does not show here.

Exit codes:
    0 - compared; nothing to say, or every changed result has a Changelog row
    1 - a result changed and the entry's Changelog has no new row
    2 - the comparison could not be made (no such commit, not a git repository)

License: MIT
"""
from __future__ import annotations

import argparse
import collections
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_notice  # noqa: E402
import fit_score  # noqa: E402
import query_calls  # noqa: E402
from cfp import official  # noqa: E402

JOURNALS = "skills/journal-atlas/references/journals"
REPO = Path(__file__).resolve().parents[3]
NO_ROW = "**no new row**"
MAX_ROWS = 200
MAX_CELL = 240

# Three papers that differ in what most often rules a venue out.
PAPERS = {
    "Any paper in English": fit_score.Paper(),
    "Paper with AI-drafted text": fit_score.Paper(ai_usage=fit_score.AI_DRAFTING),
    "Author who cannot pay": fit_score.Paper(apc_budget=0),
}


def _deadlines(content: str) -> list[str]:
    """One line per call or round, as cfp/official.py cuts the rows; a row it keeps whole gives its dates."""
    found = []
    for row, cell in official._ROW.findall(content):
        if row == "Special issues?":
            calls, whole = official.read_row(cell)
            rounds = [(c["title"], c["stages"], c["closed"]) for c in calls]
            if whole and not whole.startswith("the row says that no"):
                found += [f"{day.isoformat()} (row not divided into calls)" for day in official.dates_in(official._plain(cell))]
        else:
            rounds = [("", stages, False) for stages in official.read_deadlines(cell)]
        for title, stages, closed in rounds:
            dates = ", ".join(s["date"].isoformat() + (f" {s['for']}" if s["for"] else "") for s in stages)
            found.append(dates + (f": {title}" if title else "") + (" (closed to new authors)" if closed else ""))
    return found


def _ai_rule(journal: dict, content: str) -> str:
    said = [journal["ai_text_rule"] or "no limit on AI text recorded"]
    if journal["has_ai_permission_gate"]:
        said.append("permission needed")
    if journal["ai_editing_banned"]:
        said.append("not even for language editing")
    try:
        notice = ai_notice.notice(content)
    except ValueError as exc:  # a phrase that is not in ai_notice.ROW; the tests refuse it too
        return "; ".join([*said, f"not readable: {exc}"])
    return "; ".join([*said, *([" ".join(str(v) for v in notice.values())] if notice else [])])


def read_entry(content: str, folder: Path) -> dict[str, list[str]]:
    """{what is read: its value, as a list of lines}."""
    path = folder / "entry.md"
    path.write_text(content, encoding="utf-8")
    journal = fit_score.parse_journal_file(path)
    out = {}
    for name, paper in PAPERS.items():
        reason = fit_score.check_hard_constraints(paper, journal)
        out[name] = [f"ruled out: {fit_score.elimination_kind(reason)}" if reason else "can be recommended"]
    status = [s for s in (journal["publication_status"], journal["publication_status_note"]) if s]
    out["Status"] = [": ".join(status) or "no banner: takes submissions"]
    out["Languages"] = [fit_score.describe_languages(journal["submission_languages"])]
    out["Fees"] = [f"{journal['oa_model']}; {query_calls.fee_line(query_calls.conditions_of(content, journal))}"]
    out["AI rule"] = [_ai_rule(journal, content)]
    out["Length limit"] = [fit_score.describe_length_limit(journal) or "none read"]
    out["Deadlines"] = _deadlines(content)
    return out


def differences(before: dict[str, list[str]], after: dict[str, list[str]]) -> list[tuple[str, list[str], list[str]]]:
    """(what is read, before, after) where the two differ. Of a list, only the lines that differ."""
    out = []
    for name, new in after.items():
        old = before[name]
        gone, come = collections.Counter(old) - collections.Counter(new), collections.Counter(new) - collections.Counter(old)
        if gone or come:
            out.append((name, list(gone.elements()) or ["none"], list(come.elements()) or ["none"]))
    return out


def has_new_changelog_row(before: str, after: str) -> bool:
    """A row more than before, and one that was not there: an old row that was edited is no new row."""
    old, new = ([line.strip() for line in fit_score.extract_h2_block(text, "Changelog").splitlines() if line.lstrip().startswith("|")]
                for text in (before, after))
    return len(new) > len(old) and bool(collections.Counter(new) - collections.Counter(old))


# ---------- git ----------


class CannotCompare(Exception):
    pass


def _git(repo: Path, *args: str) -> str:
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if run.returncode:
        raise CannotCompare(f"git {args[0]}: {run.stderr.decode('utf-8', 'replace').strip()}")
    return run.stdout.decode("utf-8", "replace")


def changed_entries(repo: Path, base: str) -> list[tuple[str | None, str | None]]:
    """(path before, path after) of each changed entry; None for one that is new or gone."""
    fields = iter(_git(repo, "diff", "--name-status", "-z", "-M", base, "--", JOURNALS).split("\0"))
    out = []
    for status in fields:
        if not status:
            continue
        old = new = next(fields)
        if status[0] in "RC":
            new = next(fields)
        pair = (None if status[0] in "AC" else old, None if status[0] == "D" else new)
        if (pair[1] or pair[0]).endswith(".md") and Path(pair[1] or pair[0]).name != "README.md":
            out.append(pair)
    return out


def compare(repo: Path, base: str) -> tuple[list[dict], collections.Counter]:
    """(the entries whose results differ, how many entries of each kind)."""
    found, counts = [], collections.Counter()
    with tempfile.TemporaryDirectory() as folder:
        for old, new in changed_entries(repo, base):
            if not (old and new):
                counts["new" if new else "removed"] += 1
                continue
            before = _git(repo, "show", f"{base}:{old}").replace("\r\n", "\n")
            after = (repo / new).read_text(encoding="utf-8", errors="replace")
            changes = differences(read_entry(before, Path(folder)), read_entry(after, Path(folder)))
            counts["differ" if changes else "same"] += 1
            if changes:
                found.append({"entry": new.removeprefix(JOURNALS + "/"), "changes": changes,
                              "explained": has_new_changelog_row(before, after)})
    return found, counts


# ---------- the report ----------


def _cell(lines: list[str]) -> str:
    """Text of an entry inside a table: no markup of its own, one line, not too long."""
    out = []
    for line in lines[:8]:
        line = " ".join(line.split())
        line = line if len(line) <= MAX_CELL else line[:MAX_CELL] + "..."
        out.append(line.replace("&", "&amp;").replace("<", "&lt;").replace("|", "&#124;").replace("`", "'").replace("[", "&#91;"))
    return "<br>".join(out + ([f"and {len(lines) - 8} more"] if len(lines) > 8 else []))


def report(found: list[dict], counts: collections.Counter) -> str:
    words = [(counts["differ"], "with another result"), (counts["same"], "with the same results"),
             (counts["new"], "new"), (counts["removed"], "removed")]
    lines = ["### What changes for an author", "",
             f"Changed entries: {sum(counts.values())}"
             + (" (" + ", ".join(f"{n} {what}" for n, what in words if n) + ")" if counts else "") + "."]
    if not found:
        return "\n".join(lines)
    rows = [f"| {_cell([item['entry']])} | {name} | {_cell(before)} | {_cell(after)} | {'yes' if item['explained'] else NO_ROW} |"
            for item in sorted(found, key=lambda i: (i["explained"], i["entry"])) for name, before, after in item["changes"]]
    lines += ["", "| Entry | What is read | Before | After | Changelog |", "|---|---|---|---|---|", *rows[:MAX_ROWS]]
    if len(rows) > MAX_ROWS:
        lines += ["", f"{len(rows) - MAX_ROWS} more rows are not shown."]
    lines += ["", "Compare each new value with the page the entry cites. This table cannot tell which version is right."]
    missing = [item["entry"] for item in found if not item["explained"]]
    if missing:
        lines += ["", f"**Failed:** {len(missing)} of these entries have no new Changelog row. Add one that says what changed, "
                      "on which source, and when it was read."]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Compare what the readers return for the changed entries, before and after.")
    parser.add_argument("--base", help="the commit to compare with (default: the merge base with origin/main)")
    parser.add_argument("--repo", type=Path, default=REPO, help="the repository (default: the one this script is in)")
    args = parser.parse_args(argv)
    try:
        base = args.base or _git(args.repo, "merge-base", "origin/main", "HEAD").strip()
        found, counts = compare(args.repo, base)
    except CannotCompare as exc:
        print(f"Nothing was compared. {exc}", file=sys.stderr)
        return 2
    print(report(found, counts))
    return 1 if any(not item["explained"] for item in found) else 0


if __name__ == "__main__":
    sys.exit(main())
