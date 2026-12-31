# Skills and Slash Commands

The plugin has two skills and eight commands that lead to them. You can always
ask in plain words instead of using a command.

## Skills Overview

### `journal-atlas`: The Advisor

For when you have a paper and need a decision: recommendations, comparisons,
rejection recovery, filtered lists, similar journals.

It
- applies hard constraints: publication status, language, word limit, fee budget, open-access requirement, AI policy, ethics approval
- ranks the remaining venues over six dimensions with `scripts/fit_score.py`, and says how much of each score rests on data
- reads the entries of the best candidates in full and quotes them
- checks the fallback venues of a recommendation against the same constraints
- says how each claim is sourced, and leaves unknown what the entry does not state

The knowledge base has <!--n:total-->1013<!--/n--> entries, too many to read at
once, so the skill always ranks or filters first. The entries name their topics
as OpenAlex does. You can use ordinary words: the skill turns them into these
names and tells you which ones it used.

Venues that are **no longer published** or **not open to submissions** are never
recommended. Two kinds stay in the results with a warning: a venue that is
**paused until a date**, and one that **may be dormant** (no recent issue was
found, so confirm that it takes submissions).

If you mention your own experience with a venue while asking (a submission, a
review, a fee you were charged), the skill answers your question first. At the
end it may ask, once, whether you would like that experience written up as a
first-hand report. Say no, or just carry on, and it does not ask again. If you
say yes, the report holds only what you said. You see all of it, and you send
it yourself, through the form.

### `journal-atlas-contribute`: The Contributor

For when you have experience to share about a journal. You do not need a GitHub
account.

| Mode | When | What happens |
|------|------|--------------|
| **Mode B: Validate & Augment** *(preferred)* | The journal has an entry | The AI reads the entry, quotes its claims one at a time, records what you confirm, correct or add, with the year, and writes a patch. |
| **Mode A: Cold Contribute** | The journal has no entry | The AI collects the facts from OpenAlex if you want, interviews you, and writes a full entry. |

The result is saved as `dist/patch_<slug>_<date>.md` or
`dist/contributed_<slug>.md`. You then send it yourself: paste it into the
[form](https://journal-atlas.chroniclecore.com/contribute/) or open a pull
request. The skill sends nothing. Nothing is published before the maintainer has decided.

## Slash Commands

The full name of a command starts with the name of the plugin, for example
`/journal-atlas:ja-recommend`. In the menu, typing `/ja-` is enough to find it.
What you write after the command is passed on.

The examples below are requests. They leave out results, because results change
with the knowledge base.

### Advisor commands (route to `journal-atlas`)

#### `/journal-atlas:ja-recommend`

The full recommendation workflow. It asks for what is missing: topic, method,
length, language, fee budget, open-access need, what AI did to the
text (nothing, editing or drafting), ethics approval, sensitive content.

```
/journal-atlas:ja-recommend 7,000-word interview study of how nurses use a
scheduling app, in English. Ethics approval given. No budget for fees, a paywall
is fine. AI only corrected the grammar.
```

**You get back**: a ranked list with quoted evidence, risks, cost by route,
evidence coverage and fallback venues, and a table of venues that were
considered and eliminated, with reasons.

#### `/journal-atlas:ja-compare`

Compares two or more journals you name.

```
/journal-atlas:ja-compare Behaviour & Information Technology and Interacting with
Computers, for the same paper, but it must be open access at once
```

**You get back**: a table by dimension (topic, method, AI policy, word limit,
fee, embargo, reviewer culture, sensitive topics) with a verdict per journal.

#### `/journal-atlas:ja-fallback`

What to try after a rejection.

```
/journal-atlas:ja-fallback Teaching and Teacher Education rejected my survey of
teachers' reading habits. The reviewer found the sample too small. 9,000 words,
no fee budget.
```

**You get back**: the venues of the journal's Rejection Fallback Chain, each
checked against your paper's limits, and advice on what to change for the next
one. Not every entry has a chain; if there is none, the skill says so and offers
similar journals instead.

#### `/journal-atlas:ja-query`

A filtered list, made by `scripts/query_journals.py` without any judgement by
the AI.

```
/journal-atlas:ja-query Sage journals with a word limit of 10,000 or more
/journal-atlas:ja-query journals that accept interview studies at 3/5 or higher
/journal-atlas:ja-query journals that take manuscripts in Chinese
/journal-atlas:ja-query HCI journals sorted by h-index
```

**You get back**: a table. A venue whose entry does not state the value is not in
it; the answer says how many were left out for that reason alone. "HCI" means
journals; ask for conferences by name. No entry holds an Impact Factor figure, and quartile and acceptance rate are missing in most, so a
list of "Q1 journals" is far from complete.

#### `/journal-atlas:ja-similar`

Journals similar to a given one, computed from the entries.

```
/journal-atlas:ja-similar What is most like Behaviour & Information Technology? Show ten.
```

**You get back**: a ranked list with the contribution of each dimension (topics,
methods, publisher, open-access model, h-index, word limit, AI policy, embargo).
Your paper's limits are not part of the comparison.

#### `/journal-atlas:ja-related`

Papers in one journal that match your keywords, for a cover letter or to see
whether the journal still publishes on your topic. It reads OpenAlex over the
network. No key is needed.

```
/journal-atlas:ja-related nurses and scheduling in the Journal of Medical Internet
Research, last 5 years
```

**You get back**: ranked papers with title, authors, year, citations and DOI, as
Markdown if you want to paste them.

### Contributor commands (route to `journal-atlas-contribute`)

#### `/journal-atlas:ja-validate`

Improves an existing entry with your experience. **This is the most useful
contribution**: few entries carry a first-hand report.

```
/journal-atlas:ja-validate I submitted to Teaching and Teacher Education last year.
```

#### `/journal-atlas:ja-contribute`

Adds a journal that has no entry.

```
/journal-atlas:ja-contribute I want to add an entry for a journal I have
published in.
```

Both save the result in `dist/` and give you the text for the form. If you
would rather not be interviewed, use the
[form](https://journal-atlas.chroniclecore.com/contribute/).
