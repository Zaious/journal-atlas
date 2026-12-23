/**
 * The list of open calls for papers (/calls/, both languages), from
 * data/calls-for-papers/. Server-only, like boards.tsx: prerender.js writes the
 * page, and public/calls.js filters the list it already holds.
 */
import type { ReactNode } from "react";
import { renderToString } from "react-dom/server";
import { siteName, type CallKind, type CallsData, type SourceInfo } from "./calls";
import { CallItem } from "./components/CallItem";
import { Layout } from "./components/Layout";
import { LangContext, localePath, type Lang } from "./i18n";
import { CALLS } from "./locales/calls";
import { CALLS_TEXT } from "./locales/meta";
import { CALLS_PATH, SITE, type PageMeta } from "./site";

const DATA_README = `${SITE.repoUrl}/blob/main/data/calls-for-papers/README.md`;

interface Words {
  h1: string;
  lede: (n: number, asOf: string) => string;
  sentence: (lang: Lang) => ReactNode;
  filter: string;
  words: string;
  kind: string;
  due: string;
  anyTime: string;
  subject: string;
  all: string;
  count: string;
  none: string;
  howHead: string;
  shown: ReactNode;
  hidden: (n: number) => string;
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
    lede: (n, asOf) => `${n} calls from journals, conferences and workshops that were open on ${asOf}, by deadline.`,
    sentence: (lang) => (
      <>
        Would you rather say it in a sentence? Choose &quot;I want open calls&quot; on the{" "}
        <a href={localePath(lang, "/")}>home page</a>.
      </>
    ),
    filter: "Filter the calls",
    words: "Words in the title, host, place or subjects",
    kind: "Kind",
    due: "Deadline",
    anyTime: "Any time",
    subject: "Subject",
    all: "All",
    count: "{n} of {all} open calls",
    none: "No open call here fits that.",
    howHead: "What is listed, and what is not",
    shown: (
      <>
        A call is listed when its journal or its host could be found outside the listing that announced it, and each
        call says what was found. {readme("How that is checked")}.
      </>
    ),
    hidden: (n) => `${n} more open calls are not listed, because nothing about their journal or host could be checked.`,
    noVerdict: "Being listed is not a recommendation, and it says nothing about the quality of a journal or an event.",
    sourcesHead: "Where the calls come from",
    sourceRead: (day) => `read ${day}`,
    licence: <>The list is an adaptation of these sites&apos; listings, in our own format, under CC BY-SA 4.0. Every call links the page it was read on.</>,
  },
  "zh-Hant": {
    h1: "未截止的徵稿",
    lede: (n, asOf) => `共 ${n} 筆期刊、研討會和工作坊的徵稿，在 ${asOf} 都還沒截止，依截止日排列。`,
    sentence: (lang) => (
      <>
        想直接用一句話找？到<a href={localePath(lang, "/")}>首頁</a>選「我想找徵稿」。
      </>
    ),
    filter: "篩選徵稿",
    words: "標題、主辦單位、地點或主題裡的字（多為英文）",
    kind: "類型",
    due: "截止日",
    anyTime: "不限",
    subject: "主題",
    all: "全部",
    count: "未截止的徵稿共 {all} 筆，符合條件的有 {n} 筆",
    none: "這裡沒有符合條件的徵稿。",
    howHead: "哪些列出來，哪些沒有",
    shown: <>期刊或主辦單位能在來源站以外查到的徵稿才會列出，每一筆都寫明查到什麼。{readme("查核方式（英文）")}。</>,
    hidden: (n) => `另有 ${n} 筆未截止的徵稿沒有列出，因為查不到期刊或主辦單位的任何佐證。`,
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

export function renderCallsPage(page: PageMeta, data: CallsData, unchecked: number, sources: SourceInfo[]): string {
  const w = WORDS[page.lang];
  const t = CALLS[page.lang];
  const topics = new Map<string, string>();
  for (const c of data.calls) for (const topic of c.topics) topics.set(topic.toLowerCase(), topics.get(topic.toLowerCase()) ?? topic);
  const labels = [...topics].sort((a, b) => a[0].localeCompare(b[0], "en"));
  return renderToString(
    <LangContext.Provider value={page.lang}>
      <Layout page={page}>
        <article className="prose calls-page">
          <h1>{w.h1}</h1>
          <p className="lede">{w.lede(data.calls.length, data.asOf)}</p>
          <p>{t.coverage}</p>
          <p>
            <strong>{t.confirm}</strong>
          </p>
          <p>{w.sentence(page.lang)}</p>
          <form className="index-filter" id="calls-filter" role="search" aria-label={w.filter} data-count={w.count} hidden>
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
                {w.subject}{" "}
                <select id="calls-topic">
                  <option value="">{w.all}</option>
                  {labels.map(([key, label]) => (
                    <option key={key} value={key}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <p id="calls-count" role="status" />
          </form>
          <p id="calls-none" hidden>
            {w.none} {t.coverage}
          </p>
          <div className="entry-source-text">
            <ul className="call-list">
              {data.calls.map((c) => (
                <CallItem key={c.id} call={c} />
              ))}
            </ul>
          </div>
          <h2 id="listed">{w.howHead}</h2>
          <p>{w.shown}</p>
          <p>{w.hidden(unchecked)}</p>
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
