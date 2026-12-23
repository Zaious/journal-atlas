"""Which records are written to the dataset.

verify.py says what was found about the venue behind a call. This file says how
much of that is enough. A record is written when at least one of these holds:

  1. the call belongs to a venue that has an entry;
  2. it names a journal that JUFO or the Norwegian Register puts at level 1 or
     above;
  3. its own address, or a page that a reviewer found, is on a site of a
     university or school, or of a society in references/societies/;
  4. PhilEvents lists it and names a host that is an institution of the
     Research Organization Registry. The signal keeps saying "listed-host": it
     is what the listing says, not what the host's own site was seen to say.

Not enough, alone or together: a journal's name in OpenAlex or in DOAJ, a zone
of the CAS partition, a level of 0 or X in a register, and a host named by any
other site. A record that meets none of the four is not written at all; the
collector prints how many there were.
"""
from __future__ import annotations

REGISTERS = ("jufo", "norwegian-register")
LEVELS = ("1", "2", "3")
LISTED_HOST_COUNTS_ON = ("philevents",)

# Sites with a parser whose calls are not in the dataset, and why.
NOT_USED = {
    "wikicfp": "Anybody can post there and posts are not checked before they appear; for most calls nothing showed who organizes them.",
}


def basis(record: dict) -> str | None:
    """The first of the four rules that the record meets: "entry", "register",
    "address" or "listed-host"; None when it meets none."""
    verification = record.get("verification") or {}
    if verification.get("status") == "entry":
        return "entry"
    signals = verification.get("signals") or []
    if any(s.get("source") in REGISTERS and s.get("level") in LEVELS for s in signals):
        return "register"
    if any(s.get("source") == "address" or s.get("basis") in ("address", "host-page") for s in signals):
        return "address"
    if any(s.get("basis") == "listed-host" for s in signals) and any(
            s.get("site") in LISTED_HOST_COUNTS_ON for s in record.get("sources") or []):
        return "listed-host"
    return None


def written(record: dict) -> bool:
    return basis(record) is not None and not any(s.get("site") in NOT_USED for s in record.get("sources") or [])
