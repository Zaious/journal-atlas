---
name: ja-compare
description: "Head-to-head comparison of two or more journals. Give the journal names and, if you like, your paper's attributes, and get a table with a verdict."
---

Use the Comparison Mode of the `journal-atlas` skill (${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas/SKILL.md).

The journals to compare, with any paper attributes: $ARGUMENTS

Read the entry of every journal named. If paper attributes are given, apply the hard constraints of Step 3 to each journal and base the verdict on them. If a journal has no entry, or is no longer published, say so.
