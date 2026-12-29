# -*- coding: utf-8 -*-
"""Does the venue that published a paper rank high for that paper's topics?

    python replay_rank.py draw    # network: OpenAlex; writes the sample file
    python replay_rank.py run     # offline: ranks every paper of the sample

The sample holds papers published in 2026. Most topic tables count 2021-2025, so
few of the papers are in the counts they are tested against. `dev` and `held` have
different venues in the by-venue part, and different papers in the by-output part.
Choose a rule on `dev`; look at `held` once, to confirm it.

This measures agreement with where papers appeared. It is not the accuracy of a
recommendation: the papers' topics and the venues' tables come from the same
classifier, and where a paper appeared is not where it should have been sent.
Results so far: docs/status/SCORING_2026-12-30.md.
"""
import argparse
import csv
import functools
import json
import math
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import fit_score  # noqa: E402

SAMPLE = HERE / "replay_sample_2026-12-30.csv"
SEED = 20261230
VENUES, PAPERS_PER_VENUE, BY_OUTPUT = 120, 5, 500
METHODS = (None, "quantitative", "qualitative")
YEAR = "2026"


def entries() -> list[dict]:
    """The entries that a paper in English could be sent to, with their OpenAlex key."""
    out = []
    for path in fit_score.entry_files(fit_score.JOURNALS_ROOT):
        text = path.read_text(encoding="utf-8")
        journal = fit_score.parse_journal_file(path)
        if fit_score.check_hard_constraints(fit_score.Paper(), journal):
            continue
        source = re.search(r"openalex\.org/(?:sources/)?([Ss]\d+)", text)
        issn = re.search(r"\*\*ISSN[^|]*\|\s*(\d{4}-\d{3}[\dXx])", text)
        works = re.search(r"\*\*Total Works\*\*[^|]*\|\s*([\d,]+)", text)
        key = source.group(1).upper() if source else issn.group(1).upper() if issn else None
        out.append({"entry": path.relative_to(fit_score.JOURNALS_ROOT).as_posix()[:-3], "key": key,
                    "works": int(works.group(1).replace(",", "")) if works else 0, "journal": journal})
    return out


# ---------- draw ----------


def ask(filters: str, **params) -> dict:
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"filter": filters, **params}, safe=":,|")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=40) as answer:
                return json.load(answer)
        except Exception as exc:
            if attempt == 3:
                raise
            print(f"  again in {5 * (attempt + 1)}s: {exc}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    return {}


def papers_of(keys: list[str], n: int, seed: int) -> list[tuple[str, str, str, list[str]]]:
    kind = "id" if keys[0].startswith("S") else "issn"
    got = ask(f"primary_location.source.{kind}:{'|'.join(keys)},publication_year:{YEAR},type:article",
              sample=n, seed=seed, select="id,topics,primary_location", **{"per-page": n})
    rows = []
    for work in got["results"]:
        source = (work.get("primary_location") or {}).get("source") or {}
        topics = [t["display_name"] for t in work.get("topics") or []]
        if topics:
            rows.append((work["id"].rsplit("/", 1)[-1], (source.get("id") or "").rsplit("/", 1)[-1],
                         "|".join(source.get("issn") or []), topics))
    return rows


def draw() -> None:
    pool = [e for e in entries() if e["key"]]
    rng = random.Random(SEED)
    order = rng.sample(pool, len(pool))
    rows, used = [], set()
    for name, venues in (("dev", order[:VENUES]), ("held", order[VENUES:2 * VENUES])):
        with ThreadPoolExecutor(4) as workers:
            for venue, found in zip(venues, workers.map(lambda v: papers_of([v["key"]], PAPERS_PER_VENUE, SEED), venues)):
                rows += [(name, "venue", work, venue["entry"], ";".join(topics)) for work, _, _, topics in found]
                used |= {work for work, _, _, _ in found}
    by_id = {e["key"]: e["entry"] for e in pool if e["key"].startswith("S")}
    ids = sorted(by_id)
    batches = [ids[i:i + 90] for i in range(0, len(ids), 90)]
    sizes = [ask(f"primary_location.source.id:{'|'.join(b)},publication_year:{YEAR},type:article",
                 **{"per-page": 1})["meta"]["count"] for b in batches]
    for name, seed in (("dev", SEED + 1), ("held", SEED + 2)):
        for batch, size in zip(batches, sizes):
            n = min(100, max(1, round(BY_OUTPUT * size / sum(sizes))))
            for work, source, _, topics in papers_of(batch, n, seed):
                if work not in used and source in by_id:
                    used.add(work)
                    rows.append((name, "output", work, by_id[source], ";".join(topics)))
    with SAMPLE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("part", "drawn", "work", "entry", "topics"))
        writer.writerows(rows)
    print(f"{len(rows)} papers written to {SAMPLE.name}")


# ---------- run ----------

_VENUES: list[dict] = []
_WORDS: dict = {}
_DENSITY = fit_score.score_topic_density


def _load() -> None:
    global _VENUES, _WORDS
    split = functools.lru_cache(maxsize=None)(lambda text, plain=fit_score._words: tuple(plain(text)))
    fit_score._words = lambda text: list(split(text or ""))  # the same few names, a million times
    _VENUES = entries()
    _WORDS = fit_score.load_topic_words()


def order_of(paper: fit_score.Paper) -> list[str]:
    """The entries in the order in which the scorer lists them."""
    scored = []
    for venue in _VENUES:
        js = fit_score.JournalScore(path=Path(venue["entry"]), name=venue["entry"])
        js.set_publication_status(venue["journal"])
        js.set_language(paper, venue["journal"])
        js.set_length(paper, venue["journal"])
        js.score, js.dimension_scores = fit_score.compute_score(paper, venue["journal"], fit_score.DEFAULT_WEIGHTS)
        scored.append(js)
    return [js.name for js in sorted(scored, key=lambda js: fit_score.ranking_key(paper, js))]


def ranks(row: dict) -> dict:
    """The rank of the paper's own venue under the scorer and two plain orders."""
    out = {}
    paper = fit_score.Paper(topics=row["topics"].split(";"))
    fit_score.expand_topics(paper, [v["journal"] for v in _VENUES], _WORDS)
    # The topic part does not depend on the method: work it out once per paper. The
    # ranking also asks for each topic alone, so the topics are part of the key.
    known: dict = {}

    def density(asked: fit_score.Paper, journal: dict) -> float | None:
        key = (tuple(asked.topics), id(journal))
        if key not in known:
            known[key] = _DENSITY(asked, journal)
        return known[key]

    fit_score.score_topic_density = density
    for method in METHODS:
        paper.methodology = method
        out[f"scorer, {method or 'no method'}"] = order_of(paper).index(row["entry"]) + 1
        if method is None:
            topic = {v["entry"]: density(paper, v["journal"]) or 0.0 for v in _VENUES}
            out["matched"] = topic[row["entry"]] > 0
            works = {v["entry"]: v["works"] for v in _VENUES}
            out["topic share only"] = sorted(topic, key=lambda e: -topic[e]).index(row["entry"]) + 1
            out["largest venue first"] = sorted(works, key=lambda e: -works[e]).index(row["entry"]) + 1
    return out


def summary(found: list[int]) -> str:
    n = len(found)
    typical = math.exp(sum(map(math.log, found)) / n)
    return (f"{typical:6.2f} | {sorted(found)[n // 2]:4d} | {sum(r <= 10 for r in found) / n:6.1%} | "
            f"{sum(1 / r for r in found) / n:.3f}")


def run(part: str, workers: int, out: Path | None) -> None:
    with SAMPLE.open(encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if part in (r["part"], "all")]
    _load()
    known = {v["entry"] for v in _VENUES}
    rows = [r for r in rows if r["entry"] in known]
    with ProcessPoolExecutor(workers, initializer=_load) as pool:
        results = list(pool.map(ranks, rows, chunksize=8))
    if out:
        out.write_text(json.dumps([{**r, **x} for r, x in zip(rows, results)]), encoding="utf-8")
    orders = [k for k in results[0] if k != "matched"]
    print("| Part | Drawn | Papers | Order | Typical rank | Median | In the first ten | MRR |\n|---|---|---|---|---|---|---|---|")
    for name in sorted({r["part"] for r in rows}):
        for drawn in ("venue", "output"):
            for label, keep in (("all", lambda x: True), ("matched", lambda x: x["matched"])):
                chosen = [x for r, x in zip(rows, results) if (r["part"], r["drawn"]) == (name, drawn) and keep(x)]
                for order in orders if chosen else ():
                    print(f"| {name} | by {drawn}, {label} | {len(chosen)} | {order} | {summary([x[order] for x in chosen])} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("draw", "run"))
    parser.add_argument("--part", choices=("dev", "held", "all"), default="dev")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", type=Path, help="also write the rank of every paper, as JSON")
    options = parser.parse_args()
    draw() if options.action == "draw" else run(options.part, options.workers, options.out)
