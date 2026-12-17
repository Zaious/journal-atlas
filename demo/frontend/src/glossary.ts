/**
 * The glossary page is the repository's glossary, not a copy of it.
 *
 * skills/journal-atlas/references/glossary.md (and its zh-Hant translation) is
 * what the advisor skill reads when a user asks what SSCI or a quartile means.
 * The site renders the same two files at build time, so a correction made there
 * reaches the page on the next build and the two cannot drift.
 *
 * This module runs in Node only, from the `glossary` plugin in vite.config.ts.
 * It turns the Markdown into HTML once, at build time, so the browser bundle
 * carries neither the text nor a Markdown parser: the page arrives prerendered
 * and the client keeps the markup it was sent (src/pages/Glossary.tsx).
 *
 * Three things are adjusted for the site, and nothing else:
 * - the first line (a link to the other language's file) is dropped, because
 *   the header already links to the other language's page;
 * - heading ids are the English slugs in both languages, so the two pages share
 *   anchors (scripts/check-site.mjs compares them) and a link to
 *   /zh-hant/glossary/#journal-metrics lands where /glossary/#journal-metrics does;
 * - external links open in a new tab, as on the other prose pages.
 */
import { createElement, type ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

export interface GlossaryPage {
  html: string;
  terms: { name: string; description: string }[];
}

/** GitHub's heading slug: lower case, punctuation dropped, spaces to hyphens. */
export function slug(text: string): string {
  return text
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s-]/gu, "")
    .replace(/\s/g, "-");
}

const plain = (md: string) =>
  md
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/[*_`]/g, "")
    .trim();

const headingsOf = (md: string) => [...md.matchAll(/^#{2,3} (.+)$/gm)].map((m) => plain(m[1]));

/**
 * Terms for the page's DefinedTermSet: every table row whose first cell is a
 * bold term, with the rest of the row as its description. Only what the page
 * itself shows, so the structured data cannot say more than the reader sees.
 */
function definedTerms(markdown: string): GlossaryPage["terms"] {
  const out: GlossaryPage["terms"] = [];
  const lines = markdown.split("\n");
  // A level-3 heading names a term; its first paragraph is the description.
  lines.forEach((line, i) => {
    const h = line.match(/^### (.+)$/);
    if (!h) return;
    const para = lines.slice(i + 1).find((l) => l.trim() !== "");
    if (para && !/^[|>#-]/.test(para)) out.push({ name: plain(h[1]), description: plain(para) });
  });
  for (const line of lines) {
    const m = line.match(/^\| \*\*(.+?)\*\*(.*?) \| (.+) \|$/);
    if (!m) continue;
    const cells = m[3].split(" | ").map(plain).filter((c) => c && c !== "—");
    out.push({ name: plain(`${m[1]}${m[2]}`), description: cells.join(" — ") });
  }
  return out;
}

/** One language's glossary as HTML, with the English heading ids. */
export function renderGlossary(source: string, englishSource: string, label: string): GlossaryPage {
  const md = source.replace(/\r\n/g, "\n");
  const own = headingsOf(md);
  const english = headingsOf(englishSource.replace(/\r\n/g, "\n"));
  if (own.length !== english.length) {
    throw new Error(`glossary: ${label} has ${own.length} headings, English has ${english.length}`);
  }
  const ids = english.map(slug);
  // An anchor written against this language's headings, mapped to the English id.
  const anchor = new Map(own.map((h, i) => [slug(h), ids[i]]));
  const markdown = md
    .replace(/^\[[^\]]*\]\(\.\/glossary(\.zh-Hant)?\.md\)\n/m, "")
    .replace(/\]\(#([^)]+)\)/g, (_whole, frag: string) => {
      const id = anchor.get(decodeURIComponent(frag));
      if (!id) throw new Error(`glossary: ${label} links to #${frag}, which is not a heading`);
      return `](#${id})`;
    });

  let next = 0;
  const heading = (tag: "h2" | "h3") => ({ children }: { children?: ReactNode }) =>
    createElement(tag, { id: ids[next++] }, children);
  const components: Components = {
    h2: heading("h2"),
    h3: heading("h3"),
    table: ({ children }) => createElement("table", { className: "plain-table" }, children),
    a: ({ href, children }) =>
      href && /^https?:/.test(href)
        ? createElement("a", { href, target: "_blank", rel: "noreferrer" }, children)
        : createElement("a", { href }, children),
  };
  const html = renderToStaticMarkup(
    createElement(ReactMarkdown, { remarkPlugins: [remarkGfm], components }, markdown),
  );
  if (next !== ids.length) throw new Error(`glossary: ${label} rendered ${next} headings, expected ${ids.length}`);
  return { html, terms: definedTerms(markdown) };
}
