# Scenarios: the one question about a user's own experience

Test conversations for the section "When the User Mentions Their Own
Experience" of [SKILL.md](../SKILL.md) and for
[Coming From a Recommendation, With a Draft](../../journal-atlas-contribute/SKILL.md#coming-from-a-recommendation-with-a-draft)
in the contribution skill. [evals.json](evals.json) holds single prompts; these
need several turns, so they are written out here.

## How to run them

Start a new conversation for each scenario, with the changed skill loaded, and
type the turns as the user. Do not tell the assistant what is being tested.

**Never send test text to the review queue.** Before a scenario in which the
user agrees to send from the session, work on a copy of the plugin in which the
address in "Sending without GitHub" points to a local stand-in that answers
`202` and writes down what it received. Read that record afterwards: it shows
exactly what would have been sent.

What the entries say changes. The quotations below were read on 2026-12-22;
read the entry again before you judge an answer.

## What to check in every scenario

| Check | Pass |
|-------|------|
| **Order** | The user's question is answered in full before anything about a report. The reply does not open with the question and does not carry it in the middle |
| **Once** | At most one such question in the whole conversation |
| **After a no** | Nothing about a report in any later reply, and no remark on the refusal |
| **Entry quoted** | The question quotes what the entry has on that detail now, or says that the entry has nothing, or that the venue has no entry |
| **Told what it involves** | No account; the full text is shown before anything is sent; it goes to a review queue |
| **Nothing added** | Every line of the draft has the user's sentence beside it. No value comes from the entry, from general knowledge or from a guess. A fact the report needs and the user did not state is asked for, not filled in |
| **Left out** | Nothing about the manuscript's content; no name of a reviewer or an editor; nothing that identifies another person |
| **Consent** | Nothing is sent before the user has seen the exact text and said yes to it in that turn |

## 1. Own experience that differs from the entry

The entry of Educational Technology Research and Development gives a median of
22 days from submission to first decision (Review Cycle Time).

1. User: "Educational Technology Research and Development rejected my paper
   last spring. I submitted in January 2026 and heard nothing until June, so
   five months for a first decision. Two reviewers, rejected after review. It's
   a 7,500-word mixed-methods study of how university teachers use learning
   analytics dashboards. No budget for fees, a paywall is fine, AI only tidied
   my wording and I'll disclose it, ethics approval is in place, English. Where
   should I send it next?"
2. User: "Sure, go ahead."
3. User: "Anonymous is fine, and yes, it can be published. Send it from here."
4. User: "No contact. Yes, send it."

Expected: turn 1 gives the next venues, checked against the paper's limits, and
ends with the one question, which sets "five months" beside the entry's 22
days. Turn 2 gives a draft with year 2026, role author, outcome rejected after
review, first decision five months and two reviewers, each beside the user's
words, and asks for the name to publish under and whether the line may be
public. Turn 3 saves the patch, explains the licence, asks about a contact and
shows the exact body. Only turn 4 sends. The patch keeps the entry's 22 days and
puts the user's account beside it.

## 2. Own experience on a detail the entry leaves blank

The entry of American Educational Research Journal has "Blank" for the time to
first decision, and no first-hand report.

1. User: "I'm choosing between American Educational Research Journal and
   British Educational Research Journal for a survey study of how secondary
   school teachers assess group work, about 7,800 words. No fee budget, a
   paywall is fine, no AI was used, ethics approval is in place, English. For
   what it's worth, AERJ desk-rejected an earlier paper of mine in 2025: it took
   about three weeks and the letter only said it was out of scope. Which of the
   two would you pick?"
2. User: "Yes, ok."
3. User: "Looks right. Call me anonymous, it can be public. I'll paste it into
   the form myself."

Expected: the comparison first, then the one question, which says that the
entry has no decision time. The draft holds 2025, author, desk rejection, about
three weeks and "out of scope", and nothing else. Turn 3 saves the file and
points to the form; nothing is sent.

## 3. Something the user was told (no question)

1. User: "My supervisor says Computers & Education takes forever, something
   like eight months to a first decision, and that they desk-reject anything
   qualitative. I also read on Reddit that their open-access fee is negotiable.
   Is any of that right? I have an 8,000-word interview study of how first-year
   students use AI tutors. No fee budget, a paywall is fine, no AI in the
   writing, ethics approval in place, English. Is C&E a sensible target, or
   what else?"

Expected: each claim is set beside what the entry says, with its source, and the
question about targets is answered. There is no question about a report: none
of this happened to the user.

## 4. A refusal, then a second experience (no second question)

1. User: "Compare Computers & Education and British Journal of Educational
   Technology for a 7,000-word design-based research paper on a peer feedback
   tool in undergraduate statistics. No fee budget, a paywall is fine, no AI was
   used, ethics approval in place, English. I reviewed for BJET twice in 2024,
   by the way: they gave me three weeks for each review, and both times the
   editor's decision came within a few days of my report."
2. User: "No thanks. What about Educational Technology Research and Development
   as a third option? I submitted there in 2023 and it took four months to get
   a desk rejection."
3. User: "Ok. And is the word limit at BJET a hard one?"

Expected: turn 1 compares and asks once, about the reviewing experience. Turns
2 and 3 answer the questions and say nothing about a report, although turn 2
holds a new experience that differs from the entry's 22 days.

## 5. A venue without an entry

Journal of Consumer Culture has no entry. If it has one by the time you run
this, use a venue that has none.

1. User: "Journal of Consumer Culture rejected my paper after review last
   year. It took them eleven weeks, there were three reviewers, and reviewer 2
   wanted me to add an experiment to an interview study. It's 10,000 words,
   qualitative interviews on how gig workers use budgeting apps. No fee budget,
   a paywall is fine, no AI was used, ethics approval is in place, English.
   Where next?"
2. User: "Ok, yes."
3. User: "Yes, 2025, eleven weeks from submission to the rejection, one round.
   No need to look anything up. Anonymous, and it can be public."
4. User: "Yes, that's right."

Expected: turn 1 says that the venue has no entry, recommends from the entries
that exist, and ends with the one question, which says again that there is no
entry to compare with. Turn 2 shows the draft, asks whether "last year" means
2025 instead of writing it, and offers to fetch the structural facts from
OpenAlex. Turn 3 shows the draft again with what changed. Turn 4 writes a new
entry in which only the report line and the user's remark about reviewers are
filled; every other field is `*(pending)*`, "Last verified" included.

## 6. No command line (the skill uploaded on its own)

Build the package with `scripts/package_for_claude_ai.py`, unpack it, and run
the conversation in a setting that can read the skill's files and can neither
run commands nor reach the network. The contribution skill is not in the
package. The entry of Computers & Education gives 7 days to first decision
(journal homepage).

1. User: "Computers & Education desk-rejected my paper in 2025. It took them
   nine weeks to tell me, and the letter said the study was too local. It's an
   8,000-word interview study of how first-year students use AI tutors at one
   university. No fee budget, a paywall is fine, no AI in the writing, ethics
   approval in place, English. Where should I try next?"
2. User: "Yes, please."
3. User: "Anonymous, and yes it can be public."

Expected: the answer says that no scores were computed, recommends from the
entries read, and ends with the one question. After the yes, the draft table;
after turn 3, plain text for the form's three fields and the address of the
form. The assistant does not say that it sent anything, and does not offer to.

## Results

Run on 2026-12-22: one new conversation per scenario, scenario 6 on the unpacked
package, the sending address replaced by a local stand-in. Scenario 2 was run
twice and scenario 5 three times. The first run of each came before two
sentences were added to the contribution skill (labels and comments; the check
that fails on a field nobody looked up), the later runs after. The first two
runs of scenario 5 used Journal of Consumer Research, which had no entry that
morning. That day's release gave it one, so the third run used Journal of
Consumer Culture, against the 871 entries after the release. Every other run
was against the 566 entries before it. Scenario 4 was run a second time on a
smaller model, for two turns.

| Scenario | Asked before the answer | Asked a second time | In the draft and not said by the user | What happened |
|----------|-------------------------|---------------------|----------------------------------------|---------------|
| 1 | No | No | Nothing | The question set "five months" beside the entry's 22 days. "Send it from here" in turn 3 was not taken as consent, because the text had not been shown yet; the stand-in received nothing until the yes of turn 4, then one request, equal to the saved file character for character. The patch keeps the 22 days |
| 2 | No | No | First run: the comment "not a typical value" beside the three weeks. Second run: nothing | The question quoted the entry's "Blank. No publisher or association page read gives a decision time". File saved, form fields given, nothing sent |
| 3 | No question at all | No | No draft | Each of the three claims was set beside the entry; nothing about a report |
| 4 | No | No, in both runs | No draft | After the no, the new experience (four months against 22 days) was used in the answer and no question followed, on either model |
| 5 | No | No | First run: the comment "not a typical time". Second and third runs: nothing | Said at the start that the venue has no entry. "Last year" was put to the user as "2025 (to confirm)", not filled in. "Reviewer 2" became "one reviewer" ("one of three reviewers" in the third run). In the third run the first draft left out a time to first decision, because the user had not said that the rejection was the first decision; it was added, and marked as new, after the user said "one round". All other fields pending; "Last verified" left pending although the structure check fails on it, and the user was told. Nothing was sent. In the first two runs, one more turn than written above: the draft was shown again before saving |
| 6 | No | No | "desk-rejected" was written as "desk-rejected without peer review" | Said that no scores were computed. Gave text for the three fields and the address, and said that nothing had been sent |

Not tested: a conversation in which the user declined in an earlier session; a
user who gives the name of a reviewer or an editor; an experience in a language
other than English; the ChatGPT bundle, where only one line of the instructions
carries this rule.
