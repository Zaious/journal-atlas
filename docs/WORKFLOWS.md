# Workflows

> Moved here from the [README](../README.md) on 2026-12-18; the text is unchanged apart from heading levels and relative links.


End-to-end examples. Each shows the conversation, what the skill does internally, and the typical output.

## Workflow 1: Find a journal for your paper

**Scenario**: You have a paper, you need a target journal.

```
> /ja-recommend
< What's your paper about? Share: topic, methodology, word count, APC budget,
< AI usage, IRB status, sensitive content, OA requirement, timeline.

> 12,000-word theoretical paper on embodied cognition.
> No IRB (theoretical only). $0 APC budget. AI-assisted writing (will disclose).
> No immediate OA needed. Sensitive content: ritualized altered states.

< [AI reads psychology/, cognitive-science/, hci/ entries; filters by hard
<  constraints; ranks remaining by 6-dimension soft fit; walks fallback chain]

< 🥇 Phenomenology and the Cognitive Sciences
<   Why it fits: 205 articles on embodied/self-state cognition 2020-2025...
<   Cost: $0 via subscription / $3,190 via OA
<   If rejected, try next: Theory & Psychology → Review of General Psychology
<                         → New Ideas in Psychology
< 🥈 ...
```

## Workflow 2: Compare specific journals

**Scenario**: You're choosing between 2–3 journals.

```
> /ja-compare PCS vs RGP vs T&P for a 12K theoretical paper with AI use disclosed,
> $0 APC, immediate OA required

< [Per-dimension table generated; each cell quotes specific TEMPLATE data]
< Verdict: RGP — sole survivor of all hard constraints (Sage zero embargo
< grants immediate OA at $0; word limit 15K accommodates 12K; AI policy
< disclosure-based; T&P blocked by AI permission gate + 10K word limit;
< PCS blocked by 12-month Springer embargo destroying the immediate-OA need)
```

## Workflow 3: Rejection recovery

**Scenario**: A reviewer rejected you. What's next?

```
> /ja-fallback PCS rejected — reviewer 2 said not phenomenological enough

< [AI reads PCS's Rejection Fallback Chain section; filters by rejection reason]
< Hard-blocked official fallbacks:
<   Theory & Psychology: blocked by AI gate + 10K word limit
<   New Ideas in Psychology: blocked by 7.5K word ceiling + 24-month embargo
<
< 🏆 Sole survivor: Review of General Psychology
<   Why it works: Sage zero-embargo grants immediate OA at $0; 15K word room;
<   doesn't require phenomenology. Pivot strategy: drop continental philosophy
<   vocabulary, repackage altered-state autoethnography as "extreme theoretical
<   case study illuminating self-state mechanisms in general psychology".
```

## Workflow 4: Structured query (filter by criteria)

**Scenario**: You want a filtered list, not a recommendation.

```
> /ja-query Show all Q1 psychology journals with zero embargo and no AI gate

< [Runs scripts/query_journals.py with --field psychology --quartile Q1
<  --zero-embargo --no-ai-permission-gate]
<
< 6 of 163 entries match:
< | Journal | h-index | OA model | Word limit |
< |---------|---------|----------|------------|
< | Review of General Psychology | 158 | hybrid | 15,000 |
< | Culture & Psychology | 75 | hybrid | 12,000 |
< | ...
```

## Workflow 5: Find similar journals (lateral discovery)

**Scenario**: You're exploring; the curated fallback chain doesn't help.

```
> /ja-similar What's most like PCS?

< Most similar (algorithmic, 8-dimension weighted):
< 1. AI & Society (0.508) — Springer + cognitive science cross-disciplinary
<    overlap; 90% h-index proximity. NOT in PCS's curated fallback chain,
<    surfaces as a lateral candidate.
< 2. Culture & Psychology (0.441) — methodology cosine 0.97...
< ...
```

## Workflow 6: Cover-letter preparation

**Scenario**: You've chosen a journal; you want to find papers to engage with.

```
> /ja-related PCS embodied cognition self-state 4E, last 5 years

< [Queries OpenAlex Works API filtered by PCS, scored by keyword + recency
<  + citations]
< Top 3:
< 1. "The exceptionality of enactivism within 4E cognition" (2026)
<    DOI: 10.1007/s11097-025-10131-1
< 2. "What is 4E cognitive science?" (2025) - 6 citations
< 3. ...

# Paste markdown into your cover letter draft.
```

## Workflow 7: Contribute your submission experience

**Scenario**: You've published in (or been rejected by) a journal. Your experience is evidence.

```
> /ja-validate I submitted to PCS last year. Want to share what I learned.

< Reading the PCS entry... Our entry says "reviewer pool drawn primarily from
< phenomenology and 4E-cognition communities; expect deep literacy in Husserl,
< Merleau-Ponty, Gallagher, Zahavi". Does that match what you saw?

> Reviewer 2 was clearly Husserl-focused; reviewer 1 was more from predictive
> processing tradition. Reviewer 3 was a methodologist who wanted clearer
> phenomenological-method justification.

< Capturing as: "Reviewer mix observed 2024: phenomenological-tradition focus
< (Husserl + predictive processing + phenomenological method)". This is
< first-hand experience evidence — upgrades the entry from community-estimate
< to personal-experience. Move to next claim?

[... continues through other Soft Metadata claims ...]

< Patch written to dist/patch_phenomenology-and-the-cognitive-sciences_2026-05-16.md
< Open this file, copy the content, and paste into a new PR at
< https://github.com/Zaious/journal-atlas. Need help with the PR mechanics?
```
