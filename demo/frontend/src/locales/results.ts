/**
 * Words for what a search returns: how the paper was read, what was left out,
 * and what went wrong. The API sends keys and codes
 * (demo/backend/main.py); the page's language decides the words. An unknown
 * key or code falls back to the server's own English text, or to nothing.
 */
import type { Lang } from "../i18n";

/** An error as the page holds it: the server's text plus its code, if any. */
export interface Failure {
  code: string | null;
  message: string | null;
  /** Minutes until a rate limit lets this visitor search again. */
  retry?: number | null;
}

export interface Budget {
  amount: number;
  currency: string | null;
  usd: number | null;
  rate_date?: string | null;
}

/** What was set on the page after a first result; the API's `conditions`. */
export interface Conditions {
  /** As shown, with the visitor's changes; null leaves them to a new reading of the text. */
  topics: string[] | null;
  methodology: string | null;
  method_as_written: string | null;
  budget_usd: number | null;
  word_count: number | null;
  character_count: number | null;
  irb: boolean | null;
}

export interface Applied {
  key: string;
  value: unknown;
}

const LABELS: Record<Lang, Record<string, string>> = {
  en: {
    fields: "Fields",
    venue_type: "Venue type",
    word_count: "Length",
    character_count: "Length",
    budget: "Fee budget",
    oa_required: "Open access required",
    ai_usage: "AI use",
    irb: "Ethics approval",
    preprint: "Preprint",
    timeline: "Timing",
    languages: "Manuscript language",
    multilingual_venues: "Venues taking several languages",
  },
  "zh-Hant": {
    fields: "領域",
    venue_type: "發表類型",
    word_count: "篇幅",
    character_count: "篇幅",
    budget: "刊登費預算",
    oa_required: "一定要開放近用",
    ai_usage: "使用 AI",
    irb: "倫理審查",
    preprint: "預印本",
    timeline: "時程",
    languages: "稿件語言",
    multilingual_venues: "收多種語言的期刊",
  },
};

const VALUES: Record<Lang, Record<string, string>> = {
  en: {
    journals: "journals only",
    conferences: "conferences only",
    either: "journals and conferences",
    include: "included",
    last: "listed last",
    exclude: "left out",
    fast: "a fast decision",
    normal: "no hurry stated",
    none: "none",
    editing: "for editing only",
    drafting: "to write some of the text",
  },
  "zh-Hant": {
    journals: "只要期刊",
    conferences: "只要研討會",
    either: "期刊與研討會都可以",
    include: "列入",
    last: "排在最後",
    exclude: "排除",
    fast: "希望盡快有結果",
    normal: "沒有特別趕",
    none: "沒有",
    editing: "只用來潤飾文字",
    drafting: "寫了部分內文",
    flexible: "時間有彈性",
    English: "英文",
    Chinese: "中文",
    Japanese: "日文",
    Korean: "韓文",
    German: "德文",
    French: "法文",
    Spanish: "西班牙文",
  },
};

function budgetText(b: Budget, lang: Lang): string {
  const n = b.amount.toLocaleString("en-US");
  if (b.amount === 0) return lang === "en" ? "none" : "沒有";
  if (!b.currency || b.usd === null)
    return lang === "en" ? `${n} (currency not known, so not applied)` : `${n}（看不出幣別，沒有套用）`;
  if (b.currency === "USD") return `US$${n}`;
  const usd = `US$${b.usd.toLocaleString("en-US")}`;
  return lang === "en"
    ? `${b.currency} ${n}, about ${usd}${b.rate_date ? ` (rate of ${b.rate_date})` : ""}`
    : `${b.currency} ${n}，約 ${usd}${b.rate_date ? `（${b.rate_date} 匯率）` : ""}`;
}

/** "Fee budget: none", or null for a key or value this page has no words for. */
export function appliedLine({ key, value }: Applied, lang: Lang): { label: string; text: string } | null {
  const label = LABELS[lang][key];
  if (!label || value === null || value === undefined) return null;
  const word = (v: unknown) => VALUES[lang][String(v)] ?? String(v);
  const sep = lang === "en" ? ", " : "、";
  if (key === "budget") return typeof value === "object" ? { label, text: budgetText(value as Budget, lang) } : null;
  if (key === "word_count") return { label, text: `${Number(value).toLocaleString("en-US")} ${lang === "en" ? "words" : "個英文字詞"}` };
  if (key === "character_count")
    return { label, text: `${Number(value).toLocaleString("en-US")} ${lang === "en" ? "Chinese characters" : "字"}` };
  if (typeof value === "boolean") return { label, text: lang === "en" ? (value ? "yes" : "no") : value ? "是" : "否" };
  if (Array.isArray(value)) return value.length ? { label, text: value.map(word).join(sep) } : null;
  return { label, text: word(value) };
}

const REASONS: Record<Lang, Record<string, string>> = {
  en: {
    ceased: "no longer published",
    closed: "not open to submissions",
    fee: "over your fee budget",
    length: "your paper is too long",
    ai: "their AI rules",
    ethics: "they require ethics approval",
    venue_type: "not the type of venue you asked for",
    preprint: "their preprint rules",
    other: "other rules",
  },
  "zh-Hant": {
    ceased: "已停刊",
    closed: "目前不收投稿",
    fee: "超出你的刊登費預算",
    length: "稿件超過篇幅上限",
    ai: "AI 使用規定",
    ethics: "要求倫理審查",
    venue_type: "不是你要的發表類型",
    preprint: "預印本規定",
    other: "其他規定",
  },
};

/** How many venues each rule removed. Language has its own, longer line. */
export function ruledOutLine(leftOut: { reason: string; count: number }[], lang: Lang): string | null {
  const parts = leftOut
    .filter((r) => r.count > 0 && REASONS[lang][r.reason])
    .map((r) => (lang === "en" ? `${r.count} (${REASONS.en[r.reason]})` : `${REASONS["zh-Hant"][r.reason]} ${r.count} 個`));
  if (!parts.length) return null;
  return lang === "en" ? `Ruled out before ranking: ${parts.join(", ")}.` : `排名前先排除：${parts.join("、")}。`;
}

/** Shown only on the Chinese page; the English one prints the server's text. */
const UNSTATED_ZH: Record<string, string> = {
  budget: "沒有提到刊登費預算，所以沒有因費用排除任何期刊。如果付不出刊登費，請寫明，名單會差很多。",
  irb: "沒有提到倫理審查，所以沒有因此排除任何期刊。如果研究涉及人類參與者而沒有審查核可，請寫明。",
  word_count: "沒有提到篇幅，所以沒有因長度排除任何期刊。",
  character_count: "沒有提到篇幅，所以沒有因長度排除任何期刊。",
  venue_type: "沒有提到發表類型，所以期刊和研討會都找。如果不考慮研討會，請寫「只要期刊」。",
};

export function unstatedText(text: string, key: string | undefined, lang: Lang): string {
  return lang === "zh-Hant" && key && UNSTATED_ZH[key] ? UNSTATED_ZH[key] : text;
}

const WARNINGS_ZH: Record<string, string> = {
  not_taken: "這本期刊的官方說明寫明不收這個題目，所以排在其他同主題期刊的後面。如果只佔你論文的一小部分，請先看它的收稿範圍。",
  dormant: "可能已停止運作：找不到近期出刊。準備投稿前，請先向期刊確認是否還收稿。",
  fee_unread: "開放近用期刊，但這個條目沒有可比對的刊登費金額。請到期刊網站確認。",
  fee_other_currency: "刊登費以其他幣別標示，沒有和你的預算比對。請到期刊網站確認。",
  fee_agreement: "開放近用費超出你的預算，但如果學校和出版社有協議，或你符合減免資格，可能不用付。請先問圖書館。",
  fee_highest: "最高的收費超出你的預算，請確認你適用哪一種。",
  fee_not_compared: "它的收費沒辦法和你的預算比對。",
  length: "請先核對篇幅上限：你的稿件可能超過，或單位不同，無法比對。",
  ethics: "這本期刊對倫理審查要求嚴格，請先確認你的研究符合規定。",
  ai_disclosure: "這本期刊對使用 AI 有揭露或限制規定，請先看過。",
  preprint: "這本期刊對預印本有限制，請先看過。",
};

export function warningText(w: { code: string; text: string }, lang: Lang): string {
  if (lang === "en") return w.text;
  const until = w.code === "paused" && w.text.match(/[0-9]{4}-[0-9]{2}-[0-9]{2}/);
  return until ? `目前暫停收稿，${until[0]} 重新開放。` : (WARNINGS_ZH[w.code] ?? w.text);
}

/** What to know before trusting the order of a list (demo/backend/explain.py). */
export interface RankingNote {
  code: string;
  text: string;
  topics?: string[];
  venues?: string[];
  languages?: string[];
  count?: number;
  of?: number;
}

export function rankingNote(note: RankingNote, lang: Lang): string {
  if (lang === "en") return note.text;
  const { count, of } = note;
  const topics = (note.topics ?? []).map((t) => `「${t}」`).join("、");
  switch (note.code) {
    case "not_taken": return `官方寫明不收這個題目，所以往後排：${(note.venues ?? []).join("、")}。`;
    case "no_topic": return "描述裡看不出研究主題，所以這個順序和合不合適無關。請補上主題再搜尋。";
    case "unmatched": return `這裡沒有期刊或研討會列出${topics}，所以沒有計入。請換個說法。`;
    case "not_covered": return `這裡常刊${topics}的期刊和研討會很少。以下當作線索，也請到別處找。`;
    case "limits": return `常刊這個主題的 ${of} 個期刊和研討會，有 ${count} 個被你的條件排除。放寬條件就會出現。`;
    case "narrow": return `第一名只符合你 ${of} 個主題中的 ${count} 個。符合較多的有：${(note.venues ?? []).join("、")}。`;
    case "few_on_topic": return `這裡很少有期刊或研討會常刊${topics}，所以順序主要看其他主題。`;
    case "general": return `${topics}太廣，分不出差別。請把主題寫得更具體。`;
    case "language": return `其中 ${count} 個還沒有人確認收不收${(note.languages ?? []).map((name) => LANGUAGES_ZH[name] ?? name).join("或")}稿件，請先看官網。`;
    default: return note.text;
  }
}
const LANGUAGES_ZH: Record<string, string> = { Chinese: "中文", "Traditional Chinese": "繁體中文", "Simplified Chinese": "簡體中文", Japanese: "日文", Korean: "韓文", French: "法文", German: "德文", Spanish: "西班牙文", Portuguese: "葡萄牙文", Italian: "義大利文", Russian: "俄文" };

const FAILURES: Record<Lang, Record<string, string>> = {
  en: {
    network: "The page could not reach the server. Check your connection and try again. Your text is still in the box.",
    cut_off: "The answer was cut off before it was finished. What arrived is below; search again for the whole answer.",
    empty: "The language model returned no answer. Please search again.",
  },
  "zh-Hant": {
    network: "連不上伺服器。請檢查網路後再試一次。你的文字還在輸入框裡。",
    cut_off: "回答還沒寫完就中斷了。已收到的部分在下方；要完整回答，請再搜尋一次。",
    empty: "語言模型沒有回傳內容，請再搜尋一次。",
    quota: "這個示範目前用完了語言模型的額度。請晚點再試，或安裝 skill，用你自己的帳號執行，沒有次數限制。",
    config: "這個示範的語言模型設定出了問題，不是你的操作造成的。安裝 skill 可以在本機使用同一份知識庫。",
    overloaded: "語言模型供應商目前過載，請過幾分鐘再試。",
    timeout: "語言模型回應太慢，通常再試一次就好。",
    unavailable: "這個示範目前無法使用語言模型，請晚點再試。",
    no_candidates: "沒有任何期刊通過你的條件。試著放寬預算或篇幅。",
    no_topic: "知識庫裡沒有符合你的條件、又刊過這個主題的期刊或研討會。試著換成更廣或相近的主題。",
    internal: "處理時發生錯誤，請再試一次。如果一直發生，請回報發生的時間和這段訊息，不要附上你的論文內容。",
    too_long: "內容太長了，請刪減後再送出。",
    too_large: "內容太長了，請刪減後再送出。",
    invalid: "送出的內容格式不對，請重新整理頁面後再試。",
    rate_hour: "你這個小時的搜尋次數已用完。",
    rate_day: "你今天的搜尋次數已用完，明天會恢復。",
    global_day: "這個示範今天的總次數已用完，明天會恢復。",
    budget_month: "本月的免費搜尋已用完，下個月 1 日重新計算。",
    budget_day: "今天的免費搜尋已用完，臺灣時間早上 8 點恢復。",
  },
};

export function failureText(f: Failure, lang: Lang): string {
  const own = f.code ? FAILURES[lang][f.code] : undefined;
  const text = own ?? f.message ?? FAILURES[lang].network;
  if (lang === "zh-Hant" && own && f.retry && f.code === "rate_hour") return `${text}約 ${f.retry} 分鐘後可以再搜尋。`;
  return text;
}

interface ResultsText {
  region: string;
  readEntry: string;
  newTab: string;
  dormant: string;
  paused: string;
  appliedNote: string;
  loadFailed: string;
  journals: string;
  conferences: string;
  noConference: string;
  limits: {
    heading: string;
    topics: string;
    removeTopic: (name: string) => string;
    addTopic: string;
    addTopicHint: string;
    add: string;
    topicsFull: (n: number) => string;
    notApplied: (names: string[]) => string;
    names: Record<string, string>;
    budget: string;
    length: string;
    unit: string;
    words: string;
    characters: string;
    irb: string;
    irbUnsaid: string;
    irbYes: string;
    irbNo: string;
    update: string;
    note: string;
  };
}

export const RESULTS: Record<Lang, ResultsText> = {
  en: {
    region: "Search results",
    readEntry: "Read the full entry",
    newTab: "opens in a new tab",
    dormant: "May be dormant",
    paused: "Paused",
    appliedNote: "Something wrong here? Correct the topics and limits below, and anything else in your description.",
    journals: "Journals",
    conferences: "Conferences",
    noConference: "No conference in the knowledge base matches this direction, so none is listed.",
    limits: {
      heading: "Correct the topics and limits",
      topics: "Topics the list is ranked by",
      removeTopic: (name) => `Remove ${name}`,
      addTopic: "Add a topic",
      addTopicHint: "In English. Names suggested as you type are the ones journals are filed under.",
      add: "Add",
      topicsFull: (n) => `At most ${n} topics. Remove one to add another.`,
      notApplied: (names) => `Not known, so nothing was ruled out on: ${names.join(", ")}. Fill in what you know.`,
      names: { budget: "fees", word_count: "length", irb: "ethics approval" },
      budget: "Most you can pay in fees (US$; 0 if nothing)",
      length: "Length",
      unit: "Length is counted in",
      words: "words",
      characters: "Chinese characters",
      irb: "Ethics approval",
      irbUnsaid: "Not needed, or not sure",
      irbYes: "Approved",
      irbNo: "Human participants, no approval",
      update: "Update results",
      note: "Updating searches again and counts as one search.",
    },
    loadFailed: "Part of the page did not load. Reload the page and search again; copy your text first.",
  },
  "zh-Hant": {
    region: "搜尋結果",
    readEntry: "看完整條目",
    newTab: "在新分頁開啟",
    dormant: "可能已停止運作",
    paused: "暫停收稿",
    appliedNote: "有讀錯的地方？主題和條件可以在下面改，其他的請在描述中改正後再搜尋一次。",
    journals: "期刊",
    conferences: "研討會",
    noConference: "知識庫裡沒有研討會對得上這個方向，所以沒有列出。",
    limits: {
      heading: "修正主題和條件",
      topics: "名單依這些主題排序",
      removeTopic: (name) => `移除 ${name}`,
      addTopic: "加上一個主題",
      addTopicHint: "請用英文。輸入時出現的建議，是期刊歸類用的主題名稱。",
      add: "加上",
      topicsFull: (n) => `最多 ${n} 個主題，要加新的請先移除一個。`,
      notApplied: (names) => `還不知道${names.join("、")}，所以沒有因此排除任何期刊。知道的可以補上。`,
      names: { budget: "刊登費預算", word_count: "篇幅", irb: "倫理審查" },
      budget: "刊登費最多付多少（美元；付不出就填 0）",
      length: "篇幅",
      unit: "篇幅的單位",
      words: "英文字數",
      characters: "中文字數",
      irb: "倫理審查",
      irbUnsaid: "不需要，或還不確定",
      irbYes: "已通過",
      irbNo: "有人類參與者，但沒有審查核可",
      update: "更新結果",
      note: "更新會重新搜尋，算一次搜尋。",
    },
    loadFailed: "頁面有一部分沒有載入。請先複製你的文字，重新整理頁面後再搜尋。",
  },
};
