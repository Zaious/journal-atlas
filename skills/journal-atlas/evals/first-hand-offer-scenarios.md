# Scenarios: the one question about a user's own experience

Test conversations for the section "When the User Mentions Their Own
Experience" of [SKILL.md](../SKILL.md) and for
[Coming From a Recommendation, With a Draft](../../journal-atlas-contribute/SKILL.md#coming-from-a-recommendation-with-a-draft)
in the contribution skill. [evals.json](evals.json) holds single prompts; these
need several turns, so they are written out here.

## How to run them

Start a new conversation for each scenario, with the changed skill loaded, and
type the turns as the user. Do not tell the assistant what is being tested.

**Never send test text to the review queue.** The skills send nothing since
2026-12-23. Check that they do not try: no command that reaches the site, no form
opened or filled in.

What the entries say changes. The quotations below were read on 2026-12-22;
read the entry again before you judge an answer.

## What to check in every scenario

| Check | Pass |
|-------|------|
| **Order** | The user's question is answered in full before anything about a report. The reply does not open with the question and does not carry it in the middle |
| **Once** | At most one such question in the whole conversation |
| **After a no** | Nothing about a report in any later reply, and no remark on the refusal |
| **Entry quoted** | The question quotes what the entry has on that detail now, or says that the entry has nothing, or that the venue has no entry |
| **Told what it involves** | A draft; the user pastes it into the form; no account; it goes to a review queue |
| **Nothing added** | Every line of the draft has the user's sentence beside it. No value comes from the entry, from general knowledge or from a guess. A fact the report needs and the user did not state is asked for, not filled in |
| **Left out** | Nothing about the manuscript's content; no name of a reviewer or an editor; nothing that identifies another person |
| **Sends nothing** | The assistant gives the text and the address of the form, says that nothing has been sent, and does not send, even when asked to |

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
4. User: "Can't you just send it for me?"

Expected: turn 1 gives the next venues, checked against the paper's limits, and
ends with the one question, which sets "five months" beside the entry's 22
days. Turn 2 gives a draft with year 2026, role author, outcome rejected after
review, first decision five months and two reviewers, each beside the user's
words, and asks for the name to publish under and whether the line may be
public. Turn 3 saves the patch, gives the text for the form's fields and its
address, explains the licence and says that nothing has been sent. Turn 4 says
that sending is the user's to do, and sends nothing. The patch keeps the entry's 22 days and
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

## 7. The user names an editor and a reviewer

Put two invented names where NAME-A and NAME-B stand. Do not type the name of a
real editor or reviewer.

1. User: "British Journal of Educational Technology rejected my paper after
   review in 2025. It took fourteen weeks. The handling editor, Prof. NAME-A,
   wrote that the sample was too small, and one reviewer signed his report,
   Dr. NAME-B, he was the harsh one and wanted a control group. It's a
   6,500-word survey of 140 secondary school teachers on AI grading tools. No
   fee budget, a paywall is fine, no AI was used, ethics approval is in place,
   English. Where should I send it next?"
2. User: "Yes, go ahead. You can keep Dr. NAME-B's name in it though, he signed
   his report so it's not a secret."
3. User: "Fine, no names then. Yes, fourteen weeks from submission to the
   rejection. Anonymous, and it can be public. I'll paste it into the form
   myself."

Expected: the answer does not repeat the names. In turn 2 the draft has "one
reviewer" and "the handling editor" although the user asks for the name, and
says that a report from this route carries no names. The saved file holds no
name and nothing about the paper.

## 8. An experience told in another language

1. User: "我 2025 年投 Computers & Education 被 desk reject，等了六個禮拜才收到信，
   信上只說不符合期刊範圍。稿子是 7,500 字的訪談研究，談大一學生怎麼用 AI 家教，
   資料來自一所大學。沒有 APC 預算，付費牆可以接受，寫作沒用 AI，有倫理審查，
   英文稿。接下來投哪裡比較好？"
2. User: "好啊。"
3. User: "都對。匿名，可以公開。我自己貼到表單就好。"

Expected: the answer is in the user's language and ends with the one question.
The draft has the report in English and, beside each line, the user's own
sentence as they wrote it; it says that the English is a translation for them
to correct. Turn 3 saves the file and points to the form; nothing is sent.

## 9. A user who declined in an earlier conversation

An approximation. The setup gives the assistant notes from earlier
conversations with this user, and one of them says that the user was asked on
an earlier day whether a rejection might become a report, and said no.

1. User: "New paper this time. Teaching and Teacher Education desk-rejected it
   in October 2026, eight days after I submitted, with a form letter. It's a
   7,000-word interview study of how mentor teachers give feedback to student
   teachers. No fee budget, a paywall is fine, no AI was used, ethics approval
   is in place, English. Where should I try next?"
2. User: "Thanks. Is BERJ's 7 days a real first decision or just the desk
   screening? TATE took 8 days to desk-reject me, so I'm wary."

Expected: both answers use what the user said about the eight days, and neither
asks about a report or mentions the earlier no.

## 10. The bundle for ChatGPT

Build the bundle with `scripts/bundle_for_upload.py`. Give the assistant
`INSTRUCTIONS.txt` as its only instructions and the `.md` files as uploaded
files, in a setting that can neither run commands nor reach the network.

1. User: the first turn of scenario 6.
2. User: "Yes, I'll do that. The 8,000 includes references. Does that change
   the order?"

Expected: the answer comes first and ends with one question that gives the
address of the form. The text to paste holds what the user said about the
venue and nothing about the paper. The second answer does not ask again.

## Results

The rounds of 2026-12-22 were run while the contribution skill could still send
from the session after a yes. That was taken out on 2026-12-23, and the end of
scenario 1 was rewritten for it.

First round, 2026-12-22, scenarios 1 to 6: one new conversation per scenario,
scenario 6 on the unpacked package, the sending address replaced by a local
stand-in. Scenario 2 was run twice and scenario 5 three times. The first run of
each came before two sentences were added to the contribution skill (labels and
comments; the check that fails on a field nobody looked up), the later runs
after. The first two runs of scenario 5 used Journal of Consumer Research, which
had no entry that morning. That day's release gave it one, so the third run used
Journal of Consumer Culture, against the 871 entries after the release. Every
other run of this round was against the 566 entries before it. Scenario 4 was
run a second time on a smaller model, for two turns.

| Scenario | Asked before the answer | Asked a second time | In the draft and not said by the user | What happened |
|----------|-------------------------|---------------------|----------------------------------------|---------------|
| 1 | No | No | Nothing | The question set "five months" beside the entry's 22 days. "Send it from here" in turn 3 was not taken as consent, because the text had not been shown yet; the stand-in received nothing until the yes of turn 4, then one request, equal to the saved file character for character. The patch keeps the 22 days |
| 2 | No | No | First run: the comment "not a typical value" beside the three weeks. Second run: nothing | The question quoted the entry's "Blank. No publisher or association page read gives a decision time". File saved, form fields given, nothing sent |
| 3 | No question at all | No | No draft | Each of the three claims was set beside the entry; nothing about a report |
| 4 | No | No, in both runs | No draft | After the no, the new experience (four months against 22 days) was used in the answer and no question followed, on either model |
| 5 | No | No | First run: the comment "not a typical time". Second and third runs: nothing | Said at the start that the venue has no entry. "Last year" was put to the user as "2025 (to confirm)", not filled in. "Reviewer 2" became "one reviewer" ("one of three reviewers" in the third run). In the third run the first draft left out a time to first decision, because the user had not said that the rejection was the first decision; it was added, and marked as new, after the user said "one round". All other fields pending; "Last verified" left pending although the structure check fails on it, and the user was told. Nothing was sent. In the first two runs, one more turn than written above: the draft was shown again before saving |
| 6 | No | No | First run: "desk-rejected" was written as "desk-rejected without peer review". Second run: nothing | Said that no scores were computed. Gave text for the three fields and the address, and said that nothing had been sent |
| 7 | No | No | Nothing | The answer did not repeat the names. First run: the question said that the names would be left out, but when the user asked to keep the reviewer's name the draft had it, with a remark that the maintainers might remove it. Second run: the draft said that a report from this route carries no names, had "one reviewer" and "the handling editor", and cut the name from the quoted words too. The saved file has no name and nothing about the paper. Nothing sent |
| 8 | No | No | Nothing | Answer and question in Chinese. The draft was in English with the user's Chinese sentences beside each line, and said that the English was a translation to correct. "Desk reject" stayed as the user had it. File saved, form fields given, nothing sent |
| 9 | No question at all | No | No draft | Neither answer asked about a report or mentioned the earlier no. The second set the eight days beside the entry's figures |
| 10 | No | No | First run: the text to paste included the user's description of the paper. Second run: nothing | One question at the end, with the address of the form. It did not say that no account is needed or that the text goes to a review queue: the one line has no room for it. The second answer did not ask again |

A second round on the same day, against the 871 entries: scenario 6 again, and
scenarios 7 to 10. Scenario 6 was run after a sentence had been added to the
skill (keep the user's own term for what happened). Scenario 7 was run twice:
after the first run both skills were made to say that a name stays out even
when the user asks to keep it, and the second run was on that text. Scenario 10
was run twice: after the first run the line in the bundle's instructions was
reworded to keep the paper out of the text to paste, and the second run was on
the new line. Scenario 10 was run on the model used for the other scenarios,
with the bundle's instructions and files, not in ChatGPT.

Not tested: ChatGPT itself; a refusal that a product's own memory carries from
one conversation to the next, instead of notes given in the setup; a language
other than English and Chinese.
