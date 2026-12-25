# An Interview Study of a Scheduling App

> 🌐 **Languages**: English | [繁體中文](zh-Hant/nurses-scheduling-app-interviews.md)
>
> **Date**: 2026-12-25 (run again after the entries and the scoring changed; first written 2026-12-22)
> **Field**: hci (next to health care)
> **Status of the paper**: Invented for this page. Nobody wrote it or submitted it.
> **Status of the results**: Taken from the scripts and the entries on that date, at commit `45cef169`. This is a walkthrough, not a recorded conversation; later versions of the entries and of the scoring will give other results.

An author has a short qualitative paper and no money for publication fees. This page follows the choice through three changes: immediate open access becomes a requirement, a first journal says no, and the author asks about a field where the knowledge base holds only three journals.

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
- [x] **Honesty about thin coverage**: nursing journals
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

738 of the 893 entries pass, and 43 of those have a matching topic. Before the list, the script prints a warning:

> WARNING: the entries searched do not cover the subject well. Venues that publish much on each topic: "Mobile Health and mHealth Applications" (2), "Electronic Health Records Systems" (1), "Healthcare Technology and Patient Monitoring" (1). Treat the first places as leads and not as recommendations.

So the knowledge base knows the technology half of this paper much better than the health half. No venue in the list matches more than two of the five topics. Among the venues that the budget covers, those that match little of the subject come later, even where their score is higher. The strengths of the matches are added up for this, so two weak matches do not beat a strong one.

Three of the first ten are journals with a route without an open access fee and enough recorded facts to discuss, as leads:

| | Human-Computer Interaction | Interacting with Computers | International Journal of Human-Computer Studies |
|---|---|---|---|
| Place in the list | 3 | 5 | 8 |
| Matching topics (articles) | Usability 228, Human-Technology Interaction 187 (all years) | Human-Technology Interaction 42, Usability 21 (of 235, 2021–2025) | Human-Technology Interaction 46, Usability 29 (of 625, 2021–2025) |
| Length | No limit stated | 7,000–12,000 words recommended for a long paper | No limit stated |
| Cost without open access | Usually free: the entry says so | Usually free: no charge is recorded | Usually free: the entry says so |
| Fee for open access | USD 4,536 | GBP 3,142 | USD 3,000 |
| Peer review | Single-anonymous | Double-anonymized | Single anonymized |
| First answer | 12 days (average) | Three to five months for a reply | 25 days |

For all three the script adds that nothing records whether there is a submission fee, so that is one thing to look up.

What stands above them needs a check first. For the journal in first place, the *International Journal of Mobile Human Computer Interaction*, the entry lists an open access fee but not whether open access is optional, so the script prints "unknown" for the cost and says to check it. Two conference series in places 2 and 4 have no cost recorded at all.

Four well-known names charge every author. The script treats them in two ways:

| Name | Recorded fee | What the script does |
|---|---|---|
| ACM Transactions on Computer-Human Interaction | USD 1,800 | Stays, in place 27, with a note |
| PACM HCI (CSCW) | USD 1,000 | Stays, in place 28, with a note |
| Journal of Medical Internet Research | USD 3,350 | Left out: over the budget |
| npj Digital Medicine | USD 4,290 | Left out: over the budget |

The note on the two ACM journals says that the fee applies unless the author's institution has an ACM Open agreement, and that they are therefore listed after the venues that the budget covers. Their scores are higher than most of those above them. With an agreement they belong near the top, so the question for the library comes before anything else about these two. The other two fees are list prices, so the library is worth asking there as well.

What the entries do not say matters as much: for all three journals in the first table, how the journal receives interview studies is still marked `(pending)`. The match rests on topics, length and cost, not on evidence about the method.

### 2. The funder now requires immediate open access

> **Author**: "My funder wants the article open on the day it appears. The budget is still zero."

The same command with `--require-oa` removes all three journals from the first table: their only recorded route to immediate open access costs money. The currency makes no difference. *Interacting with Computers* is left out with the reason "APC GBP 3,142 exceeds budget $0".

26 venues with a matching topic remain. Only one is recorded as free for authors and readers: **Journal of Human-Technology Relations**, in place 6. It takes research articles of up to 10,000 words with double-anonymous review. It is small: 35 articles from 2021 to 2025, of which 2 are on the matching topic. Its scope page and recent issues need reading first.

The others are 16 ACM venues and one Frontiers section, each with a note that the fee applies unless an institution has an agreement, and eight whose fee the script does not know, such as *Interaction design & architecture(s)*: "open access; fee not read, check it". A person has to look those up.

### 3. The first journal says no

> **Author**: "The first journal rejected it as out of scope. What next?"

None of the three entries has a fallback chain yet, and the honest answer says so. There are two other ways to go on:

- Return to the list from step 1. The constraints have not changed, so the other two journals are still candidates.
- Run `similar_journals.py`, with care. For *International Journal of Human-Computer Studies* it puts *Consciousness and Cognition* first, because methods, publisher, open access model and size count too. The second result, *Human-Computer Interaction*, shares the topics of this paper.

### 4. A field with three journals

> **Author**: "What about nursing journals?"

The knowledge base has three nursing titles: *Journal of Advanced Nursing*, *International Journal of Nursing Studies*, and one on psychosocial and mental health nursing. It has none on nursing informatics.

The first list did not bring them up, because the paper was described only with technology and health-record topics. With two more names, "Nursing Roles and Practices" and "Nursing education and management", the first two come in at places 3 and 11:

| | Journal of Advanced Nursing | International Journal of Nursing Studies |
|---|---|---|
| Length | 8,000 words | 2,000–7,000 words, without references and tables |
| Submission fee | None | Not recorded |
| Fee for open access | USD 5,540 | USD 5,200 |
| Peer review | Double-anonymized | Double anonymized |
| First answer | 5 days (median, 2025) | 9 days |
| Interview studies | Accepted | Not recorded |

One ordinary word would have done as well. With `--topics "nurses,scheduling app"` the script says that no venue lists "scheduling app", and the same two journals come first and second. In third place is a journal on teacher education, which shows how soon the list leaves the field.

That is a lead, not a ranking of the field. Two general journals cannot show what else there is, and a longer list from the model's memory would not be backed by any entry. A librarian or a colleague in nursing is the better source for the rest.

## Key takeaways

- **The budget decides early.** A budget of zero removed 81 venues, 37 of them for a charge that is owed without open access too, such as a submission fee. Two of the best-known names stay, but behind every venue on the subject that the budget covers.
- **Read the warning before the list.** The first places can look like an answer when the entries hardly cover half of the subject.
- **The topic words decide what is seen.** Two nursing topics brought in two journals that the first description had missed.
- **Free to publish and open at once are two questions.** A subscription journal can satisfy the first and fail the second.
- **A blank is information.** Nothing recorded about interview studies means the author should look at recent issues, not that the method is welcome or unwelcome.
- **Read the cost line yourself.** List prices, institutional agreements and costs marked "unknown" are not settled by a filter.

## License

This use case is licensed under [CC BY-SA 4.0](../LICENSE).
