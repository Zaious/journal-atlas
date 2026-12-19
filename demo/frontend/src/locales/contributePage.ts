import type { Lang } from "../i18n";

/**
 * The few words the Contribute page itself needs in the main bundle: the rail's
 * section list, the form's heading, and what shows while the form's own chunk
 * loads. The form's words are in contribute.tsx, loaded with the form.
 */
export const CONTRIBUTE_PAGE: Record<
  Lang,
  { toc: { openData: string; ways: string; form: string; after: string; recent: string }; formTitle: string; loading: string }
> = {
  en: {
    toc: {
      openData: "What open data means here",
      ways: "Three ways to take part",
      form: "Send it here",
      after: "What happens after you send",
      recent: "Recent changes",
    },
    formTitle: "Send it here",
    loading: "Loading the form…",
  },
  "zh-Hant": {
    toc: {
      openData: "這裡的「開放資料」是什麼意思",
      ways: "三種參與方式",
      form: "在這裡送出",
      after: "送出之後會發生什麼",
      recent: "最近的變更",
    },
    formTitle: "在這裡送出",
    loading: "正在載入表單…",
  },
};
