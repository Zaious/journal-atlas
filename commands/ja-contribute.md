---
name: ja-contribute
description: "Add a journal that has no entry yet, from your own experience of submitting to it or reviewing for it. Works with or without a GitHub account."
---

Use Mode A (Cold Contribute) of the `journal-atlas-contribute` skill (${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas-contribute/SKILL.md).

The journal, and anything the user already said: $ARGUMENTS

If the journal already has an entry, use Mode B instead, as `ja-validate` does. If not, collect the facts from OpenAlex, interview the user, write the entry to `dist/`, and help to send it.

Say at the start that a GitHub account is not needed: at the end the text can go to the maintainers through GitHub, through this session after the user's explicit yes, or through the form at https://journal-atlas.chroniclecore.com/contribute/. Someone who would rather not be interviewed can go straight to the form.
