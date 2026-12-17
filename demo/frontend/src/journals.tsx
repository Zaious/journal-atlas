/**
 * One page per knowledge-base entry, and an index of them, built at build time.
 *
 * Server-only: entry-server.tsx exports these to prerender.js, which reads the
 * entry list from skills/journal-atlas/scripts/site_manifest.py (so the tier,
 * and with it whether a page may be indexed, comes from the same
 * `detect_tier` the scorer and the API use) and the Markdown from disk.
 *
 * The pages ship no JavaScript: the entry is rendered here, the frame is plain
 * links, and nothing on them needs React in the browser. prerender.js drops
 * the bundle's <script> tag from them, so the JS budget does not move.
 *
 * What a page says beyond the entry itself is limited to how the entry was
 * written (its tier), when its file last changed, and where to read the source
 * or report a mistake. Pages of Estimated and Skeleton entries are noindex and
 * stay out of the sitemap: they are estimated from similar venues or mostly
 * blank, the thin pages the site spec (M2) keeps out of search results.
 */
import type { ReactNode } from "react";
import { renderToStaticMarkup, renderToString } from "react-dom/server";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { Layout } from "./components/Layout";
import { LangContext } from "./i18n";
import { ISSUES_URL, JOURNALS_PATH, SITE, type PageMeta } from "./site";

/** One item of site_manifest.py's output. */
export interface ManifestEntry {
  slug: string;
  path: string;
  folder: string;
  name: string;
  tier: "Sourced" | "AI-Researched" | "Estimated" | "Skeleton";
  disputes: string[];
  venue_type: string | null;
  publisher: string | null;
  issn: string[];
  last_verified: string | null;
}

const ENTRY_ROOT = "skills/journal-atlas/references/journals";
const INDEXABLE = new Set(["Sourced", "AI-Researched"]);

/** What each tier means, in the words SEED_DATA_QUALITY.md and the /ai/ page use. */
const TIER_LINE: Record<ManifestEntry["tier"], string> = {
  Sourced: "Sourced: every claim cites a source.",
  "AI-Researched": "AI-Researched: researched per venue by AI, with sources and marked blanks.",
  Estimated: "Estimated: estimated from similar venues, not checked per venue.",
  Skeleton: "Skeleton: most fields are still blank.",
};

export const entryPath = (slug: string) => `${JOURNALS_PATH}${slug}/`;

/** The name without a long parenthetical, for titles. */
function shortName(name: string): string {
  const cut = name.indexOf(" (");
  return name.length > 50 && cut > 0 ? name.slice(0, cut) : name;
}

const fit = (candidates: string[], max: number) => candidates.find((c) => c.length <= max) ?? `${candidates.at(-1)!.slice(0, max - 1)}…`;

export function entryPage(e: ManifestEntry, lastmod: string | null): PageMeta {
  const short = shortName(e.name);
  const isJournal = !e.venue_type || /journal/i.test(e.venue_type);
  const title = fit(
    [
      isJournal ? `${short}: submission facts, APC and reviewer culture` : `${short}: submission facts and reviewer culture`,
      `${short}: submission facts`,
      short,
    ],
    70,
  );
  const topics = isJournal
    ? "scope, peer review, APC, word limits, AI policy and reviewer culture"
    : "scope, review process, format, AI policy and reviewer culture";
  const description = fit(
    [
      `What ${short} expects from submissions: ${topics}. ${TIER_LINE[e.tier]}`,
      `What ${short} expects from submissions. ${TIER_LINE[e.tier]}`,
      `${short} in the Journal Atlas knowledge base. ${TIER_LINE[e.tier]}`,
    ],
    200,
  );
  return {
    id: "journal",
    lang: "en",
    enOnly: true,
    path: entryPath(e.slug),
    title,
    description,
    noindex: !INDEXABLE.has(e.tier),
    sources: [],
    lastmod,
    venue: { name: e.name, venueType: e.venue_type, issn: e.issn },
  };
}

export function indexPage(lastmod: string | null): PageMeta {
  return {
    id: "journals",
    lang: "en",
    enOnly: true,
    path: JOURNALS_PATH,
    title: "All journals and conferences in Journal Atlas",
    description:
      "Every journal and conference in the Journal Atlas knowledge base, by field, with how each entry was written. Each links to a page rendered from the entry's Markdown file.",
    sources: [],
    lastmod,
  };
}

/** GitHub's heading slug, so anchors written for GitHub land on the page too. */
function slugify(text: string): string {
  return text
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s-]/gu, "")
    .replace(/\s/g, "-");
}

const textOf = (children: ReactNode): string =>
  typeof children === "string" || typeof children === "number"
    ? String(children)
    : Array.isArray(children)
      ? children.map(textOf).join("")
      : children && typeof children === "object" && "props" in children
        ? textOf((children as { props: { children?: ReactNode } }).props.children)
        : "";

/** "a/b/../c/./d" -> "a/c/d"; a leading ".." that cannot be resolved is kept. */
function normalize(path: string): string {
  const out: string[] = [];
  for (const part of path.split("/")) {
    if (part === "" || part === ".") continue;
    if (part === ".." && out.length && out[out.length - 1] !== "..") out.pop();
    else out.push(part);
  }
  return out.join("/");
}

/**
 * Where a link written in an entry should go on the site: another entry's
 * page, a file in the repository on GitHub, or (unchanged) an outside URL or
 * an anchor on the same page.
 */
function siteHref(href: string, e: ManifestEntry, slugs: Set<string>): string {
  if (/^[a-z][a-z0-9+.-]*:/i.test(href) || href.startsWith("#")) return href;
  const [target, hash] = href.split("#");
  const resolved = normalize(`${ENTRY_ROOT}/${e.folder}/${decodeURI(target)}`);
  const frag = hash ? `#${hash}` : "";
  if (resolved.startsWith(`${ENTRY_ROOT}/`) && resolved.endsWith(".md")) {
    const slug = resolved.slice(resolved.lastIndexOf("/") + 1, -".md".length);
    if (slugs.has(slug)) return `${entryPath(slug)}${frag}`;
  }
  if (resolved.startsWith("..")) return `${SITE.repoUrl}${frag}`;
  return `${SITE.repoUrl}/blob/main/${encodeURI(resolved)}${frag}`;
}

/** The entry's Markdown as HTML, with heading ids and site links. */
export function entryHtml(e: ManifestEntry, markdown: string, slugs: Set<string>): string {
  const used = new Map<string, number>();
  const id = (children: ReactNode) => {
    const base = slugify(textOf(children)) || "section";
    const n = used.get(base) ?? 0;
    used.set(base, n + 1);
    return n ? `${base}-${n}` : base;
  };
  const heading =
    (Tag: "h1" | "h2" | "h3" | "h4" | "h5" | "h6") =>
    ({ children }: { children?: ReactNode }) => <Tag id={Tag === "h1" ? undefined : id(children)}>{children}</Tag>;
  const components: Components = {
    h1: heading("h1"),
    h2: heading("h2"),
    h3: heading("h3"),
    h4: heading("h4"),
    h5: heading("h5"),
    h6: heading("h6"),
    table: ({ children }) => (
      <div className="table-scroll">
        <table className="plain-table">{children}</table>
      </div>
    ),
    a: ({ href, children }) => {
      const to = href ? siteHref(href, e, slugs) : href;
      return to && /^https?:/.test(to) ? (
        <a href={to} target="_blank" rel="noreferrer">
          {children}
        </a>
      ) : (
        <a href={to}>{children}</a>
      );
    },
    img: ({ alt }) => <>{alt}</>,
  };
  // HTML comments in an entry are notes for maintainers and scripts (schema
  // version, which tool scaffolded it); GitHub hides them, and so does the site.
  const visible = markdown.replace(/<!--[\s\S]*?-->[ \t]*\r?\n?/g, "");
  return renderToStaticMarkup(
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
      {visible}
    </ReactMarkdown>,
  );
}

function Frame({ page, children }: { page: PageMeta; children: ReactNode }) {
  return (
    <LangContext.Provider value="en">
      <Layout page={page}>{children}</Layout>
    </LangContext.Provider>
  );
}

const TOOL_LINK = <a href="/">Have an abstract? See which journals fit it</a>;

/** One entry's page: what it is and where it comes from, then the entry. */
export function renderEntryPage(page: PageMeta, e: ManifestEntry, html: string): string {
  const source = `${SITE.repoUrl}/blob/main/${ENTRY_ROOT}/${e.path}`;
  return renderToString(
    <Frame page={page}>
      <p className="entry-meta">
        <a href={JOURNALS_PATH}>Journal Atlas entry</a> · <a href="/ai/">{TIER_LINE[e.tier]}</a>
        {page.lastmod && <> · File last changed {page.lastmod}</>} ·{" "}
        <a href={source} target="_blank" rel="noreferrer">
          Markdown source
        </a>{" "}
        ·{" "}
        <a href={ISSUES_URL} target="_blank" rel="noreferrer">
          Report a mistake
        </a>
      </p>
      <p className="entry-meta">
        This page describes the venue from public sources. It is not a statement by the venue, and no venue
        endorses this project.
      </p>
      {e.disputes.map((d) => (
        <p className="entry-dispute" key={d}>
          Disputed: {d}
        </p>
      ))}
      <article className="prose entry" dangerouslySetInnerHTML={{ __html: html }} />
      <p className="prose entry-next">
        {TOOL_LINK} · <a href={JOURNALS_PATH}>All journals and conferences</a>
      </p>
    </Frame>,
  );
}

/** Folder names as headings. */
const FIELD_NAMES: Record<string, string> = {
  "ai-society": "AI and society",
  hci: "Human-computer interaction",
  "conferences/hci": "Conferences: human-computer interaction",
  "conferences/ml": "Conferences: machine learning",
  "conferences/nlp": "Conferences: natural language processing",
  "conferences/data-mining": "Conferences: data mining",
};
const fieldName = (folder: string) =>
  FIELD_NAMES[folder] ?? folder.replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase());

export function renderIndexPage(page: PageMeta, entries: ManifestEntry[]): string {
  const folders = [...new Set(entries.map((e) => e.folder))].sort((a, b) =>
    fieldName(a).localeCompare(fieldName(b)),
  );
  return renderToString(
    <Frame page={page}>
      <article className="prose journals-index">
        <h1>All journals and conferences</h1>
        <p className="lede">
          Every entry in the knowledge base, by field. Each page is the entry&apos;s Markdown file, rendered; the
          label says how the entry was written.
        </p>
        <ul>
          <li>{TIER_LINE.Sourced}</li>
          <li>{TIER_LINE["AI-Researched"]}</li>
          <li>
            {TIER_LINE.Estimated} These pages are kept out of search results, as are the few Skeleton entries.
          </li>
        </ul>
        <p>
          How tiers are assigned, and what no entry records yet, is on <a href="/ai/">How it&apos;s made</a>. To
          find venues for a paper, <a href="/">describe it on the home page</a>.
        </p>
        <nav aria-label="Fields">
          <ul className="field-list">
            {folders.map((f) => (
              <li key={f}>
                <a href={`#${slugify(f)}`}>{fieldName(f)}</a>
              </li>
            ))}
          </ul>
        </nav>
        {folders.map((f) => (
          <section key={f} id={slugify(f)}>
            <h2>{fieldName(f)}</h2>
            <ul className="entry-list">
              {entries
                .filter((e) => e.folder === f)
                .sort((a, b) => a.name.localeCompare(b.name))
                .map((e) => (
                  <li key={e.slug}>
                    <a href={entryPath(e.slug)}>{e.name}</a> <span className="entry-tier">{e.tier}</span>
                  </li>
                ))}
            </ul>
          </section>
        ))}
      </article>
    </Frame>,
  );
}
