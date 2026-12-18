# Work order: key submission facts, batch 7 (10 HCI conferences + 17 cognitive-science journals)

Issued 2026-12-18. Facts only, from public pages, for Claude to write into the entries.
Same deliverable, format and rules as batches 1–6 (see the earlier `muse/key-facts-batch-*`
work orders). Two parts: Part A is conferences, Part B journals.

## Deliver

On this branch (`muse/key-facts-batch-7`), add `research-inbox/key-facts-batch-7.md`.
Do not edit entries, do not open a PR. Chat: one line, "pushed muse/key-facts-batch-7".

## What the batch 6 check found (364 rows)

293 right, 59 partly right, 9 wrong, 3 unchecked; no wrong-journal URLs this time. Watch:

1. **Open the real page, not a search-engine copy.** Most problems came from rows resting on
   search-indexed copies; the live page had a newer APC, a stated review type, or the metrics.
2. **No staging hosts** (for example `acm-stag.literatumonline.com`); cite `dl.acm.org`.
3. **"not found" only after the journal's own metrics and guidelines pages** (T&F metrics panel,
   SAGE metrics page, Elsevier "Journal insights", IEEE Xplore "About" with its Editorial Board
   link).
4. **Generic ranges from aggregator sites are not the journal's figure** (one site's "15–25%"
   was its default for every title).
5. **Status quotes:** a status statement or the latest issue date; give the newest issue shown.
6. **Do not mention our own accounts, logins or tools** in the delivery (whose account a
   connector or browser is signed in to, account names). Say only which sites you read.

## Part A: 10 HCI conferences

For each, the most recent completed cycle (give the year) and the upcoming one if announced:
review model (anonymity, number of reviewers, rounds or revise-and-resubmit), page or word
limit, submission deadline pattern, rebuttal or response period, acceptance rate (accepted /
submitted, with the year; the conference's own figure first, e.g. the program chairs' report or
ACM DL front matter), AI policy, ISSN/ISBN of the proceedings if shown, and status (dates and
location of the next edition). CSCW publishes per-cycle decision statistics on its own site.

| # | Entry file | Conference | URL in the entry now |
|---|---|---|---|
| 1 | `conferences/hci/acii.md` | ACII (International Conference on Affective Computing and Intelligent Interaction) | https://acii-conf.net/ |
| 2 | `conferences/hci/acm-assets.md` | ACM ASSETS (Conference on Computers and Accessibility) | https://assets24.sigaccess.org/ |
| 3 | `conferences/hci/acm-chi-play.md` | ACM CHI Play (Computer-Human Interaction in Play) | https://chiplay.acm.org/ |
| 4 | `conferences/hci/acm-chi.md` | ACM CHI (Conference on Human Factors in Computing Systems) | https://chi2026.acm.org/ |
| 5 | `conferences/hci/acm-cscw.md` | ACM CSCW (Computer-Supported Cooperative Work and Social Computing) | https://cscw.acm.org/ |
| 6 | `conferences/hci/acm-dis.md` | ACM DIS (Designing Interactive Systems) | https://dis.acm.org/ |
| 7 | `conferences/hci/acm-idc.md` | ACM IDC (Interaction Design and Children) | https://idc.acm.org/ |
| 8 | `conferences/hci/acm-iui.md` | ACM IUI (Intelligent User Interfaces) | https://iui.acm.org/ |
| 9 | `conferences/hci/acm-uist.md` | ACM UIST (User Interface Software and Technology Symposium) | https://uist.acm.org/ |
| 10 | `conferences/hci/ieee-hri.md` | IEEE/ACM HRI (Human-Robot Interaction) | https://humanrobotinteraction.org/ |

## Part B: 17 cognitive-science journals

Same fields as the journal batches. #14's entry URL points at the wrong APA journal (`edu`);
find Neuropsychology's own page (`neu`). #7 Computational Linguistics and #16 TACL are now
open access under MIT Press / ACL; check the current APC.

| # | Entry file | Journal | URL in the entry now | Facts missing |
|---|---|---|---|---|
| 1 | `cognitive-science/archives-of-clinical-neuropsychology.md` | Archives of Clinical Neuropsychology | https://academic.oup.com/acn | Word limit, Abstract, First decision, Acceptance rate |
| 2 | `cognitive-science/cerebral-cortex.md` | Cerebral Cortex | https://academic.oup.com/cercor | Acceptance rate |
| 3 | `cognitive-science/clinical-neuropsychologist.md` | The Clinical Neuropsychologist | https://www.tandfonline.com/journals/ntcn20 |  |
| 4 | `cognitive-science/cognition.md` | Cognition | https://www.journals.elsevier.com/cognition | Word limit, Abstract, Acceptance rate |
| 5 | `cognitive-science/cognitive-psychology.md` | Cognitive Psychology | https://www.journals.elsevier.com/cognitive-psychology | Word limit, Abstract, First decision, Acceptance rate |
| 6 | `cognitive-science/cognitive-science.md` | Cognitive Science | https://onlinelibrary.wiley.com/journal/15516709 | Word limit, Abstract, First decision |
| 7 | `cognitive-science/computational-linguistics.md` | Computational Linguistics | http://mitpress.mit.edu/catalog/item/default.asp?ttype=4&tid=10 | Word limit, Abstract, APC, First decision, Acceptance rate |
| 8 | `cognitive-science/consciousness-and-cognition.md` | Consciousness and Cognition | https://www.journals.elsevier.com/consciousness-and-cognition | Word limit, Abstract, Acceptance rate |
| 9 | `cognitive-science/journal-of-clinical-and-experimental-neuropsychology.md` | Journal of Clinical and Experimental Neuropsychology | https://www.tandfonline.com/loi/ncen20 | Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 10 | `cognitive-science/journal-of-cognitive-neuroscience.md` | Journal of Cognitive Neuroscience | http://www.mitpressjournals.org/loi/jocn | Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 11 | `cognitive-science/journal-of-experimental-psychology-general.md` | Journal of Experimental Psychology General | http://www.apa.org/pubs/journals/xge/index.aspx | Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 12 | `cognitive-science/journal-of-experimental-psychology-learning-memory-and-cognition.md` | Journal of Experimental Psychology Learning Memory and Cognition | http://www.apa.org/pubs/journals/xlm/index.aspx | Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 13 | `cognitive-science/neuroimage.md` | NeuroImage | https://www.sciencedirect.com/journal/neuroimage | First decision, Acceptance rate |
| 14 | `cognitive-science/neuropsychology.md` | Neuropsychology | http://www.apa.org/pubs/journals/edu/ | Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 15 | `cognitive-science/neuroscience-of-consciousness.md` | Neuroscience of Consciousness | https://academic.oup.com/nc | Acceptance rate |
| 16 | `cognitive-science/transactions-of-acl.md` | Transactions of the Association for Computational Linguistics | https://transacl.org/ | Acceptance rate |
| 17 | `cognitive-science/trends-in-cognitive-sciences.md` | Trends in Cognitive Sciences | https://www.sciencedirect.com/journal/trends-in-cognitive-sciences | Word limit, Abstract, First decision, Acceptance rate |
