/**
 * One page per knowledge-base entry, and an index of them, built at build time.
 *
 * Server-only: entry-server.tsx exports these to prerender.js, which reads the
 * entry list from skills/journal-atlas/scripts/site_manifest.py (so the tier,
 * and with it whether a page may be indexed, comes from the same
 * `detect_tier` the scorer and the API use) and the Markdown from disk.
 *
 * Each page exists in English and in Chinese. The Chinese one has the frame, the
 * headings, the field names and a few fixed values in Chinese (one table for all
 * entries, locales/entry.ts); the rest of the entry is the same English text,
 * marked as English. The list is indexed in both languages; the Chinese entry
 * pages are noindex, because a page whose main text is not translated counts
 * as a duplicate of the English one.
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
import { LANGS, LangContext, localePath, type Lang } from "./i18n";
import type { Terms } from "./calls";
import { aiAnswer, CALLS } from "./locales/calls";
import { FACT_LABELS, languageZh, localizeEntry, newReport, valueZh } from "./locales/entry";
import { metricsTable } from "./metricsTable";
import { fieldLabel } from "./locales/home";
import { TIER_NAME, type Tier } from "./locales/tiers";
import { INDEX_SCRIPT, ISSUES_URL, JOURNALS_PATH, SITE, type PageMeta } from "./site";
import { slugify } from "./slug";
import { languageLabel, type LanguageClass } from "./language";

/** One item of site_manifest.py's output. */
export interface ManifestEntry {
  slug: string;
  path: string;
  folder: string;
  name: string;
  tier: Tier;
  disputes: string[];
  venue_type: string | null;
  publisher: string | null;
  issn: string[];
  last_verified: string | null;
  /** Rows that carry a real value (not blank, pending or "Not stated"). */
  fields: number;
  /** The venue's own submission facts, plain text, in display order. */
  facts: { label: string; value: string; links?: { text: string; url: string }[]; more?: boolean }[];
  fee: Terms["fee"];
  /** Whether the venue takes text drafted by AI: the calls page's answer (venue_terms.py). null: no verdict, not a permission. */
  ai_text: Terms["ai_text"];
  ai_notice: Terms["ai_notice"];
  /** The entry's own rating of the AI policy as a whole, 1 to 5. */
  ai_leniency: number | null;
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

type Status = NonNullable<ManifestEntry["publication_status"]>["status"];

const isJournal = (e: ManifestEntry) => !e.venue_type || /journal/i.test(e.venue_type);

/** What each tier means, in the words SEED_DATA_QUALITY.md and the /ai/ page use. */
const TIER_LINE: Record<Lang, Record<Tier, string>> = {
  en: {
    Sourced: "Sourced: every claim cites a source.",
    "AI-Researched": "AI-Researched: researched per venue by AI, with sources and marked blanks.",
    Estimated: "Estimated: estimated from similar venues, not checked per venue.",
    Skeleton: "Skeleton: most fields are still blank.",
  },
  "zh-Hant": {
    Sourced: "附來源（Sourced）：每項主張都引用來源。",
    "AI-Researched": "AI 研究（AI-Researched）：由 AI 逐刊研究，附來源，查不到的標為留白。",
    Estimated: "估計值（Estimated）：依相似的期刊推估，沒有逐刊查證。",
    Skeleton: "骨架（Skeleton）：大部分欄位還是空的。",
  },
};

const STATUS_LABEL: Record<Lang, Record<Status, string>> = {
  en: { ceased: "No longer published", closed: "Not open to submissions", paused: "Paused", dormant: "May be dormant" },
  "zh-Hant": { ceased: "已停刊", closed: "不開放投稿", paused: "暫停收稿", dormant: "可能已停止運作" },
};

const NOT_A_TARGET = ["ceased", "closed"];

export const entryPath = (slug: string, lang: Lang = "en") => localePath(lang, `${JOURNALS_PATH}${slug}/`);
const langPaths = (path: string) => Object.fromEntries(LANGS.map((l) => [l, localePath(l, path)])) as Record<Lang, string>;

/** The name without a long parenthetical, for titles. */
function shortName(name: string): string {
  const cut = name.indexOf(" (");
  return name.length > 50 && cut > 0 ? name.slice(0, cut) : name;
}

const fit = (candidates: string[], max: number) => candidates.find((c) => c.length <= max) ?? `${candidates.at(-1)!.slice(0, max - 1)}…`;

/** The Chinese page's title and description: its own words, so neither repeats the English page's. */
function zhHead(e: ManifestEntry): { title: string; description: string } {
  const short = shortName(e.name);
  const cut = (n: number) => (short.length > n ? `${short.slice(0, n - 1)}…` : short);
  const gone = e.publication_status && NOT_A_TARGET.includes(e.publication_status.status) ? e.publication_status.status : null;
  return {
    title: fit([`${short}：投稿條件、費用與審稿文化`, `${cut(60)}：投稿條件`], 70),
    description: gone
      ? `${cut(60)}：${STATUS_LABEL["zh-Hant"][gone]}。這一頁保留供查閱，內容以英文撰寫。`
      : `${cut(60)} 的同儕審查、篇幅、費用、AI 規定與審稿文化，取自官方頁和公開來源；內容以英文撰寫。`,
  };
}

export function entryPage(e: ManifestEntry, lastmod: string | null, lang: Lang = "en"): PageMeta {
  const shared = {
    id: "journal" as const,
    lang,
    langPaths: langPaths(`${JOURNALS_PATH}${e.slug}/`),
    path: entryPath(e.slug, lang),
    sources: [],
    lastmod,
    venue: { name: e.name, venueType: e.venue_type, issn: e.issn },
  };
  if (lang === "zh-Hant") return { ...shared, ...zhHead(e), noindex: true };
  const short = shortName(e.name);
  const journal = isJournal(e);
  const title = fit(
    [
      journal ? `${short}: submission facts, APC and reviewer culture` : `${short}: submission facts and reviewer culture`,
      `${short}: submission facts`,
      short,
    ],
    70,
  );
  // The description is this venue's own facts, so no two pages share one.
  // A long fact is cut where a sentence or clause ends; where none ends early
  // enough, at a word, and then "…" says so. Brackets are left out.
  const clause = (v: string) => {
    const text = v.replace(/^…\s*|\s*…$/g, "").replace(/ \([^()]*(?:\([^()]*\)[^()]*)*\)/g, "").replace(/ \([^)]*$/, "");
    const end = text.length <= 80 ? text.length : text.slice(20, 100).search(/ — |; |\. /) + 20;
    let kept = end >= 20 || end === text.length ? text.slice(0, end) : `${text.slice(0, 80).replace(/[\s,:]+\S*$/, "")}…`;
    // A quotation that would be left open is left out from its first mark.
    if ((kept.match(/"/g) ?? []).length % 2) kept = `${kept.slice(0, kept.lastIndexOf('"')).replace(/[\s,:]+$/, "")}…`;
    return kept.replace(/[.;,:]$/, "");
  };
  const factLine = (n: number) =>
    e.facts
      .slice(0, n)
      .map((f) => f.label === "AI policy" && (e.ai_text || e.ai_notice) ? aiVerdict(e, "en") : `${f.label}: ${clause(f.value)}`)
      .join(". ")
      .replace(/…\. /g, "… ");
  const generic = `What ${short} expects from submissions, from its own pages and public sources. ${TIER_LINE.en[e.tier]}`;
  // What a reader needs first about a venue nobody can submit to is that.
  const gone = e.publication_status && NOT_A_TARGET.includes(e.publication_status.status) ? e.publication_status : null;
  const goneLine = gone && `${short}: ${STATUS_LABEL.en[gone.status].toLowerCase()}.`;
  const facts = gone
    ? fit([`${goneLine} ${clause(gone.note ?? "")}.`.replace(/…\.$/, "…"), `${goneLine} This page is kept for reference.`], 200)
    : e.facts.length
    ? fit([3, 2, 1].map((n) => `${short}. ${factLine(n)}.`.replace(/…\.$/, "…")).concat(generic), 200)
    : generic;
  // A one-fact line can be short; the tier line makes it a useful snippet.
  const description = facts.length >= 60 ? facts : fit([`${facts} ${TIER_LINE.en[e.tier]}`, generic], 200);
  return { ...shared, title, description, noindex: !e.indexable, noindexOther: true };
}

const INDEX_HEAD: Record<Lang, { title: string; description: string }> = {
  en: {
    title: "All journals and conferences in Journal Atlas",
    description:
      "Every journal and conference in the Journal Atlas knowledge base, by field, with how each entry was written. Each links to a page rendered from the entry's Markdown file.",
  },
  "zh-Hant": {
    title: "所有期刊與研討會｜Journal Atlas",
    description: "依領域列出 Journal Atlas 收錄的所有期刊與研討會，標明條目怎麼寫成、收哪些語言、是否停刊。可依名稱、類型和投稿語言篩選。",
  },
};

export function indexPage(lastmod: string | null, lang: Lang = "en"): PageMeta {
  return { id: "journals", lang, langPaths: langPaths(JOURNALS_PATH), path: localePath(lang, JOURNALS_PATH), ...INDEX_HEAD[lang], sources: [], lastmod };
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
function siteHref(href: string, e: ManifestEntry, slugs: Set<string>, lang: Lang): string {
  if (/^[a-z][a-z0-9+.-]*:/i.test(href) || href.startsWith("#")) return href;
  const [target, hash] = href.split("#");
  const resolved = normalize(`${ENTRY_ROOT}/${e.folder}/${decodeURI(target)}`);
  const frag = hash ? `#${hash}` : "";
  if (resolved.startsWith(`${ENTRY_ROOT}/`) && resolved.endsWith(".md")) {
    const slug = resolved.slice(resolved.lastIndexOf("/") + 1, -".md".length);
    if (slugs.has(slug)) return `${entryPath(slug, lang)}${frag}`;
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

/** What the Chinese pages could and could not name in Chinese, over all entries; prerender.js prints it. */
export const zhReport = newReport();

/** The entry's Markdown as HTML, with heading ids and site links. */
export function entryHtml(e: ManifestEntry, markdown: string, slugs: Set<string>, lang: Lang = "en"): string {
  const used = new Map<string, number>();
  const id = (children: ReactNode) => {
    const base = slugify(textOf(children)) || "section";
    const n = used.get(base) ?? 0;
    used.set(base, n + 1);
    return n ? `${base}-${n}` : base;
  };
  const heading =
    (Tag: "h1" | "h2" | "h3" | "h4" | "h5" | "h6") =>
    ({ children, lang: own, "data-en": en }: { children?: ReactNode; lang?: string; "data-en"?: string }) => (
      <Tag id={Tag === "h1" ? undefined : id(en ?? children)} lang={own}>
        {children}
      </Tag>
    );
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
      const to = href ? siteHref(href, e, slugs, lang) : href;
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
    <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[metricsTable(lang), ...(lang === "en" ? [] : [localizeEntry(zhReport)])]} components={components}>
      {lang === "en" ? visible : visible.replaceAll("中科院分区", "中科院分區")}
    </ReactMarkdown>,
  );
}

function Frame({ page, children }: { page: PageMeta; children: ReactNode }) {
  return (
    <LangContext.Provider value={page.lang}>
      <Layout page={page}>{children}</Layout>
    </LangContext.Provider>
  );
}

const NOTES = {
  en: {
    cost: "Cost to authors",
    toolLink: "Have an abstract? See which journals fit it",
    kept: " This page is kept for reference; Journal Atlas does not recommend the venue.",
    source: (i: number, label: string) => `Source ${i} for ${label}`,
    more: " Shortened; the full value is below.",
    noFacts: "No submission facts are filled in for this venue yet; the entry below shows what is.",
    leniency: (n: number) =>
      `The entry also rates this AI policy ${n} of 5 for leniency. That number is about AI use as a whole, such as ideas and language editing; it does not mean that drafted text is accepted.`,
    disputed: "Disputed: ",
    changed: (day: string) => ` File last changed ${day}.`,
    file: "Source file on GitHub",
    suggest: "Suggest a change",
    report: "Report a mistake",
    about: "About this entry",
    aboutNote:
      "This page describes the venue from public sources. It is not a statement by the venue, and no venue endorses this project.",
    all: "All journals and conferences",
  },
  "zh-Hant": {
    cost: "作者要付的費用",
    toolLink: "手上有摘要？看看哪些期刊適合",
    kept: " 這一頁保留供查閱；Journal Atlas 不推薦投稿。",
    source: (i: number, label: string) => `${label}的來源 ${i}`,
    more: "（已截短，完整內容在下方）",
    noFacts: "這個條目還沒有填入投稿條件；下方是目前有的內容。",
    leniency: (n: number) => `條目另外把這份 AI 規定的寬鬆程度評為 ${n}（滿分 5）。那個數字看的是整體的 AI 使用，例如發想和潤飾文字，不代表可以用 AI 起草。`,
    disputed: "有爭議：",
    changed: (day: string) => `檔案最後修改於 ${day}。`,
    file: "GitHub 上的原始檔",
    suggest: "建議修改",
    report: "回報錯誤",
    about: "關於這個條目",
    aboutNote: "這一頁依公開來源描述該刊或該會議，不是對方的聲明，也沒有任何期刊或會議為本專案背書。",
    all: "所有期刊與研討會",
  },
} satisfies Record<Lang, unknown>;

/** One of the facts at the top, for the page's language: a fixed value or a list of languages is named in it, anything else stays as written. */
function factValue(f: ManifestEntry["facts"][number], lang: Lang): { text: string; own: boolean } {
  if (lang === "en") return { text: f.value, own: true };
  if (f.label === "Submission languages") return { text: f.value.split(", ").map(languageZh).join("、"), own: true };
  const reports = f.label === "First-hand reports" && f.value.match(/^(\d+) in this entry$/);
  if (reports) return { text: `這個條目有 ${reports[1]} 則`, own: true };
  const zh = valueZh(f.value);
  return zh ? { text: zh, own: true } : { text: f.value, own: false };
}

/** The conclusion above the entry's own words on AI, worded as on the calls page. */
const aiVerdict = (e: ManifestEntry, lang: Lang) => {
  const t = CALLS[lang];
  const answer = aiAnswer(t, e);
  return e.ai_notice ? answer[0].toUpperCase() + answer.slice(1) : `${t.aiDraft}${lang === "en" ? " " : ""}${answer}`;
};

/** `lang="en"` for the English text on a page in another language. */
const english = (lang: Lang) => (lang === "en" ? undefined : "en");

/**
 * One entry's page: the venue's name and its own facts first, then where the
 * entry comes from, then the venue's editorial board if one has been read
 * (`board`, from boards.tsx), then the entry, then the entry's provenance note.
 */
export function renderEntryPage(page: PageMeta, e: ManifestEntry, html: string, aboutHtml: string, board: ReactNode = null): string {
  const source = `${SITE.repoUrl}/blob/main/${ENTRY_ROOT}/${e.path}`;
  const { lang } = page;
  const t = NOTES[lang];
  const en = english(lang);
  const stop = lang === "en" ? "." : "。";
  return renderToString(
    <Frame page={page}>
      <div className="prose entry-head">
        {lang === "zh-Hant" && (
          <p className="in-english">
            內容以英文撰寫，這裡只翻譯標題和欄位名稱。
            <a href={entryPath(e.slug)} hrefLang="en">
              看英文版
            </a>
          </p>
        )}
        <h1 lang={en}>{e.name}</h1>
        {e.publication_status && (
          <p className="entry-status">
            <strong>
              {STATUS_LABEL[lang][e.publication_status.status]}
              {stop}
            </strong>{" "}
            <span lang={en}>{e.publication_status.note}</span>
            {NOT_A_TARGET.includes(e.publication_status.status) && t.kept}
          </p>
        )}
        {e.facts.length > 0 || e.ai_notice ? (
          <dl className="entry-facts entry-source-text">
            {isJournal(e) && !(e.publication_status && NOT_A_TARGET.includes(e.publication_status.status)) && (
              <div>
                <dt>{t.cost}</dt>
                <dd>
                  <strong className="fact-verdict">{CALLS[lang].feeVerdict(e.fee)}</strong>
                  {CALLS[lang].feeDetail(e.fee)}
                </dd>
              </div>
            )}
            {e.ai_notice && !e.facts.some((f) => f.label === "AI policy") && (
              <div>
                <dt>{lang === "en" ? "AI policy" : FACT_LABELS["AI policy"]}</dt>
                <dd>
                  <strong className="fact-verdict">{aiVerdict(e, lang)}</strong>
                </dd>
              </div>
            )}
            {e.facts.map((f) => {
              const label = lang === "en" ? f.label : (FACT_LABELS[f.label] ?? f.label);
              const value = factValue(f, lang);
              return (
                <div key={f.label}>
                  <dt>{label}</dt>
                  <dd>
                    {f.label === "AI policy" && <strong className="fact-verdict">{aiVerdict(e, lang)}</strong>}
                    {value.own ? value.text : <span lang="en">{value.text}</span>}
                    {!!f.links?.length && (
                      <span className="fact-sources">
                        {" "}
                        {f.links.slice(0, 3).map((l, i) => (
                          <a key={l.url} href={l.url} target="_blank" rel="noreferrer" aria-label={t.source(i + 1, label)}>
                            [{i + 1}]
                          </a>
                        ))}
                      </span>
                    )}
                    {f.more && <span className="entry-tier">{t.more}</span>}
                    {f.label === "AI policy" && e.ai_text === "banned" && (e.ai_leniency ?? 0) >= 3 && (
                      <span className="entry-tier"> {t.leniency(e.ai_leniency!)}</span>
                    )}
                  </dd>
                </div>
              );
            })}
          </dl>
        ) : (
          <p>{t.noFacts}</p>
        )}
        {e.disputes.map((d) => (
          <p className="entry-dispute" key={d}>
            {t.disputed}
            <span lang={en}>{d}</span>
          </p>
        ))}
        <p className="entry-meta">
          <a href={localePath(lang, "/ai/")}>{TIER_LINE[lang][e.tier]}</a>
          {page.lastmod && t.changed(page.lastmod)}{" "}
          <a href={source} target="_blank" rel="noreferrer">
            {t.file}
          </a>{" "}
          · <a href={`${localePath(lang, "/contribute/")}?venue=${encodeURIComponent(e.slug)}`}>{t.suggest}</a>{" "}
          ·{" "}
          <a href={ISSUES_URL} target="_blank" rel="noreferrer">
            {t.report}
          </a>
        </p>
      </div>
      {/* The venue's editorial board, where one has been read (boards.tsx). */}
      {board}
      <article className="prose entry entry-source-text" lang={en} dangerouslySetInnerHTML={{ __html: html }} />
      <section className="prose entry-about" aria-labelledby="about-this-entry">
        <h2 id="about-this-entry">{t.about}</h2>
        <div className="entry-source-text" lang={en} dangerouslySetInnerHTML={{ __html: aboutHtml }} />
        <p className="entry-meta">{t.aboutNote}</p>
      </section>
      <p className="prose entry-next">
        <a href={localePath(lang, "/")}>{t.toolLink}</a> · <a href={localePath(lang, JOURNALS_PATH)}>{t.all}</a>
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
const fieldName = (folder: string, lang: Lang): string =>
  lang !== "en" ? fieldLabel(lang, { field: folder, label: fieldName(folder, "en") }) : FIELD_NAMES[folder] ?? folder.replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase());

const INDEX_WORDS: Record<
  Lang,
  {
    h1: string;
    lede: string;
    find: string;
    entry: string;
    any: string;
    type: string;
    journals: string;
    conferences: string;
    manuscripts: string;
    anyLanguage: string;
    noindex: string;
    language: string;
    how: ReactNode;
    fields: string;
  }
> = {
  en: {
    h1: "All journals and conferences",
    lede: "Every entry in the knowledge base, by field. Each page is the entry's Markdown file, rendered; the label says how the entry was written.",
    find: "Find a venue by name, abbreviation or publisher",
    entry: "Entry",
    any: "any",
    type: "Type",
    journals: "journals",
    conferences: "conferences",
    manuscripts: "Manuscripts in",
    anyLanguage: "any language",
    noindex:
      "Search engines are asked not to index the pages of Skeleton entries, or of entries that have only a few fields filled in so far. Those pages are still here and still linked.",
    language:
      "A language note means that the venue takes manuscripts in other languages than English. No note means English only, or not checked yet; the entry says which.",
    how: (
      <>
        How tiers are assigned, and what no entry records yet, is on <a href="/ai/">How it&apos;s made</a>. To find
        venues for a paper, <a href="/">describe it on the home page</a>.
      </>
    ),
    fields: "Fields",
  },
  "zh-Hant": {
    h1: "所有期刊與研討會",
    lede: "知識庫的所有條目，依領域排列。每個條目一頁，標籤說明條目是怎麼寫成的。條目內容以英文撰寫，標題和欄位名稱有中文。",
    find: "用名稱、縮寫或出版社找期刊或研討會",
    entry: "條目",
    any: "不限",
    type: "類型",
    journals: "期刊",
    conferences: "研討會",
    manuscripts: "投稿語言",
    anyLanguage: "不限",
    noindex: "條目頁的中文版，以及內容還很少的條目，都設定為不讓搜尋引擎收錄；頁面仍然在這裡，連結也都有效。",
    language: "有語言標註，代表收英文以外的稿件。沒有標註，代表只收英文稿，或還沒查證；條目裡會寫明是哪一種。",
    how: (
      <>
        分層怎麼決定、還有哪些事沒有任何條目記錄，見<a href="/zh-hant/ai/">如何製作</a>。想替論文找投稿的地方，請
        <a href="/zh-hant/">到首頁描述你的論文</a>。
      </>
    ),
    fields: "領域",
  },
};

export function renderIndexPage(page: PageMeta, entries: ManifestEntry[]): string {
  const { lang } = page;
  const t = INDEX_WORDS[lang];
  const tier = TIER_NAME[lang];
  const listed = (languages: string[] | null) => (lang === "en" ? languages?.join(", ") : languages?.map(languageZh).join("、"));
  // The same order in both languages.
  const folders = [...new Set(entries.map((e) => e.folder))].sort((a, b) =>
    fieldName(a, "en").localeCompare(fieldName(b, "en")),
  );
  return renderToString(
    <Frame page={page}>
      <article className="prose journals-index">
        <h1>{t.h1}</h1>
        <p className="lede">{t.lede}</p>
        {/* Filled and shown by public/journals-filter.js; without it the page is the plain list. */}
        <form className="index-filter" id="index-filter" role="search" hidden>
          <label htmlFor="index-q">{t.find}</label>
          <input id="index-q" type="search" autoComplete="off" spellCheck={false} />
          <div className="index-filter-row">
            <label>
              {t.entry}{" "}
              <select id="index-tier">
                <option value="">{t.any}</option>
                <option value="Sourced">{tier.Sourced}</option>
                <option value="AI-Researched">{tier["AI-Researched"]}</option>
              </select>
            </label>
            <label>
              {t.type}{" "}
              <select id="index-type">
                <option value="">{t.any}</option>
                <option value="j">{t.journals}</option>
                <option value="c">{t.conferences}</option>
              </select>
            </label>
            <label>
              {t.manuscripts}{" "}
              <select id="index-lang">
                <option value="">{t.anyLanguage}</option>
                {[...new Set(entries.flatMap((e) => (e.submission_languages ?? []).map((l) => l.replace(/ \(.*/, ""))))]
                  .sort()
                  .map((l) => (
                    <option key={l} value={l}>
                      {lang === "en" ? l : languageZh(l)}
                    </option>
                  ))}
              </select>
            </label>
          </div>
          <p id="index-count" role="status" />
        </form>
        <MissingLine what="venue" />
        <ul>
          <li>{TIER_LINE[lang].Sourced}</li>
          <li>{TIER_LINE[lang]["AI-Researched"]}</li>
          {entries.some((e) => e.tier === "Estimated") && <li>{TIER_LINE[lang].Estimated}</li>}
          <li>{TIER_LINE[lang].Skeleton}</li>
        </ul>
        <p>{t.noindex}</p>
        <p>{t.language}</p>
        <p>{t.how}</p>
        <nav aria-label={t.fields}>
          <ul className="field-list">
            {folders.map((f) => (
              <li key={f}>
                <a href={`#${slugify(f)}`}>{fieldName(f, lang)}</a>
              </li>
            ))}
          </ul>
        </nav>
        {folders.map((f) => (
          <section key={f} id={slugify(f)}>
            <h2>{fieldName(f, lang)}</h2>
            <ul className="entry-list">
              {entries
                .filter((e) => e.folder === f)
                .sort((a, b) => a.name.localeCompare(b.name))
                .map((e) => {
                  const language = languageLabel(e.language_class, lang);
                  return (
                    <li
                      key={e.slug}
                      data-t={e.tier}
                      data-k={[e.abbreviation, e.publisher?.replace(/\s*\(?\[.*/, "")].filter(Boolean).join(" ") || undefined}
                      data-c={f.startsWith("conferences/") ? "" : undefined}
                      data-l={e.submission_languages?.join(", ")}
                    >
                      <a href={entryPath(e.slug, lang)}>{e.name}</a>{" "}
                      {e.abbreviation && !e.name.includes(e.abbreviation) && <span className="entry-tier">{e.abbreviation} · </span>}
                      <span className="entry-tier">{tier[e.tier]}</span>
                      {e.publication_status && (
                        <>
                          {" "}
                          <span className="entry-tier entry-language">
                            <strong>{STATUS_LABEL[lang][e.publication_status.status]}</strong>
                          </span>
                        </>
                      )}
                      {language && (
                        <>
                          {" "}
                          <span className="entry-tier entry-language">
                            {lang === "en" ? `${language} (${listed(e.submission_languages)})` : `${language}（${listed(e.submission_languages)}）`}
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

/** The one script of the two list pages, under a name that changes with its content. */
export { INDEX_SCRIPT };
