/**
 * Write every page's first render into its own HTML file, plus the files a
 * crawler asks for: sitemap.xml, robots.txt, llms.txt.
 *
 * Without this the served HTML is an empty <div id="root">, and everything on
 * the page — what the tool is, where the source lives, who made it — exists
 * only for clients that run the bundle. Crawlers that render JavaScript see it;
 * link checkers, `curl`, and many crawlers do not. Prerendering costs one build
 * step and nothing at runtime: main.tsx hydrates this markup rather than
 * replacing it.
 *
 * Only the initial state is rendered. Everything that comes from the API
 * (coverage counts, model names, rate limits) is fetched in effects, which do
 * not run on the server, so this markup is exactly the client's first render
 * and hydration has nothing to reconcile.
 *
 * Output, from the page list in src/site.ts:
 *   dist/index.html            /
 *   dist/<page>/index.html     /about/, /ai/, /privacy/, /status/
 *   dist/zh-hant/...           the same set in Traditional Chinese
 *   dist/404.html              served with a 404 status for any unknown URL
 *   dist/zh-hant/404.html      the same for unknown URLs under /zh-hant/ (the
 *                              Pages worker picks it, see public/_worker.js)
 *   dist/journals/index.html   every knowledge-base entry, by field (English only)
 *   dist/journals/<slug>/      one page per entry, rendered from its Markdown;
 *                              no <script>: nothing on them runs in the browser;
 *                              with the venue's editorial board where
 *                              data/editorial-boards/ has one (src/boards.tsx)
 *   dist/calls/, dist/zh-hant/calls/, dist/calls/data.json
 *                              open calls for papers, from
 *                              data/calls-for-papers/ (src/calls-page.tsx)
 *   dist/boards/, dist/zh-hant/boards/
 *                              who sits on more than one of those boards, from
 *                              people-index.json; no <script> either
 *   dist/sitemap.xml, robots.txt, llms.txt
 *   dist-ssr/generated-pages.json  the generated pages, for scripts/check-site.mjs
 *
 * Runs as the last build step, after the SSR build of src/entry-server.tsx
 * into dist-ssr/. scripts/check-site.mjs then inspects what was written.
 */
import { execFileSync } from "node:child_process";
import { mkdir, readFile, readdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = dirname(fileURLToPath(import.meta.url));
const DIST = join(ROOT, "dist");
const EMPTY_ROOT = '<div id="root"></div>';

/**
 * Cloudflare's Email Address Obfuscation (a zone-wide setting) rewrites any
 * address it finds into a /cdn-cgi/l/email-protection link and injects its
 * email-decode.min.js into the page. That script is same-origin, so the CSP
 * lets it run: every page would ship a script the site did not write. The
 * address here is the site's own published contact, so it is marked to be
 * left alone; Cloudflare skips what sits between these two comments.
 * React ignores comments it did not write when it hydrates.
 */
const emailOff = (html) =>
  html.replace(/<a href="mailto:[^"]*"[^>]*>[\s\S]*?<\/a>/g, (link) => `<!--email_off-->${link}<!--/email_off-->`);
const SEO_MARKER = "<!--seo-->";

const { render, prepareContribute, PAGES, LANGS, LANG_TAG, headTags, sitemapXml, robotsTxt, llmsTxt, entryPage, indexPage, entryHtml, splitEntry, renderEntryPage, renderIndexPage, boardData, boardSection, boardsPage, renderBoardsPage, publicCalls, callsPage, renderCallsPage } = await import(
  "./dist-ssr/entry-server.js"
);
const template = await readFile(join(DIST, "index.html"), "utf8");

// A second run would find the root already filled; fail rather than guess.
if (!template.includes(EMPTY_ROOT) || !template.includes(SEO_MARKER)) {
  console.error(`prerender: dist/index.html needs an empty ${EMPTY_ROOT} and a ${SEO_MARKER} marker`);
  process.exit(1);
}

/**
 * The last commits that touched the entries, for the Contribute page's "Recent
 * changes" list. Read at build time; with no git or no history (an exported
 * tarball, a shallow clone with no entry commits) the list is empty and the
 * page leaves the section out rather than failing the build.
 */
function recentChanges(limit = 15) {
  try {
    const out = execFileSync(
      "git",
      ["log", "--no-merges", `-${limit}`, "--format=%H%x09%cs%x09%s", "--", "skills/journal-atlas/references/journals/"],
      { cwd: join(ROOT, "..", ".."), encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] },
    );
    return out
      .split("\n")
      .map((line) => line.split("\t"))
      .filter(([hash, date, subject]) => /^[0-9a-f]{40}$/.test(hash ?? "") && /^\d{4}-\d{2}-\d{2}$/.test(date ?? "") && subject)
      .map(([hash, date, ...rest]) => ({ hash, date, subject: rest.join(" ") }));
  } catch {
    return [];
  }
}
const changes = recentChanges();
prepareContribute(changes);
console.log(`prerender: ${changes.length} recent changes for the Contribute page`);

function outFile(page) {
  if (page.path === "/") return join(DIST, "index.html");
  if (page.path.endsWith(".html")) return join(DIST, page.path.slice(1));
  return join(DIST, page.path, "index.html");
}

for (const page of PAGES) {
  // The path a 404 page is rendered for is irrelevant, but it must resolve to
  // the not-found body, so hand it one nothing else uses.
  // It must resolve to the not-found page of the page's own language.
  const unknown = page.lang === "en" ? "/__not-found__/" : "/zh-hant/__not-found__/";
  const pathname = page.id === "notfound" ? unknown : page.path;
  // No whitespace around the markup: hydration walks the DOM node by node, and
  // a newline inside #root is a text node the server sent and the client did not.
  const html = template
    .replace('<html lang="en">', `<html lang="${LANG_TAG[page.lang]}">`)
    .replace(SEO_MARKER, headTags(page))
    .replace(EMPTY_ROOT, `<div id="root">${emailOff(render(pathname))}</div>`);
  const file = outFile(page);
  await mkdir(dirname(file), { recursive: true });
  await writeFile(file, html);
}

/**
 * The last commit that touched the files a page is built from, as the page's
 * `lastmod`. Null when git or history is unavailable (a shallow CI checkout,
 * an exported tarball): the sitemap then omits `lastmod` rather than stamping
 * every page with the build date, which would say "changed today" for pages
 * that did not.
 */
function lastmod(page) {
  try {
    const out = execFileSync("git", ["log", "-1", "--format=%cs", "--", ...page.sources], {
      cwd: ROOT,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
    return /^\d{4}-\d{2}-\d{2}$/.test(out) ? out : null;
  } catch {
    return null;
  }
}

// ---------- entry pages ----------

const REPO = join(ROOT, "..", "..");
const ENTRY_DIR = "skills/journal-atlas/references/journals";

/** The JSON that one of the skill's scripts prints. */
function fromScript(name, ...args) {
  const script = join(REPO, "skills", "journal-atlas", "scripts", name);
  for (const exe of [process.env.PYTHON, "python3", "python", "py"].filter(Boolean)) {
    try {
      return JSON.parse(
        execFileSync(exe, [script, ...args], { cwd: REPO, encoding: "utf8", maxBuffer: 64 * 1024 * 1024, stdio: ["ignore", "pipe", "inherit"] }),
      );
    } catch (e) {
      if (e.code !== "ENOENT") throw e;
    }
  }
  throw new Error(`prerender: no Python interpreter found for ${name} (set PYTHON)`);
}

/** The entry list, from the script that shares the scorer's tier detector. */
const manifest = () => fromScript("site_manifest.py");

/** Last commit date of every entry file, from one `git log` (newest first). */
function entryDates() {
  const dates = new Map();
  try {
    const out = execFileSync("git", ["log", "--format=@%cs", "--name-only", "--", ENTRY_DIR], {
      cwd: REPO,
      encoding: "utf8",
      maxBuffer: 256 * 1024 * 1024,
      stdio: ["ignore", "pipe", "ignore"],
    });
    let date = null;
    for (const line of out.split("\n")) {
      if (line.startsWith("@")) date = line.slice(1);
      else if (line && date && !dates.has(line)) dates.set(line, date);
    }
  } catch {
    // No git or no history: pages and the sitemap go without a date.
  }
  return dates;
}

// Entry pages run nothing in the browser, so they leave out the bundle.
const staticTemplate = template.replace(/\s*<script type="module"[^>]*><\/script>/g, "").replace(/\s*<link rel="modulepreload"[^>]*>/g, "");
if (staticTemplate.includes("<script")) {
  console.error("prerender: the entry-page template still has a <script> tag");
  process.exit(1);
}
const writePage = async (page, body, script = "") => {
  const file = outFile(page);
  await mkdir(dirname(file), { recursive: true });
  await writeFile(file, staticTemplate.replace("</head>", `${script}</head>`).replace(SEO_MARKER, headTags(page)).replace(EMPTY_ROOT, `<div id="root">${emailOff(body)}</div>`));
};

// ---------- editorial boards ----------

const BOARD_DIR = "data/editorial-boards";
const NOT_A_BOARD = new Set(["people-index.json", "aliases.json", "removals.json"]);
const readJson = async (file) => JSON.parse(await readFile(join(REPO, BOARD_DIR, file), "utf8"));
const boardFiles = await Promise.all(
  (await readdir(join(REPO, BOARD_DIR))).filter((f) => f.endsWith(".json") && !NOT_A_BOARD.has(f)).sort().map(readJson),
);
// Throws, and so fails the build, if the index and the board files disagree.
const boards = boardData(boardFiles, await readJson("people-index.json"), await readJson("aliases.json"));

/** The last commit to the board data, as the cross-board page's date. */
function boardsDate() {
  try {
    const out = execFileSync("git", ["log", "-1", "--format=%cs", "--", BOARD_DIR], {
      cwd: REPO,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
    return /^\d{4}-\d{2}-\d{2}$/.test(out) ? out : null;
  } catch {
    return null;
  }
}

const entries = manifest();
const dates = entryDates();
const slugs = new Set(entries.map((e) => e.slug));
const generated = [];
let withBoard = 0;
for (const e of entries) {
  const markdown = await readFile(join(REPO, ENTRY_DIR, e.path), "utf8");
  const page = entryPage(e, dates.get(`${ENTRY_DIR}/${e.path}`) ?? null);
  const { body, about } = splitEntry(markdown);
  const board = boardSection(boards, e.slug, slugs);
  if (board) withBoard++;
  await writePage(page, renderEntryPage(page, e, entryHtml(e, body, slugs), entryHtml(e, about, slugs), board));
  generated.push(page);
}
const missingEntry = boardFiles.filter((b) => !slugs.has(b.venue)).map((b) => b.venue);
if (missingEntry.length) {
  console.error(`prerender: board files with no entry page: ${missingEntry.join(", ")}`);
  process.exit(1);
}
// The cross-board page in every language: static like the entry pages, but
// with its own <html lang>.
const boardsLastmod = boardsDate();
for (const lang of LANGS) {
  const page = boardsPage(lang, boardsLastmod);
  const file = outFile(page);
  await mkdir(dirname(file), { recursive: true });
  await writeFile(
    file,
    staticTemplate
      .replace('<html lang="en">', `<html lang="${LANG_TAG[lang]}">`)
      .replace(SEO_MARKER, headTags(page))
      .replace(EMPTY_ROOT, `<div id="root">${emailOff(renderBoardsPage(page, boards, slugs))}</div>`),
  );
  generated.push(page);
}
console.log(`prerender: ${withBoard} entry pages with an editorial board; the cross-board page lists ${boards.multi.length} people`);

// ---------- calls for papers ----------

const readCalls = async (file) => JSON.parse(await readFile(join(REPO, "data/calls-for-papers", file), "utf8"));
const venueTerms = fromScript("venue_terms.py", "--json");
const calls = publicCalls(await readCalls("calls.json"), venueTerms);
// What the entries record, by the same search the API and the skill use.
const entryCalls = fromScript("query_calls.py", "--json", "--limit", "10000", "--today", calls.asOf).from_entries
  // One row per special issue where the data has them; the entry's sentence would repeat those.
  .filter((c) => c.kind !== "special-issue" || !calls.calls.some((k) => k.own && k.venue === c.entry))
  .map((c) => ({ ...c, terms: venueTerms[c.entry] }));
const callSources = (await readCalls("sources.json")).sources.filter((s) => s.status === "read");
const unnamed = calls.calls.flatMap((c) => c.sources).find((s) => !callSources.some((k) => k.site === s.site));
if (unnamed) {
  console.error(`prerender: a call names the source "${unnamed.site}", which sources.json does not list as read`);
  process.exit(1);
}
for (const lang of LANGS) {
  const page = callsPage(lang, calls.asOf);
  const file = outFile(page);
  const body = emailOff(renderCallsPage(page, calls, entryCalls, callSources));
  await mkdir(dirname(file), { recursive: true });
  await writeFile(
    file,
    staticTemplate
      .replace('<html lang="en">', `<html lang="${LANG_TAG[lang]}">`)
      .replace("</head>", '<script src="/calls.js" defer></script></head>')
      .replace(SEO_MARKER, headTags(page))
      // A function: a "$" in a title must not be read as a pattern.
      .replace(EMPTY_ROOT, () => `<div id="root">${body}</div>`),
  );
  generated.push(page);
}
await writeFile(join(DIST, "calls", "data.json"), JSON.stringify(calls));
console.log(`prerender: ${calls.calls.length} open calls for papers and ${entryCalls.length} from the entries`);

const newest = [...dates.values()].sort().at(-1) ?? null;
const index = indexPage(newest);
// The one static page with a script: a filter over the list it already holds.
await writePage(index, renderIndexPage(index, entries), '<script src="/journals-filter.js" defer></script>');
generated.unshift(index);
await writeFile(
  join(ROOT, "dist-ssr", "generated-pages.json"),
  JSON.stringify(
    generated.map(({ path, lang, langPaths, title, description, noindex, lastmod }) => ({ path, lang, langPaths, title, description, noindex: Boolean(noindex), lastmod })),
  ),
);
console.log(`prerender: wrote ${entries.length} entry pages and the index (${generated.filter((p) => !p.noindex).length} indexable)`);

await writeFile(join(DIST, "sitemap.xml"), sitemapXml(lastmod, generated));
await writeFile(join(DIST, "robots.txt"), robotsTxt());
await writeFile(join(DIST, "llms.txt"), llmsTxt());
console.log(`prerender: wrote ${PAGES.length} pages, sitemap.xml, robots.txt, llms.txt`);
