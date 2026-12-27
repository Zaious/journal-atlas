"""What the site says about AI where an entry records no limit on AI text."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ai_notice  # noqa: E402
import fit_score  # noqa: E402

LINK = " ([source](https://example.org/authors), read 2026-12-24)"


def notice(summary, has="", venue_type="Journal"):
    return ai_notice.notice(f"# X\n\n| **Venue type** | {venue_type} |\n\n### AI Policy\n\n| **Has journal-specific AI policy?** | {has} |\n| **Summary** | {summary} |\n")


@pytest.mark.parametrize("summary, by", [
    ("Journal rule: a statement on any AI writing help is required, and authors who used none must say so", "journal"),
    ("Journal guidelines: document any use of a large language model in the Methods section", "journal"),
    ("AI Use Declaration required on the title page", "cited"),
    ("A declaration section is required for any paper in which generative AI was used in preparing the manuscript", "cited"),
    ("Publisher-wide (Wiley): authors must disclose AI use when submitting", "publisher"),
    ("This is an APA-wide policy (not X-specific): AI may be used for drafting but must be disclosed in the Method section", "publisher"),
    ("Journal rule: if AI was used in the writing, the Methods section must say which tool was used. Publisher-wide (Sage): AI use must be disclosed", "journal"),
    ("LLMs may not be listed as authors, use in manuscript writing must be disclosed, and text polishing needs no disclosure", "cited"),
])
def test_a_duty_to_disclose_names_whose_rule_it_is(summary, by):
    assert notice(summary) == {"kind": "disclose", "by": by}


def test_a_conference_has_its_own_word():
    assert notice("Conference rule for 2027: any use of generative AI must be disclosed", venue_type="Conference") == {"kind": "disclose", "by": "conference"}


@pytest.mark.parametrize("summary", [
    "Any use of generative AI that forms part of the research methodology or experimental analysis must be documented. The call sets no rule for AI help with the writing itself",
    "AI use in the research must be disclosed in Materials and Methods; AI software may not be listed as authors",
    "Publisher-wide (ACM): AI help with writing no longer needs disclosure; AI used in the research itself must be described in detail in the methods section",
    "AI is welcome in preparing the manuscript. No disclosure is asked for in this text",
    "AI cannot be an author. Reviewers must disclose their own use of AI",
    "The page states no mandatory disclosure statement on AI",
    "Authors should default to general academic norms (disclose AI-assisted writing)",
    "*(pending)*",
])
def test_what_is_not_a_duty_on_the_writing_gets_no_notice(summary):
    assert notice(summary) is None


def test_silence_needs_pages_that_were_read():
    assert notice("Journal pages silent; no rule for authors was found" + LINK, "The author guidelines read do not mention AI" + LINK) == {"kind": "silent"}
    assert notice("*(pending)*", "The author guidelines read do not mention AI" + LINK) == {"kind": "silent"}
    assert notice("*(pending)*", "The author guidelines do not mention AI") is None
    assert notice("Not verified in full: the guidelines do not mention AI, but a template could not be opened" + LINK) is None
    assert notice("Publisher-wide (Springer Nature): AI may support judgement" + LINK, "The editorial page does not mention AI" + LINK) is None


def test_the_row_on_writing_answers_last_and_only_in_fixed_phrases():
    def entry(phrase, summary="AI cannot be an author" + LINK, leniency="*(pending)*"):
        return f"# X\n\n### AI Policy\n\n| **Leniency (1-5)** | {leniency} |\n| **Summary** | {summary} |\n| **AI help with writing** | {phrase}{LINK} |\n\n## Y\n"
    for phrase, (kind, by) in ai_notice.ROW.items():
        assert ai_notice.notice(entry(phrase)) == {"kind": kind, "by": by}
    allowed = "Allowed; the rule asks for no disclosure"
    assert ai_notice.notice(entry(allowed, "Authors must disclose any use of AI in the manuscript" + LINK))["kind"] == "disclose"
    assert ai_notice.notice(entry(allowed, leniency="1")) is None
    with pytest.raises(ValueError):
        ai_notice.notice(entry("Probably fine"))


def test_a_row_never_contradicts_the_rest_of_its_entry():
    for p in fit_score.entry_files(fit_score.JOURNALS_ROOT):
        t = p.read_text(encoding="utf-8")
        row = ai_notice.writing_row(fit_score._extract_subsection(t, "AI Policy") or "")
        assert row is None or ai_notice.notice(t) == row, p.stem


def test_the_corpus():
    found = {p.stem: (fit_score._extract_ai_text_rule(t), ai_notice.notice(t)) for p in fit_score.entry_files(fit_score.JOURNALS_ROOT) for t in [p.read_text(encoding="utf-8")]}
    assert not [slug for slug, (limit, said) in found.items() if limit and said], "a limit on AI text comes first"
    for slug, said in {"ecai": "authorship_research", "aamas": "polishing", "neurips": "allowed", "acm-chi": "no_disclosure", "taiwan-journal-of-sociology-of-education": "unread", "ecir": "two_rules"}.items():
        assert found[slug] == (None, {"kind": "unknown" if said in ("unread", "two_rules") else "writing", "by": said}), slug
    assert not [slug for slug, answers in found.items() if answers == (None, None)], "every entry answers something, if only why the rule is not known"
    for slug in ("neuroscience-and-biobehavioral-reviews", "journal-of-communication", "npj-digital-medicine", "immunity"):
        assert found[slug][1]["kind"] == "disclose", slug
    assert found["dialectica"][1] == {"kind": "not_a_target"} == found["mental-health-weekly"][1]
    kinds = [said["kind"] for _, said in found.values() if said]
    assert kinds.count("disclose") > 450 and kinds.count("silent") > 30


# ---------- the words the answer rests on ----------

def entry(summary, leniency="3", gate="No"):
    return ("# X\n\n### AI Policy\n\n| Aspect | Detail |\n|---|---|\n| **Has journal-specific AI policy?** | Yes |\n"
            f"| **Explicit permission gate?** | {gate} |\n| **Leniency (1-5)** | {leniency} |\n| **Summary** | {summary} |\n\n### Preprint Policy\n")


LONG = "Authors must state whether and how generative AI was used, with the tool, its version and the purpose. " * 4


def test_a_ban_that_stands_late_in_a_long_summary_is_the_part_that_is_shown():
    ban = "Publisher-wide (Example): generative AI may not be used to draft any part of the manuscript, not even a first draft"
    words = ai_notice.supporting_words(entry(f"{LONG}{ban} ([source](https://example.org/ai), read 2026-12-22)"))
    assert words == f"\u2026 {ban}"
    assert ai_notice.supporting_text(entry(f"{LONG}{ban} ([source](https://example.org/ai), read 2026-12-22)"))["text"].endswith("read 2026-12-22)")


def test_a_short_summary_is_given_whole():
    text = "AI must not generate text; language polishing is allowed and must be disclosed"
    assert ai_notice.supporting_words(entry(text)) == text


def test_what_an_entry_says_about_itself_is_not_the_support():
    rule = "Not allowed: AI writing a first draft of a manuscript or any section."
    words = ai_notice.supporting_words(entry(f"{LONG}{rule} Correction to the previous version: it rated leniency 3; the policy also forbids AI drafting", "2"))
    assert rule in words and "previous version" not in words


def test_every_ban_in_the_repository_shows_its_rule_and_never_changes_the_words():
    missing, changed = [], []
    for path in fit_score.entry_files(fit_score.JOURNALS_ROOT):
        content = path.read_text(encoding="utf-8")
        rule, said = fit_score._extract_ai_text_rule(content), ai_notice.notice(content)
        test = ai_notice._carries(rule, said)
        if not test:
            continue
        found = ai_notice.supporting_text(content)
        if not found or not test(fit_score._drop_source_notes(found["text"])):
            missing.append(path.stem)
        elif found["text"] not in content:
            changed.append(path.stem)
    assert not missing, "the card gives an answer on AI without the words it rests on"
    assert not changed, "the words on the card are not the entry's"
