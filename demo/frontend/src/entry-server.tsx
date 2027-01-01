// oxlint-disable react/only-export-components -- a build entry, not a component module
import { StrictMode } from 'react'
import { renderToStaticMarkup, renderToString } from 'react-dom/server'
import App from './App.tsx'
import { LANGS } from './i18n.ts'
import { CONTRIBUTE_PROSE, RecentChanges, type RecentChange } from './locales/contributeProse.tsx'
import { PRIVACY_CONTRIB } from './locales/privacyContrib.tsx'
import ContributeForm from './components/ContributeForm.tsx'
import { PRERENDERED, SERVER_COMPONENTS } from './prerendered.ts'

SERVER_COMPONENTS.ContributeForm = ContributeForm

/** One page's first render as HTML, for prerender.js to write into its file. */
export function render(pathname: string): string {
  return renderToString(
    <StrictMode>
      <App pathname={pathname} />
    </StrictMode>,
  )
}

/**
 * Fill in the build-time markup (see prerendered.ts) of the Contribute page and
 * the privacy page's contributions section before any page is rendered.
 * `changes` is the last commits to the entries from `git log`; an empty list
 * leaves the section out.
 */
export function prepareContribute(changes: RecentChange[]): void {
  for (const lang of LANGS) {
    PRERENDERED[`contribute-intro:${lang}`] = renderToStaticMarkup(CONTRIBUTE_PROSE[lang].intro)
    PRERENDERED[`contribute-after:${lang}`] = renderToStaticMarkup(CONTRIBUTE_PROSE[lang].after)
    PRERENDERED[`privacy-contrib:${lang}`] = renderToStaticMarkup(PRIVACY_CONTRIB[lang])
    PRERENDERED[`contribute-recent:${lang}`] = changes.length
      ? renderToStaticMarkup(<RecentChanges lang={lang} changes={changes} />)
      : undefined
  }
}

// What prerender.js and scripts/check-site.mjs need from the same modules the
// browser bundle uses, so the build and the gate read one definition of the site.
export { PAGES, SITE, absoluteUrl } from './site.ts'
export { LANG_TAG, LANGS, DEFAULT_LANG, langOfPath } from './i18n.ts'
export { headTags, sitemapXml, robotsTxt, llmsTxt } from './seo.ts'
export { entryPage, indexPage, entryHtml, splitEntry, renderEntryPage, renderIndexPage, zhReport, INDEX_SCRIPT } from './journals.tsx'
export { boardData, boardSection, boardsPage, renderBoardsPage } from './boards.tsx'
export { publicCalls } from './calls.ts'
export { callsPage, renderCallsPage } from './calls-page.tsx'
export { FEED_NAMES, callsCalendar, callsFeed, callsIcs, callsRss, feedCalls } from './feeds.ts'
export { renderWeekPage, weekPage, weeklyFeed, weeklyRss } from './weekly.tsx'
export { CALLS_SCRIPT } from './site.ts'
