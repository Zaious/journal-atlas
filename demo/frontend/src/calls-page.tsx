/**
 * The list of open calls for papers (/calls/, both languages), from
 * data/calls-for-papers/. Server-only, like boards.tsx: prerender.js writes the
 * page, and public/calls.js filters the list it already holds.
 */
import type { ReactNode } from "react";
import { renderToString } from "react-dom/server";
import { AREAS, OUTCOMES, siteName, spread, type CallsData, type Submit, type EntryCall, type SourceInfo } from "./calls";
import { CallItem, EntryCallItem } from "./components/CallItem";
import { Layout } from "./components/Layout";
import { MissingLine } from "./components/MissingLine";
import { LangContext, localePath, type Lang } from "./i18n";
import { CALLS } from "./locales/calls";
import { CALLS_TEXT } from "./locales/meta";
import { callsCalendar, callsFeed, FEED_NAMES } from "./feeds";
import { absoluteUrl, CALLS_PATH, SITE, WEEKLY_PATH, type PageMeta } from "./site";

const DATA_README = `${SITE.repoUrl}/blob/main/data/calls-for-papers/README.md`;

interface Words {
  h1: string;
  lede: string;
  /** `first`, `last`: the oldest and the newest day a page was read. */
  counts: (issues: number, first: string, last: string) => string;
  tabs: Record<"journals" | "conferences", string>;
  sentence: (lang: Lang) => ReactNode;
  filter: string;
  more: string;
  goBy: string;
  words: string;
  due: string;
  anyTime: string;
  area: string;
  publisher: string;
  noFee: string;
  noBan: string;
  all: string;
  count: string;
  none: string;
  /** On a tab with nothing to show: what the other tab has, in the chosen area alone or under the filters set. */
  elsewhere: Record<"journals" | "conferences", { area: string; any: string }>;
  clear: string;
  /** `{n}`: how many calls are not shown yet. */
  showMore: string;
  /** Under two calls of one journal: the rest of its calls. */
  rest: string;
  fold: string;
  subscribe: Record<"head" | "link" | "text" | "calendar" | "area" | "feed" | "dates" | "rss" | "ics" | "copy" | "copied" | "weekly", string>;
  howHead: string;
  shown: ReactNode;
  noVerdict: string;
  sourcesHead: string;
  byHand: string;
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
    lede: "Special issues of journals that are still open, read on the journals' own pages. See before you submit: whether you pay, how long it may be, and what the journal says about text written by AI.",
    counts: (issues, first, last) => `${issues} special issues, read ${first === last ? `on ${last}` : `between ${first} and ${last}`}.`,
    tabs: { journals: "Journals", conferences: "Conferences" },
    sentence: (lang) => (
      <>
        Would you rather say it in a sentence? Choose &quot;I want open calls&quot; on the{" "}
        <a href={localePath(lang, "/")}>home page</a>.
      </>
    ),
    filter: "Filter the calls",
    more: "Search and more filters",
    goBy: "Dates can change: go by the official page.",
    words: "Words in the title, journal, host or place",
    due: "Deadline",
    anyTime: "Any time",
    area: "Area",
    publisher: "Publisher",
    noFee: "Usually free",
    noBan: "Leave out journals that ban AI-drafted text",
    all: "All",
    count: "{n} open calls",
    none: "No open call here fits that.",
    elsewhere: {
      journals: { area: "See the {n} journal calls in this area", any: "See the {n} journal calls that fit" },
      conferences: { area: "See the {n} conferences in this area", any: "See the {n} conferences that fit" },
    },
    clear: "Clear the filters",
    showMore: "Show more ({n} left)",
    rest: "{journal}: show {n} more",
    fold: "{journal}: hide {n}",
    subscribe: {
      head: "Subscribe to new calls",
      link: "Subscribe to new calls in your area",
      text: "Put an address below into a feed reader or a calendar app, and calls appear there after we add them. No account or e-mail address is needed.",
      calendar: "For a calendar, choose your app's option to subscribe by address, often called “From URL”. A file that you open once is not updated.",
      area: "Area",
      feed: "New calls (RSS)",
      dates: "Deadlines (calendar)",
      rss: "RSS",
      ics: "Calendar",
      copy: "Copy address",
      copied: "Copied",
      weekly: "See what the latest week brought",
    },
    howHead: "What is listed, and what is not",
    shown: (
      <>
        The special issues, and the deadlines of conferences that have an entry here, were read on the venues&apos; own pages. &quot;Usually free&quot;
        keeps journals whose entry says that authors pay nothing, and journals with a subscription route and no charge on record;
        the journal&apos;s page here says which. A call from a listing site is shown only when its journal or its host could be found outside
        that listing, and it says what was found. Conferences also come from three lists that people keep by hand, each with
        its official page; their dates were not checked one by one here. {readme("How that is checked")}.
      </>
    ),
    noVerdict: "Being listed is not a recommendation, and it says nothing about the quality of a journal or an event.",
    sourcesHead: "Where the calls come from",
    byHand: "Pages read one by one",
    sourceRead: (day) => `read ${day}`,
    licence: <>The list is an adaptation of these sites&apos; listings, in our own format, under CC BY-SA 4.0. Every call links the page it was read on.</>,
  },
  "zh-Hant": {
    h1: "未截止的徵稿",
    lede: "還沒截止的期刊特刊，從期刊官方頁讀來。投之前先看：收不收費、字數上限、對 AI 寫稿怎麼規定。",
    counts: (issues, first, last) => `特刊 ${issues} 筆，${first === last ? `${last} 讀取` : `讀取日從 ${first} 到 ${last}`}。`,
    tabs: { journals: "期刊", conferences: "研討會" },
    sentence: (lang) => (
      <>
        想直接用一句話找？到<a href={localePath(lang, "/")}>首頁</a>選「我想找徵稿」。
      </>
    ),
    filter: "篩選徵稿",
    more: "搜尋與更多篩選",
    goBy: "日期可能有變，以官方頁為準。",
    words: "標題、期刊、主辦單位或地點裡的字（多為英文）",
    due: "截止日",
    anyTime: "不限",
    area: "領域",
    publisher: "出版社",
    noFee: "通常免費",
    noBan: "排除禁止 AI 起草的",
    all: "全部",
    count: "符合條件的有 {n} 筆",
    none: "這裡沒有符合條件的徵稿。",
    elsewhere: {
      journals: { area: "這個領域有 {n} 筆期刊徵稿，去看看", any: "期刊分頁有 {n} 筆符合，去看看" },
      conferences: { area: "這個領域有 {n} 場研討會，去看看", any: "研討會分頁有 {n} 場符合，去看看" },
    },
    clear: "清除篩選條件",
    showMore: "顯示更多（還有 {n} 筆）",
    rest: "{journal} 另有 {n} 筆，展開",
    fold: "收起 {journal} 的 {n} 筆",
    subscribe: {
      head: "訂閱新徵稿",
      link: "訂閱自己領域的新徵稿",
      text: "把下面的網址貼進 RSS 閱讀器或行事曆，之後本站收到新徵稿，會自動出現在那裡。不用註冊，也不用留信箱。",
      calendar: "行事曆請用「以網址訂閱」的功能加入。直接打開檔案只會匯入一次，不會更新。",
      area: "領域",
      feed: "新徵稿（RSS）",
      dates: "截止日（行事曆）",
      rss: "RSS",
      ics: "行事曆",
      copy: "複製網址",
      copied: "已複製",
      weekly: "看最近一週的整理",
    },
    howHead: "哪些列出來，哪些沒有",
    shown: (
      <>
        特刊，以及本站有條目的研討會截止日，是從官方頁讀來的。「通常免費」列出的，是條目寫明不用付費，或有訂閱制、也沒有查到收費的期刊；是哪一種，本站的期刊介紹頁會寫。彙整站的徵稿，只列期刊或主辦單位能在該站以外查到的，每一筆都寫明查到什麼。另有研討會來自三份人工維護的清單，每場都附官方頁，日期沒有在本站逐筆核對。查核方式見{readme("英文說明")}。
      </>
    ),
    noVerdict: "列在這裡不代表推薦，也不代表期刊或活動的品質。",
    sourcesHead: "徵稿從哪裡來",
    byHand: "逐頁讀到的徵稿",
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
    feed: { path: callsFeed(lang, "all"), title: WORDS[lang].subscribe.head },
  };
}

const SUBMIT: Submit[] = ["paper", "abstract", "late"];

export function renderCallsPage(page: PageMeta, data: CallsData, entries: EntryCall[], sources: SourceInfo[]): string {
  const w = WORDS[page.lang];
  const t = CALLS[page.lang];
  const day = (c: { deadline: string } | EntryCall) => ("deadline" in c ? c.deadline : c.next_date);
  const isIssue = (c: EntryCall) => c.kind === "special-issue";
  const one = entries.filter((c) => isIssue(c) && c.title);
  const issues = spread(one, day, (c) => c.terms?.publisher ?? null);
  const described = entries.filter((c) => isIssue(c) && !c.title).sort((a, b) => day(a).localeCompare(day(b)));
  const listed = data.calls.filter((c) => c.kind === "journal");
  const conferences = [...entries.filter((c) => !isIssue(c)), ...data.calls.filter((c) => c.kind !== "journal")].sort((a, b) => day(a).localeCompare(day(b)));
  const known = conferences.filter((c) => c.outcome);
  const outcomes = OUTCOMES.filter((type) => type !== "unstated" && known.some((c) => c.outcome!.results.some((r) => r.type === type)));
  const row = (c: (typeof conferences)[number]) => ("deadline" in c ? <CallItem key={c.id} call={c} /> : <EntryCallItem key={c.id} call={c} />);
  /** public/calls.js shows the button. */
  const address = (path: string, label: string) => (
    <>
      <a href={path}>{label}</a>{" "}
      <button type="button" className="secondary" data-copy={absoluteUrl(path)} data-copied={w.subscribe.copied} hidden>
        {w.subscribe.copy}
      </button>
    </>
  );
  const read = [...issues, ...described].map((c) => c.read).filter((d): d is string => !!d).sort();
  // Publishers with one special issue are found by the search box.
  const houses = new Map<string, number>();
  for (const c of [...issues, ...described]) if (c.terms?.publisher) houses.set(c.terms.publisher, (houses.get(c.terms.publisher) ?? 0) + 1);
  const publishers = [...houses].filter(([, n]) => n > 1).map(([name]) => name).sort((a, b) => a.localeCompare(b, "en"));
  return renderToString(
    <LangContext.Provider value={page.lang}>
      <Layout page={page}>
        <article className="prose calls-page">
          <h1>{w.h1}</h1>
          <p className="lede">{w.lede}</p>
          <p>{w.counts(issues.length, read[0], read[read.length - 1])} {w.goBy}</p>
          <p>
            <a href="#subscribe">{w.subscribe.link}</a> · <a href={localePath(page.lang, WEEKLY_PATH)}>{w.subscribe.weekly}</a>
          </p>
          <div className="call-tabs" id="calls-tabs" role="group" aria-label={w.filter} hidden>
            {(["journals", "conferences"] as const).map((tab) => (
              <button key={tab} type="button" className="secondary" data-tab={tab}>
                {w.tabs[tab]} <span />
              </button>
            ))}
          </div>
          <form className="index-filter" id="calls-filter" role="search" aria-label={w.filter} data-count={w.count} data-left={t.daysLeft("{n}")} data-today={t.daysLeft(0)} data-rest={w.rest} data-fold={w.fold} hidden>
            <div className="call-areas" role="group" aria-label={w.area}>
              {["", ...AREAS].map((area) => (
                <button key={area} type="button" className="secondary" data-area={area}>
                  {area ? t.areas[area as (typeof AREAS)[number]] : w.all} <span />
                </button>
              ))}
            </div>
            <div className="index-filter-row" data-only="journals">
              <label className="call-check">
                <input type="checkbox" id="calls-nofee" /> {w.noFee}
              </label>
              <label className="call-check">
                <input type="checkbox" id="calls-noban" /> {w.noBan}
              </label>
            </div>
            <details id="calls-more">
              <summary>{w.more}</summary>
              <label htmlFor="calls-q">{w.words}</label>
              <input type="search" id="calls-q" autoComplete="off" />
              <div className="index-filter-row">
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
              <label data-only="conferences">
                {t.submitLabel}{" "}
                <select id="calls-submit">
                  <option value="">{w.all}</option>
                  {SUBMIT.map((k) => (
                    <option key={k} value={k}>
                      {t.submit[k]}
                    </option>
                  ))}
                </select>
              </label>
              <label data-only="conferences">
                {t.outcomeLabel}{" "}
                <select id="calls-outcome">
                  <option value="">{w.all}</option>
                  {outcomes.map((k) => (
                    <option key={k} value={k}>
                      {t.outcome[k]}
                    </option>
                  ))}
                </select>
              </label>
              <label data-only="journals">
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
              </div>
            </details>
            <p id="calls-count" role="status" />
          </form>
          <div id="calls-none" hidden>
            <p>{w.none}</p>
            <p className="call-links">
              {(["journals", "conferences"] as const).map((tab) => (
                <button key={tab} type="button" className="secondary" data-go={tab} data-in-area={w.elsewhere[tab].area} data-in-any={w.elsewhere[tab].any} hidden />
              ))}
              <button type="button" className="secondary" id="calls-clear">
                {w.clear}
              </button>
            </p>
          </div>
          <MissingLine what="call" />
          <div className="entry-source-text">
            <section id="journals">
              <h2>{t.specialIssues}</h2>
              <p>{t.termsNote}</p>
              <ul className="call-list">{issues.map(row)}</ul>
              {described.length > 0 && (
                <div>
                  <h3>{t.moreIssues}</h3>
                  <ul className="call-list">{described.map(row)}</ul>
                </div>
              )}
              <div>
                <h3>{t.listedJournals}</h3>
                <ul className="call-list">{listed.map(row)}</ul>
              </div>
            </section>
            <section id="conferences">
              <h2>{t.conferences}</h2>
              <p>{t.conferencesNote}</p>
              <p>{t.outcomeNote(known.length, conferences.length)}</p>
              <ul className="call-list">{conferences.map(row)}</ul>
            </section>
          </div>
          <p>
            <button type="button" className="secondary" id="calls-next" data-more={w.showMore} hidden />
          </p>
          <p>{w.sentence(page.lang)}</p>
          <h2 id="subscribe">{w.subscribe.head}</h2>
          <p>{w.subscribe.text}</p>
          <p>{w.subscribe.calendar}</p>
          <div className="table-scroll">
            <table className="feeds">
              <thead>
                <tr>
                  <th>{w.subscribe.area}</th>
                  <th>{w.subscribe.feed}</th>
                  <th>{w.subscribe.dates}</th>
                </tr>
              </thead>
              <tbody>
                {FEED_NAMES.map((name) => (
                  <tr key={name}>
                    <td>{name === "all" ? w.all : t.areas[name]}</td>
                    <td>{address(callsFeed(page.lang, name), w.subscribe.rss)}</td>
                    <td>{name !== "all" && address(callsCalendar(page.lang, name), w.subscribe.ics)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <h2 id="listed">{w.howHead}</h2>
          <p>{t.confirm}</p>
          <p>{w.shown}</p>
          <p>{w.noVerdict}</p>
          <h2 id="sources">{w.sourcesHead}</h2>
          <ul>
            {sources.map((s) => (
              <li key={s.site}>
                <a href={s.home} target="_blank" rel="noreferrer">
                  {s.site === "by-hand" ? w.byHand : s.name ?? siteName(s.site, s.home)}
                </a>{" "}
                {s.licence && (
                  <>
                    <a href={s.licence.url} target="_blank" rel="noreferrer">
                      {s.licence.name}
                    </a>{" "}
                  </>
                )}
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
