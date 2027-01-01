#!/usr/bin/env python3
"""
weekly.py - What one week brought: new calls, calls that close soon, new venues, changed rules.

Compares the repository as it was when the week began with the working copy and
writes data/weekly/<year>-w<week>.json, which the site shows at /weekly/. Weeks
run from Monday to Sunday, in UTC.

    python scripts/weekly.py                    # the week that ended last, or the running one with --day
    python scripts/weekly.py --day 2027-01-01   # the week of that day, up to that day

"New" means new in this repository: a call can have been announced earlier. A
changed rule is a changed record: the venue changed it, or the entry had it
wrong. The file does not say which; the entries' Changelogs do. A value that
was blank before is counted and not listed, and a rule that is only worded
differently is neither. No network.

Exit codes:
    0 - written
    2 - the week could not be read (the history does not go back that far, or the day lies ahead)

License: MIT
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402
import venue_terms  # noqa: E402
from cfp import official  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "data" / "weekly"
CALLS = "data/calls-for-papers/calls.json"
SOON = 14  # days after the last day of the week
JOURNALS = "skills/journal-atlas/references/journals"
FEE = ("answer", "submission", "publication", "page", "page_unpriced", "donation", "open_access")


class CannotRead(Exception):
    pass


def _git(*args: str) -> bytes:
    run = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True)
    if run.returncode:
        raise CannotRead(f"git {args[0]}: {run.stderr.decode('utf-8', 'replace').strip()}")
    return run.stdout


def week_of(day: dt.date) -> tuple[dt.date, dt.date]:
    monday = day - dt.timedelta(days=day.weekday())
    return monday, monday + dt.timedelta(days=6)


def name_of(monday: dt.date) -> str:
    year, week, _ = monday.isocalendar()
    return f"{year}-w{week:02d}"


def state_before(monday: dt.date, folder: Path) -> str:
    """The files as the main line had them when the week began; the commit they come from."""
    commit = _git("rev-list", "-1", "--first-parent", f"--before={monday.isoformat()}T00:00:00+00:00", "HEAD").decode().strip()
    if not commit:
        raise CannotRead(f"the history does not go back to {monday}")
    packed = _git("archive", "--format=tar", commit, "--", JOURNALS, CALLS)
    with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
        tar.extractall(folder, filter="data") if hasattr(tarfile, "data_filter") else tar.extractall(folder)
    return commit


# ---------- calls ----------


def _listed(path: Path) -> list[dict]:
    return [c for c in json.loads(path.read_text(encoding="utf-8"))["calls"] if c.get("deadline") and c["verification"]["status"] != "unverified"]


def _on_hci_list(call: dict) -> bool:
    """As onHciList in demo/frontend/src/calls.ts."""
    return any(s["site"] == "hci-deadlines" or (s["site"] == "ccfddl" and "/conference/HI/" in s["url"]) for s in call["sources"])


def _plain(text: str) -> str:
    return re.sub(r"[\W_]+", " ", text).strip().lower()


def listed_calls(root: Path, fields: dict[str, str]) -> list[dict]:
    """The calls of data/calls-for-papers/, each with the field of its venue or the area of its source."""
    out = []
    for c in _listed(root / CALLS):
        out.append({"id": c["id"], "title": c["title"], "kind": "journal" if c["kind"] in ("special-issue", "journal-call", "publication") else "conference",
                    "venue": c.get("venue_name"), "entry": c.get("venue"), "deadline": c["deadline"],
                    "url": c.get("official_url") or c["sources"][0]["url"],
                    "field": None if _on_hci_list(c) else fields.get(c.get("venue")),
                    "area": "hci" if _on_hci_list(c) else c.get("area"),
                    "first_seen": min(s["first_seen"] for s in c["sources"])})
    return out


def entry_calls(root: Path, day: dt.date, fields: dict[str, str]) -> list[dict]:
    """The special issues and conference deadlines that the entries record, one row per call."""
    single, _ = official.open_calls(day, root / JOURNALS)
    return [{"id": c["id"], "title": c["title"] if c["title"] != c["venue"] else None, "kind": "journal" if c["kind"] == "special-issue" else "conference",
             "venue": c["venue"], "entry": c["entry"], "deadline": c["deadline"], "url": (c["urls"] or [None])[0],
             "field": fields.get(c["entry"]), "area": None} for c in single]


def new_calls(before: list[dict], after: list[dict]) -> list[dict]:
    """Calls with neither an id nor a title and venue that was there before: a reworded row is no new call."""
    ids = {c["id"] for c in before}
    titles = {(c["entry"], _plain(c["title"] or "")) for c in before}
    return [c for c in after if c["id"] not in ids and (c["entry"], _plain(c["title"] or "")) not in titles]


# ---------- entries ----------


def read_entries(root: Path) -> dict[str, tuple[str, str]]:
    """{slug: (path below the journals folder, text)}"""
    base = root / JOURNALS
    return {p.stem: (p.relative_to(base).as_posix(), p.read_text(encoding="utf-8")) for p in fit_score.entry_files(base)}


def field_of(path: str) -> str:
    return path.split("/")[-2]


def title_of(text: str) -> str:
    return next((line[2:].strip() for line in text.splitlines() if line.startswith("# ")), "")


def rules_of(path: Path) -> dict:
    """What an author asks about a venue: {what: (the part that is compared, None where nothing is on record; the part that is shown)}."""
    terms = venue_terms.terms_of(path)
    fee, notice = terms["fee"], terms["ai_notice"]
    length = {k: terms[k] for k in ("words", "characters")}
    told = "disclose" if notice and notice["kind"] == "disclose" else notice  # whose page says it is the same to an author
    says_nothing = notice is None or notice["kind"] in ("silent", "unknown")
    return {
        "status": (fit_score.publication_status(path.read_text(encoding="utf-8"))[0] or "open",) * 2,
        "fee": (None if fee["answer"] == "unknown" else [fee[k] for k in FEE], fee),
        "length": (length if any(length.values()) else None, length),
        "ai": (None if not terms["ai_text"] and says_nothing else [terms["ai_text"], told], {k: terms[k] for k in ("ai_text", "ai_notice")}),
    }


def changed_rules(old: Path, new: Path, before: dict, after: dict) -> tuple[list[dict], int]:
    """(each rule that changed after it had been on record, how many were not on record and now are)"""
    rows, filled = [], 0
    for slug in sorted(set(before) & set(after)):
        if before[slug][1] == after[slug][1]:
            continue
        was, now = rules_of(old / JOURNALS / before[slug][0]), rules_of(new / JOURNALS / after[slug][0])
        for what, (value, shown) in now.items():
            if value == was[what][0]:
                continue
            if was[what][0] is None:
                filled += 1
            else:
                rows.append({"entry": slug, "name": title_of(after[slug][1]), "field": field_of(after[slug][0]), "what": what, "before": was[what][1], "after": shown})
    return rows, filled


def build(day: dt.date) -> dict:
    monday, sunday = week_of(day)
    through = min(day, sunday)
    with tempfile.TemporaryDirectory(prefix="w") as tmp:
        old = Path(tmp)
        commit = state_before(monday, old)
        was, now = read_entries(old), read_entries(REPO)
        fields = {slug: field_of(path) for slug, (path, _) in now.items()}
        listed = listed_calls(REPO, fields)
        own = entry_calls(REPO, through, fields)
        fresh = [c for c in listed if monday.isoformat() <= c["first_seen"] <= through.isoformat() and c["deadline"] >= through.isoformat()]
        fresh += new_calls(entry_calls(old, through, fields), own)
        rules, filled = changed_rules(old, REPO, was, now)
    until = (through + dt.timedelta(days=SOON)).isoformat()
    soon = [c for c in [*listed, *own] if through.isoformat() < c["deadline"] <= until]
    order = lambda c: (c["deadline"], c["title"] or c["venue"] or "")  # noqa: E731
    bare = lambda rows: [{k: v for k, v in c.items() if k not in ("id", "first_seen") and v is not None} for c in sorted(rows, key=order)]  # noqa: E731
    return {
        "week": name_of(monday), "from": monday.isoformat(), "to": sunday.isoformat(), "through": through.isoformat(), "compared_with": commit,
        "new_calls": bare(fresh), "closing": {"until": until, "calls": bare(soon)},
        "new_entries": [{"entry": s, "name": title_of(now[s][1]), "field": fields[s]} for s in sorted(set(now) - set(was))],
        "changed": rules, "filled": filled,
    }


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    today = dt.datetime.now(dt.timezone.utc).date()
    parser = argparse.ArgumentParser(description="Write what one week brought: new calls, calls that close soon, new venues, changed rules.")
    parser.add_argument("--day", type=dt.date.fromisoformat, default=today - dt.timedelta(days=today.weekday() + 1),
                        help="a day of the week to write, up to which it is read (default: last Sunday)")
    args = parser.parse_args(argv)
    try:
        if args.day > today:
            raise CannotRead(f"{args.day} lies ahead")
        found = build(args.day)
    except CannotRead as exc:
        print(f"Nothing was written. {exc}", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{found['week']}.json"
    path.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{path.relative_to(REPO).as_posix()}: {found['from']} to {found['through']}; {len(found['new_calls'])} new calls, "
          f"{len(found['closing']['calls'])} that close by {found['closing']['until']}, {len(found['new_entries'])} new venues, "
          f"{len(found['changed'])} changed rules, {found['filled']} blanks filled")
    return 0


if __name__ == "__main__":
    sys.exit(main())
