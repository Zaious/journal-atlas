# Workflows

One conversation per task, to show what to type and what comes back.

**The answers are shortened, and the journals called "Invented", "Imaginary" or
"Made-Up" do not exist.** Square brackets stand for values that the skill takes
from the entries. Do not use anything here as information about a journal.

The full name of each command is `/journal-atlas:` and the name, for example
`/journal-atlas:ja-recommend`. Plain requests without a command work too.

## Workflow 1: Find a journal for your paper

**Scenario**: You have a paper and need a journal for it.

```
> /journal-atlas:ja-recommend
< What is the paper about, and which method does it use? How long is it, and in
< which language? Is there money for fees? Must it be open access? What did AI
< do to the text: nothing, editing or drafting? Is there an ethics approval?

> 7,000-word interview study of how nurses use a scheduling app, in English.
> Ethics approval given, no budget for fees, a paywall is fine. No AI used.

< [ranks all venues and checks how the topic words were read; reads the best
<  candidates in full; checks their limits, hard blockers and warnings]

< Topic names used: [names]
<
< 1. Invented Journal of Work and Apps
<    Why it fits: [count] articles on [topic name]; qualitative interviews [n]/5
<    Watch out for: the entry gives a typical length, not a limit. Ask the editor.
<    Cost: $0 by the subscription route, [fee] for open access
<    Evidence: AI-Researched, coverage [n]%
<    If rejected, try next: Imaginary Review of Practice
< 2. ...
<
< Considered but eliminated:
<    Made-Up Quarterly: word limit [n] is below 7,000
<    [a venue]: no longer published; continued as [successor]
```

## Workflow 2: Compare specific journals

**Scenario**: You are choosing between two or three journals.

```
> /journal-atlas:ja-compare Invented Journal of Work and Apps and Imaginary
> Review of Practice, 7,000 words, no fee budget, must be open access at once

< [a table by dimension; each cell quotes the entry]
< Verdict: neither fits as it stands. The first charges [fee] for open access and
< your budget is $0. The second takes at most [n] words. If a paywall is
< acceptable after all, the first one costs nothing.
```

## Workflow 3: Rejection recovery

**Scenario**: You were rejected. What next?

```
> /journal-atlas:ja-fallback Invented Journal of Work and Apps rejected my survey
> of teachers' reading habits; reviewer 2 found the sample too small. 9,000
> words, $0.

< [reads the Rejection Fallback Chain and checks each venue in it]
< From the chain:
<   Imaginary Review of Practice: fits your limits. The entry says [quote].
<   Made-Up Quarterly: not possible, its word limit is [n].
<   [a third venue]: no longer published, so left out.
< Before you send it to the first one: explain how the teachers were chosen and
< what the sample can show, since the entry asks for [quote].
< Similar journals outside the chain (computed, not checked by topic): ...
```

If the entry has no chain, the skill says so and offers similar journals.

## Workflow 4: Structured query (filter by criteria)

**Scenario**: You want a filtered list, not a recommendation.

```
> /journal-atlas:ja-query psychology journals from Sage with a word limit of
> 10,000 or more

< [runs query_journals.py --field psychology --publisher Sage --min-word-limit 10000]
<
< Found [n] journals matching: psychology, Sage, word limit 10,000 or more
< | name | h_index | word_limit | ...
<
< [n] more journals were left out only because their entries do not state a word
< limit. They may fit.
```

## Workflow 5: Find similar journals (lateral discovery)

**Scenario**: The fallback chain does not help and you want to look further.

```
> /journal-atlas:ja-similar What is most like the Invented Journal of Work and
> Apps?

< Computed from the entries, not a recommendation:
< 1. [journal], similarity [0-1]: shared topics [names], same publisher
< 2. ...
< I have not checked your word count or budget against these. Shall I?
```

## Workflow 6: Cover-letter preparation

**Scenario**: You have chosen a journal and want papers from it to engage with.

```
> /journal-atlas:ja-related nurses, scheduling in the Journal of Medical
> Internet Research, last 5 years

< [reads the journal's papers from OpenAlex and ranks those with your keywords]
< 1. [title] ([year]), [authors], [n] citations, DOI
< 2. ...
```

Read a paper before you cite it: the ranking looks only at keywords, year and
citations.

## Workflow 7: Contribute your submission experience

**Scenario**: You have submitted to a journal or reviewed for it. You do not need
a GitHub account.

```
> /journal-atlas:ja-validate I submitted to the Invented Journal of Work and
> Apps last year and want to share what I learned.

< The entry says "[quote about the reviewers]", with the source [source]. Does that
< match what you saw?

> Two reviewers worked in health care. The third asked for more on the method.

< I'll add this to Reviewer Pool Characteristics, marked as personal experience
< with the year. OK? ...
<
< Three facts for the record: which year, how did it end, and may we name you?

[... more claims ...]

< Saved to dist/patch_[slug]_[date].md. I send nothing; it is yours to send:
<   1. You paste this text into https://journal-atlas.chroniclecore.com/contribute/
<   2. Or you open a pull request on GitHub, and I guide you
```

## Workflow 8: Read one call or one journal closely

**Scenario**: A call for papers caught your eye, and you want to know what it is
after before you think about deadlines. There is no command for this; just ask.

```
> Read this call with me: "Good Enough", Imaginary Journal of Repair. [link or
> pasted text]

< Which sentence made you stop?

> The one about people who keep an old machine running.

< From the text: it sets itself against writing that treats repair as a step on
< the way back to normal. Is that how you read it?
```

It goes on one step at a time: what the call takes for granted, who is asking,
whether the subject is usual in that journal, and what you think of it. It does
not suggest what you could write, and "not for me" is a good place to stop. The
steps are in [close_reading.md](../skills/journal-atlas/references/close_reading.md).
