---
name: ja-query
description: "Filter the journal entries by criteria: publisher, h-index, open-access model, fee, word limit, submission language, AI permission gate, embargo, accepted methods."
---

Use the Query Mode of the `journal-atlas` skill (${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas/SKILL.md).

The question: $ARGUMENTS

Turn it into flags and run:

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas/scripts/query_journals.py" --help
```

(`--help` lists the flags; put the ones you need in its place.) Show the result table, and pass on how many venues the script left out only because a value is unknown: they may fit. `--field hci` means journals only; use `conferences` or `conferences/hci` for conferences. If the user then wants a recommendation among the results, use the recommendation workflow with those journals as the candidates.
