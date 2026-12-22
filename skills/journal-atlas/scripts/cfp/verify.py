"""What could be checked about the venue behind a call.

Not a blacklist and not a verdict. Every record gets one of three statuses:

    entry        the call belongs to a venue that has an entry
    evidence     no entry, but a check below found something; what it found is
                 listed in `signals`, as the source gives it
    unverified   nothing was found, or nothing could be checked; `reason` says which

Nothing is ever dropped for being unverified, and no record is labelled as
anything worse than that.

The checks, and nothing beyond them:

  * A call that names a journal is looked up in the ISSN spine
    (scripts/spine/journal_spine.db: OpenAlex joined with DOAJ, JUFO, the
    Norwegian Register and the CAS partition). The signals say which of those
    sources hold the journal and the level each gives it. A level is copied as
    it stands, the lowest included, with no comment.
  * A call that names no journal (a conference, a workshop, a prize) has no
    ISSN. What can be checked is whether its series is a source of the type
    "conference" in the spine (with the publisher OpenAlex gives for it), and
    whether the call's own address is on a domain of an academic kind
    (.edu, .edu.xx, .ac.xx) or on the domain of a society in
    references/societies/.

A journal is found in the spine by an ISSN a reviewer gave in overrides.json,
by its full name when the call's own address is on the same site as the
journal's homepage, or by its full name alone when that name has two words or
more and one journal only bears it. A one-word name, or a name several journals
share, is not matched on the name alone: it stays unverified until a reviewer
gives the ISSN.

Not used: the spine's retraction counts (joined to journals by name, and not
evidence for a venue), and its columns that are empty in the build read here
(Danish level, SJR, SNIP, Sherpa).

The spine is not in the repository (it is built locally, see
scripts/spine/README.md). Without it, the signals already in calls.json are
kept as they are and a record that has none is unverified for the stated
reason "the spine was not available".
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

from . import model

STATUSES = ("entry", "evidence", "unverified")
MATCHED_BY = ("issn", "name-and-address", "name")
SPINE_SOURCES = ("openalex", "doaj", "jufo", "norwegian-register", "cas")
ADDRESS_KINDS = ("academic-domain", "society-domain")

NOT_IN_SPINE = "no journal of this name in the spine"
SHARED_NAME = "several journals in the spine bear this name"
ONE_WORD = "a one-word name is not matched without an address or an ISSN"
NO_SPINE = "the spine was not available"
NOTHING_FOUND = "no series in the spine and no address on an academic or a society domain"
ISSN_NOT_FOUND = "the ISSN a reviewer gave is not in the spine"
JOURNAL_REASONS = (NOT_IN_SPINE, SHARED_NAME, ONE_WORD, ISSN_NOT_FOUND)

_ACADEMIC = re.compile(r"(?:^|\.)(?:edu|edu\.[a-z]{2}|ac\.[a-z]{2})$")
_SECOND_LEVEL = {"ac", "co", "com", "edu", "gov", "net", "org", "or", "ne", "go"}
_ISSN = re.compile(r"^\d{4}-?\d{3}[\dXx]$")


def host_of(url: str | None) -> str | None:
    host = (urlsplit(url).hostname or "") if url else ""
    return host[4:] if host.startswith("www.") else host or None


def site_of(host: str | None) -> str | None:
    """The registrable part of a host: "journals.vu.lt" -> "vu.lt", "x.ox.ac.uk" -> "ox.ac.uk"."""
    if not host:
        return None
    parts = host.split(".")
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in _SECOND_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def issn_key(value: str | None) -> str | None:
    return value.replace("-", "").upper() if value and _ISSN.match(value.strip()) else None


def _hyphen(key: str) -> str:
    return f"{key[:4]}-{key[4:]}"


class Spine:
    """Read-only access to the built spine."""

    COLUMNS = "issn_l, display_name, publisher, homepage, type, is_in_doaj, jufo_level, norway_level, cas_zone, built_on"

    def __init__(self, path: Path):
        self.path = path
        self._db = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        self._db.row_factory = sqlite3.Row
        self._names: dict[str, list[sqlite3.Row]] | None = None
        row = self._db.execute("select max(built_on) from journals").fetchone()
        self.built_on = row[0] if row else None

    @classmethod
    def open(cls, path: Path | None) -> "Spine | None":
        """None when there is no spine at `path`."""
        if path is None or not Path(path).is_file():
            return None
        return cls(Path(path))

    def by_issn(self, issn: str) -> sqlite3.Row | None:
        key = issn_key(issn)
        if not key:
            return None
        return self._db.execute(
            f"select {self.COLUMNS} from journals where issn_l = (select issn_l from issn_index where issn = ?) or issn_l = ?",
            (key, key)).fetchone()

    def by_name(self, name: str) -> list[sqlite3.Row]:
        if self._names is None:
            self._names = {}
            for row in self._db.execute(f"select {self.COLUMNS} from journals"):
                self._names.setdefault(model.name_key(row["display_name"] or ""), []).append(row)
        return self._names.get(model.name_key(name), [])


def signals_of(row) -> list[dict]:
    """Which sources hold this row, and the level each gives it. Copied, never weighed."""
    out: list[dict] = [{"source": "openalex", "type": row["type"]} if row["type"] else {"source": "openalex"}]
    if row["is_in_doaj"]:
        out.append({"source": "doaj"})
    if row["jufo_level"] not in (None, ""):
        out.append({"source": "jufo", "level": str(row["jufo_level"])})
    if row["norway_level"] not in (None, ""):
        out.append({"source": "norwegian-register", "level": str(row["norway_level"])})
    zone = re.match(r"\s*([1-4])", row["cas_zone"] or "")
    if zone:
        out.append({"source": "cas", "zone": zone.group(1)})
    return out


def _found(row, matched_by: str) -> dict:
    out = {"status": "evidence", "matched_by": matched_by, "issn_l": _hyphen(row["issn_l"]), "name": row["display_name"]}
    if row["publisher"]:
        out["publisher"] = row["publisher"]
    out["signals"] = signals_of(row)
    if row["built_on"]:
        out["as_of"] = row["built_on"]
    return out


def find_journal(spine: Spine, name: str, address: str | None = None, issn: str | None = None) -> dict:
    """The verification of a call that names a journal with no entry."""
    if issn:
        row = spine.by_issn(issn)
        return _found(row, "issn") if row else {"status": "unverified", "reason": ISSN_NOT_FOUND}
    rows = [r for r in spine.by_name(name) if r["type"] == "journal"]
    if not rows:
        return {"status": "unverified", "reason": NOT_IN_SPINE}
    site = site_of(host_of(address))
    if site:
        same = [r for r in rows if site_of(host_of(r["homepage"])) == site]
        if len(same) == 1:
            return _found(same[0], "name-and-address")
    if len(rows) > 1:
        return {"status": "unverified", "reason": SHARED_NAME}
    if len(model.name_key(name).split()) < 2:
        return {"status": "unverified", "reason": ONE_WORD}
    return _found(rows[0], "name")


def load_societies(folder: Path | None) -> dict[str, str]:
    """site -> slug, for the files in references/societies/ whose Type is Society."""
    out: dict[str, str] = {}
    if folder is None or not Path(folder).is_dir():
        return out
    for path in sorted(Path(folder).glob("*.md")):
        if path.name in ("TEMPLATE.md", "README.md"):
            continue
        text = path.read_text(encoding="utf-8")
        kind = re.search(r"\|\s*\*\*Type\*\*\s*\|\s*([^|]+?)\s*\|", text)
        url = re.search(r"\|\s*\*\*URL\*\*\s*\|\s*(https?://[^\s|]+)", text)
        # a society whose page sits under a path shares its site with others: the site says nothing then
        own_site = bool(url) and urlsplit(url.group(1)).path in ("", "/")
        site = site_of(host_of(url.group(1))) if own_site else None
        if kind and kind.group(1).strip().lower() == "society" and site:
            out[site] = path.stem
    return out


def address_signals(address: str | None, societies: dict[str, str]) -> list[dict]:
    host = host_of(address)
    if not host:
        return []
    out = []
    if _ACADEMIC.search(host):
        out.append({"source": "address", "kind": "academic-domain", "host": host})
    society = societies.get(site_of(host) or "")
    if society:
        out.append({"source": "address", "kind": "society-domain", "host": host, "society": society})
    return out


def find_event(spine: Spine | None, record: dict, societies: dict[str, str]) -> dict:
    """The verification of a call that names no journal."""
    signals: list[dict] = []
    out: dict = {}
    series = record.get("series")
    if spine is not None and series and len(model.name_key(series).split()) >= 2:
        rows = [r for r in spine.by_name(series) if r["type"] == "conference"]
        if len(rows) == 1:
            signals.append({"source": "openalex", "type": "conference"})
            out.update(matched_by="name", issn_l=_hyphen(rows[0]["issn_l"]), name=rows[0]["display_name"])
            if rows[0]["publisher"]:
                out["publisher"] = rows[0]["publisher"]
            if rows[0]["built_on"]:
                out["as_of"] = rows[0]["built_on"]
    signals += address_signals(record.get("official_url"), societies)
    if not signals:
        return {"status": "unverified", "reason": NOTHING_FOUND}
    return {"status": "evidence", **out, "signals": signals}


def names_a_journal(record: dict) -> bool:
    return bool(record.get("venue_name")) and record.get("kind") in ("special-issue", "journal-call")


def verify(records: list[dict], spine: Spine | None, societies: dict[str, str], issns: dict[str, str] | None = None) -> None:
    """Set `verification` on every record. `issns` maps the key of a journal's
    name (model.name_key) to the ISSN a reviewer gave for it."""
    issns = issns or {}
    for record in records:
        before = record.get("verification") or {}
        if record.get("class") == "entry-call":
            record["verification"] = {"status": "entry"}
        elif names_a_journal(record):
            if spine is None:
                # keep what an earlier run with the spine wrote for this journal, and claim nothing new
                key = model.name_key(record["venue_name"])
                same_journal = (key in issns if before.get("matched_by") == "issn"
                                else model.name_key(before.get("name") or "") == key)
                kept = (before.get("status") == "evidence" and before.get("issn_l") and same_journal
                        ) or (before.get("status") == "unverified" and before.get("reason") in JOURNAL_REASONS)
                record["verification"] = before if kept else {"status": "unverified", "reason": NO_SPINE}
            else:
                record["verification"] = find_journal(spine, record["venue_name"], record.get("official_url"),
                                                      issns.get(model.name_key(record["venue_name"])))
        else:
            found = find_event(spine, record, societies)
            if spine is None and before.get("status") == "evidence" and before.get("issn_l"):
                # the series was found in the spine on an earlier run: keep that, and refresh the address signals
                kept = [s for s in before.get("signals", []) if s.get("source") != "address"]
                found = {**before, "signals": kept + [s for s in found.get("signals", []) if s.get("source") == "address"]}
            record["verification"] = found


def counts(records: list[dict]) -> dict[str, int]:
    return {status: sum(1 for r in records if r.get("verification", {}).get("status") == status) for status in STATUSES}
