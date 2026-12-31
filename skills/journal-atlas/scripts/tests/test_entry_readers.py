"""The readers of entry fields, over the real corpus and on real cells.

The audit of 2026-12-22 found readers that returned nothing for all 566 entries
(query_journals.py's fee) or a false value for all they returned (its impact
factor, the reviewer pool). A fixture cannot show that; the corpus can.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import build_topic_words  # noqa: E402
import fit_score  # noqa: E402
import query_journals  # noqa: E402
import similar_journals  # noqa: E402

FILES = fit_score.entry_files(fit_score.JOURNALS_ROOT)


@pytest.fixture(scope="module")
def corpus():
    return {"fit": [fit_score.parse_journal_file(p) for p in FILES],
            "query": [query_journals.parse_journal_file(p) for p in FILES],
            "similar": [similar_journals.parse_profile(p) for p in FILES]}


# ---------- a reader that reads nothing must fail ----------

# (tool, field): share of the 566 entries of 2026-12-22 with a value, less about
# a tenth. Compared as a number of entries, so that new entries with honest
# blanks do not fail it. When a reader is made stricter on purpose,
# lower its floor in the same commit and say why.
ENTRIES_THEN = 566
FLOORS = {
    ("fit", "oa_model"): 0.61,                 # 387 of 566
    ("fit", "apc_usd_oa"): 0.49,               # 313
    ("fit", "apc_other"): 0.02,                # 15
    ("fit", "has_ai_permission_gate"): 0.32,   # 202
    ("fit", "ai_text_rule"): 0.12,             # 78
    ("fit", "irb_strictness"): 0.07,           # 45
    ("fit", "word_limit"): 0.33,               # 208
    ("fit", "character_limit"): 0.015,         # 10
    ("fit", "review_time_months"): 0.21,       # 135
    ("fit", "topics"): 0.84,                   # 529
    ("fit", "methodology_scores"): 0.50,       # 315
    ("fit", "sensitive_topics"): 0.61,         # 387
    ("fit", "first_person_acceptance"): 0.015,  # 11
    ("fit", "hard_blockers"): 0.33,            # 213
    ("fit", "not_recommended_for"): 0.20,      # 126
    ("fit", "best_suited_for"): 0.19,          # 124
    ("fit", "submission_languages"): 0.08,     # 55
    ("query", "publisher"): 0.88,              # 559
    ("query", "h_index"): 0.83,                # 522
    ("query", "two_yr_citedness"): 0.78,       # 492
    ("query", "quartile"): 0.007,              # 5: JCR quartiles were removed 2026-12-22
    ("query", "has_zero_embargo"): 0.20,       # 130
    ("query", "apc_usd"): 0.49,                # 313
    ("query", "review_time_months"): 0.21,     # 135
    ("similar", "topics"): 0.84,               # 533
    ("similar", "publisher"): 0.88,            # 559
    ("similar", "oa_model"): 0.61,             # 387
    ("similar", "h_index"): 0.83,              # 522
}


def filled(records, name):
    values = [r[name] if isinstance(r, dict) else getattr(r, name) for r in records]
    return sum(v not in (None, [], {}, set(), "", fit_score.OA_UNKNOWN) for v in values) / len(values)


@pytest.mark.parametrize("tool,name", FLOORS)
def test_the_reader_still_reads(corpus, tool, name):
    share = filled(corpus[tool], name) * len(corpus[tool]) / ENTRIES_THEN
    assert share >= FLOORS[tool, name], (
        f"{tool}.{name}: {share:.1%} of the number of entries then have a value, the floor is {FLOORS[tool, name]:.1%}")


def test_fields_without_any_real_value_stay_empty(corpus):
    """No entry gives a journal Impact Factor (the row says "consult JCR"), and
    none states a reviewer bias. Until 2026-12-22 the readers returned 250 and 79
    values, none of them right. If entries fill these rows, delete this test."""
    assert filled(corpus["query"], "impact_factor") == 0
    assert filled(corpus["fit"], "quant_bias") == 0


def test_the_three_tools_agree(corpus):
    for fit, query, similar in zip(corpus["fit"], corpus["query"], corpus["similar"]):
        assert fit["apc_usd_oa"] == query.apc_usd, query.name
        assert fit["oa_model"] == query.oa_model == (similar.oa_model or fit_score.OA_UNKNOWN), query.name
        assert query.h_index == similar.h_index and query.has_zero_embargo == similar.has_zero_embargo, query.name


def test_every_sensitive_topic_label_is_known(corpus):
    """A new wording would count as unknown without anybody noticing."""
    labels = {label for j in corpus["fit"] for label in j["sensitive_topics"].values()}
    unread = {label for label in labels if fit_score.receptiveness_score(label) is None}
    assert {l for l in unread if "pending" not in l and not l.startswith("not counted")} == set()


# ---------- open access and fees ----------

@pytest.mark.parametrize("cell,usd,other", [
    ("USD 5,790", 5790, None),
    ("900 USD", 900, None),
    ("$2,477", 2477, None),
    ("CHF 1,795", None, "CHF 1,795"),
    ("*(pending)*", None, None),
    ("*(varies; ACM Open Access ~$700-2500 per paper)*", None, None),
    (None, None, None),
])
def test_parse_fee(cell, usd, other):
    assert fit_score.parse_fee(cell) == (usd, other)


@pytest.mark.parametrize("stem,model,usd", [
    ("plos-one", "full_oa", 2477), ("plos-biology", "full_oa", 5500), ("science-advances", "full_oa", 5450),
    ("cell-reports", "full_oa", 5790), ("neuroimage", "full_oa", 3540), ("ieee-access", "full_oa", 2160),
    ("cultural-anthropology", "full_oa", 0),            # $25 is a submission fee
    ("international-journal-of-communication", "full_oa", 0),  # $30 is for excess length
    ("economics-and-philosophy", None, 3655),           # 3,550 is superseded
    ("journal-of-economic-behavior-and-organization", None, 3640),
    ("american-political-science-review", None, 3655),
    ("acm-transactions-on-computer-human-interaction", "full_oa", 1800),  # $1,300 is for members
])
def test_fees_the_audit_found_misread(stem, model, usd):
    path = next(p for p in FILES if p.stem == stem)
    access = fit_score.read_open_access(path.read_text(encoding="utf-8"))
    assert access.apc_usd == usd
    assert model is None or access.model == model


def _cost(oa_required=False, budget=0, **journal):
    return fit_score.check_cost(fit_score.Paper(apc_budget=budget, oa_required=oa_required), journal)


def test_a_fee_that_is_not_known_passes_with_a_warning():
    assert _cost(oa_model="full_oa") == (None, "open access; fee not read, check it")
    reason, note = _cost(oa_model="full_oa", apc_other="CHF 1,795", budget=2000)
    assert reason is None and "fee in CHF" in note and "not compared" in note
    assert _cost(oa_model="full_oa", apc_usd_oa=0) == (None, None)
    assert "exceeds budget" in _cost(oa_model="full_oa", apc_usd_oa=500)[0]


def test_no_budget_rules_out_a_fee_in_any_currency():
    fee = {"oa_model": "full_oa", "apc_other": "CHF 1,795"}
    assert _cost(**fee) == ("APC CHF 1,795 exceeds budget $0", None)
    assert fit_score.elimination_kind(_cost(**fee)[0]) == "over the budget"
    assert _cost(oa_model="full_oa", apc_other="CHF 0")[0] is None
    # A hybrid venue still has its free route, unless open access is required.
    assert _cost(oa_model="hybrid", apc_other="GBP 2,535") == (None, None)
    assert _cost(oa_model="hybrid", apc_other="GBP 2,535", oa_required=True)[0]
    # An agreement or a waiver may pay it, as with a fee in US dollars.
    reason, note = _cost(**fee, fee_cover="a waiver applies to you")
    assert reason is None and "CHF 1,795 unless a waiver applies" in note


def test_a_fee_an_agreement_may_cover_is_a_warning():
    venue = {"oa_model": "full_oa", "apc_usd_oa": 1000}
    cover = "your institution has an ACM Open agreement"
    assert _cost(**venue, fee_cover=cover) == (
        None, f"fee USD 1,000 unless {cover}; your budget is $0, so it is listed after the venues you can afford without that")
    assert _cost(**venue, budget=1000, fee_cover=cover) == (None, None)
    assert _cost(**venue)[0]


@pytest.mark.parametrize("publisher,cell,cover", [
    ("Association for Computing Machinery (ACM)", "*(pending)*", "your institution has an ACM Open agreement"),
    ("Cambridge University Press", "Agreements with institutions in most cases cover the full cost",
     "your institution has an open access agreement with the publisher"),
    ("Springer", "Waivers are considered case by case", "a waiver applies to you"),
    ("Wiley", "No waiver is offered", None),
    ("Wiley", "*(publisher-level; check institutional library)*", None),
    ("Wiley", "*(publisher-level; check institutional library — waives the APC where in place)*", None),
])
def test_who_may_pay_the_fee(publisher, cell, cover):
    content = (f"## Identity@@| Field | Value |@|---|---|@| **Publisher** | {publisher} |@@### Open Access@@"
               "| Aspect | Detail |@|---|---|@| **Model** | Full OA |@| **APC (if OA chosen)** | USD 1,000 |@"
               f"| **Read & Publish agreements** | {cell} |@").replace("@", "\n")
    assert fit_score.read_open_access(content).fee_cover == cover


def test_open_access_required_and_subscription():
    reason, note = _cost(oa_required=True, budget=None, oa_model="subscription")
    assert reason is None and "ask before you submit" in note
    assert _cost(oa_required=True, budget=None, oa_model="subscription", no_oa_route=True)[0]
    assert "hybrid" in _cost(oa_required=True, oa_model="hybrid", apc_usd_oa=3000)[0]
    assert _cost(oa_model="hybrid", apc_usd_oa=3000) == (None, None)


def test_no_entry_repeats_the_acm_placeholder():
    assert [p.stem for p in FILES if "ACM Open Access ~$700-2500 per paper)*" in p.read_text(encoding="utf-8")] == []


# ---------- policies ----------

def test_ban_on_ai_text_eliminates_only_a_paper_that_uses_ai():
    banned = {"ai_text_rule": "banned"}
    assert "AI" in fit_score.check_hard_constraints(fit_score.Paper(ai_usage=True), banned)
    assert fit_score.check_hard_constraints(fit_score.Paper(), banned) is None
    limited = {"ai_text_rule": "limited"}
    paper = fit_score.Paper(ai_usage=True)
    assert fit_score.check_hard_constraints(paper, limited) is None
    assert fit_score.constraint_notes(paper, limited)


@pytest.mark.parametrize("value,use", [
    (None, "none"), (False, "none"), ("none", "none"), ("editing", "editing"),
    (True, "drafting"), ("drafting", "drafting")])
def test_ai_usage_values(value, use):
    assert fit_score.Paper.from_dict({"ai_usage": value}).ai_use == use
    assert fit_score.Paper().ai_use == "none"


def test_ai_usage_rejects_other_values():
    with pytest.raises(ValueError, match="none, editing, drafting"):
        fit_score.Paper.from_dict({"ai_usage": "a bit"})


def test_language_editing_is_refused_only_where_the_entry_says_so(corpus):
    paper = fit_score.Paper(ai_usage="editing")
    refused = {p.stem for p, j in zip(FILES, corpus["fit"])
               if "AI" in (fit_score.check_hard_constraints(paper, j) or "")}
    assert refused == {"american-catholic-philosophical-quarterly", "ancient-philosophy", "environmental-ethics",
                       "kennedy-institute-of-ethics-journal", "the-thomist-a-speculative-quarterly-review",
                       "nova-religio-the-journal-of-alternative-and-emergent-religions",
                       "the-psychoanalytic-quarterly", "isis",
                       "humanities-methods-in-librarianship"}
    for journal in corpus["fit"]:
        if journal["ai_text_rule"] == "banned" or journal["has_ai_permission_gate"]:
            assert (journal["ai_editing_banned"]
                    or any("editing" in n for n in fit_score.constraint_notes(paper, journal))), journal["name"]


def test_venues_that_refuse_ai_text(corpus):
    banned = {p.stem for p, j in zip(FILES, corpus["fit"]) if j["ai_text_rule"] == "banned"}
    assert {"kennedy-institute-of-ethics-journal", "nova-religio-the-journal-of-alternative-and-emergent-religions",
            "journal-of-the-history-of-philosophy"} <= banned


def test_missing_ethics_approval_warns_and_eliminates_only_when_the_entry_says_so():
    paper = fit_score.Paper(irb=False)
    assert fit_score.check_hard_constraints(paper, {"irb_strictness": "strict"}) is None
    assert any("approval" in n for n in fit_score.constraint_notes(paper, {"irb_strictness": "strict"}))
    assert fit_score.check_hard_constraints(paper, {"irb_strictness": "hard"})
    assert fit_score.constraint_notes(fit_score.Paper(), {"irb_strictness": "strict"}) == []


@pytest.mark.parametrize("label,score", [
    ("high", 100), ("regularly published", 100), ("frequently published (40 of 300)", 100), ("medium", 60),
    ("present", 60), ("occasionally published", 60), ("low", 20), ("rare in titles", 20), ("present, small", 20),
    ("untested", 30), ("not observed", 30), ("not accepted", 0), ("*(pending)*", None),
])
def test_sensitive_topic_labels(label, score):
    assert fit_score.receptiveness_score(label) == score


def test_submitted_version_without_embargo_is_not_zero_embargo():
    def read(cell):
        return fit_score.zero_embargo(f"### Preprint Policy\n\n| Stage | Rule |\n|---|---|\n| {cell} |\n")
    assert read("**Pre-submission posting** | Allowed, no embargo") is None
    assert read("**Post-acceptance (AAM)** | Repository after a 12-month embargo") is False
    assert read("**Post-acceptance (AAM)** | Any repository, no embargo") is True


# ---------- time, methodology, topics ----------

@pytest.mark.parametrize("cell,months", [
    ("SciRev (5 reviews): first review round averages 6.3 months; total handling time from submission to final "
     "decision averages 14.4 months.", 14.4),
    ("SciRev (n=2 reviews): first review round avg 4.4 months; total handling time to acceptance avg 8.7 months", 8.7),
    ("~2.8 months average response time (n=16 verdicts)", None),
    ("~10-12 months from final acceptance to publication", None),
    ("~4 months", 4.0),
    ("*(pending — Elsevier typical 4-6 months)*", None),
    ("Blank. SciRev lists no reviews (retrieved 2026-11-23)", None),
])
def test_review_time_is_the_whole_time(cell, months):
    assert fit_score.review_time_from_cell(cell) == months


def test_ethnography_does_not_take_the_autoethnography_row():
    scores = {"autoethnography": 2, "ethnography (fieldwork)": 4}
    assert fit_score.methodology_level(scores, "ethnography") == 4
    assert fit_score.methodology_level(scores, "autoethnography") == 2


def test_topic_counts_do_not_exceed_the_articles():
    """An article counts once, under its primary topic, so the rows of a table that
    gives a total cannot add up to more. A table made by hand may, if it says so."""
    over = []
    for path in FILES:
        section = path.read_text(encoding="utf-8").partition("## Subject Density")[2]
        section = re.split("### (?!Top Topics)", section)[0]
        counts = [(int(a.replace(",", "")), int(b.replace(",", "")))
                  for a, b in re.findall(r"\|\s*([\d,]+) of ([\d,]+)", section)]
        if counts and "can count under more than one topic" not in section:
            if sum(a for a, _ in counts) > 1.005 * max(b for _, b in counts):
                over.append(path.stem)
    assert over == []


def test_topics_match_whole_words():
    assert fit_score.topics_overlap("AI", "Ethics and Social Impacts of AI")
    assert not fit_score.topics_overlap("AI", "Supply Chain Management")
    assert not fit_score.topics_overlap("age", "Language and Culture")
    assert fit_score.topics_overlap("older adult", "Technology Use by Older Adults")
    assert fit_score.topics_overlap("教育政策", "教育政策研究")


def test_a_stray_topic_row_of_a_large_journal_is_no_match():
    phronesis = {"topics": [("Classical Philosophy and Thought", 2206), ("Organic Chemistry", 28)]}
    assert fit_score.score_topic_density(fit_score.Paper(topics=["organic chemistry"]), phronesis) == 0
    # A small journal's rows all count, and so does a small share with many articles.
    small = {"topics": [("Bioethics", 120), ("Logic", 1)]}
    assert fit_score.score_topic_density(fit_score.Paper(topics=["logic"]), small) > 0
    large = {"topics": [("Oncology", 40000), ("Logic", 400)]}
    assert fit_score.score_topic_density(fit_score.Paper(topics=["logic"]), large) > 0


# ---------- ordinary topic words ----------

def test_topic_words_are_current():
    known = set(fit_score.load_topic_words()["topics"])
    names = build_topic_words.corpus_topics()
    assert known == names, ("run: python skills/journal-atlas/scripts/build_topic_words.py  "
                            f"missing {sorted(names - known)[:5]}, dropped {sorted(known - names)[:5]}")


def test_ordinary_words_find_venues(corpus):
    paper = fit_score.Paper(topics=["embodied cognition", "large language models", "autoethnography", "catalysis"])
    report = fit_score.expand_topics(paper, corpus["fit"])
    assert report["embodied cognition"]["read_as"] == ["Embodied and Extended Cognition"]
    assert "Topic Modeling" in report["large language models"]["read_as"]
    assert report["autoethnography"]["matches"]
    assert not report["catalysis"]["matches"] and len(report["catalysis"]["nearest"]) == 3
    text = "\n".join(fit_score.topic_messages(report))
    assert "WARNING" in text and '"catalysis"' in text


def test_words_in_another_order_find_the_topic(corpus):
    """Until 2026-12-25 "philosophy of education" was read as one topic name, and
    two central journals of the field got no topic match."""
    paper = fit_score.Paper(topics=["philosophy of education", "ethics of ai", "science education"])
    report = fit_score.expand_topics(paper, corpus["fit"])
    assert "Pragmatism in Philosophy and Education" in report["philosophy of education"]["read_as"]
    assert "Ethics and Social Impacts of AI" in report["ethics of ai"]["read_as"]
    # A topic that stands in the names as it is gets no looser reading.
    assert report["science education"]["read_as"] == []
    field = {j["name"]: fit_score.score_topic_density(paper, j) for j in corpus["fit"]}
    for name in ("Educational Theory", "Journal of Philosophy of Education"):
        assert field[name] > 0, name


def test_topic_aliases_cannot_come_from_a_profile():
    """The website passes topics through from_dict(); its matching is unchanged."""
    assert fit_score.Paper.from_dict({"topics": ["x"], "topic_aliases": {"x": ["y"]}}).topic_aliases == {}


# ---------- command lines ----------

def run(script, *args, cwd):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8")


def test_tools_find_the_entries_from_any_folder(tmp_path):
    query = run("query_journals.py", "--field", "conferences", "--format", "json", cwd=tmp_path)
    fields = {r["field"] for r in json.loads(query.stdout)}
    assert fields and all(f.startswith("conferences/") for f in fields)
    similar = run("similar_journals.py", "--target", "american-economic-review", "--format", "json", cwd=tmp_path)
    assert all(r["shared_topics"] for r in json.loads(similar.stdout)["results"][:3])
    fit = run("fit_score.py", "--topics", "embodied cognition", "--methodology", "theoretical",
              "--top-n", "1", cwd=tmp_path)
    assert "Phenomenology and the Cognitive Sciences" in fit.stdout


def test_field_hci_is_the_journals_only():
    fields = {fit_score.field_of(p, fit_score.JOURNALS_ROOT)
              for p in fit_score.entry_files(fit_score.JOURNALS_ROOT, ["hci"])}
    assert fields == {"hci"}


def test_a_query_says_how_many_entries_have_no_value(tmp_path):
    out = run("query_journals.py", "--max-apc", "1000", "--field", "philosophy", cwd=tmp_path).stdout
    assert "fee in US dollars:" in out and "entries have no value and are left out" in out
    assert "left out only because a value is unknown" in out
    assert max(map(len, out.splitlines())) < 200
    unknown = run("query_journals.py", "--field", "nonsense", cwd=tmp_path)
    assert unknown.returncode == 1 and "philosophy" in unknown.stderr


def test_publishers_are_compared_by_house():
    same = similar_journals.publisher_match
    assert same("Wiley, on behalf of the Society", "Wiley. Source: https://example.org") == 1.0
    assert same("Taylor & Francis (Routledge)", "Routledge") == 1.0
    assert same("American Economic Association", "American Psychological Association") == 0.0
    assert same("University of Chicago Press", "University of Illinois Press") == 0.0
    assert same("*(pending)*", "*(pending)*") == 0.0


def test_two_unknowns_are_not_a_match():
    unknown = similar_journals.JournalProfile(path=Path("a"), slug="a", name="a", field="x")
    score = similar_journals.compute_similarity(unknown, unknown)
    assert score.total == 0.0


@pytest.mark.parametrize("target", [
    "interacting-with-computers", "computers-and-education", "mind", "cultural-anthropology", "plos-biology",
    "american-economic-review", "neuroimage", "scientometrics", "death-studies"])
def test_similar_journals_share_a_topic(corpus, target):
    """Computers & Education got Personality and Individual Differences second
    for its publisher, access model and h-index (2026-12-22)."""
    profiles = corpus["similar"]
    wanted = next(p for p in profiles if p.slug == target)
    scores = sorted((similar_journals.compute_similarity(wanted, p) for p in profiles if p is not wanted),
                    key=similar_journals.ranking_key)
    assert all(s.shared_topics for s in scores[:5])


@pytest.mark.parametrize("cell,limit", [
    ("At least 5,000 words; no maximum found", None),
    ("Research articles: limit given in pages, 50 double-spaced; Methods Articles 3,000-4,000 words", None),
    ("Research Articles at most 50 double-spaced pages; Research Reports less than 4,000 words", None),
    ("Regular: 40 double-spaced pages. Frontiers: 6,000 words, stringently enforced", None),
    ("About 30 pages (8,000 words); Short Communications at most 15 pages", 8000),
    ("Article 3500 words, randomised trials 4500; Comment 750", 4500),
    ("Article 3500 words; the rule dates from 2024", 3500),
    ("Research articles: no limit on words or figures. Reviews 4000-5000 words", None),
    ("At most 9,000 words; most articles run to at least 5,000 words", 9000)])
def test_a_minimum_is_not_a_limit(cell, limit):
    assert fit_score._extract_word_limit(f"| **Word limit** | {cell} |") == limit


@pytest.mark.parametrize("summary", [
    "AI may not write or draft major intellectual parts of the manuscript, such as arguments",
    "Shared policy: AI may not generate substantive content, which includes arguments",
    "Authors should not use AI to draft the paper or substantial parts of it",
    "AI may not write the paper in the author's place; it may improve readability",
    "using generative AI to author articles is not permitted.",
    "Using AI to write original text is not permitted; editing is allowed if disclosed"])
def test_two_more_wordings_of_a_ban(summary):
    entry = "### AI Policy" + chr(10) * 2 + f"| **Summary** | {summary} |" + chr(10)
    assert fit_score._extract_ai_text_rule(entry) == "banned"


def test_no_template_marker_is_left_where_a_link_belongs():
    """"@d" and "@f" stood for source links in the generator of the conference entries."""
    left = [p.stem for p in FILES
            if re.search(r"(?:^|[ (|])@[a-z](?:[ ,;.)|]|$)", p.read_text(encoding="utf-8"), re.M)]
    assert left == []


def test_ai_text_called_usually_inappropriate_is_a_limit():
    entry = ("### AI Policy\n\n| Aspect | Detail |\n|---|---|\n| **Summary** | AI may support the work; "
             "AI-generated text in the body of an article will usually be inappropriate |\n")
    assert fit_score._extract_ai_text_rule(entry) == "limited"


def _ai_rule(summary):
    return fit_score._extract_ai_text_rule("### AI Policy" + chr(10) * 2 + f"| **Summary** | {summary} |" + chr(10))


@pytest.mark.parametrize("summary,rule", [
    ("The journal allows AI use only for copy editing or proofing; use must be declared", "editing_only"),
    ("AI may be used only to polish the language of text the authors wrote themselves", "editing_only"),
    ("The editors do not want submissions in which AI played a significant role in any step of the research process, "
     "except for translation and copyediting", "editing_only"),
    ("Content created by generative AI is discouraged unless part of the methods", "limited"),
    ("The editors reserve the right not to go on with a manuscript that uses AI too extensively", "limited"),
    ("AI use must be disclosed in the methods section", None),
    ("Authors may use AI tools to support them. Older copy (2024): AI should be used only to improve readability", None)])
def test_what_a_policy_says_about_drafting(summary, rule):
    assert _ai_rule(summary) == rule


def test_a_venue_that_takes_ai_for_editing_only_refuses_a_drafted_paper(corpus):
    rules = {p.stem: j["ai_text_rule"] for p, j in zip(FILES, corpus["fit"])}
    assert rules["human-relations"] == "editing_only" and rules["artificial-intelligence"] is None
    venue = {"ai_text_rule": "editing_only"}
    drafting, editing = fit_score.Paper(ai_usage="drafting"), fit_score.Paper(ai_usage="editing")
    assert "editing only" in fit_score.check_hard_constraints(drafting, venue)
    assert fit_score.check_hard_constraints(editing, venue) is None
    assert not fit_score.constraint_notes(editing, venue)
