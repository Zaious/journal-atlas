---
name: ja-recommend
description: "Recommend journals for your paper. Describe it (topic, method, length, language, fee budget, open-access need, AI use, ethics approval, sensitive content) and get a ranked list with evidence, risks and fallback venues."
---

Use the `journal-atlas` skill (${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas/SKILL.md) and run its full recommendation workflow, Steps 1 to 6.

The paper, as the user described it: $ARGUMENTS

If that is empty, ask for the attributes listed in Step 1. If it is not, ask what the publication has to do for the author if they have not said, and otherwise only for those that are missing and that could rule a venue out: length, budget, open access, ethics approval, language, and what AI did to the text (nothing, editing or drafting).
