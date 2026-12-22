#!/usr/bin/env python3
"""
conference_topics.py — Topic counts for conference entries, read from the
papers of each edition's main proceedings.

A conference has no ISSN, so the journal route (OpenAlex source by ISSN) finds
nothing. Here every edition is defined once, in EDITIONS, by an OpenAlex works
filter that names its main proceedings and nothing else: the DOI prefix of the
volume (ACM, IEEE, Springer, ACL Anthology), the volume and issue for series
published in a journal (PACM HCI, IMWUT, TVCG), or the conference's own OpenAlex
source and year (NeurIPS, ICML, ICLR, CVPR). Workshops, extended abstracts,
adjunct volumes, demonstrations and Findings have their own prefixes or sources
and are not named, so they stay out.

OpenAlex counts the papers per primary topic (each paper has one), one request
per filter. The table gives "N of M" with M the papers that have a topic, which
is what fit_score.py scores best.

    python conference_topics.py acm-chi emnlp      # these entries
    python conference_topics.py --all --cache dir  # all, answers kept in dir
    python conference_topics.py acm-chi --json     # per-edition counts too

Without a key OpenAlex gives an IP address about 1,000 such requests a day; all
conferences together need about 450. When that is used up, or for many runs, the
quarterly snapshot answers the same filters without the API (needs duckdb;
reads about 6 GB from OpenAlex's public bucket once, in about an hour):

    python conference_topics.py --build-extract papers.parquet
    python conference_topics.py --all --extract papers.parquet

Check the counts: the snapshot of 2026-10-14 files the papers of ICML, ICLR and
NeurIPS 2021 under arXiv, so those three need the API. In December 2026 they were
matched to the official proceedings lists by title instead. The entries in BY_TITLE
have no filter that names their papers and were always counted that way.

Add an edition by adding its filter; check the count it prints against the
number of accepted papers before writing it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

API = "https://api.openalex.org/works"
UNKNOWN = "unknown"  # OpenAlex's key for papers without a primary topic

PACMHCI = "primary_location.source.id:S4210183893"
IMWUT = "primary_location.source.id:S4210219751"
TVCG = "primary_location.source.id:S84775595"
TOG = "primary_location.source.id:S185367456"
AAAI = "primary_location.source.id:S4210191458"


def _acm(**prefixes: str) -> dict[str, list[str]]:
    return {year.strip("y"): [f"doi_starts_with:10.1145/{p}" for p in ids.split()]
            for year, ids in prefixes.items()}


def _issues(source: str, editions: dict[str, str]) -> dict[str, list[str]]:
    """{"2021": "5/CSCW1 5/CSCW2"} -> one filter per volume/issue."""
    return {year: [f"{source},biblio.volume:{vi.split('/')[0]},biblio.issue:{vi.split('/')[1]}"
                   for vi in vis.split("; ")]
            for year, vis in editions.items()}


def _source_years(source_id: str) -> dict[str, list[str]]:
    return {str(y): [f"primary_location.source.id:{source_id},publication_year:{y}"]
            for y in range(2021, 2026)}


def _acl(**volumes: str) -> dict[str, list[str]]:
    return {year.strip("y"): [f"doi_starts_with:10.18653/v1/{year.strip('y')}.{v}." for v in vols.split()]
            for year, vols in volumes.items()}


def _springer(**volumes: str) -> dict[str, list[str]]:
    """{y2024: "031-72624-8 ..."} -> one filter per volume, by the end of its ISBN."""
    return {year.strip("y"): [f"doi_starts_with:10.1007/978-3-{v}" for v in vols.split()]
            for year, vols in volumes.items()}


def _faia(first: int, last: int) -> list[str]:
    """ECAI papers have running numbers inside a book series, with no prefix of
    their own; OpenAlex takes up to 100 values in one filter."""
    numbers = [f"10.3233/faia{n}" for n in range(first, last + 1)]
    return ["doi:" + "|".join(numbers[i:i + 100]) for i in range(0, len(numbers), 100)]


# ECCV: the main volumes, not the workshop volumes. ISBN 978-3-031-
_ECCV = {
    "2022": "19769-7 19772-7 19775-8 19778-9 19781-9 19784-0 19787-1 19790-1 19797-0 "
            "19800-7 19803-8 19806-9 19809-0 19812-0 19815-1 19818-2 19821-2 19824-3 "
            "19827-4 19830-4 19833-5 19836-6 19839-7 19842-7 20044-1 20047-2 20050-2 "
            "20053-3 20056-4 20059-5 20062-5 20065-6 20068-7 20071-7 20074-8 20077-9 "
            "20080-9 20083-0 20086-1",
    "2024": "72624-8 72627-9 72630-9 72633-0 72640-8 72643-9 72646-0 72649-1 72652-1 "
            "72655-2 72658-3 72661-3 72664-4 72667-5 72670-5 72673-6 72684-2 72691-0 "
            "72698-9 72751-1 72754-2 72761-0 72764-1 72775-7 72784-9 72848-8 72855-6 "
            "72890-7 72897-6 72904-1 72907-2 72913-3 72920-1 72933-1 72940-9 72943-0 "
            "72946-1 72949-2 72952-2 72967-6 72970-6 72973-7 72980-5 72983-6 72986-7 "
            "72989-8 72992-8 72995-9 72998-0 73001-6 73004-7 73007-8 73010-8 73013-9 "
            "73016-0 73021-4 73024-5 73027-6 73030-6 73033-7 73036-8 73039-9 73113-6 "
            "73116-7 73195-2 73202-7 73209-6 73220-1 73223-2 73226-3 73229-4 73232-4 "
            "73235-5 73242-3 73247-8 73254-6 73337-6 73347-5 73383-3 73390-1 73397-0 "
            "73404-5 73411-3 73414-4 73464-9 73636-0 73650-6 73661-2 73668-1",
}

# ECSCW's journal papers appear in the journal CSCW, which marks them only by its
# collection "ECSCW contributions" (https://link.springer.com/collections/ejfghegaae,
# read 2026-12-22); filed by the year in the DOI. Prefix: 10.1007/s10606-
ECSCW_JOURNAL = {
    "2021": "021-09392-6 021-09393-5 021-09395-3 021-09399-z 021-09402-7 021-09413-4 "
            "021-09415-2 021-09421-4 021-09422-3",
    "2022": "022-09424-9 022-09429-4 022-09434-7 022-09439-2 022-09440-9 022-09442-7 "
            "022-09454-3 022-09455-2 022-09456-1 022-09462-3",
    "2023": "023-09467-6 023-09468-5 023-09469-4 023-09470-x 023-09471-w 023-09473-8 "
            "023-09474-7 023-09478-3 023-09481-8 023-09485-4 023-09487-2",
    "2024": "024-09489-8 024-09496-9 024-09497-8 024-09499-6 024-09501-1 024-09502-0 "
            "024-09503-z 024-09504-y 024-09505-x 024-09508-8 024-09509-7",
    "2025": "025-09510-8 025-09511-7 025-09512-6 025-09514-4 025-09515-3 025-09517-1 "
            "025-09518-0 025-09520-6 025-09521-5 025-09522-4 025-09527-z 025-09532-2 "
            "025-09535-z",
}
_EUSSET = {"2021": "10.18420/ecscw2021_ep 10.18420/ecscw2021_n", "2025": "10.48340/ecscw2025_ep 10.48340/ecscw2025_cp",
           **{y: f"10.48340/ecscw{y}_ep 10.48340/ecscw{y}_n" for y in ("2022", "2023", "2024")}}

# entry (file name without .md) -> edition -> OpenAlex works filters
EDITIONS: dict[str, dict[str, list[str]]] = {
    "kdd": _acm(y2021="3447548", y2022="3534678", y2023="3580305", y2024="3637528",
                y2025="3690624 3711896"),
    "www": _acm(y2021="3442381", y2022="3485447", y2023="3543507", y2024="3589334", y2025="3696410"),
    "acii": {
        "2021": ["doi_starts_with:10.1109/acii52823"], "2022": ["doi_starts_with:10.1109/acii55700"],
        "2023": ["doi_starts_with:10.1109/acii59096"], "2024": ["doi_starts_with:10.1109/acii63134"],
        "2025": ["primary_location.source.id:S4393918207,publication_year:2025"],
    },
    "acm-assets": _acm(y2021="3441852", y2022="3517428", y2023="3597638", y2024="3663548", y2025="3663547"),
    "acm-chi-play": _issues(PACMHCI, {"2021": "5/CHI PLAY", "2022": "6/CHI PLAY", "2023": "7/CHI PLAY",
                                      "2024": "8/CHI PLAY", "2025": "9/6"}),
    "acm-chi": _acm(y2021="3411764", y2022="3491102", y2023="3544548", y2024="3613904", y2025="3706598"),
    "acm-cscw": _issues(PACMHCI, {"2021": "5/CSCW1; 5/CSCW2", "2022": "6/CSCW1; 6/CSCW2",
                                  "2023": "7/CSCW1; 7/CSCW2", "2024": "8/CSCW1; 8/CSCW2",
                                  "2025": "9/2; 9/7"}),
    "acm-dis": _acm(y2021="3461778", y2022="3532106", y2023="3563657", y2024="3643834", y2025="3715336"),
    "acm-facct": _acm(y2021="3442188", y2022="3531146", y2023="3593013", y2024="3630106", y2025="3715275"),
    "acm-idc": _acm(y2021="3459990", y2022="3501712", y2023="3585088", y2024="3628516", y2025="3713043"),
    "acm-iui": _acm(y2021="3397481", y2022="3490099", y2023="3581641", y2024="3640543", y2025="3708359"),
    "acm-mobilehci": {**_acm(y2021="3447526"),
                      **_issues(PACMHCI, {"2022": "6/MHCI", "2023": "7/MHCI", "2024": "8/MHCI", "2025": "9/5"})},
    "acm-recsys": _acm(y2021="3460231", y2022="3523227", y2023="3604915", y2024="3640457", y2025="3705328"),
    "acm-tei": _acm(y2021="3430524", y2022="3490149", y2023="3569009", y2024="3623509", y2025="3689050"),
    "acm-ubicomp": {str(2016 + v): [f"{IMWUT},biblio.volume:{v}"] for v in range(5, 10)},
    "acm-uist": _acm(y2021="3472749", y2022="3526113", y2023="3586183", y2024="3654777", y2025="3746059"),
    "acm-umap": _acm(y2021="3450613", y2022="3503252", y2023="3565472", y2024="3627043", y2025="3699682"),
    "ieee-hri": {**_acm(y2021="3434073", y2023="3568162", y2024="3610977"),
                 "2022": ["doi_starts_with:10.1109/hri53351"], "2025": ["doi_starts_with:10.1109/hri61500"]},
    # Exploratory papers, notes and (2025) conference papers from the society's
    # library, and the journal papers; not workshops, posters or the doctoral colloquium.
    "ecscw": {year: [f"doi_starts_with:{p}" for p in _EUSSET[year].split()]
              + ["doi:" + "|".join(f"10.1007/s10606-{i}" for i in ids.split())]
              for year, ids in ECSCW_JOURNAL.items()},
    # Full papers are the January issue of the following year; short papers have their own volume.
    "ieee-vis": _issues(TVCG, {"2021": "28/1", "2022": "29/1", "2023": "30/1", "2024": "31/1", "2025": "32/1"}),
    "ieee-vr": _issues(TVCG, {"2021": "27/5", "2022": "28/5", "2023": "29/5", "2024": "30/5", "2025": "31/5"}),
    "ifip-interact": {
        "2021": [f"doi_starts_with:10.1007/978-3-030-{v}" for v in ("85623-6", "85616-8", "85613-7", "85610-6", "85607-6")],
        "2023": [f"doi_starts_with:10.1007/978-3-031-{v}" for v in ("42280-5", "42283-6", "42286-7", "42293-5")],
        "2025": [f"doi_starts_with:10.1007/978-3-032-{v}" for v in ("04999-5", "05002-1", "05005-2", "05008-3")],
    },
    "nordichi": _acm(y2022="3546155", y2024="3679318"),
    # The last issue of each volume (IAAI, EAAI, student abstracts, demonstrations) is left out.
    "aaai": {str(2021 + i): [f"{AAAI},biblio.volume:{v},biblio.issue:!{last}"]
             for i, (v, last) in enumerate([(35, 18), (36, 11), (37, 13), (38, 21), (39, 28)])},
    "cvpr": _source_years("S4210176548"),
    "iclr": _source_years("S4306419637"),
    "icml": _source_years("S4306419644"),
    "neurips": _source_years("S4363606243"),
    "acl": _acl(y2021="acl-long acl-short", y2022="acl-long acl-short", y2023="acl-long acl-short",
                y2024="acl-long acl-short", y2025="acl-long acl-short"),
    "emnlp": _acl(y2021="emnlp-main", y2022="emnlp-main", y2023="emnlp-main", y2024="emnlp-main",
                  y2025="emnlp-main"),
    "naacl": _acl(y2021="naacl-main", y2022="naacl-main", y2024="naacl-long naacl-short",
                  y2025="naacl-long naacl-short"),
}
EDITIONS.update({
    "acm-sigir": _acm(y2021="3404835", y2022="3477495", y2023="3539618", y2024="3626772", y2025="3726302"),
    "acm-wsdm": _acm(y2021="3437963", y2022="3488560", y2023="3539597", y2024="3616855", y2025="3701551"),
    "acm-cikm": _acm(y2021="3459637", y2022="3511808", y2023="3583780", y2024="3627673", y2025="3746252"),
    "ecir": _springer(y2021="030-72113-8 030-72240-1", y2022="030-99736-6 030-99739-7",
                      y2023="031-28244-7 031-28238-6 031-28241-6",
                      y2024="031-56027-9 031-56060-6 031-56063-7 031-56066-8 031-56069-9 031-56072-9",
                      y2025="031-88708-6 031-88711-6 031-88714-7 031-88717-8 031-88720-8"),
    "icwsm": {str(2006 + v): [f"doi_starts_with:10.1609/icwsm.v{v}"] for v in range(15, 20)},
    "ijcai": {str(y): [f"doi_starts_with:10.24963/ijcai.{y}/"] for y in range(2021, 2026)},
    "ecai": {"2023": _faia(230247, 230647), "2024": _faia(240459, 241076), "2025": _faia(250778, 251489)},
    "ieee-iccv": {"2021": ["doi_starts_with:10.1109/iccv48922"], "2023": ["doi_starts_with:10.1109/iccv51070"],
                  "2025": ["doi_starts_with:10.1109/iccv51701"]},
    "eccv": {year: [f"doi_starts_with:10.1007/978-3-031-{v}" for v in vols.split()] for year, vols in _ECCV.items()},
    "eacl": _acl(y2021="eacl-main", y2023="eacl-main", y2024="eacl-long eacl-short"),
    "interspeech": {str(y): [f"doi_starts_with:10.21437/interspeech.{y}-"] for y in range(2021, 2026)},
    "ieee-percom": {str(y): [f"doi_starts_with:10.1109/percom{n}"] for y, n in
                    zip(range(2021, 2026), (50583, 53586, 56429, 59722, 64205))},
    "acm-sigcse-ts": _acm(y2021="3408877", y2022="3478431", y2023="3545945", y2024="3626252", y2025="3641554"),
    "acm-icer": _acm(y2021="3446871", y2022="3501385", y2023="3568813", y2024="3632620", y2025="3702652"),
    "aied": _springer(y2021="030-78292-4 030-78270-2", y2022="031-11644-5", y2023="031-36272-9",
                      y2024="031-64302-6 031-64299-9",
                      y2025="031-98414-3 031-98417-4 031-98420-4 031-98459-4 031-98462-4 031-98465-5"),
    "lak": _acm(y2021="3448139", y2022="3506860", y2023="3576050", y2024="3636555", y2025="3706468"),
    "acm-mm": _acm(y2021="3474085", y2022="3503161", y2023="3581783", y2024="3664647", y2025="3746027"),
    # Journal papers are one issue of the year's volume, conference papers have their own volume.
    "ieee-ismar": _issues(TVCG, {str(1994 + v): f"{v}/11" for v in range(27, 32)}),
    "acm-siggraph": _issues(TOG, {str(1981 + v): f"{v}/4" for v in range(40, 45)}),
})
for _year, _doi in {"2021": "ismar52148", "2022": "ismar55827", "2023": "ismar59233", "2024": "ismar62088",
                    "2025": "ismar67309"}.items():
    EDITIONS["ieee-ismar"][_year].append(f"doi_starts_with:10.1109/{_doi}")
for _year, _doi in {"2022": "3528233", "2023": "3588432", "2024": "3641519", "2025": "3721238"}.items():
    EDITIONS["acm-siggraph"][_year].append(f"doi_starts_with:10.1145/{_doi}")
# Proceedings without DOIs, and with no OpenAlex source of their own: counted by
# matching the titles of the official list, never by a filter.
BY_TITLE = {
    "aamas": "https://www.ifaamas.org/Proceedings/aamas2025/forms/contents.htm",
    "aistats": "https://proceedings.mlr.press/",
    "colt": "https://proceedings.mlr.press/",
    "soups": "https://www.usenix.org/conferences/byname/884",
    "uai": "https://proceedings.mlr.press/",
}
for _year, _doi in {"2021": "vr50410", "2022": "vr51125", "2023": "vr55154", "2024": "vr58804",
                    "2025": "vr59515"}.items():
    EDITIONS["ieee-vr"][_year].append(f"doi_starts_with:10.1109/{_doi}")


def fetch_groups(work_filter: str, cache: Path | None = None) -> list[dict]:
    """The papers under `work_filter`, counted per primary topic."""
    query = urllib.parse.urlencode({
        "filter": f"{work_filter},is_paratext:false",
        "group_by": "primary_topic.id:include_unknown", "per-page": 200})
    kept = cache / (hashlib.sha1(query.encode()).hexdigest()[:16] + ".json") if cache else None
    if kept and kept.exists():
        return json.loads(kept.read_text(encoding="utf-8"))
    request = urllib.request.Request(f"{API}?{query}", headers={"User-Agent": "journal-atlas/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.load(response)
    time.sleep(1)
    groups = data["group_by"]
    counted, found = sum(g["count"] for g in groups), data["meta"]["count"]
    if len(groups) >= 200 and counted < found:
        # OpenAlex returns the 200 largest topics; the rest still have a topic.
        groups.append({"key": "rest", "key_display_name": "(topics below the 200 largest)",
                       "count": found - counted})
    if kept:
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(groups, ensure_ascii=False), encoding="utf-8")
    return groups


FIELDS = {"primary_location.source.id": "source", "publication_year": "year",
          "biblio.volume": "volume", "biblio.issue": "issue"}


def where(work_filter: str) -> tuple[str, list[str]]:
    """The same filter as a condition on the columns of a snapshot extract."""
    parts, values = [], []
    for item in work_filter.split(","):
        key, value = item.split(":", 1)
        if key == "doi_starts_with":
            parts.append("starts_with(doi, ?)")
            value = "https://doi.org/" + value
        elif key == "doi":
            parts.append("list_contains(string_split(?, '|'), replace(doi, 'https://doi.org/', ''))")
        elif value.startswith("!"):
            parts.append(f"{FIELDS[key]} is distinct from ?")
            value = value[1:]
        else:
            parts.append(f"{FIELDS[key]} = ?")
        values.append(value)
    return "(" + " and ".join(parts) + ")", values


def groups_from_extract(work_filter: str, extract: Path) -> list[dict]:
    import duckdb
    condition, values = where(work_filter)
    rows = duckdb.execute(f"""select topic_id, any_value(topic), count(*) from read_parquet('{extract.as_posix()}')
        where not coalesce(is_paratext, false) and {condition} group by topic_id""", values).fetchall()
    return [{"key": i or UNKNOWN, "key_display_name": name, "count": n} for i, name, n in rows]


def build_extract(out: Path, files_per_step: int = 40) -> None:
    """Copy the columns above, for the papers EDITIONS names, from the snapshot.
    Works in steps kept next to `out`, so an interrupted run continues."""
    import duckdb
    bucket = "https://openalex.s3.amazonaws.com/"
    with urllib.request.urlopen(bucket + "data/parquet/works/manifest.json", timeout=60) as response:
        files = [f["url"].replace("s3://openalex/", bucket) for f in json.load(response)["files"]]
    filters = [f for e in EDITIONS.values() for fs in e.values() for f in fs]
    sources = sorted(set(re.findall(r"source\.id:(S\d+)", " ".join(filters))))
    prefixes = "|".join(sorted(re.escape(doi) for f in filters if f.startswith("doi")
                               for doi in f.split(":", 1)[1].split("|")))
    con = duckdb.connect()
    con.execute("install httpfs; load httpfs; set http_retries=6")
    steps = out.with_suffix(".steps")
    steps.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(files), files_per_step):
        step = steps / f"{i:05d}.parquet"
        if step.exists():
            continue
        con.execute(f"""copy (select replace(id, 'https://openalex.org/', '') as id, doi, is_paratext,
              cast(publication_year as varchar) as year, biblio.volume as volume, biblio.issue as issue,
              replace(primary_location.source.id, 'https://openalex.org/', '') as source,
              primary_topic.id as topic_id, primary_topic.display_name as topic
            from read_parquet(?, hive_partitioning=false)
            where primary_location.source.id in (select 'https://openalex.org/' || unnest(?))
               or regexp_matches(doi, ?)) to '{step.as_posix()}.tmp' (format parquet)""",
                    [files[i:i + files_per_step], sources, f"^https://doi.org/({prefixes})"])
        Path(f"{step}.tmp").replace(step)
        print(f"{min(i + files_per_step, len(files))} of {len(files)} files", flush=True)
    con.execute(f"copy (select * from read_parquet('{steps.as_posix()}/*.parquet')) to '{out.as_posix()}' (format parquet)")


def tally(groups: list[dict]) -> tuple[int, int, Counter]:
    """(papers found, papers with a topic, papers per topic name)."""
    topics: Counter = Counter()
    found = 0
    for group in groups:
        found += group["count"]
        key = str(group["key"] or UNKNOWN).rsplit("/", 1)[-1].lower()
        if key != UNKNOWN:
            topics["" if key == "rest" else group["key_display_name"]] += group["count"]
    with_topic = sum(topics.values())
    topics.pop("", None)
    return found, with_topic, topics


def table(topics: Counter, with_topic: int, rows: int = 10) -> str:
    """The Top Topics table: the plain count for readers of the usual column,
    and "N of M" for the scorer."""
    lines = ["| Topic | Article Count | Share of papers |", "|-------|--------------|--------------|"]
    lines += [f"| {name} | {n} | {n} of {with_topic} ({100 * n / with_topic:.1f}%) |"
              for name, n in sorted(topics.items(), key=lambda t: (-t[1], t[0]))[:rows]]
    return "\n".join(lines)


def read_conference(slug: str, cache: Path | None = None, extract: Path | None = None) -> dict:
    editions, everything = {}, []
    for year, filters in sorted(EDITIONS[slug].items()):
        groups = [g for f in filters for g in (groups_from_extract(f, extract) if extract else fetch_groups(f, cache))]
        everything += groups
        editions[year] = tally(groups)[0]
    found, with_topic, topics = tally(everything)
    return {"slug": slug, "editions": editions, "found": found, "with_topic": with_topic, "topics": topics}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("slug", nargs="*", help="entry names, e.g. acm-chi")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--rows", type=int, default=10)
    parser.add_argument("--cache", type=Path, help="keep OpenAlex's answers here and reuse them")
    parser.add_argument("--extract", type=Path, help="count from this snapshot extract, not from the API")
    parser.add_argument("--build-extract", type=Path, metavar="FILE", help="make that extract, then stop")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.build_extract:
        build_extract(args.build_extract)
        return 0
    slugs = list(EDITIONS) if args.all else args.slug
    unknown = [s for s in slugs if s not in EDITIONS]
    if unknown or not slugs:
        parser.error(f"no editions for {', '.join(unknown)}" if unknown else "name an entry, or --all")
    results = []
    for slug in slugs:
        r = read_conference(slug, args.cache, args.extract)
        results.append(r)
        if not args.json:
            print(f"\n## {slug}: {r['found']} papers, {r['with_topic']} with a topic; "
                  + ", ".join(f"{y}: {n}" for y, n in r["editions"].items()))
            print(table(r["topics"], r["with_topic"], args.rows))
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
