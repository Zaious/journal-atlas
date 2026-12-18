# Contributing: the two holes and the two paths in full

> Moved here from the [README](../README.md) on 2026-12-18; the text is unchanged apart from heading levels and relative links.
Everything else you can do: [README](../README.md#contributing--the-two-things-that-actually-move-this) and [CONTRIBUTING.md](../CONTRIBUTING.md).

> **Hole 1 — most of the academy is thin or missing.** Twenty field directories, 75% of
> the entries in four adjacent fields. Library science, communication, sociology,
> anthropology, political science, linguistics and game studies have four to six journals each; there are
> no physical sciences, law or marketing (the `ai-society/` directory holds
> science-and-technology-studies and media journals only).
>
> **Hole 2 — no entry has a human who has submitted or reviewed behind it: 0 of
> 493.** The 230 AI-Researched entries carry policy and topic facts with sources
> and nothing about how it actually goes; the 114 Sourced entries cite more, and are
> just as unreviewed by anyone who has been through the process there.

## Path 1 — Bring your whole field in, the way we did

**This is the highest-leverage contribution and it is not a per-journal chore.**
The 236-entry expansion on 2026-07-13 was one AI research run over a target
list, and the procedure is published so you can point it at your own field:
[**WO2_SOFT_METADATA_BATCH.md**](workorders/WO2_SOFT_METADATA_BATCH.md).

Roughly:

1. **Build a target list.** Pick your field, rank by OpenAlex citation count or
   by what people in your field actually submit to. 20 journals is a real
   contribution; 100 makes your field first-class.
2. **Run the three-layer pass per journal** — policy (AI use, peer review,
   preprint, OA/APC) from publisher pages; positioning from OpenAlex topics;
   experiential (review time, desk-reject rate, reviewer culture) from SciRev,
   Reddit, and **the Chinese-language forums 小木虫 / 知乎, which are mandatory,
   not optional** — for a great many journals they carry the only first-hand
   account that exists anywhere.
3. **Open a PR with the drafts.** They land as AI-Researched tier, banner and
   all, and become the scaffolding your field's practitioners fill in.

Two rules make the difference between help and damage:

- **Facts with a source URL, or a blank with a recorded reason.** `review_time:
  SciRev returned 0 reviews` is a correct, valuable output. A plausible sentence
  with no source is worse than an empty field, because the empty field is
  honest and someone will fill it.
- **Never store verbatim text** from forums, policy pages, or abstracts —
  normalize to a fact plus a link. It keeps the corpus CC BY-SA-compatible.

If your field has zero entries today, the first PR is the one that matters most.
Say so in the issue and the target list can be built with you.

## Path 2 — Backfill what only you know

**If you have submitted to or reviewed for a journal, you hold data this project
cannot obtain any other way.** No amount of AI research reaches it. It is
precisely the four dimensions the 236 AI-researched entries are missing:

- Does the reviewer pool judge qualitative work by quantitative standards?
- Is the stated word limit real, or is it negotiable in practice?
- What framing does a paper need to survive there?
- Which topics get a rougher ride than the scope statement admits?
- What does a desk rejection there actually mean, and where should it go next?

```bash
/ja-validate <journal name>
```

It interviews you conversationally and writes a PR-ready patch into `dist/`.
Ten minutes about one journal you know well is worth more than a hundred entries
of policy scraping — and if it contradicts what an entry currently claims, say
so: contradictions are handled by the [dispute
mechanism](GOVERNANCE.md), not quietly dropped.

**One journal is a real contribution.** Most of Path 2's value arrives one entry
at a time.
