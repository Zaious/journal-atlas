/**
 * The Chinese of an entry page's fixed parts: headings, field names, column
 * heads and a few values. The entry itself stays in English.
 *
 * One table for every entry, applied while the page is built (`localizeEntry`,
 * used by src/journals.tsx); the Markdown is not touched. Server-only: nothing
 * in the browser imports this file.
 *
 *   - A label with no Chinese here keeps its English; nothing is guessed. The
 *     build prints how much is covered and writes the rest to
 *     dist-ssr/untranslated-entry-labels.json.
 *   - A value is replaced only when it is the whole cell. A cell that says one
 *     word more, or holds a link, stays as written: what a venue says about
 *     fees, AI or length must not change its meaning here.
 *   - Words follow the calls page and the glossary (開放近用, 刊登費, 同儕審查,
 *     禁止公開期, AI 規定, 未載明).
 */
import type { Element, ElementContent, Root } from "hast";

/** Headings of the entry, by their English text. */
const HEADINGS: Record<string, string> = {
  Identity: "基本資料",
  Metrics: "指標",
  "Review Cycle Time": "審稿時程",
  "Publication Frequency": "出刊頻率",
  Policies: "規定",
  "Peer Review": "同儕審查",
  "AI Policy": "AI 規定",
  "Preprint Policy": "預印本規定",
  "Open Access": "開放近用",
  Format: "格式",
  "Subject Density": "主題分布",
  "Top Topics": "主要主題",
  "Top Topics (2021-2025)": "主要主題（2021–2025）",
  "Top Topics (2025–2026)": "主要主題（2025–2026）",
  "Top Topics (last 5 years)": "主要主題（近 5 年）",
  "Top Topics (all years OpenAlex holds)": "主要主題（OpenAlex 收錄的所有年份）",
  Orientation: "研究取向",
  "Soft Metadata": "軟性資訊（Soft Metadata）",
  "Epistemological & Political Leanings": "知識論與政治傾向",
  "Framing Requirements": "框架要求",
  "Methodological Preferences": "方法偏好",
  "Voice & Style": "語氣與文體",
  "Reviewer Pool Characteristics": "審稿人群",
  "Sensitive Topics": "敏感主題",
  "Practical Concerns": "實務考量",
  "Editorial Statements": "編輯的公開說法",
  "First-hand reports": "第一手報告",
  "AI-Research Notes (sources, blanks, and cross-language checks)": "AI 研究筆記（來源、留白與跨語言查核）",
  "AI-Research Notes (supplementary AI research, 2026-07-13)": "AI 研究筆記（補充研究，2026-07-13）",
  "AI-Research Notes (upgrade pass, 2026-11-23)": "AI 研究筆記（升級，2026-11-23）",
  "Conference Specifics": "研討會資訊",
  "Submission Cycle": "投稿週期",
  "Program Committee": "議程委員會",
  "Submission Format": "投稿格式",
  "Review Format": "審稿方式",
  "Conference Calendar (recent + upcoming)": "會議日程（近期與即將舉行）",
  "Strategic Notes": "投稿策略",
  "Hard Blockers": "硬性門檻",
  "Soft Tax": "調整成本（Soft Tax）",
  "Best Suited For": "適合的稿件",
  "Not Recommended For": "不建議的稿件",
  "Rejection Fallback Chain": "退稿後的備選",
  Changelog: "修改紀錄",
};

/** Names of table rows and of the bold words that open a line. */
const LABELS: Record<string, string> = {
  // Identity
  Abbreviation: "縮寫",
  "Venue type": "類型",
  Publisher: "出版社",
  "Editorial history": "編輯沿革",
  "ISSN (Print)": "ISSN（紙本）",
  "ISSN (Online)": "ISSN（線上）",
  "Series ID": "系列編號",
  Founded: "創刊年",
  URL: "網址",
  "Author / Submission Guidelines": "投稿須知",
  "Author Guidelines": "投稿須知",
  "Society / Association": "學會或協會",
  "Editorial Board Location": "編委會所在地",
  "Editorial-board geography": "編委地理分布",
  "Submission Languages": "投稿語言",
  "English Share of Research Articles": "研究論文中英文稿的比例",
  "Regional Indexes": "區域性索引",
  "Stated Regional Focus": "期刊自述的區域重點",
  "Stated scope": "期刊自述的收稿範圍",
  "Taking submissions now?": "目前收稿嗎？",
  "Other English title": "其他英文刊名",
  "Former title": "舊刊名",
  "OpenAlex ID": "OpenAlex 編號",
  "Other indexes": "其他索引",
  "Other lists": "其他名單",
  "Conference Rank": "研討會等級",
  // Metrics
  "Impact Factor": "影響係數（Impact Factor）",
  "Impact Factor (JCR)": "影響係數（JCR）",
  "5-Year IF": "五年影響係數",
  "h-index": "h-index",
  "i10-index": "i10-index",
  CiteScore: "CiteScore",
  "Total Works": "收錄文獻總數",
  "2-yr Mean Citedness (OpenAlex IF proxy)": "兩年平均被引（OpenAlex，近似影響係數）",
  "2-Year Mean Citedness (OpenAlex IF proxy)": "兩年平均被引（OpenAlex，近似影響係數）",
  "2-Year Mean Citedness": "兩年平均被引",
  "Quality-tier facts (not JCR/SJR quartile)": "各國名單等級（非 JCR／SJR 分區）",
  "Acceptance Rate": "接受率",
  "Desk Rejection Rate": "直接退稿率",
  "Quartile (by field)": "分區（依領域）",
  "Time to first decision": "到第一次審查結果的時間",
  "Time to first review": "到第一輪審稿意見的時間",
  "Time to acceptance (total)": "投稿到接受的時間（全程）",
  "Time to publication (after acceptance)": "接受後到刊出的時間",
  "Revision time": "修改時間",
  Schedule: "出刊方式",
  "Articles per year (approx.)": "每年文章數（約）",
  "Special issues?": "有特刊嗎？",
  // Policies
  Type: "審查方式",
  "Transferable / Cascade?": "可轉投其他期刊嗎？",
  "Reviewer reports published?": "公開審稿意見嗎？",
  "Typical R+R rounds": "通常修改幾輪",
  "Reviewer recommendations": "推薦審稿人",
  "Reviewer list size": "審稿人名單人數",
  "Review model": "審稿模式",
  "Has journal-specific AI policy?": "期刊有自己的 AI 規定嗎？",
  "Explicit permission gate?": "使用 AI 需要事先許可嗎？",
  "Leniency (1-5)": "寬鬆程度（1–5）",
  Summary: "摘要說明",
  "Source URL": "來源網址",
  "AI use": "AI 的使用",
  "Pre-submission": "投稿前",
  "Under review": "審稿中",
  "Post-acceptance (AAM)": "接受後（作者接受稿 AAM）",
  "Version of Record": "正式出版版本（VoR）",
  Model: "開放模式",
  "APC (if OA chosen)": "刊登費 APC（選開放近用時）",
  "Read & Publish agreements": "讀與發表協議",
  "Gold OA offered?": "提供金色開放近用嗎？",
  "Submission fee": "投稿費",
  "Subscription submission cost": "走訂閱路線的投稿費用",
  "Page charge": "版面費",
  "Over-length page charge": "超頁費",
  "Optional page charge": "自由繳付的版面費",
  "Colour in print": "紙本彩色印刷",
  "Waiver / Discount": "減免或折扣",
  "Waiver mechanism": "減免方式",
  "Open access and cost": "開放近用與費用",
  "Fees and OA": "費用與開放近用",
  // Format
  "Where accepted papers appear": "錄取的論文登在哪裡",
  "Article types accepted": "收稿類型",
  "Article types not taken": "不收的類型",
  "Word limit": "字數上限",
  "Word limit negotiability": "字數上限有沒有彈性",
  "Abstract limit": "摘要上限",
  "Abstract and keywords": "摘要與關鍵詞",
  "Reference limit": "參考文獻上限",
  "Figure/Table limits": "圖表上限",
  "Supplementary material": "補充材料",
  "Style / submission format": "文體與投稿格式",
  Style: "文體",
  "Anonymized files": "匿名稿件",
  Highlights: "重點摘要（Highlights）",
  "Data, materials and code": "資料、材料與程式碼",
  "Data and preregistration": "資料與預先註冊",
  Preregistration: "預先註冊",
  "Pre-registration": "預先註冊",
  "Trial and review registration": "試驗與回顧研究的註冊",
  "Reporting rules": "報告規範",
  "Originality screening": "原創性檢查",
  "Prior and parallel publication": "先前發表與一稿多投",
  "Competing interests": "利益衝突",
  "Conflicts of interest": "利益衝突",
  "Funding and permissions": "經費與授權",
  "Submission limits": "投稿數量限制",
  "Submission windows": "收稿期間",
  "Short papers": "短論文",
  "Book reviews": "書評",
  "Registered reports": "註冊報告",
  Appeals: "申訴",
  "After acceptance": "接受之後",
  // Orientation and soft metadata
  "Empirical vs. Theoretical": "實證或理論",
  "Quantitative vs. Qualitative": "量化或質性",
  "Cross-disciplinary openness": "對跨領域的開放程度",
  "Cross-cultural friendliness": "對跨文化研究的友善程度",
  "Non-Western epistemology openness": "對非西方知識論的開放程度",
  "Diversity topic receptiveness": "對多元議題的接受程度",
  "Dominant theoretical tradition": "主要理論傳統",
  "Dominant tradition": "主要傳統",
  "Reviewer competence variance": "審稿人專業程度的落差",
  "Quantitative mindset bias on qualitative work?": "會用量化標準看質性研究嗎？",
  "Discourse community signals (editorial board)": "學術社群線索（編委會）",
  "Discourse community signals (author side)": "學術社群線索（作者）",
  "Discourse community signals (author side and editorial board)": "學術社群線索（作者與編委會）",
  "Authorship pattern": "作者組成",
  "First-person voice acceptance (0-5)": "接受第一人稱的程度（0–5）",
  "Expected density": "預期的使用密度",
  "Writing style notes": "文體說明",
  "Mandatory framing?": "有強制的框架嗎？",
  "If yes, what kind?": "是哪一種？",
  "Consequences of ignoring it": "不照做的後果",
  "Quantitative experimental": "量化實驗",
  "Qualitative interviews": "質性訪談",
  Autoethnography: "自我民族誌",
  "Theoretical / Conceptual": "理論／概念",
  "Theoretical / conceptual": "理論／概念",
  "Mixed methods": "混合方法",
  "Meta-analysis": "統合分析",
  "Meta-analysis / systematic review": "統合分析／系統性回顧",
  "Case study": "個案研究",
  "Survey / questionnaire": "問卷調查",
  Ethnography: "民族誌",
  "Ethnography / fieldwork": "民族誌／田野調查",
  "Discourse analysis": "論述分析",
  "Content analysis": "內容分析",
  "Quantitative / statistical": "量化／統計",
  "Computational modeling": "計算建模",
  "Systematic / scoping / literature review": "系統性／範域／文獻回顧",
  "Systematic / literature review": "系統性／文獻回顧",
  Replication: "重複研究",
  "Replication studies": "重複研究",
  "Longitudinal designs": "縱貫研究",
  "BDSM / Kink": "BDSM／Kink",
  "Drug use": "藥物使用",
  "Sex work": "性工作",
  "Suicide / Self-harm": "自殺／自傷",
  "Political extremism": "政治極端主義",
  "Other: _______": "其他：_______",
  Religion: "宗教",
  "Religion / theology": "宗教／神學",
  "Sexual and gender minorities": "性與性別少數",
  "LGBTQ / Gender": "LGBTQ／性別",
  "AI and technology": "AI 與科技",
  "AI and large language models": "AI 與大型語言模型",
  "AI ethics / Surveillance": "AI 倫理／監控",
  "AI and algorithms": "AI 與演算法",
  "Gender and feminism": "性別與女性主義",
  Gender: "性別",
  "Gender / sexuality": "性別／性",
  "Gender and sexuality": "性別與性",
  "Decolonial / Indigenous": "去殖民／原住民族",
  "Race and ethnicity": "種族與族裔",
  "Race and racism": "種族與種族主義",
  "Race / racism": "種族／種族主義",
  "Accessibility / Disability": "無障礙／身心障礙",
  Disability: "身心障礙",
  "Children / Vulnerable populations": "兒童／易受傷害族群",
  "Mental health / Suicide": "心理健康／自殺",
  "Mental health": "心理健康",
  "Sex tech / Intimate computing": "性科技／親密運算",
  "BDSM / Sex tech": "BDSM／性科技",
  "COVID-19": "COVID-19",
  Climate: "氣候",
  "Climate and environment": "氣候與環境",
  "Climate and sustainability": "氣候與永續",
  Misinformation: "錯誤資訊",
  Migration: "移民",
  "Political conflict": "政治衝突",
  "Privacy and surveillance": "隱私與監控",
  "IRB requirement strictness": "倫理審查（IRB）要求",
  "Single-author acceptance": "接受單一作者",
  "Independent scholar friendliness": "對獨立學者的友善程度",
  "Data transparency requirement": "資料透明要求",
  "OPSEC compatibility": "能否保護敏感資料（OPSEC）",
  "Human-subjects work": "人類參與者研究",
  "Stated by the journal": "期刊自述",
  "signal_quality (0-5)": "證據強度（signal_quality，0–5）",
  "signal_quality (0-4)": "證據強度（signal_quality，0–4）",
  // Conferences
  "Submission deadline pattern": "截止日規律",
  "Acceptance rate (recent year)": "接受率（近年）",
  "Notification timeline": "通知時程",
  "Camera-ready deadline": "定稿截止日",
  "Rebuttal allowed?": "可以回覆審稿意見嗎？",
  "PC Structure": "議程委員會架構",
  "Track / Subcommittee structure": "分軌與分組",
  "Reviewer count per paper": "每篇審稿人數",
  "Meta-review process": "綜合審查（meta-review）流程",
  "Page limit (submission)": "頁數上限（投稿）",
  "Page limit (camera-ready)": "頁數上限（定稿）",
  "Format requirements": "格式要求",
  "Code / data sharing requirement": "程式碼與資料公開要求",
  "Anonymous submission": "匿名投稿",
  Anonymization: "匿名方式",
  Anonymisation: "匿名方式",
  "Author response (rebuttal)": "作者回覆（rebuttal）",
  "Discussion phase": "審稿人討論",
  "Re-submission policy": "重新投稿的規定",
  "Multiple rounds": "幾輪審稿",
  "Archival status": "算不算正式出版",
  "Dual submission": "一稿多投",
  "Author registration duty": "作者註冊義務",
  "Attendance rule": "出席規定",
  "Submission limit per author": "每位作者的投稿上限",
  "Reviewing duty for authors": "作者的審稿義務",
  // About this entry, notes
  "Last verified": "最後查證",
  Maintainer: "維護者",
  "Evidence basis": "證據依據",
  "Metrics refreshed": "指標更新",
  "Auto-populated from": "自動帶入的來源",
  "Publication status": "出版狀態",
  "Reverse direction": "反過來看",
};

/** Heads of table columns. */
const COLUMNS: Record<string, string> = {
  Field: "欄位",
  Value: "內容",
  Metric: "指標",
  Date: "日期",
  Stage: "階段",
  "Typical Time": "通常需時",
  Notes: "備註",
  Aspect: "項目",
  Detail: "說明",
  "Allowed?": "可以嗎？",
  Topic: "主題",
  "Article Count": "文章數",
  "Article Count (2021–2025)": "文章數（2021–2025）",
  "Articles 2021–2025": "2021–2025 文章數",
  "Articles 2025–2026": "2025–2026 文章數",
  "Articles 2022–2025": "2022–2025 文章數",
  "Share of papers": "論文占比",
  Dimension: "面向",
  Assessment: "評估",
  Method: "方法",
  "Receptiveness (0-5)": "接受程度（0–5）",
  Receptiveness: "接受程度",
  Evidence: "證據",
  "Topic Category": "主題類別",
  Concern: "考量",
  Rank: "順位",
  Journal: "期刊",
  "Why this fallback works": "為什麼適合當備選",
  Change: "修改內容",
  By: "修改者",
  Year: "年份",
  "Submission deadline": "投稿截止日",
  Notification: "通知日",
  "Conference dates": "會議日期",
  Location: "地點",
  "Who (role)": "發言者（職務）",
  Type: "類型",
  "What it says (restated)": "說了什麼（重述）",
  "Source (URL, read date)": "來源（網址、讀取日）",
  Status: "狀態",
};

/** Whole-cell values, compared without regard to case. */
const VALUES: Record<string, string> = {
  "(pending)": "待查",
  "(n/a)": "不適用",
  "(n/a — conferences)": "不適用（研討會）",
  "(n/a — conference proceedings)": "不適用（會議論文集）",
  "(see note above)": "見上方說明",
  "(none stated)": "未載明",
  "(not stated)": "未載明",
  "not stated": "未載明",
  "not stated on the pages read": "讀過的頁面未載明",
  "not stated on the guidelines page": "投稿須知未載明",
  "not stated (jcr is paywalled)": "未載明（JCR 需付費）",
  "not stated (jcr is subscription-only)": "未載明（JCR 需付費）",
  "(not stated: jcr is subscription-only)": "未載明（JCR 需付費）",
  "not stated (scopus not read)": "未載明（未讀取 Scopus）",
  "not stated (sjr not read)": "未載明（未讀取 SJR）",
  "not found": "查無",
  "no figure found": "查無數字",
  blank: "留白",
  "blank. no source found": "留白，查無來源",
  "blank. no source": "留白，沒有來源",
  "blank. no source read": "留白，沒有讀取來源",
  "blank. not read": "留白，未讀取",
  "blank. no figure found": "留白，查無數字",
  yes: "是",
  no: "否",
  conditional: "有條件",
  low: "低",
  medium: "中",
  high: "高",
  present: "有",
  "present, small": "有，少量",
  rare: "少見",
  "not observed": "未見",
  "not seen": "未見",
  untested: "未測試",
  journal: "期刊",
  conference: "研討會",
  "proceedings-journal": "會議論文集期刊",
  english: "英文",
  chinese: "中文",
  international: "國際",
  subscription: "訂閱",
  hybrid: "混合型",
  "full oa": "全開放",
  "single-blind": "單盲",
  "double-blind": "雙盲",
  "triple-blind": "三盲",
  allowed: "允許",
  accepted: "接受",
  optional: "可選",
  encouraged: "鼓勵",
  "yes, no embargo": "是，沒有禁止公開期",
  "yes, with embargo": "是，有禁止公開期",
  "no, unless open access": "否，除非開放近用",
  "after an embargo": "禁止公開期過後",
  "after 12 months": "12 個月後",
  "after 18 months": "18 個月後",
  "after 24 months": "24 個月後",
  "embargo: (pending)": "禁止公開期：待查",
  "embargo: 12 months": "禁止公開期：12 個月",
  "embargo: 24 months": "禁止公開期：24 個月",
  "single decision": "一次決定",
  "see subject density": "見「主題分布」",
  current: "現行",
  "older (5+ years)": "較舊（五年以上）",
  editorial: "社論",
  interview: "訪談",
  guidelines: "投稿須知",
};

/** The facts at the top of a page (site_manifest.py KEY_FACTS). */
export const FACT_LABELS: Record<string, string> = {
  "Submission languages": "投稿語言",
  "Articles in English": "英文稿的比例",
  "Peer review": "同儕審查",
  Review: "審稿方式",
  "Word limit": "字數上限",
  "Page limit": "頁數上限",
  Abstract: "摘要",
  "Access model": "開放模式",
  "Submission fee": "投稿費",
  APC: "刊登費（APC）",
  "First decision": "第一次審查結果",
  "Time to acceptance": "投稿到接受的時間",
  "Acceptance rate": "接受率",
  "Desk rejection": "直接退稿率",
  Deadlines: "截止日",
  Rebuttal: "回覆審稿意見",
  "AI policy": "AI 規定",
  "First-hand reports": "第一手報告",
};

/** Submission languages, as the entries name them. */
const LANGUAGES: Record<string, string> = {
  English: "英文",
  Chinese: "中文",
  "Chinese (Traditional)": "中文（繁體）",
  "Chinese (Simplified)": "中文（簡體）",
  French: "法文",
  German: "德文",
  Italian: "義大利文",
  Portuguese: "葡萄牙文",
  Spanish: "西班牙文",
  Dutch: "荷蘭文",
  Japanese: "日文",
  Korean: "韓文",
};
export const languageZh = (name: string): string => LANGUAGES[name] ?? name;

/** A value that is nothing but a fixed one, in Chinese; otherwise null. */
export const valueZh = (value: string): string | null => VALUES[value.trim().toLowerCase()] ?? null;

/** Rows of these tables are named fields even without bold type; other first columns hold topics, dates or ranks. */
const FIELD_TABLES = new Set(["Field", "Metric", "Aspect", "Dimension", "Concern", "Stage", "Method", "Topic Category"]);

export interface Tally {
  known: number;
  unknown: Map<string, number>;
}
export type Report = Record<"labels" | "headings" | "columns", Tally>;
export const newReport = (): Report => ({
  labels: { known: 0, unknown: new Map() },
  headings: { known: 0, unknown: new Map() },
  columns: { known: 0, unknown: new Map() },
});

const textOf = (n: ElementContent | Root): string =>
  n.type === "text" ? n.value : "children" in n ? n.children.map((c) => textOf(c as ElementContent)).join("") : "";
const isEl = (n: unknown, ...names: string[]): n is Element =>
  (n as Element)?.type === "element" && names.includes((n as Element).tagName);
const hasLink = (n: ElementContent): boolean => n.type === "element" && (["a", "code"].includes(n.tagName) || n.children.some(hasLink));

function setZh(el: Element, text: string) {
  el.properties = { ...el.properties, lang: "zh-Hant" };
  el.children = [{ type: "text", value: text }];
}

/**
 * A rehype plugin: put the Chinese in place of the fixed parts of one entry.
 * A heading keeps its English text in `data-en`, from which its id is made, so
 * that a link to a section works on the page of either language.
 */
export function localizeEntry(report: Report) {
  const look = (kind: keyof Report, table: Record<string, string>, text: string): string | null => {
    const zh = Object.hasOwn(table, text) ? table[text] : null;
    if (zh !== null) report[kind].known++;
    else report[kind].unknown.set(text, (report[kind].unknown.get(text) ?? 0) + 1);
    return zh;
  };

  function table(el: Element) {
    const rows: Element[] = [];
    const collect = (n: Element) => n.children.forEach((c) => (isEl(c, "tr") ? rows.push(c) : isEl(c, "thead", "tbody") && collect(c)));
    collect(el);
    const cells = (row: Element) => row.children.filter((c): c is Element => isEl(c, "th", "td"));
    const [head, ...body] = rows;
    if (!head) return;
    const first = textOf(cells(head)[0]).trim();
    for (const th of cells(head)) {
      const text = textOf(th).trim();
      const zh = text && look("columns", COLUMNS, text);
      if (zh) setZh(th, zh);
    }
    for (const row of body) {
      cells(row).forEach((td, i) => {
        const text = textOf(td).trim();
        if (!text || hasLink(td)) return;
        const inner = td.children.filter((c) => c.type !== "text" || c.value.trim());
        const bold = inner.length === 1 && isEl(inner[0], "strong");
        if (i === 0) {
          if (!bold && !FIELD_TABLES.has(first)) return;
          const zh = look("labels", LABELS, text);
          if (zh) setZh(bold ? (inner[0] as Element) : td, zh);
        } else {
          const zh = valueZh(text);
          if (zh) setZh(td, zh);
        }
      });
    }
  }

  /** "**Label**: value" lines: the label, and the value when it is a fixed one. */
  function line(el: Element) {
    el.children.forEach((c, i) => {
      if (!isEl(c, "strong")) return;
      const before = el.children[i - 1];
      if (before && !(isEl(before, "br") || (before.type === "text" && /(^|\n)\s*$/.test(before.value)))) return;
      const text = textOf(c).trim();
      const name = text.replace(/:$/, "");
      if (!Object.hasOwn(LABELS, name)) return;
      const rest = el.children.slice(i + 1);
      setZh(c, LABELS[name] + (name === text ? "" : "："));
      const value = rest.map(textOf).join("");
      const zh = !rest.some(hasLink) && valueZh(value.replace(/^\s*:/, ""));
      if (zh) {
        const span: Element = { type: "element", tagName: "span", properties: {}, children: [] };
        setZh(span, `：${zh}`);
        el.children.splice(i + 1, rest.length, span);
      }
    });
    const whole = !hasLink(el) && valueZh(textOf(el));
    if (whole) setZh(el, whole);
  }

  const walk = (n: Root | Element) => {
    for (const c of n.children) {
      if (c.type !== "element") continue;
      if (/^h[1-6]$/.test(c.tagName)) {
        const text = textOf(c).trim();
        const zh = look("headings", HEADINGS, text);
        if (zh) {
          setZh(c, zh);
          c.properties.dataEn = text;
        }
      } else if (c.tagName === "table") table(c);
      else {
        if (c.tagName === "p" || c.tagName === "li") line(c);
        walk(c);
      }
    }
  };
  return () => walk;
}
