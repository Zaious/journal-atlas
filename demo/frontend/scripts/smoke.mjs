/**
 * Post-deploy check, against any base URL. The list is the one the sibling
 * product sites keep in their release gate (docs/status/SITE_SPEC.md, O2):
 * the pages, robots.txt, sitemap.xml, llms.txt, an unknown URL that must be a
 * 404, and the response headers. It reads, and sends one POST that is invalid on
 * purpose (consent missing), so it can never add a contribution; no cookie.
 *
 *   npm run smoke                                       local preview (npm run preview)
 *   node scripts/smoke.mjs https://journal-atlas.chroniclecore.com
 *   node scripts/smoke.mjs http://localhost:4600 --api http://localhost:8000
 *
 * Exit 1 if anything fails. On the live site before this branch is deployed it
 * is expected to fail, which is the point: the failures are the gap list.
 */
import { createHash } from "node:crypto";

const args = process.argv.slice(2);
const apiFlag = args.indexOf("--api");
const api = apiFlag >= 0 ? args.splice(apiFlag, 2)[1] : "https://api.journal-atlas.chroniclecore.com";
const base = (args[0] ?? "http://localhost:4600").replace(/\/$/, "");

// The zone answers some default User-Agents with 403, so identify as a browser-like client.
// Ask like a browser does. Cloudflare injects some scripts (Web Analytics) only
// into responses for requests that accept HTML, so a bare request sees a page no
// visitor gets; found on the first deploy, 2026-11-24.
const headers = {
  "user-agent": "Mozilla/5.0 (compatible; journal-atlas-smoke)",
  accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
};
const results = [];
const check = (name, ok, detail = "") => results.push({ name, ok, detail });
// A known, accepted result: reported as EXPECTED, not hidden and not a failure.
// Each one says why it is accepted, and is only accepted under the condition
// written next to it; outside that condition it is an ordinary failure.
const expected = (name, detail) => results.push({ name, ok: true, expected: true, detail });

async function get(url) {
  try {
    const r = await fetch(url, { headers, redirect: "manual" });
    return { r, text: await r.text() };
  } catch (e) {
    return { r: null, text: "", error: String(e) };
  }
}

// Every page in both languages. The Chinese ones live under /zh-hant/ and must
// say so in <html lang> and point back at their English counterpart.
const PAGES = ["/", "/about/", "/ai/", "/contribute/", "/connect/", "/privacy/", "/status/", "/boards/", "/calls/", "/weekly/"];
for (const lang of ["en", "zh-Hant"]) {
  for (const page of PAGES) {
    const path = lang === "en" ? page : `/zh-hant${page}`;
    const { r, text } = await get(base + path);
    check(`${path} is a 200 HTML page`, r?.status === 200 && (r.headers.get("content-type") ?? "").includes("text/html"), r ? `${r.status} ${r.headers.get("content-type")}` : "no response");
    check(`${path} has its own <title> and one <h1>`, /<title>[^<]+<\/title>/.test(text) && (text.match(/<h1[\s>]/g) ?? []).length === 1);
    check(`${path} is <html lang="${lang}">`, text.includes(`<html lang="${lang}"`));
    check(`${path} canonical points at itself`, page === "/status/" || text.includes(`<link rel="canonical" href="https://journal-atlas.chroniclecore.com${path}"`));
    if (page !== "/status/") {
      check(`${path} names its other-language version (hreflang)`, text.includes('hreflang="zh-Hant"') && text.includes('hreflang="en"') && text.includes('hreflang="x-default"'));
    }
  }
}
const zhMissing = await get(base + "/zh-hant/no-such-page-smoke-test");
check("an unknown /zh-hant/ URL is a real 404 with the Chinese page", zhMissing.r?.status === 404 && zhMissing.text.includes("找不到頁面"), zhMissing.r ? String(zhMissing.r.status) : "no response");

const home = await get(base + "/");
const h = (name) => home.r?.headers.get(name) ?? "";
check("headers: Content-Security-Policy", /default-src 'self'/.test(h("content-security-policy")), h("content-security-policy") || "absent");
check("headers: Strict-Transport-Security", /max-age=\d{7,}/.test(h("strict-transport-security")), h("strict-transport-security") || "absent");
check("headers: X-Content-Type-Options nosniff", h("x-content-type-options") === "nosniff");
check("headers: Referrer-Policy", h("referrer-policy") === "strict-origin-when-cross-origin", h("referrer-policy") || "absent");
check("headers: X-Frame-Options or frame-ancestors", h("x-frame-options") === "DENY" || /frame-ancestors/.test(h("content-security-policy")));
check("headers: no cookie is set", !home.r?.headers.get("set-cookie"), home.r?.headers.get("set-cookie") ?? "");
// The build gate checks dist/; this checks what is actually served, which the
// CDN can change. The site says its only third-party script is the Cloudflare
// Web Analytics beacon, which Cloudflare injects into browser requests and the
// CSP allows (maintainer, 2026-12-19; docs/status/SITE_SPEC.md). Anything else
// third-party, or a CSP that opens more than the beacon's two hosts, fails.
const thirdParty = [...home.text.matchAll(/<script\b[^>]*\bsrc="(https?:)?\/\/[^"]*"/g)].map((m) => m[0]);
const analytics = /cloudflareinsights|googletagmanager|google-analytics|gtag\(|posthog|plausible\.io|adsbygoogle|googlesyndication/i;
const beaconOnly = thirdParty.every((t) => /src="https:\/\/static\.cloudflareinsights\.com\/beacon/.test(t));
const otherAnalytics = analytics.test(home.text.replace(/<script\b[^>]*static\.cloudflareinsights\.com[^>]*>(<\/script>)?/g, ""));
check("served HTML has no third-party or analytics script other than the Cloudflare beacon", beaconOnly && !otherAnalytics, thirdParty.join(" ").slice(0, 160));
const csp = h("content-security-policy");
check(
  "CSP allows the beacon's script and report hosts and no other third party",
  /script-src 'self' https:\/\/static\.cloudflareinsights\.com(;|$)/.test(csp) &&
    /connect-src 'self' https:\/\/api\.journal-atlas\.chroniclecore\.com https:\/\/cloudflareinsights\.com(;|$)/.test(csp),
  csp,
);

// Cloudflare's Email Address Obfuscation injects a same-origin script the CSP
// cannot block; prerender wraps the address in <!--email_off--> so it does not.
check("served HTML has no Cloudflare email-decode script", !/email-decode/.test(home.text));

const robots = await get(base + "/robots.txt");
check("/robots.txt is plain text with a Sitemap line", robots.r?.status === 200 && !(robots.r.headers.get("content-type") ?? "").includes("html") && /^Sitemap: /m.test(robots.text), robots.r ? `${robots.r.status} ${robots.r.headers.get("content-type")}` : "no response");
const sitemap = await get(base + "/sitemap.xml");
check("/sitemap.xml is XML and lists the indexable pages", sitemap.r?.status === 200 && /<urlset/.test(sitemap.text) && ["/about/", "/ai/", "/privacy/", "/zh-hant/about/", "/zh-hant/privacy/"].every((p) => sitemap.text.includes(p)), sitemap.r ? `${sitemap.r.status} ${sitemap.r.headers.get("content-type")}` : "no response");
check("/sitemap.xml leaves out the noindex status page", !/\/status\//.test(sitemap.text));
// Entry pages: the index, then the first entry of each tier it lists. A page is
// noindex exactly when the sitemap leaves it out; Estimated and Skeleton pages
// are always noindex (Sourced and AI-Researched ones are indexed only when the
// entry has enough filled in, see site_manifest.py). No entry page ships a script.
const index = await get(base + "/journals/");
check("/journals/ is a 200 HTML page with one <h1>", index.r?.status === 200 && (index.text.match(/<h1[\s>]/g) ?? []).length === 1, index.r ? String(index.r.status) : "no response");
check("/sitemap.xml lists /journals/", sitemap.text.includes(`${base}/journals/</loc>`) || sitemap.text.includes("chroniclecore.com/journals/</loc>"));
const firstOfTier = new Map();
for (const [, path, tier] of index.text.matchAll(/<a href="(\/journals\/[a-z0-9-]+\/)">[^<]*<\/a> <span class="entry-tier">([^<]+)<\/span>/g)) {
  if (!firstOfTier.has(tier)) firstOfTier.set(tier, path);
}
// Every tier the corpus still has must be listed. Estimated is required only
// while the API reports any (the last ones moved to AI-Researched 2026-12-19).
let tierCounts = null;
try {
  tierCounts = JSON.parse((await get(api + "/api/coverage")).text).tiers;
} catch {}
const wantTiers = ["Sourced", "AI-Researched", ...(tierCounts?.tier2 === 0 ? [] : ["Estimated"])];
check("/journals/ lists entries of every tier the corpus has", wantTiers.every((t) => firstOfTier.has(t)), `want ${wantTiers.join(", ")}; got ${[...firstOfTier.keys()].join(", ")}`);
for (const [tier, path] of firstOfTier) {
  const { r, text } = await get(base + path);
  const robots = text.match(/<meta name="robots" content="([^"]*)"/)?.[1] ?? "";
  const noindex = /noindex/.test(robots);
  const inSitemap = sitemap.text.includes(`${path}</loc>`);
  check(`${path} (${tier}) is a 200 page with one <h1> and its own canonical`, r?.status === 200 && (text.match(/<h1[\s>]/g) ?? []).length === 1 && text.includes(`<link rel="canonical" href="https://journal-atlas.chroniclecore.com${path}"`), r ? String(r.status) : "no response");
  check(`${path} (${tier}) is noindex exactly when the sitemap leaves it out`, noindex === !inSitemap, `${robots}; in sitemap: ${inSitemap}`);
  if (tier === "Estimated" || tier === "Skeleton") check(`${path} (${tier}) is noindex`, noindex, robots);
  check(`${path} ships no script of its own`, ![...text.matchAll(/<script\b[^>]*>/g)].some(([t]) => !/application\/ld\+json/.test(t) && !/cloudflareinsights/.test(t)));
}

// The Chinese list and one of its entries: the same number of entries, the list
// indexed, the entry noindex, each with the switch to its English page.
const zhIndex = await get(base + "/zh-hant/journals/");
const rowsOf = (html) => (html.match(/<li data-t="/g) ?? []).length;
check("/zh-hant/journals/ lists as many entries as /journals/", zhIndex.r?.status === 200 && rowsOf(zhIndex.text) > 0 && rowsOf(zhIndex.text) === rowsOf(index.text), `${rowsOf(zhIndex.text)} and ${rowsOf(index.text)}`);
check("/zh-hant/journals/ is Chinese, indexed and in the sitemap", /<html lang="zh-Hant"/.test(zhIndex.text) && !/content="noindex/.test(zhIndex.text) && /\/zh-hant\/journals\/<\/loc>/.test(sitemap.text));
const filterScript = zhIndex.text.match(/<script src="(\/assets\/journals-filter-[0-9a-f]+\.js)"/)?.[1];
check("the filter of the list loads", Boolean(filterScript) && (await get(base + filterScript)).r?.status === 200, String(filterScript));
const zhEntry = zhIndex.text.match(/<a href="(\/zh-hant\/journals\/[a-z0-9-]+\/)"/)?.[1] ?? "/zh-hant/journals/none/";
const zhPage = await get(base + zhEntry);
check(`${zhEntry} is a noindex page with Chinese headings and its English page one switch away`, zhPage.r?.status === 200 && /content="noindex/.test(zhPage.text) && zhPage.text.includes('lang="zh-Hant">基本資料</h2>') && zhPage.text.includes(`class="lang-switch" href="${zhEntry.replace("/zh-hant", "")}"`), zhPage.r ? String(zhPage.r.status) : "no response");
check("no Chinese entry page is in the sitemap", !/\/zh-hant\/journals\/[a-z0-9-]+\/<\/loc>/.test(sitemap.text));

// Editorial boards (src/boards.tsx): the cross-board page lists people, and the
// first journal it lists shows its board on its entry page.
const boardsPage = await get(base + "/boards/");
const people = (boardsPage.text.match(/class="board-person"/g) ?? []).length;
check("/boards/ is a 200 page with one <h1> that lists at least one person", boardsPage.r?.status === 200 && (boardsPage.text.match(/<h1[\s>]/g) ?? []).length === 1 && people > 0, boardsPage.r ? `${boardsPage.r.status}, ${people} people` : "no response");
check("/sitemap.xml lists /boards/", /\/boards\/<\/loc>/.test(sitemap.text));
const boardEntry = boardsPage.text.match(/<a href="(\/journals\/[a-z0-9-]+\/)#editorial-board">/)?.[1];
if (boardEntry) {
  const { r, text } = await get(base + boardEntry);
  check(`${boardEntry} has the "Editorial board" section`, r?.status === 200 && text.includes('<h2 id="editorial-board">Editorial board</h2>'), r ? String(r.status) : "no response");
} else {
  check("/boards/ links an entry page with a board", false, "no /journals/<slug>/#editorial-board link found");
}

// Open calls (src/calls-page.tsx): the page and the file the home page reads
// hold the same number of calls.
const callsPage = await get(base + "/calls/");
const listed = (callsPage.text.match(/data-ics="(?!entry-)/g) ?? []).length;
const callsData = await get(base + "/calls/data.json");
let records = -1;
try {
  records = JSON.parse(callsData.text).calls.length;
} catch {
  /* reported below */
}
check("/calls/ lists calls, and /calls/data.json holds the same ones", listed > 0 && listed === records, `${listed} on the page, ${records} in the file`);
// The page and its script are cached apart: the script must be the one the page was built with.
// Right after a deploy some servers do not have the new file yet, so ask again.
const [callsScript, callsHash] = callsPage.text.match(/\/assets\/calls-([0-9a-f]{10})\.js/) ?? [];
let servedHash;
for (let i = 0; callsScript && i < 6 && servedHash !== callsHash; i++) {
  if (i) await new Promise((r) => setTimeout(r, 5000));
  servedHash = createHash("sha256").update((await get(base + callsScript)).text).digest("hex").slice(0, 10);
}
check("/calls/ gets the filter it was built with", !!callsHash && servedHash === callsHash, `page ${callsHash}, served ${servedHash}`);

// What a feed reader and a calendar app ask for.
for (const [path, type, start] of [["/calls/feeds/all.xml", "xml", "<?xml"], ["/zh-hant/calls/feeds/education.xml", "xml", "<?xml"], ["/weekly/feed.xml", "xml", "<?xml"], ["/calls/feeds/education.ics", "text/calendar", "BEGIN:VCALENDAR"]]) {
  const { r, text } = await get(base + path);
  check(`${path} is served as ${type}`, r?.status === 200 && (r.headers.get("content-type") ?? "").includes(type) && text.startsWith(start), r ? `${r.status} ${r.headers.get("content-type")}` : "no response");
}

const llms = await get(base + "/llms.txt");
check("/llms.txt is plain text starting with an H1", llms.r?.status === 200 && /^# /.test(llms.text), llms.r ? `${llms.r.status} ${llms.r.headers.get("content-type")}` : "no response");
const missing = await get(base + "/no-such-page-smoke-test");
check("an unknown URL is a real 404", missing.r?.status === 404, missing.r ? String(missing.r.status) : "no response");
const ads = await get(base + "/ads.txt");
check("/ads.txt is absent (no ads on this site)", ads.r?.status === 404, ads.r ? String(ads.r.status) : "no response");

const healthz = await get(api + "/healthz");
check("API /healthz answers ok", healthz.r?.status === 200 && /"ok"/.test(healthz.text), healthz.r ? String(healthz.r.status) : "no response");
let coverage = null;
try {
  coverage = JSON.parse((await get(api + "/api/coverage")).text);
} catch {
  /* reported below */
}
check("API /api/coverage reports tier totals and a dated human-evidence record", Boolean(coverage?.tiers && coverage?.human_evidence?.recorded), coverage ? "fields missing: this backend predates the change" : "no JSON");
let health = null;
try {
  health = JSON.parse((await get(api + "/api/health")).text);
} catch {
  /* reported below */
}
// The contribution endpoint exists and validates. The body is invalid on purpose
// (no consent), so this can never put anything into the review queue.
let contrib = null;
try {
  contrib = await fetch(api + "/api/contribute", {
    method: "POST",
    headers: { ...headers, "content-type": "application/json" },
    body: JSON.stringify({ kind: "other", message: "smoke test", source: "site", consent: false }),
  });
} catch {}
check("API POST /api/contribute answers an invalid body with 422", contrib?.status === 422, contrib ? String(contrib.status) : "no response");
check("API /api/health reports how many contributions wait (a number only)", typeof health?.contributions_pending === "number", health ? String(health.contributions_pending) : "no JSON");
check("API /api/health names the provider and both models", Boolean(health?.provider && health?.extraction_model && health?.synthesis_model), health ? JSON.stringify({ provider: health.provider }) : "no JSON");
// The language model. On 2026-12-22 nothing here noticed whether searches worked:
// a used-up balance or a retired model left every other line green. The backend
// checks once a day that both models exist (free, no search is sent) and records
// when a visitor's request last worked and last failed.
check("API has a key for its language model", health?.provider_ready === true, health ? `provider_ready ${health.provider_ready}` : "no JSON");
const model = health?.model;
const modelDetail = model ? JSON.stringify(model) : "no model block: this backend predates the check";
if (model?.probe === "unknown") expected("the language models have been checked", "not checked yet: the backend has just started, or MODEL_PROBE is off");
else check("the language models named in the settings exist and answer", model?.probe === "ok", modelDetail);
const ago = (stamp) => (stamp ? (Date.now() - Date.parse(stamp)) / 3_600_000 : Infinity);
const failing = ago(model?.last_failure) < 24 && ago(model?.last_failure) < ago(model?.last_success);
check("no visitor's search failed at the language model in the last 24 hours without a later success", Boolean(model) && !failing, modelDetail);

const failed = results.filter((x) => !x.ok);
for (const x of results) {
  const tag = x.expected ? "EXPECTED" : x.ok ? "PASS" : "FAIL";
  console.log(`${tag}  ${x.name}${(x.ok && !x.expected) || !x.detail ? "" : `  [${x.detail}]`}`);
}
const nExpected = results.filter((x) => x.expected).length;
console.log(
  `\nsmoke: ${results.length - failed.length}/${results.length} passed against ${base} (API ${api})` +
    (nExpected ? `, of which ${nExpected} expected (see EXPECTED lines)` : ""),
);
process.exit(failed.length ? 1 : 0);
