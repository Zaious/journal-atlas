# Contributing: the two holes and the two paths in full

**You do not need a GitHub account.** The form at
[journal-atlas.chroniclecore.com/contribute](https://journal-atlas.chroniclecore.com/contribute/)
takes anything from one sentence to a full entry, and the contribution skill can
send your text for you.
Everything else you can do: [README](../README.md#contributing--the-two-things-that-actually-move-this) and [CONTRIBUTING.md](../CONTRIBUTING.md).

> **Hole 1: most of the academy is thin or missing.** Journals are in
> <!--n:journal_fields-->20<!--/n--> field folders, but
> <!--n:core_pct-->65<!--/n-->% of all entries are in psychology, philosophy,
> human-computer interaction and cognitive science. Anthropology, linguistics,
> political science and game studies have a handful of journals each. There is no
> law or marketing, and physics has <!--n:entries_physics-->3<!--/n--> entries.
> Current numbers per field are in the table in the
> [README](../README.md).
>
> **Hole 2: hardly any entry has a person behind it who has submitted or
> reviewed there.** <!--n:first_hand-->12<!--/n--> of
> <!--n:total-->664<!--/n--> entries carry a first-hand report, and
> <!--n:first_hand_public_log-->12<!--/n--> of these quote a submission log that
> an author keeps in public. The <!--n:ai-->544<!--/n--> AI-Researched entries
> have policy and topic facts with sources and little about how a submission
> goes. The <!--n:sourced-->114<!--/n--> Sourced entries cite more, but
> were not checked by a person either.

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
precisely what the AI-Researched entries are missing:

- Does the reviewer pool judge qualitative work by quantitative standards?
- Is the stated word limit real, or is it negotiable in practice?
- What framing does a paper need to survive there?
- Which topics get a rougher ride than the scope statement admits?
- What does a desk rejection there actually mean, and where should it go next?

In Claude Code, with the plugin installed:

```
/journal-atlas:ja-validate <journal name>
```

It interviews you and writes the result into `dist/`. You can then send it from
the same session, paste it into the
[form](https://journal-atlas.chroniclecore.com/contribute/), or open a pull
request. Without Claude Code, use the form directly.

Ten minutes about one journal you know well is worth more than a hundred entries
of policy scraping — and if it contradicts what an entry currently claims, say
so: contradictions are handled by the [dispute
mechanism](GOVERNANCE.md), not quietly dropped.

**One journal is a real contribution.** Most of Path 2's value arrives one entry
at a time.
