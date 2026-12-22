# 貢獻：兩個洞與兩條路徑的完整說明

**不需要 GitHub 帳號。**
[journal-atlas.chroniclecore.com/zh-hant/contribute](https://journal-atlas.chroniclecore.com/zh-hant/contribute/)
的表單收任何長度的內容，從一句話到一整篇條目都可以；貢獻 skill 也能替你把文字送出。
其他貢獻方式，見 [README](../../README.zh-Hant.md#%e8%b2%a2%e7%8d%bb%e7%9c%9f%e6%ad%a3%e6%9c%89%e7%94%a8%e7%9a%84%e5%85%a9%e4%bb%b6%e4%ba%8b) 與 [CONTRIBUTING.md](../../CONTRIBUTING.md)。

> **洞一：學界的大部分領域收得很少，或根本沒有。** 期刊分在
> <!--n:journal_fields-->20<!--/n--> 個領域資料夾，但全部條目有
> <!--n:core_pct-->63<!--/n-->% 集中在心理學、哲學、人機互動與認知科學。
> 人類學、語言學、政治學與遊戲研究各只有幾本。法律與行銷完全沒有，物理有
> <!--n:entries_physics-->3<!--/n--> 篇。各領域目前的數字見
> [README](../../README.zh-Hant.md) 的表格。
>
> **洞二：幾乎沒有條目背後有真的投過或審過的人。**
> <!--n:total-->689<!--/n--> 篇裡有 <!--n:first_hand-->12<!--/n--> 篇帶第一手回報，
> 其中 <!--n:first_hand_public_log-->12<!--/n--> 篇引自作者自己公開的投稿紀錄。
> <!--n:ai-->569<!--/n--> 篇 AI-Researched 條目有附來源的政策與主題事實，但很少
> 談到實際投起來如何。<!--n:sourced-->114<!--/n--> 篇 Sourced 條目引用較多，但同樣
> 沒有經過人工檢查。

## 路徑一 —— 把你整個領域帶進來，用我們用過的方法

**這是槓桿最大的貢獻，而且它不是一本一本填的苦工。** 2026-07-13 那次 236 篇的
擴張是**一次** AI 研究執行跑過一份目標清單，而那套程序是公開的，你可以把它指向
你自己的領域：[**WO2_SOFT_METADATA_BATCH.md**](../workorders/WO2_SOFT_METADATA_BATCH.md)。

大致是：

1. **建一份目標清單。** 選你的領域，用 OpenAlex 引用數排，或用你領域的人真的會投
   的刊排。20 本就是實質貢獻；100 本會讓你的領域變成一等公民。
2. **每本刊跑三層** —— 政策層（AI 使用、審查制度、preprint、OA/APC）取自出版商
   頁面；定位層取自 OpenAlex topics；經驗層（審稿時間、desk reject 率、審稿文化）
   取自 SciRev、Reddit，以及**中文論壇小木虫／知乎——這是強制的，不是選配**：
   對相當多的期刊而言，那是全世界唯一存在的第一手記述。
3. **開一個帶著草稿的 PR。** 它們會以 AI-Researched tier 落地，橫幅照掛，並成為
   你領域的實務工作者後續回填的骨架。

有兩條規則決定這是幫忙還是傷害：

- **有來源 URL 的事實，或是一個記下了理由的空白。** `review_time：SciRev 回傳
  0 篇評論` 是一個正確而且有價值的輸出。一個沒有來源、聽起來合理的句子，比空白
  更糟 —— 因為空白是誠實的，而且會有人來填。
- **絕不存逐字原文**（論壇貼文、政策條文、摘要），一律正規化成「事實 + 連結」。
  這是語料庫能維持 CC BY-SA 相容的原因。

如果你的領域今天是零篇，那第一個 PR 就是最重要的那個。在 issue 裡說一聲，目標
清單可以跟你一起建。

## 路徑二 —— 回填只有你知道的那部分

**如果你投過或審過某本期刊，你手上握有這個專案用任何其他方式都拿不到的資料。**
再多 AI 研究都碰不到它。那正好就是 AI-Researched 條目缺的部分：

- 那個審稿人群會不會拿量化標準審質性研究？
- 標示的字數上限是真的，還是實務上可以談？
- 一篇稿子要用什麼 framing 才活得下來？
- 哪些主題實際上比 scope 說明承認的更難過？
- 在那裡被 desk reject 到底代表什麼，接下來該去哪？

在 Claude Code 裡（已安裝 plugin）：

```
/journal-atlas:ja-validate <journal name>
```

它會訪談你，然後把結果寫進 `dist/`。之後可以在同一個 session 直接送出、貼到
[表單](https://journal-atlas.chroniclecore.com/zh-hant/contribute/)，或開 pull request。
沒有 Claude Code 就直接用表單。

花十分鐘講一本你真的
熟的期刊，價值大於一百篇政策爬取的 entry —— 而且如果它跟現有 entry 的說法牴觸，
請直接說：牴觸會走[爭議機制](../GOVERNANCE.md)，不會被默默丟掉。

**一本期刊就是實質貢獻。** 路徑二的價值多半就是一篇一篇累積起來的。
