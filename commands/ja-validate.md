---
name: ja-validate
description: "Check and improve an existing journal entry with your own experience. The entry's claims are read to you, you confirm or correct them. Works with or without a GitHub account."
---

Use Mode B (Validate & Augment) of the `journal-atlas-contribute` skill (${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas-contribute/SKILL.md).

The journal, and anything the user already said: $ARGUMENTS

Read the entry, quote its claims one at a time, and ask the user to confirm, correct or add to them from experience. Write the patch to `dist/`, and give the user the text and the address of the form.

Say at the start that a GitHub account is not needed: at the end the user sends the text, through the form at https://journal-atlas.chroniclecore.com/contribute/ or as a pull request. Send nothing yourself. Someone who would rather not be interviewed can go straight to the form.
