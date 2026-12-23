import type { ComponentType } from "react";

/**
 * Markup that exists only at build time, handed to components by key.
 *
 * Some page text never changes after the build and needs nothing from the
 * browser: the Contribute page's prose, and its list of recent changes to the
 * knowledge base, which prerender.js reads from `git log`. Shipping that text
 * in the bundle would cost JS budget for words that are already in the HTML.
 * So entry-server.tsx renders it into this table before the page is rendered,
 * and on the client a component reads the same markup back from its own
 * prerendered element (the way Glossary.tsx does), which keeps hydration exact.
 *
 * Empty in the browser bundle: nothing on the client writes to it.
 */
export const PRERENDERED: Record<string, string | undefined> = {};

/**
 * Components the build renders directly that the browser loads as a separate
 * chunk (React.lazy). Filled by entry-server.tsx; empty in the browser.
 */
export const SERVER_COMPONENTS: { ContributeForm?: ComponentType } = {};

/** Read once per page: a page rebuilt after an error has no markup left to read. */
const inPage = new Map<string, string | undefined>();

function fromPage(selector: string): string | undefined {
  if (!inPage.has(selector)) inPage.set(selector, document.querySelector(selector)?.innerHTML);
  return inPage.get(selector);
}

/** The build-time markup for `key`, or the client's copy of it in the DOM. */
export function prerendered(key: string, selector: string): string {
  if (typeof document === "undefined") return PRERENDERED[key] ?? "";
  return fromPage(selector) ?? "";
}

/** Whether a build-time block exists: on the server from the table, in the browser from the page. */
export function hasPrerendered(key: string, selector: string): boolean {
  if (typeof document === "undefined") return Boolean(PRERENDERED[key]);
  return fromPage(selector) !== undefined;
}
