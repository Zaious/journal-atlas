/** Every word about open calls for papers, on the list page and in the home page's results. */
import type { Area, Basis, CallKind, Due, OutcomeType, Submit, Terms } from "../calls";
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
  /** Beside a deadline that is for one part of the program. */
  forPart: (part: string) => string;
  /** Before a date that comes ahead of the main deadline. */
  earlier: (part: string | null) => string;
  dueFor: Record<Due, string>;
  fee: string;
  /** In a list: does an author have to pay? */
  feeAnswer: (fee: Terms["fee"] | undefined) => string;
  /** On the journal's own page: the same answer, standing alone, and one sentence on what it rests on. */
  feeVerdict: (fee: Terms["fee"]) => string;
  feeDetail: (fee: Terms["fee"]) => string;
  length: string;
  words: (n: string) => string;
  characters: (n: string) => string;
  aiDraft: string;
  aiText: Record<"banned" | "editing_only" | "limited", string>;
  /** The lead before a notice. "Text drafted by AI: must be disclosed" would read as a permission to draft. */
  aiRule: string;
  /** In a list: whose rule it is, or why none is known, stands on the journal's page. */
  aiMustDisclose: string;
  aiNotKnown: string;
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
  outcomeLabel: string;
  outcome: Record<OutcomeType, string>;
  /** Over the conferences: for how many somebody has looked. */
  outcomeNote: (known: number, all: number) => string;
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

/** What an ordinary paper pays: "USD 200 + USD 15 per page". */
function amounts(fee: Terms["fee"], page: string, perPage: string, donation: string, lead = ""): string {
  const priced = [fee.submission, fee.publication, fee.page && fee.page + page, fee.route === "open" && !fee.publication && fee.open_access].filter(Boolean);
  return priced.length ? lead + priced.join(" + ") : fee.page_unpriced ? perPage : donation;
}
const PART_ZH: Record<string, string> = { poster: "海報", talk: "口頭報告" };
const capital = (s: string) => s[0].toUpperCase() + s.slice(1);
const zhMoney = (s: string) => s.replace(/(USD |[A-Z]{3} |NT\$)([\d,]+)(?: to ([\d,]+))?/g, (_, unit, low, high) => `${unit === "USD " ? "US$" : unit}${low}${high ? `–${high}` : ""}`);

type Extra = Terms["fee"]["extra"][number];
const extraEn = (e: Extra): string => {
  switch (e.kind) {
    case "page": return `${e.amount} for each page over ${e.over ?? "the limit"}`;
    case "colour": return `${e.amount} for colour figures${e.print ? " in print" : ""}`;
    case "words": return `${e.amount} per ${e.each} words over ${e.over}`;
    case "editing": return `${e.amount} for English editing`;
    case "references": return "a fee for references above the limit";
  }
};
const extraZh = (e: Extra): string => {
  switch (e.kind) {
    case "page": return `超過${e.over ? ` ${e.over} 頁` : "上限"}每頁加收 ${e.amount}`;
    case "colour": return `${e.print ? "紙本" : ""}彩色圖要 ${e.amount}`;
    case "words": return `超過 ${e.over} 字每 ${e.each} 字加收 ${e.amount}`;
    case "editing": return `英文編修要 ${e.amount}`;
    case "references": return "參考文獻超過上限要加收";
  }
};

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
    entry: "Fees, rules and reviewers: its page on this site",
    specialIssue: "Special issue",
    nextDate: "Next date:",
    venuePage: "the venue's official page",
    seeEntry: "the venue's page on this site",
    daysLeft: (n) => (n === 0 ? "(due today)" : `(${n} ${n === 1 ? "day" : "days"} left)`),
    journalPage: "The journal's official page",
    archivedPage: "Archived copy of the official page",
    noReadDate: "read date not recorded",
    provisional: "dates are provisional",
    forPart: (part) => `for a ${part}`,
    earlier: (part) => (part ? `Earlier for a ${part}:` : "Earlier for some submissions:"),
    dueFor: { proposal: "Proposal due:", abstract: "Abstract due:", manuscript: "Manuscript due:" },
    fee: "Fee:",
    feeAnswer: (fee) => (fee?.answer === "free" ? "usually free" : fee?.answer === "charged" ? amounts(fee, " per page", "charged per page", "a donation is required") : "unknown"),
    feeVerdict: (fee) => (fee.answer === "unknown" ? "Fee unknown" : capital(CALLS.en.feeAnswer(fee))),
    feeDetail: (fee) => {
      const { answer, pay, route, open_access, submission, publication } = fee;
      const extra = fee.extra.map(extraEn);
      const some = (kind: Terms["fee"]["some"][number]) => (fee.some.includes(kind) ? " (not every author)" : "");
      const abroad = fee.abroad ? ` (${fee.abroad} from abroad)` : "";
      const due = [
        submission && `${submission} to submit${some("submission")}`,
        publication && `${publication} to publish${abroad}${some("publication")}`,
        fee.page && `${fee.page} per page${some("page")}`,
        fee.page_unpriced && "a charge per page, amount not stated",
        fee.donation && "a compulsory donation of no fixed amount",
        route === "open" && !publication && open_access && `${open_access} to publish open access${abroad}`,
      ].filter(Boolean);
      const depends = extra.length ? `; depending on the paper, also ${extra.join(" and ")}` : "";
      if (answer === "charged") return `Authors pay ${due.join(" and ")}${depends}.${fee.conditions ? " Some authors or papers pay another amount or nothing: see Open Access in the entry." : ""}`;
      if (pay === "no") return `This entry says that ${route === "subscription" ? "publishing by subscription is free" : `authors pay nothing${route === "open" ? " and papers are open access" : ""}`}${depends}.`;
      if (route === "subscription")
        return `Papers can appear by subscription, which usually costs authors nothing; this entry ${extra.length ? `records ${extra.join(" and ")}, and does not say whether there are other charges` : "does not say whether there are page or other charges"}.`;
      return route === "open" ? "The journal is open access; this entry does not record what it charges." : `This entry does not record what authors pay${open_access ? `, only that open access costs ${open_access}` : ""}.`;
    },
    length: "Length:",
    words: (n) => `up to ${n} words`,
    characters: (n) => `up to ${n} characters`,
    aiDraft: "Text drafted by AI:",
    aiText: { banned: "not allowed", editing_only: "not allowed; AI may only polish the language", limited: "allowed only within limits" },
    notStated: "not stated",
    aiNoVerdict: "this entry records no verdict; check the journal's rules",
    aiRule: "AI rule:",
    aiMustDisclose: "AI use must be disclosed",
    aiNotKnown: "not known; ask the journal",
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
    aiPolicy: "More on the AI rule",
    specialIssues: "Special issues of journals",
    moreIssues: "More special issues",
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
    outcomeLabel: "Accepted papers:",
    outcome: {
      journal: "published in a journal",
      proceedings: "published in proceedings",
      selected: "some are invited to a journal or volume and reviewed again",
      abstracts: "an abstract is published, not the paper",
      none: "not published",
      unstated: "the official page read does not say where they are published",
    },
    outcomeNote: (known, all) =>
      `What becomes of accepted papers has been looked up for ${known} of these ${all} calls so far, most of them in computing. The others have no line about it, which does not mean that they publish nothing, and that filter leaves them out.`,
    fromVenues: "Conference deadlines read on official pages",
    termsNote:
      "Fee, length and AI rule are the journal's general ones; a special issue can set its own. The journal's page on this site has the details.",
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
    relatedNote: "Chosen by a model that read the titles of all open calls, or listed by subject when it found none. Read the call itself before you write for it. They are not part of the ranking above.",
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
    entry: "費用、規定和審稿情況：看本站的介紹頁",
    specialIssue: "特刊",
    nextDate: "最近的日期：",
    venuePage: "期刊或研討會官方頁",
    seeEntry: "本站的介紹頁",
    daysLeft: (n) => (n === 0 ? "（今天截止）" : `（剩 ${n} 天）`),
    journalPage: "期刊官方頁",
    archivedPage: "官方頁的存檔",
    noReadDate: "讀取日未記",
    provisional: "日期暫定",
    forPart: (part) => `限${PART_ZH[part] ?? ` ${part} `}`,
    earlier: (part) => (part ? `${PART_ZH[part] ?? ` ${part} `}較早截止：` : "部分投稿較早截止："),
    dueFor: { proposal: "提案截止：", abstract: "摘要截止：", manuscript: "全文截止：" },
    fee: "費用：",
    feeAnswer: (fee) => (fee?.answer === "free" ? "通常免費" : fee?.answer === "charged" ? zhMoney(amounts(fee, "／頁", "按頁收費", "必須捐款", "要付 ")) : "不明"),
    feeVerdict: (fee) => (fee.answer === "unknown" ? "費用不明" : CALLS["zh-Hant"].feeAnswer(fee)),
    feeDetail: (fee) => {
      const { answer, pay, route, open_access, submission, publication } = fee;
      const extra = fee.extra.map(extraZh);
      const some = (kind: Terms["fee"]["some"][number]) => (fee.some.includes(kind) ? "（不是每位作者都要付）" : "");
      const abroad = fee.abroad ? `（國外作者 ${fee.abroad}）` : "";
      const due = [
        submission && `投稿費 ${submission}${some("submission")}`,
        publication && `刊登費 ${publication}${abroad}${some("publication")}`,
        fee.page && `版面費每頁 ${fee.page}${some("page")}`,
        fee.page_unpriced && "按頁計的版面費（金額未載明）",
        fee.donation && "一筆捐款（金額不限）",
        route === "open" && !publication && open_access && `開放近用刊登費 ${open_access}${abroad}`,
      ].filter(Boolean);
      const depends = extra.length ? `；視稿件而定，${extra.join("、")}` : "";
      const said =
        answer === "charged"
          ? `作者要付${due.join("、")}${depends}。${fee.conditions ? "有些作者或文章付的金額不同，或不用付，見條目的「開放近用」。" : ""}`
          : pay === "no"
            ? `條目寫明${route === "subscription" ? "走訂閱制刊登不用付費" : `作者不用付費${route === "open" ? "，文章開放近用" : ""}`}${depends}。`
            : route === "subscription"
              ? `可以走訂閱制刊登，通常不用付費；條目${extra.length ? `記了${extra.join("、")}，沒寫有沒有其他費用` : "沒寫有沒有版面費或其他費用"}。`
              : route === "open"
                ? "這是開放近用期刊，條目沒有記錄收費金額。"
                : `條目沒有記錄作者要付多少${open_access ? `，只記了開放近用要 ${open_access}` : ""}。`;
      return zhMoney(said);
    },
    length: "篇幅：",
    words: (n) => `上限 ${n} 字（英文字數）`,
    characters: (n) => `上限 ${n} 字元`,
    aiDraft: "用 AI 起草：",
    aiText: { banned: "不可", editing_only: "不可，AI 只准用來潤飾文字", limited: "有限制" },
    notStated: "未載明",
    aiNoVerdict: "條目沒有判定，請看期刊的規定",
    aiRule: "AI 規定：",
    aiMustDisclose: "使用 AI 須揭露",
    aiNotKnown: "不明，請問期刊",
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
    aiPolicy: "AI 規定細節（英文）",
    specialIssues: "期刊特刊",
    moreIssues: "其他特刊",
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
    outcomeLabel: "錄取的論文：",
    outcome: {
      journal: "登在期刊",
      proceedings: "收進會議論文集",
      selected: "挑選部分論文推薦到期刊或專書，要再審一次",
      abstracts: "只刊登摘要，不刊全文",
      none: "不出版",
      unstated: "查過的官方頁沒寫登在哪裡",
    },
    outcomeNote: (known, all) => `錄取的論文登在哪裡，這 ${all} 筆裡目前查了 ${known} 筆，大多是資訊領域。還沒查的不會有這一行，不代表不出版；用這項篩選時也不會列出來。`,
    fromVenues: "從官方頁讀到的研討會截止日",
    termsNote: "費用、篇幅和 AI 規定是期刊的一般規定，特刊可能另有規定。細節在本站的期刊介紹頁。",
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
    relatedNote: "由模型讀過所有開放中徵稿的標題後挑出；挑不到時改依主題列出。動筆前請先讀徵稿原文。這些不算在上面的排名裡。",
    relatedNone: "這裡沒有主題相符的徵稿。",
  },
};

type Ai = Pick<Terms, "ai_text" | "ai_notice">;
/** Rules on something else (authorship, the research) do not answer whether AI may help with the text. */
const ON_WRITING = ["no_disclosure", "allowed", "polishing"];
const hasRule = ({ ai_text, ai_notice }: Ai) =>
  !ai_text && (ai_notice?.kind === "disclose" || ai_notice?.kind === "not_a_target" || (ai_notice?.kind === "writing" && ON_WRITING.includes(ai_notice.by)));

/** Beside a call. "Text drafted by AI: must be disclosed" would read as a permission, so such a rule has its own lead. */
export const aiLead = (t: CallsText, terms: Ai | null | undefined) => (terms && hasRule(terms) ? t.aiRule : t.aiDraft);
/** Beside a call: may the text be drafted by AI? Where the entry cannot tell, that is "not known", never a permission. */
export function aiInList(t: CallsText, terms: Ai | null | undefined): string {
  if (!terms || (!terms.ai_text && !hasRule(terms))) return t.aiNotKnown;
  return !terms.ai_text && terms.ai_notice?.kind === "disclose" ? t.aiMustDisclose : aiAnswer(t, terms);
}

/** What an entry says about AI, in full, on its own page. */
export function aiAnswer(t: CallsText, { ai_text, ai_notice }: Pick<Terms, "ai_text" | "ai_notice">): string {
  if (ai_text) return t.aiText[ai_text];
  if (ai_notice?.kind === "disclose") return t.aiDisclose[ai_notice.by];
  if (ai_notice?.kind === "silent") return t.aiSilent;
  if (ai_notice?.kind === "not_a_target") return t.aiNotATarget;
  if (ai_notice?.kind === "writing") return t.aiWriting[ai_notice.by];
  if (ai_notice?.kind === "unknown") return t.aiUnknown[ai_notice.by];
  return t.aiNoVerdict;
}

/** The fee in the closed card: the answer of the calls page, and why a venue comes later than its score: it needs a waiver, or matches part of the topics. */
export function feeLine(fee: Terms["fee"], wantsOpenAccess: boolean, later: { waiver: boolean; topics: boolean }, lang: Lang): string {
  const optional = wantsOpenAccess && fee.route === "subscription";
  const cost = !optional
    ? CALLS[lang].feeVerdict(fee)
    : lang === "en"
      ? `Open access: ${fee.open_access ?? "price unknown"}`
      : `開放近用：${fee.open_access ? zhMoney(fee.open_access) : "價格不明"}`;
  if (!later.waiver && !later.topics) return cost;
  if (lang === "en") {
    const why = [later.waiver && "you would need a waiver, an agreement or an exemption", later.topics && "it matches only part of your topics"];
    return `${cost}; listed later because ${why.filter(Boolean).join(", and because ")}`;
  }
  if (!later.waiver) return `${cost}；只符合部分主題，所以排在後面`;
  return `${cost}，要有減免、學校協議或豁免才付得起，${later.topics ? "也只符合部分主題，" : ""}所以排在後面`;
}
