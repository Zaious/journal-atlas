/**
 * Names for the submission-language classes, shared by the journals index and
 * the results on the home page. The class itself comes from the entry's
 * Submission Languages row, derived by fit_score.language_class on the server
 * or at build time; nothing here decides it.
 */
import type { Lang } from "./i18n";

export type LanguageClass = "english-only" | "english-and-other" | "non-english" | "unverified";

export interface LanguageItem {
  name: string;
  /** BCP 47, so the name can be shown in the reader's language. */
  code: string | null;
}

export interface LeftOut {
  count: number;
  groups: { kind: "language" | "preference"; languages: LanguageItem[]; count: number }[];
}

const CLASS_NAMES: Record<Lang, Record<LanguageClass, string>> = {
  en: {
    "english-only": "English only",
    "english-and-other": "English and other languages",
    "non-english": "Non-English",
    unverified: "Not verified",
  },
  "zh-Hant": {
    "english-only": "僅收英文稿",
    "english-and-other": "收英文及其他語言",
    "non-english": "收非英文稿",
    unverified: "未查證",
  },
};

/** The label to show, or null for the two classes that carry none. */
export const languageLabel = (cls: LanguageClass, lang: Lang): string | null =>
  cls === "english-and-other" || cls === "non-english" ? CLASS_NAMES[lang][cls] : null;

/** "Chinese, English" / "中文、英文". */
export function languageNames(items: LanguageItem[], lang: Lang, joiner = lang === "en" ? ", " : "、"): string {
  if (lang === "en") return items.map((i) => i.name).join(joiner);
  const names = new Intl.DisplayNames([lang], { type: "language" });
  return items.map((i) => (i.code && names.of(i.code)) || i.name).join(joiner);
}

/** "; 20 of 47 (43%) research articles in English, 2021–2025", from the
 * entry's English Share row: the count and the years are its first two clauses. */
export function englishShareNote(share: string, lang: Lang): string {
  const [count, years] = share.split(", ");
  if (lang === "en") return `; ${count} research articles in English${years ? `, ${years}` : ""}`;
  return `；研究論文中英文稿 ${count.replace(" of ", "/")}${years ? `，${years}` : ""}`;
}

/** What screening left out for language, in one line. */
export function leftOutLine(leftOut: LeftOut, lang: Lang): string {
  const parts = leftOut.groups.map(({ kind, languages, count }) => {
    if (kind === "preference")
      return lang === "en"
        ? `${count} more ${count === 1 ? "accepts" : "accept"} English and other languages, left out as you asked`
        : `另有 ${count} 個收英文及其他語言，已依你的要求排除`;
    return lang === "en"
      ? `${count} more ${count === 1 ? "takes" : "take"} manuscripts in ${languageNames(languages, lang, " or ")}, with no mention of the language you would submit in`
      : `另有 ${count} 個收${languageNames(languages, lang, "或")}稿件，沒有提到收你要投稿的語言`;
  });
  const hint = leftOut.groups.some((g) => g.kind === "language");
  return lang === "en"
    ? `${parts.join("; ")}.${hint ? " To include them, say which languages you would submit in." : ""}`
    : `${parts.join("；")}。${hint ? "想納入的話，請在描述中說明你願意用哪些語言投稿。" : ""}`;
}
