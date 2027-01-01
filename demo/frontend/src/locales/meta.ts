/**
 * What each page is called, in each language: the <title>, the description,
 * the label in the navigation (a page without one is linked from the footer
 * only). Everything else about a page (path, which source
 * files it is built from, whether it is indexable) is language-neutral and
 * lives in site.ts.
 *
 * The Chinese text is a translation of the English; where they differ, the
 * English is the original. It carries the same claims and no stronger ones.
 */
import type { Lang } from "../i18n";

export type PageId = "home" | "about" | "ai" | "glossary" | "contribute" | "connect" | "privacy" | "status" | "notfound";

export interface PageText {
  title: string;
  description: string;
  navLabel?: string;
}

export const PAGE_TEXT: Record<Lang, Record<PageId, PageText>> = {
  en: {
    home: {
      title: "Journal Atlas: free journal finder that shows its evidence",
      description:
        "Not sure where to submit? Paste an abstract to get journal and conference candidates, each showing how well it is evidenced. Free, open source, no account.",
      navLabel: "Find a venue",
    },
    about: {
      title: "About Journal Atlas",
      description:
        "What Journal Atlas is, who maintains it, why it exists, and where to report a wrong entry.",
      navLabel: "About",
    },
    ai: {
      title: "How Journal Atlas is made, and what is AI",
      description:
        "Which parts of Journal Atlas are written by AI, which models run the demo, what no entry yet records, and what the project will not claim.",
      navLabel: "How it's made",
    },
    glossary: {
      title: "SSCI, ESCI, JCR vs Scimago quartiles and APC explained",
      description:
        "What SSCI, SCIE, ESCI and AHCI cover, why a JCR Q1 and a Scimago Q1 can differ, and what APC and diamond, gold and hybrid open access mean. Key rules link to sources.",
      navLabel: "Glossary",
    },
    contribute: {
      title: "Contribute to Journal Atlas: share what you know about a journal",
      description:
        "Correct an entry or share a submission or review experience, with no account: a short form, an AI interview, or GitHub. What open data means here and what happens after you send.",
      navLabel: "Contribute",
    },
    connect: {
      title: "Connect Claude or ChatGPT to Journal Atlas (MCP)",
      description:
        "Add one address to your own AI assistant and it can look up journals, conferences and open calls for papers here. No account, nothing to install, read-only.",
    },
    privacy: {
      title: "Privacy: what happens to the text you paste",
      description:
        "The text you paste is sent to a model provider to be read. This page says what is kept, what is not, and which third parties are involved.",
    },
    status: {
      title: "Status",
      description: "Live status of the Journal Atlas demo: API reachability, models, daily limits and corpus version.",
    },
    notfound: {
      title: "Page not found",
      description: "This address does not exist on Journal Atlas. Try the home page, the About page, or report a broken link.",
    },
  },
  "zh-Hant": {
    home: {
      title: "Journal Atlas：論文投稿期刊推薦，附上證據程度",
      description:
        "不知道論文該投哪本期刊？貼上摘要，取得期刊與研討會候選，每筆都標示證據程度。免費、開源、免註冊。",
      navLabel: "找投稿的地方",
    },
    about: {
      title: "關於 Journal Atlas",
      description: "Journal Atlas 是什麼、誰在維護、為什麼存在，以及發現資料有誤時該往哪裡回報。",
      navLabel: "關於",
    },
    ai: {
      title: "Journal Atlas 如何製作，哪些部分是 AI",
      description:
        "Journal Atlas 的哪些部分由 AI 撰寫、示範由哪些模型運行、目前還沒有哪些條目記錄第一手報告，以及本專案不會宣稱什麼。",
      navLabel: "如何製作",
    },
    glossary: {
      title: "SSCI、TSSCI、JCR 分區 Q1、APC 是什麼？投稿名詞解釋",
      description:
        "SSCI、ESCI、TSSCI 差在哪？JCR 的 Q1 和 Scimago 的 Q1 為什麼不一樣？APC、鑽石與金色開放近用是什麼意思？關鍵規則附原始出處。",
      navLabel: "名詞解釋",
    },
    contribute: {
      title: "參與 Journal Atlas：分享你對某本期刊的了解",
      description:
        "不需帳號就能修正條目，或分享投稿與審稿經驗：一份簡短表單、AI 訪談，或 GitHub。說明這裡的「開放資料」是什麼意思，以及送出之後會發生什麼。",
      navLabel: "參與貢獻",
    },
    connect: {
      title: "讓 Claude 或 ChatGPT 連到 Journal Atlas（MCP）",
      description: "把一個網址加進你自己的 AI 助理，它就能直接查這裡的期刊、研討會和開放中的徵稿。不用註冊、不用安裝，只能讀取。",
    },
    privacy: {
      title: "隱私：你貼上的文字會怎麼處理",
      description: "你貼上的文字會送到模型供應商閱讀。本頁說明哪些會被保留、哪些不會，以及涉及哪些第三方。",
    },
    status: {
      title: "狀態",
      description: "Journal Atlas 示範的即時狀態：API 是否可連線、模型、每日上限與語料版本。",
    },
    notfound: {
      title: "找不到頁面",
      description: "Journal Atlas 上沒有這個網址。請試試首頁、關於頁，或回報壞掉的連結。",
    },
  },
};

/** Alt text of each language's social-share image. */
export const OG_IMAGE_ALT: Record<Lang, string> = {
  en: "Journal Atlas: journal fit with the evidence shown",
  "zh-Hant": "Journal Atlas：附上證據程度的期刊適配建議",
};

/**
 * The cross-board page (/boards/), which prerender.js builds from the board
 * data (src/boards.tsx). Not in PageId: it is a generated page, not in PAGES.
 */
export const BOARDS_TEXT: Record<Lang, PageText> = {
  en: {
    title: "Editorial boards across journals: who sits on more than one",
    description:
      "Who sits on the editorial board of more than one journal covered by Journal Atlas, as each journal's own board page lists it, with the date it was read and how to ask for a correction or removal.",
  },
  "zh-Hant": {
    title: "跨刊編委：誰同時在多本期刊的編輯委員會",
    description:
      "Journal Atlas 收錄的期刊中，誰同時在不只一本期刊的編輯委員會。依各刊自己的編委頁面列出，附讀取日期，以及申請更正或移除的方式。",
  },
};

/** The list of open calls for papers (/calls/), also generated (src/calls-page.tsx). */
export const CALLS_TEXT: Record<Lang, PageText> = {
  en: {
    title: "Open special issues: fees, length limits, AI rules",
    description:
      "Special issues of journals that are still open, read on the journals' own pages, each with its fee, length limit and rule on AI-drafted text. Conferences and other calls follow.",
  },
  "zh-Hant": {
    title: "未截止的期刊特刊與徵稿：收費、字數上限、AI 規則",
    description: "還沒截止的期刊特刊，從期刊官方頁讀來，每筆附收不收費、字數上限、對 AI 寫稿怎麼規定，可以篩選。另有研討會和其他徵稿。",
  },
};
