"""What could be checked about the venue behind a call.

Not a blacklist and not a verdict. Every record gets one of three statuses:

    entry        the call belongs to a venue that has an entry
    evidence     no entry, but a check below found something; what it found is
                 listed in `signals`, as the source gives it
    unverified   nothing was found, or nothing could be checked; `reason` says which

This file only finds and records. Which records are written to the dataset is
decided in publish.py, which asks for more than "evidence": a name in OpenAlex
is a signal here and is not enough there.

The checks, and nothing beyond them:

  * A call that names a journal is looked up in the ISSN spine
    (scripts/spine/journal_spine.db: OpenAlex joined with DOAJ, JUFO, the
    Norwegian Register and the CAS partition). The signals say which of those
    sources hold the journal and the level each gives it. A level is copied as
    it stands, the lowest included, with no comment.
  * A call that names no journal (a conference, a workshop, a prize) has no
    ISSN. What can be checked is whether its series is a source of the type
    "conference" in the spine (with the publisher OpenAlex gives for it).
  * For every call, whether its own address is on a domain of an academic kind
    (.edu, .edu.xx, .ac.xx), on a host that one institution of the list cut
    from the Research Organization Registry gives as its own, or on the domain
    of a society in references/societies/.
    A host the registry leaves out can be added in overrides.json
    (`institution_hosts`); a signal matched on one says so (`host_from`).
  * For a call whose listing names a host, whether that name holds the full
    name of one institution of that list. This is what the listing says and
    not what the venue's own page shows; the signal says so (`listed-host`).
  * Where a reviewer found a page of an institution that announces the call
    and gave its address in overrides.json (`host_page`), whether that page is
    on a host of an institution of the list (`host-page`).

A journal is found in the spine by an ISSN a reviewer gave in overrides.json,
by its full name when the call's own address is on the same site as the
journal's homepage, or by its full name alone when that name has two words or
more and one journal only bears it. A one-word name, or a name several journals
share, is not matched on the name alone: it stays unverified until a reviewer
gives the ISSN.

Not used: the spine's retraction counts (joined to journals by name, and not
evidence for a venue), and its columns that are empty in the build read here
(Danish level, SJR, SNIP, Sherpa).

The spine and the institution list are not in the repository (they are built
locally, see scripts/spine/README.md). Without one of them, the signals it gave
on an earlier run are kept for as long as the record still names the same
journal, address and host, and a record that has none says which of the two
was not available.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

from . import model

STATUSES = ("entry", "evidence", "unverified")
MATCHED_BY = ("issn", "name-and-address", "name")
SPINE_SOURCES = ("openalex", "doaj", "jufo", "norwegian-register", "cas")
ADDRESS_KINDS = ("academic-domain", "society-domain")
INSTITUTION_BASES = ("address", "host-page", "listed-host")

NOT_IN_SPINE = "no journal of this name in the spine"
SHARED_NAME = "several journals in the spine bear this name"
ONE_WORD = "a one-word name is not matched without an address or an ISSN"
NO_SPINE = "the spine was not available"
NOTHING_FOUND = "no series in the spine, no address on an academic, institution or society domain, no listed host on the institution list"
NOT_ALL_CHECKED = "not checked in full: the spine or the institution list was not available"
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


_WORD = r"(?:and|at|&|[-\u2013\u2014])"
# punctuation, a joining word between spaces, or the first followed by the second ("), at ")
_SEPARATOR = re.compile(rf"(\s*[,;()/|](?:\s*[,;()/|])*(?:\s+{_WORD}(?=\s))?\s*|\s+{_WORD}\s+)", re.I)


def spans(text: str | None) -> list[str]:
    """The parts of a listed host that may be the name of an institution: the
    whole text, then every run of its parts (cut at commas, brackets, "and",
    "at", dashes), the longest first and, among runs of one length, the last first."""
    tokens = _SEPARATOR.split((text or "").strip())
    pieces = len(tokens) // 2 + 1
    out = []
    for length in range(pieces, 0, -1):
        for start in range(pieces - length, -1, -1):
            span = "".join(tokens[2 * start:2 * (start + length) - 1]).strip(" ,;()/|")
            if span and span not in out:
                out.append(span)
    return out


class Institutions:
    """The institutions cut from the ROR dump by scripts/spine/build_institutions.py."""

    def __init__(self, data: dict, path: Path | None = None):
        self.path = path
        self.released = data.get("released")
        self._hosts: dict[str, list[dict]] = {}
        self._orgs = {org["id"]: org for org in data.get("organizations") or []}
        self.added: set[str] = set()
        self._names: dict[str, dict[str, dict]] = {}
        for org in data.get("organizations") or []:
            for host in org.get("hosts") or []:
                self._hosts.setdefault(host, []).append(org)
            for name in [org["name"], *(org.get("names") or [])]:
                key = model.name_key(name)
                if len(key.split()) >= 2:
                    self._names.setdefault(key, {})[org["id"]] = org

    @classmethod
    def open(cls, path: Path | None) -> "Institutions | None":
        """None when there is no list at `path`."""
        if path is None or not Path(path).is_file():
            return None
        return cls(json.loads(Path(path).read_text(encoding="utf-8")), Path(path))

    def add_hosts(self, items: list[dict]) -> list[str]:
        """Add the hosts a reviewer gave (`ror`, `host`); returns why any of them was not added."""
        refused = []
        for item in items:
            org, host = self._orgs.get(item["ror"]), item["host"]
            if org is None:
                refused.append(f"{host}: no institution {item['ror']} in the list")
            elif host in self._hosts:
                refused.append(f"{host}: the list already gives this host ({self._hosts[host][0]['name']})")
            else:
                self._hosts[host] = [org]
                self.added.add(host)
        return refused

    def by_address(self, address: str | None) -> tuple[dict, str] | None:
        """(the institution, its host) when the address is on a host one institution gives as its own.

        The host of the address is tried first, then each host above it; the
        first that the list holds decides. A host several institutions give is
        not matched, and neither is a site that only hosts an institution's page."""
        labels = (host_of(address) or "").split(".")
        for start in range(len(labels) - 1):
            domain = ".".join(labels[start:])
            orgs = self._hosts.get(domain)
            if orgs:
                return (orgs[0], domain) if len(orgs) == 1 else None
        return None

    def by_listing(self, text: str | None) -> tuple[dict, str] | None:
        """(the institution, the part of the text that is its name) for a host as a listing names it.

        A part counts when it is the full name of one institution, in two words
        or more. A name several institutions bear is passed over."""
        for span in spans(text):
            key = model.name_key(span)
            orgs = self._names.get(key) if len(key.split()) >= 2 else None
            if orgs and len(orgs) == 1:
                return next(iter(orgs.values())), span
        return None


def institution_signals(record: dict, institutions: Institutions | None, before: dict | None = None,
                        host_page: dict | None = None) -> list[dict]:
    """What the institution list holds for the call's address, for a page of the
    host that a reviewer found (`host_page`: its address and the date it was
    read), and for the host the listing names.

    Without the list, the signals of an earlier run are kept where the address
    is still on the same host, the reviewer still gives the same page and the
    listing still names the same host."""
    address, listed = record.get("official_url"), record.get("organizer")
    page = (host_page or {}).get("page")
    if institutions is None:
        host = host_of(address) or ""
        named = {model.name_key(span) for span in spans(listed)} if listed else set()
        kept = []
        for signal in (before or {}).get("signals") or []:
            if signal.get("source") != "ror":
                continue
            domain = signal.get("domain")
            if signal.get("basis") == "address" and domain and (host == domain or host.endswith("." + domain)):
                kept.append(signal)
            elif signal.get("basis") == "host-page" and page and signal.get("page") == page:
                kept.append(signal)
            elif signal.get("basis") == "listed-host" and model.name_key(signal.get("listed_as")) in named:
                kept.append(signal)
        return kept
    out = []
    for basis, found, field in (("address", institutions.by_address(address), "domain"),
                                ("host-page", institutions.by_address(page), "domain"),
                                ("listed-host", institutions.by_listing(listed), "listed_as")):
        if found:
            signal = {"source": "ror", "basis": basis, "id": found[0]["id"], "name": found[0]["name"], field: found[1]}
            if field == "domain" and found[1] in institutions.added:
                signal["host_from"] = "reviewer"
            if basis == "host-page":
                signal.update(page=page, read=host_page.get("read"))
            if institutions.released:
                signal["as_of"] = institutions.released
            out.append(signal)
    return out


def find_series(spine: Spine, record: dict) -> dict:
    """What the spine holds for the series of a call that names no journal; {} when nothing."""
    series = record.get("series")
    if not series or len(model.name_key(series).split()) < 2:
        return {}
    rows = [r for r in spine.by_name(series) if r["type"] == "conference"]
    if len(rows) != 1:
        return {}
    out = {"matched_by": "name", "issn_l": _hyphen(rows[0]["issn_l"]), "name": rows[0]["display_name"]}
    if rows[0]["publisher"]:
        out["publisher"] = rows[0]["publisher"]
    if rows[0]["built_on"]:
        out["as_of"] = rows[0]["built_on"]
    out["signals"] = [{"source": "openalex", "type": "conference"}]
    return out


def spine_part(verification: dict | None) -> dict | None:
    """What a verification says of the venue itself, without what it says of one call's address or listing."""
    found = verification or {}
    if found.get("status") == "evidence" and found.get("issn_l"):
        return {**{k: v for k, v in found.items() if k != "spine"},
                "signals": [s for s in found.get("signals", []) if s.get("source") in SPINE_SOURCES]}
    reason = found.get("reason") if found.get("status") == "unverified" else found.get("spine")
    return {"status": "unverified", "reason": reason} if reason else None


def rests_on(verification: dict) -> str | None:
    """What an 'evidence' status rests on: "spine", "address" (the call's own
    page), "host-page" (a page of the host institution that a reviewer found)
    or "listing" (only what the listing says of the host)."""
    if verification.get("status") != "evidence":
        return None
    if verification.get("issn_l"):
        return "spine"
    signals = verification.get("signals", [])
    if any(s.get("source") == "address" or s.get("basis") == "address" for s in signals):
        return "address"
    return "host-page" if any(s.get("basis") == "host-page" for s in signals) else "listing"


def names_a_journal(record: dict) -> bool:
    return bool(record.get("venue_name")) and record.get("kind") in ("special-issue", "journal-call")


def _journal(record: dict, before: dict, spine: Spine | None, issns: dict[str, str]) -> dict:
    """What the spine holds for the journal a call names."""
    key = model.name_key(record["venue_name"])
    if spine is not None:
        return find_journal(spine, record["venue_name"], record.get("official_url"), issns.get(key))
    # keep what an earlier run with the spine wrote for this journal, and claim nothing new
    kept = spine_part(before)
    if kept and kept["status"] == "evidence":
        same_journal = key in issns if before.get("matched_by") == "issn" else model.name_key(before.get("name") or "") == key
        if same_journal:
            return kept
    elif kept and kept["reason"] in JOURNAL_REASONS:
        return kept
    return {"status": "unverified", "reason": NO_SPINE}


def _series(record: dict, before: dict, spine: Spine | None) -> dict:
    """What the spine holds for the series of an event; {} when nothing."""
    if spine is not None:
        return find_series(spine, record)
    kept = spine_part(before)
    # the series was found in the spine on an earlier run: keep that
    return {k: v for k, v in kept.items() if k != "status"} if kept and kept["status"] == "evidence" else {}


def verify(records: list[dict], spine: Spine | None, societies: dict[str, str], issns: dict[str, str] | None = None,
           institutions: Institutions | None = None, host_pages: dict[str, dict] | None = None) -> None:
    """Set `verification` on every record. `issns` maps the key of a journal's
    name (model.name_key) to the ISSN a reviewer gave for it; `host_pages` maps
    the id of a record to the page of its host that a reviewer found."""
    host_pages = host_pages or {}
    issns = issns or {}
    all_checked = spine is not None and institutions is not None
    for record in records:
        before = record.get("verification") or {}
        if record.get("class") == "entry-call":
            record["verification"] = {"status": "entry"}
            continue
        lists = sorted({s["site"] for s in record.get("sources") or []} & set(model.CURATED), key=model.CURATED.index)
        if lists and all(s["site"] in model.CURATED for s in record["sources"]):
            # Only lists of conferences kept by hand have it. That is said, and nothing is added to it.
            record["verification"] = {"status": "evidence", "signals": [{"source": "curated-list", "site": s} for s in lists]}
            continue
        # what the call's own address and its listing show, whatever the call is for
        extra = address_signals(record.get("official_url"), societies) + institution_signals(
            record, institutions, before, host_pages.get(record.get("id")))
        if names_a_journal(record):
            found = _journal(record, before, spine, issns)
            if found["status"] == "evidence":
                found["signals"] = found["signals"] + extra
            elif extra:
                # not found in the spine, and why, beside what the address shows
                found = {"status": "evidence", "spine": found["reason"], "signals": extra}
        else:
            series = _series(record, before, spine)
            signals = series.pop("signals", []) + extra
            if signals:
                found = {"status": "evidence", **series, "signals": signals}
            elif all_checked or before == {"status": "unverified", "reason": NOTHING_FOUND}:
                # an earlier run that had both found nothing: that still stands
                found = {"status": "unverified", "reason": NOTHING_FOUND}
            else:
                found = {"status": "unverified", "reason": NOT_ALL_CHECKED}
        record["verification"] = found


def counts(records: list[dict]) -> dict[str, int]:
    return {status: sum(1 for r in records if r.get("verification", {}).get("status") == status) for status in STATUSES}
