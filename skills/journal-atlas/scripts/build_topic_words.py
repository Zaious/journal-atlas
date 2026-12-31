#!/usr/bin/env python3
"""
build_topic_words.py - Build references/topic_words.json, which lets the scorer
understand ordinary topic words.

Entries name topics the way OpenAlex does ("Embodied and Extended Cognition"),
and people write "embodied cognition". For every OpenAlex topic named in a Top
Topics table the file keeps the keywords OpenAlex publishes for it, so that
fit_score.expand_topics() can find the topic behind a word. On the website
a language model picks topic names first; this file is for the words it leaves.

Usage (needs the network, no key):
    python skills/journal-atlas/scripts/build_topic_words.py
    python skills/journal-atlas/scripts/build_topic_words.py topics.json   # a saved list, when
                                                 # OpenAlex answers 429 (too many requests)

Run it after adding entries; tests/test_topic_words.py fails when a topic of the
corpus is missing from the file, or the file has one the corpus dropped.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

import fit_score

# Words the keywords do not cover, or cover badly. Written by hand (2026-12-22)
# from what OpenAlex puts under each topic; each value is a topic name or a
# phrase to look for in the topic names.
SYNONYMS = {
    "ai": ["artificial intelligence"],
    "llm": ["Topic Modeling", "Natural Language Processing Techniques"],
    "large language model": ["Topic Modeling", "Natural Language Processing Techniques"],
    "generative ai": ["artificial intelligence"],
    "chatgpt": ["artificial intelligence", "Topic Modeling"],
    "knowledge work": ["Knowledge Management and Sharing", "Innovation and Knowledge Management",
                       "Digital Economy and Work Transformation"],
    "future of work": ["Digital Economy and Work Transformation", "Human-Automation Interaction and Safety"],
    "human ai": ["Innovative Human-Technology Interaction", "Human-Automation Interaction and Safety"],
    "human ai interaction": ["Innovative Human-Technology Interaction", "Human-Automation Interaction and Safety"],
    "human ai collaboration": ["Innovative Human-Technology Interaction", "Human-Automation Interaction and Safety"],
    "nlp": ["Natural Language Processing Techniques"],
    "deep learning": ["Advanced Neural Network Applications", "Neural Networks and Applications"],
    "computer vision": ["Advanced Image and Video Retrieval Techniques", "Image Retrieval and Classification Techniques",
                        "Advanced Neural Network Applications"],
    "hci": ["Usability and User Interface Design", "Innovative Human-Technology Interaction",
            "Interactive and Immersive Displays"],
    "human computer interaction": ["Usability and User Interface Design", "Innovative Human-Technology Interaction",
                                   "Interactive and Immersive Displays"],
    "voice assistant": ["AI in Service Interactions", "Speech and dialogue systems", "Social Robot Interaction and HRI"],
    "autoethnography": ["Qualitative Research Methods and Ethics", "Qualitative Research Methods and Applications"],
    "working memory": ["Cognitive Functions and Memory", "Memory Processes and Influences"],
    "consciousness": ["Philosophy and Theoretical Science", "Neural dynamics and brain function"],
    "kant": ["Kantian Philosophy and Modern Interpretations"],
    "scholarly communication": ["Academic Publishing and Open Access", "scientometrics and bibliometrics research"],
    # Added 2027-01-01, from the topics of the articles with the word in the title.
    **dict.fromkeys(["b2b", "b2b marketing", "b2b relationships", "business to business", "business to business marketing",
                     "business to business relationships", "industrial marketing"],
                    ["Customer Service Quality and Loyalty", "Marketing and Advertising Strategies"]),
    **dict.fromkeys(["buyer supplier relationships", "supplier buyer relationships", "trust in buyer supplier relationships",
                     "trust in supplier buyer relationships"],
                    ["Quality and Supply Management", "Customer Service Quality and Loyalty"]),
}


def fetch_topics() -> list[dict]:
    """Every OpenAlex topic with its keywords."""
    topics: list[dict] = []
    page = 1
    while True:
        url = f"https://api.openalex.org/topics?per-page=200&page={page}&select=display_name,keywords"
        request = urllib.request.Request(url, headers={"User-Agent": "python"})
        with urllib.request.urlopen(request, timeout=60) as response:
            results = json.load(response)["results"]
        if not results:
            return topics
        topics += results
        page += 1
        time.sleep(0.2)


def corpus_topics() -> set[str]:
    names: set[str] = set()
    for path in fit_score.entry_files(fit_score.JOURNALS_ROOT):
        content = path.read_text(encoding="utf-8")
        names |= {name for name, _ in fit_score._extract_top_topics(content)}
        names |= {name for name, _, _ in fit_score._extract_topic_shares(content)}
        names |= set(fit_score._extract_topic_names(content))
    return names


def main() -> int:
    topics = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if len(sys.argv) > 1 else fetch_topics()
    known = {topic["display_name"].lower(): [k["display_name"].lower() for k in
                                             sorted(topic["keywords"], key=lambda k: -k["score"])]
             for topic in topics}
    lines = [f"  {json.dumps(name, ensure_ascii=False)}: "
             f"{json.dumps('; '.join(known.get(name.lower(), [])), ensure_ascii=False)}"
             for name in sorted(corpus_topics(), key=str.casefold)]
    text = ('{"about": "OpenAlex keywords of every topic in the Top Topics tables, and synonyms written by hand. '
            'Built by scripts/build_topic_words.py; do not edit.",\n'
            f'"synonyms": {json.dumps(SYNONYMS, ensure_ascii=False)},\n"topics": {{\n' + ",\n".join(lines) + "\n}}\n")
    json.loads(text)
    fit_score.TOPIC_WORDS_PATH.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(lines)} topics, {len(text.encode('utf-8')):,} bytes: {fit_score.TOPIC_WORDS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
