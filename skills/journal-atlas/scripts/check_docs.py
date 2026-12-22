#!/usr/bin/env python3
"""
check_docs.py — Checks on the documentation, and a report on entries that age.

Three modes. All are standard library only and run from any folder.

    python check_docs.py
        Fails (exit 1) when, in any Markdown file of the repository:
          - a relative link points to a file or folder that is not there
            (upper and lower case count, as they do on GitHub);
          - a link points to a heading that is not there (#anchor);
          - a Traditional Chinese document and its English original differ in
            their headings, their number of table rows or their counts;
          - a <!--n:...--> count is not what the corpus holds;
          - a living document states a number of entries as a plain number,
            with no count marker and no date.
        External links are not opened.

    python check_docs.py --expired-calls
        Lists calls for papers whose stated deadline has passed and that the
        entry does not call closed. Always exits 0: a call expires without
        anybody changing a file, so it must not block a pull request.

    python check_docs.py --monthly-report [--links 60]
        The list above, plus entries whose "Last verified" date is more than
        12 months old, plus a sample of external links that answer 404 or 410.
        The sample changes every month. Always exits 0. Opens the sampled
        links one at a time, so it needs the network; --links 0 opens none.

Both reports are Markdown. They name files, lines and dates and never repeat
text from an entry, so that a handle in an entry cannot notify anybody when
the report becomes a GitHub issue.
"""
from __future__ import annotations

import argparse
import random
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parents[3]
JOURNALS = "skills/journal-atlas/references/journals/"
REPO_URL = "https://github.com/Zaious/journal-atlas"
MAX_LISTED = 60

# Files whose links are examples to be replaced by whoever copies the file.
PLACEHOLDER_FILES = {"skills/journal-atlas/TEMPLATE.md", "use-cases/TEMPLATE.md"}

# Documents about the present state. A plain "493 entries" in one of these goes
# stale with the next batch, so it needs a marker, or a date in its paragraph.
LIVING_DOCUMENTS = [
    "README.md", "README.zh-Hant.md", "CONTRIBUTING.md",
    "docs/COVERAGE.md", "docs/zh-Hant/COVERAGE.md",
]


# ---------- reading Markdown ----------


def repo_files(root: Path = REPO) -> set[str]:
    """Every file git knows or would add, as paths from the root."""
    out = subprocess.run(
        ["git", "-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    return {line for line in out.splitlines() if (root / line).is_file()}


def without_code(text: str) -> str:
    """The text with code emptied, line numbers unchanged."""
    lines, fence = [], None
    for line in text.split("\n"):
        mark = re.match(r"\s*(?:>\s*)*(`{3,}|~{3,})", line)
        if fence:
            if mark and mark.group(1).startswith(fence):
                fence = None
            lines.append("")
        elif mark:
            fence = mark.group(1)
            lines.append("")
        else:
            lines.append(re.sub(r"(`+)(?!`).+?(?<!`)\1(?!`)", lambda m: " " * len(m.group(0)), line))
    return "\n".join(lines)


def headings(text: str) -> list[tuple[int, str]]:
    """(level, text) of every # heading outside code blocks."""
    found, fence = [], None
    for line in text.split("\n"):
        mark = re.match(r"\s*(`{3,}|~{3,})", line)
        if mark:
            if fence is None:
                fence = mark.group(1)
            elif mark.group(1).startswith(fence):
                fence = None
            continue
        m = re.match(r" {0,3}(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if m and fence is None:
            found.append((len(m.group(1)), m.group(2)))
    return found


def slug(heading: str) -> str:
    """The anchor GitHub gives a heading (before numbering repeated ones)."""
    text = re.sub(r"<!--.*?-->", "", heading)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*`]", "", text)
    text = re.sub(r"[^\w\- ]", "", text.strip().lower())
    return text.replace(" ", "-")


def anchors(text: str) -> set[str]:
    seen: dict[str, int] = {}
    result = set(re.findall(r"<a\s+(?:id|name)=[\"']([^\"']+)[\"']", text))
    for _, heading in headings(text):
        base = slug(heading)
        n = seen.get(base, 0)
        seen[base] = n + 1
        result.add(f"{base}-{n}" if n else base)
    return result


LINK = re.compile(r"\]\(\s*<?((?:[^()\s<>]|\([^()\s]*\))+)>?(?:\s+[\"'][^\"']*[\"'])?\s*\)")
SRC = re.compile(r"<(?:img|a)\b[^>]*?\b(?:src|href)=[\"']([^\"']+)[\"']")


def links(text: str) -> list[tuple[int, str]]:
    """(line number, target) of every link and image outside code."""
    found = []
    for number, line in enumerate(without_code(text).split("\n"), 1):
        found += [(number, m.group(1)) for rx in (LINK, SRC) for m in rx.finditer(line)]
    return found


# ---------- checks that fail ----------


def resolve(source: str, target: str) -> str | None:
    """The path from the repository root, or None if it leaves the repository."""
    parts = [] if target.startswith("/") else source.split("/")[:-1]
    for part in target.split("/"):
        if part == "..":
            if not parts:
                return None
            parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    return "/".join(parts)


def check_links(root: Path, files: set[str]) -> list[str]:
    folders = {"/".join(f.split("/")[:i]) for f in files for i in range(f.count("/") + 1)}
    cache: dict[str, set[str]] = {}
    problems = []
    own_blob = re.compile(re.escape(REPO_URL) + r"/(?:blob|tree)/main/(.+)")
    for source in sorted(f for f in files if f.endswith(".md") and f not in PLACEHOLDER_FILES):
        text = (root / source).read_text(encoding="utf-8")
        for line, target in links(text):
            own = own_blob.fullmatch(target)
            if own:
                target = "/" + own.group(1)
            elif re.match(r"[a-z][a-z0-9+.\-]*:|//", target, re.I):
                continue
            path, _, anchor = target.partition("#")
            path = unquote(path).split("?")[0]
            where = f"{source}:{line}"
            wanted = resolve(source, path) if path else source
            if wanted is None:
                # ../../issues/new works on GitHub; with a template it must exist.
                if not re.fullmatch(r"(\.\./)+(issues|pulls|discussions|releases)(/.*)?", path):
                    problems.append(f"{where}: {target} leaves the repository")
                template = re.search(r"[?&]template=([^&#]+)", target)
                if template and f".github/ISSUE_TEMPLATE/{template.group(1)}" not in files:
                    problems.append(f"{where}: no issue template {template.group(1)}")
                continue
            if wanted not in files and wanted not in folders:
                problems.append(f"{where}: {target} does not exist")
                continue
            if anchor and wanted.endswith(".md"):
                if wanted not in cache:
                    cache[wanted] = anchors((root / wanted).read_text(encoding="utf-8"))
                if unquote(anchor) not in cache[wanted]:
                    problems.append(f"{where}: {wanted} has no heading #{unquote(anchor)}")
    return problems


def language_pairs(files: set[str]) -> list[tuple[str, str]]:
    """(English, Traditional Chinese) for every translated document."""
    pairs = []
    for f in sorted(files):
        if f.endswith(".zh-Hant.md"):
            pairs.append((f.replace(".zh-Hant.md", ".md"), f))
        elif "/zh-Hant/" in f and f.endswith(".md"):
            pairs.append((f.replace("/zh-Hant/", "/"), f))
    return pairs


def shape(text: str) -> dict[str, object]:
    return {
        "heading levels": [level for level, _ in headings(text)],
        "number of table rows": sum(1 for line in without_code(text).split("\n") if line.startswith("|")),
        "counts": sorted(set(re.findall(r"<!--n:([a-z_]+)-->", text))),
    }


def check_pairs(root: Path, files: set[str]) -> list[str]:
    problems = []
    for english, chinese in language_pairs(files):
        if english not in files:
            problems.append(f"{chinese}: there is no {english}")
            continue
        a, b = (shape((root / f).read_text(encoding="utf-8")) for f in (english, chinese))
        for what in a:
            if a[what] != b[what]:
                left, right = a[what], b[what]
                if what == "counts":
                    left, right = sorted(set(left) - set(right)), sorted(set(right) - set(left))
                    detail = f"only in English {left}, only in Chinese {right}"
                else:
                    detail = f"English {left}, Chinese {right}"
                problems.append(f"{chinese}: {what} differ from {english}: {detail}")
    return problems


def check_counts(root: Path, files: set[str], counts: dict[str, int], synced: list[str]) -> list[str]:
    """Markers in every Markdown file, also in those sync_counts.py does not rewrite."""
    problems = []
    for f in sorted(f for f in files if f.endswith(".md")):
        text = (root / f).read_text(encoding="utf-8")
        for key, shown in re.findall(r"<!--n:([a-z_]+)-->(.*?)<!--/n-->", text):
            if str(counts.get(key)) != shown.replace(",", ""):
                hint = "run sync_counts.py" if f in synced else "add the file to DOCUMENTS in sync_counts.py and run it"
                problems.append(f"{f}: {key} says {shown}, the corpus has {counts.get(key)} ({hint})")
    return problems


PLAIN_COUNT = re.compile(r"(?<![\d,.\-])\d{3}(?=(?:[ -](?:\w+ ){0,2}(?:entries|entry|venues|journals)\b)|\s*(?:篇|筆))")


def check_plain_counts(root: Path) -> list[str]:
    problems = []
    for f in LIVING_DOCUMENTS:
        if not (root / f).is_file():
            continue
        text = without_code((root / f).read_text(encoding="utf-8"))
        text = re.sub(r"<!--n:[a-z_]+-->.*?<!--/n-->", "N", text)
        for paragraph in re.split(r"\n[ >]*\n", text):
            if re.search(r"\b20\d\d\b|jcdl2026", paragraph):
                continue
            for m in PLAIN_COUNT.finditer(paragraph):
                problems.append(f"{f}: plain number {m.group(0)!r} for entries: use a count marker, or say from when it is")
    return problems


# ---------- reports that do not fail ----------

MONTHS = {m: i for i, m in enumerate(
    "january february march april may june july august september october november december".split(), 1)}
_MONTH = "(?:" + "|".join(MONTHS) + ")"
DATE = re.compile(
    rf"(?P<iso>20\d\d-\d\d-\d\d)|(?P<d>\d{{1,2}}) (?P<m>{_MONTH}) (?P<y>20\d\d)"
    rf"|(?P<m2>{_MONTH}) (?P<d2>\d{{1,2}}),? (?P<y2>20\d\d)", re.I)
# The date somebody read a page, or that a page carries, is not a deadline.
READ_DATE = re.compile(
    rf"\b(?:read|retrieved|archived?|copy|copies|snapshot|accessed|checked|seen|dated|as of|on|of)"
    rf"(?: (?:on|of|dated|page|in a real browser))*[ :(]*(?:{DATE.pattern})".replace("?P<", "?P<x_"), re.I)
CALL = re.compile(r"special[- ]issues?|call for papers|\bcalls?\b|\bCFP\b|collection|open for submissions", re.I)
DEADLINE = re.compile(r"deadline|\bdue\b|closes|open calls?\b|submissions? (?:until|by)", re.I)
SAYS_CLOSED = re.compile(r"\bno (?:dated |specific |verified )?(?:open|call|special)|\bno longer|expired|\bclosed\b|passed|\bpast\b|not open", re.I)


def to_date(m: re.Match) -> date | None:
    g = m.groupdict()
    try:
        if g["iso"]:
            return date.fromisoformat(g["iso"])
        return date(int(g["y"] or g["y2"]), MONTHS[(g["m"] or g["m2"]).lower()], int(g["d"] or g["d2"]))
    except ValueError:
        return None


def expired_calls(text: str, today: date) -> list[tuple[int, list[date]]]:
    """(line, passed deadlines) for calls the entry does not call closed.

    Conference cycles are not calls in this sense, and the changelog records
    what was true once, so neither is read."""
    found = []
    section = ""
    for number, line in enumerate(text.split("\n"), 1):
        if line.startswith("## "):
            section = line[3:].strip().lower()
        if section in ("changelog", "conference specifics"):
            continue
        if not (CALL.search(line) and DEADLINE.search(line)) or SAYS_CLOSED.search(line):
            continue
        line = re.sub(r"https?://[^\s)|]+", "", line)
        line = READ_DATE.sub("", line)
        if line.count("|") > 5:  # Editorial Statements row: the first cell is the statement's date
            line = "|".join(line.split("|")[2:])
        passed = sorted({
            d for m in DATE.finditer(line)
            if (d := to_date(m)) and d < today
            and (DEADLINE.search(line[max(0, m.start() - 100):m.start()])
                 or line[m.start() - 1:m.start()] + line[m.end():m.end() + 1] == "()")
            and not re.match(r"(?: \w+){0,2} copy", line[m.end():])
        })
        if passed:
            found.append((number, passed))
    return found


def last_verified(text: str) -> date | None:
    m = re.search(r"\*\*Last verified\*\*:\s*(\d{4}-\d{2}-\d{2})", text)
    try:
        return date.fromisoformat(m.group(1)) if m else None
    except ValueError:
        return None


def entry_files(files: set[str]) -> list[str]:
    return sorted(f for f in files if f.startswith(JOURNALS) and f.endswith(".md"))


def file_link(path: str, line: int | None = None) -> str:
    # ?plain=1 is what makes GitHub honour a line number on a Markdown file.
    tail = f"?plain=1#L{line}" if line else ""
    name = path.removeprefix(JOURNALS)
    return f"[{name}{f':{line}' if line else ''}]({REPO_URL}/blob/main/{path}{tail})"


def listed(rows: list[str]) -> list[str]:
    if len(rows) > MAX_LISTED:
        rows = rows[:MAX_LISTED] + [f"- … and {len(rows) - MAX_LISTED} more"]
    return rows or ["None found."]


def calls_section(root: Path, files: set[str], today: date) -> list[str]:
    rows = []
    for f in entry_files(files):
        if "/conferences/" in f:
            continue
        for line, passed in expired_calls((root / f).read_text(encoding="utf-8"), today):
            rows.append(f"- {file_link(f, line)}: deadline {', '.join(d.isoformat() for d in passed)}")
    return [f"### Calls whose deadline has passed ({len(rows)})", "",
            "Found by reading the text, so a line may be listed wrongly. Say in the entry that the call is "
            "closed, or remove it.", "", *listed(rows)]


def verified_section(root: Path, files: set[str], today: date) -> list[str]:
    old = []
    for f in entry_files(files):
        d = last_verified((root / f).read_text(encoding="utf-8"))
        if d is None or (today - d).days > 365:
            old.append((d.isoformat() if d else "no date", f))
    rows = [f"- {d}: {file_link(f)}" for d, f in sorted(old)]
    return [f"### Entries last verified more than 12 months ago ({len(rows)})", "", *listed(rows)]


def link_status(url: str) -> int | None:
    """The HTTP status, or None when there was no answer."""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; link check)"})
    try:
        with urllib.request.urlopen(request, timeout=15) as answer:
            return answer.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:  # timeouts, TLS and DNS errors: not proof that a page is gone
        return None


def links_section(root: Path, files: set[str], today: date, size: int, fetch=link_status) -> list[str]:
    where: dict[str, tuple[str, int]] = {}
    for f in entry_files(files):
        for line, target in links((root / f).read_text(encoding="utf-8")):
            if target.startswith("http"):
                where.setdefault(target.split("#")[0], (f, line))
    sample = random.Random(f"{today:%Y-%m}").sample(sorted(where), min(size, len(where)))
    rows, unclear = [], 0
    for url in sample:
        status = fetch(url)
        if status in (404, 410):
            rows.append(f"- {file_link(*where[url])}: {status} for <{url}>")
        elif status is None or status >= 400:
            unclear += 1
    return [f"### Links that are gone ({len(rows)} in a sample of {len(sample)} out of {len(where)})", "",
            f"{unclear} more gave no clear answer (refused, timed out or a server error) and are not listed.",
            "", *listed(rows)]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n")[0])
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--expired-calls", action="store_true", help="list calls with a passed deadline; exit 0")
    mode.add_argument("--monthly-report", action="store_true", help="calls, old entries and dead links; exit 0")
    ap.add_argument("--links", type=int, default=60, help="how many external links the monthly report opens")
    args = ap.parse_args()

    files, today = repo_files(), date.today()
    if args.expired_calls:
        print("\n".join(calls_section(REPO, files, today)))
        return 0
    if args.monthly_report:
        print("\n".join([
            f"Checked on {today.isoformat()} by `check_docs.py --monthly-report`.", "",
            *calls_section(REPO, files, today), "",
            *verified_section(REPO, files, today), "",
            *links_section(REPO, files, today, args.links),
        ]))
        return 0

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import sync_counts
    problems = (check_links(REPO, files) + check_pairs(REPO, files)
                + check_counts(REPO, files, sync_counts.compute(), sync_counts.DOCUMENTS)
                + check_plain_counts(REPO))
    if problems:
        print(f"check_docs: {len(problems)} problem(s)")
        print("\n".join(f"  - {p}" for p in problems))
        return 1
    print(f"check_docs: links, anchors, counts and {len(language_pairs(files))} language pairs are fine")
    return 0


if __name__ == "__main__":
    sys.exit(main())
