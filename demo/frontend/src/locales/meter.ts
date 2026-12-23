import type { Lang } from "../i18n";

interface MeterText {
  label: string;
  left: (n: number) => string;
  renews: (day: string) => string;
  monthUsed: string;
  dayUsed: string;
  dayBack: string;
  stillWorks: string;
  ownAi: string;
  install: string;
  thenPaste: string;
  copyPrompt: string;
  prompt: Record<"paper" | "direction", string>;
  browse: string;
  calls: string;
  entries: string;
  aiNote: string;
}

/** "2027-01-01" as the reader writes a day. The ledger runs on UTC. */
export const dayName = (iso: string, lang: Lang) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString(lang === "en" ? "en-GB" : "zh-TW", { day: "numeric", month: "long", timeZone: "UTC" });

export const METER: Record<Lang, MeterText> = {
  en: {
    label: "Free searches this month",
    left: (n) => `About ${n.toLocaleString("en-US")} free searches left this month`,
    renews: (day) => `Renews on ${day}`,
    monthUsed: "This month's free searches are used up",
    dayUsed: "Today's free searches are used up",
    dayBack: "More at 00:00 UTC",
    stillWorks: "What still works",
    ownAi: "Your text is still in the box. The skill runs the same search in your own AI, with no limit from this site.",
    install: "1. Install it in Claude Code:",
    thenPaste: "2. Paste the request, with your text already in it:",
    copyPrompt: "Copy the request with my text",
    prompt: {
      paper: "Use the journal-atlas skill to find where I could submit this paper:",
      direction: "Use the journal-atlas skill to find journals and conferences for this direction. I have no manuscript yet:",
    },
    browse: "These pages need no search:",
    calls: "Open calls for papers",
    entries: "All journal and conference entries",
    aiNote: "AI wrote this text from the entries, and it can be wrong. Check the venue's own pages before you submit.",
  },
  "zh-Hant": {
    label: "本月免費搜尋",
    left: (n) => `本月約剩 ${n.toLocaleString("en-US")} 次免費搜尋`,
    renews: (day) => `${day}重新計算`,
    monthUsed: "本月免費搜尋已用完",
    dayUsed: "今天的免費搜尋已用完",
    dayBack: "臺灣時間早上 8 點恢復",
    stillWorks: "現在還能做的事",
    ownAi: "你的文字還在輸入框裡。安裝 skill 後，可以在你自己的 AI 裡做同樣的搜尋，不受本站次數限制。",
    install: "1. 在 Claude Code 安裝：",
    thenPaste: "2. 貼上指令，你的內容已經放在裡面：",
    copyPrompt: "複製指令加我的內容",
    prompt: {
      paper: "請用 journal-atlas skill 幫我找這篇稿子可以投哪裡：",
      direction: "請用 journal-atlas skill 幫我找適合這個方向的期刊和研討會，我還沒有稿子：",
    },
    browse: "這些頁面不需要搜尋次數：",
    calls: "未截止的徵稿",
    entries: "所有期刊與研討會條目（英文）",
    aiNote: "這段文字由 AI 根據條目寫成，可能有錯。投稿前請到期刊或研討會的官方頁面核對。",
  },
};
