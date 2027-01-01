/**
 * The site while the browser translates it. Run after `npm run build`:
 *
 *   npm run check:translate
 *   node scripts/translate-check.mjs --only=after-en   one scenario
 *
 * Chrome's translation (and Google Translate elsewhere) takes each text node out
 * of the page and puts <font><font>translated text</font></font> in its place.
 * React keeps pointing at the node that is gone: removing it throws
 * NotFoundError, and changing its text changes nothing on the screen. This
 * opens the built pages in a real Chrome, translates them the same way (from an
 * isolated world, as Chrome does, and again whenever text appears), uses them
 * quickly, and fails when
 *
 *   - the page throws, or shows the "something broke" screen;
 *   - the page ends up saying anything other than the same steps give without a
 *     translation (stale, missing or doubled text);
 *   - a render error is not recovered from, or loses what was typed.
 *
 * No dependency: it speaks to Chrome over its debugging port. The API is mocked
 * in the page, so nothing leaves the machine. Set CHROME to a browser that is
 * not in one of the usual places.
 */
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { startServer } from "./pages-emulator.mjs";

const DIST = join(dirname(fileURLToPath(import.meta.url)), "..", "dist");
const PORT = Number(process.env.TRANSLATE_CHECK_PORT ?? 4691);
const only = process.argv.find((a) => a.startsWith("--only="))?.slice(7);

const CHROME = [
  process.env.CHROME,
  "/usr/bin/google-chrome",
  "/usr/bin/google-chrome-stable",
  "/usr/bin/chromium",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
].find((p) => p && existsSync(p));
if (!CHROME) {
  console.error("translate-check: no Chrome found; set CHROME to its path");
  process.exit(1);
}

// ---------- Chrome ----------

const profile = await mkdtemp(join(tmpdir(), "ja-translate-"));
const chrome = spawn(CHROME, [
  "--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run",
  "--no-default-browser-check", "--disable-extensions", "--disable-background-networking",
  ...(process.env.CI ? ["--no-sandbox"] : []), "about:blank",
]);
const endpoint = await new Promise((resolve, reject) => {
  let log = "";
  chrome.stderr.on("data", (d) => {
    log += d;
    const m = log.match(/DevTools listening on (ws:\S+)/);
    if (m) resolve(m[1]);
  });
  chrome.on("exit", (code) => reject(new Error(`Chrome exited (${code}): ${log.slice(-500)}`)));
  setTimeout(() => reject(new Error(`Chrome did not start: ${log.slice(-500)}`)), 30000).unref();
});
// A browser that stops answering would leave every wait below open for ever.
// A whole run takes well under a minute.
setTimeout(() => {
  console.error("translate-check: no result after 4 minutes; the browser stopped answering");
  chrome.kill();
  process.exit(1);
}, Number(process.env.TRANSLATE_CHECK_LIMIT_MS) || 240000).unref();
const socket = new WebSocket(endpoint);
await new Promise((resolve, reject) => {
  socket.onopen = resolve;
  socket.onerror = reject;
});
let nextId = 0;
const waiting = new Map();
const listeners = new Map();
socket.onmessage = ({ data }) => {
  const msg = JSON.parse(data);
  if (msg.id) {
    const { resolve, reject } = waiting.get(msg.id);
    waiting.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message));
    else resolve(msg.result);
  } else listeners.get(msg.sessionId)?.(msg);
};
const send = (method, params = {}, sessionId) =>
  new Promise((resolve, reject) => {
    const id = ++nextId;
    waiting.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params, sessionId }));
  });

// ---------- what runs in the page ----------

/** The mocked API, in the page's own world. */
function mockApi(callIds) {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const json = (body) => new Response(JSON.stringify(body), { headers: { "content-type": "application/json" } });
  const ev = (name, data) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;
  const stream = (events) =>
    new Response(
      new ReadableStream({
        async start(c) {
          for (const e of events) {
            await sleep(60);
            c.enqueue(new TextEncoder().encode(e));
          }
          c.close();
        },
      }),
    );
  const paper = {
    topics: ["Embodied cognition", "Social neuroscience"], fields: ["psychology"], methodology: "qualitative", sensitive_content: [],
    applied: [{ key: "fields", value: ["psychology"] }, { key: "word_count", value: 9000 }],
  };
  const candidate = (name, extra) => ({
    name, slug: "x", score: 81.2, coverage: 0.7, tied_with: 1, tier: "Sourced", publisher: "Example", issn: "1568-7759",
    url: "https://example.org", publication_status: null, warnings: [], disputes: [], needs_waiver: true, partial_topics: true, wants_open_access: false,
    fee: { answer: "charged", pay: "yes", route: "open", open_access: "USD 3,655", submission: null, asks_to_submit: null, publication: null, abroad: null, page: null, page_unpriced: false, conditions: true, donation: false, some: [], extra: [] },
    top_topics: [{ name: "Embodied cognition", count: 40 }], topic_basis: "match", ...extra,
  });
  const stage = (s, status, more) => ev("stage", { stage: s, status, ...more });
  const budget = { state: "open", left: 900, left_share: 0.8, resets: "2027-01-01" };
  const answers = {
    "/api/coverage": () =>
      json({
        total: 20, tiers: { tier1: 5, tier2: 0, ai: 15 }, core_fields: ["psychology"], core_label: "psychology", absent: ["Law"], absent_checked: "2026-12-01",
        fields: [{ field: "psychology", label: "Psychology", tier1: 5, tier2: 0, ai: 5, total: 10 }, { field: "philosophy", label: "Philosophy", tier1: 0, tier2: 0, ai: 10, total: 10 }],
        human_evidence: { first_hand_reports: 2, first_hand_public_log: 1, external_contributors: 0, recorded: "2026-12-01" },
      }),
    "/healthz": async () => {
      await sleep(600); // once the page is translated
      if (location.search === "?down") throw new TypeError("Failed to fetch");
      return json({ status: "ok" });
    },
    "/api/health": () =>
      json({
        status: "ok", provider: "anthropic", extraction_model: "m", synthesis_model: "m", provider_ready: true,
        limits: { global_used_today: 1, global_daily_limit: 250, per_client_hourly_limit: 10, per_client_daily_limit: 30 },
        budget: { search: budget, calls: { ...budget, left: 700 } },
      }),
    "/api/recommend": () =>
      stream([
        stage("parsing", "start"),
        stage("parsing", "done", { paper, unstated: ["Budget"], unstated_keys: ["budget"] }),
        stage("screening", "start"),
        stage("screening", "done", { calls: callIds, left_out: [{ reason: "fee", count: 4 }], ranking_notes: [{ code: "narrow", count: 1, of: 3, venues: ["Journal B"], text: "The first venue matches 1 of your 3 topics. These match more: Journal B." }], candidates: [candidate("Journal A"), candidate("Journal B", { score: 60, topic_basis: "none" })] }),
        stage("synthesis", "start"),
        ev("text", { delta: "## Recommendation\n\n**Journal A** fits" }),
        ev("text", { delta: " your topic.\n\n- one\n" }),
        ev("text", { delta: "- two\n\nAnd *more* words." }),
        stage("synthesis", "done"),
        ev("done", { outcome: "completed" }),
      ]),
    "/api/topics": () => json(["Embodied Cognition", "Phenomenology and Mind"]),
    "/api/followup": () => stream([ev("text", { delta: "An answer" }), ev("text", { delta: " in two parts." }), ev("done", { outcome: "completed" })]),
    "/api/calls": async () => {
      await sleep(80);
      return json({ ids: callIds, entries: [], read: { labels: ["HCI"], title_words: [], kinds: [], deadline_from: null, deadline_to: null } });
    },
    "/api/contribute": () => new Response(JSON.stringify({ id: "abc123" }), { status: 202 }),
  };
  const real = window.fetch;
  window.pending = 0;
  window.fetch = async (url, init) => {
    const { origin, pathname } = new URL(url, location.href);
    window.pending++;
    try {
      if (pathname === "/api/recommend") window.asked = JSON.parse(init.body);
      if (answers[pathname]) return await answers[pathname]();
      if (origin !== location.origin) throw new Error(`translate-check does not mock ${pathname}`);
      const response = await real(url, init);
      return new Response(await response.blob(), response);
    } finally {
      window.pending--;
    }
  };
}

/**
 * The translation, in a world of its own. `when`: "before" the page's script
 * runs, "during" (from then on every millisecond, so also between React's
 * reading of the page and its first change to it), or "after" the page has loaded.
 */
function translator(when) {
  const SKIP = "script,style,noscript,textarea,code,pre,font,[translate=no],.notranslate";
  const swap = (text) => {
    if (!text.nodeValue.trim() || !text.parentElement || text.parentElement.closest(SKIP)) return;
    const outer = document.createElement("font");
    const inner = document.createElement("font");
    outer.append(inner);
    inner.textContent = `\u00ab${text.nodeValue}\u00bb`;
    if (when === "during") return text.replaceWith(outer);
    text.parentNode.insertBefore(outer, text);
    text.remove();
  };
  const all = () => {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const found = [];
    while (walker.nextNode()) found.push(walker.currentNode);
    found.forEach(swap);
  };
  const begin = () => {
    all();
    if (when === "during") return setInterval(all, 1);
    let queued = false;
    new MutationObserver(() => {
      if (queued) return;
      queued = true;
      // The real one answers after a request; long enough for React to act in between.
      setTimeout(() => {
        queued = false;
        all();
      }, 15);
    }).observe(document.body, { childList: true, characterData: true, subtree: true });
  };
  if (when !== "after") document.addEventListener("readystatechange", () => document.readyState === "interactive" && begin());
  else addEventListener("load", () => setTimeout(begin, 150));
}

/** Shared by the steps below; also in the page's own world. */
function helpers() {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const all = (sel) => [...document.querySelectorAll(sel)];
  window.t = {
    sleep,
    all,
    async until(what, test) {
      for (let i = 0; i < 200; i++) {
        if (test()) return;
        await sleep(25);
      }
      throw new Error(`timed out: ${what}`);
    },
    /** Until nothing is being fetched and the page has stayed the same for a while. */
    async settled() {
      let last = "";
      let since = performance.now();
      while (performance.now() - since < 500) {
        await sleep(50);
        const now = document.querySelector("#root").innerHTML;
        if (window.pending || now !== last) since = performance.now();
        last = now;
      }
    },
    /** Until React has taken over the element: before that, a click is lost. */
    ready: (sel) =>
      window.t.until(`React on ${sel}`, () => Object.keys(document.querySelector(sel) ?? {}).some((k) => k.startsWith("__reactProps"))),
    type(sel, value) {
      const el = document.querySelector(sel);
      const proto = el instanceof HTMLTextAreaElement ? HTMLTextAreaElement : HTMLInputElement;
      Object.getOwnPropertyDescriptor(proto.prototype, "value").set.call(el, value);
      el.dispatchEvent(new Event("input", { bubbles: true }));
    },
    /** What the page says, with the translation's marks taken off. */
    text() {
      const copy = document.querySelector("#root").cloneNode(true);
      // Parsed as text when it comes with the page, empty when React makes it.
      copy.querySelectorAll("noscript").forEach((n) => n.remove());
      return copy.textContent.replace(/[\u00ab\u00bb]/g, "").replace(/\s+/g, " ");
    },
  };
}

// ---------- the steps ----------

const STEPS = {
  async home() {
    const { sleep, all, until, type } = window.t;
    await window.t.ready("#paper-text");
    const pick = (v) => document.querySelector(`input[name=start][value=${v}]`).click();
    const main = () => document.querySelector(".try-actions button");
    for (let i = 0; i < 12; i++) {
      pick(["direction", "calls", "paper"][i % 3]);
      await sleep(i % 4 ? 5 : 40);
    }
    type("#paper-text", "A qualitative paper on embodied cognition.");
    main().click();
    await until("a recommendation", () => document.querySelector(".feedback-line"));
    await sleep(80);
    all(".candidate-header").forEach((b) => b.click());
    await sleep(40);
    all(".candidate-header")[0].click();
    type("#followup-q", "Why?");
    await sleep(30);
    document.querySelector("#followup-q").nextElementSibling.click();
    await until("an answer", () => /in two parts/.test(window.t.text()));
    await sleep(80);
    pick("calls");
    await sleep(20);
    main().click();
    await until("calls", () => document.querySelector(".calls-results .call-filters"));
    await sleep(60);
    pick("direction");
    await sleep(20);
    main().click();
    await until("a second recommendation", () => document.querySelector(".feedback-line"));
    await sleep(80);
    // Correct the topics that were read: take one away, add one with Enter and
    // leave one typed, then search again.
    const shown = all(".topics-list li").length;
    document.querySelector(".topics-list button").click();
    await until("one topic fewer", () => all(".topics-list li").length === shown - 1);
    if (!document.activeElement.closest(".topics-field")) throw new Error("the keyboard was lost when a topic went away");
    type("#topic-add", "Phenomenology and Mind");
    await sleep(30);
    document.querySelector("#topic-add").dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true }));
    await until("one topic more", () => all(".topics-list li").length === shown);
    type("#topic-add", "  my own words ");
    await sleep(30);
    document.querySelector(".limits button[type=submit]").click();
    await until("the topics sent", () => window.asked.conditions?.topics);
    const sent = window.asked.conditions.topics;
    if (sent.length !== shown + 1 || sent.at(-2) !== "Phenomenology and Mind" || sent.at(-1) !== "my own words" || window.asked.start !== "direction")
      throw new Error(`other topics were sent: ${JSON.stringify(window.asked)}`);
    await until("a third recommendation", () => document.querySelector(".feedback-line"));
    pick("paper");
    await window.t.settled();
    if (document.querySelector("#paper-text").value.length < 20) throw new Error("the text in the box is gone");
  },
  async contribute() {
    const { sleep, all, until, type } = window.t;
    await window.t.ready("#cf-message");
    await sleep(200);
    for (let i = 0; i < 8; i++) {
      all("input[name=kind]")[[1, 3, 2, 0][i % 4]].click();
      await sleep(i % 3 ? 5 : 40);
    }
    document.querySelector("button[type=submit]").click();
    await sleep(40);
    type("#cf-venue", "Journal A");
    type("#cf-message", "Something about it.");
    document.querySelector("input[name=consent]").click();
    await sleep(20);
    document.querySelector("button[type=submit]").click();
    await until("the thank-you", () => document.querySelector(".contribute-sent"));
    await sleep(40);
    document.querySelector(".contribute-sent button").click();
  },
  async status() {
    await window.t.settled();
  },
  /** The list of journals: its filter works on a translated page, and counts the same. */
  async journals() {
    const { sleep, until, type } = window.t;
    await until("the filter", () => !document.querySelector("#index-filter").hidden);
    const shown = () => [...document.querySelectorAll(".entry-list > li")].filter((li) => !li.hidden).length;
    const pick = (id, value) => {
      const el = document.querySelector(id);
      el.value = value;
      el.dispatchEvent(new Event("change", { bubbles: true }));
    };
    const counts = [shown()];
    type("#index-q", "journal of");
    await sleep(40);
    counts.push(shown());
    pick("#index-tier", "Sourced");
    await sleep(40);
    counts.push(shown());
    pick("#index-type", "j");
    type("#index-q", "");
    await sleep(40);
    counts.push(shown());
    pick("#index-tier", "");
    pick("#index-lang", "Chinese");
    await sleep(40);
    counts.push(shown());
    pick("#index-lang", "");
    type("#index-q", "人類學刊"); // inside a longer Chinese name
    await sleep(40);
    counts.push(shown());
    if (counts.some((n) => !n) || new Set(counts).size !== counts.length) throw new Error(`the filter shows ${counts.join(", ")}`);
  },
  /** An entry page has no script; it only has to survive with its text and links. */
  async entry() {
    if (!document.querySelector("#identity") || !document.querySelector(".lang-switch")) throw new Error("the entry is not there");
    await window.t.settled();
  },
  /** A render error of any kind: the page comes back by itself, with the text still in the box. */
  async recover() {
    const { sleep, until, type } = window.t;
    await window.t.ready("#paper-text");
    await sleep(200);
    type("#paper-text", "Keep this text.");
    document.querySelector("input[name=start][value=direction]").click();
    await sleep(50);
    // The first change React makes to the page fails, as it would for any outside interference.
    const real = {};
    let broken = 0;
    for (const name of ["removeChild", "insertBefore", "appendChild"]) {
      const fn = (real[name] = Node.prototype[name]);
      Node.prototype[name] = function (...args) {
        // In the page itself, not while React prepares elements outside it: there it just tries again.
        if (this.isConnected && !broken++) throw new DOMException("made to fail by translate-check", "NotFoundError");
        return fn.apply(this, args);
      };
    }
    document.querySelector(".try-actions button").click();
    await sleep(400);
    Object.assign(Node.prototype, real);
    if (!broken) throw new Error("the made-up failure never happened");
    await until("the page to come back", () => document.querySelector("#paper-text"));
    if (document.querySelector("#paper-text").value !== "Keep this text.") throw new Error("the text in the box is gone");
    if (!document.querySelector("input[name=start][value=direction]").checked) throw new Error("the chosen start is gone");
  },
};

async function run(path, steps, translate, callIds) {
  const { browserContextId } = await send("Target.createBrowserContext");
  const { targetId } = await send("Target.createTarget", { url: "about:blank", browserContextId, width: 1000, height: 900 });
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  const errors = [];
  let onLoad;
  const loaded = new Promise((resolve) => (onLoad = resolve));
  listeners.set(sessionId, ({ method, params }) => {
    if (method === "Page.loadEventFired") onLoad();
    if (method === "Runtime.exceptionThrown") errors.push(params.exceptionDetails.exception?.description ?? params.exceptionDetails.text);
    if (method === "Runtime.consoleAPICalled" && params.type === "error") errors.push(params.args.map((a) => a.description ?? a.value).join(" "));
  });
  const page = (method, params) => send(method, params, sessionId);
  try {
    await Promise.all([page("Page.enable"), page("Runtime.enable")]);
    await page("Page.addScriptToEvaluateOnNewDocument", { source: `(${mockApi})(${JSON.stringify(callIds)});(${helpers})()` });
    if (translate) await page("Page.addScriptToEvaluateOnNewDocument", { source: `(${translator})(${JSON.stringify(translate)})`, worldName: "translate" });
    await page("Page.navigate", { url: `http://localhost:${PORT}${path}` });
    await loaded;
    const { result, exceptionDetails } = await page("Runtime.evaluate", {
      expression: `(${translate ? "window.t.until('a translation', () => document.querySelector('font'))" : "Promise.resolve()"}).then(${STEPS[steps].toString().replace(/^async \w+/, "async function")}).then(() => window.t.settled()).then(() => ({ text: window.t.text(), fonts: document.querySelectorAll("font").length, broke: !!document.querySelector("main[role=alert]") }))`,
      awaitPromise: true,
      returnByValue: true,
    });
    if (exceptionDetails) errors.push(exceptionDetails.exception?.description ?? exceptionDetails.text);
    return { errors, ...result.value };
  } finally {
    listeners.delete(sessionId);
    await send("Target.disposeBrowserContext", { browserContextId });
  }
}

/** Where two texts part, for the report. */
function difference(a, b) {
  let i = 0;
  while (i < a.length && a[i] === b[i]) i++;
  return `at ${i}: expected "${a.slice(Math.max(0, i - 30), i + 60)}", got "${b.slice(Math.max(0, i - 30), i + 60)}"`;
}

// Markup translated before React took it over (the whole page, or the form on
// the contribute page, which arrives later) no longer matches what React expects;
// React says so (418: hydration failed) and renders it anew, which is right.
const EXPECTED = { translated: /React error #(418|423|425)/, recover: /made to fail by translate-check/ };

const failures = [];
const server = await startServer({ dist: DIST, port: PORT });
try {
  const callIds = JSON.parse(await readFile(join(DIST, "calls", "data.json"), "utf8"))
    .calls.filter((c) => c.deadline > "2027-02")
    .slice(0, 3)
    .map((c) => c.id);
  const pages = ["en", "zh"].flatMap((lang) => {
    const root = lang === "en" ? "" : "/zh-hant";
    return [
      { name: `home-${lang}`, path: `${root}/`, steps: "home" },
      { name: `contribute-${lang}`, path: `${root}/contribute/`, steps: "contribute" },
      { name: `status-${lang}`, path: `${root}/status/`, steps: "status" },
      { name: `status-down-${lang}`, path: `${root}/status/?down`, steps: "status" },
      { name: `journals-${lang}`, path: `${root}/journals/`, steps: "journals" },
      { name: `entry-${lang}`, path: `${root}/journals/mind/`, steps: "entry" },
    ];
  });
  await Promise.all([
    ...pages.map(async ({ name, path, steps }) => {
      const plain = await run(path, steps, null, callIds);
      if (plain.errors.length) failures.push(`${name}, not translated: ${plain.errors[0].slice(0, 300)}`);
      for (const when of ["after", "before", "during"]) {
        const label = `${when}-${name}`;
        if (only && !label.startsWith(only) && label !== only) continue;
        const r = await run(path, steps, when, callIds);
        const errors = r.errors.filter((e) => !EXPECTED.translated.test(e));
        const problems = errors.slice(0, 2).map((e) => e.slice(0, 300));
        if (r.broke) problems.push("shows the error screen");
        if (!r.fonts) problems.push("was not translated, so this proves nothing");
        if (r.text !== undefined && plain.text !== undefined && r.text !== plain.text) problems.push(`says something else ${difference(plain.text, r.text)}`);
        problems.forEach((p) => failures.push(`${label}: ${p}`));
        console.log(`${problems.length ? "FAIL" : "ok  "} ${label}`);
      }
    }),
    ...[["en", "/"], ["zh", "/zh-hant/"]].map(async ([lang, path]) => {
      const r = await run(path, "recover", null, callIds);
      const errors = r.errors.filter((e) => !EXPECTED.recover.test(e));
      if (r.broke) errors.push("still shows the error screen");
      errors.slice(0, 2).forEach((e) => failures.push(`recover-${lang}: ${e.slice(0, 300)}`));
      console.log(`${errors.length ? "FAIL" : "ok  "} recover-${lang}`);
    }),
  ]);
} finally {
  server.close();
  server.closeAllConnections();
  await send("Browser.close").catch(() => {});
  await new Promise((r) => (chrome.exitCode === null ? chrome.on("exit", r) : r()));
  await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {});
}
if (failures.length) {
  console.error(`\ntranslate-check: ${failures.length} problem(s)\n${failures.map((f) => `  ${f}`).join("\n")}`);
  process.exit(1);
}
console.log("translate-check: ok");
