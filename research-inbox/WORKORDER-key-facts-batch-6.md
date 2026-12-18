# Work order: key submission facts, batch 6 (HCI journals, 28 Estimated entries)

Issued 2026-12-18. Facts only, from public pages, for Claude to write into the entries.
Same deliverable, format and rules as batches 1â€“5 (see the work orders on the earlier
`muse/key-facts-batch-*` branches). Psychology is finished; this batch is the 28 Estimated
journals in the HCI folder. Many already have some facts; the table lists only what is missing,
but still give Status, ISSNs, AI policy, open calls and editorial board page for every entry.

## Deliver

On this branch (`muse/key-facts-batch-6`), add `research-inbox/key-facts-batch-6.md`.
Do not edit entries, do not open a PR. Chat: one line, "pushed muse/key-facts-batch-6".

## What the batch 5 check found (313 rows checked against their pages)

202 right, 68 partly right, 11 wrong, 32 unchecked (30 of them because APA served a CAPTCHA
to every reader that day; not your error). Please watch these:

1. **Journal code in the URL, again.** One row cited another journal's ScienceDirect page and
   its deadlines. Confirm the journal title on the page you cite.
2. **Journal's own figure before a third-party one** (Springer metrics box, Elsevier "Journal
   insights", T&F and SAGE metrics pages, IEEE and ACM journal pages).
3. **Publisher-wide APCs:** say so in the value (for example "Elsevier list price for this
   journal" or "ACM OA fee, all journals").
4. **Calls for papers:** describe a call without the honoree's or guest editors' names.
5. **Names next to ISSNs:** some homepages print the editor between or beside the ISSNs;
   quote the ISSNs on their own.
6. **Status quotes must be status statements** (not aims text, copyright lines or download
   counts). If nothing on the page says the journal is active, cite the latest issue date.
7. **Quotes under 200 characters**, counted.

## HCI notes

- ACM journals (PACM HCI, IMWUT, TACCESS, TOCHI, THRI, Interactions): the ACM Digital Library
  journal page and the ACM "author guidelines" / "journal homepage" usually state review type,
  first-decision or turnaround figures and sometimes acceptance rates. Old URLs such as
  `tochi.acm.org` may redirect; cite the page you actually read.
- IEEE (Access, Pervasive Computing, Affective Computing, THMS): IEEE Access states its review
  model and decision time on its own site; the others use the IEEE Author Center and the
  journal's computer.org or ieee.org page.
- CSCW conference-journal (PACM CSCW) acceptance rates are published per cycle; give the year.
- Conference-style figures belong to the journal only if the page says so.

## The 28 entries

Entry files are under `skills/journal-atlas/references/journals/`.

| # | Entry file | Journal | URL in the entry now | Facts missing |
|---|---|---|---|---|
| 1 | `hci/acm-interactions.md` | ACM Interactions | https://interactions.acm.org | Acceptance rate |
| 2 | `hci/acm-pacm-cscw.md` | Proceedings of the ACM on Human-Computer Interaction ¡X CSCW (PACM CSCW) | https://dl.acm.org/journal/pacmhci | First decision |
| 3 | `hci/acm-pacm-imwut.md` | Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies (IMWUT) | https://dl.acm.org/journal/imwut | First decision, Acceptance rate |
| 4 | `hci/acm-transactions-on-accessible-computing.md` | ACM Transactions on Accessible Computing | https://dl.acm.org/journal/taccess | First decision, Acceptance rate |
| 5 | `hci/acm-transactions-on-computer-human-interaction.md` | ACM Transactions on Computer-Human Interaction | http://tochi.acm.org/ | Abstract, First decision, Acceptance rate |
| 6 | `hci/acm-transactions-on-human-robot-interaction.md` | ACM Transactions on Human-Robot Interaction | https://dl.acm.org/journal/thri | First decision, Acceptance rate |
| 7 | `hci/behaviour-and-information-technology.md` | Behaviour & Information Technology | https://www.tandfonline.com/toc/tbit20/current | Word limit, Abstract, APC, Acceptance rate |
| 8 | `hci/computer-supported-cooperative-work-cscw.md` | Computer Supported Cooperative Work (CSCW) | https://www.springer.com/journal/10606 | Word limit, Abstract, First decision |
| 9 | `hci/design-issues.md` | Design Issues | http://www.mitpressjournals.org/loi/desi | Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 10 | `hci/design-studies.md` | Design Studies | https://www.journals.elsevier.com/design-studies | Word limit, Abstract, First decision, Acceptance rate |
| 11 | `hci/entertainment-computing.md` | Entertainment Computing | https://www.journals.elsevier.com/entertainment-computing | Word limit, Abstract, First decision, Acceptance rate |
| 12 | `hci/frontiers-in-computer-science.md` | Frontiers in Computer Science ¡X Human-Media Interaction | none | Word limit, Abstract, APC, First decision |
| 13 | `hci/human-computer-interaction.md` | Human-Computer Interaction (Journal) | https://www.tandfonline.com/toc/hhci20/current | Word limit, Abstract, APC, First decision, Acceptance rate |
| 14 | `hci/human-factors.md` | Human Factors | https://journals.sagepub.com/home/hfs | Word limit, Abstract, First decision, Acceptance rate |
| 15 | `hci/ieee-access.md` | IEEE Access | http://ieeexplore.ieee.org/servlet/opac?punumber=6287639 | Abstract |
| 16 | `hci/ieee-pervasive-computing.md` | IEEE Pervasive Computing | https://www.computer.org/csdl/magazine/pc | First decision, Acceptance rate |
| 17 | `hci/ieee-transactions-on-affective-computing.md` | IEEE Transactions on Affective Computing | http://ieeexplore.ieee.org/servlet/opac?punumber=5165369 | Word limit, Abstract, Access model, APC, First decision, Acceptance rate |
| 18 | `hci/ieee-transactions-on-human-machine-systems.md` | IEEE Transactions on Human-Machine Systems | http://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=6221037 | Word limit, Abstract, Access model, APC, Acceptance rate |
| 19 | `hci/interaction-studies.md` | Interaction Studies | https://benjamins.com/catalog/is | Word limit, Abstract, APC, First decision, Acceptance rate |
| 20 | `hci/international-journal-of-child-computer-interaction.md` | International Journal of Child-Computer Interaction | https://www.journals.elsevier.com/international-journal-of-child-computer-interaction | Word limit, Abstract, First decision, Acceptance rate |
| 21 | `hci/international-journal-of-design.md` | International Journal of Design | https://www.ijdesign.org/ | First decision, Acceptance rate |
| 22 | `hci/international-journal-of-human-computer-interaction.md` | International Journal of Human-Computer Interaction | https://www.tandfonline.com/toc/hihc20/current | Word limit, Abstract, APC, First decision, Acceptance rate |
| 23 | `hci/international-journal-of-human-computer-studies.md` | International Journal of Human-Computer Studies | https://www.journals.elsevier.com/international-journal-of-human-computer-studies | Word limit, First decision, Acceptance rate |
| 24 | `hci/international-journal-of-social-robotics.md` | International Journal of Social Robotics | https://www.springer.com/journal/12369 | Word limit, Abstract, First decision |
| 25 | `hci/journal-of-design-history.md` | Journal of Design History | https://academic.oup.com/jdh | First decision, Acceptance rate |
| 26 | `hci/multimodal-technologies-and-interaction.md` | Multimodal Technologies and Interaction | http://www.mdpi.com/journal/mti | Word limit, Abstract, Acceptance rate |
| 27 | `hci/nature-machine-intelligence.md` | Nature Machine Intelligence | https://www.nature.com/natmachintell/ | Word limit, Abstract, Acceptance rate |
| 28 | `hci/personal-and-ubiquitous-computing.md` | Personal and Ubiquitous Computing | http://www.springer.com/computer/hci/journal/779 | Word limit, Abstract, Acceptance rate |
