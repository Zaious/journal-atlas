# Site spec

Status: written 2026-11-23, updated where a date says so. Scope: `demo/frontend`
(journal-atlas.chroniclecore.com) and `demo/backend`
(api.journal-atlas.chroniclecore.com, FastAPI).

Part 1 is the specification. Part 2 compares the Journal Atlas (JA) site as it
was on 2026-11-23 with it. Part 3 records the decisions. The sections after that
describe what was built. Code, tests and workflows cite this file by the ids in
Part 1 (`T3`, `P2`) and by decision number (Part 3), so neither is renumbered.

## 0. Where the rules come from

They are the rules the maintainer's public product sites have in common ("the
sibling sites" in code comments), together with published standards, which are
linked where a rule rests on one. Where the sites have no common rule, the row
says so.

## 1. The common spec

Each site has its own visual identity; what they share is the checklist below.
ID prefixes: T trust, D design, A accessibility, S search, P performance and
delivery, M measurement and money, O operations.

### 1.1 Identity and trust

| ID | Spec |
|---|---|
| T1 | Studio attribution on every page: "ChronicleCore Studio (編年史記工作室) 出品", author Zaious, studio URL `https://studio.chroniclecore.com`. |
| T2 | A non-affiliation or non-endorsement line in the footer, worded for the specific relationship. Where a visitor could mistake the site for an official one, also a visible badge beside the brand mark, not only a footnote. |
| T3 | Declaration text is defined once and referenced everywhere. When a count or a vendor name changes, every sentence naming it changes in the same commit. |
| T4 | A licence line in the footer (code and content licences, link to terms). |
| T5 | A support link that states it unlocks nothing. |
| T6 | Contact: a project mailbox `<site>@chroniclecore.com` on a contact page or in the footer, or GitHub only. The mailbox is never typed into prose; it comes from one config value. |
| T7 | An AI-disclosure page or section: who made the site, which content is AI-produced, how that is labelled next to the content, what the site will never do (no fabricated rates or rankings, no fake author), what data it holds that others may study. |
| T8 | An About page with a named author, why it was built, and `Person` structured data. |
| T9 | A privacy statement that matches the real data flows, including every third party that receives visitor data (fonts, AI vendors, payment), and is updated in the same change as the flow. |
| T10 | A terms page only where there are accounts or payment. |
| T11 | A status page that shows a failing backend as degraded, never as normal, and is linked from the nav, not an orphan. |
| T12 | Which build and data version the page shows, and when. |

### 1.2 Design system

| ID | Spec |
|---|---|
| D1 | Design tokens as CSS custom properties on `:root`; light and dark both defined; dark follows `prefers-color-scheme` unless `data-theme` forces it; `body` has an explicit background; `<meta name="theme-color">` matches the page background. |
| D2 | Typography: a CJK-aware stack with system fallbacks, a mono face for numbers and labels, headings that wrap (`text-wrap: balance`). Web fonts cost privacy and weight; a site that loads them from a third party says so in its privacy text. |
| D3 | One visual identity per site; no shared theme. |
| D4 | Error boundary and error pages exist (see S9 for 404). |

### 1.3 Accessibility

| ID | Spec |
|---|---|
| A1 | A "skip to main content" link first in the tab order, `<main id>` target. |
| A2 | Visible `:focus-visible` ring, never removed; focus not hidden behind sticky headers (WCAG 2.2 SC 2.4.11). |
| A3 | Text contrast at least 4.5:1, non-text borders at least 3:1 (WCAG 2.2 SC 1.4.3, 1.4.11), checked for both light and dark. |
| A4 | No text under 12 px (blocked by the build check). |
| A5 | Touch targets at least 44 px with 8 px spacing. |
| A6 | `prefers-reduced-motion` honoured, including decorative animation. |
| A7 | Errors and progress are announced (live region), focus is placed after an error, state is not colour-only. |
| A8 | Tables carry real semantics (header cells, scope). |
| A9 | `lang` on `<html>`, `viewport-fit=cover` with safe-area padding, layouts checked at 768-1023 px. |
| A10 | Contrast and minimum-size rules are enforced by a script with an exit code. |

### 1.4 Search, structured data, machine-readable files

| ID | Spec |
|---|---|
| S1 | Per page: unique `<title>`, `description`, canonical, `og:title/description/url/site_name/locale/image` (1200x630) with `image:alt`, `twitter:card summary_large_image`. A sub-page must not inherit the home page's og values. |
| S2 | JSON-LD matching what is visible and true: no `offers` the page contradicts, no `SearchAction` without a public search endpoint, `Organization` is the studio not the product, `sameAs` only URLs that open without a login, `softwareVersion` equals the changelog. |
| S3 | FAQPage markup is optional: the Google rich result was retired 2026-05-07. |
| S4 | `robots.txt` with a `Sitemap:` line; disallow only private or app routes. No named AI-crawler groups: under RFC 9309 a named group replaces `*`, silently dropping every disallow unless copied. |
| S5 | `sitemap.xml` with `lastmod` on every URL, `xhtml:link` hreflang pairs where there are languages, only indexable pages. A page set to `noindex` is also dropped from the sitemap. |
| S6 | `llms.txt`: H1, blockquote summary, an "authoritative scope" / "not provided" section, key page list, attribution note. Generated from or checked against the same facts as the pages, because an out-of-date llms.txt answers "no" to features that exist. Google does not use it; it is for other systems. |
| S7 | `ads.txt` only when ads are on. |
| S8 | Icons: favicon, apple-touch-icon; a web manifest only for installable apps. |
| S9 | Unknown URLs return a real 404 with a branded body, never the SPA shell with 200 (soft 404). |
| S10 | The primary content is in the raw HTML (prerender or SSR), one `<h1>` per page, heading levels not inverted. |
| S11 | IndexNow after meaningful changes, for changed URLs only, where a site uses it. |
| S12 | Language: hreflang pairs with `x-default`. |

### 1.5 Performance and delivery

| ID | Spec |
|---|---|
| P1 | Core Web Vitals "good": LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1 at p75 (web.dev). There is no common byte budget; in practice: compressed hero and og images, subset fonts, no unused bundles, layout space reserved for late content. JA has its own size check in `scripts/check-site.mjs`. |
| P2 | Caching: content-hashed assets `immutable`; HTML revalidates. Never `stale-while-revalidate` on HTML, because a deploy 404s the previous build's hashed chunks. |
| P3 | Security headers: HSTS, CSP, `nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `X-Frame-Options` or `frame-ancestors`. HTTP redirects to HTTPS. |
| P4 | Third-party scripts: none by default. An exception is named in the CSP and on the privacy page. |

### 1.6 Measurement and money

| ID | Spec |
|---|---|
| M1 | Analytics: no common mechanism. What a site measures is stated on its privacy page, without the visitor's text or address. |
| M2 | Ads policy: never on pages where the reader is doing a task or where credibility is the product; placement decided by one route allowlist; ads need original content (thin generated pages get `noindex` and leave the sitemap); a public repository holds no ad IDs; ads are labelled. |
| M3 | Funding statements: "unlocks nothing; every feature is the same for everyone". |

### 1.7 Operations

| ID | Spec |
|---|---|
| O1 | Deploy paths: static files or a Worker with assets for the front end; the backend as a non-root service behind a TLS reverse proxy, with `/healthz` and with secrets in an environment file outside the repository. JA's steps are in `demo/DEPLOY.md`. |
| O2 | A pre-deploy gate list (lint, typecheck, tests, build, `npm audit --omit=dev --audit-level=high`) and a post-deploy check of `/`, `/robots.txt`, `/sitemap.xml`, `/llms.txt`, an unknown URL (must be 404) and the response headers. What goes live is what is committed. |
| O3 | Dependency advisories reviewed monthly. |
| O4 | Numbers on pages come from data, not prose; where prose must state one, a test ties it to the data. |
| O5 | Error monitoring and uptime monitoring: no common tool. |

## 2. Gap analysis: Journal Atlas as found on 2026-11-23

Evidence for the "found" column: live fetches of
`https://journal-atlas.chroniclecore.com/` and
`https://api.journal-atlas.chroniclecore.com/`, plus `demo/` at that date.
Priority: **P0** truthfulness or something that misleads people or crawlers;
**P1** the common spec's core; **P2** polish; **D** needed a decision (Part 3).

| ID | Found 2026-11-23 | Pri | Status |
|---|---|---|---|
| T-live | `App.tsx` hard-codes corpus numbers in 7 places (399, 236, 88%, 106, 40%, 100%) while the corpus grows | P0 | done |
| T-models | Provider and model names are not on the page; they change | P0 | done |
| T-human | No statement of how many entries carry first-hand human evidence; footer says "none human-verified" for philosophy only | P0 | done |
| T7 | No AI-disclosure page | P0 | done |
| T9 | No privacy statement. The page sends the pasted text to a third-party model provider (named by `/api/health`) | P0 | done |
| S9 | Every unknown path, `robots.txt`, `sitemap.xml`, `llms.txt`, `manifest.webmanifest` returns the SPA shell with 200 (verified by curl: 8,255 bytes each) | P0 | done |
| S4, S5, S6 | No `robots.txt`, `sitemap.xml`, `llms.txt` (see S9) | P1 | done |
| S1, S2 | `<title>Journal Atlas</title>` only; no description, canonical, OG, twitter, JSON-LD, `theme-color`, apple-touch-icon | P1 | done |
| T8, T1 | One page. No About; no studio attribution | P1 | done |
| T2 | No non-endorsement line for the journals, publishers and data providers it names; no "research prototype / AI-assisted" mark near the brand | P1 | done |
| T4 | No licence line on the site | P1 | done |
| T6 | Contact is "Report something wrong" (GitHub issues) only | P1 | done |
| T11 | No status page; `/healthz` and `/api/health` exist but are not surfaced | P2 | done |
| T3 | Declarations live in three JSX blocks and the README; no single source | P1 | done |
| P3 | Live headers: only `nosniff` and `referrer-policy` (no CSP, HSTS, `X-Frame-Options`, `Permissions-Policy`) | P1 | done |
| P2 | Hashed assets get `max-age=14400, must-revalidate`, not `immutable` | P2 | done |
| A1, A2 | No skip link; no `<main>`; textarea focus ring is a 15% alpha shadow with `outline: none`; button has no visible ring | P1 | done |
| A3 | Several grey and lilac text colours below 4.5:1 on white | P1 | done |
| A5 | Copy button and small controls under 44 px | P2 | done |
| A6 | Pulse and fade animations ignore `prefers-reduced-motion` | P2 | done |
| A7 | Errors and stage changes are not announced; stage state is colour-only | P1 | done |
| A8 | Coverage table has no `scope` on headers | P2 | done |
| D1 | Colours are 110 hex literals (80 distinct) in `App.css`; no tokens; dark mode by media query only | P2 | done |
| D4 | No error boundary: a render error blanks the page | P2 | done |
| S10 | Prerender covers the home page only; one `<h1>` there | P1 | done |
| S8 | Favicon SVG only | P2 | done |
| O2 | Gates exist in `demo/README`/`DEPLOY.md` prose, not as a script | P1 | done |
| O4 | `test_frontend_and_readme_report_the_same_concentration` ties README to the API; nothing stops a number being typed back into the front end | P1 | done |
| P1 | No size check; first-load JS is 328 KB (103 KB gzip), measured | P2 | done |
| S12 | English only; `README.zh-Hant.md` exists | D | done 2026-11-23: Traditional Chinese under `/zh-hant/`, same five pages plus a 404, `hreflang` pairs and `x-default`, sitemap alternates, language-aware `<html lang>`/`og:locale`/JSON-LD. Prose pages are one component per language (`src/pages/zh-Hant/`), Home and Status read a language table (`src/locales/`). The gate fails on: a page missing in a language, different headings/sections/paragraphs/list items/table cells/ids/links from the English one, a link crossing languages, no hreflang pair, "verified by a human/expert" wording in either language. The Chinese is an AI translation of the English; the footer says the English wins. Backend messages (rate-limit refusals, errors) and the recommendation text are not translated |
| M1 | None | D | decided 2026-11-23, see decision 2 in Part 3 |
| M2 | No ads. Policy not written down | D | decided 2026-11-23: no ads |
| S7 | No `ads.txt` (correct while there are no ads) | n/a | n/a |
| S11 | No IndexNow | D | decided 2026-11-23: not done |
| T10 | No terms page (no accounts, no payment) | n/a | n/a |
| O3 | `npm audit` not run on a schedule | P2 | done: `.github/workflows/npm-audit.yml` (monthly, opens one issue) |
| O5 | No uptime monitor or error monitor | D | done for uptime: `.github/workflows/site-health.yml` (daily smoke test of the live site, opens one issue; runs when the repository variable `SITE_HEALTH_ENABLED` is `true`). No error-monitoring tool, by decision |

**What "done" means here.** Checked on 2026-11-23 by `npm run build` (which runs
`scripts/check-site.mjs`: pages, tokens, worker headers over `dist/` through a
Pages emulator, sitemap, bundle rules), by `pytest demo/backend/tests`, and by
loading every page in headless Chromium through the real worker code, in light
and dark and at 390 px, with no console error, CSP violation or hydration
warning (the 404 page logs the browser's own "404" resource line). The emulator
follows the documented Pages behaviour; it is not Cloudflare, so run
`node scripts/smoke.mjs <url>` after deploying. **Not verified:** real Core Web
Vitals (no field data; the measured number is bundle size: JS 107.8 KB and CSS
3.7 KB gzip on that date), and screen-reader behaviour (no screen reader was
run; the markup follows A1-A9).

## 3. Decisions

Items 1 to 12 are the list as it was written on 2026-11-23; 13 and 14 have their
own sections below. Some code comments and sections cite the numbers of a
separate question list. For those, read: **decision 4** as item 2 (usage
totals), **decision 10** as the monitoring decision (two scheduled workflows and
no error-monitoring tool, O3 and O5), **decision 11** as item 5 (Traditional
Chinese interface), **decision 12** as item 4 (IndexNow). Decisions 1, 3, 13 and
14 are the same in both.

1. **Contact mailbox.** Decided 2026-11-23: show a project mailbox,
   `journal-atlas@chroniclecore.com`, as one value in `site.ts`, so that
   researchers without a GitHub account can write. The build gate fails for any
   address not on chroniclecore.com.
2. **Analytics.** Decided 2026-11-23: anonymous first-party totals on the API
   only (`demo/backend/usage.py`, public `GET /api/usage`, shown on the Status
   page, disclosed on the Privacy page). Per UTC day: searches, how each ended,
   field directory of the best match, follow-ups. No address, no text, no
   identifier. Since 2026-12-19 saved to `usage.json` in the service's data
   directory so deploys do not reset them. Tests:
   `demo/backend/tests/test_usage.py`. Cloudflare Web Analytics was added on
   2026-12-19; see "Deployment state".
3. **Ads.** Decided 2026-11-23: no ads, and no policy document. The footer says
   so and the build gate fails on ad code. The site's product is trust in a
   recommendation (M2).
4. **IndexNow.** Decided 2026-11-23: not done.
5. **A Traditional Chinese interface.** Decided and built 2026-11-23, see S12 in
   Part 2. Site-wide facts (names, URLs, licences) are in `site.ts`; the prose of
   the pages is per language.
6. **Content licence wording.** Decided 2026-11-23: CC BY-SA 4.0 stands (the
   2026-05-18 change documented in `LICENSE`).
7. **The human-evidence statement.** Decided 2026-11-23: count it by code, not by
   hand. The entries have a structured `### First-hand reports` section, and
   `/api/coverage` counts it (`human_evidence`), with reports quoted from an
   author's public log counted apart. A text-pattern count was rejected: all 5
   files that matched "first-hand experience" on that date matched a negative
   statement, so it would have counted absence as presence.
8. **Strict CSP.** Decided 2026-11-23: enforced in the Pages worker
   (`public/_worker.js`). Run `npm run smoke` right after a deploy; if it shows a
   CSP error, switch the header name to `Content-Security-Policy-Report-Only`
   while the cause is found.
9. **Header badge.** Decided 2026-11-23: a short "research prototype,
   AI-assisted" tag stays next to the brand.
10. **What the AI page says about who wrote what.** Decided 2026-11-23: it states
    the basis of the evidence for each part, and makes no claim about who typed an
    individual entry.
11. **About page.** Decided 2026-11-23: only the facts: the maintainer's own need
    ("I had to choose where to submit my research"), and that coming across the
    Open Journal Matcher made him want to carry its ideas forward.
12. **Scope of this change.** The site work itself deployed nothing and enabled no
    third-party service; deployment is described below.

### Deployment state (2026-11-25)

- **Merged.** PR #2 (this site) into `main` as a merge commit; `main` also holds
  the content PR #3 (493 entries; tiers named Sourced, Estimated,
  AI-Researched).
- **Backend and frontend: live, built from the same clean copy of `main`.** Both
  went out together so the pages and the API use the same tier names.
- **Cloudflare Web Analytics is on and loads** (decided 2026-12-19). Cloudflare
  injects its beacon into browser requests; the CSP allows
  `https://static.cloudflareinsights.com` (script) and
  `https://cloudflareinsights.com` (connect) and no other third party. The
  footer and the Privacy page (EN and zh-Hant) say so. `scripts/check-site.mjs`
  allows that one beacon tag and still fails on any other third-party resource
  or analytics code; `scripts/smoke.mjs` checks the served page has no other
  third-party script and the CSP names exactly those two hosts.
- **Topic vocabulary gate.** `topic_vocabulary.json` is generated from the
  corpus; `demo/backend/tests/test_topic_vocabulary.py` fails CI when it drifts.
- **Home page product shot.** Recorded on the 493-entry corpus with the scorer as
  fixed on 2026-11-25 ([SCORING_2026-11.md](SCORING_2026-11.md)). The first
  recording on that corpus, with the old scorer, ranked two unrelated Sourced
  journals second and third. The shot shows Universal Access in the Information
  Society, Interacting with Computers, Journal of Computer-Mediated
  Communication.

### Deploying

1. Build with `VITE_API_BASE` unset only if the API is the production one
   (`npm run build` refuses a build that points at localhost unless
   `ALLOW_LOCAL_API=1`).
2. Restart the backend with the same version: `/api/coverage` (`tiers`,
   `human_evidence`) and `/api/usage` feed the pages, which fall back to wording
   without the figures when a field is missing.
3. After the deploy: `npm run smoke -- https://journal-atlas.chroniclecore.com`
   (both languages). The repository variable `SITE_HEALTH_ENABLED=true` runs the
   same check daily.
4. The CSP is enforced; decision 8 says what to do if the smoke test or the
   console shows a CSP error.
5. The home page's product shot and the "not stated" lines are a recorded
   screening run (`demo/frontend/src/sample/screening-sample.json`), captioned
   with its corpus version and date. After the corpus changes, re-run
   `python demo/backend/make_hero_sample.py` and rebuild, so the picture
   matches the corpus the site serves. The model's reading of the example is
   recorded in `demo/backend/hero_reading.json` (the most frequent of twenty, with how they were made);
   record it again when the text, the extraction prompt or the model changes.

### Home page as a product page (decision 13, 2026-11-23)

The home page follows the structure of a product page, with the tool in the
first screen.

*2026-12-23: the box now has two starting points ("I have a paper", "I only have
a direction"), results come without a question first, fees, length and ethics
approval are set above the results, and the primary button reads "Find where to
submit".*

*2026-12-31: the calls below a recommendation are chosen by a model from the titles of
all open calls ([why](CALLS_2026-12-31.md)), and a list of venues is no longer filled
up to ten with venues that match none of the topics
([why](SCORING_2026-12-31.md#lists-that-are-not-filled-up)).*

*2026-12-23: a third starting point, "I want open calls", finds open calls for
papers from one sentence, and `/calls/` lists them all. What the
entries record from the venues' own pages comes first, then calls from listing
sites whose journal or host could be checked; those with nothing found behind
them are folded away with a warning. Every call names its sources; calls are
never scored or mixed into the ranking. The page states the date the data was
read and promises no update schedule.*

*2026-12-23: the button row shows how many free searches are left this month,
read from the ledger that also stops them (`demo/backend/spend.py`: the usage
the API reports, at list price, against a monthly cap). When they are used up
the page keeps the text and offers the skill with the request ready to paste,
the calls list and the entries. The recommendation carries a line saying AI
wrote it.*

- Hero: kicker, a one-line hook, one sentence, the paste box with a solid
  primary button ("Find my journal") and a secondary one ("Install the skill"),
  and on the right a real screening result in a browser frame with a caption
  naming the corpus and date. On a phone the tool comes first.
- Three feature rows, each a short claim and a picture of real output
  (tier legend and score from the recorded run; fields with no entries, live
  from `/api/coverage`; the backend's own "not stated" lines; the install
  command).
- One contribution band with two buttons, five folded questions that hold what
  used to be four long paragraphs, and a one-line close.
- The example paper is invented (luck and moral responsibility). Until
  2026-12-25 it was one on older adults and voice assistants, which the model
  read differently from one search to the next. The present text was read ten
  times in each language, and all twenty readings put the same three venues
  first. Those readings were made with the model thinking before it answers,
  which the search's own call does not do: of twenty readings made with that
  call on 2026-12-25, twelve put these venues first (nine of ten in English,
  three of ten in Chinese).
- The recorded run is shown as the scorer returns it; the example was not
  chosen to make the picture look better. The recording of 2026-11-25 (493
  entries) has two Estimated entries and one Sourced. Re-record with
  `python demo/backend/make_hero_sample.py` whenever the corpus or the scorer
  changes.

### Contributing without GitHub (decision 14, 2026-12-19)

Non-engineering scholars and students may not know why the knowledge base is
open data or how to take part, and many have no GitHub account. GitHub cannot
be embedded (it refuses framing) and the site loads no third-party script but
the Cloudflare beacon, so nothing is loaded from GitHub at runtime. Instead:

- **`POST /api/contribute`** (`demo/backend/contribute.py`). The site's form and
  the contribute skill both send to it. Fields: `kind` (experience, correction,
  new_venue, patch, other), `venue`, `message`, `evidence`, `contact`, `consent`
  (must be true: the text may be published under CC BY-SA 4.0 after review; the
  contact never is), `source` (site or skill). Each accepted submission is one
  JSON line in a file per UTC day under `CONTRIB_DIR` on the API host. No
  address, header or user agent is written.
- **Review, not publication.** Claude checks a submission against sources, the
  maintainer decides, and only then is an entry changed, by an ordinary public
  commit. Nothing is published automatically.
  `demo/backend/review_contributions.py` lists the queue and records verdicts.
- **Retention.** Rejected submissions deleted within 90 days; accepted ones
  kept until written into the repository, then deleted (the commit is the
  record). The privacy page says so in both languages.
- **AI agents are welcome.** A person may have an AI agent fill in or send the
  form; there is no user-agent, header or timing check. The form's trap field
  is labelled "Leave this field empty", and a submission that fills it is kept
  apart in `suspect/` (own daily cap) rather than dropped, so a real person is
  not lost. The only limits are a per-client rate limit (5 an hour, 20 a day,
  in memory), a daily cap (300) and a size cap on the directory (50 MB).
- **`/contribute/` page** (both languages): what open data means here, a
  diagram (text file, entry page, recommendations), the three ways to take part
  easiest first (form, skill, GitHub), what happens after sending, the API's
  field list for agents and scripts, and the last commits to the entries,
  listed at build time from `git log`. Each entry page links to its source file
  on GitHub and to "Suggest a change".

### Editorial boards (pilot data, 2026-12-19)

The maintainer decided to publish the 20-venue editorial-board pilot, listing
members by name: `data/editorial-boards/` (one JSON file per venue, read
2026-12-19, plus a generated cross-board `people-index.json`), checked in CI by
`validate_boards.py`. No email, photo, country or characterization of people is
recorded; see `data/editorial-boards/README.md`.

**Site view built 2026-12-19, indexed** (decided 2026-12-19: show it on the site
and let search engines index it). All of it is rendered at
build time by `prerender.js` from `src/boards.tsx`: static HTML, no script, no
runtime fetch, nothing added to the up-front JS.

- **Entry pages**: every venue with a board file gets an "Editorial board"
  section after its facts: the board page's link and read date, members grouped
  by role class ("Name — role, institution", ORCID link where recorded), boards
  of more than 20 inside a native `<details>` whose summary gives the count per
  role class, "also on" links for people the index places on other boards, and
  the removal/correction link (`/contribute/?venue=<slug>`).
- **`/boards/` and `/zh-hant/boards/`** ("Editorial boards across journals" /
  「跨刊編委」): what the list is, the same-person rule, what is not recorded,
  how to get an entry corrected or removed, then everyone on two or more boards
  (from `people-index.json`) and the journals covered with read dates and member
  counts. Counts come from the data at build time. Linked from the footer, in
  the sitemap and llms.txt, indexable.
- **No structured data marks a person**: names are plain text; the page's
  JSON-LD is a `CollectionPage` only.
- **Gates**: the build fails if a board of a person on two or more boards cannot
  be matched to exactly one listing, or if a board file has no entry page;
  `check-site.mjs` checks `/boards/` in both languages lists people, every venue
  with a board file has the section and the removal link, and no such page has a
  schema.org `Person`; `smoke.mjs` checks `/boards/` and one entry page live.

### Submission languages (maintainer's decision, 2026-12-21)

Venues are grouped by the language of the full manuscripts they accept: English
only (僅收英文稿), English and other languages (收英文及其他語言), non-English
(收非英文稿; the label does not say "only", because some of these venues do not
say whether they take English); an entry nobody has checked is "not verified" (未查證). The
groups are neutral, not a ranking, and the site does not call a venue regional
or local.

- **One stored fact**: the Identity row `Submission Languages`. The group is
  derived by `fit_score.language_class()`; no entry stores it. An English
  abstract requirement does not count as accepting English.
- **Recommendations** assume an English manuscript unless the author says
  otherwise. Venues that take none of the author's languages are left out and
  counted on the results page ("3 more take manuscripts in Chinese, with no
  mention of the language you would submit in"). A venue that is
  not verified is never left out.
- **Venues taking English and other languages** are kept in score order. An
  author can ask to have them last or left out; it is never assumed, and there
  is no control for it on the page.
- **Labels** appear on `/journals/` and in the results only for the second and
  third group, in the style of the tier label, with the languages.
- **Share of articles in English**: where an entry records it, the entry page
  and the results show it beside the languages. It never scores.
- **Length limits keep their unit**: a limit in Chinese characters is shown as
  "20,000 characters (字)" and never compared with a count in words.

### The card at the top of an entry (2026-12-23)

- The AI cell opens with the verdict on text drafted by AI, in the words of the
  calls page and from the same answer (`venue_terms.py`). The entry's own words
  follow, shortened. Where the entry records no verdict the card says so; that is
  never written as a permission.
- An entry without a verdict on AI text can still answer something, and the card
  and the calls page then say that (`ai_notice.py`, 2026-12-24): AI use must be
  disclosed, with whose rule it is (the journal's or conference's own, the
  publisher's general rule, or "the rule this entry cites" where the entry does
  not tell); the official pages read do not mention AI, which is not a
  permission; or not applicable, for a venue that takes no submissions. A rule
  on AI in the research alone is not a rule on disclosing AI in the writing. The
  three limits come first, and the filter and the scores go by those alone.
- Where none of that applies, whoever read the rule writes the answer in a row
  "AI help with writing" of the entry's AI Policy table, in one of the fixed
  phrases of `ai_notice.ROW`, with its source. The site then says that writing
  needs no disclosure, that AI may help and no disclosure is asked, that only
  polishing is mentioned, that the rule is about something else (authorship, the
  research, one article type), or why the rule is not known. "May" is written
  only where the rule itself says it. The row never overrides a limit or a duty
  to disclose, and it changes no score.
- Cells on fees and length are never shortened. A fee to submit has a cell of its
  own, with the amount the calls page shows.
- **A list answers the reader's question; the journal's page gives the detail**
  (2026-12-25). On fees a call says one of three things, and the filter and the
  counts go by the same three (`answer` in `author_fees.py`): "usually free",
  where the entry says so or names a subscription route and no charge; the
  amount, where an ordinary paper pays; "unknown". The card of the journal opens
  with that answer and says in one sentence what it rests on, with charges that
  depend on length or colour. On AI a call says that use must be disclosed, and
  the card says by whose rule; where the entry cannot tell, a call says "not
  known; ask the journal", and the card says why.
- **The amounts are the scorer's** (2026-12-25): `author_fees.py` words the
  `charges` and the open access price that `fit_score.py` reads, and a test holds
  the scorer, the calls and the journal's page to one answer for every entry. A
  recommendation card shows the same answer; a venue that fits the budget only
  with a waiver, an agreement or an exemption says that it is listed later for
  that reason. Above the list stand the scorer's warnings about the whole ranking,
  in one sentence each (`ranking_notes()` in `demo/backend/explain.py`).
- Where an entry gives a length without a word count, the calls page shows the
  entry's words; `src/locales/length-notes.ts` holds the Chinese for them. A note
  that changes is shown in English until it is translated again.
- `scripts/check-site.mjs` compares every card, in both languages, with
  `venue_terms.py`, and the rows of the calls page with the same answers, on AI
  and on fees.
- Chinese pages and documents say 開放近用 for open access. The glossary notes
  that 開放取用 is also in use; official names keep their own wording.

## The journal pages in Chinese (2026-12-23)

- `/zh-hant/journals/` and `/zh-hant/journals/<slug>/` exist for every entry.
  The frame, headings, field names, tiers, status and a few fixed values are in
  Chinese; the text of the entry stays in English, in a container marked
  `lang="en"`, and the first line of the page says so and links the English page.
- One table holds the Chinese (`src/locales/entry.ts`), applied while the site is
  built. The Markdown is not changed. A field with no Chinese keeps its English
  name; the build prints the coverage and writes the rest to
  `dist-ssr/untranslated-entry-labels.json`. A value is replaced only when it is
  the whole cell, so a sentence about fees, AI or length is never altered.
- Search engines: the two lists are a pair (hreflang both ways, both in the
  sitemap). The Chinese entry pages are `noindex` and stay out of the sitemap,
  and the English ones name only themselves: Google counts a language version
  whose main text is not translated as a duplicate
  (<https://developers.google.com/search/docs/specialty/international/localized-versions>,
  read 2026-12-23). To index them later, change `entryPage` in `src/journals.tsx`.
- Every link from a Chinese page to a journal leads to its Chinese page, and the
  language switch stays on the same entry. `scripts/check-site.mjs` fails the
  build otherwise, and also when the two pages of an entry differ in rows,
  section ids or outside links, or a list misses an entry.
- Size, measured 2026-12-23: 1,789 files, 74 MB, largest file 1.4 MB. Cloudflare Pages takes
  20,000 files on the free plan and 25 MiB per file.

## Header, footer line and page translation (2026-12-23)

- **Header**: what a visitor can do comes first and stands out (Find a venue,
  Calls for papers, Journals); what explains the site follows, quieter (About,
  How it's made, Glossary, Contribute), then GitHub. Privacy and Status are in
  the footer only (this replaces "linked from the nav" in T11). On a phone of
  360 px or more each group is one line.
- **Pages in English only** say so at the top, in both languages, with the way
  back to the Chinese pages; links to them carry no note.
- **What is missing**: the first line of every footer says that the site cannot
  hold everything and asks for corrections. Lists and results ask for what is
  not in them; the link names the kind of report and nothing the visitor typed.
- **Translation stays on**: the site never sets `translate="no"` to protect
  itself. `src/translated.ts` lets React work on a page the browser has
  translated, and `npm run check:translate` runs the built pages that way in a
  real Chrome (also in CI). After a render error the page rebuilds itself, with
  what was typed still there.

### Decided not to do

- **IndexNow** (decision 12, 2026-11-23): not done. Crawlers will find the
  sitemap on their own.
- **Ads, third-party analytics other than the Cloudflare beacon, an
  error-monitoring tool**: not done (decisions 3, 4, 10).
