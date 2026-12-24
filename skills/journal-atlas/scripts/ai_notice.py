#!/usr/bin/env python3
"""
ai_notice.py - What an entry says about AI where it states no limit on AI text.

fit_score.py reads three limits from an entry ("banned", "editing_only",
"limited"); the scorer and the filters go by those alone. This module sorts the
entries without one, for display only. No answer here is a permission:

    {"kind": "disclose", "by": ...}  authors must disclose AI use in the writing.
        `by` is "journal" or "conference" (its own rule), "publisher" (a rule
        for all its journals) or "cited" (the entry does not say which)
    {"kind": "silent"}      somebody read the venue's pages; they do not mention AI
    {"kind": "not_a_target"}  the venue has ceased or takes no manuscripts
    {"kind": "writing", "by": ...}  what the rule says of AI help with writing, or
        which other subjects it keeps to: see ROW
    {"kind": "unknown", "by": ...}  why the rule cannot be told
    None                    none of these can be told from the entry

The last two are never worked out from prose. Whoever read the rule writes the
answer in a row "AI help with writing" of the AI Policy table, opening with one
of the phrases in ROW and followed by the source.

    python scripts/ai_notice.py            # how many entries get each answer
    python scripts/ai_notice.py synthese   # one entry, with the words it rests on

License: MIT
"""
from __future__ import annotations

import collections
import re
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_score  # noqa: E402

_AI = r"(?:\bAI\b|\bGenAI\b|\bAIGC\b|artificial intelligence|\bgenerative\b|\bLLMs?\b|language models?|ChatGPT)"
_TELL = r"(?:disclos\w+|declar(?:e|es|ed|ation|ations)|acknowledged?|documented?|described?|reported?|stated?|noted|identified|marked|attest)"
_MUST = r"(?:must|should|shall|ha(?:s|ve) to|(?:is|are) to|needs? to|(?:is |are )?required to|requires?|(?:is |are )?expected to|asks?(?: for)?|wants?)"
# A duty to tell: "must be disclosed", "are asked to declare", "a declaration is required", "allowed with disclosure".
_DUTY = re.compile(
    rf"\b{_MUST}\b(?! not\b)(?:(?!\bnot\b)[^.;]){{0,170}}?\b{_TELL}\b|"
    r"\b(?:disclosure|declaration|statement)s?\b[^.;]{0,90}\b(?:is|are) (?:required|mandatory|needed)\b|"
    r"\b(?:mandatory|required) (?:AI )?(?:disclosure|declaration)|\b(?:disclosure|declaration)s? (?:is |are )?(?:required|mandatory)\b|"
    r"\b(?:allowed|permitted|accepted|acceptable|used?)\b[^.;]{0,90}\b(?:with|if|when|provided|on condition of)\b[^.;]{0,40}\b(?:disclos\w+|declar(?:ed|ation))\b|"
    r"\b(?:is|are) (?:to be )?(?:disclosed|declared|documented)\b|"
    r"\b(?:authors|they) (?:must |should )?(?:disclose|declare|document|acknowledge)\b|"
    r"^\W*(?:disclose|declare|document)\b|^\W*disclosure of (?:any )?AI use\b|: (?:disclose|declare|document)\b|"
    r"\bauthors state whether\b|\b(?:is|are) (?:described|identified|stated) (?:in|at)\b|\bif the use is described\b|\bcarr(?:y|ies) a declaration\b|"
    r"\b(?:must|should) (?:have|include|contain|carry)\b[^.;]{0,60}\b(?:statement|declaration|section)\b|"
    r"\b(?:must|asks? authors to|have to) say\b[^.;]{0,60}\b(?:which|whether|what|how)\b|\b(?:statement|cover letter) names\b|\bAI use are asked for\b|"
    r"\bdisclosure goes in\b|\bdisclosure model\b|\bdisclosure names\b|\bfull disclosure of\b|\bAI Use Declaration\b", re.IGNORECASE)
# "Papers that do not disclose their use of AI may be desk-rejected" is a duty in other words.
_PENALTY = re.compile(r"\b(?:do(?:es)? not disclos\w+|not disclosing|failure to disclose)\b[^.;]{0,90}\breject", re.IGNORECASE)
# What needs no word. Taken out first, so that "need not be declared" is not read as a duty.
_NO_DUTY = re.compile(
    r"\b(?:need|needs|do|does|is|are|must|should|may|can)(?: not|n't)\b[^.;:,]{0,60}?\b(?:disclos\w+|declar\w+|documented|acknowledged|reported|stated|need\b[^.;]{0,30}|required?)|"
    r"\b(?:needs?|requires?|asks? for|with) no [^.;]{0,25}(?:disclosure|declaration|statement|report)|"
    r"\bno (?:longer needs? |mandatory |required |separate )?(?:disclosure|declaration|statement)\b(?: of [^.;,)]{0,60})?(?: (?:is |are )?(?:needed|required|necessary|asked for))?|\bno longer (?:needs?|requires?) [^.;]{0,20}disclosure|"
    r"\b(?:exempt|free) from [^.;]{0,30}(?:disclosure|declaration)|\bwithout (?:any )?(?:disclosure|declaration)", re.IGNORECASE)
# A duty that is about the research, or about pictures, and says nothing of the writing.
_OTHER_USE = re.compile(
    r"\bresearch\b|\bmethodology\b|experimental|\bimplementing the method\b|part of the method|core method|\bhypothes[ei]s\b|"
    r"data (?:collection|analysis|work)|(?:collect\w*|analys\w+)\b[^.;]{0,20}\bdata\b|\bimages?\b|\bfigures?\b|\bcaptions?\b|visual|\bvideos?\b|\bcode\b|\bartwork\b", re.IGNORECASE)
# Words that bring the writing back in. "Disclosed in the text" and "in the manuscript" only say where.
_WRITING = re.compile(
    r"\b(?:re)?writ(?:e|ing|ten)\b|\bdraft\w*|(?<!in the )(?<!in the main )\btexts?\b|\bediting\b|\bedit\b|\btranslat\w+|\bcontent\b|\blanguage (?:help|editing|polish\w*)|"
    r"\bprepar(?:e|ing|ation)\b|\b(?:develop\w*|creat\w+|produc\w+|contribut\w+|shaped|part|portion)\b[^.;]{0,25}\b(?:manuscript|paper|article|work)\b|"
    r"\bevery (?:paper|submission|manuscript)\b|\b(?:any|all) (?:use of (?:any |generative )?(?:AI|LLMs?)(?: tools?)?|(?:generative )?(?:AI|LLM) use)\b(?! (?:that|in the research|in research(?! or)|for research|in a project's methodology))|"
    r"\bbibliograph\w+|\bliterature (?:summar\w+|compilation|synthesis)", re.IGNORECASE)
# What reviewers and editors may do. "Disclose to the editors any use" is about the authors.
_NOT_THE_AUTHORS = re.compile(
    r"(?<!to )(?<!to the )(?<!to their )(?<!inform )(?<!authors/)(?<!reviewers/)\b(?:reviewers?|(?:guest )?editors?)\b[^.;]{0,25}\b(?:must|may|should|can|cannot|are|is|use)\b|to prepare reviews|review reports?|general academic norms|\ballowed only when\b|\bso scored\b|\bleniency is set\b", re.IGNORECASE)
_PUBLISHER = re.compile(
    r"publisher|publishing group|(?<!society)-wide\b|group's general policy|common to all|not \S+-specific|\b(?:Springer(?: Nature)?|Elsevier|Wiley|SAGE|Taylor & Francis|T&F|OUP|Oxford University Press|CUP|Cambridge(?: University Press)?|"
    r"APA|Frontiers|MDPI|PLOS|Brill|De Gruyter|Emerald|IGI Global|INFORMS|ACM|IEEE|JMIR|Nature Portfolio|Cell Press|IOS Press|Duke University Press)(?:'s)? "
    r"(?:\w+[- ]){0,4}?(?:polic(?:y|ies)|rules?|framework|guid\w+|standard|text|statement|page)", re.IGNORECASE)
_VENUE = re.compile(
    r"\b(?:the |this )?(?:journal|conference|venue|workshop)(?:'s|s')? (?:own |present |current )?(?:\w+ ){0,2}?(?:rules?|polic(?:y|ies)|guid\w+|instructions|page|call|requires?|asks?|wants)\b|"
    r"\b(?:journal|conference|venue)(?:-level|'s own)\b|\b(?:Journal|Conference)(?: level)?:|\b(?:the|this) (?:guide|guidelines|instructions|call)\b (?:say|ask|require|carr|state)|\bAuthor guidelines\b", re.IGNORECASE)
# Plainly the venue's own, whatever else the sentence names: "NordiCHI 2026 guidelines, stricter than ACM today".
_OWN = re.compile(r"\bstricter than\b|^(?:Journal's own|Journal rule|Conference rule|Journal-specific)\b|\((?:journal|conference)-specific\b")
_SILENT = re.compile(
    r"\b(?:journal|venue|conference)(?:'s)? pages? (?:is |are )?silent\b|"
    r"\b(?:do|does) not mention (?:AI\b|artificial intelligence|generative AI)|\bpages? read (?:state|give|carry|have|has)s? no (?:AI )?rule|\bhas no AI rule\b|\bsilent on AI\b|\bnone mention AI\b|\bneither mentions AI\b|\bdo not mention any AI\b", re.IGNORECASE)
_NOT_READ = re.compile(
    r"not verified|could not be (?:read|opened|fetched|retrieved|checked|verified|accessed)|did not open|returned? (?:HTTP|40\d)|\b40[1-3]\b|not (?:been )?read\b|"
    r"extrapolat|inferred|presumed|WebSearch summary|search summary", re.IGNORECASE)
_LINK = re.compile(r"https?://")
# The phrases that open the row "AI help with writing". An entry says "allowed" only where the rule itself says so.
ROW = {
    "No disclosure needed; use in the research itself must be described": ("writing", "no_disclosure"),
    "Allowed; the rule asks for no disclosure": ("writing", "allowed"),
    "Polishing allowed; the rule does not mention drafting": ("writing", "polishing"),
    "Not covered; the rule is about use in the research": ("writing", "research"),
    "Not covered; the rule is about authorship": ("writing", "authorship"),
    "Not covered; the rule is about authorship and use in the research": ("writing", "authorship_research"),
    "Not covered; the rule is about one short article type": ("writing", "short_type"),
    "Not known; the site refuses automated reading": ("unknown", "refused"),
    "Not known; part of the rules could not be read": ("unknown", "unread"),
    "Not known; the rule is not published yet": ("unknown", "unpublished"),
    "Not known; two publishers' rules apply and they differ": ("unknown", "two_rules"),
}


def _segments(text: str) -> list[tuple[Optional[str], str]]:
    """The clauses of a cell, each with whose rule the sentences before it name.
    "Publisher-wide (X): a; b" and "Journal rule: c" hold until the next name."""
    whose, out = None, []
    for clause in re.split(r"(?<=[.;])(?<!e\.g\.)(?<!i\.e\.)(?<!incl\.)\s+", text):
        publisher, venue = _PUBLISHER.search(clause), _VENUE.search(clause)
        if _OWN.search(clause):
            whose = "venue"
        elif publisher and venue:
            # "The journal's guidelines carry the publisher's text" is the publisher's rule. Two rules in one clause are nobody's.
            whose = "publisher" if re.search(r"publisher'?s? (?:\w+ ){0,2}text|publisher(?:'s|-wide|-level)|-wide|common to all|follows?|bind|central", clause, re.IGNORECASE) else "cited"
        elif publisher or venue:
            whose = "publisher" if publisher else "venue"
        elif re.search(r"\b(?:society|association)\b", clause, re.IGNORECASE):
            whose = "cited"
        out.append((whose, clause))
    return out


def disclosure(text: str) -> list[tuple[str, str]]:
    """(whose rule, clause) for every clause that asks authors to disclose AI in the writing."""
    found = []
    for whose, clause in _segments(text):
        if _NOT_THE_AUTHORS.search(clause):
            continue
        duty = _NO_DUTY.sub(" ", clause)
        if not (_DUTY.search(duty) or _PENALTY.search(clause)) or (_OTHER_USE.search(duty) and not _WRITING.search(duty)):
            continue
        if not re.search(_AI + r"|\b(?:its|their|such|this|the|any) use\b|\buse (?:of (?:one|it|them)|that)\b|\bmodel was used\b|\btools?\b|\bdisclos|\bdeclar", duty, re.IGNORECASE):
            continue
        found.append((whose or "cited", clause))
    return found


def writing_row(section: str) -> Optional[dict]:
    """The answer in the row "AI help with writing", or None without one. A phrase
    that is not in ROW is an error in the entry, never a guess."""
    cell = fit_score.table_cell(section, r"AI help with writing")
    if not cell:
        return None
    phrase = cell.split(" (")[0].strip()
    if phrase not in ROW:
        raise ValueError(f'"AI help with writing" opens with "{phrase}", which ai_notice.ROW does not list')
    kind, by = ROW[phrase]
    return {"kind": kind, "by": by}


def notice(content: str, evidence: Optional[list] = None) -> Optional[dict]:
    """The answer for one entry; see the top of this file. An entry with a limit
    on AI text has no notice: that limit is what the site shows. A duty to disclose comes before the row
    "AI help with writing", so a row can never hide one."""
    if fit_score._extract_ai_text_rule(content):
        return None
    section = fit_score._extract_subsection(content, "AI Policy") or ""
    summary = fit_score.table_cell(section, r"Summary\b") or ""
    has = fit_score.table_cell(section, r"Has journal-specific AI policy") or ""
    if fit_score.publication_status(content)[0] in fit_score.NOT_A_TARGET or re.match(r"not applicable\b", summary, re.IGNORECASE):
        return {"kind": "not_a_target"}
    if fit_score._detect_ai_permission_gate(content):
        return None
    summary = re.split(r"\bOlder copy\b", summary)[0]
    gate = fit_score.table_cell(section, r"Explicit permission") or ""
    duties = disclosure(summary) or disclosure(has) or disclosure(gate)
    if duties:
        if evidence is not None:
            evidence.extend(duties)
        named = {whose for whose, _ in duties}
        own = "conference" if re.search(r"conference|workshop", fit_score.table_cell(content, r"Venue type") or "", re.IGNORECASE) else "journal"
        return {"kind": "disclose", "by": own if "venue" in named else "publisher" if named == {"publisher"} else "cited"}
    said = has + " " + summary
    if _SILENT.search(said) and _LINK.search(section) and not _NOT_READ.search(said) and not re.search(r"publisher-wide \(", said, re.IGNORECASE):
        if evidence is not None:
            evidence.append(("silent", _SILENT.search(said).group()))
        return {"kind": "silent"}
    return writing_row(section)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    paths = fit_score.entry_files(fit_score.JOURNALS_ROOT)
    wanted = set(sys.argv[1:])
    if wanted:
        for path in paths:
            if path.stem in wanted:
                evidence: list = []
                content = path.read_text(encoding="utf-8")
                print(path.stem, fit_score._extract_ai_text_rule(content), notice(content, evidence))
                for whose, clause in evidence:
                    print(f"  [{whose}] {clause}")
        return 0
    counts = collections.Counter()
    for path in paths:
        content = path.read_text(encoding="utf-8")
        found = notice(content) or {}
        counts[fit_score._extract_ai_text_rule(content) or " ".join(found.values()) or "no verdict"] += 1
    for name, n in counts.most_common():
        print(f"{n:4} {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
