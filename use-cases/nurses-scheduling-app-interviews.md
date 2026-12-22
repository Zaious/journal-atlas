# An Interview Study of a Scheduling App

> 🌐 **Languages**: English | [繁體中文](zh-Hant/nurses-scheduling-app-interviews.md)
>
> **Date**: 2026-12-22
> **Field**: hci (next to health care)
> **Status of the paper**: Invented for this page. Nobody wrote it or submitted it.
> **Status of the results**: Taken from the scripts and the entries on that date. This is a walkthrough, not a recorded conversation; later versions of the entries will give other results.

An author has a short qualitative paper and no money for publication fees. This page follows the choice through three changes: immediate open access becomes a requirement, a first journal says no, and the author asks about a field the knowledge base does not cover.

## Paper attributes

- **Topic / keywords**: how nurses use a mobile app to arrange their shifts
- **Methodology**: qualitative interviews
- **Word count**: 7,000
- **APC budget**: $0
- **OA required**: No at first, then Yes
- **AI usage**: No
- **IRB status**: Yes
- **Sensitive content**: None

## What this case demonstrates

- [x] **Soft Metadata recommendation**: candidates with the facts behind them
- [x] **Constraint change cascade**: what open access at no cost removes
- [x] **Rejection-fallback walk**: what to do when no fallback chain is recorded
- [x] **Out-of-coverage honesty**: nursing journals
- [x] **Comparison verdict**: three journals side by side

## Walkthrough

### 1. First question

> **Author**: "I have a 7,000-word interview study of how nurses use a scheduling app. I have ethics approval and no budget for fees. Which journals fit?"

The paper is described with topic names that the entries use, and scored (from `skills/journal-atlas/`):

```bash
python scripts/fit_score.py \
    --topics "Innovative Human-Technology Interaction,Usability and User Interface Design,Mobile Health and mHealth Applications,Electronic Health Records Systems,Healthcare Technology and Patient Monitoring" \
    --methodology qualitative --word-count 7000 --apc-budget 0
```

Three journals near the top have a topic match, a route without an open access fee and enough recorded facts to discuss:

| | Interacting with Computers | International Journal of Human-Computer Studies | Computer Supported Cooperative Work (CSCW) |
|---|---|---|---|
| Matching topics (articles) | Usability 366, Human-Technology Interaction 266 | Human-Technology Interaction 301, Usability 259 | Usability 146, Human-Technology Interaction 111 |
| Length | 7,000–12,000 words recommended for a long paper | No limit stated | Not recorded |
| Cost without open access | None recorded | None | None recorded |
| Fee for open access | GBP 3,142 | USD 3,000 | USD 3,390 |
| Peer review | Double-anonymized | Single anonymized | Single-blind |
| First answer | Three to five months for a reply | 25 days | 17 days (median) |

Some obvious names are missing because they charge every author, and the budget is zero:

| Left out | Recorded fee |
|---|---|
| ACM Transactions on Computer-Human Interaction | USD 1,800 |
| PACM HCI (CSCW) | USD 1,000 |
| Journal of Medical Internet Research | USD 3,350 |
| npj Digital Medicine | USD 4,290 |

These are list prices. An institution may have an agreement that covers them, so the author should ask the library before giving up on one of these.

What the entries do not say matters as much: for all three journals in the first table, how reviewers receive interview studies is still marked `(pending)`. The match rests on topics, length and cost, not on evidence about the method.

### 2. The funder now requires immediate open access

> **Author**: "My funder wants the article open on the day it appears. The budget is still zero."

The same command with `--require-oa` removes *International Journal of Human-Computer Studies* and *Computer Supported Cooperative Work*: their only recorded route to immediate open access costs money.

One matching journal is recorded as free for authors and readers: **Journal of Human-Technology Relations**. It takes research articles of up to 10,000 words with double-anonymous review. Its topic table is small (9 articles on the matching topic), so its scope page and recent issues need reading first.

*Interacting with Computers* stays in the list, but wrongly for this author: its fee is recorded in pounds, and the check compares only amounts in US dollars. A cost line that shows another currency has to be read by a person.

### 3. The first journal says no

> **Author**: "The first journal rejected it as out of scope. What next?"

None of the three entries has a fallback chain yet, and the honest answer says so. There are two other ways to go on:

- Return to the list from step 1. The constraints have not changed, so the other two journals are still candidates.
- Run `similar_journals.py`, with care. For *International Journal of Human-Computer Studies* it puts *Contemporary Educational Psychology* first, because publisher, open access model and size count too. Only the fifth result, *Human-Computer Interaction*, shares the topics of this paper.

### 4. A field that is not covered

> **Author**: "What about nursing journals?"

The knowledge base has one nursing title, on psychosocial and mental health nursing, and no general nursing or nursing informatics journal. It cannot rank that field, and a list from the model's memory would not be backed by any entry. A librarian or a colleague in nursing is the better source here.

## Key takeaways

- **The budget decides more than the topic.** A budget of zero removed the best-known open access venues before any question of fit.
- **Free to publish and open at once are two questions.** A subscription journal can satisfy the first and fail the second.
- **A blank is information.** Nothing recorded about interview studies means the author should look at recent issues, not that the method is welcome or unwelcome.
- **Read the cost line yourself.** Currencies, list prices and institutional agreements are not settled by a filter.

## License

This use case is licensed under [CC BY-SA 4.0](../LICENSE).
