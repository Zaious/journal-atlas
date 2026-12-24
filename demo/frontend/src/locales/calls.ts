/** Every word about open calls for papers, on the list page and in the home page's results. */
import type { Area, Basis, CallKind, Due, Submit, Terms } from "../calls";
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
  daysLeft: (days: number | string) => string;
  journalPage: string;
  archivedPage: string;
  noReadDate: string;
  provisional: string;
  dueFor: Record<Due, string>;
  fee: string;
  feeText: (fee: Terms["fee"]) => string;
  length: string;
  words: (n: string) => string;
  characters: (n: string) => string;
  aiDraft: string;
  aiText: Record<"banned" | "editing_only" | "limited", string>;
  /** The lead before a notice. "Text drafted by AI: must be disclosed" would read as a permission to draft. */
  aiRule: string;
  aiDisclose: Record<"journal" | "conference" | "publisher" | "cited", string>;
  aiSilent: string;
  aiNotATarget: string;
  /** From the entry's row "AI help with writing": only what the rule itself says. */
  aiWriting: Record<"no_disclosure" | "allowed" | "polishing" | "research" | "authorship" | "authorship_research" | "short_type", string>;
  /** Why the rule cannot be told. */
  aiUnknown: Record<"refused" | "unread" | "unpublished" | "two_rules", string>;
  notStated: string;
  /** The entry records no verdict: never a permission. */
  aiNoVerdict: string;
  aiPolicy: string;
  specialIssues: string;
  /** Journals whose entry describes its calls in a sentence. */
  moreIssues: string;
  conferences: string;
  /** Over the conferences: where their dates come from. */
  conferencesNote: string;
  listedJournals: string;
  areas: Record<Area, string>;
  submitLabel: string;
  submit: Record<Submit, string>;
  submitUnknown: string;
  fromVenues: string;
  /** Over the special issues: whose rules the three lines are. */
  termsNote: string;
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
    daysLeft: (n) => (n === 0 ? "(due today)" : `(${n} ${n === 1 ? "day" : "days"} left)`),
    journalPage: "The journal's official page",
    archivedPage: "Archived copy of the official page",
    noReadDate: "read date not recorded",
    provisional: "the list marks these dates as provisional",
    dueFor: { proposal: "Proposal due:", abstract: "Abstract due:", manuscript: "Manuscript due:" },
    fee: "Fee:",
    feeText: ({ pay, route, open_access, submission, page, asks_to_submit }) => {
      const unknown = asks_to_submit === null ? "; whether it charges to submit is not recorded" : "";
      const parts = [submission && `yes, ${submission} to submit`, page && `${submission ? "" : "yes, "}${page} per page`].filter(Boolean);
      if (route === "open" && open_access && pay === "yes") parts.push(`${parts.length ? "" : "yes, "}${open_access} to publish (open access)`);
      if (parts.length) return parts.join("; ");
      if (pay === "no") return route === "open" ? `none to publish (open access)${unknown}` : `none to publish by subscription${open_access ? `; ${open_access} for open access, if you choose it` : ""}${unknown}`;
      return "not stated";
    },
    length: "Length:",
    words: (n) => `up to ${n} words`,
    characters: (n) => `up to ${n} characters`,
    aiDraft: "Text drafted by AI:",
    aiText: { banned: "not allowed", editing_only: "not allowed; AI may only polish the language", limited: "allowed only within limits" },
    notStated: "not stated",
    aiNoVerdict: "this entry records no verdict; check the journal's rules",
    aiRule: "AI rule:",
    aiDisclose: {
      journal: "AI use must be disclosed (the journal's own rule)",
      conference: "AI use must be disclosed (the conference's own rule)",
      publisher: "AI use must be disclosed (the publisher's general rule)",
      cited: "AI use must be disclosed (by the rule this entry cites)",
    },
    aiSilent: "the official pages read do not mention AI; that is not a permission",
    aiNotATarget: "not applicable: it has ceased or is not open to submissions",
    aiWriting: {
      no_disclosure: "AI help with writing needs no disclosure; use in the research itself must be described",
      allowed: "AI may help with the writing; the rule asks for no disclosure",
      polishing: "AI may polish the text; the rule does not mention drafting",
      research: "the rule covers only use in the research; it does not mention writing",
      authorship: "the rule covers only authorship; it does not mention writing",
      authorship_research: "the rule covers only authorship and use in the research; it does not mention writing",
      short_type: "the rule covers only one short article type; it does not mention other papers",
    },
    aiUnknown: {
      refused: "no verdict: the site refuses automated reading",
      unread: "no verdict: part of the rules could not be read",
      unpublished: "no verdict: the rule is not published yet",
      two_rules: "no verdict: it cites two publishers whose rules differ",
    },
    aiPolicy: "What its entry says about AI",
    specialIssues: "Special issues of journals",
    moreIssues: "Special issues, as their entries describe them",
    conferences: "Conferences and other calls",
    conferencesNote: "Each deadline comes with a link to the official page; where the source gives none, it says so.",
    listedJournals: "Calls of journals on listing sites",
    areas: {
      biomed: "Biomedicine",
      engineering: "Engineering and physical sciences",
      hci: "HCI",
      computing: "Computing",
      "humanities-social": "Humanities and social sciences",
      "business-economics": "Business and economics",
      education: "Education",
      multidisciplinary: "Multidisciplinary",
    },
    submitLabel: "What you send:",
    submit: { abstract: "an abstract", paper: "a paper", late: "late contributions only; the main deadline has passed" },
    submitUnknown: "the source does not say whether an abstract or a paper",
    fromVenues: "Conference deadlines read on official pages",
    termsNote:
      "Fee, length and AI rule are the journal's general ones, from its entry here. A special issue can set its own. \"Not stated\" means that the entry has no such rule on record, not that anything goes.",
    basis: (b) => {
      if (b.type === "list") return `On ${b.lists.join(" and ")}, kept by hand, with the official page. The date was not checked again here.`;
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
    coverage: "Fields differ a lot in how many calls are here: the full list gives the number for each.",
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
    entry: "這個發表管道在本站有條目",
    specialIssue: "特刊",
    nextDate: "最近的日期：",
    venuePage: "期刊或研討會官方頁",
    seeEntry: "見條目",
    daysLeft: (n) => (n === 0 ? "（今天截止）" : `（剩 ${n} 天）`),
    journalPage: "期刊官方頁",
    archivedPage: "官方頁的存檔",
    noReadDate: "讀取日未記",
    provisional: "清單標示日期為暫定",
    dueFor: { proposal: "提案截止：", abstract: "摘要截止：", manuscript: "全文截止：" },
    fee: "費用：",
    feeText: ({ pay, route, open_access, submission, page, asks_to_submit }) => {
      const unknown = asks_to_submit === null ? "；有沒有投稿費，條目沒記" : "";
      const parts = [submission && `投稿費 ${submission}`, page && `版面費每頁 ${page}`].filter(Boolean);
      if (route === "open" && open_access && pay === "yes") parts.push(`刊登費 ${open_access}（開放近用）`);
      if (parts.length) return `要，${parts.join("；")}`;
      if (pay === "no") return route === "open" ? `刊登不用付費（開放近用）${unknown}` : `走訂閱路線，刊登不用付費${open_access ? `；選開放近用才要 ${open_access}` : ""}${unknown}`;
      return "未載明";
    },
    length: "篇幅：",
    words: (n) => `上限 ${n} 字（英文字數）`,
    characters: (n) => `上限 ${n} 字元`,
    aiDraft: "用 AI 起草：",
    aiText: { banned: "不可", editing_only: "不可，AI 只准用來潤飾文字", limited: "有限制" },
    notStated: "未載明",
    aiNoVerdict: "條目沒有判定，請看期刊的規定",
    aiRule: "AI 規定：",
    aiDisclose: {
      journal: "使用 AI 須揭露（期刊自己的規定）",
      conference: "使用 AI 須揭露（會議自己的規定）",
      publisher: "使用 AI 須揭露（出版社通用規定）",
      cited: "使用 AI 須揭露（依條目所引的規定）",
    },
    aiSilent: "官方頁面沒有提到 AI，不代表允許",
    aiNotATarget: "不適用，已停刊或不開放投稿",
    aiWriting: {
      no_disclosure: "AI 協助寫作不須揭露；用在研究本身仍須說明",
      allowed: "可用 AI 協助寫作，條文沒有要求揭露",
      polishing: "可用 AI 潤飾文字，條文沒有提到起草",
      research: "條文只提到研究用途，沒有提到寫作",
      authorship: "條文只提到作者資格，沒有提到寫作",
      authorship_research: "條文只提到作者資格和研究用途，沒有提到寫作",
      short_type: "條文只提到一種短文，沒有提到一般論文",
    },
    aiUnknown: {
      refused: "沒有判定：網站拒絕程式讀取",
      unread: "沒有判定：有部分規定沒讀到",
      unpublished: "沒有判定：規定尚未公布",
      two_rules: "沒有判定：引用兩家出版社，規定不同",
    },
    aiPolicy: "條目記的 AI 規定（英文）",
    specialIssues: "期刊特刊",
    moreIssues: "條目裡記的特刊",
    conferences: "研討會與其他徵稿",
    conferencesNote: "截止日附官方頁連結；來源沒有提供官方頁的，會寫明。",
    listedJournals: "徵稿彙整站上的期刊徵稿",
    areas: {
      biomed: "生醫",
      engineering: "工程與理學",
      hci: "HCI",
      computing: "資訊",
      "humanities-social": "人文社會",
      "business-economics": "商管經濟",
      education: "教育",
      multidisciplinary: "跨領域",
    },
    submitLabel: "要投什麼：",
    submit: { abstract: "投摘要", paper: "投全文", late: "只剩補投，主要截止日已過" },
    submitUnknown: "來源沒寫投摘要還是全文",
    fromVenues: "從官方頁讀到的研討會截止日",
    termsNote: "費用、篇幅和 AI 規則是期刊的一般規定，取自本站條目；特刊可能另有規定。「未載明」是指條目沒有查到這項規定，不代表可以。",
    basis: (b) => {
      if (b.type === "list") return `收錄於人工維護的清單 ${b.lists.join("、")}，附官方頁；日期沒有在本站逐筆核對。`;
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
    coverage: "各領域收到的徵稿數量差很多，完整清單上每個領域都標了筆數。",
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

/** What an entry says about AI, in the same words on its card and beside its calls. */
export function aiAnswer(t: CallsText, { ai_text, ai_notice }: Pick<Terms, "ai_text" | "ai_notice">): string {
  if (ai_text) return t.aiText[ai_text];
  if (ai_notice?.kind === "disclose") return t.aiDisclose[ai_notice.by];
  if (ai_notice?.kind === "silent") return t.aiSilent;
  if (ai_notice?.kind === "not_a_target") return t.aiNotATarget;
  if (ai_notice?.kind === "writing") return t.aiWriting[ai_notice.by];
  if (ai_notice?.kind === "unknown") return t.aiUnknown[ai_notice.by];
  return t.aiNoVerdict;
}
