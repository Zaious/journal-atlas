---
name: ja-fallback
description: "Rejection recovery. Say which journal rejected you and, if you like, why, and get the next venues to try, checked against your paper's limits."
---

Use the Rejection Handling section of the `journal-atlas` skill (${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas/SKILL.md).

The journal, and the reason if given: $ARGUMENTS

1. Read the journal's entry and its Rejection Fallback Chain.
2. Check every venue in the chain against the hard constraints of Step 3 before you name it. If the paper's length, budget, open-access need, language or AI use (none, editing or drafting) is not known, ask first. Show a venue that fails with its reason, not as a target.
3. Never propose a venue that is no longer published or not open to submissions; look at its successor instead. Pass on the warning if one may be dormant.
4. If the entry has no chain, say so. Then offer `scripts/similar_journals.py` and the recommendation workflow, with the same checks.
