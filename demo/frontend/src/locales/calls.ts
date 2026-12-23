/** Every word about open calls for papers, on the list page and in the home page's results. */
import type { Basis, CallKind } from "../calls";
import type { Lang } from "../i18n";

export interface CallsText {
  kinds: Record<CallKind, string>;
  deadline: string;
  extended: string;
  modes: Record<string, string>;
  subjects: string;
  official: string;
  noOfficial: string;
  source: string;
  readOn: (day: string) => string;
  saysDeadline: (day: string) => string;
  calendar: string;
  entry: string;
  basis: (b: Exclude<Basis, { type: "entry" }>) => string;
  specialIssue: string;
  nextDate: string;
  venuePage: string;
  seeEntry: string;
  fromVenues: string;
  fromSites: string;
  unchecked: (n: number | string) => string;
  /** Under every list of calls. */
  confirm: string;
  coverage: string;
  // ---- on the home page ----
  searching: string;
  found: (n: number) => string;
  none: string;
  read: string;
  readSubject: string;
  readKind: string;
  readDeadline: string;
  readNothing: string;
  from: (day: string) => string;
  to: (day: string) => string;
  more: (n: number) => string;
  unreadable: string;
  noData: string;
  filters: string;
  within: (days: number) => string;
  all: string;
  relatedHeading: string;
  relatedNote: string;
  relatedNone: string;
}

export const CALLS: Record<Lang, CallsText> = {
  en: {
    kinds: { journal: "Journal", conference: "Conference", workshop: "Workshop", other: "Other" },
    deadline: "Deadline",
    extended: "extended",
    modes: { online: "online", hybrid: "hybrid", "in-person": "in person" },
    subjects: "Subjects:",
    official: "Organizer's page",
    noOfficial: "The listing gives no page of the organizer.",
    source: "Source:",
    readOn: (day) => `read ${day}`,
    saysDeadline: (day) => `gives ${day}`,
    calendar: "Add deadline to calendar",
    entry: "This venue has an entry here",
    specialIssue: "Special issue",
    nextDate: "Next date:",
    venuePage: "the venue's official page",
    seeEntry: "named in the entry",
    fromVenues: "Read on the venues' own pages",
    fromSites: "From listing sites, rearranged here",
    unchecked: (n) => `${n} more with nothing found that shows who is behind them`,
    basis: (b) => {
      if (b.type === "none") return "Nothing found that shows who is behind this call. Check the organizer and the fees yourself before you submit.";
      if (b.type === "host")
        return b.how === "listed"
          ? `Host as named on the listing: ${b.name}. Not confirmed on the host's own site.`
          : b.how === "page"
            ? `Announced on the site of ${b.name}`
            : `The call's page is on the site of ${b.name}`;
      const where = b.onlyOpenAlex ? `Journal found in ${b.lists.join(", ")}, and in no list that reviews or ranks journals` : `Journal found in ${b.lists.join(", ")}`;
      return b.byName ? `${where}; matched by its name only` : where;
    },
    confirm: "Deadlines are as the source gives them, and the abstract deadline when that comes first. Dates can change: go by the organizer's page.",
    coverage: "The calls collected from listing sites so far are mostly in philosophy and computing. Other fields are thin or missing.",
    searching: "Looking for calls…",
    found: (n) => `${n} open ${n === 1 ? "call" : "calls"}`,
    none: "No open call here fits that.",
    read: "What I read from your sentence",
    readSubject: "Subject:",
    readKind: "Kind:",
    readDeadline: "Deadline:",
    readNothing: "No subject, kind or date, so every open call is listed.",
    from: (day) => `from ${day}`,
    to: (day) => `up to ${day}`,
    more: (n) => `Show ${n} more`,
    unreadable: "Your sentence cannot be read right now. The list and its filters still work:",
    noData: "The list of calls did not load. Reload the page, or open the full list:",
    filters: "Browse the open calls (opens a new tab)",
    within: (days) => `Due within ${days} days`,
    all: "All open calls",
    relatedHeading: "Open calls on this subject",
    relatedNote: "Listed by subject and deadline. They are not scored and are not part of the ranking above.",
    relatedNone: "No open call here matches this subject.",
  },
  "zh-Hant": {
    kinds: { journal: "期刊", conference: "研討會", workshop: "工作坊", other: "其他" },
    deadline: "截止日",
    extended: "已延長",
    modes: { online: "線上", hybrid: "實體與線上並行", "in-person": "實體" },
    subjects: "主題：",
    official: "主辦方頁面",
    noOfficial: "來源站沒有提供主辦方頁面。",
    source: "資料來源：",
    readOn: (day) => `${day} 讀取`,
    saysDeadline: (day) => `上面寫 ${day}`,
    calendar: "把截止日加入行事曆",
    entry: "這個發表管道在本站有條目（英文頁面）",
    specialIssue: "特刊",
    nextDate: "最近的日期：",
    venuePage: "期刊或研討會官方頁",
    seeEntry: "見條目",
    fromVenues: "從期刊與研討會官方頁讀到的",
    fromSites: "從徵稿彙整站整理的",
    unchecked: (n) => `另有 ${n} 筆查不到主辦單位依據`,
    basis: (b) => {
      if (b.type === "none") return "查不到主辦依據，投稿前請自行確認主辦單位和收費。";
      if (b.type === "host")
        return b.how === "listed"
          ? `主辦單位依來源站所寫：${b.name}，沒有在該單位自己的網站確認過。`
          : b.how === "page"
            ? `${b.name} 的網站上有公告`
            : `徵稿頁面在 ${b.name} 的網站上`;
      const where = b.onlyOpenAlex ? `期刊只在 ${b.lists.join("、")} 查得到，沒有列入任何評選或分級期刊的名單` : `期刊見於 ${b.lists.join("、")}`;
      return b.byName ? `${where}；只依刊名比對` : where;
    },
    confirm: "截止日依來源站所列，有較早的摘要截止時以摘要截止為準；日期可能有變，請以主辦方頁面為準。",
    coverage: "目前從彙整站收集到的徵稿以哲學和資訊領域為主，其他領域很少或沒有。",
    searching: "正在找徵稿…",
    found: (n) => `${n} 筆未截止的徵稿`,
    none: "這裡沒有符合條件的徵稿。",
    read: "我從你的句子讀到的內容",
    readSubject: "主題：",
    readKind: "類型：",
    readDeadline: "截止日：",
    readNothing: "沒有讀到主題、類型或日期，所以列出全部未截止的徵稿。",
    from: (day) => `${day} 之後`,
    to: (day) => `${day} 之前`,
    more: (n) => `再看 ${n} 筆`,
    unreadable: "現在沒辦法讀你的句子，但清單和篩選照常可用：",
    noData: "徵稿清單沒有載入。請重新整理頁面，或直接開啟完整清單：",
    filters: "瀏覽未截止的徵稿（在新分頁開啟）",
    within: (days) => `${days} 天內截止`,
    all: "全部未截止的徵稿",
    relatedHeading: "這個主題的徵稿",
    relatedNote: "依主題和截止日列出，不評分，也不算在上面的排名裡。",
    relatedNone: "這裡沒有主題相符的徵稿。",
  },
};
