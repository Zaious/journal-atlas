#!/usr/bin/env python3
"""Build the list of institutions that the calls for papers are checked against.

The list is cut from a data dump of the Research Organization Registry (ROR,
https://ror.org, CC0): the active records whose types include "education", each
with its ROR id, its names, and the hosts it gives as its own. Nothing else of
a record is kept.

    python build_institutions.py path/to/vX.Y-YYYY-MM-DD-ror-data.zip

The dump is published at https://zenodo.org/communities/ror-data (schema v2).
This script reads a file that is already on disk and never the network. The
result, institutions.json beside this script, is not in the repository; see
data/calls-for-papers/README.md for what is done with it and without it.

A host is taken from the `domains` of a record and from a website link that has
no path: "https://www.example.edu/" gives "example.edu", and a website such as
"https://sites.example.com/some-school" gives nothing, because that host is not
the institution's own.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

OUT = Path(__file__).resolve().parent / "institutions.json"
TYPE = "education"
_HOST = re.compile(r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$")
_RELEASE = re.compile(r"v(\d+(?:\.\d+)*)-(\d{4}-\d{2}-\d{2})-ror-data")


def read_dump(path: Path) -> tuple[list[dict], str]:
    """(the records, the name of the file they came from)."""
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.endswith(".json")]
            if not names:
                raise SystemExit(f"no .json file in {path}")
            name = sorted(names)[-1]
            with archive.open(name) as handle:
                return json.load(io.TextIOWrapper(handle, encoding="utf-8")), name
    return json.loads(path.read_text(encoding="utf-8")), path.name


def own_host(value: str | None) -> str | None:
    """The host of a website link when the link is the root of that host."""
    parts = urlsplit((value or "").strip())
    if parts.path.strip("/") or parts.query:
        return None
    host = (parts.hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    return host if _HOST.match(host) else None


def cut(record: dict) -> dict | None:
    """What is kept of one ROR record, or None when it is not an active institution of the kept type."""
    if record.get("status") != "active" or TYPE not in (record.get("types") or []):
        return None
    names = record.get("names") or []
    display = next((n["value"] for n in names if "ror_display" in (n.get("types") or [])), None)
    if not display:
        return None
    hosts = set()
    for domain in record.get("domains") or []:
        domain = domain.strip().lower()
        if _HOST.match(domain):
            hosts.add(domain)
    for link in record.get("links") or []:
        if link.get("type") == "website":
            host = own_host(link.get("value"))
            if host:
                hosts.add(host)
    others = sorted({n["value"] for n in names
                     if n.get("value") and n["value"] != display and "acronym" not in (n.get("types") or [])})
    return {"id": record["id"].rsplit("/", 1)[-1], "name": display, "hosts": sorted(hosts), "names": others}


def build(records: list[dict], source: str) -> dict:
    kept = sorted(filter(None, map(cut, records)), key=lambda o: o["id"])
    release = _RELEASE.search(source)
    return {
        "source": "Research Organization Registry (ROR) data dump, CC0",
        "file": source,
        "version": release.group(1) if release else None,
        "released": release.group(2) if release else None,
        "kept": f"active records whose types include \"{TYPE}\": id, names, own hosts",
        "organizations": kept,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("dump", type=Path, help="the ROR data dump: the .zip from Zenodo, or the .json inside it")
    ap.add_argument("--out", type=Path, default=OUT, help="where to write the list (default: beside this script)")
    args = ap.parse_args(argv)
    if not args.dump.is_file():
        print(f"no file at {args.dump}", file=sys.stderr)
        return 2
    records, source = read_dump(args.dump)
    data = build(records, source)
    args.out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    kept = data["organizations"]
    print(f"{len(records)} records read from {source}")
    print(f"{len(kept)} institutions kept, {sum(1 for o in kept if o['hosts'])} with a host of their own")
    print(f"written: {args.out} ({args.out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
