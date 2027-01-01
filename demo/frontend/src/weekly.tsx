/**
 * What one week brought (/weekly/ and /weekly/<week>/, both languages), from
 * data/weekly/, which skills/journal-atlas/scripts/weekly.py writes.
 * Server-only and without a script, like boards.tsx.
 */
import type { ReactNode } from "react";
import { renderToString } from "react-dom/server";
import { AREAS, areaOfField, type Area, type Terms } from "./calls";
import { Layout } from "./components/Layout";
import { rss } from "./feeds";
import { LangContext, localePath, type Lang } from "./i18n";
import { aiAnswer, CALLS } from "./locales/calls";
import { absoluteUrl, CALLS_PATH, JOURNALS_PATH, SITE, WEEKLY_PATH, type PageMeta } from "./site";

interface WeekCall {
  title?: string;
  kind: "journal" | "conference";
  venue?: string;
  entry?: string;
  deadline: string;
  url?: string;
  field?: string;
  area?: Area;
}
type Status = "open" | "ceased" | "closed" | "paused" | "dormant";
type Length = Pick<Terms, "words" | "characters">;
type Ai = Pick<Terms, "ai_text" | "ai_notice">;
type Rule = Status | Terms["fee"] | Length | Ai;
interface Changed {
  entry: string;
  name: string;
  field: string;
  what: "status" | "fee" | "length" | "ai";
  before: Rule;
  after: Rule;
}
export interface Week {
  week: string;
  from: string;
  to: string;
  /** The last day that was read: before `to` while the week is not over. */
  through: string;
  new_calls: WeekCall[];
  closing: { until: string; calls: WeekCall[] };
  new_entries: { entry: string; name: string; field: string }[];
  changed: Changed[];
  filled: number;
}

/** Of each area this many calls are in sight; the rest unfold. */
const FIRST = 5;

interface Words {
  title: string;
  description: string;
  weekTitle: (w: Week) => string;
  weekDescription: (w: Week) => string;
  h1: (w: Week) => string;
  span: (w: Week) => string;
  unfinished: (day: string) => string;
  counts: (w: Week) => string;
  newCalls: string;
  newCallsNote: string;
  closing: (until: string) => string;
  allCalls: string;
  changed: string;
  changedNote: string;
  filled: (n: number) => string;
  newVenues: string;
  none: string;
  more: (n: number) => string;
  other: string;
  due: (date: ReactNode) => ReactNode;
  status: Record<Status, string>;
  openAccess: (price: string) => string;
  weeks: string;
  subscribe: string;
  how: ReactNode;
}

const plural = (n: number, one: string) => `${n} ${one}${n === 1 ? "" : "s"}`;
const SCRIPT = `${SITE.repoUrl}/blob/main/skills/journal-atlas/scripts/weekly.py`;

const WORDS: Record<Lang, Words> = {
  en: {
    title: "This week: new calls for papers, deadlines, changed rules",
    description: "What the latest week brought: calls for papers that are new here, calls that close within two weeks, and journals whose fee, length limit or AI rule changed on record.",
    weekTitle: (w) => `New calls and changed rules, ${w.from} to ${w.to}`,
    weekDescription: (w) => `Calls for papers that were new here between ${w.from} and ${w.to}, calls that were about to close, and journals whose fee, length limit or AI rule changed on record.`,
    h1: (w) => `The week of ${w.from} to ${w.to}`,
    span: (w) => `${w.from} to ${w.to}`,
    unfinished: (day) => `This week is not over: read up to ${day}.`,
    counts: (w) => `${plural(w.new_calls.length, "new call")}, ${plural(w.closing.calls.length, "call")} closing within two weeks, ${plural(w.changed.length, "changed rule")} and ${plural(w.new_entries.length, "new venue")}.`,
    newCalls: "New calls",
    newCallsNote: "New here. A call can have been announced earlier.",
    closing: (until) => `Closing by ${until}`,
    allCalls: "See all open calls, with fees, length limits and AI rules",
    changed: "Changed rules",
    changedNote: "What our record said before, and what it says now. Either the journal changed its rule, or our record was wrong and has been corrected. The changelog on the journal's page here usually says which.",
    filled: (n) => `${plural(n, "rule")} that had been missing ${n === 1 ? "was" : "were"} added to journals already listed.`,
    newVenues: "New journals and conferences",
    none: "None this week.",
    more: (n) => `Show ${n} more`,
    other: "Other",
    due: (date) => <>closes {date}</>,
    status: { open: "open to submissions", ceased: "no longer published", closed: "not open to submissions", paused: "paused", dormant: "may be dormant" },
    openAccess: (price) => `; open access ${price}`,
    weeks: "All weeks",
    subscribe: "Subscribe to this page (RSS)",
    how: (
      <>
        <a href={SCRIPT} target="_blank" rel="noreferrer">
          A script
        </a>{" "}
        makes this page from the difference between two states of the knowledge base. It shows what we recorded in the week, which is not all that
        happened in it.
      </>
    ),
  },
  "zh-Hant": {
    title: "本週整理：新徵稿、快截止的、規定有變的期刊",
    description: "最近一週的整理：本站新收的徵稿、兩週內截止的徵稿，以及收費、字數上限或 AI 規定有變動的期刊。",
    weekTitle: (w) => `${w.from} 至 ${w.to}：新徵稿與規定變動`,
    weekDescription: (w) => `${w.from} 至 ${w.to} 本站新收的徵稿、當時快截止的徵稿，以及收費、字數上限或 AI 規定有變動的期刊。`,
    h1: (w) => `${w.from} 至 ${w.to} 這一週`,
    span: (w) => `${w.from} 至 ${w.to}`,
    unfinished: (day) => `這一週還沒結束，目前整理到 ${day}。`,
    counts: (w) => `新徵稿 ${w.new_calls.length} 筆，兩週內截止 ${w.closing.calls.length} 筆，規定變動 ${w.changed.length} 項，新收期刊與研討會 ${w.new_entries.length} 個。`,
    newCalls: "新徵稿",
    newCallsNote: "本站新收的，原公告可能更早。",
    closing: (until) => `${until} 以前截止`,
    allCalls: "看全部未截止的徵稿（附收費、字數上限、AI 規定）",
    changed: "規定有變",
    changedNote: "箭頭左邊是本站原本的記錄，右邊是現在的。可能是期刊改了規定，也可能是本站原本記錯、現在更正；該刊介紹頁的修改記錄通常會寫是哪一種。",
    filled: (n) => `另外，已收錄的期刊補上了 ${n} 項原本缺的規定。`,
    newVenues: "新收的期刊與研討會",
    none: "這一週沒有。",
    more: (n) => `再看 ${n} 筆`,
    other: "其他",
    due: (date) => <>{date} 截止</>,
    status: { open: "接受投稿", ceased: "已停刊", closed: "不開放投稿", paused: "暫停收稿", dormant: "可能已停止運作" },
    openAccess: (price) => `；開放近用 ${price}`,
    weeks: "每一週",
    subscribe: "訂閱這一頁（RSS）",
    how: (
      <>
        這一頁由
        <a href={SCRIPT} target="_blank" rel="noreferrer">
          一支程式
        </a>
        比對知識庫前後兩個版本產生。列的是本站這一週記錄到的，不是這一週發生的全部。
      </>
    ),
  },
};

const weekPath = (lang: Lang, week: string) => localePath(lang, `${WEEKLY_PATH}${week}/`);
export const weeklyFeed = (lang: Lang) => localePath(lang, `${WEEKLY_PATH}feed.xml`);

/**
 * "latest" is /weekly/ itself. The newest week's own page says the same until
 * the next week comes, so until then it stays out of search results.
 */
export function weekPage(lang: Lang, week: Week, kind: "latest" | "newest" | "past"): PageMeta {
  const w = WORDS[lang];
  const path = (l: Lang) => (kind === "latest" ? localePath(l, WEEKLY_PATH) : weekPath(l, week.week));
  return {
    id: "weekly",
    lang,
    path: path(lang),
    langPaths: { en: path("en"), "zh-Hant": path("zh-Hant") },
    title: kind === "latest" ? w.title : w.weekTitle(week),
    description: kind === "latest" ? w.description : w.weekDescription(week),
    noindex: kind === "newest",
    sources: [],
    lastmod: week.through,
    feed: { path: weeklyFeed(lang), title: w.subscribe },
  };
}

/** A rule in words, as on the venue's own page. */
function ruleSays(lang: Lang, what: Changed["what"], value: Rule): string {
  const t = CALLS[lang], w = WORDS[lang];
  if (what === "status") return w.status[value as Status];
  if (what === "ai") return aiAnswer(t, value as Ai);
  if (what === "length") {
    const { words, characters } = value as Length;
    return words ? t.words(words.toLocaleString("en")) : characters ? t.characters(characters.toLocaleString("en")) : t.notStated;
  }
  const fee = value as Terms["fee"];
  const price = fee.route !== "open" && fee.open_access;
  return t.feeAnswer(fee) + (price ? w.openAccess(lang === "en" ? price : price.replace(/USD /g, "US$")) : "");
}

/** Rows by area, in the order of the calls page; what has no area comes last. */
function byArea<T extends { field?: string; area?: Area }>(rows: T[]): [Area | null, T[]][] {
  const area = (r: T) => r.area ?? (r.field ? areaOfField(r.field) : null);
  return [...AREAS, null].map((a): [Area | null, T[]] => [a, rows.filter((r) => area(r) === a)]).filter(([, found]) => found.length > 0);
}

export function renderWeekPage(page: PageMeta, week: Week, all: Week[], slugs: Set<string>): string {
  const lang = page.lang;
  const w = WORDS[lang], t = CALLS[lang];
  /** An entry can have been renamed since an old week. */
  const venue = (slug: string | undefined, name: string) =>
    slug && slugs.has(slug) ? (
      <a href={localePath(lang, `${JOURNALS_PATH}${slug}/`)} lang="en">
        {name}
      </a>
    ) : (
      <span lang="en">{name}</span>
    );
  const row = (c: WeekCall, i: number) => (
    <li key={i}>
      {c.url ? (
        <a href={c.url} target="_blank" rel="noreferrer" lang="en">
          {c.title ?? c.venue}
        </a>
      ) : (
        <span lang="en">{c.title ?? c.venue}</span>
      )}
      <br />
      {c.venue && c.title && <>{venue(c.entry, c.venue)} · </>}
      {w.due(<time dateTime={c.deadline}>{c.deadline}</time>)}
    </li>
  );
  const calls = (rows: WeekCall[]) =>
    rows.length === 0 ? (
      <p>{w.none}</p>
    ) : (
      byArea(rows).map(([area, found]) => (
        <div key={area ?? "other"}>
          <h3>
            {area ? t.areas[area] : w.other} ({found.length})
          </h3>
          <ul className="week-calls">{found.slice(0, FIRST).map(row)}</ul>
          {found.length > FIRST && (
            <details>
              <summary>{w.more(found.length - FIRST)}</summary>
              <ul className="week-calls">{found.slice(FIRST).map(row)}</ul>
            </details>
          )}
        </div>
      ))
    );
  const lead = { status: null, fee: t.fee, length: t.length, ai: t.aiRule };
  return renderToString(
    <LangContext.Provider value={lang}>
      <Layout page={page}>
        <article className="prose week-page">
          <h1>{w.h1(week)}</h1>
          <p className="lede">{w.counts(week)}</p>
          {week.through < week.to && <p>{w.unfinished(week.through)}</p>}
          <p>
            <a href={localePath(lang, CALLS_PATH)}>{w.allCalls}</a>
          </p>
          <div className="entry-source-text">
            <h2 id="new">{w.newCalls}</h2>
            <p>{w.newCallsNote}</p>
            {calls(week.new_calls)}
            <h2 id="closing">{w.closing(week.closing.until)}</h2>
            {calls(week.closing.calls)}
            <h2 id="changed">{w.changed}</h2>
            {week.changed.length === 0 ? (
              <p>{w.none}</p>
            ) : (
              <>
                <p>{w.changedNote}</p>
                <ul className="week-calls">
                  {week.changed.map((c) => (
                    <li key={c.entry + c.what}>
                      {venue(c.entry, c.name)}
                      <br />
                      {lead[c.what] && <strong>{lead[c.what]}</strong>} {ruleSays(lang, c.what, c.before)} → {ruleSays(lang, c.what, c.after)}
                    </li>
                  ))}
                </ul>
              </>
            )}
            {week.filled > 0 && <p>{w.filled(week.filled)}</p>}
            <h2 id="venues">{w.newVenues}</h2>
            {week.new_entries.length === 0 ? (
              <p>{w.none}</p>
            ) : (
              byArea(week.new_entries).map(([area, found]) => (
                <details key={area ?? "other"}>
                  <summary>
                    {area ? t.areas[area] : w.other} ({found.length})
                  </summary>
                  <ul>
                    {found.map((e) => (
                      <li key={e.entry}>{venue(e.entry, e.name)}</li>
                    ))}
                  </ul>
                </details>
              ))
            )}
          </div>
          <h2 id="weeks">{w.weeks}</h2>
          <ul>
            {all.map((one) => (
              <li key={one.week}>
                <a href={weekPath(lang, one.week)}>{w.span(one)}</a>
              </li>
            ))}
          </ul>
          <p>
            <a href={weeklyFeed(lang)}>{w.subscribe}</a>
          </p>
          <p>{w.how}</p>
        </article>
      </Layout>
    </LangContext.Provider>,
  );
}

/** One item per week that is over: a reader fetches an item once, so it has to be complete. */
export function weeklyRss(lang: Lang, all: Week[]): string {
  const w = WORDS[lang];
  const done = all.filter((one) => one.through >= one.to).slice(0, 52);
  return rss(
    lang,
    { title: `${w.title}${lang === "en" ? " | " : "｜"}${SITE.name}`, text: w.description, page: localePath(lang, WEEKLY_PATH), self: weeklyFeed(lang) },
    done.map((one) => ({
      title: w.weekTitle(one),
      link: absoluteUrl(weekPath(lang, one.week)),
      guid: `journal-atlas:week:${one.week}`,
      day: new Date(Date.parse(one.to) + 86400000).toISOString().slice(0, 10),
      text: w.counts(one),
    })),
  );
}
