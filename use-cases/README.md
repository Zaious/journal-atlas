# Use Cases

> 🌐 **Languages**: English | [繁體中文](zh-Hant/README.md)

Walkthroughs of Journal Atlas in action, from real sessions or with an invented paper (each case says which), showing how an AI agent reasons over the journal knowledge base to produce submission strategy.

These aren't abstract feature lists. They are end-to-end demonstrations of what the skill actually does when an author describes their paper and asks for help.

## Why this exists

The skill's `SKILL.md` specifies *how* the AI should reason. Each use case here shows *what that reasoning looks like in practice* — including:

- What the author asks and what the skill answers from, step by step
- How constraint changes (e.g. "now I need immediate OA") cascade through the recommendation logic
- How the rejection-fallback chain gets walked
- How comparison mode produces head-to-head verdicts
- How the AI handles fields with little or no coverage honestly

For first-time contributors, these are also the clearest way to see what a "good" Journal Atlas session feels like.

## Available cases

| Case | Field | Methodology | Paper attributes | Highlights |
|------|-------|-------------|------------------|------------|
| [An Interview Study of a Scheduling App](nurses-scheduling-app-interviews.md) | HCI | Qualitative interviews | 7,000 words, $0 APC, ethics approval | What a zero budget removes, immediate open access, a rejection without a recorded fallback chain, a field with only three journals |

*(more cases as the community contributes)*

## Contributing a use case

If you've used Journal Atlas (or could plausibly use it) for a real paper and the session produced something worth showing:

1. Read [TEMPLATE.md](TEMPLATE.md) for the format
2. Anonymize anything that would deanonymize the author
3. Open a PR

Strong use cases share three traits:

- **Multi-turn**: shows how constraint changes shift recommendations
- **Honest about limits**: includes at least one moment where the AI admits it can't help (out-of-coverage field, missing data, ambiguous attribute)
- **Strategically illustrative**: the reasoning generalizes beyond the specific paper

Single-question demos (e.g. "give me one journal recommendation") are less useful. We prefer cases that walk the skill through its full workflow.
