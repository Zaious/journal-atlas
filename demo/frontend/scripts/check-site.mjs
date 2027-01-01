/**
 * The gate for the built site. Runs at the end of `npm run build` and fails the
 * build (exit 1) on anything below. It exists because the rules in
 * docs/status/SITE_SPEC.md are the ones that get skipped when they live in
 * someone's head, and the maintainer's standing rule is that a failure which
 * happens twice becomes an exit code.
 *
 *   node scripts/check-site.mjs        after `npm run build`
 *
 * What it checks, by spec id:
 *   S1, S2, S4-S6, S9, S10  every page: title, description, canonical, og/twitter,
 *                           JSON-LD, one h1, robots meta; sitemap, robots.txt,
 *                           llms.txt, 404 page, share image size
 *   A1, A3, A4              skip link and <main>; colour-token contrast, WCAG AA,
 *                           both themes; no text under 12 px
 *   D1                      no hex literal outside the tokens in index.css
 *   P1, P3, P4, M1, M2      size budget; the worker's headers and cache rules,
 *                           run against dist/ through scripts/pages-emulator.mjs;
 *                           no inline script or style (the CSP forbids them), no
 *                           third-party resource, no analytics or ad code, no
 *                           cookie or storage API; the API origin the bundle
 *                           calls is the one the CSP allows
 *   T3, T6                  no email address in the pages unless site.ts sets
 *                           one; no wording that claims human verification
 *   O4                      internal links and #fragments resolve
 *   (entry pages)           the generated /journals/ pages: the same head and
 *                           frame rules, English-only hreflang, no script at all,
 *                           noindex exactly for Estimated and Skeleton entries
 *   (editorial boards)      /boards/ in every language lists people, each venue
 *                           with a board file has the "Editorial board" section
 *                           on its entry page, and no page that shows board
 *                           data marks anyone up as a schema.org Person
 */
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFile, readdir } from "node:fs/promises";
import { dirname, extname, join, relative } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { gzipSync } from "node:zlib";
import { makeAssets } from "./pages-emulator.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const DIST = join(ROOT, "dist");
const SRC = join(ROOT, "src");

// Size budget, gzip. Not taken from the siblings (they publish none; see
// SITE_SPEC.md P1): this is a ratchet set about 20% above the first measured
// build of this design (JS 103 KB, CSS 3 KB), so growth is a decision rather
// than an accident. Raise it deliberately, with the reason in the commit.
// Raised 125 -> 140 KB on 2026-11-23 (maintainer's decision): the page now ships
// both languages' text and the recorded screening sample for the product shot.
// Split 2026-12-19 (maintainer's OK): `jsGz` now counts only the JS a page
// loads up front (the <script src> and modulepreload files of any built page);
// a chunk loaded on demand (e.g. the contribute form) has its own cap, and all
// JS together has a ceiling, so lazy loading cannot hide unbounded growth.
const BUDGET = { jsGz: 140 * 1024, lazyChunkGz: 40 * 1024, jsTotalGz: 200 * 1024, cssGz: 12 * 1024, ogBytes: 200 * 1024 };

const failures = [];
const fail = (where, msg) => failures.push(`${where}: ${msg}`);
// Each file is read once: the link checks ask for the same pages thousands of
// times, which took minutes on a busy machine.
const files = new Map();
const read = (p) => files.get(p) ?? files.set(p, readFile(p, "utf8")).get(p);

async function walk(dir) {
  const out = [];
  for (const e of await readdir(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) out.push(...(await walk(p)));
    else out.push(p);
  }
  return out;
}

// ---------- contrast ----------

function hexToRgb(hex) {
  const h = hex.replace("#", "");
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
}
function luminance(hex) {
  const [r, g, b] = hexToRgb(hex).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function ratio(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

/** The token block that follows `selector {` in index.css, as a name -> value map. */
function tokensOf(css, selectorRe) {
  const m = css.match(selectorRe);
  if (!m) return null;
  const start = m.index + m[0].length;
  const end = css.indexOf("}", start);
  const map = {};
  for (const [, name, value] of css.slice(start, end).matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) {
    map[name] = value.toLowerCase();
  }
  return map;
}

// Text pairs need 4.5:1 (WCAG 1.4.3); the non-text pairs mark a control's
// boundary or focus and need 3:1 (1.4.11). Each is a pairing the CSS really makes.
const TEXT_PAIRS = [
  ["fg", "bg"], ["fg", "surface"], ["fg", "surface-2"], ["fg", "raised"],
  ["fg-strong", "bg"], ["muted", "bg"], ["muted", "surface"], ["muted", "surface-2"],
  ["muted", "raised"], ["faint", "bg"], ["faint", "surface"],
  ["accent-text", "bg"], ["accent-text", "surface"], ["accent-text", "surface-2"],
  ["accent-text", "surface-hover"], ["accent-text", "raised"], ["accent-text", "info-bg"],
  ["on-accent", "accent"], ["on-accent", "accent-hover"],
  ["warn-fg", "warn-bg"], ["danger-fg", "danger-bg"],
  ["tier1-fg", "tier1-bg"], ["tier2-fg", "tier2-bg"], ["tierai-fg", "tierai-bg"],
  // The Contribute page: the sent notice, an over-length counter, the diagram's labels.
  ["fg", "tier1-bg"], ["danger-fg", "bg"], ["fg-strong", "surface"],
];
const NONTEXT_PAIRS = [
  ["control", "bg"], ["control", "surface"], ["control", "info-bg"], ["control", "raised"],
  ["focus", "bg"], ["focus", "surface"], ["focus", "raised"],
  // The field chart's marks (components/FieldMap.tsx), on the page and on a card.
  ...["tier1-fg", "tier2-fg", "tierai-fg", "cat-1", "cat-2", "cat-3", "cat-4", "cat-5", "cat-6", "cat-7", "cat-other"]
    .flatMap((t) => [[t, "bg"], [t, "raised"]]),
];

async function checkTokens() {
  const css = await read(join(SRC, "index.css"));
  const light = tokensOf(css, /:root\s*\{/);
  const darkAuto = tokensOf(css, /:root:not\(\[data-theme="light"\]\)\s*\{/);
  const darkForced = tokensOf(css, /:root\[data-theme="dark"\]\s*\{/);
  if (!light || !darkAuto || !darkForced) return fail("index.css", "missing a :root token block (light, auto-dark or forced-dark)");
  // The dark set is written twice (system preference and the data-theme hook);
  // a token changed in one and not the other is a bug nobody would see.
  for (const k of new Set([...Object.keys(darkAuto), ...Object.keys(darkForced)])) {
    if (darkAuto[k] !== darkForced[k]) fail("index.css", `dark token --${k} differs between the media query and data-theme blocks`);
  }
  for (const [theme, tokens] of [["light", light], ["dark", { ...light, ...darkAuto }]]) {
    for (const [pairs, min] of [[TEXT_PAIRS, 4.5], [NONTEXT_PAIRS, 3]]) {
      for (const [a, b] of pairs) {
        if (!tokens[a] || !tokens[b]) { fail("index.css", `${theme}: token --${a} or --${b} is not defined`); continue; }
        const r = ratio(tokens[a], tokens[b]);
        if (r < min) fail("index.css", `${theme}: --${a} on --${b} is ${r.toFixed(2)}:1, needs ${min}:1`);
      }
    }
  }
}

// ---------- pages ----------

const meta = (html, attr, name) => {
  const m = html.match(new RegExp(`<meta ${attr}="${name}" content="([^"]*)"`));
  return m ? m[1] : null;
};
const textOf = (html) =>
  html.replace(/<script[\s\S]*?<\/script>/g, " ").replace(/<[^>]+>/g, " ").replace(/&[a-z#0-9]+;/g, " ").replace(/\s+/g, " ");
const decode = (s) => s.replace(/&quot;/g, '"').replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">");

const FORBIDDEN_CLAIMS = /human[- ]verified|expert[- ]reviewed|peer[- ]reviewed by|verified by (a |an )?(human|expert|editor|scholar)/i;
// The same rule in Chinese. It matches a claim that a person verified or reviewed
// something, not the sentences that deny it ("未記錄任何人工複核", "不會呈現為已驗證").
const FORBIDDEN_CLAIMS_ZH = /(已|經|由)(經)?(人工|人類|專家|編輯|學者)(驗證|審查|審核|複核|檢查|校對)|人工驗證|專家審查|專家驗證|經過驗證的人工/;
// An entry's own text may deny verification ("not human-verified") and describe
// the venue's review ("double-anonymous, peer reviewed by two reviewers"); the
// rule is about the site claiming that a person checked an entry. Inside an
// entry, denials are removed before the check and "peer reviewed by" is the
// venue's process, not a claim about the entry.
const NEGATED = /\b(?:not|no|never|nor|without|un)[- ](?:yet[- ])?(?:been[- ])?(?:human[- ]verified|expert[- ]reviewed|verified by (?:a |an )?(?:human|expert|editor|scholar))/gi;
const ENTRY_FORBIDDEN = /human[- ]verified|expert[- ]reviewed|verified by (a |an )?(human|expert|editor|scholar)/i;
/** The entry pages and their list, in both languages (site.ts JOURNALS_PATH). */
const JOURNALS = { en: "/journals/", "zh-Hant": "/zh-hant/journals/" };
const isList = (path) => Object.values(JOURNALS).includes(path);
const isEntryPage = (path) => /^(\/zh-hant)?\/journals\/[^/]+\/$/.test(path);
const THIRD_PARTY_CODE = /adsbygoogle|googlesyndication|doubleclick|posthog|gtag\(|google-analytics|googletagmanager|cloudflareinsights|plausible\.io|hotjar|mixpanel/i;
// The one third-party script allowed (maintainer, 2026-12-19): the Cloudflare
// Web Analytics beacon. Cloudflare injects it at the edge, so dist/ normally
// has none; if a page ever carries it, only this exact tag shape passes, and
// every other third-party resource or analytics code still fails the build.
const ALLOWED_BEACON = /<script\b[^>]*\bsrc="https:\/\/static\.cloudflareinsights\.com\/beacon\.min\.js[^"]*"[^>]*>(?:<\/script>)?/g;
const withoutBeacon = (html) => html.replace(ALLOWED_BEACON, "");
const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}/;

function pageFile(page) {
  if (page.path === "/") return join(DIST, "index.html");
  if (page.path.endsWith(".html")) return join(DIST, page.path.slice(1));
  return join(DIST, page.path, "index.html");
}

async function checkPages({ PAGES, SITE, absoluteUrl, LANG_TAG, LANGS, DEFAULT_LANG, langOfPath }) {
  const titles = new Map();
  const pageHtml = new Map();
  for (const page of PAGES) pageHtml.set(page.path, await read(pageFile(page)));
  const inLang = (page, lang) => PAGES.find((p) => p.lang === lang && p.id === page.id);

  for (const page of PAGES) {
    const where = page.path;
    const html = pageHtml.get(page.path);
    const need = (cond, msg) => cond || fail(where, msg);

    need(html.includes(`<html lang="${LANG_TAG[page.lang]}"`), `missing <html lang="${LANG_TAG[page.lang]}">`);
    need(meta(html, "property", "og:locale") === (page.lang === "en" ? "en_US" : "zh_TW"), "og:locale does not match the page language");

    // Every indexable page names all of its language versions and x-default, and
    // each points at a page that exists; a noindex page names none.
    const alternates = [...html.matchAll(/<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"/g)].map((m) => [m[1], m[2]]);
    if (page.noindex) {
      need(alternates.length === 0, "a noindex page must not declare hreflang alternates");
    } else {
      for (const lang of LANGS) {
        const want = absoluteUrl(inLang(page, lang).path);
        need(alternates.some(([h, u]) => h === LANG_TAG[lang] && u === want), `missing hreflang ${LANG_TAG[lang]} -> ${want}`);
      }
      need(alternates.some(([h, u]) => h === "x-default" && u === absoluteUrl(inLang(page, DEFAULT_LANG).path)), "missing hreflang x-default");
    }
    need(!html.includes("<!--seo-->"), "the <!--seo--> marker was not replaced");
    need((html.match(/<h1[\s>]/g) ?? []).length === 1, "needs exactly one <h1>");
    need(/<main id="main"/.test(html), 'missing <main id="main">');
    need(/class="skip" href="#main"/.test(html), "missing the skip link");
    need(/name="viewport"[^>]*viewport-fit=cover/.test(html), "viewport meta lacks viewport-fit=cover");

    const title = decode(html.match(/<title>([^<]*)<\/title>/)?.[1] ?? "");
    need(title === page.title, `title is "${title}", expected "${page.title}"`);
    need(title.length > 0 && title.length <= 70, `title length ${title.length} (1-70)`);
    if (titles.has(title)) fail(where, `title duplicates ${titles.get(title)}`);
    titles.set(title, where);

    const description = decode(meta(html, "name", "description") ?? "");
    // Counted in characters, and a Chinese character carries about as much as two
    // Latin ones, so the Chinese bounds are about half.
    const [dMin, dMax] = page.lang === "en" ? [50, 200] : [30, 110];
    need(description.length >= dMin && description.length <= dMax, `description length ${description.length} (${dMin}-${dMax})`);

    const canonical = html.match(/<link rel="canonical" href="([^"]*)"/)?.[1];
    if (page.id === "notfound") need(!canonical, "a 404 page must not declare a canonical URL");
    else need(canonical === absoluteUrl(page.path), `canonical is ${canonical}, expected ${absoluteUrl(page.path)}`);

    const robots = meta(html, "name", "robots") ?? "";
    need(/noindex/.test(robots) === Boolean(page.noindex), `robots meta "${robots}" disagrees with noindex=${Boolean(page.noindex)}`);

    for (const p of ["og:title", "og:description", "og:image", "og:image:alt", "og:url", "og:site_name"]) need(meta(html, "property", p), `missing ${p}`);
    need(meta(html, "property", "og:image:width") === "1200" && meta(html, "property", "og:image:height") === "630", "og:image size must be 1200x630");
    need(meta(html, "name", "twitter:card") === "summary_large_image", "missing twitter:card summary_large_image");
    need(meta(html, "name", "theme-color") === SITE.themeColor, "theme-color is not the --bg token value in site.ts");

    // Structured data must parse and must not carry template placeholders.
    for (const [, body] of html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)) {
      try {
        const data = JSON.parse(body);
        need(data["@context"] === "https://schema.org", "JSON-LD @context is not schema.org");
        need(!/YOURDOMAIN|REPLACE|PLACEHOLDER|[A-Z]+_[A-Z_]{3,}/.test(body), "JSON-LD has a template placeholder");
      } catch (e) {
        fail(where, `JSON-LD does not parse: ${e.message}`);
      }
    }

    // CSP in public/_worker.js allows no inline script and no inline style.
    need(!/<script(?![^>]*type="application\/ld\+json")(?![^>]*\ssrc=)[^>]*>/.test(html), "inline <script> (the CSP blocks it)");
    need(!/<style[\s>]/.test(html) && !/\sstyle="/.test(html), "inline style (the CSP blocks it)");
    // No third-party resource: every script, stylesheet, image or icon is same-origin.
    for (const [tag] of withoutBeacon(html).matchAll(/<(?:script|img|iframe|source|link)\b[^>]*>/g)) {
      const rel = tag.match(/rel="([^"]*)"/)?.[1] ?? "";
      if (tag.startsWith("<link") && /canonical|alternate/.test(rel)) continue;
      const ref = tag.match(/\b(?:src|href)="(https?:)?\/\/[^"]*"/);
      if (ref) fail(where, `third-party resource: ${tag.slice(0, 120)}`);
    }

    const text = textOf(html);
    need(!THIRD_PARTY_CODE.test(withoutBeacon(html)), "analytics or ad code found (a decision for the maintainer, see SITE_SPEC.md part 3)");
    // Both rules apply to every page: an English phrase can sit in a Chinese
    // page (a quoted term) and the other way round.
    need(!FORBIDDEN_CLAIMS.test(text), `wording claims human verification: "${text.match(FORBIDDEN_CLAIMS)?.[0]}"`);
    need(!FORBIDDEN_CLAIMS_ZH.test(text), `wording claims human verification: "${text.match(FORBIDDEN_CLAIMS_ZH)?.[0]}"`);
    const email = text.match(EMAIL)?.[0];
    if (SITE.contact.email && !/@chroniclecore\.com$/.test(SITE.contact.email)) fail(where, `SITE.contact.email must be on chroniclecore.com, got ${SITE.contact.email}`);
    if (email && email !== SITE.contact.email) fail(where, `an email address is visible: ${email} (set SITE.contact.email in site.ts to allow one)`);

    // Links and fragments that point inside the site must land somewhere.
    for (const [tag, href] of html.matchAll(/<a [^>]*href="(\/[^"]*)"/g)) {
      // A query string ("/contribute/?venue=x") does not change which file is served.
      const [withQuery, frag] = decode(href).split("#");
      const path = withQuery.split("?")[0];
      // A page links to its own language's pages; only the language switch crosses over.
      if (!/class="lang-switch"/.test(tag) && !/^\/(assets|favicon)/.test(path) && langOfPath(path) !== page.lang) {
        fail(where, `links to ${href}, a page in the other language (only the language switch may)`);
      }
      const target = PAGES.find((p) => p.path === path);
      if (!target) {
        if (path !== "/" && !(await exists(join(DIST, path)))) fail(where, `link to ${href} does not resolve`);
        continue;
      }
      if (frag && !pageHtml.get(target.path).includes(`id="${frag}"`)) fail(where, `link ${href}: no id="${frag}" on that page`);
    }
    for (const [, frag] of html.matchAll(/<a [^>]*href="#([^"]+)"/g)) {
      if (!html.includes(`id="${frag}"`)) fail(where, `link #${frag}: no such id on the page`);
    }
  }

  // Translations must not drift from the original. Each non-English page is
  // compared with its English counterpart by shape: the same number of
  // headings, sections, paragraphs, list items and table cells, the same ids,
  // and the same links in the same order (a language prefix aside). A
  // translator who drops a caveat or a link, or adds a section, fails the build
  // instead of quietly changing what the page promises.
  const shape = (html) => {
    // The language switch and the footer's "this is a translation" line exist
    // only on the translation, on purpose; nothing else may.
    const body = html
      .slice(html.indexOf('<div id="root">'))
      .replace(/<a class="lang-switch"[^>]*>[^<]*<\/a>/g, "")
      .replace(/<p class="translation-note">[^<]*<\/p>/g, "");
    const count = (tag) => (body.match(new RegExp(`<${tag}[\\s>]`, "g")) ?? []).length;
    const tags = Object.fromEntries(["h1", "h2", "h3", "section", "p", "ul", "ol", "li", "table", "tr", "th", "td", "blockquote"].map((t) => [t, count(t)]));
    const hrefs = [...body.matchAll(/href="([^"]*)"/g)].map((m) => m[1].replace(/^\/zh-hant\/?/i, "/"));
    const ids = [...body.matchAll(/\sid="([^"]*)"/g)].map((m) => m[1]).sort();
    return { tags, hrefs, ids };
  };
  for (const page of PAGES.filter((p) => p.lang !== DEFAULT_LANG)) {
    const original = inLang(page, DEFAULT_LANG);
    const a = shape(pageHtml.get(original.path));
    const b = shape(pageHtml.get(page.path));
    for (const t of Object.keys(a.tags)) {
      if (a.tags[t] !== b.tags[t]) fail(page.path, `has ${b.tags[t]} <${t}> where ${original.path} has ${a.tags[t]}`);
    }
    if (JSON.stringify(a.ids) !== JSON.stringify(b.ids)) fail(page.path, `ids differ from ${original.path}: ${a.ids} vs ${b.ids}`);
    if (JSON.stringify(a.hrefs) !== JSON.stringify(b.hrefs)) {
      const i = a.hrefs.findIndex((h, k) => h !== b.hrefs[k]);
      fail(page.path, `links differ from ${original.path} at link ${i + 1}: "${a.hrefs[i]}" vs "${b.hrefs[i]}"`);
    }
  }
  return pageHtml;
}

/** A file, or a directory page (its index.html), as Pages would serve it. */
async function exists(p) {
  for (const f of [p, join(p, "index.html")]) {
    try {
      await read(f);
      return true;
    } catch {
      // try the next form
    }
  }
  return false;
}

// ---------- email addresses vs Cloudflare's obfuscation ----------

/**
 * Cloudflare rewrites any email address outside <!--email_off--> and injects a
 * same-origin decoder script the CSP cannot block. So every mailto link in
 * dist/ must sit inside an email_off pair (prerender.js puts it there).
 */
async function checkEmailOff() {
  for (const file of (await walk(DIST)).filter((f) => f.endsWith(".html"))) {
    const html = await read(file);
    const outside = html.replace(/<!--email_off-->[\s\S]*?<!--\/email_off-->/g, "");
    if (/href="mailto:/.test(outside)) fail(relative(DIST, file), "a mailto link outside <!--email_off--> (Cloudflare would inject its decoder script)");
  }
}

// ---------- generated entry pages ----------

/**
 * The /journals/ pages prerender.js builds from the knowledge base. Same head
 * and frame rules as the pages above; on top of that they must ship no script
 * at all, name only English and x-default as alternates, and be noindex exactly
 * when prerender listed them so (Estimated and Skeleton entries). The entry's
 * text is the knowledge base's, so the email rule applies to the frame only,
 * and the verification rule inside the entry allows denials (see NEGATED).
 */
const INDEX_FILTER = /<script src="\/assets\/journals-filter-([0-9a-f]{10})\.js" defer><\/script>/;
const CALLS_SCRIPT = /<script src="\/assets\/calls-([0-9a-f]{10})\.js" defer><\/script>/;
const isCalls = (path) => path.replace("/zh-hant/", "/") === "/calls/";

/** The Metrics table: no row for the Impact Factor, CiteScore or quartile that only says "pending", the reason under it, and the figures we have first. */
const metricsSeen = { notes: 0, links: 0, first: 0 };
function metricsRows(html, lang, need) {
  const section = html.match(/<h2 id="metrics"[^>]*>[\s\S]*?(?=<h[23][\s>])/)?.[0];
  if (!section) return;
  const rows = [...section.matchAll(/<tr>\s*<td[^>]*>([\s\S]*?)<\/td>\s*<td[^>]*>([\s\S]*?)<\/td>/g)].map((m) => [m[1], m[2]].map((c) => decode(c.replace(/<[^>]+>/g, "")).trim()));
  const empty = rows.find(([name, value]) => /^(Impact Factor|5-Year IF|影響係數|五年影響係數|CiteScore|Quartile|分區)/.test(name) && /^[(（]?($|pending|blank|n\/a|see (jcr|scopus|scimago)|not (stated|recorded|read|collected)|留白|待查|不適用|未載明)/i.test(value) && !/JUFO|Norwegian|CAS-zone|SJR value of/i.test(value));
  need(!empty, `the metrics table has a row without a figure: ${empty}`);
  const figure = (name) => rows.findIndex(([n, v]) => name.test(n) && /^\d/.test(v));
  const h = figure(/h-index|h 指數/i);
  const cited = figure(/^2-(yr|Year) Mean|^兩年平均被引/);
  need(h <= 0 && (cited < 0 || cited === (h < 0 ? 0 : 1)), `the h-index and the mean citedness are not first (rows ${h}, ${cited})`);
  if (cited >= 0) metricsSeen.first++;
  const note = section.match(/<p[^>]*>(?:Impact Factor is not recorded|本站不收錄影響係數)[\s\S]*?<\/p>/)?.[0];
  if (!note) return;
  need(/OpenAlex/.test(note) === cited >= 0, "the note on the Impact Factor names a figure that the table does not have, or leaves it out");
  metricsSeen.notes++;
  if (note.includes("<a ")) metricsSeen.links++;
}

async function checkGenerated({ PAGES, absoluteUrl, LANG_TAG, LANGS, DEFAULT_LANG }, generated) {
  const titles = new Map(PAGES.map((p) => [p.title, p.path]));
  for (const path of Object.values(JOURNALS)) if (!generated.some((p) => p.path === path)) fail(path, "the entry index was not generated");
  for (const page of generated) {
    const where = page.path;
    const need = (cond, msg) => cond || fail(where, msg);
    const file = join(DIST, page.path, "index.html");
    if (!(await exists(file))) {
      fail(where, "listed by prerender but not written");
      continue;
    }
    const html = await read(file);
    const lang = page.lang ?? "en";
    need(html.includes(`<html lang="${LANG_TAG[lang]}"`), `missing <html lang="${LANG_TAG[lang]}">`);
    need((html.match(/<h1[\s>]/g) ?? []).length === 1, "needs exactly one <h1>");
    need(/<main id="main"/.test(html) && /class="skip" href="#main"/.test(html), "missing <main> or the skip link");
    // The entry index and the list of calls may load their own script, and nothing else.
    const scripts = (isList(where) ? html.replace(INDEX_FILTER, "") : isCalls(where) ? html.replace(CALLS_SCRIPT, "") : html).match(/<script(?![^>]*type="application\/ld\+json")[^>]*>/);
    need(!scripts, "ships a script; entry pages run nothing in the browser");
    need(!/<style[\s>]/.test(html) && !/\sstyle="/.test(html), "inline style (the CSP blocks it)");
    const title = decode(html.match(/<title>([^<]*)<\/title>/)?.[1] ?? "");
    metricsRows(html, lang, need);
    need(title === page.title && title.length > 0 && title.length <= 70, `title "${title}" (1-70, as listed)`);
    if (titles.has(title)) fail(where, `title duplicates ${titles.get(title)}`);
    titles.set(title, where);
    const description = decode(meta(html, "name", "description") ?? "");
    const [dMin, dMax] = lang === "en" ? [50, 200] : [30, 110];
    need(description.length >= dMin && description.length <= dMax, `description length ${description.length} (${dMin}-${dMax})`);
    need(html.includes(`<link rel="canonical" href="${absoluteUrl(page.path)}"`), "canonical is not the page's own URL");
    need(/noindex/.test(meta(html, "name", "robots") ?? "") === page.noindex, `robots meta disagrees with noindex=${page.noindex}`);
    const alternates = [...html.matchAll(/<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"/g)].map((m) => `${m[1]} ${m[2]}`);
    const wantAlt = page.noindex
      ? []
      : page.langPaths && !page.noindexOther
        ? [...LANGS.map((l) => `${LANG_TAG[l]} ${absoluteUrl(page.langPaths[l])}`), `x-default ${absoluteUrl(page.langPaths[DEFAULT_LANG])}`]
        : [`en ${absoluteUrl(page.path)}`, `x-default ${absoluteUrl(page.path)}`];
    need(JSON.stringify(alternates) === JSON.stringify(wantAlt), `hreflang ${alternates.join(", ") || "none"}; expected ${wantAlt.join(", ") || "none"}`);
    for (const [, body] of html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)) {
      try {
        need(JSON.parse(body)["@context"] === "https://schema.org", "JSON-LD @context is not schema.org");
      } catch (e) {
        fail(where, `JSON-LD does not parse: ${e.message}`);
      }
    }
    for (const [tag] of html.matchAll(/<(?:img|iframe|source|link)\b[^>]*>/g)) {
      const rel = tag.match(/rel="([^"]*)"/)?.[1] ?? "";
      if (tag.startsWith("<link") && /canonical|alternate/.test(rel)) continue;
      if (/\b(?:src|href)="(https?:)?\/\/[^"]*"/.test(tag)) fail(where, `third-party resource: ${tag.slice(0, 120)}`);
    }
    need(!THIRD_PARTY_CODE.test(withoutBeacon(html)), "analytics or ad code found");
    // Entry text sits in elements marked entry-source-text (the facts list,
    // the entry, the provenance note); everything else is the site's own words.
    const sourceParts = [...html.matchAll(/<(article|dl|div)\b[^>]*class="[^"]*\bentry-source-text\b[^"]*"[^>]*>([\s\S]*?)<\/\1>/g)].map((m) => m[2]);
    const isEntry = isEntryPage(page.path);
    need(sourceParts.length >= (isEntry ? 2 : 0), "entry text is not marked entry-source-text");
    const article = sourceParts.join(" ");
    const frame = textOf(sourceParts.reduce((h, part) => h.replace(part, " "), html));
    need(!FORBIDDEN_CLAIMS.test(frame) && !FORBIDDEN_CLAIMS_ZH.test(frame), `the page frame claims human verification: "${frame.match(FORBIDDEN_CLAIMS)?.[0] ?? frame.match(FORBIDDEN_CLAIMS_ZH)?.[0]}"`);
    const entryText = textOf(article).replace(NEGATED, " ");
    need(!ENTRY_FORBIDDEN.test(entryText) && !FORBIDDEN_CLAIMS_ZH.test(entryText), `the entry claims human verification: "${entryText.match(ENTRY_FORBIDDEN)?.[0] ?? entryText.match(FORBIDDEN_CLAIMS_ZH)?.[0]}"`);
    const email = frame.match(EMAIL)?.[0];
    if (email && email !== SITE_EMAIL) fail(where, `an email address is visible outside the entry: ${email}`);
    for (const [, href] of html.matchAll(/<a [^>]*href="(\/[^"#]*)(?:#[^"]*)?"/g)) {
      const path = decode(href).split("?")[0];
      if (path !== "/" && !(await exists(join(DIST, path)))) fail(where, `link to ${path} does not resolve`);
    }
    // A page keeps its reader in its own language; only the switch, and the
    // line on a Chinese entry page that offers the English one, leave it.
    for (const [tag, href] of html.matchAll(/<a [^>]*href="(\/[^"]*)"[^>]*>/g)) {
      const path = href.split(/[?#]/)[0];
      if (/\.\w+$/.test(path) || /class="lang-switch"|hrefLang="|hreflang="/.test(tag)) continue;
      if (path.startsWith("/zh-hant/") !== (lang !== "en")) fail(where, `links to ${path}, in the other language`);
    }
    if (page.langPaths) {
      const other = page.langPaths[LANGS.find((l) => l !== lang)];
      need(new RegExp(`<a (?=[^>]*class="lang-switch")[^>]*href="${other}"`).test(html), `the language switch does not lead to ${other}`);
    }
    for (const [, frag] of html.matchAll(/<a [^>]*href="#([^"]+)"/g)) {
      if (!html.includes(`id="${decode(frag)}"`) && !html.includes(`id="${frag}"`)) fail(where, `link #${frag}: no such id on the page`);
    }
  }
}

// ---------- entries ----------

/**
 * Every entry file has its page in both languages, each list links every one of
 * them, and the two pages of an entry say the same: same rows, same section
 * ids, same outside links, and in the Chinese one Chinese headings around text
 * that is marked as English. The list loads its filter under a hashed name.
 */
const CALLS_PAGE = { en: "/calls/", "zh-Hant": "/zh-hant/calls/" };

/** What every entry says about fees, length and AI, read afresh. */
function venueTerms() {
  const script = join(ROOT, "..", "..", "skills", "journal-atlas", "scripts", "venue_terms.py");
  for (const exe of [process.env.PYTHON, "python3", "python", "py"].filter(Boolean)) {
    try {
      return JSON.parse(execFileSync(exe, [script, "--json"], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024, stdio: ["ignore", "pipe", "inherit"] }));
    } catch (e) {
      if (e.code !== "ENOENT") throw e;
    }
  }
  throw new Error("check-site: no Python interpreter found (set PYTHON)");
}

async function checkEntries({ LANGS }, generated) {
  const dir = join(ROOT, "..", "..", "skills", "journal-atlas", "references", "journals");
  const slugs = (await readdir(dir, { recursive: true })).filter((f) => f.endsWith(".md")).map((f) => f.split(/[\\/]/).pop().slice(0, -3));
  for (const lang of LANGS) {
    const list = await read(join(DIST, JOURNALS[lang], "index.html"));
    const linked = [...list.matchAll(/<li data-t="[^"]+"[^>]*><a href="([^"]+)"/g)].map((m) => m[1]);
    if (linked.length !== slugs.length || slugs.some((s) => !linked.includes(`${JOURNALS[lang]}${s}/`))) fail(JOURNALS[lang], `lists ${linked.length} entries; the knowledge base has ${slugs.length}`);
    const n = generated.filter((p) => p.lang === lang && isEntryPage(p.path)).length;
    if (n !== slugs.length) fail(JOURNALS[lang], `${n} entry pages; the knowledge base has ${slugs.length} entries`);
    const version = list.match(INDEX_FILTER)?.[1];
    const script = version && (await readFile(join(DIST, "assets", `journals-filter-${version}.js`)).catch(() => null));
    if (!script || createHash("sha256").update(script).digest("hex").slice(0, 10) !== version) fail(JOURNALS[lang], "does not load journals-filter.js under the hash of its content");
  }
  const parts = (html) => {
    const main = html.slice(html.indexOf("<main"), html.indexOf("</main>"));
    const list = (re) => [...main.matchAll(re)].map((m) => m[1]);
    return {
      rows: list(/<(tr|dt|li)[ >]/g).length,
      ids: list(/<h[2-6][^>]* id="([^"]+)"/g).join(" "),
      links: list(/<a href="(https?:[^"]+)"/g).join(" "),
      numbers: textOf(main.slice(main.indexOf("<article"), main.indexOf("</article>"))).match(/\d+/g)?.length,
    };
  };
  // The card at the top of every entry says about AI drafts and submission fees
  // what the calls page and its filter say: both are held to venue_terms.py.
  const terms = venueTerms();
  const verdicts = { en: ["Text drafted by AI: ", "not allowed", "not allowed; AI may only polish the language", "allowed only within limits", "this entry records no verdict; check the journal&#x27;s rules"], "zh-Hant": ["用 AI 起草：", "不可", "不可，AI 只准用來潤飾文字", "有限制", "條目沒有判定，請看期刊的規定"] };
  // Where the entry records no limit on AI text but something else (ai_notice.py). "May" is said only where the rule itself says so.
  const notices = {
    en: { lead: "AI rule: ", journal: "AI use must be disclosed (the journal&#x27;s own rule)", conference: "AI use must be disclosed (the conference&#x27;s own rule)", publisher: "AI use must be disclosed (the publisher&#x27;s general rule)", cited: "AI use must be disclosed (by the rule this entry cites)", silent: "the official pages read do not mention AI; that is not a permission", not_a_target: "not applicable: it has ceased or is not open to submissions",
      no_disclosure: "AI help with writing needs no disclosure; use in the research itself must be described", allowed: "AI may help with the writing; the rule asks for no disclosure", polishing: "AI may polish the text; the rule does not mention drafting", research: "the rule covers only use in the research; it does not mention writing", authorship: "the rule covers only authorship; it does not mention writing", authorship_research: "the rule covers only authorship and use in the research; it does not mention writing", short_type: "the rule covers only one short article type; it does not mention other papers", refused: "no verdict: the site refuses automated reading", unread: "no verdict: part of the rules could not be read", unpublished: "no verdict: the rule is not published yet", two_rules: "no verdict: it cites two publishers whose rules differ" },
    "zh-Hant": { lead: "AI 規定：", journal: "使用 AI 須揭露（期刊自己的規定）", conference: "使用 AI 須揭露（會議自己的規定）", publisher: "使用 AI 須揭露（出版社通用規定）", cited: "使用 AI 須揭露（依條目所引的規定）", silent: "官方頁面沒有提到 AI，不代表允許", not_a_target: "不適用，已停刊或不開放投稿",
      no_disclosure: "AI 協助寫作不須揭露；用在研究本身仍須說明", allowed: "可用 AI 協助寫作，條文沒有要求揭露", polishing: "可用 AI 潤飾文字，條文沒有提到起草", research: "條文只提到研究用途，沒有提到寫作", authorship: "條文只提到作者資格，沒有提到寫作", authorship_research: "條文只提到作者資格和研究用途，沒有提到寫作", short_type: "條文只提到一種短文，沒有提到一般論文", refused: "沒有判定：網站拒絕程式讀取", unread: "沒有判定：有部分規定沒讀到", unpublished: "沒有判定：規定尚未公布", two_rules: "沒有判定：引用兩家出版社，規定不同" },
  };
  // A call gives the short answer: whose rule it is, or why none is known, stands on the card.
  const short = {
    en: { disclose: "AI rule: AI use must be disclosed", unknown: "Text drafted by AI: not known; ask the journal" },
    "zh-Hant": { disclose: "AI 規定：使用 AI 須揭露", unknown: "用 AI 起草：不明，請問期刊" },
  };
  const onWriting = ["no_disclosure", "allowed", "polishing"];
  /** What an author pays: the same answer beside a call, on the card and in the filter. */
  const money = (lang, amount) => (lang === "en" ? amount : amount.replace(/USD /g, "US$").replace(/ to (?=\d)/g, "–"));
  const feeWords = {
    en: { call: { free: "Fee: usually free", unknown: "Fee: unknown" }, card: { free: "Usually free", unknown: "Fee unknown" } },
    "zh-Hant": { call: { free: "費用：通常免費", unknown: "費用：不明" }, card: { free: "通常免費", unknown: "費用不明" } },
  };
  const feeSays = (lang, where, fee, text) => {
    if (fee.answer !== "charged") return text.startsWith(feeWords[lang][where][fee.answer]);
    const due = [fee.submission, fee.publication, fee.page, fee.route === "open" && !fee.publication && fee.open_access].filter(Boolean);
    return !text.includes(feeWords[lang].card.free) && !/usually free/.test(text.slice(0, 30)) && due.every((amount) => text.includes(money(lang, amount)));
  };
  /** The sentence for one entry: on its card, and with its lead beside a call. */
  const answer = (lang, { ai_text, ai_notice }) => {
    const [lead, ...words] = verdicts[lang];
    const notice = !ai_text && ai_notice && notices[lang][ai_notice.by ?? ai_notice.kind];
    const text = notice || words[{ banned: 0, editing_only: 1, limited: 2 }[ai_text] ?? 3];
    return notice ? { card: text[0].toUpperCase() + text.slice(1), call: notice && ai_notice.kind === "disclose" ? short[lang].disclose : ["silent", "unknown"].includes(ai_notice.kind) || (ai_notice.kind === "writing" && !onWriting.includes(ai_notice.by)) ? short[lang].unknown : notices[lang].lead + text } : { card: lead + text, call: ai_text ? lead + text : short[lang].unknown };
  };
  const seen = {}, costs = {};
  let conditions = 0;
  for (const slug of slugs) {
    for (const lang of LANGS) {
      const at = `${JOURNALS[lang]}${slug}/`;
      const html = await read(join(DIST, at, "index.html"));
      const card = html.match(/<dl class="entry-facts[\s\S]*?<\/dl>/)?.[0] ?? "";
      const { ai_text, ai_notice, fee } = terms[slug];
      const want = answer(lang, terms[slug]).card;
      const cell = card.match(/<dt>(?:AI policy|AI 規定)<\/dt><dd>([\s\S]*?)<\/dd>/)?.[1];
      if (cell ? !cell.startsWith(`<strong class="fact-verdict">${want}</strong>`) : ai_text || ai_notice) fail(at, `the card does not open its AI cell with "${want}"`);
      if (cell) seen[want] = (seen[want] ?? 0) + 1;
      const cost = card.match(/<dt>(?:Cost to authors|作者要付的費用)<\/dt><dd><strong class="fact-verdict">([^<]*)<\/strong>([^<]*)/);
      if (cost) {
        costs[fee.answer] = (costs[fee.answer] ?? 0) + 1;
        if (!feeSays(lang, "card", fee, cost[1]) || !cost[2].trim()) fail(at, `the card says "${cost[1]}" about what an author pays; venue_terms.py says "${fee.answer}"`);
      }
      const varies = /Some authors or papers pay another amount or nothing|有些作者或文章付的金額不同，或不用付/.test(card);
      if (cost && varies !== fee.conditions) fail(at, `the card ${varies ? "says" : "does not say"} that the fee has conditions; author_fees.py says ${fee.conditions}`);
      if (varies) conditions++;
      const asks = card.match(/<dt>(?:Submission fee|投稿費)<\/dt><dd>(?:<span lang="en">)?([^<]*)/)?.[1] ?? null;
      if (asks !== fee.submission) fail(at, `the card says "${asks}" about a fee to submit; the calls page goes by "${fee.submission}"`);
    }
  }
  if (Object.values(metricsSeen).includes(0)) fail("/journals/", `the check of the metrics tables proves little: ${JSON.stringify(metricsSeen)}`);
  // Every answer the entries record must be on some card. The floor catches terms that were not read.
  const recorded = new Set(slugs.filter((slug) => terms[slug].ai_text || terms[slug].ai_notice).flatMap((slug) => LANGS.map((lang) => answer(lang, terms[slug]).card)));
  const absent = [...recorded].filter((text) => !seen[text]);
  if (absent.length || recorded.size < 30) fail("/journals/", `the cards show ${recorded.size - absent.length} of ${recorded.size} answers on AI; the check above proves little`);
  if (!conditions) fail("/journals/", "no card says that its fee has conditions; the check above proves nothing");
  if (Object.keys(costs).length !== 3) fail("/journals/", `the cards show ${Object.keys(costs).length} of the 3 answers on fees`);
  for (const lang of LANGS) {
    const html = await read(join(DIST, CALLS_PAGE[lang], "index.html"));
    let compared = 0;
    const paid = new Set();
    for (const [, tag, slug, row] of html.matchAll(/<li class="call"([^>]*data-j="[^"]*"[^>]*)>(?:(?!<\/ul>)[\s\S])*?\/journals\/([a-z0-9-]+)\/"((?:(?!<\/ul>)[\s\S])*)<\/ul>/g)) {
      const flat = (s) => textOf(s).replace(/\s+/g, "");
      const said = flat(row.replace(/<details>[\s\S]*?<\/details>/g, " "));
      if (!terms[slug]) continue;
      compared++;
      if (!said.includes(flat(answer(lang, terms[slug]).call))) fail(CALLS_PAGE[lang], `${slug}: its call and its entry's card disagree on AI`);
      const { fee } = terms[slug];
      paid.add(fee.answer);
      const line = textOf(row.match(/<li>([\s\S]*?)<\/li>/)?.[1] ?? "").replace(/\s+/g, " ").replace(/： /, "：").trim();
      if (!feeSays(lang, "call", fee, line)) fail(CALLS_PAGE[lang], `${slug}: its call says "${line}"; venue_terms.py says "${fee.answer}"`);
      if (!tag.includes(`data-pay="${fee.answer}"`)) fail(CALLS_PAGE[lang], `${slug}: the fee filter and the fee line disagree`);
    }
    if (compared < 20) fail(CALLS_PAGE[lang], `only ${compared} calls were compared with their entries on AI`);
    if (paid.size !== 3) fail(CALLS_PAGE[lang], `the calls show ${paid.size} of the 3 answers on fees; the check above proves little`);
  }
  for (const slug of slugs) {
    const [en, zh] = await Promise.all(LANGS.map((l) => read(join(DIST, JOURNALS[l], slug, "index.html"))));
    const [a, b] = [parts(en), parts(zh)];
    for (const k of ["rows", "ids", "links"]) if (a[k] !== b[k]) fail(`${JOURNALS["zh-Hant"]}${slug}/`, `not the same ${k} as the English page`);
    if (!/<article class="prose entry entry-source-text" lang="en">/.test(zh)) fail(`${JOURNALS["zh-Hant"]}${slug}/`, "the entry's text is not marked as English");
    if (!/<h2 id="identity" lang="zh-Hant">基本資料<\/h2>/.test(zh)) fail(`${JOURNALS["zh-Hant"]}${slug}/`, "the headings are not in Chinese");
    if (!zh.includes(`href="${JOURNALS.en}${slug}/" hrefLang="en"`)) fail(`${JOURNALS["zh-Hant"]}${slug}/`, "no line that leads to the English page");
  }
}

// ---------- calls for papers ----------

/**
 * /calls/ in every language shows every open call whose journal or host could
 * be checked, each with all its sources, and no other; it names every source
 * site with its read date; and data.json holds the same calls.
 */
async function checkCalls({ LANGS }, generated) {
  const dir = join(ROOT, "..", "..", "data", "calls-for-papers");
  const file = JSON.parse(await read(join(dir, "calls.json")));
  const sites = JSON.parse(await read(join(dir, "sources.json"))).sources.filter((s) => s.status === "read");
  const open = file.calls.filter((c) => c.deadline >= file.as_of);
  const want = open.filter((c) => ["entry", "evidence"].includes(c.verification.status));
  const pages = generated.filter((p) => isCalls(p.path));
  if (pages.length !== LANGS.length) fail("/calls/", `generated in ${pages.length} language(s), needs ${LANGS.length}`);
  for (const page of pages) {
    const html = await read(join(DIST, page.path, "index.html"));
    const shown = new Set([...html.matchAll(/data-ics="([^"]+)"/g)].map((m) => m[1]).filter((id) => !id.startsWith("entry-")));
    if (!html.includes('data-ics="entry-')) fail(page.path, "shows nothing from the entries");
    if (shown.size !== want.length || want.some((c) => !shown.has(c.id))) fail(page.path, `shows ${shown.size} calls; the data has ${want.length} to show`);
    const links = new Set([...html.matchAll(/href="([^"]+)"/g)].map((m) => decode(m[1])));
    for (const c of want) for (const s of c.sources) if (!links.has(s.url)) fail(page.path, `${c.id} does not link its source ${s.url}`);
    const list = html.slice(html.indexOf('id="sources"'));
    for (const s of sites) if (!list.includes(`href="${s.home}"`) || !list.includes(s.read)) fail(page.path, `the source list lacks ${s.site} or its read date`);
    const version = html.match(CALLS_SCRIPT)?.[1];
    const script = version && (await readFile(join(DIST, "assets", `calls-${version}.js`)).catch(() => null));
    if (!script || createHash("sha256").update(script).digest("hex").slice(0, 10) !== version) fail(page.path, "does not load calls.js under the hash of its content");
    if (await exists(join(DIST, "calls.js"))) fail("/calls.js", "is still served under a name that does not change with its content");
    // What a row says about drafts and what the filter goes by must agree.
    const refuses = page.path === "/calls/" ? "not allowed" : "不可";
    for (const [, tag, row] of html.matchAll(/<li class="call"([^>]*)>([\s\S]*?)<p class="call-links">/g)) {
      if (!row.includes('class="call-terms"')) continue; // a conference: no AI line, and no such filter on its tab
      const says = textOf(row.replace(/<details>[\s\S]*?<\/details>/g, " ")).includes(`${page.path === "/calls/" ? "Text drafted by AI:" : "用 AI 起草："} ${refuses}`);
      if (says !== tag.includes('data-noai="1"')) fail(page.path, `a row ${says ? "says" : "does not say"} "${refuses}" and its filter disagrees: ${textOf(row).slice(0, 100)}`);
    }
    // The script folds what one journal has beyond two calls, by this name.
    const journals = html.slice(html.indexOf('id="journals"'), html.indexOf('id="conferences"'));
    for (const [tag] of journals.matchAll(/<li class="call"(?![^>]*data-(?:j|entry)=)[^>]*><p class="call-title"><strong[^>]*>[^<]*/g)) fail(page.path, `a special issue without its journal's name: ${tag.slice(-80)}`);
    if (!html.includes('data-noai="1"')) fail(page.path, "no row refuses drafts; the check above proves nothing");
  }
  const data = JSON.parse(await read(join(DIST, "calls", "data.json")));
  if (data.calls.length !== want.length) fail("/calls/data.json", `holds ${data.calls.length} calls, needs ${want.length}`);
}

// ---------- subscriptions and the weeks ----------

/**
 * Every call on /calls/ that has an area is in that area's calendar; each feed
 * is XML with one item per call; and a week's page shows every row of its file.
 */
async function checkFeeds({ LANGS, FEED_NAMES, callsFeed, callsCalendar, weeklyFeed }, generated) {
  const isXml = (where, text) => {
    if (!text.startsWith("<?xml") || !text.trimEnd().endsWith("</rss>")) fail(where, "is not an RSS file");
    if (/&(?!(?:amp|lt|gt|quot);)/.test(text)) fail(where, "has an ampersand that is not escaped");
    const ids = [...text.matchAll(/<guid isPermaLink="false">([^<]+)</g)].map((m) => m[1]);
    if (new Set(ids).size !== ids.length || ids.length !== text.split("<item>").length - 1) fail(where, "two items share an id, or one has none");
    return ids.length;
  };
  for (const lang of LANGS) {
    const html = await read(join(DIST, CALLS_PAGE[lang], "index.html"));
    const rows = [...html.matchAll(/<li class="call"[^>]*data-a="([^"]*)"[^>]*>(?:(?!<li class="call")[\s\S])*?data-ics="(?!entry-)([^"]+)"/g)];
    if (rows.length < 100) fail(CALLS_PAGE[lang], `only ${rows.length} calls were compared with the calendars`);
    for (const name of FEED_NAMES) {
      const feed = callsFeed(lang, name);
      const items = isXml(feed, await read(join(DIST, feed)));
      if (name === "all") {
        if (items < 100) fail(feed, `has ${items} items`);
        continue;
      }
      const at = callsCalendar(lang, name);
      const text = await read(join(DIST, at));
      if (text.split("\r\n").some((line) => Buffer.byteLength(line) > 75)) fail(at, "has a line of more than 75 octets");
      const ids = new Set([...text.replace(/\r\n /g, "").matchAll(/^UID:(.+)@/gm)].map((m) => m[1]));
      if (ids.size !== text.split("BEGIN:VEVENT").length - 1) fail(at, "two events share an id");
      for (const [, area, id] of rows) if ((area === name) !== ids.has(id)) fail(at, `${id} is in the area "${area}" on the page`);
      if (!html.includes(`href="${feed}"`) || !html.includes(`href="${at}"`)) fail(CALLS_PAGE[lang], `does not link the feed and the calendar of ${name}`);
    }
    isXml(weeklyFeed(lang), await read(join(DIST, weeklyFeed(lang))));
  }
  const dir = join(ROOT, "..", "..", "data", "weekly");
  const weeks = (await readdir(dir)).filter((f) => f.endsWith(".json")).sort();
  for (const lang of LANGS) {
    const home = lang === "en" ? "/weekly/" : "/zh-hant/weekly/";
    for (const [path, file] of [[home, weeks.at(-1)], ...weeks.map((f) => [`${home}${f.slice(0, -5)}/`, f])]) {
      if (!generated.some((p) => p.path === path)) fail(path, "was not generated");
      const html = await read(join(DIST, path, "index.html"));
      const week = JSON.parse(await read(join(dir, file)));
      const part = (id, next) => html.slice(html.indexOf(`<h2 id="${id}"`), html.indexOf(`<h2 id="${next}"`));
      for (const [id, next, rows] of [["new", "closing", week.new_calls], ["closing", "changed", week.closing.calls], ["changed", "venues", week.changed], ["venues", "weeks", week.new_entries]]) {
        const shown = part(id, next).split("<li>").length - 1;
        if (shown !== rows.length) fail(path, `shows ${shown} rows under "${id}"; ${file} has ${rows.length}`);
      }
    }
  }
}

// ---------- editorial boards ----------

/**
 * The board data on the site (src/boards.tsx). The cross-board page exists in
 * every language and lists at least one person; every venue with a board file
 * shows its board on its entry page; and no page that shows board data marks
 * a person up in structured data (names are plain text, maintainer's decision
 * 2026-12-19).
 */
async function checkBoards({ LANGS, absoluteUrl }, generated) {
  const boardsPages = generated.filter((p) => p.langPaths && /\/boards\/$/.test(p.path));
  if (boardsPages.length !== LANGS.length) fail("/boards/", `generated in ${boardsPages.length} language(s), needs ${LANGS.length}`);
  const noPerson = (where, html) => {
    for (const [, body] of html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)) {
      if (/"@type":\s*"Person"/.test(body)) fail(where, "structured data marks up a schema.org Person on a page that lists board members");
    }
  };
  for (const page of boardsPages) {
    const html = await read(join(DIST, page.path, "index.html"));
    if (!(html.match(/class="board-person"/g) ?? []).length) fail(page.path, "lists no person on more than one board");
    if (!/<table class="plain-table">[\s\S]*?<a href="(\/zh-hant)?\/journals\/[a-z0-9-]+\/#editorial-board">/.test(html)) fail(page.path, "the list of journals covered links no entry page");
    noPerson(page.path, html);
  }
  const boardDir = join(ROOT, "..", "..", "data", "editorial-boards");
  const venues = (await readdir(boardDir))
    .filter((f) => f.endsWith(".json") && !["people-index.json", "aliases.json", "removals.json"].includes(f))
    .map((f) => f.slice(0, -".json".length));
  if (!venues.length) fail("data/editorial-boards", "no board files found");
  for (const [venue, lang] of venues.flatMap((v) => LANGS.map((l) => [v, l]))) {
    const where = `${JOURNALS[lang]}${venue}/`;
    const file = join(DIST, where, "index.html");
    if (!(await exists(file))) {
      fail(where, "has a board file but no entry page");
      continue;
    }
    const html = await read(file);
    if (!html.includes(`<h2 id="editorial-board">${lang === "en" ? "Editorial board" : "編輯委員會"}</h2>`)) fail(where, 'has a board file but no "Editorial board" section');
    if (!html.includes(`href="${lang === "en" ? "" : "/zh-hant"}/contribute/?venue=${venue}"`)) fail(where, "the board section lacks the removal and correction link");
    noPerson(where, html);
  }
  if (!generated.some((p) => absoluteUrl(p.path) === absoluteUrl("/boards/"))) fail("/boards/", "not generated");
}

// ---------- crawler files ----------

async function checkCrawlerFiles({ PAGES, SITE, absoluteUrl, LANGS }, generated) {
  const sitemap = await read(join(DIST, "sitemap.xml"));
  const locs = [...sitemap.matchAll(/<loc>([^<]*)<\/loc>/g)].map((m) => m[1]);
  const want = [...PAGES, ...generated].filter((p) => !p.noindex).map((p) => absoluteUrl(p.path));
  if (JSON.stringify([...locs].sort()) !== JSON.stringify([...want].sort())) {
    fail("sitemap.xml", `lists ${locs.join(", ")}; the indexable pages are ${want.join(", ")}`);
  }
  for (const [, d] of sitemap.matchAll(/<lastmod>([^<]*)<\/lastmod>/g)) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) fail("sitemap.xml", `lastmod "${d}" is not an ISO date`);
  }
  // Each <url> lists every language version and x-default, itself included.
  for (const [block] of sitemap.matchAll(/<url>[\s\S]*?<\/url>/g)) {
    const loc = block.match(/<loc>([^<]*)<\/loc>/)?.[1];
    const links = [...block.matchAll(/<xhtml:link rel="alternate" hreflang="([^"]+)" href="([^"]+)"/g)];
    // The Chinese page of an entry is noindex, so the English one stands alone.
    const alone = isEntryPage(new URL(loc).pathname);
    const needLinks = alone ? 2 : LANGS.length + 1;
    if (links.length !== needLinks) fail("sitemap.xml", `${loc} lists ${links.length} language alternates, needs ${needLinks}`);
    if (!links.some((m) => m[2] === loc)) fail("sitemap.xml", `${loc} does not list itself among its alternates`);
  }

  const robots = await read(join(DIST, "robots.txt"));
  if (!robots.includes(`Sitemap: ${SITE.url}/sitemap.xml`)) fail("robots.txt", "no Sitemap line for the canonical sitemap");
  if (/Disallow:\s*\/?\s*$/m.test(robots) || /Disallow:\s*\/(assets|\s)/.test(robots)) fail("robots.txt", "disallows the site or its assets");
  if ([...robots.matchAll(/^User-agent:\s*(\S+)/gim)].some((m) => m[1] !== "*")) fail("robots.txt", "a named user-agent group replaces `*` entirely under RFC 9309; copy every rule into it or remove it");

  const llms = await read(join(DIST, "llms.txt"));
  if (!llms.startsWith("# ")) fail("llms.txt", "must start with an H1");
  for (const [, url] of llms.matchAll(/\]\((https:\/\/[^)]+)\)/g)) {
    if (url.startsWith(SITE.url) && ![...PAGES, ...generated].some((p) => absoluteUrl(p.path) === url)) fail("llms.txt", `${url} is not a page of this site`);
  }

  // Link previews per language, and the downloadable share cards the home
  // page links to (scripts/make-brand-assets.py, scripts/make-share-cards.py).
  const images = [
    ["og.png", 1200, 630],
    ["og-zh-hant.png", 1200, 630],
    ...["share", "zh-hant/share"].flatMap((dir) => [
      [`${dir}/journal-atlas-portrait.png`, 1080, 1350],
      [`${dir}/journal-atlas-landscape.png`, 1200, 675],
    ]),
  ];
  for (const [file, wantW, wantH] of images) {
    if (!(await exists(join(DIST, file)))) {
      fail(file, "missing from dist/");
      continue;
    }
    const png = await readFile(join(DIST, file));
    const [w, h] = [png.readUInt32BE(16), png.readUInt32BE(20)];
    if (w !== wantW || h !== wantH) fail(file, `is ${w}x${h}, needs ${wantW}x${wantH}`);
    if (png.length > BUDGET.ogBytes) fail(file, `${png.length} bytes exceeds ${BUDGET.ogBytes}`);
  }
  for (const f of ["favicon.svg", "favicon-32.png", "apple-touch-icon.png", "_worker.js", "404.html", "zh-hant/404/index.html"]) {
    if (!(await exists(join(DIST, f)))) fail(f, "missing from dist/");
  }
}

// ---------- source and bundle rules ----------

async function checkSourceAndBundle() {
  const files = await walk(SRC);
  for (const f of files) {
    const rel = relative(ROOT, f).replace(/\\/g, "/");
    const text = await read(f);
    if (/\.(css|tsx?)$/.test(f) && !rel.endsWith("src/index.css") && !rel.endsWith("src/site.ts")) {
      // Comments may quote a hex value; code and CSS may not use one.
      const code = text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
      const hex = code.match(/#[0-9a-fA-F]{3,8}\b(?![\w-])/);
      if (hex && /\.css$/.test(f)) fail(rel, `hex colour ${hex[0]}: use a token from index.css`);
    }
    if (/\.tsx?$/.test(f) && /\b(localStorage|sessionStorage|indexedDB)\b|document\.cookie/.test(text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, ""))) {
      fail(rel, "uses a browser storage or cookie API; the footer and privacy page say the site uses none");
    }
    if (/\.css$/.test(f) && /@import|url\(\s*["']?https?:/.test(text)) fail(rel, "pulls CSS or an asset from another origin");
  }

  const assets = (await walk(join(DIST, "assets"))).filter((f) => !f.endsWith(".map"));
  const js = assets.filter((f) => extname(f) === ".js");
  const css = assets.filter((f) => extname(f) === ".css");
  const gz = async (list) => (await Promise.all(list.map(async (f) => gzipSync(await readFile(f)).length))).reduce((a, b) => a + b, 0);
  // JS a page loads up front: every /assets/*.js named by a script src or a
  // modulepreload link in any built HTML page.
  const upfront = new Set();
  for (const page of (await walk(DIST)).filter((f) => f.endsWith(".html"))) {
    for (const [, src] of (await read(page)).matchAll(/(?:src|href)="\/assets\/([^"]+\.js)"/g)) upfront.add(join(DIST, "assets", src));
  }
  const initial = js.filter((f) => upfront.has(f));
  const lazy = js.filter((f) => !upfront.has(f));
  if (initial.length === 0) fail("bundle", "no page loads any /assets/*.js; the up-front JS budget measured nothing");
  const jsGz = await gz(initial);
  const jsTotalGz = await gz(js);
  const cssGz = await gz(css);
  if (jsGz > BUDGET.jsGz) fail("bundle", `up-front JS is ${(jsGz / 1024).toFixed(1)} KB gzip, budget ${BUDGET.jsGz / 1024} KB`);
  if (jsTotalGz > BUDGET.jsTotalGz) fail("bundle", `all JS is ${(jsTotalGz / 1024).toFixed(1)} KB gzip, ceiling ${BUDGET.jsTotalGz / 1024} KB`);
  for (const f of lazy) {
    const g = await gz([f]);
    if (g > BUDGET.lazyChunkGz) fail(relative(DIST, f), `on-demand chunk is ${(g / 1024).toFixed(1)} KB gzip, cap ${BUDGET.lazyChunkGz / 1024} KB`);
  }
  if (cssGz > BUDGET.cssGz) fail("bundle", `CSS is ${(cssGz / 1024).toFixed(1)} KB gzip, budget ${BUDGET.cssGz / 1024} KB`);

  for (const f of css) {
    const body = await read(f);
    for (const [, n, unit] of body.matchAll(/font-size:\s*([\d.]+)(rem|px)/g)) {
      const px = unit === "rem" ? Number(n) * 16 : Number(n);
      if (px < 12) fail(relative(ROOT, f).replace(/\\/g, "/"), `font-size ${n}${unit} is under 12 px`);
    }
  }

  return { js, jsGz, jsTotalGz, cssGz };
}

async function checkApiOrigin({ SITE }, js) {
  const bundle = (await Promise.all(js.map(read))).join("\n");
  const apis = new Set([...bundle.matchAll(/https?:\/\/(?:api\.)[a-z0-9.-]+/g)].map((m) => m[0]));
  for (const a of apis) if (a !== SITE.apiUrl) fail("bundle", `calls ${a}, but site.ts and the worker's CSP allow ${SITE.apiUrl}`);
  if (/localhost:8000/.test(bundle) && !process.env.ALLOW_LOCAL_API) {
    fail("bundle", "was built for http://localhost:8000: VITE_API_BASE is not set, so the live site would call a local API (set ALLOW_LOCAL_API=1 for a local preview build)");
  }
  const worker = await read(join(DIST, "_worker.js"));
  if (!worker.includes(`const API_ORIGIN = "${SITE.apiUrl}"`)) fail("_worker.js", "API_ORIGIN differs from SITE.apiUrl in site.ts");
}

// ---------- the worker, run over dist/ ----------

async function checkWorker({ SITE }, js) {
  const worker = (await import(pathToFileURL(join(DIST, "_worker.js")).href)).default;
  const env = { ASSETS: makeAssets(DIST) };
  const get = (path, host = "journal-atlas.chroniclecore.com") => worker.fetch(new Request(`https://${host}${path}`), env);
  const need = (where, cond, msg) => cond || fail(`worker ${where}`, msg);

  const home = await get("/");
  const csp = home.headers.get("content-security-policy") ?? "";
  need("/", home.status === 200, `status ${home.status}`);
  need("/", /default-src 'self'/.test(csp) && /script-src 'self' https:\/\/static\.cloudflareinsights\.com(;|$)/.test(csp) && !/unsafe-/.test(csp), "CSP is missing, allows unsafe-inline/eval, or allows a script host other than the Cloudflare beacon");
  need("/", csp.includes(`connect-src 'self' ${SITE.apiUrl} https://cloudflareinsights.com`), "CSP connect-src does not name exactly the API origin and the beacon's report host");
  need("/", /frame-ancestors 'none'/.test(csp) && /object-src 'none'/.test(csp), "CSP lacks frame-ancestors/object-src 'none'");
  need("/", /max-age=31536000/.test(home.headers.get("strict-transport-security") ?? ""), "no HSTS");
  need("/", home.headers.get("x-content-type-options") === "nosniff", "no nosniff");
  need("/", home.headers.get("x-frame-options") === "DENY", "no X-Frame-Options");
  need("/", home.headers.get("referrer-policy") === "strict-origin-when-cross-origin", "no Referrer-Policy");
  need("/", /camera=\(\)/.test(home.headers.get("permissions-policy") ?? ""), "no Permissions-Policy");
  need("/", /must-revalidate/.test(home.headers.get("cache-control") ?? "") && !/stale-while-revalidate/.test(home.headers.get("cache-control") ?? ""), "HTML must revalidate and never stale-while-revalidate");

  const about = await get("/about");
  need("/about", about.status === 308 && about.headers.get("location")?.endsWith("/about/"), `expected a redirect to /about/, got ${about.status}`);
  const aboutSlash = await get("/about/");
  need("/about/", aboutSlash.status === 200, `status ${aboutSlash.status}`);

  const asset = "/assets/" + js[0].split(/[\\/]/).pop();
  const a = await get(asset);
  need(asset, /immutable/.test(a.headers.get("cache-control") ?? ""), "hashed asset is not immutable");

  const missing = await get("/no-such-page-xyz");
  need("unknown URL", missing.status === 404, `status ${missing.status}: a soft 404 (200 on a missing page) is what this prevents`);
  need("unknown URL", (await missing.text()).includes("Page not found"), "the 404 body is not the 404 page");
  need("unknown URL", /noindex/.test(await (await get("/404.html")).text()), "404.html is indexable");

  // Under /zh-hant/ an unknown URL gets the Chinese 404 page, still with status 404.
  const zhMissing = await get("/zh-hant/no-such-page-xyz");
  need("unknown /zh-hant/ URL", zhMissing.status === 404, `status ${zhMissing.status}`);
  need("unknown /zh-hant/ URL", (await zhMissing.text()).includes("找不到頁面"), "the 404 body is not the Chinese 404 page");
  const zhHome = await get("/zh-hant/");
  need("/zh-hant/", zhHome.status === 200, `status ${zhHome.status}`);
  need("/zh-hant/", /Content-Security-Policy|content-security-policy/i.test([...zhHome.headers.keys()].join(",")), "the Chinese pages lack the security headers");
  // A renamed entry keeps its old address. Entry pages exist in English only.
  const renamedZh = await get("/zh-hant/journals/computers-and-compositioncomputers-and-composition/");
  need("renamed entry, Chinese", renamedZh.status === 301 && new URL(renamedZh.headers.get("location"), "http://x").pathname === "/zh-hant/journals/computers-and-composition/", `got ${renamedZh.status}`);
  const renamed = await get("/journals/computers-and-compositioncomputers-and-composition/");
  const renamedTo = new URL(renamed.headers.get("location") ?? "https://x/").pathname;
  need("renamed entry", renamed.status === 301 && renamedTo === "/journals/computers-and-composition/", `got ${renamed.status} to ${renamedTo}`);
  need("renamed entry", (await get(renamedTo)).status === 200, `${renamedTo} does not exist`);

  need("/zh-hant", (await get("/zh-hant")).status === 308, "/zh-hant does not redirect to /zh-hant/");

  for (const f of ["/robots.txt", "/sitemap.xml", "/llms.txt"]) {
    const r = await get(f);
    need(f, r.status === 200 && !(r.headers.get("content-type") ?? "").includes("text/html"), `status ${r.status}, ${r.headers.get("content-type")} (the SPA shell must not answer for it)`);
  }

  const pagesDev = await get("/about/", "journal-atlas.pages.dev");
  need("pages.dev", pagesDev.status === 302 && pagesDev.headers.get("location") === "https://journal-atlas.chroniclecore.com/about/", "pages.dev host is not redirected to the canonical domain");
}

// ---------- run ----------

const ssr = await import(pathToFileURL(join(ROOT, "dist-ssr", "entry-server.js")).href);
const SITE_EMAIL = ssr.SITE.contact.email;
const generated = JSON.parse(await read(join(ROOT, "dist-ssr", "generated-pages.json")));
await checkTokens();
await checkPages(ssr);
await checkGenerated(ssr, generated);
await checkEntries(ssr, generated);
await checkBoards(ssr, generated);
await checkCalls(ssr, generated);
await checkFeeds(ssr, generated);
await checkEmailOff();
await checkCrawlerFiles(ssr, generated);
const { js, jsGz, jsTotalGz, cssGz } = await checkSourceAndBundle();
await checkApiOrigin(ssr, js);
await checkWorker(ssr, js);

if (failures.length) {
  console.error(`check-site: ${failures.length} problem(s)\n` + failures.map((f) => `  - ${f}`).join("\n"));
  process.exit(1);
}
console.log(
  `check-site: ok (${ssr.PAGES.length} pages, ${generated.length} generated, JS ${(jsGz / 1024).toFixed(1)} KB gzip up front + ${((jsTotalGz - jsGz) / 1024).toFixed(1)} KB on demand, CSS ${(cssGz / 1024).toFixed(1)} KB gzip)`
);
