# Conferences from four lists kept by hand

Conferences of medicine, the sciences, engineering, economics and computing in
[`calls.json`](calls.json) come from four public repositories. People maintain
them by hand and give each conference's own page. This project copies facts from
them: names, dates, places and addresses.

## The lists

| List | Fields | What is taken |
|---|---|---|
| [Conference Map](https://github.com/conference-map/conference-map) (`conference-map`) | medicine, life sciences, engineering, physics, chemistry, earth sciences, mathematics, economics and business, social sciences | Every edition with a date still to come. Its rule: a date comes from the official page and is never estimated |
| [hci-deadlines](https://github.com/hci-deadlines/conf-database) (`hci-deadlines`) | human-computer interaction | Every edition with a date still to come; its maintainers choose the conferences |
| [CCF Deadlines](https://github.com/ccfddl/ccf-deadlines) (`ccfddl`) | computer science | Editions with a date still to come, of conferences rated A, B or C by the China Computer Federation or A*, A or B by CORE. The others are left out |
| [Venue Radar](https://github.com/gon-uri/venue-radar) (`venue-radar`) | machine learning, neuroscience, health informatics, control | Dates that it marks as confirmed. Its estimates, papers for single workshops, calls for members only, and the ICORE and CCF ranks that it quotes are left out |

The computing conferences that have an entry in Journal Atlas are linked to it.
When the entry gives a deadline still to come, the conference is listed from the
entry and not from here. Where two lists have the same edition, the order above
decides. The collector prints every edition on which the entry and a list, or
two lists, give different dates.

## What a record says

- `deadline` is the first date an author has to meet for a round that is still
  open. When an abstract is obligatory and its date has passed, the paper that
  follows is not open to a new author, and the round counts as closed.
- `submit` is `abstract` (an abstract, a digest or a proposal, and the list
  names no date for a paper after it; the conference may still ask for one), `paper`, `late` (the main round has passed; what is left
  is late-breaking work, posters only or another side format) or `null` (the
  list does not say).
- `dates` has every date of the edition. `track` is `regular`, `late-breaking`,
  `side-format` or `invited`; `for` is `abstract`, `paper` or `optional-paper`.
  A date for one part of the meeting (a day before it, a joint route through a
  journal, an early decision, talks given online) is `side-format`: `deadline` is
  then the date of the main call. `part` is there where a date is only for a
  `talk` or only for a `poster`.
  The lists' own remarks are read for this and are not stored.
- A date has no `page` where that address holds a document key, which a scan for
  secrets takes for a credential; `official_url` is still there.
- A time zone that the list marks as `unstated` stays `unstated`.
- A cut-off at 00:00 is stored as the day before. One at 11:59 UTC is the end of
  the day before anywhere on earth, and is stored as that day.
- `note` says when the list marks its dates as provisional.
- The basis is `curated-list`: the list has it, with the official page. It does
  not say that this project compared the date with that page.

## Compared with the official pages

On 2026-12-23 conferences drawn at random were compared with their own pages.

| List | Drawn | Page read | Same date | Different | Not read |
|---|---|---|---|---|---|
| Conference Map | 16 | 15 | 15 | 0 | 1 refused |
| CCF Deadlines | 15 | 14 | 13 | 1 | 1 shows nothing without running its scripts |
| hci-deadlines (all) | 7 | 5 | 5 | 0 | 1 refused; 1 shows nothing without running its scripts |

The difference: ISIT 2027 had moved its deadline from 10 to 15 January. It is
corrected in [`overrides.json`](overrides.json), and the correction ends when the
list changes its date. Confirm every date on the conference's own page.

Venue Radar was added on 2026-12-30. 34 conferences came from it alone,
and the dates of all 34 were found on the conferences' own pages. The official pages
of ICME 2027 and ECAI 2027 give later dates than the list; those are used here.

## Credits and licences

- Conference data from Conference Map (https://confmap.xiangzi34.com),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed here: one
  record per edition, dates grouped into rounds, remarks turned into categories.
- Based on Venue Radar by Gonzalo Uribarri and contributors,
  https://github.com/gon-uri/venue-radar, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Changed here: confirmed dates only, one record per edition, dates grouped into rounds.
- hci-deadlines and CCF Deadlines, MIT licence:

```text
CCF Deadlines: Copyright (c) 2021 CCFDDL
hci-deadlines: Copyright (c) 2026 hci-deadlines

MIT License

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
