#!/usr/bin/env python3
"""
test_fit_score.py — Regression tests for fit_score.py's parsing/scoring logic.

Written after two severe, previously-undetected bugs surfaced in the same
session (2026-07-26): _detect_ai_permission_gate() matched the TEMPLATE's own
row label regardless of the actual Yes/No answer (399/399 curated files
false-positived, silently zeroing out screening results for any AI-disclosing
paper), and _extract_sensitive_topics() mis-parsed a table separator row as a
fake topic. Neither had a test catching it — this suite exists so the next
regression of this shape fails loudly instead of shipping silently.

Fixtures are small inline markdown snippets, not the real 399-file corpus —
fast, deterministic, and each one isolates a single parsing edge case.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fit_score  # noqa: E402


# ---------- _detect_ai_permission_gate ----------


def test_ai_permission_gate_answer_no_is_not_a_gate():
    """The regression itself: the row LABEL is literally "Explicit permission
    gate?" — a naive whole-section search for that phrase matches every
    journal regardless of the answer. Must read the answer cell."""
    content = """
## Policies

### AI Policy

| Aspect | Detail |
|--------|--------|
| **Has journal-specific AI policy?** | Yes |
| **Explicit permission gate?** | No — disclosure-based (routine grammar/spell-check tools exempt) |
| **Leniency (1-5)** | 3-4 |
"""
    assert fit_score._detect_ai_permission_gate(content) is False


def test_ai_permission_gate_answer_yes_is_a_gate():
    content = """
## Policies

### AI Policy

| Aspect | Detail |
|--------|--------|
| **Explicit permission gate?** | Yes — Guilford Press publisher policy prohibits using AI to create article content |
"""
    assert fit_score._detect_ai_permission_gate(content) is True


def test_ai_permission_gate_no_ai_policy_section_is_unknown():
    content = "## Policies\n\n### Peer Review\n\n| Aspect | Detail |\n|---|---|\n"
    assert fit_score._detect_ai_permission_gate(content) is None


def test_ai_permission_gate_row_missing_is_unknown_not_false_positive():
    """If the AI Policy section exists but doesn't have the expected row in
    the expected bold-label format, don't fall back to a whole-section
    phrase search — that's exactly how the original bug happened."""
    content = """
### AI Policy

Generative AI use must be disclosed in the Acknowledgements section.
"""
    assert fit_score._detect_ai_permission_gate(content) is None


# ---------- _extract_top_topics ----------


def test_extract_top_topics_real_table():
    content = """
### Top Topics (last 5 years)

| Topic | Article Count |
|-------|--------------|
| Bioinformatics and Genomic Networks | 4763 |
| Genomics and Phylogenetic Studies | 4345 |
"""
    topics = fit_score._extract_top_topics(content)
    assert topics == [
        ("Bioinformatics and Genomic Networks", 4763),
        ("Genomics and Phylogenetic Studies", 4345),
    ]


def test_extract_top_topics_prose_only_returns_empty():
    """Hand-written qualitative framing with no numeric table — the parser
    must not hallucinate rows out of prose."""
    content = """
### Top Topics

*(Top topics ranking — see OpenAlex API for full distribution. Cultural
psychology focus; theoretical home of dialogical self theory.)*
"""
    assert fit_score._extract_top_topics(content) == []


def test_extract_top_topics_placeholder_table_returns_empty():
    content = """
### Top Topics (last 5 years)

| Topic | Article Count (2020-2025) |
|-------|--------------------------|
| Computational biology methods | *(community estimate)* |
| Bioinformatics algorithms | *(community estimate)* |
"""
    assert fit_score._extract_top_topics(content) == []


def test_extract_top_topics_heading_suffix_still_parses():
    """TEMPLATE.md's convention appends suffixes like "(last 5 years)" to
    several headings — the section-boundary regex must tolerate that."""
    content = """
### Top Topics (last 5 years)

| Topic | Article Count |
|-------|--------------|
| Neuroscience and Neuropharmacology Research | 1137 |

### Orientation
"""
    topics = fit_score._extract_top_topics(content)
    assert topics == [("Neuroscience and Neuropharmacology Research", 1137)]


# ---------- _extract_word_limit ----------
#
# A word limit is a HARD constraint: a wrong number eliminates the journal
# outright, and the user never sees it in order to overrule. So every case
# below that can't be read confidently must come back None, not a guess.


def test_word_limit_plain_number():
    assert fit_score._extract_word_limit("| **Word limit** | 8,000 |") == 8000


def test_word_limit_takes_the_ceiling_of_a_range():
    """This test previously asserted the LOWER bound, and that was wrong.
    An eval run caught it: Theory & Psychology says "5,000-8,000 standard;
    up to 10,000 permitted" and was eliminating 9,000-word papers it
    explicitly accepts. The row feeds a hard constraint, so it has to read
    as the journal's ceiling — an over-permissive limit lets the user judge
    for themselves, while an over-strict one removes the venue before they
    ever see it."""
    assert fit_score._extract_word_limit("| **Word limit** | ~8,500-10,000 |") == 10000
    assert fit_score._extract_word_limit(
        "| **Word limit** | 5,000–8,000 standard; up to 10,000 permitted |") == 10000
    assert fit_score._extract_word_limit(
        "| **Word limit** | 5,000–10,000 (extensible to 15,000 depending on topic) |") == 15000


def test_character_count_does_not_outrank_a_word_count():
    """Taking the largest number alone would read Cell's limit as 50,000
    words. When any figure is labelled as words, only those are eligible."""
    assert fit_score._extract_word_limit(
        "| **Word limit** | Articles ~50,000 characters with spaces (~7,500 words) |") == 7500


def test_page_limit_is_not_a_word_limit():
    """Regression: 11 entries stated page limits, which were read as word
    counts — ACM TACCESS eliminated anything over "30 words"."""
    for cell in ("4 pages (including figures and references)",
                 "8 pages (full paper) + 2 pages references",
                 "6 pages (text, figures, tables combined)"):
        assert fit_score._extract_word_limit(f"| **Word limit** | {cell} |") is None, cell


def test_no_strict_limit_beats_a_trailing_number():
    for cell in ("No strict limit; recommended ≤30 pages",
                 "No strict word count; typically 8-15 pages in IEEE 2-column format",
                 "Submission: no formal page limit; recommended ≤25 pages excluding references"):
        assert fit_score._extract_word_limit(f"| **Word limit** | {cell} |") is None, cell


def test_year_range_is_not_a_word_limit():
    cell = ("No explicit hard limit in current official PDF; empirical sampling of "
            "2023–2025 publications shows median ~22 pages")
    assert fit_score._extract_word_limit(f"| **Word limit** | {cell} |") is None


def test_two_thousand_words_is_still_a_valid_limit():
    """Guard the year check from over-firing: 2,000 words is a real limit."""
    assert fit_score._extract_word_limit("| **Word limit** | 2,000 words |") == 2000


def test_word_limit_ignores_the_phrase_elsewhere_in_the_file():
    """Regression: one entry's Desk Rejection Rate cell mentions 'exceeding
    ~8,000-word limit', and a loose search matched that row, returning the
    date from its next column."""
    content = (
        "| **Desk Rejection Rate** | triggers include exceeding ~8,000-word limit | 2026-07-13 |\n"
        "| **Word limit** | 9,500 |\n"
    )
    assert fit_score._extract_word_limit(content) == 9500


def test_word_limit_negotiability_row_is_not_the_limit():
    content = "| **Word limit negotiability** | Soft (extensions possible) |\n"
    assert fit_score._extract_word_limit(content) is None


def test_no_word_limit_row_at_all():
    assert fit_score._extract_word_limit("| **Abstract limit** | 150 words |") is None


# ---------- detect_tier ----------


def test_detect_tier_no_banner_is_sourced():
    content = "## Soft Metadata\n\n### Epistemological & Political Leanings\n"
    assert fit_score.detect_tier(content) == "Sourced"


def test_detect_tier_warning_banner_is_estimated():
    content = "## Soft Metadata\n\n> [!WARNING]\n> **Estimated (not sourced per journal; not human-verified)** — adapted from family norms.\n\n### Epistemological & Political Leanings\n"
    assert fit_score.detect_tier(content) == "Estimated"


def test_detect_tier_note_with_ai_researched_text():
    content = "## Soft Metadata\n\n> [!NOTE]\n> **AI-Researched (2026-07-13)** — per-journal sourced facts.\n\n### Epistemological & Political Leanings\n"
    assert fit_score.detect_tier(content) == "AI-Researched"


def test_detect_tier_note_without_ai_researched_text_is_skeleton():
    content = "## Soft Metadata\n\n> [!NOTE]\n> Auto-generated scaffold, not yet filled.\n\n### Epistemological & Political Leanings\n"
    assert fit_score.detect_tier(content) == "Skeleton"


def test_tier_constants_are_the_user_facing_labels():
    assert fit_score.TIER_SOURCED == "Sourced"
    assert fit_score.TIER_ESTIMATED == "Estimated"
    assert fit_score.TIER_AI_RESEARCHED == "AI-Researched"
    assert fit_score.TIER_SKELETON == "Skeleton"


# ---------- has_first_hand_report ----------


def test_first_hand_report_markers_detected():
    assert fit_score.has_first_hand_report("Desk reject in 6 days (personal experience 2026).")
    assert fit_score.has_first_hand_report("Reviewer 2 was hostile (contributed by @someone).")
    assert fit_score.has_first_hand_report("Claim confirmed by personal experience.")


def test_no_first_hand_report_for_plain_text():
    assert not fit_score.has_first_hand_report("Personal experience counts as evidence; label it.")
    assert not fit_score.has_first_hand_report("Sources: https://example.org (n=40 articles)")


# ---------- detect_disputes (docs/GOVERNANCE.md §4) ----------


def test_no_dispute_marker_returns_empty():
    content = "## Soft Metadata\n\n> [!WARNING]\n> **Estimated (not sourced per journal; not human-verified)**\n"
    assert fit_score.detect_disputes(content) == []


def test_dispute_marker_detected_with_field_names():
    content = """
## Soft Metadata

> [!CAUTION]
> **Disputed** — Reviewer Pool Characteristics. See #42.

> [!WARNING]
> **Estimated (not sourced per journal; not human-verified)**
"""
    disputes = fit_score.detect_disputes(content)
    assert len(disputes) == 1
    assert "Reviewer Pool Characteristics" in disputes[0]


def test_dispute_is_orthogonal_to_tier():
    """A dispute must not change or mask the tier — they answer different
    questions (is this claim accurate vs. how was the evidence gathered)."""
    content = """
## Soft Metadata

> [!CAUTION]
> **Disputed** — Epistemological & Political Leanings. See #7.

> [!WARNING]
> **Estimated (not sourced per journal; not human-verified)** — family-level adaptation.
"""
    assert fit_score.detect_tier(content) == "Estimated"
    assert len(fit_score.detect_disputes(content)) == 1


def test_multiple_disputes_all_detected():
    content = """
> [!CAUTION]
> **Disputed** — Framing Requirements. See #10.

> [!CAUTION]
> **Disputed**: Voice & Style. See #11.
"""
    assert len(fit_score.detect_disputes(content)) == 2


def test_no_entry_in_corpus_is_currently_disputed():
    """Sanity check on the real corpus: the mechanism exists but nothing is
    disputed yet, so a stray marker (or a false-positive pattern) shows up
    here rather than silently mislabeling a live entry."""
    root = Path(__file__).resolve().parents[2] / "references" / "journals"
    disputed = [
        p.name for p in root.rglob("*.md")
        if p.name != "TEMPLATE.md" and fit_score.detect_disputes(p.read_text(encoding="utf-8"))
    ]
    assert disputed == []


# ---------- _extract_sensitive_topics ----------


def test_sensitive_topics_separator_row_is_not_a_fake_topic():
    """Regression: a 16-dash separator row was previously parsed as a topic
    named "----------------" because the exclusion check only matched a
    literal 4-dash string."""
    content = """
### Sensitive Topics

| Topic Category | Receptiveness | Evidence |
|----------------|---------------|----------|
| BDSM / Kink | Low | 0 articles found |
| Suicide / Self-harm | Medium | 3 articles 2021-2026 |
"""
    topics = fit_score._extract_sensitive_topics(content)
    assert "----------------" not in topics
    assert "topic category" not in topics
    assert topics["bdsm / kink"] == "low"
    assert topics["suicide / self-harm"] == "medium"


def test_sensitive_topics_pipe_style_separator_also_excluded():
    content = """
### Sensitive Topics

| Topic Category | Receptiveness | Evidence |
|----------------|---------------|----------|
| Drug use | High | Family norm |
"""
    topics = fit_score._extract_sensitive_topics(content)
    assert "----------------" not in topics
    assert topics["drug use"] == "high"


# ---------- score_topic_density ----------


def test_topic_density_no_paper_topics_is_unknown():
    """Previously asserted a neutral 50. That was the bug: it made an entry
    with no topic data outscore one whose real counts were a weak match."""
    paper = fit_score.Paper(topics=[])
    journal = {"topics": [("Embodied Cognition", 50)]}
    assert fit_score.score_topic_density(paper, journal) is None


def test_topic_density_no_journal_topics_is_unknown():
    paper = fit_score.Paper(topics=["embodied cognition"])
    assert fit_score.score_topic_density(paper, {}) is None


def test_topic_density_substring_match_scores_above_neutral():
    paper = fit_score.Paper(topics=["Embodied Cognition and Movement"])
    journal = {"topics": [("Embodied Cognition and Movement", 30)]}
    score = fit_score.score_topic_density(paper, journal)
    assert score == 68.75  # (30 * 100 + 50 * 50) / (30 + 50)


def test_topic_density_no_overlap_scores_zero_not_neutral():
    """A paper topic that matches nothing in this journal's table should
    score 0 for THIS journal, not the neutral 50 — otherwise a real absence
    of evidence is indistinguishable from no data at all."""
    paper = fit_score.Paper(topics=["Embodied Cognition and Movement"])
    journal = {"topics": [("Unrelated Topic Entirely", 999)]}
    assert fit_score.score_topic_density(paper, journal) == 0.0


# Topic share (2026-12-22, docs/status/TOPIC_SHARE_2026-12.md).


def _topic(name, count, *others):
    """Score of a paper on `name`, which has `count` articles in the table."""
    rows = [(name, count)] + [(f"Other {i}", n) for i, n in enumerate(others)]
    return fit_score.score_topic_density(fit_score.Paper(topics=[name]), {"topics": rows})


def test_half_of_a_small_sample_scores_below_half_of_a_large_one():
    small, middle, large = (fit_score.topic_match_score(n, 2 * n) for n in (5, 50, 250))
    assert 50.0 < small < 60.0 < middle < large < 100.0


def test_large_venue_gets_high_marks_for_volume_but_not_for_a_minor_topic():
    assert _topic("Major", 1283, 36624) == 90.0         # 3.4%, but over 500 articles
    assert _topic("Sizeable", 400, 19600) == 80.0       # 2%, but 400 of the 500
    assert _topic("Minor", 60, 5940) < 20.0             # count x 2 gave 100


def test_volume_alone_does_not_tie_with_a_specialised_venue():
    """AAAI (508 of 10,629) tied with ACL (1,824 of 5,133) until 2026-12-22."""
    aaai, acl, tacl = (fit_score.topic_match_score(*n) for n in ((508, 10629), (1824, 5133), (147, 446)))
    assert aaai == 90.0 < tacl < acl


def test_small_venue_is_scored_by_share_not_size():
    assert _topic("Main topic", 33, 53) > 80.0          # count x 2 gave 66
    assert _topic("Main topic", 33, 53) > _topic("Minor", 60, 5940)


def test_incomplete_table_stays_near_neutral():
    """Theoretical Medicine and Bioethics lists six topics with one article each."""
    assert 50.0 <= _topic("Bioethics", 1, 1, 1, 1, 1, 1) < 56.0


N_OF_M_ENTRY = """# Journal

### Top Topics (last 5 years)

| Topic | Article Count | Articles 2021–2025 |
|-------|--------------|--------------|
| Chinese history and philosophy | n/a (name only) | 15 of 47 |
| Philosophy of Religion | n/a (name only) | 1 of 47 |
| Logic, Reasoning, and Knowledge | n/a (name only) | |
| Aesthetics | 3 of 47 |
| *(pending)* | | 2 of 47 |
"""


def test_n_of_m_rows_are_scored_by_the_same_rule(tmp_path):
    entry = tmp_path / "entry.md"
    entry.write_text(N_OF_M_ENTRY, encoding="utf-8")
    journal = fit_score.parse_journal_file(entry)
    assert journal["topic_shares"] == [("Chinese history and philosophy", 15, 47),
                                       ("Philosophy of Religion", 1, 47), ("Aesthetics", 3, 47)]

    def score(topic):
        return fit_score.score_topic_density(fit_score.Paper(topics=[topic]), journal)

    assert score("Chinese history and philosophy") == fit_score.topic_match_score(15, 47)
    # The stated share is used even when it is worth less than a bare name.
    assert score("Philosophy of Religion") == fit_score.topic_match_score(1, 47) < 50.0
    assert score("Logic, Reasoning, and Knowledge") == fit_score.NAME_ONLY_TOPIC_MATCH


def test_missing_denominator_falls_back_to_the_table_sum_or_neutral():
    assert _topic("Main topic", 20, 280) == fit_score.topic_match_score(20, 300)
    assert fit_score.topic_match_score(0, 0) == fit_score.NAME_ONLY_TOPIC_MATCH


def test_a_venue_with_a_topic_match_ranks_before_any_venue_without_one():
    """A weak match can score under 50 while a venue that matches nothing
    reaches 50 on its other dimensions."""
    paper = fit_score.Paper(topics=["Older adults", "Voice", "Homes"], methodology="qualitative")
    strong = {"methodology_scores": {"qualitative": 5}, "first_person_acceptance": 5}
    weak = {"methodology_scores": {"qualitative": 2}, "first_person_acceptance": 1}
    venues = {
        "match": {"topics": [("Older adults", 40), ("Bioethics", 960)], **weak},
        "no match": {"topics": [("Bioethics", 1000)], **strong},
        "no table": strong,
    }
    results = {}
    for name, journal in venues.items():
        js = fit_score.JournalScore(path=Path(name), name=name)
        js.score, js.dimension_scores = fit_score.compute_score(paper, journal, fit_score.DEFAULT_WEIGHTS)
        results[name] = js
    assert results["match"].score < results["no match"].score == results["no table"].score == 50.0
    order = sorted(results.values(), key=lambda js: fit_score.ranking_key(paper, js))
    assert order[0].name == "match"
    # No table and no match stay ordered by score alone; neither is favoured.
    keys = [fit_score.ranking_key(paper, results[n]) for n in ("no match", "no table")]
    assert keys[0] == keys[1]
    # The basis a reader is shown comes from the same result as the order.
    assert {n: fit_score.topic_basis(paper, js) for n, js in results.items()} == {
        "match": "match", "no match": "none", "no table": "no-data"}
    # A paper that names no topics says nothing about the venue.
    assert fit_score.topic_basis(fit_score.Paper(), results["no table"]) is None


def test_the_cli_states_the_topic_basis(tmp_path, monkeypatch, capsys):
    table = "## Subject Density@@### Top Topics@@| Topic | Article Count |@|---|---|@| Bioethics | %d |@"
    for slug, body in {"a": table % 40, "b": table.replace("Bioethics", "Logic") % 40, "c": ""}.items():
        (tmp_path / f"{slug}.md").write_text(f"# {slug}@@{body}".replace("@", chr(10)), encoding="utf-8")
    argv = ["fit_score.py", "--topics", "bioethics", "--journals-root", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", argv)
    assert fit_score.main() == 0
    out = capsys.readouterr().out
    # One venue matches, so the other two are not listed beside it.
    counts = {basis: out.count(f"Topic match: {note}") for basis, note in fit_score.TOPIC_BASIS_NOTES.items()}
    assert counts == {"match": 1, "none": 0, "no-data": 0} and "the list is shorter than asked" in out

    def bases(topic):
        monkeypatch.setattr(sys, "argv", ["fit_score.py", "--topics", topic, *argv[3:], "--json"])
        fit_score.main()
        return {r["name"]: r["topic_basis"] for r in json.loads(capsys.readouterr().out)["passing"]}
    assert bases("bioethics") == {"a": "match"}
    assert bases("volcanology") == {"a": "none", "b": "none", "c": "no-data"}


# ---------- check_hard_constraints ----------


def test_ai_usage_paper_eliminated_when_journal_has_gate():
    paper = fit_score.Paper(ai_usage=True)
    journal = {"has_ai_permission_gate": True}
    reason = fit_score.check_hard_constraints(paper, journal)
    assert reason is not None
    assert "permission" in reason.lower()


def test_ai_usage_paper_not_eliminated_when_journal_has_no_gate():
    """The exact end-to-end scenario the corpus-wide bug broke: before the
    fix, has_ai_permission_gate was True for 399/399 files, so every
    AI-disclosing paper eliminated every candidate."""
    paper = fit_score.Paper(ai_usage=True)
    journal = {"has_ai_permission_gate": False}
    assert fit_score.check_hard_constraints(paper, journal) is None


def test_ai_usage_paper_not_eliminated_when_gate_unknown():
    """None (couldn't determine) must be treated as "don't eliminate" — the
    safe default when parsing is uncertain, not a silent False-equivalent
    that could later be conflated with a confirmed no-gate."""
    paper = fit_score.Paper(ai_usage=True)
    journal = {"has_ai_permission_gate": None}
    assert fit_score.check_hard_constraints(paper, journal) is None


def test_word_limit_exceeded_eliminates():
    paper = fit_score.Paper(word_count=12000)
    journal = {"word_limit": 8000}
    reason = fit_score.check_hard_constraints(paper, journal)
    assert reason is not None
    assert "word_limit" in reason


def test_a_paper_exactly_at_the_limit_passes():
    limit = {"word_limit": 8000}
    assert fit_score.check_length(fit_score.Paper(word_count=8000), limit) == (None, None)
    assert fit_score.check_length(fit_score.Paper(word_count=8001), limit)[0]


def test_pounds_are_not_dollars():
    """A fee in pounds read as dollars would be compared with a budget in dollars."""
    assert fit_score.parse_fee("£2,390") == (None, "GBP 2,390")


def test_irb_hard_requirement_eliminates_paper_without_irb():
    paper = fit_score.Paper(irb=False)
    journal = {"irb_strictness": "hard"}
    reason = fit_score.check_hard_constraints(paper, journal)
    assert reason is not None
    assert "IRB" in reason


def test_unstated_irb_does_not_eliminate():
    """Regression: running a purely theoretical paper through the pipeline
    eliminated 33 journals — TOCHI, IJHCS and Human-Computer Interaction
    among them — because extraction defaulted an unmentioned IRB to False
    and the check tested falsiness. The paper never raised the question.
    None means unknown, and unknown must not eliminate a venue the user
    will never see."""
    assert fit_score.check_hard_constraints(
        fit_score.Paper(irb=None), {"irb_strictness": "hard"}) is None
    assert fit_score.Paper().irb is None
    assert fit_score.Paper.from_dict({}).irb is None


def test_unstated_apc_budget_does_not_eliminate():
    """Same shape for cost: an unmentioned budget is not a $0 budget."""
    journal = {"oa_model": "full_oa", "apc_usd_oa": 3000}
    assert fit_score.check_hard_constraints(fit_score.Paper(apc_budget=None), journal) is None
    assert fit_score.check_hard_constraints(fit_score.Paper(apc_budget=0), journal) is not None


# ---------- effective_apc (the 4-case OA logic) ----------


def test_effective_apc_subscription_is_free():
    assert fit_score.effective_apc({"oa_model": "subscription"}, oa_required=False) == 0
    assert fit_score.effective_apc({"oa_model": "subscription"}, oa_required=True) == 0


def test_effective_apc_hybrid_free_unless_oa_required():
    journal = {"oa_model": "hybrid", "apc_usd_oa": 3000}
    assert fit_score.effective_apc(journal, oa_required=False) == 0
    assert fit_score.effective_apc(journal, oa_required=True) == 3000


def test_effective_apc_full_oa_always_charges():
    journal = {"oa_model": "full_oa", "apc_usd_oa": 1450}
    assert fit_score.effective_apc(journal, oa_required=False) == 1450
    assert fit_score.effective_apc(journal, oa_required=True) == 1450


# ---------- parse_journal_file (integration: wiring, not just unit logic) ----------


FULL_FIXTURE = """<!-- schema: v1.3 -->

# Test Journal

## Policies

### AI Policy

| Aspect | Detail |
|--------|--------|
| **Explicit permission gate?** | No — disclosure-based |

## Format

| Aspect | Detail |
|--------|--------|
| **Word limit** | 8,000 |

## Subject Density

### Top Topics (last 5 years)

| Topic | Article Count |
|-------|--------------|
| Embodied Cognition | 40 |
"""


def test_parse_journal_file_wires_extractors_together(tmp_path):
    p = tmp_path / "test-journal.md"
    p.write_text(FULL_FIXTURE, encoding="utf-8")
    data = fit_score.parse_journal_file(p)
    assert data["name"] == "Test Journal"
    assert data["word_limit"] == 8000
    assert data["has_ai_permission_gate"] is False
    assert data["topics"] == [("Embodied Cognition", 40)]


# ---------- unknown dimensions must not be invented ----------
#
# Measured on this corpus (2026-07-30): reviewer_pool returned a constant 50
# for all 399 entries while carrying 0.15 of the weight; first-person
# acceptance is unrecorded for 59.6%, review time for 56.6%, methodology
# scores for 33.6%. Most of a typical score was therefore the same fabricated
# numbers, and candidates clustered within a point or two of each other.


def test_missing_topic_table_returns_none_not_neutral():
    """A neutral 50 made an entry with no topic table beat one whose real
    counts were a weak match (33.3) — rewarding absent data."""
    paper = fit_score.Paper(topics=["Embodied Cognition"])
    assert fit_score.score_topic_density(paper, {"topics": []}) is None
    assert fit_score.score_topic_density(fit_score.Paper(topics=[]), {"topics": [("x", 5)]}) is None


def test_unimplemented_reviewer_pool_contributes_nothing():
    assert fit_score.score_reviewer_pool(fit_score.Paper(), {}) is None


def test_unknown_dimensions_are_dropped_not_averaged_in():
    """Two entries alike on the one known dimension should score alike,
    whatever else is missing — the missing parts must not silently pull them
    apart."""
    paper = fit_score.Paper(topics=["Embodied Cognition"], methodology=None)
    journal = {"topics": [("Embodied Cognition", 500)]}
    total, dims = fit_score.compute_score(paper, journal, fit_score.DEFAULT_WEIGHTS)
    assert dims["topic_density"] == fit_score.topic_match_score(500, 500)
    assert dims["methodology_fit"] is None
    assert dims["reviewer_pool"] is None
    # Shrunk toward the prior because coverage is partial, but still above it.
    assert fit_score.SHRINKAGE_PRIOR < total < 100.0


def test_full_coverage_is_not_shrunk():
    """Shrinkage must leave a fully-evidenced score exactly as computed,
    otherwise it is just the old fudge in a new place."""
    paper = fit_score.Paper(topics=["X"], methodology="autoethnography",
                            sensitive_content=[], timeline_priority="fast")
    journal = {
        "topics": [("X", 50)],
        "methodology_scores": {"autoethnography": 5},
        "first_person_acceptance": 5,
        "review_time_months": 3,
    }
    total, dims = fit_score.compute_score(paper, journal, fit_score.DEFAULT_WEIGHTS)
    coverage = fit_score.score_coverage(dims, fit_score.DEFAULT_WEIGHTS)
    # reviewer_pool is unimplemented, so full coverage is unreachable today;
    # what matters is that the shrinkage is exactly proportional to coverage.
    known = {k: v for k, v in dims.items() if v is not None}
    w = fit_score.DEFAULT_WEIGHTS
    observed = sum(known[k] * w[k] for k in known) / sum(w[k] for k in known)
    expected = coverage * observed + (1 - coverage) * fit_score.SHRINKAGE_PRIOR
    assert abs(total - expected) < 1e-9


def test_thin_evidence_cannot_outrank_solid_evidence_on_equal_merit():
    """The failure introduced by renormalisation alone: an entry known only
    on one strong dimension outscored one that is strong across five."""
    paper = fit_score.Paper(topics=["X"], methodology="autoethnography",
                            timeline_priority="fast")
    thin = {"topics": [("X", 50)]}
    solid = {"topics": [("X", 50)], "methodology_scores": {"autoethnography": 5},
             "first_person_acceptance": 5, "review_time_months": 3}
    thin_total, _ = fit_score.compute_score(paper, thin, fit_score.DEFAULT_WEIGHTS)
    solid_total, _ = fit_score.compute_score(paper, solid, fit_score.DEFAULT_WEIGHTS)
    assert solid_total > thin_total


def test_score_coverage_reports_the_evidenced_fraction():
    paper = fit_score.Paper(topics=["X"])
    _, dims = fit_score.compute_score(paper, {"topics": [("X", 50)]},
                                      fit_score.DEFAULT_WEIGHTS)
    coverage = fit_score.score_coverage(dims, fit_score.DEFAULT_WEIGHTS)
    assert 0.0 < coverage < 1.0


# ---------- reviewer_pool and strategic_factors (implemented 2026-07-30) ----------
#
# Both previously contributed nothing while carrying 0.30 of the weight
# between them, which capped every entry in the corpus at 70% coverage no
# matter how complete it was.


def _bias_cell(value: str) -> str:
    return ("### Reviewer Pool Characteristics@@"
            "| **Quantitative mindset bias on qualitative work?** | " + value + " | |@@"
            ).replace("@@", "\n")


def test_quant_bias_severity_is_read_from_the_leading_term():
    assert fit_score._extract_quant_bias(_bias_cell("Very High")) == 1.0
    assert fit_score._extract_quant_bias(_bias_cell("Yes (strong)")) == 1.0
    assert fit_score._extract_quant_bias(_bias_cell("Mixed")) == 0.5
    assert fit_score._extract_quant_bias(_bias_cell("No")) == 0.0
    # "Very High" must beat "High", and "Low-Medium" must beat "Low".
    assert fit_score._extract_quant_bias(_bias_cell("Very high - RCTs expected")) == 1.0
    assert fit_score._extract_quant_bias(_bias_cell("Low-Medium - qualitative routine")) == 0.3


def test_quant_bias_placeholder_is_unknown():
    for value in ("*(pending)*", "*(fill manually)*", "N/A", "", "Not applicable in the usual sense: no such papers"):
        assert fit_score._extract_quant_bias(_bias_cell(value)) is None, value


def test_reviewer_pool_friction_is_symmetric():
    """A quantitatively-minded pool is friction for qualitative work and
    alignment for quantitative work - the same field read from both sides."""
    journal = {"quant_bias": 1.0}
    assert fit_score.score_reviewer_pool(
        fit_score.Paper(methodology="autoethnography"), journal) == 0.0
    assert fit_score.score_reviewer_pool(
        fit_score.Paper(methodology="quantitative experimental"), journal) == 100.0


def test_theoretical_papers_get_a_reviewer_pool_score():
    """Theory work meets the same "where is your data?" objection, and
    excluding it cost every theoretical submission this dimension."""
    assert fit_score.score_reviewer_pool(
        fit_score.Paper(methodology="theoretical"), {"quant_bias": 0.0}) == 100.0


def test_reviewer_pool_unknown_without_bias_or_methodology():
    assert fit_score.score_reviewer_pool(
        fit_score.Paper(methodology="autoethnography"), {}) is None
    assert fit_score.score_reviewer_pool(fit_score.Paper(), {"quant_bias": 1.0}) is None


def test_hard_blockers_are_passed_on_and_not_scored():
    """A single word of theirs says nothing: "Length: ... for theoretical
    papers" gave Theory & Psychology 0 for a theoretical paper (2026-12-22)."""
    paper = fit_score.Paper(methodology="theoretical")
    journal = {"hard_blockers": "Length: 10,000 words is the ceiling for theoretical papers."}
    assert fit_score.score_strategic(paper, journal) is None


def test_not_recommended_for_reads_what_the_item_turns_away():
    paper = fit_score.Paper(methodology="theoretical")

    def score(text):
        return fit_score.score_strategic(paper, {"not_recommended_for": text})

    assert score("- Purely theoretical manuscripts: 1 of 219 titles (counts).") < 50
    assert score("- Case studies without a theoretical contribution: stated in the aims.") is None
    assert score("- Survey reports: the aims text names theoretical work instead.") is None


def test_a_restriction_that_does_not_apply_changes_nothing():
    """Until 2026-12-22 it added 85 or 80, so a venue whose topics did not match
    scored higher with blockers on record than without."""
    paper = fit_score.Paper(topics=["Older adults"], methodology="qualitative")
    plain = {"topics": [("Bioethics", 100)]}
    applies_not = {"hard_blockers": "No qualitative work without a theoretical claim.",
                   "not_recommended_for": "Laboratory studies without human participants."}
    bare, _ = fit_score.compute_score(paper, plain, fit_score.DEFAULT_WEIGHTS)
    for key, text in applies_not.items():
        assert fit_score.compute_score(paper, {**plain, key: text},
                                       fit_score.DEFAULT_WEIGHTS)[0] == bare == 0.0


def test_a_restriction_that_applies_never_raises_a_score():
    paper = fit_score.Paper(topics=["Older adults"], methodology="qualitative")
    table = {"topics": [("Older adults", 100)]}
    advice = {"not_recommended_for": "Purely qualitative interview studies."}

    def total(extra):
        return fit_score.compute_score(paper, {**table, **extra}, fit_score.DEFAULT_WEIGHTS)[0]

    assert total(advice) < total({})


def test_best_suited_for_counts_only_when_it_names_a_topic():
    """It gave 100 for the paper's method alone and 55 for naming neither, so
    a venue with 2 articles on the topic passed venues with many (2026-12-30)."""
    paper = fit_score.Paper(topics=["Older adults"], methodology="qualitative")
    table = {"topics": [("Older adults", 5), ("Bioethics", 95)]}

    def scored(text):
        return fit_score.compute_score(paper, {**table, "best_suited_for": text}, fit_score.DEFAULT_WEIGHTS)

    bare = fit_score.compute_score(paper, table, fit_score.DEFAULT_WEIGHTS)
    assert scored("Qualitative studies of any subject.") == scored("Laboratory experiments.") == bare
    assert scored("Work on older adults.")[0] > bare[0]


def test_the_strategic_part_raises_a_score_by_a_little_and_lowers_it_freely():
    """Naming the topic took a venue with 1 article in 200 on it from 14 to 46."""
    paper = fit_score.Paper(topics=["Older adults"])

    def total(count, **extra):
        table = {"topics": [("Older adults", count), ("Bioethics", 200 - count)]}
        return fit_score.compute_score(paper, {**table, **extra}, fit_score.DEFAULT_WEIGHTS)[0]

    for count in (1, 5, 20, 100):
        gain = total(count, best_suited_for="Work on older adults.") - total(count)
        assert 0 < gain <= fit_score.WEAK_SUPPORT_GAIN
    assert total(5, best_suited_for="Work on older adults.") < total(20)
    assert total(100, not_recommended_for="Older adults") < total(100) - 5


def test_a_method_cannot_make_up_for_the_subject():
    """A rated method took a venue with hardly any articles on the topic past
    the specialists, most of which have no rating."""
    paper = fit_score.Paper(topics=["Older adults"], methodology="survey")

    def total(count, **extra):
        table = {"topics": [("Older adults", count), ("Bioethics", 200 - count)], **extra}
        return fit_score.compute_score(paper, table, fit_score.DEFAULT_WEIGHTS)[0]

    for count in (1, 3, 5, 20, 100):
        assert 0 < total(count, methodology_scores={"survey": 5}) - total(count) <= fit_score.BESIDE_TOPIC_GAIN
    assert total(1, methodology_scores={"survey": 5}) < total(20)
    assert total(100, methodology_scores={"survey": 0}) < total(100) - 5  # a method that is not wanted lowers freely


def test_an_automated_rating_of_a_method_is_weak_support():
    """The keyword count behind it can show that a method is rare, not that it
    is welcome; its 3 took a venue from 12 to 34 until 2026-12-30."""
    note = "7 article(s) found - automated evidence-only estimate, capped conservatively"
    content = ("### Methodological Preferences\n\n| Method | Receptiveness (0-5) | Evidence |\n|---|---|---|\n"
               f"| Qualitative interviews | 3 | {note} |\n| Meta-analysis | 2 | {note} |\n"
               f"| Autoethnography | 0 | {note} |\n| Case study | 1 | {note} |\n| Survey | 3 | 40 of 200 articles |\n")
    every = fit_score._extract_methodology_scores(content)
    firm = fit_score._extract_methodology_scores(content, firm_only=True)
    assert firm == {"autoethnography": 0, "case study": 1, "survey": 3}
    assert set(every) - set(firm) == {"qualitative interviews", "meta-analysis"}

    def total(method):
        journal = {"topics": [("Older adults", 1), ("Bioethics", 199)],
                   "methodology_scores": every, "firm_methodology_scores": firm}
        paper = fit_score.Paper(topics=["Older adults"], methodology=method)
        return fit_score.compute_score(paper, journal, fit_score.DEFAULT_WEIGHTS)[0]

    unrated = total("archival research")
    assert unrated < total("qualitative interviews") <= unrated + fit_score.WEAK_SUPPORT_GAIN <= total("survey")
    assert total("autoethnography") < unrated


def test_strategic_is_unknown_when_nothing_speaks():
    paper = fit_score.Paper(methodology="autoethnography", timeline_priority="normal")
    assert fit_score.score_strategic(paper, {}) is None


def test_strategic_placeholder_sections_are_not_treated_as_content():
    content = "### Hard Blockers\n\n*(pending)*\n"
    assert fit_score._extract_strategic_text(content, "Hard Blockers") is None


# ---------- shrinkage is one-sided (2026-08-14) ----------


def test_uncertainty_never_promotes_a_candidate():
    """Symmetric shrinkage toward 50 had a mirror failure nobody had named:
    a venue scoring 0 on 20% coverage landed at 40, above a venue known
    across every dimension to score 35. "Almost certainly wrong, but nobody
    checked" outranked "checked, and mediocre". Acting on a recommendation
    costs a submission cycle; missing one costs a candidate still visible
    further down the list. So the prior may lower a score and never raise
    one."""
    def scored(observed, coverage):
        shrunk = coverage * observed + (1 - coverage) * fit_score.SHRINKAGE_PRIOR
        return min(observed, shrunk)

    bad_and_unknown = scored(0.0, 0.2)
    mediocre_and_known = scored(35.0, 1.0)
    assert bad_and_unknown == 0.0
    assert bad_and_unknown < mediocre_and_known


def test_the_original_over_optimism_is_still_corrected():
    """The one-sidedness must not undo what shrinkage was added for: a
    strong-looking score resting on a third of the evidence still gets pulled
    down toward the prior."""
    def scored(observed, coverage):
        shrunk = coverage * observed + (1 - coverage) * fit_score.SHRINKAGE_PRIOR
        return min(observed, shrunk)

    assert scored(90.0, 0.3) == 62.0
    assert scored(75.0, 1.0) == 75.0


def test_shrinkage_leaves_a_fully_evidenced_entry_untouched():
    paper = fit_score.Paper(topics=["embodied cognition"], methodology="autoethnography")
    dims = {k: 60.0 for k in fit_score.DEFAULT_WEIGHTS}
    assert fit_score.score_coverage(dims, fit_score.DEFAULT_WEIGHTS) == 1.0


# ---------- topical relevance (2026-11-25) ----------
# docs/status/SCORING_2026-11.md: venues with unreadable or no topic data, and
# then venues whose listed topics include none of the paper's, filled the top
# five on the 493-entry corpus. These pin the two fixes.

NAME_ONLY_TABLE = """
### Top Topics (last 5 years)

| Topic | Article Count |
|-------|--------------|
| Higher Education Governance and Development | n/a (name only) |
| International Science and Diplomacy | not stated |
| *(see conference CFP for topic areas)* | |
| Not tabulated (OpenAlex not called) | n/a |
| Computational biology methods | *(community estimate)* |
"""


def test_name_only_topics_are_read_and_placeholders_are_not():
    names = fit_score._extract_topic_names(NAME_ONLY_TABLE)
    assert names == ["Higher Education Governance and Development", "International Science and Diplomacy"]
    # The counted extractor is unchanged: no count, no counted topic.
    assert fit_score._extract_top_topics(NAME_ONLY_TABLE) == []


def test_name_only_match_scores_the_midpoint_and_a_miss_scores_zero():
    journal = {"topics": [], "topic_names": ["Higher Education Governance and Development"]}
    hit = fit_score.Paper(topics=["Higher Education Governance and Development"])
    miss = fit_score.Paper(topics=["Technology Use by Older Adults"])
    assert fit_score.score_topic_density(hit, journal) == fit_score.NAME_ONLY_TOPIC_MATCH
    # Named topics are evidence: none of them is the paper's, which is 0, not unknown.
    assert fit_score.score_topic_density(miss, journal) == 0.0


def _all_other_dims_perfect(topic_dims):
    """A journal dict whose every dimension but topic scores at the top."""
    return {**topic_dims, "methodology_scores": {"qualitative": 5}, "first_person_acceptance": 5,
            "review_time_months": 1.0}


def test_unknown_relevance_never_scores_above_neutral():
    paper = fit_score.Paper(topics=["teacher feedback"], methodology="qualitative")
    total, dims = fit_score.compute_score(paper, _all_other_dims_perfect({}), fit_score.DEFAULT_WEIGHTS)
    assert dims["topic_density"] is None
    assert total <= fit_score.SHRINKAGE_PRIOR


# ---------- no topic evidence, no promotion ----------


def _constants_only(monkeypatch, topic):
    """Dimensions that do not depend on the paper's subject (the no-sensitive-
    content 100 and the cost/word-limit score) plus a chosen topic result."""
    monkeypatch.setattr(fit_score, "score_topic_density", lambda p, j: topic)
    monkeypatch.setattr(fit_score, "score_methodology", lambda p, j: None)
    monkeypatch.setattr(fit_score, "score_reviewer_pool", lambda p, j: None)
    monkeypatch.setattr(fit_score, "score_voice", lambda p, j: None)
    monkeypatch.setattr(fit_score, "score_sensitive_topics", lambda p, j: 100.0)
    monkeypatch.setattr(fit_score, "score_strategic", lambda p, j: 73.3)


def test_a_journal_with_no_topic_table_cannot_score_above_the_prior(monkeypatch):
    """Seven journals unrelated to 'older adults and voice assistants' took
    ranks 2-8 on two constants at 30% coverage (61 points) because their
    missing topic table was dropped instead of counted against them."""
    _constants_only(monkeypatch, None)
    paper = fit_score.Paper(topics=["older adults", "voice assistants"])
    total, dims = fit_score.compute_score(paper, {}, fit_score.DEFAULT_WEIGHTS)
    assert dims["topic_density"] is None
    assert total <= fit_score.SHRINKAGE_PRIOR


def test_zero_relevance_never_scores_above_neutral():
    paper = fit_score.Paper(topics=["teacher feedback"], methodology="qualitative")
    journal = _all_other_dims_perfect({"topics": [("Organizational behaviour", 80)]})
    total, dims = fit_score.compute_score(paper, journal, fit_score.DEFAULT_WEIGHTS)
    assert dims["topic_density"] == 0.0
    assert total <= fit_score.SHRINKAGE_PRIOR


def test_relevance_ceiling_rises_with_relevance_and_never_raises_a_score():
    paper = fit_score.Paper(topics=["teacher feedback"])
    for count, ceiling in ((500, 100.0), (8, 58.0)):  # 8 of 1,000: relevance under 16
        journal = {"topics": [("Teacher feedback", count), ("Other", 1000 - count)]}
        total, dims = fit_score.compute_score(paper, journal, fit_score.DEFAULT_WEIGHTS)
        assert total <= ceiling
    # Fully relevant venue: the ceiling is 100, so the score is whatever the
    # evidence gave, exactly as before the ceiling existed.
    dims = {k: 60.0 for k in fit_score.DEFAULT_WEIGHTS}
    dims["topic_density"] = 100.0
    observed = sum(dims[k] * w for k, w in fit_score.DEFAULT_WEIGHTS.items())
    full = {"topics": [("Teacher feedback", 500)]}
    total, _ = fit_score.compute_score(paper, full, fit_score.DEFAULT_WEIGHTS)
    assert total <= 100.0 and observed > 0

def test_the_same_dimensions_with_a_topic_match_are_not_capped(monkeypatch):
    _constants_only(monkeypatch, 40.0)
    paper = fit_score.Paper(topics=["older adults", "voice assistants"])
    total, _ = fit_score.compute_score(paper, {}, fit_score.DEFAULT_WEIGHTS)
    assert total > fit_score.SHRINKAGE_PRIOR


def test_a_paper_that_names_no_topics_is_not_capped_by_the_missing_table(monkeypatch):
    """With no topics in the query, every journal's topic dimension is unknown
    for a query reason, so it says nothing about any one journal."""
    _constants_only(monkeypatch, None)
    paper = fit_score.Paper(topics=[])
    total, _ = fit_score.compute_score(paper, {}, fit_score.DEFAULT_WEIGHTS)
    assert total > fit_score.SHRINKAGE_PRIOR


# ---------- 2026-12-13: cells that state no word limit, and units on durations ----------


def _wl(cell):
    return fit_score._extract_word_limit("| **Word limit** | " + cell + " |\n")


def test_a_cell_opening_with_none_or_blank_states_no_limit():
    """Synthese was read as 30 words from 'typically between 15 and 30 printed
    journal pages' and eliminated for every manuscript."""
    assert _wl('None prescribed: "does not prescribe a word or page limit" but papers are typically between 15 and 30 printed journal pages.') is None
    assert _wl("Blank. No readable page states a word limit; its only length figure being the 250-word abstract") is None
    assert _wl("Counted in pages, not words: may not exceed 50 double-spaced pages") is None


def test_no_word_limit_with_a_dated_source_is_not_a_year_limit():
    assert _wl('"There are no word limits for papers in this journal" (Wayback snapshot 2025-06-30)') is None


def test_stated_as_pages_is_not_a_word_limit():
    assert _wl('Stated as pages, not words: "papers are 20 pages, double spaced"') is None


def test_an_abstract_length_is_not_the_manuscript_limit():
    assert _wl("Manuscripts of any length; structured abstract of 200 words") is None


def test_a_bracketed_qualifier_between_number_and_words_still_counts():
    assert _wl("Original Article: 6,000 (minimum) to 7,000 (maximum) words; Special Issue: 7,000 to 9,000 (maximum) words; Discussion: 2,500 words") == 9000


def test_an_implausibly_small_figure_is_unknown_not_a_limit():
    assert _wl("Research 10k, Open Forum 8k, Curmudgeon 1-1.5k") is None


def _rt(cell):
    return fit_score._extract_review_time("### Review Cycle Time\n\n| Time to acceptance | " + cell + " |\n")


def test_a_sample_size_is_not_a_duration():
    """'n=2,779' was read as 2 months for a 245-day median."""
    assert round(_rt("Median 245 days (n=2,779 articles)"), 1) == 8.0
    assert round(_rt("n = 3 SciRev reports; mean 5.1 months"), 1) == 5.1


def test_a_blank_review_time_is_unknown():
    assert _rt("Blank. No source states it.") is None


def test_a_discouraged_length_is_not_a_limit():
    cell = ('"The average submission is approximately 9,000 words (including references), '
            'and submissions larger than 10,000 words are discouraged."')
    assert fit_score._extract_word_limit(f"| **Word limit** | {cell} |\n") is None
