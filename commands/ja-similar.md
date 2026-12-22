---
name: ja-similar
description: "Find the journals most similar to a given one, computed from the entries. Useful when the fallback chain is not enough."
---

Use the "What journals are similar to X?" section of the `journal-atlas` skill (${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas/SKILL.md).

The journal: $ARGUMENTS

Find its entry first: `--target` is the entry's file name without `.md`, or a part of it, not an abbreviation. Then run, with that name:

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas/scripts/similar_journals.py" --target behaviour-and-information-technology --top-n 5
```

Show the breakdown by dimension, so that the user sees why each journal is similar. Say that this is a computed similarity, not the entry's Rejection Fallback Chain, and that the user's own limits (length, budget) were not checked.
