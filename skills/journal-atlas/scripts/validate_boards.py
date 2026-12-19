#!/usr/bin/env python3
"""Validate the editorial-board data under data/editorial-boards/.

Checks every venue file against a closed schema and refuses personal data the
project does not record:
  - only known fields, at the top level and per member (an unknown field fails);
  - no field named email, country, nationality, photo or phone, anywhere;
  - no "@" in any value (catches e-mail addresses pasted into a name or role);
  - board_url and read are required; read is an ISO date;
  - role_class is one of the six classes;
  - the file name and "venue" agree, and a journal entry with that slug exists
    under skills/journal-atlas/references/journals/;
  - aliases.json is well formed;
  - people-index.json matches a fresh build_board_index.py run.
A board read more than 12 months ago is reported as stale (a warning, not a failure).

    python skills/journal-atlas/scripts/validate_boards.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import build_board_index  # noqa: E402

BOARDS = build_board_index.BOARDS
JOURNALS = SCRIPTS.parent / "references" / "journals"

ROLE_CLASSES = {"editor-in-chief", "editor", "associate-editor", "board", "advisory", "other"}
TOP_FIELDS = {"venue": True, "title": True, "board_url": True, "read": True, "members": True, "excluded": False}
MEMBER_FIELDS = {"name": True, "role": True, "role_class": True, "affiliation": True, "orcid": False}
EXCLUDED_REASONS = {"past_or_former", "deceased", "publisher_staff", "duplicate_listing"}
FORBIDDEN = {"email", "e-mail", "mail", "country", "nationality", "photo", "picture", "image", "phone", "telephone"}
ORCID = re.compile(r"^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STALE_DAYS = 365
# The board README must keep telling listed people they can be removed.
REMOVAL_SENTENCE = "Anyone listed here can ask to have their entry removed"


def _walk(value, path, errors):
    """Forbidden field names and '@' anywhere in the structure."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k.lower() in FORBIDDEN:
                errors.append(f"{path}.{k}: field '{k}' is not recorded (no email, country, nationality, photo or phone)")
            _walk(v, f"{path}.{k}", errors)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _walk(v, f"{path}[{i}]", errors)
    elif isinstance(value, str) and "@" in value:
        errors.append(f"{path}: value contains '@' (no e-mail addresses or handles)")


def _fields(obj, spec, where, errors):
    for k in obj:
        if k not in spec and k.lower() not in FORBIDDEN:
            errors.append(f"{where}: unknown field '{k}'")
    for k, required in spec.items():
        if required and k not in obj:
            errors.append(f"{where}: missing field '{k}'")


def entry_slugs(journals: Path) -> set[str]:
    return {p.stem for p in journals.rglob("*.md")}


def validate_venue(path: Path, slugs: set[str], today: dt.date) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"not valid JSON: {e}"], []
    if not isinstance(data, dict):
        return ["top level must be an object"], []
    _walk(data, "$", errors)
    _fields(data, TOP_FIELDS, "$", errors)

    venue = data.get("venue")
    if venue != path.stem:
        errors.append(f"$.venue '{venue}' does not match the file name '{path.stem}'")
    if venue not in slugs:
        errors.append(f"$.venue '{venue}' has no journal entry (references/journals/**/{venue}.md)")
    for k in ("title", "board_url"):
        if k in data and (not isinstance(data[k], str) or not data[k].strip()):
            errors.append(f"$.{k} must be a non-empty string")
    url = data.get("board_url")
    if isinstance(url, str) and not url.startswith("https://"):
        errors.append("$.board_url must be an https:// URL")
    read = data.get("read")
    if "read" in data:
        if not isinstance(read, str) or not DATE.match(read):
            errors.append("$.read must be a date, YYYY-MM-DD")
        else:
            try:
                day = dt.date.fromisoformat(read)
                if day > today:
                    errors.append(f"$.read {read} is in the future")
                elif (today - day).days > STALE_DAYS:
                    warnings.append(f"board read {read}, more than 12 months ago: re-read it")
            except ValueError:
                errors.append(f"$.read '{read}' is not a real date")

    excluded = data.get("excluded", {})
    if not isinstance(excluded, dict):
        errors.append("$.excluded must be an object of counts")
    else:
        for k, v in excluded.items():
            if k not in EXCLUDED_REASONS:
                errors.append(f"$.excluded: unknown reason '{k}' (use {sorted(EXCLUDED_REASONS)})")
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                errors.append(f"$.excluded.{k} must be a count (integer >= 0)")

    members = data.get("members")
    if "members" in data and (not isinstance(members, list) or not members):
        errors.append("$.members must be a non-empty list")
        members = []
    for i, m in enumerate(members or []):
        where = f"$.members[{i}]"
        if not isinstance(m, dict):
            errors.append(f"{where} must be an object")
            continue
        _fields(m, MEMBER_FIELDS, where, errors)
        for k in ("name", "role"):
            if k in m and (not isinstance(m[k], str) or not m[k].strip()):
                errors.append(f"{where}.{k} must be a non-empty string")
        if "role_class" in m and m["role_class"] not in ROLE_CLASSES:
            errors.append(f"{where}.role_class '{m['role_class']}' is not one of {sorted(ROLE_CLASSES)}")
        if "affiliation" in m and m["affiliation"] is not None and (not isinstance(m["affiliation"], str) or not m["affiliation"].strip()):
            errors.append(f"{where}.affiliation must be a non-empty string or null")
        if "orcid" in m and (not isinstance(m["orcid"], str) or not ORCID.match(m["orcid"])):
            errors.append(f"{where}.orcid must look like 0000-0000-0000-0000")
    return errors, warnings


def validate_aliases(path: Path, listings: set[tuple[str, str]]) -> list[str]:
    if not path.exists():
        return []
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"not valid JSON: {e}"]
    _walk(data, "$", errors)
    _fields(data, {"about": False, "aliases": True}, "$", errors)
    for i, a in enumerate(data.get("aliases", [])):
        where = f"$.aliases[{i}]"
        if not isinstance(a, dict):
            errors.append(f"{where} must be an object")
            continue
        _fields(a, {"listings": True, "evidence": True}, where, errors)
        refs = a.get("listings", [])
        if not isinstance(refs, list) or len(refs) < 2:
            errors.append(f"{where}.listings must name at least two listings")
            continue
        if not isinstance(a.get("evidence"), str) or not a.get("evidence", "").strip():
            errors.append(f"{where}.evidence must say what proves the merge")
        for j, r in enumerate(refs):
            if not isinstance(r, dict):
                errors.append(f"{where}.listings[{j}] must be an object")
                continue
            _fields(r, {"venue": True, "name": True}, f"{where}.listings[{j}]", errors)
            if (r.get("venue"), r.get("name")) not in listings:
                errors.append(f"{where}.listings[{j}]: no member '{r.get('name')}' on board '{r.get('venue')}'")
    return errors


def removal_hash(name: str) -> str:
    """The key a removal is stored under: sha256 of the normalized name, so the
    list of people who asked to be removed does not itself name them."""
    return hashlib.sha256(build_board_index.norm_name(name).encode("utf-8")).hexdigest()


def validate_removals(boards: Path) -> list[str]:
    """Anyone who asked to be removed must stay out of every venue file,
    including after a board is re-read (removals.json: a list of
    {"name_sha256": ..., "requested": "YYYY-MM-DD"})."""
    path = boards / build_board_index.REMOVALS_NAME
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"{path.name}: not valid JSON ({e})"]
    if not isinstance(data, list):
        return [f"{path.name}: must be a list"]
    errors: list[str] = []
    wanted: set[str] = set()
    for i, r in enumerate(data):
        where = f"{path.name}[{i}]"
        if not isinstance(r, dict) or set(r) != {"name_sha256", "requested"}:
            errors.append(f"{where}: must be exactly {{name_sha256, requested}}")
            continue
        if not re.fullmatch(r"[0-9a-f]{64}", str(r["name_sha256"])):
            errors.append(f"{where}.name_sha256 must be 64 hex characters")
        if not DATE.match(str(r["requested"])):
            errors.append(f"{where}.requested must be a date, YYYY-MM-DD")
        wanted.add(str(r["name_sha256"]))
    for listing in build_board_index.load_listings(boards):
        if removal_hash(listing["name"]) in wanted:
            errors.append(f"{listing['venue']}: lists a person who asked to be removed (see {path.name})")
    return errors


def validate(boards: Path = BOARDS, journals: Path = JOURNALS, today: dt.date | None = None) -> tuple[int, list[str]]:
    """Return (error count, printable lines)."""
    today = today or dt.date.today()
    slugs = entry_slugs(journals)
    lines: list[str] = []
    n_err = 0
    listings: set[tuple[str, str]] = set()
    venue_ok = True
    files = build_board_index.venue_files(boards)
    if not files:
        return 1, [f"FAIL no venue files in {boards}"]
    for path in files:
        errors, warnings = validate_venue(path, slugs, today)
        if errors:
            venue_ok = False
            n_err += len(errors)
            lines.append(f"FAIL {path.name} ({len(errors)} errors)")
            lines += [f"     {e}" for e in errors]
        else:
            data = json.loads(path.read_text(encoding="utf-8"))
            listings |= {(data["venue"], m["name"]) for m in data["members"]}
            lines.append(f"OK   {path.name}: {len(data['members'])} members, read {data['read']}")
        lines += [f"WARN {path.name}: {w}" for w in warnings]
    alias_errors = validate_aliases(boards / build_board_index.ALIASES_NAME, listings) if venue_ok else []
    if alias_errors:
        n_err += len(alias_errors)
        lines.append(f"FAIL {build_board_index.ALIASES_NAME}")
        lines += [f"     {e}" for e in alias_errors]
    removal_errors = validate_removals(boards) if venue_ok else []
    readme = boards / "README.md"
    if readme.exists() and REMOVAL_SENTENCE not in readme.read_text(encoding="utf-8"):
        removal_errors.append(f"README.md must keep the removal route: '{REMOVAL_SENTENCE}'")
    if removal_errors:
        n_err += len(removal_errors)
        lines.append(f"FAIL {build_board_index.REMOVALS_NAME}")
        lines += [f"     {e}" for e in removal_errors]
    if venue_ok and not alias_errors:
        problems = build_board_index.check(boards)
        n_err += len(problems)
        lines += [f"FAIL {p}" for p in problems] or [f"OK   {build_board_index.INDEX_NAME} is current"]
    else:
        lines.append(f"SKIP {build_board_index.INDEX_NAME} freshness (fix the errors above first)")
    return n_err, lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", type=Path, default=BOARDS, help="editorial-boards directory")
    ap.add_argument("--journals", type=Path, default=JOURNALS, help="journal entries directory")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    n_err, lines = validate(args.dir, args.journals)
    print("\n".join(lines))
    print(f"\n{'FAIL' if n_err else 'PASS'}: {n_err} errors")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main())
