import type { Lang } from "../i18n";

/**
 * The form's words, loaded with the form in its own chunk (see pages/Contribute.tsx). The page's prose is in contributeProse.tsx, which only the build reads
 * (see prerendered.ts), so it costs the bundle nothing. English is the original;
 * the Chinese carries the same claims.
 */
export type Kind = "experience" | "correction" | "new_venue" | "other";

export interface ContributeText {
  formIntro: string;
  kindLegend: string;
  kinds: Record<Kind, string>;
  venue: string;
  venueHint: string;
  message: string;
  messageHint: Record<Kind, string>;
  /** In place of messageHint.other when the form was opened from a list of calls. */
  callHint: string;
  evidence: string;
  evidenceHint: string;
  contact: string;
  contactHint: string;
  optional: string;
  consent: string;
  /** Optional, and shown for an experience only. */
  researchConsent: string;
  trap: string;
  submit: string;
  sending: string;
  counter: (n: number, max: number) => string;
  needVenue: string;
  needMessage: string;
  needConsent: string;
  sentTitle: string;
  sentBody: (id: string) => string;
  sendAnother: string;
  rateLimited: string;
  unavailable: string;
  rejected: (reason: string) => string;
  network: string;
}

const fmt = (lang: string) => (n: number) => n.toLocaleString(lang);

export const CONTRIBUTE: Record<Lang, ContributeText> = {
  en: {
    formIntro: "No account needed. Fields marked optional can stay empty.",
    kindLegend: "What would you like to send?",
    kinds: {
      experience: "My experience submitting to or reviewing for a journal or conference",
      correction: "Something in an entry is wrong or out of date",
      new_venue: "A journal or conference that is missing",
      other: "Something else",
    },
    venue: "Journal or conference",
    venueHint: "Its name, or the address of its page on this site.",
    message: "What you want to tell us",
    messageHint: {
      experience: "For example: how long the first decision took, what reviewers asked for, how the editor handled it.",
      correction: "What the entry says, and what is right instead.",
      new_venue: "Its name, its field, and why it belongs here.",
      other: "Anything about the knowledge base or the site.",
    },
    callHint: "The call that is missing or wrong: its name, its deadline and the address of its official page.",
    evidence: "Where and when",
    evidenceHint: "A link, a date, or how you know: for example “my submission, March 2026” or the journal's guidelines page.",
    contact: "Contact",
    contactHint: "An e-mail address or handle, only if you are happy to answer a follow-up question. It is never published.",
    optional: "optional",
    consent:
      "I agree that what I send may be published in the knowledge base under CC BY-SA 4.0 after review. My contact, if I give one, is never published.",
    researchConsent:
      "Optional: what I send may also be used later, without my name or contact, in research, if a research ethics review approves it. No such study is planned or under review yet. Your report is handled the same way if you leave this empty.",
    trap: "Leave this field empty",
    submit: "Send for review",
    sending: "Sending…",
    counter: (n, max) => `${fmt("en")(n)} / ${fmt("en")(max)}`,
    needVenue: "Please name the journal or conference.",
    needMessage: "Please write what you want to tell us.",
    needConsent: "Please tick the agreement to send.",
    sentTitle: "Thank you. It is in the review queue.",
    sentBody: (id) =>
      `Reference: ${id}. Keep it if you want to ask about this submission or withdraw it. Nothing goes live until it has been checked and the maintainer has decided; that can take a while.`,
    sendAnother: "Send another",
    rateLimited: "You have sent several contributions in a short time. Please try again later.",
    unavailable: "The review queue is not taking submissions right now. Please try again later, or use one of the other ways above.",
    rejected: (reason) => `This could not be sent: ${reason}`,
    network: "The server could not be reached. Your text is still in the form; try again, or use one of the other ways above.",
  },
  "zh-Hant": {
    formIntro: "不需要帳號。標示「選填」的欄位可以留空。",
    kindLegend: "你想送出什麼？",
    kinds: {
      experience: "我投稿某本期刊或研討會、或為其審稿的經驗",
      correction: "某個條目的內容有誤或已過時",
      new_venue: "缺少某本期刊或研討會",
      other: "其他事情",
    },
    venue: "期刊或研討會",
    venueHint: "它的名稱，或它在本站頁面的網址。",
    message: "你想告訴我們的事",
    messageHint: {
      experience: "例如：第一次審查結果等了多久、審稿人要求了什麼、編輯如何處理。",
      correction: "條目現在怎麼寫，正確的應該是什麼。",
      new_venue: "它的名稱、領域，以及為什麼該收錄。",
      other: "任何關於知識庫或本站的事。",
    },
    callHint: "缺少或有誤的徵稿：名稱、截止日，以及官方頁的網址。",
    evidence: "出處與時間",
    evidenceHint: "一個連結、一個日期，或你怎麼知道的：例如「我 2026 年 3 月的投稿」或該刊的投稿須知頁面。",
    contact: "聯絡方式",
    contactHint: "電子郵件或帳號，只在你願意回答後續問題時填寫。它永遠不會公開。",
    optional: "選填",
    consent: "我同意送出的內容在審閱後，可以依 CC BY-SA 4.0 授權公開在知識庫中。我留下的聯絡方式永遠不會公開。",
    researchConsent:
      "選填：日後若通過研究倫理審查，我送出的內容也可以在不含姓名與聯絡方式的情況下用於研究。目前還沒有這樣的研究，也還沒有送審。不勾選，你的回報一樣會照常處理。",
    trap: "此欄請留空",
    submit: "送出審閱",
    sending: "送出中…",
    counter: (n, max) => `${fmt("zh-Hant")(n)} / ${fmt("zh-Hant")(max)}`,
    needVenue: "請填寫期刊或研討會名稱。",
    needMessage: "請寫下你想告訴我們的事。",
    needConsent: "請勾選同意後再送出。",
    sentTitle: "謝謝你，已進入審閱佇列。",
    sentBody: (id) =>
      `編號：${id}。若之後想詢問或撤回這份內容，請保留這個編號。經過檢查、並由維護者決定之前，什麼都不會上線；這可能需要一段時間。`,
    sendAnother: "再送一份",
    rateLimited: "你在短時間內送出了好幾份內容，請稍後再試。",
    unavailable: "審閱佇列目前不接受送出。請稍後再試，或改用上面的其他方式。",
    rejected: (reason) => `無法送出：${reason}`,
    network: "無法連上伺服器。你的文字仍留在表單裡；請再試一次，或改用上面的其他方式。",
  },
};
