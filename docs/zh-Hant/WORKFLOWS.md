# 工作流範例

> 2026-12-18 自 [README](../../README.zh-Hant.md) 移來；除標題層級與相對連結外，內文未改。


端到端範例。每個範例展示對話、skill 內部行為、與典型輸出。

## Workflow 1：找一家適合你論文的期刊

**情境**：你有論文，需要一個投稿目標。

```
> /ja-recommend
< 你的論文是什麼主題？請分享：主題、方法、字數、APC 預算、
< AI 使用、IRB 狀態、敏感內容、OA 需求、時程偏好。

> 12,000 字理論論文，主題是 embodied cognition。
> 沒有 IRB（純理論）。APC 預算 $0。AI 輔助寫作（會揭露）。
> 不要求 immediate OA。敏感內容：ritualized altered states。

< [AI 讀 psychology/、cognitive-science/、hci/ 條目；硬條件過濾；
<  剩下的依 6 維度軟適配排序；走 fallback chain]

< 🥇 Phenomenology and the Cognitive Sciences
<   Why it fits: 2020-2025 有 205 篇 embodied/self-state 文獻……
<   Cost: $0 訂閱路徑 / $3,190 OA 路徑
<   If rejected, try next: Theory & Psychology → Review of General Psychology
<                         → New Ideas in Psychology
< 🥈 ……
```

## Workflow 2：比較指定期刊

**情境**：在 2–3 家期刊間抉擇。

```
> /ja-compare PCS vs RGP vs T&P，12K 理論論文，AI 揭露，
> $0 APC，要求 immediate OA

< [生成跨維度表格；每格 quote TEMPLATE 對應段資料]
< 裁決：RGP —— 全硬性條件下唯一倖存者（Sage zero embargo 達成 $0
< immediate OA；15K 字上限容下 12K；AI 揭露制即可；T&P 被 AI 預許可制
< + 10K 字上限雙殺；PCS 被 Springer 12-month embargo 殺掉 immediate-OA）
```

## Workflow 3：拒稿應對

**情境**：reviewer 把你拒了，下一步該怎麼辦？

```
> /ja-fallback PCS 拒稿 —— reviewer 2 說 framing 不夠 phenomenological

< [AI 讀 PCS 的 Rejection Fallback Chain；依拒稿理由 filter]
< 被硬條件殺掉的官方 fallback：
<   Theory & Psychology：被 AI gate + 10K 字上限雙殺
<   New Ideas in Psychology：被 7.5K 字上限 + 24-month embargo 雙殺
<
< 🏆 唯一倖存者：Review of General Psychology
<   為什麼適合：Sage zero embargo 達成 $0 immediate OA；15K 字寬鬆；
<   不要求 phenomenology。Pivot 戰略：拿掉歐陸哲學詞彙，把改變意識狀態
<   的自我民族誌重新包裝為「揭示普通心理學中 self-state 機制的極端
<   理論案例」。
```

## Workflow 4：結構化查詢（條件過濾）

**情境**：你要的是過濾清單，不是推薦。

```
> /ja-query 列出所有 Q1 心理學期刊，零禁售期，沒有 AI 預許可

< [跑 scripts/query_journals.py，flags：--field psychology --quartile Q1
<  --zero-embargo --no-ai-permission-gate]
<
< 163 個 entries 中有 6 個符合：
< | Journal | h-index | OA model | Word limit |
< |---------|---------|----------|------------|
< | Review of General Psychology | 158 | hybrid | 15,000 |
< | Culture & Psychology | 75 | hybrid | 12,000 |
< | ……
```

## Workflow 5：找相似期刊（橫向探索）

**情境**：你在探索，人工 fallback chain 不夠用。

```
> /ja-similar 跟 PCS 最像的有哪些？

< 最相似（演算法 8 維度加權）：
< 1. AI & Society（0.508）—— Springer 出版社 + 認知科學跨領域重疊；
<    h-index 接近度 90%。**沒有**列在 PCS 人工 fallback chain，
<    但演算法找到的橫向候選。
< 2. Culture & Psychology（0.441）—— methodology cosine 0.97……
< ……
```

## Workflow 6：cover letter 準備

**情境**：你選好期刊了，要找該期刊近期相關論文來引用。

```
> /ja-related PCS embodied cognition self-state 4E，近 5 年

< [查 OpenAlex Works API，filter by PCS source，依 keyword + recency
<  + citations 評分]
< Top 3：
< 1. 「The exceptionality of enactivism within 4E cognition」（2026）
<    DOI: 10.1007/s11097-025-10131-1
< 2. 「What is 4E cognitive science?」（2025）—— 6 citations
< 3. ……

# 直接把 markdown 貼進 cover letter 草稿。
```

## Workflow 7：貢獻你的投稿經驗

**情境**：你在某期刊發表過（或被拒）。你的經驗就是 evidence。

```
> /ja-validate 我去年投過 PCS。想分享經驗。

< 讀取 PCS entry…… 我們 entry 說「reviewer pool 主要來自 phenomenology
< 與 4E-cognition 社群；期待對 Husserl, Merleau-Ponty, Gallagher, Zahavi
< 有深度熟悉度」。你的觀察符合嗎？

> Reviewer 2 明顯偏 Husserl；reviewer 1 偏 predictive processing 傳統；
> reviewer 3 是 methodologist，要求更清楚的 phenomenological-method 證成。

< 記錄為：「2024 觀察到的 reviewer 組合：phenomenology 傳統焦點
< （Husserl + predictive processing + phenomenological method）」。
< 這是 first-hand 經驗證據 —— entry 升級從 community-estimate 到
< personal-experience。要繼續下一個宣稱嗎？

[…… 繼續走過其他 Soft Metadata 宣稱 ……]

< Patch 寫入 dist/patch_phenomenology-and-the-cognitive-sciences_2026-05-16.md
< 打開這個檔案，複製內容，到 https://github.com/Zaious/journal-atlas 開
< PR。需要我引導你過 PR 流程嗎？
```
