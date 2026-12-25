/**
 * Lengths that an entry gives without a word count, in Chinese. The key is the
 * English note of venue_terms.py, so a note that changes in the entry is shown
 * in English until it is translated again, never with an old translation.
 */
export const LENGTH_NOTES_ZH: Record<string, string> = {
  "12 pages in PMLR format, without references and special sections such as an ethics or AI statement":
    "PMLR 格式 12 頁，不含參考文獻，也不含倫理或 AI 聲明等特別段落",
  "4 to 9 pages, plus 2 more for references (ISMAR 2027)":
    "4 到 9 頁，參考文獻另加 2 頁（ISMAR 2027）",
  "At most 50 pages, with notes, references, tables and figures all counted":
    "最多 50 頁，註釋、參考文獻和圖表都算",
  "Full papers 14 pages, short papers 8 pages, references included":
    "全文 14 頁、短文 8 頁，含參考文獻",
  "Full papers 18 pages plus 4 pages of references; short papers 8 plus 2 pages (2027 call)":
    "全文 18 頁加參考文獻 4 頁；短文 8 頁加 2 頁（2027 年徵稿）",
  "Full papers up to 9 pages of content plus up to 2 pages for references and listed extras (2027)":
    "全文內容最多 9 頁，參考文獻和指定的附加項目另加最多 2 頁（2027）",
  "Full papers: up to 11 pages (8 recommended), 12 for a revision, references included; posters up to 5; demos up to 3; dataset papers 2–10 …":
    "全文最多 11 頁（建議 8 頁），修訂版 12 頁，含參考文獻；海報最多 5 頁、展示最多 3 頁、資料集論文 2–10 頁……",
  "Full-length articles up to 45 pages; briefs about 2,500 words with at most three figures or tables, as the open call gives them":
    "完整論文最多 45 頁；短文約 2,500 字、圖表最多 3 個（依目前的徵稿）",
  "Hard (conferences enforce page limits strictly)":
    "頁數上限嚴格執行",
  "Hard (page limits strictly enforced)":
    "頁數上限嚴格執行",
  "Hard at submission; the chairs may grant space at camera-ready":
    "投稿時嚴格執行；定稿時主席可能放寬",
  "Hard: 12 pages, appendices included":
    "嚴格 12 頁，含附錄",
  "Hard: an overlength main part is desk-rejected":
    "嚴格執行：正文超長直接退稿",
  "Hard: content other than references after page 9 is a reason for desk rejection":
    "嚴格執行：第 9 頁以後除了參考文獻還有內容，可能直接退稿",
  "Hard: more than eight pages without references is rejected without review (ICCV 2025)":
    "嚴格執行：不計參考文獻超過 8 頁，不送審直接退稿（ICCV 2025）",
  "Hard: overlength papers are rejected without review":
    "嚴格執行：超長的論文不送審直接退稿",
  "Hard: papers that do not follow the format are desk rejected":
    "嚴格執行：不合格式的論文直接退稿",
  "Limits are given in pages: 8 to 20 in the open calls read, with author information, abstract, tables, figures and references":
    "以頁數計：目前的徵稿為 8 到 20 頁，含作者資料、摘要、圖表和參考文獻",
  "Long papers up to 8 pages plus up to 2 pages of references; short papers up to 4 pages plus up to 2 pages of references (2027 call)":
    "長文最多 8 頁、短文最多 4 頁，參考文獻另計，最多 2 頁（2027 年徵稿）",
  "Long papers up to 8 pages, short papers up to 4 pages, references excluded; strict limits (2027 call)":
    "長文最多 8 頁、短文最多 4 頁，不含參考文獻；嚴格執行（2027 年徵稿）",
  "No fixed word count; papers the editors find unnecessarily long may be returned without review":
    "沒有固定字數；主編認為過長的論文可能不送審退回",
  "No fixed word limit stated for research articles; theoretical notes at most 25 pages of text; commentaries at most half the length of the target article":
    "研究論文沒有固定字數上限；理論短文正文最多 25 頁；評論最多為所評文章的一半",
  "No hard word cap, but over 15,000 words draws extra scrutiny and may be returned for shortening; Research Perspectives about 10,000 words …":
    "沒有硬性上限，但超過 15,000 字會被特別檢視，可能退回要求刪減；研究觀點約 10,000 字……",
  "No maximum length for journal papers; nine pages is a hard limit for the conference paper option":
    "期刊論文沒有上限；選研討會論文則嚴格 9 頁",
  "No overall limit; Comments under 2,000 words; Technical Notes about 3,000 words with 5 or fewer figures":
    "沒有整體上限；評論不到 2,000 字；技術短文約 3,000 字，圖最多 5 張",
  "No page limit; typical submissions about 7,000–8,000 words; above 12,000 or below 4,000 words are considered for desk rejection (DIS 2027)":
    "沒有頁數上限；一般約 7,000–8,000 字，超過 12,000 字或不到 4,000 字可能直接退稿（DIS 2027）",
  "No restriction on the maximum length of papers":
    "沒有篇幅上限",
  "No strict limit for Articles; Brief Communication 1,000–1,500 words; Comment 1,000–2,000 words; Matters Arising 1,200 words; Perspective 3,000 words …":
    "一般論文沒有嚴格上限；短篇通訊 1,000–1,500 字、評論 1,000–2,000 字、商榷 1,200 字、觀點 3,000 字……",
  "No strict limit; most manuscripts should not exceed 40 pages, references and printed appendices included. Forum lead papers 1,500-3,000 words":
    "沒有嚴格上限；多數稿件不應超過 40 頁，含參考文獻和紙本附錄。論壇主文 1,500–3,000 字",
  "No strict limits in most cases; main text ideally at most 4,500 words (excluding Abstract, Methods, References and figure legends) and at most 11 typeset pages":
    "多數情況沒有嚴格上限；正文最好不超過 4,500 字（不含摘要、方法、參考文獻和圖說），排版後最多 11 頁",
  "No word count; the limit is 30,000 characters including spaces, notes, bibliography, abstract and keywords":
    "以字元計：上限 30,000 字元，含空格、註釋、書目、摘要和關鍵詞",
  "No word limit for research reports and reviews":
    "研究報告和回顧沒有字數上限",
  "No word limit stated; regular papers 10 Transactions pages, technical correspondences 5, survey papers 15 (limits stated in pages) …":
    "沒有寫字數上限；以排版頁計：一般論文 10 頁、技術短文 5 頁、綜述 15 頁……",
  "No word limit stated; regular papers 12 formatted pages for Transactions, including references and author biographies and at most 18 pages at submission (IEEE …":
    "沒有寫字數上限；一般論文排版後 12 頁，含參考文獻和作者簡介，投稿時最多 18 頁……",
  "No word limit …":
    "沒有字數上限……",
  "No word limits":
    "沒有字數上限",
  "No word limits for papers":
    "沒有字數上限",
  "No word limits for papers; Brief Reports at most 2,500 words (not including abstract, tables, figures, or references)":
    "一般論文沒有字數上限；短報告最多 2,500 字，不含摘要、圖表和參考文獻",
  "Overlength papers may be rejected without review":
    "超長的論文可能不送審直接退稿",
  "Research Articles about 25-35 double-spaced pages, without references, tables and figures. Point/Counterpoint: two papers of 10-15 pages or one of 25-35":
    "研究論文約 25–35 頁（雙行距），不含參考文獻和圖表。正反論辯：兩篇各 10–15 頁，或一篇 25–35 頁",
  "Research articles: preferred length six pages, at most 12; a standard six-page article is about 4,000 words (stated in pages)":
    "研究論文以 6 頁為宜，最多 12 頁；標準的 6 頁約 4,000 字",
  "Review Articles have no word limit; Mini-Reviews about 4 pages; Commentaries at most 1,000 words":
    "回顧論文沒有字數上限；小型回顧約 4 頁；評論最多 1,000 字",
  "Stated as pages, not words: \"The general length of our papers are 20 pages, double spaced (including references, footnotes, tables and figures) …":
    "以頁數計：一般約 20 頁（雙行距），含參考文獻、註腳和圖表……",
  "Stated in pages, not words, all content counted (references and appendices too): Research Article 55; Research Note 30; Methods Article 55 …":
    "以頁數計，全部內容都算，含參考文獻和附錄：研究論文 55 頁、研究短文 30 頁、方法論文 55 頁……",
  "Typically no more than 40 double-spaced pages":
    "通常不超過 40 頁（雙行距）",
  "Up to 25 pages in either language, with title, abstracts, tables, references and appendices":
    "中英文都是最多 25 頁，含題目、摘要、圖表、參考文獻和附錄",
};
