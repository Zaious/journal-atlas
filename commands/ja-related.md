---
name: ja-related
description: "Find recent papers in a journal that match your keywords, for a cover letter or to check that the journal still publishes on your topic."
---

Find papers in one journal that match the user's keywords.

The journal and the keywords: $ARGUMENTS

If it is not clear which words are the journal and which are the keywords, ask. Then run, with the user's journal and keywords:

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/journal-atlas/scripts/related_papers.py" --journal JMIR --keywords "nurses,scheduling" --years 5
```

`--journal` takes a file name, an abbreviation or a title. Use `--issn` for a journal without an entry, and `--format markdown` for a list to paste. The script reads OpenAlex over the network; no key is needed, and `OPENALEX_API_KEY` is used if it is set. If it reports that not all papers were read, pass that on.
