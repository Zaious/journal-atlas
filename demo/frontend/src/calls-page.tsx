/**
 * The list of open calls for papers (/calls/, both languages), from
 * data/calls-for-papers/. Server-only, like boards.tsx: prerender.js writes the
 * page, and public/calls.js filters the list it already holds.
 */
import type { ReactNode } from "react";
import { renderToString } from "react-dom/server";
import { siteName, spread, type CallKind, type CallsData, type EntryCall, type SourceInfo } from "./calls";
import { CallItem, EntryCallItem } from "./components/CallItem";
import { Layout } from "./components/Layout";
import { LangContext, localePath, type Lang } from "./i18n";
import { CALLS } from "./locales/calls";
import { callFieldLabel } from "./locales/home";
import { CALLS_TEXT } from "./locales/meta";
import { CALLS_PATH, SITE, type PageMeta } from "./site";

const DATA_README = `${SITE.repoUrl}/blob/main/data/calls-for-papers/README.md`;

interface Words {
  h1: string;
  lede: string;
  /** `first`, `last`: the oldest and the newest day a page was read. */
  counts: (issues: number, others: number, first: string, last: string) => string;
  sentence: (lang: Lang) => ReactNode;
  filter: string;
  words: string;
  kind: string;
  due: string;
  anyTime: string;
  field: string;
  publisher: string;
  noFee: string;
  noBan: string;
  all: string;
  count: string;
  none: string;
  howHead: string;
  shown: ReactNode;
  noVerdict: string;
  sourcesHead: string;
  sourceRead: (day: string) => string;
  licence: ReactNode;
}

const readme = (label: string) => (
  <a href={DATA_README} target="_blank" rel="noreferrer">
    {label}
  </a>
);

const WORDS: Record<Lang, Words> = {
  en: {
    h1: "Open calls for papers",
    lede: "Special issues of journals that are still open, read on the journals' own pages. See before you submit: whether you pay, how long it may be, and whether AI may write it.",
    counts: (issues, others, first, last) =>
      `${issues} special issues, read ${first === last ? `on ${last}` : `between ${first} and ${last}`}. Below them, ${others} conferences and calls from listing sites.`,
    sentence: (lang) => (
      <>
        Would you rather say it in a sentence? Choose &quot;I want open calls&quot; on the{" "}
        <a href={localePath(lang, "/")}>home page</a>.
      </>
    ),
    filter: "Filter the calls",
    words: "Words in the title, journal, host or place",
    kind: "Kind",
    due: "Deadline",
    anyTime: "Any time",
    field: "Field",
    publisher: "Publisher",
    noFee: "Free to publish",
    noBan: "Leave out journals that ban AI-drafted text",
    all: "All",
    count: "{n} of {all} open calls",
    none: "No open call here fits that.",
    howHead: "What is listed, and what is not",
    shown: (
      <>
        The special issues and conference deadlines were read on the venues&apos; own pages. &quot;Free to publish&quot;
        keeps journals whose entry shows a way to publish without a fee and no charge to submit; a charge that the entry
        does not mention cannot be known here. A call from a listing site is shown only when its journal or its host could be found outside
        that listing, and it says what was found. {readme("How that is checked")}.
      </>
    ),
    noVerdict: "Being listed is not a recommendation, and it says nothing about the quality of a journal or an event.",
    sourcesHead: "Where the calls come from",
    sourceRead: (day) => `read ${day}`,
    licence: <>The list is an adaptation of these sites&apos; listings, in our own format, under CC BY-SA 4.0. Every call links the page it was read on.</>,
  },
  "zh-Hant": {
    h1: "未截止的徵稿",
    lede: "還沒截止的期刊特刊，從期刊官方頁讀來。投之前先看：收不收費、字數上限、能不能用 AI 寫。",
    counts: (issues, others, first, last) =>
      `特刊 ${issues} 筆，${first === last ? `${last} 讀取` : `讀取日從 ${first} 到 ${last}`}。下面另有研討會和彙整站的徵稿 ${others} 筆。`,
    sentence: (lang) => (
      <>
        想直接用一句話找？到<a href={localePath(lang, "/")}>首頁</a>選「我想找徵稿」。
      </>
    ),
    filter: "篩選徵稿",
    words: "標題、期刊、主辦單位或地點裡的字（多為英文）",
    kind: "類型",
    due: "截止日",
    anyTime: "不限",
    field: "領域",
    publisher: "出版社",
    noFee: "不用付費",
    noBan: "排除禁止 AI 起草的",
    all: "全部",
    count: "未截止的徵稿共 {all} 筆，符合條件的有 {n} 筆",
    none: "這裡沒有符合條件的徵稿。",
    howHead: "哪些列出來，哪些沒有",
    shown: (
      <>
        特刊和研討會截止日是從官方頁讀來的。「不用付費」列出的，是條目查得到免費刊登方式、也沒有查到投稿費的期刊；條目沒寫到的費用，這裡無從得知。彙整站的徵稿，只列期刊或主辦單位能在該站以外查到的，每一筆都寫明查到什麼。{readme("查核方式（英文）")}。
      </>
    ),
    noVerdict: "列在這裡不代表推薦，也不代表期刊或活動的品質。",
    sourcesHead: "徵稿從哪裡來",
    sourceRead: (day) => `${day} 讀取`,
    licence: <>這份清單改作自上述網站的徵稿資訊，以本站的格式整理，採 CC BY-SA 4.0 授權。每一筆都連回讀取的頁面。</>,
  },
};

export function callsPage(lang: Lang, asOf: string): PageMeta {
  return {
    id: "calls",
    lang,
    path: localePath(lang, CALLS_PATH),
    langPaths: { en: CALLS_PATH, "zh-Hant": localePath("zh-Hant", CALLS_PATH) },
    ...CALLS_TEXT[lang],
    sources: [],
    lastmod: asOf,
  };
}

const KINDS: CallKind[] = ["conference", "journal", "workshop", "other"];

export function renderCallsPage(page: PageMeta, data: CallsData, entries: EntryCall[], sources: SourceInfo[]): string {
  const w = WORDS[page.lang];
  const t = CALLS[page.lang];
  const day = (c: { deadline: string } | EntryCall) => ("deadline" in c ? c.deadline : c.next_date);
  const own = data.calls.filter((c) => c.own);
  // Each special issue as its own row; an entry that only describes its calls in a sentence keeps that.
  const issues = spread([...own.filter((c) => c.kind === "journal"), ...entries.filter((c) => c.kind === "special-issue")], day, (c) => c.terms?.publisher ?? null);
  const conferences = [...own.filter((c) => c.kind !== "journal"), ...entries.filter((c) => c.kind === "conference")].sort((a, b) => day(a).localeCompare(day(b)));
  const listed = data.calls.filter((c) => !c.own);
  const row = (c: (typeof issues)[number]) => ("deadline" in c ? <CallItem key={c.id} call={c} /> : <EntryCallItem key={c.entry + c.kind} call={c} />);
  const read = issues.map((c) => ("deadline" in c ? c.sources[0].read : c.read)).filter((d): d is string => !!d).sort();
  const fields = new Map<string, string>();
  for (const f of [...data.calls.map((c) => c.field), ...entries.map((c) => c.terms?.field)]) if (f) fields.set(f, callFieldLabel(page.lang, f));
  const fieldOptions = [...fields].sort((a, b) => a[1].localeCompare(b[1], page.lang));
  // Publishers with one special issue are found by the search box.
  const houses = new Map<string, number>();
  for (const c of issues) if (c.terms?.publisher) houses.set(c.terms.publisher, (houses.get(c.terms.publisher) ?? 0) + 1);
  const publishers = [...houses].filter(([, n]) => n > 1).map(([name]) => name).sort((a, b) => a.localeCompare(b, "en"));
  return renderToString(
    <LangContext.Provider value={page.lang}>
      <Layout page={page}>
        <article className="prose calls-page">
          <h1>{w.h1}</h1>
          <p className="lede">{w.lede}</p>
          <p>{w.counts(issues.length, conferences.length + listed.length, read[0], read[read.length - 1])}</p>
          <p>
            <strong>{t.confirm}</strong>
          </p>
          <p>{w.sentence(page.lang)}</p>
          <form className="index-filter" id="calls-filter" role="search" aria-label={w.filter} data-count={w.count} data-left={t.daysLeft("{n}")} hidden>
            <label htmlFor="calls-q">{w.words}</label>
            <input type="search" id="calls-q" autoComplete="off" />
            <div className="index-filter-row">
              <label>
                {w.kind}{" "}
                <select id="calls-kind">
                  <option value="">{w.all}</option>
                  {KINDS.map((k) => (
                    <option key={k} value={k}>
                      {t.kinds[k]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {w.due}{" "}
                <select id="calls-within">
                  <option value="">{w.anyTime}</option>
                  {[30, 60, 90, 180].map((d) => (
                    <option key={d} value={d}>
                      {t.within(d)}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {w.field}{" "}
                <select id="calls-field">
                  <option value="">{w.all}</option>
                  {fieldOptions.map(([key, label]) => (
                    <option key={key} value={key}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {w.publisher}{" "}
                <select id="calls-publisher">
                  <option value="">{w.all}</option>
                  {publishers.map((name) => (
                    <option key={name} value={name}>
                      {name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="call-check">
                <input type="checkbox" id="calls-nofee" /> {w.noFee}
              </label>
              <label className="call-check">
                <input type="checkbox" id="calls-noban" /> {w.noBan}
              </label>
            </div>
            <p id="calls-count" role="status" />
          </form>
          <p id="calls-none" hidden>
            {w.none} {t.coverage}
          </p>
          <div className="entry-source-text">
            <h2 id="special-issues">{t.specialIssues}</h2>
            <p>{t.termsNote}</p>
            <ul className="call-list">{issues.map(row)}</ul>
            <h2 id="conferences">{t.conferences}</h2>
            <ul className="call-list">{conferences.map(row)}</ul>
            <h2 id="from-sites">{t.fromSites}</h2>
            <p>{t.coverage}</p>
            <ul className="call-list">{listed.map(row)}</ul>
          </div>
          <h2 id="listed">{w.howHead}</h2>
          <p>{w.shown}</p>
          <p>{w.noVerdict}</p>
          <h2 id="sources">{w.sourcesHead}</h2>
          <ul>
            {sources.map((s) => (
              <li key={s.site}>
                <a href={s.home} target="_blank" rel="noreferrer">
                  {siteName(s.site)}
                </a>{" "}
                ({w.sourceRead(s.read)})
              </li>
            ))}
          </ul>
          <p>{w.licence}</p>
        </article>
      </Layout>
    </LangContext.Provider>,
  );
}
