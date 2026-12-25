"""What related_papers.py and topic_trend_scan.py share: where the entries are,
how to find one by name, and a small OpenAlex client.

Standard library only. The client never sends an email address. It sends an
API key only when OPENALEX_API_KEY is set, and then in a header, so the key
cannot show up in an address or an error message.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Optional

JOURNALS_ROOT = Path(__file__).resolve().parents[1] / "references" / "journals"

API = "https://api.openalex.org/"
PER_PAGE = 200
# Without a key OpenAlex serves only the first cursor page
# (https://help.openalex.org/api/authentication/, read 2026-12-22), but numbered
# pages work up to 10,000 records, key or no key. So numbered pages are used.
MAX_RECORDS = 10_000


class LookupFailed(ValueError):
    """The words given do not name exactly one entry (or one OpenAlex source)."""


# ---------- Entries ----------


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("&", " and ")).strip("-")


def _title(content: str) -> str:
    m = re.search(r"^# +(.+?)\s*$", content, re.M)
    return m.group(1) if m else ""


def abbreviations(content: str) -> set[str]:
    """The abbreviation in the Identity table, in lower case; empty when the
    cell is a placeholder or a remark such as "not stated on the pages read"."""
    m = re.search(r"^\|\s*\*\*Abbreviation\*\*\s*\|\s*([^|\n]*?)\s*\|", content, re.M)
    if not m:
        return set()
    lead = re.split(r"[,;(]| is | as ", m.group(1), maxsplit=1)[0].strip(" .*")
    if not lead or re.match(r"(?i)(pending|fill|not|none|no|blank|n/a|unknown)\b", lead):
        return set()
    return {lead.lower()} | {part.strip().lower() for part in lead.split("/") if len(part.strip()) > 1}


def find_entry(query: str, journals_root: Path = JOURNALS_ROOT) -> Path:
    """The one entry named by a file name, an abbreviation, a title, or a part
    of either. An exact match always wins over a partial one, and a part is
    whole words: "JPE" is not found in "EJPE"."""
    words = query.strip()
    slug = _slugify(words)
    entries = sorted(p for p in journals_root.rglob("*.md") if p.name != "README.md")
    if not entries:
        raise LookupFailed(f"no journal entries under {journals_root}")
    if not words:
        raise LookupFailed("the journal name is empty")
    texts = {p: p.read_text(encoding="utf-8") for p in entries}
    # A Chinese title has no slug, and no spaces between its words.
    edge = r"[^\W_]"
    part_of_title = re.compile(rf"(?<!{edge}){re.escape(words)}(?!{edge})" if slug else re.escape(words), re.IGNORECASE)
    for found in (
        [p for p in entries if slug and p.stem == slug],
        [p for p in entries if words.lower() in abbreviations(texts[p])],
        [p for p in entries if slug and _slugify(_title(texts[p])) == slug],
        [p for p in entries if slug and _slugify(_title(texts[p]).split(":")[0]) == slug],
        [p for p in entries if f"({words})" in _title(texts[p]).replace("（", "(").replace("）", ")")],
        [p for p in entries if slug and re.sub(r"^the-", "", p.stem) == re.sub(r"^the-", "", slug)],
        [p for p in entries if slug and f"-{slug}-" in f"-{p.stem}-"],
        [p for p in entries if part_of_title.search(_title(texts[p]))],
        [p for p in entries if slug and p.stem.startswith(slug)],
    ):
        if len(found) == 1:
            return found[0]
        if found:
            names = ", ".join(p.stem for p in found[:12])
            more = f" and {len(found) - 12} more" if len(found) > 12 else ""
            raise LookupFailed(f"'{query}' matches several entries; use one of: {names}{more}")
    raise LookupFailed(f"no entry is called '{query}'; try the full title or --issn")


def entry_issn(path: Path) -> str:
    content = path.read_text(encoding="utf-8")
    for label in ("Print", "Online"):
        m = re.search(rf"\|\s*\*\*ISSN \({label}\)\*\*\s*\|\s*([0-9]{{4}}-[0-9Xx]{{4}})", content)
        if m:
            return m.group(1)
    raise LookupFailed(f"the entry {path.stem} has no ISSN; look it up and pass --issn")


# ---------- OpenAlex ----------


def openalex_get(path: str, **params: Any) -> dict:
    """One GET request. Raises RuntimeError with a message for the user."""
    headers = {"User-Agent": "journal-atlas-scripts", "Accept": "application/json"}
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if key:
        headers["Authorization"] = f"Bearer {key}"
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            if exc.code == 429 and "daily" not in body and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            if exc.code == 429:
                raise RuntimeError(
                    "OpenAlex says the request limit is used up (HTTP 429). "
                    + ("Try again tomorrow." if key else
                       "Requests without a key share one daily allowance per network. A free key "
                       "(https://openalex.org/settings/api) gives a larger one: set it as "
                       "OPENALEX_API_KEY and run this again.")
                ) from None
            try:
                body = json.loads(body).get("message") or body
            except ValueError:
                pass
            raise RuntimeError(f"OpenAlex answered HTTP {exc.code}: {body[:300]}") from None
        except OSError as exc:  # URLError and timeouts
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"could not reach OpenAlex: {exc}") from None
    raise AssertionError("unreachable")


def openalex_source(issn: Optional[str] = None, openalex_id: Optional[str] = None) -> dict:
    """The OpenAlex record of a venue: id, display_name, issn."""
    fields = "id,display_name,issn"
    if openalex_id:
        return openalex_get("sources/" + urllib.parse.quote(openalex_id.rsplit("/", 1)[-1]), select=fields)
    results = openalex_get("sources", filter=f"issn:{issn}", select=fields)["results"]
    if not results:
        raise LookupFailed(f"OpenAlex has no source with ISSN {issn}")
    return results[0]


def works_filter(source_id: str, start: str, end: str) -> str:
    return (f"primary_location.source.id:{source_id.rsplit('/', 1)[-1]},"
            f"from_publication_date:{start},to_publication_date:{end}")


def openalex_works(where: str, select: str, limit: int = MAX_RECORDS) -> tuple[list[dict], int]:
    """(works, how many match), newest first. The list is shorter than the
    count when the venue published more than `limit` works in the window."""
    works: list[dict] = []
    total = page = 0
    limit = min(limit, MAX_RECORDS)
    while True:
        page += 1
        data = openalex_get("works", filter=where, select=select, sort="publication_date:desc",
                            page=page, **{"per-page": PER_PAGE})
        total = data["meta"]["count"]
        works.extend(data["results"])
        if not data["results"] or len(works) >= min(total, limit):
            return works[:limit], total
