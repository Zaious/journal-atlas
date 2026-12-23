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
 * A page opens with the venue's own facts (peer review, word limit, APC,
 * review times, AI policy, first-hand reports), taken from the entry by
 * site_manifest.py; then where the entry comes from; then the entry. What the
 * page adds beyond the entry is limited to that: how the entry was written
 * (its tier), when its file last changed, and where to read the source or
 * report a mistake.
 *
 * Whether search engines may index a page is site_manifest.py's `indexable`:
 * only Sourced and AI-Researched entries, and of those only the ones with
 * enough filled fields and key facts. The rest are noindex and stay out of the
 * sitemap: estimated from similar venues, or mostly blank, the thin pages the
 * site spec (M2) and Google's scaled-content policy are about.
 */
import type { ReactNode } from "react";
import { renderToStaticMarkup, renderToString } from "react-dom/server";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { Layout } from "./components/Layout";
import { MissingLine } from "./components/MissingLine";
import { LangContext } from "./i18n";
import { ISSUES_URL, JOURNALS_PATH, SITE, type PageMeta } from "./site";
import { slugify } from "./slug";
import { languageLabel, type LanguageClass } from "./language";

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
  /** Rows that carry a real value (not blank, pending or "Not stated"). */
  fields: number;
  /** The venue's own submission facts, plain text, in display order. */
  facts: { label: string; value: string; links?: { text: string; url: string }[]; more?: boolean }[];
  abbreviation: string | null;
  /** From the entry's Publication status banner (fit_score.publication_status). */
  publication_status: { status: "ceased" | "closed" | "paused" | "dormant"; note: string | null } | null;
  /** Derived from submission_languages by fit_score.language_class. */
  language_class: LanguageClass;
  submission_languages: string[] | null;
  /** Whether search engines may index the page. */
  indexable: boolean;
}

const ENTRY_ROOT = "skills/journal-atlas/references/journals";

/** What each tier means, in the words SEED_DATA_QUALITY.md and the /ai/ page use. */
const TIER_LINE: Record<ManifestEntry["tier"], string> = {
  Sourced: "Sourced: every claim cites a source.",
  "AI-Researched": "AI-Researched: researched per venue by AI, with sources and marked blanks.",
  Estimated: "Estimated: estimated from similar venues, not checked per venue.",
  Skeleton: "Skeleton: most fields are still blank.",
};

const STATUS_LABEL = { ceased: "No longer published", closed: "Not open to submissions", paused: "Paused", dormant: "May be dormant" } as const;

const NOT_A_TARGET = ["ceased", "closed"];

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
  // The description is this venue's own facts, so no two pages share one.
  // A long fact is cut at its first clause boundary, so the snippet ends on a
  // whole phrase rather than mid-word.
  const clause = (v: string) => {
    if (v.length <= 80) return v.replace(/…$/, "").replace(/[.;,:]$/, "");
    const cut = v.slice(20).search(/ — |; |: | \(|\. /);
    return cut >= 0 ? v.slice(0, cut + 20).replace(/[.;,:]$/, "") : v.slice(0, 80).replace(/\s+\S*$/, "");
  };
  const factLine = (n: number) =>
    e.facts
      .slice(0, n)
      .map((f) => `${f.label}: ${clause(f.value)}`)
      .join(". ");
  const generic = `What ${short} expects from submissions, from its own pages and public sources. ${TIER_LINE[e.tier]}`;
  // What a reader needs first about a venue nobody can submit to is that.
  const gone = e.publication_status && NOT_A_TARGET.includes(e.publication_status.status) ? e.publication_status : null;
  const goneLine = gone && `${short}: ${STATUS_LABEL[gone.status].toLowerCase()}.`;
  const facts = gone
    ? fit([`${goneLine} ${clause(gone.note ?? "")}.`, `${goneLine} This page is kept for reference.`], 200)
    : e.facts.length
    ? fit([`${short}. ${factLine(3)}.`, `${short}. ${factLine(2)}.`, `${short}. ${factLine(1)}.`, generic], 200)
    : generic;
  // A one-fact line can be short; the tier line makes it a useful snippet.
  const description = facts.length >= 60 ? facts : fit([`${facts} ${TIER_LINE[e.tier]}`, generic], 200);
  return {
    id: "journal",
    lang: "en",
    enOnly: true,
    path: entryPath(e.slug),
    title,
    description,
    noindex: !e.indexable,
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

/**
 * The entry without its H1 and the blockquote under it (last verified,
 * maintainer, evidence basis): the page renders its own heading and facts
 * first, and that blockquote at the end, under "About this entry".
 */
export function splitEntry(markdown: string): { body: string; about: string } {
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  const h1 = lines.findIndex((l) => l.startsWith("# "));
  if (h1 < 0) return { body: markdown, about: "" };
  let i = h1 + 1;
  while (i < lines.length && lines[i].trim() === "") i++;
  const start = i;
  while (i < lines.length && (lines[i].startsWith(">") || (lines[i].trim() === "" && lines[i + 1]?.startsWith(">")))) i++;
  const about = lines.slice(start, i).join("\n");
  return { body: [...lines.slice(0, h1), ...lines.slice(i)].join("\n"), about };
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
  // "> [!NOTE]" is GitHub's marker for a call-out; the block keeps its bold
  // first words, so the marker itself is dropped.
  const visible = markdown
    .replace(/<!--[\s\S]*?-->[ \t]*\r?\n?/g, "")
    .replace(/^(\s*>\s*)\[!(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*\r?\n(?:\s*>[ \t]*\r?\n)?/gm, "");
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

/** These pages exist in English only, and the Chinese pages link here: say so, with the way back. */
const IN_ENGLISH = (
  <p className="in-english">
    <span lang="zh-Hant">
      條目以英文撰寫。
      <a href="/zh-hant/" hrefLang="zh-Hant">
        回到中文站
      </a>
    </span>{" "}
    · Entries are in English.
  </p>
);

const TOOL_LINK = <a href="/">Have an abstract? See which journals fit it</a>;

/**
 * One entry's page: the venue's name and its own facts first, then where the
 * entry comes from, then the venue's editorial board if one has been read
 * (`board`, from boards.tsx), then the entry, then the entry's provenance note.
 */
export function renderEntryPage(page: PageMeta, e: ManifestEntry, html: string, aboutHtml: string, board: ReactNode = null): string {
  const source = `${SITE.repoUrl}/blob/main/${ENTRY_ROOT}/${e.path}`;
  return renderToString(
    <Frame page={page}>
      <div className="prose entry-head">
        {IN_ENGLISH}
        <h1>{e.name}</h1>
        {e.publication_status && (
          <p className="entry-status">
            <strong>{STATUS_LABEL[e.publication_status.status]}.</strong> {e.publication_status.note}
            {NOT_A_TARGET.includes(e.publication_status.status) && " This page is kept for reference; Journal Atlas does not recommend the venue."}
          </p>
        )}
        {e.facts.length > 0 ? (
          <dl className="entry-facts entry-source-text">
            {e.facts.map((f) => (
              <div key={f.label}>
                <dt>{f.label}</dt>
                <dd>
                  {f.value}
                  {!!f.links?.length && (
                    <span className="fact-sources">
                      {" "}
                      {f.links.slice(0, 3).map((l, i) => (
                        <a key={l.url} href={l.url} target="_blank" rel="noreferrer" aria-label={`Source ${i + 1} for ${f.label}`}>
                          [{i + 1}]
                        </a>
                      ))}
                    </span>
                  )}
                  {f.more && <span className="entry-tier"> Shortened; the full value is below.</span>}
                </dd>
              </div>
            ))}
          </dl>
        ) : (
          <p>No submission facts are filled in for this venue yet; the entry below shows what is.</p>
        )}
        {e.disputes.map((d) => (
          <p className="entry-dispute" key={d}>
            Disputed: {d}
          </p>
        ))}
        <p className="entry-meta">
          <a href="/ai/">{TIER_LINE[e.tier]}</a>
          {page.lastmod && <> File last changed {page.lastmod}.</>}{" "}
          <a href={source} target="_blank" rel="noreferrer">
            Source file on GitHub
          </a>{" "}
          · <a href={`/contribute/?venue=${encodeURIComponent(e.slug)}`}>Suggest a change</a>{" "}
          ·{" "}
          <a href={ISSUES_URL} target="_blank" rel="noreferrer">
            Report a mistake
          </a>
        </p>
      </div>
      {/* The venue's editorial board, where one has been read (boards.tsx). */}
      {board}
      <article className="prose entry entry-source-text" dangerouslySetInnerHTML={{ __html: html }} />
      <section className="prose entry-about" aria-labelledby="about-this-entry">
        <h2 id="about-this-entry">About this entry</h2>
        <div className="entry-source-text" dangerouslySetInnerHTML={{ __html: aboutHtml }} />
        <p className="entry-meta">
          This page describes the venue from public sources. It is not a statement by the venue, and no venue
          endorses this project.
        </p>
      </section>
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
        {IN_ENGLISH}
        <h1>All journals and conferences</h1>
        <p className="lede">
          Every entry in the knowledge base, by field. Each page is the entry&apos;s Markdown file, rendered; the
          label says how the entry was written.
        </p>
        {/* Filled and shown by /journals-filter.js; without it the page is the plain list. */}
        <form className="index-filter" id="index-filter" role="search" hidden>
          <label htmlFor="index-q">Find a venue by name, abbreviation or publisher</label>
          <input id="index-q" type="search" autoComplete="off" spellCheck={false} />
          <div className="index-filter-row">
            <label>
              Entry{" "}
              <select id="index-tier">
                <option value="">any</option>
                <option>Sourced</option>
                <option>AI-Researched</option>
              </select>
            </label>
            <label>
              Type{" "}
              <select id="index-type">
                <option value="">any</option>
                <option value="j">journals</option>
                <option value="c">conferences</option>
              </select>
            </label>
            <label>
              Manuscripts in{" "}
              <select id="index-lang">
                <option value="">any language</option>
                {[...new Set(entries.flatMap((e) => (e.submission_languages ?? []).map((l) => l.replace(/ \(.*/, ""))))]
                  .sort()
                  .map((l) => (
                    <option key={l}>{l}</option>
                  ))}
              </select>
            </label>
          </div>
          <p id="index-count" role="status" />
        </form>
        <MissingLine what="venue" />
        <ul>
          <li>{TIER_LINE.Sourced}</li>
          <li>{TIER_LINE["AI-Researched"]}</li>
          {entries.some((e) => e.tier === "Estimated") && <li>{TIER_LINE.Estimated}</li>}
          <li>{TIER_LINE.Skeleton}</li>
        </ul>
        <p>
          Search engines are asked not to index the pages of Skeleton entries, or of entries that have only a few
          fields filled in so far. Those pages are still here and still linked.
        </p>
        <p>
          A language note means that the venue takes manuscripts in other languages than English. No note means
          English only, or not checked yet; the entry says which.
        </p>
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
                .map((e) => {
                  const language = languageLabel(e.language_class, "en");
                  return (
                    <li
                      key={e.slug}
                      data-k={[e.abbreviation, e.publisher?.replace(/\s*\(?\[.*/, "")].filter(Boolean).join(" ") || undefined}
                      data-c={f.startsWith("conferences/") ? "" : undefined}
                      data-l={e.submission_languages?.join(", ")}
                    >
                      <a href={entryPath(e.slug)}>{e.name}</a>{" "}
                      {e.abbreviation && !e.name.includes(e.abbreviation) && <span className="entry-tier">{e.abbreviation} · </span>}
                      <span className="entry-tier">{e.tier}</span>
                      {e.publication_status && (
                        <>
                          {" "}
                          <span className="entry-tier entry-language">
                            <strong>{STATUS_LABEL[e.publication_status.status]}</strong>
                          </span>
                        </>
                      )}
                      {language && (
                        <>
                          {" "}
                          <span className="entry-tier entry-language">
                            {language} ({e.submission_languages?.join(", ")})
                          </span>
                        </>
                      )}
                    </li>
                  );
                })}
            </ul>
          </section>
        ))}
      </article>
    </Frame>,
  );
}
