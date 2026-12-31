#!/usr/bin/env python3
"""Validate the calls-for-papers data under data/calls-for-papers/.

Checks calls.json, venue-candidates.json, sources.json and overrides.json
against a closed schema and refuses what the dataset does not record:
  - only known fields (an unknown field fails);
  - no field for a person, a contact or the text of an announcement
    (email, contact, organizers, editors, description, abstract, body, text...);
  - no e-mail address and no "@name" handle in any value;
  - a title or a note longer than the limit fails (it is text of the
    announcement, not a title);
  - kind, class, status, role, mode and listing take their listed values;
  - dates are real dates; addresses are http(s);
  - a record is "entry-call" exactly when it names an entry, and that entry
    exists under skills/journal-atlas/references/journals/;
  - every record has a source; no address belongs to two records; ids are unique;
  - every record has a verification status: "entry" exactly when it is linked
    to an entry, "evidence" with the signals found (known sources and levels
    only, nothing added to them; an institution by its ROR id and what it was
    matched on), or "unverified" with the reason;
  - every record rests on something (cfp/publish.py: an entry, a journal at
    level 1 or above in JUFO or the Norwegian Register, an address of an
    institution or a society, a host that PhilEvents names and the Research
    Organization Registry holds, or a list of conferences kept by hand); an "unverified" record is refused;
  - no record comes from a site that is not used;
  - status is what the deadline gives on the file's own "as_of" date, so a call
    already past on that date is not marked open;
  - the deadline is one that a source of the call gives: the date its page
    shows, or the date a reviewer read in its place (read_as);
  - no deadline is after the last day of the event. A record that breaks this
    and cannot be corrected here is listed in DEADLINE_AFTER_EVENT with what
    was read; the exception holds for those two dates only.

Reported as warnings, never as failures, because they come about without
anybody changing a file: calls marked open whose deadline has passed since
"as_of", a file not refreshed for more than 35 days, candidates that have
an entry by now, and an exception that no record needs any more.

    python skills/journal-atlas/scripts/validate_calls.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from cfp import conferences, match, model, outcome, publish, verify  # noqa: E402
from cfp.sources import SOURCES  # noqa: E402

REPO = SCRIPTS.parents[2]
DATA = REPO / "data" / "calls-for-papers"
JOURNALS = SCRIPTS.parent / "references" / "journals"

MAX_TITLE = 300
MAX_NOTE = 160
EVENT_KINDS = ("conference", "workshop")
STALE_DAYS = 35
VENUE_RULES = {"marker", "title", "series", "override", "field", "journal-word", "issue-number"}
SITE_STATUS = {"read", "refused", "failed", "not-used"}
FORBIDDEN = {"email", "e-mail", "mail", "contact", "contacts", "person", "people", "organizers", "organisers",
             "editor", "editors", "chair", "chairs", "speaker", "speakers", "phone", "description", "abstract",
             "body", "text", "details", "content", "html"}

# field: required?
CALL = {"id": True, "title": True, "kind": True, "class": True, "venue": True, "venue_rule": False,
        "venue_name": True, "organizer": True, "series": True, "deadline": True, "previous_deadlines": False,
        "extended": True, "status": True, "submit": False, "outcome": False, "dates": False, "area": False, "topics": True, "event": False, "official_url": True,
        "verification": True, "sources": True, "note": False}
VERIFICATION = {"status": True, "reason": False, "matched_by": False, "issn_l": False, "name": False,
                "publisher": False, "spine": False, "signals": False, "as_of": False}
# source: (the fields a signal of that source has, the values its level may take)
SIGNALS = {
    "openalex": ({"source", "type"}, None),
    "doaj": ({"source"}, None),
    "curated-list": ({"source", "site"}, ("site", set(publish.CURATED))),
    "jufo": ({"source", "level"}, ("level", {"0", "1", "2", "3"})),
    "norwegian-register": ({"source", "level"}, ("level", {"0", "1", "2", "X"})),
    "cas": ({"source", "zone"}, ("zone", {"1", "2", "3", "4"})),
    "address": ({"source", "kind", "host", "society"}, ("kind", set(verify.ADDRESS_KINDS))),
    "ror": ({"source", "basis", "id", "name", "domain", "host_from", "listed_as", "page", "read", "as_of"},
            ("basis", set(verify.INSTITUTION_BASES))),
}
# what a 'ror' signal was matched on, for each basis
ROR_MATCHED_ON = {"address": "domain", "host-page": "domain", "listed-host": "listed_as"}
INSTITUTION_HOST = {"ror": True, "host": True, "page": True, "read": True, "why": True}
_ROR_ID = re.compile(r"0[a-z0-9]{6}[0-9]{2}")
_HOST = re.compile(r"(?!www\.)(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}")
VENUE_ISSN = {"name": True, "issn": True, "why": True}
SOURCE = {"site": True, "role": True, "url": True, "listing": True, "deadline": True, "first_seen": True,
          "read": True, "venue_name": False, "read_as": False}
EVENT = {"start": False, "end": False, "city": False, "country": False, "mode": False}
PREVIOUS = {"deadline": True, "replaced": True}
CANDIDATE_CALL = {"call": True, "title": True, "deadline": True, "urls": True}
CALL_DATE = {"date": True, "for": True, "track": True, "timezone": False, "page": False, "part": False}
LICENCE = {"name": True, "url": True}
SITE = {"name": False, "licence": False, "site": True, "role": True, "home": True, "read": True, "status": True, "reason": False,
        "listings": False, "lists": False}
OVERRIDE = {"url": True, "why": True, "venue": False, "venue_name": False, "kind": False, "remove": False, "title": False,
            "host_page": False, "read": False, "deadline": False, "deadline_was": False, "gives": False, "submit": False, "paper": False,
            "extended": False}

# id: (the event's last day, the deadline, why it stands for now), for a call whose
# page gives a deadline after the event and that overrides.json does not correct yet.
# calls.json is generated; delete the line here when the correction is made.
DEADLINE_AFTER_EVENT: dict[str, tuple[str, str, str]] = {}


# An e-mail address, or a handle ("@name" at the start of a word). An "@" that
# stands for "at" in a title ("Graduate Conference @ UIUC", "PGSA@UTK") is neither.
_ADDRESS = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?:^|[\s(\[\"'])@\w{2,}")


def _walk(value, path, errors):
    if isinstance(value, dict):
        for k, v in value.items():
            if k.lower() in FORBIDDEN:
                errors.append(f"{path}.{k}: field '{k}' is not recorded (no people, no contacts, no text of the announcement)")
            _walk(v, f"{path}.{k}", errors)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _walk(v, f"{path}[{i}]", errors)
    elif isinstance(value, str) and _ADDRESS.search(value):
        errors.append(f"{path}: value holds an e-mail address or a handle (no contacts)")


def _fields(obj, spec, where, errors) -> bool:
    if not isinstance(obj, dict):
        errors.append(f"{where}: must be an object")
        return False
    for k in obj:
        if k not in spec and k.lower() not in FORBIDDEN:
            errors.append(f"{where}: unknown field '{k}'")
    for k, required in spec.items():
        if required and k not in obj:
            errors.append(f"{where}: missing field '{k}'")
    return True


def _date(value, where, errors, optional=False) -> dt.date | None:
    if value is None and optional:
        return None
    try:
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError
        return dt.date.fromisoformat(value)
    except ValueError:
        errors.append(f"{where}: must be a date, YYYY-MM-DD" + (" or null" if optional else ""))
        return None


def _url(value, where, errors, optional=False, https=False) -> None:
    """`https` asks for an https address, or one on a site that is read and answers on http only."""
    if value is None and optional:
        return
    plain = tuple(home + "/" for home in (getattr(m, "HOME", "") for m in SOURCES.values()) if home.startswith("http://"))
    starts = ("https://",) + plain if https else ("https://", "http://")
    ok = isinstance(value, str) and value.startswith(starts) and " " not in value
    if not ok:
        errors.append(f"{where}: must be an {'https' if https else 'http(s)'} address" + (" or null" if optional else ""))


def _name(value, where, errors, limit=MAX_TITLE) -> None:
    if value is not None and (not isinstance(value, str) or not value.strip() or len(value) > limit):
        errors.append(f"{where}: must be null or a string of at most {limit} characters")


def entry_slugs(journals: Path) -> set[str]:
    return {p.stem for p in journals.rglob("*.md") if p.name != "README.md"}


def _verification(value, where, errors, linked: bool | None) -> None:
    """`linked`: whether the record belongs to an entry (None for a candidate, which never does)."""
    if not _fields(value, VERIFICATION, where, errors):
        return
    status = value.get("status")
    if status not in verify.STATUSES:
        errors.append(f"{where}: status '{status}' is not one of {list(verify.STATUSES)}")
        return
    if linked is not None and (status == "entry") != linked:
        errors.append(f"{where}: status is 'entry' exactly when the call belongs to an entry")
    if status == "entry":
        if set(value) != {"status"}:
            errors.append(f"{where}: an 'entry' status carries nothing else; the entry holds the facts")
        return
    if status == "unverified":
        if set(value) != {"status", "reason"} or not isinstance(value.get("reason"), str) or not 0 < len(value["reason"]) <= MAX_NOTE:
            errors.append(f"{where}: 'unverified' says why in one line (reason) and carries no signal")
        return
    signals = value.get("signals")
    if not isinstance(signals, list) or not signals or "reason" in value:
        errors.append(f"{where}: 'evidence' lists what was found (signals) and gives no reason")
        return
    from_spine = False
    for k, signal in enumerate(signals):
        at = f"{where}.signals[{k}]"
        source = signal.get("source") if isinstance(signal, dict) else None
        if source not in SIGNALS:
            errors.append(f"{at}: source '{source}' is not one of {sorted(SIGNALS)}")
            continue
        allowed, graded = SIGNALS[source]
        if not set(signal) <= allowed:
            errors.append(f"{at}: a '{source}' signal has only {sorted(allowed)}")
        if graded and signal.get(graded[0]) not in graded[1]:
            errors.append(f"{at}: {graded[0]} '{signal.get(graded[0])}' is not one of {sorted(graded[1])}")
        if source == "address" and not isinstance(signal.get("host"), str):
            errors.append(f"{at}: an address signal names the host")
        if source == "ror":
            _ror(signal, at, errors)
        from_spine = from_spine or source in verify.SPINE_SOURCES
    if from_spine:
        if value.get("matched_by") not in verify.MATCHED_BY:
            errors.append(f"{where}: matched_by '{value.get('matched_by')}' is not one of {list(verify.MATCHED_BY)}")
        if not isinstance(value.get("issn_l"), str) or not re.fullmatch(r"\d{4}-\d{3}[\dX]", value["issn_l"]):
            errors.append(f"{where}: a venue found in the spine gives its ISSN-L")
        _date(value.get("as_of"), f"{where}.as_of", errors, optional=True)
    else:
        if not set(value) <= {"status", "spine", "signals"}:
            errors.append(f"{where}: evidence that is not from the spine carries the signals and, for a journal, "
                          "why the spine gave nothing ('spine'); nothing else")
        if "spine" in value and value["spine"] not in (*verify.JOURNAL_REASONS, verify.NO_SPINE):
            errors.append(f"{where}: 'spine' is one of the reasons a journal is not found in the spine")
    if from_spine and "spine" in value:
        errors.append(f"{where}: a venue found in the spine gives no reason for not being found there")
    for field in ("name", "publisher"):
        _name(value.get(field), f"{where}.{field}", errors)


def _ror(signal: dict, at: str, errors: list[str]) -> None:
    """An institution of the list: its ROR id and name, and what it was matched on."""
    if not isinstance(signal.get("id"), str) or not _ROR_ID.fullmatch(signal["id"]):
        errors.append(f"{at}: a 'ror' signal gives the ROR id of the institution")
    if not isinstance(signal.get("name"), str) or not signal["name"]:
        errors.append(f"{at}: a 'ror' signal gives the name of the institution")
    matched_on = ROR_MATCHED_ON.get(signal.get("basis"))
    if matched_on:
        other = next(f for f in ROR_MATCHED_ON.values() if f != matched_on)
        if not isinstance(signal.get(matched_on), str) or not signal[matched_on] or other in signal:
            errors.append(f"{at}: a 'ror' signal on the basis '{signal['basis']}' gives '{matched_on}' and not '{other}'")
    if "host_from" in signal and (signal["host_from"] != "reviewer" or matched_on != "domain"):
        errors.append(f"{at}: host_from is 'reviewer', on a signal that gives a domain, or absent")
    for field in ("name", "listed_as"):
        _name(signal.get(field), f"{at}.{field}", errors)
    _date(signal.get("as_of"), f"{at}.as_of", errors, optional=True)
    if signal.get("basis") == "host-page":
        _url(signal.get("page"), f"{at}.page", errors)
        _date(signal.get("read"), f"{at}.read", errors)
    elif "page" in signal or "read" in signal:
        errors.append(f"{at}: only a 'ror' signal on the basis 'host-page' gives a page and the date it was read")


def validate_calls(data, slugs: set[str], today: dt.date) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    _walk(data, "$", errors)
    if not _fields(data, {"generated": True, "as_of": True, "calls": True}, "$", errors):
        return errors, warnings
    as_of = _date(data.get("as_of"), "$.as_of", errors)
    if as_of and as_of > today:
        errors.append(f"$.as_of {as_of} is in the future")
    if as_of and (today - as_of).days > STALE_DAYS:
        warnings.append(f"calls read {as_of}, more than {STALE_DAYS} days ago: run collect_calls.py")
    calls = data.get("calls")
    if not isinstance(calls, list):
        return errors + ["$.calls must be a list"], warnings

    ids: set[str] = set()
    urls: dict[str, str] = {}
    passed = 0
    excepted: set[str] = set()
    for n, call in enumerate(calls):
        where = f"$.calls[{n}]"
        if not _fields(call, CALL, where, errors):
            continue
        where = f"{where} ({call.get('id')})"
        if not isinstance(call.get("id"), str) or not call.get("id"):
            errors.append(f"{where}: id must be a non-empty string")
        elif call["id"] in ids:
            errors.append(f"{where}: id is used twice")
        ids.add(call.get("id"))
        if not isinstance(call.get("title"), str) or not call["title"].strip():
            errors.append(f"{where}: title must be a non-empty string")
        elif len(call["title"]) > MAX_TITLE:
            errors.append(f"{where}: title has {len(call['title'])} characters (limit {MAX_TITLE}): a title, not the announcement")
        if "note" in call and (not isinstance(call["note"], str) or len(call["note"]) > MAX_NOTE):
            errors.append(f"{where}: note must be one line of at most {MAX_NOTE} characters, in your own words")
        for field, allowed in (("kind", model.KINDS), ("class", model.CLASSES), ("status", model.STATUSES)):
            if call.get(field) not in allowed:
                errors.append(f"{where}: {field} '{call.get(field)}' is not one of {list(allowed)}")
        if not isinstance(call.get("extended"), bool):
            errors.append(f"{where}: extended must be true or false")
        for field in ("venue_name", "organizer", "series"):
            _name(call.get(field), f"{where}.{field}", errors)
        if not isinstance(call.get("topics"), list) or any(not isinstance(t, str) or not t or len(t) > 80 for t in call.get("topics", [])):
            errors.append(f"{where}: topics must be a list of short strings")

        venue = call.get("venue")
        if (call.get("class") == "entry-call") != bool(venue):
            errors.append(f"{where}: class is 'entry-call' exactly when venue names an entry")
        if venue and venue not in slugs:
            errors.append(f"{where}: venue '{venue}' has no entry (references/journals/**/{venue}.md)")
        if "venue_rule" in call and call["venue_rule"] not in VENUE_RULES:
            errors.append(f"{where}: venue_rule '{call['venue_rule']}' is not one of {sorted(VENUE_RULES)}")
        if venue and "venue_rule" not in call:
            errors.append(f"{where}: a linked call says by which rule (venue_rule)")
        _verification(call.get("verification"), f"{where}.verification", errors, linked=bool(venue))

        deadline = _date(call.get("deadline"), f"{where}.deadline", errors, optional=True)
        if as_of and call.get("status") in model.STATUSES and call["status"] != model.status_of({"deadline": call.get("deadline") if deadline else None}, as_of):
            errors.append(f"{where}: status '{call['status']}' does not follow from deadline {call.get('deadline')} on {as_of}")
        if deadline and call.get("status") == "open" and deadline < today:
            passed += 1
        for k, item in enumerate(call.get("previous_deadlines", [])):
            if _fields(item, PREVIOUS, f"{where}.previous_deadlines[{k}]", errors):
                _date(item.get("deadline"), f"{where}.previous_deadlines[{k}].deadline", errors)
                _date(item.get("replaced"), f"{where}.previous_deadlines[{k}].replaced", errors)
        _url(call.get("official_url"), f"{where}.official_url", errors, optional=True)
        if call.get("area") not in (None, *conferences.AREAS):
            errors.append(f"{where}: area '{call['area']}' is not one of {list(conferences.AREAS)}")
        if call.get("submit") not in (None, *conferences.SUBMITS):
            errors.append(f"{where}: submit '{call['submit']}' is not one of {list(conferences.SUBMITS)}")
        if "outcome" in call:
            errors.extend(f"{where}: outcome {text}" for text in outcome.problems(call["outcome"]))
            if call.get("kind") not in EVENT_KINDS:
                errors.append(f"{where}: outcome is for a conference or a workshop, not for '{call.get('kind')}'")
        for k, item in enumerate(call.get("dates", [])):
            at = f"{where}.dates[{k}]"
            if not _fields(item, CALL_DATE, at, errors):
                continue
            _date(item.get("date"), f"{at}.date", errors)
            if item.get("for") not in (None, *conferences.STEPS) or item.get("track") not in conferences.TRACKS:
                errors.append(f"{at}: 'for' is one of {list(conferences.STEPS)} or null, 'track' one of {list(conferences.TRACKS)}")
            if "part" in item and item["part"] not in conferences.PARTS:
                errors.append(f"{at}: 'part' is one of {list(conferences.PARTS)} or absent")
            _name(item.get("timezone"), f"{at}.timezone", errors, 40)
            _url(item.get("page"), f"{at}.page", errors, optional=True)
        if "dates" in call and deadline and call["deadline"] not in {d.get("date") for d in call["dates"] if isinstance(d, dict)}:
            errors.append(f"{where}: the deadline is one of the dates of the edition")

        if "event" in call and _fields(call["event"], EVENT, f"{where}.event", errors):
            event = call["event"]
            for field in ("start", "end"):
                if field in event:
                    _date(event[field], f"{where}.event.{field}", errors)
            for field in ("city", "country"):
                _name(event.get(field), f"{where}.event.{field}", errors, 80)
            if "mode" in event and event["mode"] not in model.MODES:
                errors.append(f"{where}.event.mode '{event['mode']}' is not one of {list(model.MODES)}")
            last_day = event.get("end") or event.get("start")
            if deadline and isinstance(last_day, str) and last_day < call["deadline"]:
                if DEADLINE_AFTER_EVENT.get(call.get("id"), ())[:2] == (last_day, call["deadline"]):
                    excepted.add(call["id"])
                else:
                    errors.append(f"{where}: deadline {call['deadline']} is after the event, which ends {last_day}: "
                                  "read the call's own page, and correct the date in overrides.json")

        if isinstance(call.get("sources"), list) and not publish.written(call):
            errors.append(f"{where}: nothing it rests on is enough, or its site is not used (see cfp/publish.py): not part of the dataset")

        sources = call.get("sources")
        if not isinstance(sources, list) or not sources:
            errors.append(f"{where}: a call has at least one source")
            continue
        if deadline and call["deadline"] not in {s.get("read_as", s.get("deadline")) for s in sources if isinstance(s, dict)}:
            errors.append(f"{where}: deadline {call['deadline']} is in none of the sources")
        for k, source in enumerate(sources):
            at = f"{where}.sources[{k}]"
            if not _fields(source, SOURCE, at, errors):
                continue
            if source.get("site") not in SOURCES:
                errors.append(f"{at}: site '{source.get('site')}' has no parser in cfp/sources/")
            if source.get("role") not in model.ROLES:
                errors.append(f"{at}: role '{source.get('role')}' is not one of {list(model.ROLES)}")
            if source.get("listing") not in model.LISTINGS:
                errors.append(f"{at}: listing '{source.get('listing')}' is not one of {list(model.LISTINGS)}")
            _url(source.get("url"), f"{at}.url", errors, https=True)
            _date(source.get("deadline"), f"{at}.deadline", errors, optional=True)
            if "read_as" in source:  # the date used, where it is not the one the site's field shows
                _date(source["read_as"], f"{at}.read_as", errors, optional=True)
                if source["read_as"] == source.get("deadline"):
                    errors.append(f"{at}: read_as is another date than deadline, or null while the call is on hold")
            first, read = (_date(source.get(f), f"{at}.{f}", errors) for f in ("first_seen", "read"))
            if first and read and first > read:
                errors.append(f"{at}: first_seen is after read")
            if read and read > today:
                errors.append(f"{at}: read {read} is in the future")
            _name(source.get("venue_name"), f"{at}.venue_name", errors)
            if isinstance(source.get("url"), str):
                if source["url"] in urls and urls[source["url"]] != call.get("id"):
                    errors.append(f"{at}: {source['url']} is also a source of {urls[source['url']]}: one call, one record")
                urls[source["url"]] = call.get("id")
    corrected = sorted(ids & set(DEADLINE_AFTER_EVENT) - excepted)
    if corrected:
        warnings.append(f"{', '.join(corrected)}: no longer needs its exception; delete it from DEADLINE_AFTER_EVENT")
    if passed:
        warnings.append(f"{passed} calls are marked open and their deadline has passed since {as_of}: run collect_calls.py --no-read")
    return errors, warnings


def validate_candidates(data, slugs: set[str], call_ids: set[str]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    _walk(data, "$", errors)
    if not _fields(data, {"generated": True, "note": True, "journals": True, "conference_series": True}, "$", errors):
        return errors, warnings
    for section, spec in (("journals", {"name": True, "found_by": True, "calls": True, "verification": False}),
                          ("conference_series", {"name": True, "calls": True})):
        for n, item in enumerate(data.get(section) or []):
            where = f"$.{section}[{n}]"
            if not _fields(item, spec, where, errors):
                continue
            _name(item.get("name"), f"{where}.name", errors)
            if "found_by" in spec and not set(item.get("found_by") or ["?"]) <= VENUE_RULES:
                errors.append(f"{where}.found_by must name rules from {sorted(VENUE_RULES)}")
            for k, ref in enumerate(item.get("calls") or []):
                if _fields(ref, CANDIDATE_CALL, f"{where}.calls[{k}]", errors) and ref.get("call") not in call_ids:
                    errors.append(f"{where}.calls[{k}]: '{ref.get('call')}' is not a call in calls.json")
            if not item.get("calls"):
                errors.append(f"{where}: a candidate names the calls it was read from")
            if "verification" in item:
                _verification(item["verification"], f"{where}.verification", errors, linked=None)
                if isinstance(item["verification"], dict) and item["verification"].get("status") == "entry":
                    errors.append(f"{where}: a candidate has no entry, so its status is not 'entry'")
    return errors, warnings


def validate_sites(data) -> list[str]:
    errors: list[str] = []
    _walk(data, "$", errors)
    if not _fields(data, {"generated": True, "sources": True}, "$", errors):
        return errors
    for n, site in enumerate(data.get("sources") or []):
        where = f"$.sources[{n}]"
        if not _fields(site, SITE, where, errors):
            continue
        if site.get("site") not in SOURCES:
            errors.append(f"{where}: site '{site.get('site')}' has no parser in cfp/sources/")
        if site.get("status") not in SITE_STATUS:
            errors.append(f"{where}: status '{site.get('status')}' is not one of {sorted(SITE_STATUS)}")
        if site.get("status") != "read" and not site.get("reason"):
            errors.append(f"{where}: a site that was not read says why (reason)")
        _date(site.get("read"), f"{where}.read", errors)
        if "licence" in site and _fields(site["licence"], LICENCE, f"{where}.licence", errors):
            _url(site["licence"].get("url"), f"{where}.licence.url", errors)
        if site.get("site") not in SOURCES or site.get("home") != getattr(SOURCES[site["site"]], "HOME", None):
            _url(site.get("home"), f"{where}.home", errors, https=True)
    return errors


def validate_outcomes(data, calls: list[dict]) -> tuple[list[str], list[str]]:
    """outcomes.json, kept by hand, and whether calls.json has what it says."""
    errors: list[str] = []
    _walk(data, "$", errors)
    if not _fields(data, {"calls": True}, "$", errors):
        return errors, []
    records, seen, gone = {c.get("id"): c for c in calls if isinstance(c, dict)}, {}, []
    for n, item in enumerate(data["calls"]):
        where = f"$.calls[{n}]"
        if not _fields(item, {"id": True, "results": True, "pages": True, "read": True}, where, errors):
            continue
        if item.get("id") in seen:
            errors.append(f"{where}: '{item['id']}' is there twice")
        said = {k: v for k, v in item.items() if k != "id"}
        seen[item.get("id")] = said
        errors.extend(f"{where} ({item.get('id')}): {text}" for text in outcome.problems(said))
        if item.get("id") not in records:
            gone.append(str(item.get("id")))
    for key, record in records.items():
        if record.get("outcome") != seen.get(key):
            errors.append(f"{key}: calls.json and outcomes.json differ; run collect_calls.py --no-read")
    return errors, [f"not in calls.json any more, delete them: {', '.join(gone)}"] if gone else []


def validate_overrides(data, slugs: set[str]) -> list[str]:
    errors: list[str] = []
    _walk(data, "$", errors)
    if not _fields(data, {"calls": False, "same_call": False, "venues": False, "institution_hosts": False}, "$", errors):
        return errors
    for n, item in enumerate(data.get("venues") or []):
        where = f"$.venues[{n}]"
        if not _fields(item, VENUE_ISSN, where, errors):
            continue
        _name(item.get("name"), f"{where}.name", errors)
        if not verify.issn_key(item.get("issn") if isinstance(item.get("issn"), str) else None):
            errors.append(f"{where}: issn must be an ISSN (1234-5678)")
        if not isinstance(item.get("why"), str) or not item["why"].strip() or len(item["why"]) > 300:
            errors.append(f"{where}: why must say, in at most 300 characters, where the ISSN was read")
    hosts: set[str] = set()
    for n, item in enumerate(data.get("institution_hosts") or []):
        where = f"$.institution_hosts[{n}]"
        if not _fields(item, INSTITUTION_HOST, where, errors):
            continue
        if not isinstance(item.get("ror"), str) or not _ROR_ID.fullmatch(item.get("ror")):
            errors.append(f"{where}: ror must be the ROR id of the institution, without the address before it")
        if not isinstance(item.get("host"), str) or not _HOST.fullmatch(item.get("host")):
            errors.append(f"{where}: host must be a host in lower case, without 'www.' and without a path")
        elif item.get("host") in hosts:
            errors.append(f"{where}: host '{item.get('host')}' is given twice")
        else:
            hosts.add(item.get("host"))
        _url(item.get("page"), f"{where}.page", errors)
        _date(item.get("read"), f"{where}.read", errors)
        if not isinstance(item.get("why"), str) or not item.get("why").strip() or len(item.get("why")) > 300:
            errors.append(f"{where}: why must say, in at most 300 characters, how the page shows that the host is the institution's")
    for n, item in enumerate(data.get("calls") or []):
        where = f"$.calls[{n}]"
        if not _fields(item, OVERRIDE, where, errors):
            continue
        _url(item.get("url"), f"{where}.url", errors, https=True)
        if not isinstance(item.get("why"), str) or not item["why"].strip() or len(item["why"]) > 300:
            errors.append(f"{where}: why must say, in at most 300 characters, what the correction rests on")
        if item.get("venue") and item["venue"] not in slugs:
            errors.append(f"{where}: venue '{item['venue']}' has no entry")
        if "kind" in item and item["kind"] not in model.KINDS:
            errors.append(f"{where}: kind '{item['kind']}' is not one of {list(model.KINDS)}")
        _name(item.get("venue_name"), f"{where}.venue_name", errors)
        if "deadline" in item or "deadline_was" in item:  # both: the one read, and the one it replaces
            _date(item.get("deadline"), f"{where}.deadline", errors)
            _date(item.get("deadline_was"), f"{where}.deadline_was", errors)
        for field in ("gives", "submit", "paper", "extended"):  # they say more about a date that was read
            if field in item and "deadline" not in item:
                errors.append(f"{where}: {field} goes with a deadline")
        if "gives" in item:
            _date(item["gives"], f"{where}.gives", errors)
        if "paper" in item:
            _date(item["paper"], f"{where}.paper", errors)
        if "submit" in item and item["submit"] not in conferences.SUBMITS:
            errors.append(f"{where}: submit '{item['submit']}' is not one of {list(conferences.SUBMITS)}")
        if "extended" in item and item["extended"] is not True:
            errors.append(f"{where}: extended is true or absent")
        if "remove" in item and item["remove"] is not True:
            errors.append(f"{where}: remove is true or absent")
        if "host_page" in item or "read" in item:
            _url(item.get("host_page"), f"{where}.host_page", errors)
            _date(item.get("read"), f"{where}.read", errors)
    for n, group in enumerate(data.get("same_call") or []):
        where = f"$.same_call[{n}]"
        if _fields(group, {"urls": True, "why": True}, where, errors):
            if not isinstance(group.get("urls"), list) or len(group["urls"]) < 2:
                errors.append(f"{where}: urls must list two addresses or more")
            for url in group.get("urls") or []:
                _url(url, f"{where}.urls", errors, https=True)
    return errors


def validate(data_dir: Path = DATA, journals: Path = JOURNALS, today: dt.date | None = None) -> tuple[int, list[str]]:
    """(number of failures, lines to print)."""
    today = today or dt.date.today()
    slugs = entry_slugs(journals)
    lines: list[str] = []
    failures = 0
    loaded: dict[str, object] = {}
    for name, required in (("calls.json", True), ("venue-candidates.json", True), ("sources.json", True), ("overrides.json", False),
                           ("outcomes.json", False)):
        path = data_dir / name
        if not path.is_file():
            if required:
                lines.append(f"FAIL {name}: missing; run collect_calls.py")
                failures += 1
            continue
        try:
            loaded[name] = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            lines.append(f"FAIL {name}: not valid JSON: {exc}")
            failures += 1
    results: dict[str, tuple[list[str], list[str]]] = {}
    if "calls.json" in loaded:
        results["calls.json"] = validate_calls(loaded["calls.json"], slugs, today)
    if "venue-candidates.json" in loaded:
        calls = loaded.get("calls.json")
        call_list = calls.get("calls", []) if isinstance(calls, dict) and isinstance(calls.get("calls"), list) else []
        call_ids = {c.get("id") for c in call_list if isinstance(c, dict)}
        results["venue-candidates.json"] = validate_candidates(loaded["venue-candidates.json"], slugs, call_ids)
    if "sources.json" in loaded:
        results["sources.json"] = (validate_sites(loaded["sources.json"]), [])
    if "overrides.json" in loaded:
        results["overrides.json"] = (validate_overrides(loaded["overrides.json"], slugs), [])
    if isinstance(listed := loaded.get("calls.json"), dict) and isinstance(listed.get("calls"), list):
        said, old = validate_outcomes(loaded.get("outcomes.json", {"calls": []}), listed["calls"])
        if "outcomes.json" in loaded or said:
            results["outcomes.json"] = (said, old)
    for name, (errors, warnings) in results.items():
        for e in errors:
            lines.append(f"FAIL {name}: {e}")
        for w in warnings:
            lines.append(f"WARN {name}: {w}")
        if not errors:
            lines.append(f"OK   {name}")
        failures += len(errors)
    if "venue-candidates.json" in loaded and not results["venue-candidates.json"][0]:
        have = {model.name_key(e.title) for e in match.load_entries(journals)}
        now = [c["name"] for c in loaded["venue-candidates.json"]["journals"] if model.name_key(c["name"]) in have]
        if now:
            lines.append(f"WARN venue-candidates.json: {len(now)} candidates have an entry by now "
                         f"({', '.join(now[:5])}): run collect_calls.py --no-read")
    calls = loaded.get("calls.json")
    if not failures and isinstance(calls, dict):
        records = calls["calls"]
        linked = sum(1 for c in records if c["class"] == "entry-call")
        lines.append(f"{len(records)} calls ({linked} linked to an entry, {len(records) - linked} standalone), "
                     f"{sum(1 for c in records if c['status'] == 'open')} open on {calls['as_of']}")
        lines.append("verification: " + ", ".join(f"{k} {v}" for k, v in verify.counts(records).items()))
    return failures, lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", type=Path, default=DATA, help="the calls-for-papers directory")
    ap.add_argument("--journals", type=Path, default=JOURNALS, help="the entries")
    args = ap.parse_args()
    failures, lines = validate(args.dir, args.journals)
    for line in lines:
        print(line)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
