# Work order: key submission facts, batch 1 (psychology + HCI, 38 entries)

Issued 2026-12-18. Facts only, from public pages, for Claude to write into the entries.

## Why these 38

Each journal's page on the website opens with that journal's own submission facts.
These 38 entries have fewer than three of them, so their pages are kept out of
search indexes. Filling the facts below from the journal's or publisher's own pages
is what moves them in.

## What to deliver

On this branch (`muse/key-facts-batch-1`), add one file:
`research-inbox/key-facts-batch-1.md`. Do not edit any entry file. Do not open a PR.
When it is pushed, the chat message is one line: "pushed muse/key-facts-batch-1".

Same format as the facts table for JHTR, Data & Policy and Artificial Life
(2026-12-17): one `##` section per journal, numbered as in the list below, and a
table with columns `field | value | verbatim quote | URL | accessed date`.

## Fields, for each journal

| field | what counts |
|---|---|
| Status | active, ceased (give the last volume/year), or renamed (give the new title and its URL). If ceased, stop there: no other rows for that journal. |
| Homepage | the current journal page on the publisher's site |
| Peer review type | e.g. single-anonymous, double-anonymous, open; quote the page |
| Word limit | for the main research-article type; say whether references are included if the page says |
| Abstract limit | words |
| Open access model | subscription with hybrid OA option / fully OA (gold) / diamond |
| APC | amount with currency symbol (e.g. `$3,450`, `£2,490`), or "none" if the page says so |
| Time to first decision | only if the journal or publisher page states it |
| Acceptance rate | only if the journal or publisher page states it (APA journals publish theirs in an annual statistics report) |
| AI policy | the journal's own wording if it has one; otherwise the publisher's policy, labelled "publisher-wide", with its URL |

Rules, as before:
- Quote exactly. "not found" when the page does not state it. Never a guess.
- Figures from third-party sites (SciRev, LetPub, Scimago, etc.) go in a row marked
  `third-party`, never in place of a journal-stated figure. No Impact Factor figures.
- Quotes under 200 characters; cut to the sentence that carries the fact.
- Nothing about any manuscript, submission or person. Write about the journal only.
- Several of these titles are likely ceased or renamed (e.g. Journal of Abnormal and
  Social Psychology, Journal of Consulting Psychology, Journal of Mental Science,
  Psychonomic Science, Contemporary Psychology / PsycCRITIQUES, Psychiatric Bulletin,
  ACM SIGCHI Bulletin). Confirm status with a source and stop.

## The 38 entries

Entry files are under `skills/journal-atlas/references/journals/`. "Facts missing" is
what the entry's page lacks today; fill those first.

| # | Entry file | Journal | URL in the entry now | Facts missing |
|---|---|---|---|---|
| 1 | `hci/acm-sigchi-bulletin.md` | ACM SIGCHI Bulletin | none | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 2 | `hci/acm-transactions-on-computing-education-toce.md` | ACM Transactions on Computing Education (TOCE) | none | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 3 | `hci/acm-transactions-on-social-computing.md` | ACM Transactions on Social Computing | none | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 4 | `hci/codesign-international-journal-of-cocreation-in-design-and-the-arts.md` | CoDesign (International Journal of CoCreation in Design and the Arts) | https://www.tandfonline.com/toc/ncdn20/current | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 5 | `hci/digital-creativity.md` | Digital Creativity | https://www.tandfonline.com/toc/ndcr20/current | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 6 | `hci/electronic-workshops-in-computing-ewic.md` | Electronic Workshops in Computing (eWiC) | http://ewic.bcs.org/ | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 7 | `hci/information-technology-and-disabilities.md` | Information Technology and Disabilities | http://people.rit.edu/easi/itd.htm | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate, AI policy |
| 8 | `hci/international-journal-of-virtual-reality-ijvr.md` | International Journal of Virtual Reality (IJVR) | http://www.ijvr.org/web/platform/home | Review, Word limit, Abstract, APC, First decision, Acceptance rate |
| 9 | `psychology/american-journal-of-psychotherapy.md` | American Journal of Psychotherapy | http://www.ajp.org/ | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 10 | `psychology/american-psychologist.md` | American Psychologist | http://www.apa.org/pubs/journals/amp/index.aspx | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 11 | `psychology/bulletin-de-psychologie.md` | Bulletin de psychologie | http://www.bulletindepsychologie.net/vente | Review, Word limit, Abstract, Access model, APC, First decision, AI policy |
| 12 | `psychology/clinical-psychology-forum.md` | Clinical Psychology Forum | none | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 13 | `psychology/contemporary-psychology-apa-review-of-books.md` | Contemporary Psychology (APA Review of Books) | http://www.apa.org/pubs/databases/psyccritiques/index.aspx | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 14 | `psychology/development-and-psychopathology.md` | Development and Psychopathology | http://journals.cambridge.org/action/displayJournal?jid=DPP | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 15 | `psychology/international-journal-of-group-psychotherapy.md` | International Journal of Group Psychotherapy | https://www.tandfonline.com/toc/ujgp20/current | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 16 | `psychology/international-journal-of-indian-psychology-ijip.md` | International Journal of Indian Psychology (IJIP) | http://www.ijip.in | Review, Word limit, Abstract, APC, First decision, Acceptance rate |
| 17 | `psychology/international-journal-of-social-psychiatry.md` | International Journal of Social Psychiatry | http://isp.sagepub.com/ | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 18 | `psychology/journal-of-abnormal-and-social-psychology.md` | Journal of Abnormal & Social Psychology | none | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 19 | `psychology/journal-of-child-language.md` | Journal of Child Language | http://journals.cambridge.org/jcl | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 20 | `psychology/journal-of-consulting-psychology.md` | Journal of Consulting Psychology | http://rave.ohiolink.edu/ejournals/issn/00958891 | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 21 | `psychology/journal-of-family-psychology.md` | Journal of Family Psychology | http://www.apa.org/journals/fam/ | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 22 | `psychology/journal-of-learning-disabilities.md` | Journal of Learning Disabilities | http://ldx.sagepub.com/ | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 23 | `psychology/journal-of-mental-science.md` | Journal of Mental Science | https://www.cambridge.org/core/journals/the-british-journal-of-psychiatry/past-title/journal-of-mental-science/all-issues/4F51B1E4B3F81774A5D21EE614CDFD45 | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 24 | `psychology/mental-health-weekly.md` | Mental Health Weekly | https://onlinelibrary.wiley.com/journal/15567583 | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 25 | `psychology/proceedings-of-the-human-factors-and-ergonomics-society-annual-meeting.md` | Proceedings of the Human Factors and Ergonomics Society Annual Meeting | https://us.sagepub.com/en-us/nam/journal/proceedings-human-factors-and-ergonomics-society-annual-meeting | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 26 | `psychology/psyccritiques.md` | PsycCRITIQUES | http://www.apa.org/pubs/databases/psyccritiques/index.aspx | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 27 | `psychology/psychiatric-bulletin.md` | Psychiatric Bulletin | none | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 28 | `psychology/psychoanalytic-psychology.md` | Psychoanalytic Psychology | http://www.apa.org/journals/pap/ | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 29 | `psychology/psychonomic-science.md` | Psychonomic Science | https://link.springer.com/journal/40628/volumes-and-issues | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 30 | `psychology/psychosomatic-medicine-2025-biopsychosocial-science-and-medicine-wolters-kluwer.md` | Psychosomatic Medicine (2025年更名為 Biopsychosocial Science and Medicine；出版社 Wolters Kluwer/Lippincott；美國心身醫學會 American Psychosomatic Society / Society for Biopsychosocial Science and Medicine 官方期刊) | http://www.psychosomaticmedicine.org/ | Peer review, Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 31 | `psychology/psychotherapy-american-psychological-association-division-29.md` | Psychotherapy (American Psychological Association, Division 29 官方期刊) | http://www.apa.org/pubs/journals/pst/index.aspx | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 32 | `psychology/psychotherapy-research.md` | Psychotherapy Research | https://www.tandfonline.com/toc/tpsr20/current | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 33 | `psychology/revue-fran-aise-de-psychanalyse.md` | Revue française de psychanalyse | none | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 34 | `psychology/the-counseling-psychologist.md` | The Counseling Psychologist | http://tcp.sagepub.com/ | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 35 | `psychology/the-international-journal-of-psychoanalysis.md` | The International Journal of Psychoanalysis | https://www.tandfonline.com/toc/ripa20/current | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 36 | `psychology/the-journal-of-general-psychology.md` | The Journal of General Psychology | https://www.tandfonline.com/toc/vgen20/current | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 37 | `psychology/the-journal-of-genetic-psychology-research-and-theory-on-human-development.md` | The Journal of Genetic Psychology: Research and Theory on Human Development | https://www.tandfonline.com/toc/vgnt20/current | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 38 | `psychology/the-psychoanalytic-quarterly.md` | The Psychoanalytic Quarterly | https://www.tandfonline.com/journals/upaq20 | Review, Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
