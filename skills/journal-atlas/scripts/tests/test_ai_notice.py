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


def test_the_corpus():
    found = {p.stem: (fit_score._extract_ai_text_rule(t), ai_notice.notice(t)) for p in fit_score.entry_files(fit_score.JOURNALS_ROOT) for t in [p.read_text(encoding="utf-8")]}
    assert not [slug for slug, (limit, said) in found.items() if limit and said], "a limit on AI text comes first"
    for slug in ("ecai", "aamas", "neurips", "acm-chi", "mis-quarterly", "management-science"):
        assert found[slug] == (None, None), slug
    for slug in ("neuroscience-and-biobehavioral-reviews", "journal-of-communication", "npj-digital-medicine", "immunity"):
        assert found[slug][1]["kind"] == "disclose", slug
    assert found["dialectica"][1] == {"kind": "not_a_target"} == found["mental-health-weekly"][1]
    kinds = [said["kind"] for _, said in found.values() if said]
    assert kinds.count("disclose") > 450 and kinds.count("silent") > 30
