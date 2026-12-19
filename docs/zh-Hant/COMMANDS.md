# Skills 與 Slash Commands

> 2026-12-18 自 [README](../../README.zh-Hant.md) 移來；除標題層級與相對連結外，內文未改。

## Skills 總覽

Plugin 包含**兩個 skill**，各自處理不同工作流：

### `journal-atlas` —— 顧問（Advisor）

當你**有一篇論文、需要決策**時使用：推薦、比較、拒稿應對、結構化查詢、橫向探索。

**能力**：
- 讀取期刊知識庫
- 套用硬性條件（字數、APC 預算、AI 政策、IRB、OA 需求）
- 依 6 個維度的軟性適配性排序候選
- 走拒稿後備鏈條（Rejection Fallback Chain）
- 推薦時附證據引用 + 分層可信度標記

**Entry-count-aware 設計**：從現在 <!--n:total-->537<!--/n--> entries 繼續擴張：
- ≤20 entries：直接全讀
- 21–50：`scripts/fit_score.py` 預排
- 50+：強制預排，AI 只讀 top 10–15
- 200+：先用 `scripts/query_journals.py` 領域篩選（399 已是預設路徑）

### `journal-atlas-contribute` —— 貢獻者（Contributor）

當你**有經驗想分享**時使用：驗證既有 entry、貢獻新期刊、生成可提交 PR 的 patch。

**兩種模式**：

| 模式 | 何時用 | 流程 |
|------|--------|-----|
| **Mode B —— Validate & Augment**（預設）| 既有 entry 已存在 | AI 讀既有 entry，把宣稱逐條 quote 給你，捕捉你的確認 / 修正 / 補充，生成帶有 evidence-source 升級的 Markdown patch（例如 `(community estimate)` → `(personal experience 2024)`）。最有效率補上 Estimated entry 缺的第一手證據。 |
| **Mode A —— Cold Contribute** | 沒有既有 entry | AI 用 OpenAlex 自動生成結構骨架，然後走 7 段結構化訪談填 Soft Metadata + Strategic Notes。 |

**輸出強制持久化** —— patch 會寫到 `dist/contributed_<slug>.md` 或 `dist/patch_<slug>_<date>.md`，方便你後續開 PR。

## Slash Commands

所有命令都用 `ja-` 前綴避免 namespace 衝突。`$ARGUMENTS` passthrough 讓你能一行帶細節直接觸發。

### Advisor commands（路由到 `journal-atlas` skill）

#### `/ja-recommend`

完整 6 步推薦工作流。若你沒提供論文屬性，AI 會主動問。

**範例**：
```
/ja-recommend
> 「12,000 字理論論文，主題是 embodied cognition。沒有 IRB。
>   APC 預算 $0。用 AI 輔助寫作（會揭露）。不要求 immediate OA。」
```

**你會拿到**：top 3 排序推薦，每家附「為什麼適合」evidence quotes、「要留意的風險」、「Key stats」、「Cost」（subscription / OA 兩條路徑）、「If rejected, try next」拒稿後備鏈，以及「考慮過但淘汰」的透明度表格。

#### `/ja-compare`

兩家以上指定期刊的 head-to-head 比較。

**範例**：
```
/ja-compare
> 「PCS vs RGP vs T&P —— 12K 理論論文，AI 揭露，要求 immediate OA，
>   $0 預算」
```

**你會拿到**：跨維度比較表（Topic / Methodology / AI 政策 / 字數 / APC / Embargo / Reviewer culture / Sensitive topics），每家有明確 verdict。

#### `/ja-fallback`

拒稿應對 —— 走特定期刊的 Rejection Fallback Chain。

**範例**：
```
/ja-fallback
> 「我被 PCS 拒稿了。reviewer 說 framing 不夠 phenomenological。
>   下一步該投哪？」
```

**你會拿到**：該期刊的官方 Fallback Chain，依你提供的拒稿理由 filter，再加一段針對下一個目標的「pivot strategy」（如何改寫論文）。

#### `/ja-query`

結構化布林過濾 —— 跑 `scripts/query_journals.py` 並呈現表格。

**範例查詢**：
```
/ja-query → 「列出所有 Q1 心理學期刊，且沒有 AI 預許可制」
/ja-query → 「列出 Sage 旗下零禁售期（zero embargo）的期刊」
/ja-query → 「自我民族誌接受度 3/5 以上的期刊」
/ja-query → 「依 h-index 排序，列前 10 名 HCI 期刊」
```

**你會拿到**：符合條件的篩選表格，列出對應資料點。不走 AI 推理，純 deterministic filter，可擴展到上千 entries。

#### `/ja-similar`

依演算法找跟目標最相似的期刊 —— 比人工策劃的 Rejection Fallback Chain 更廣。

**範例**：
```
/ja-similar → 「跟 PCS 最像的期刊有哪些？」
/ja-similar → 「列出跟 Qualitative Inquiry 最相近的 10 家」
```

**你會拿到**：依演算法排序的相似期刊，附**每維度貢獻分解**（topic Jaccard、methodology cosine、publisher match、OA model、h-index proximity、word-limit proximity、AI policy、embargo）。經常會浮現出人工 fallback chain 漏掉的橫向候選。

#### `/ja-related`

找出特定期刊近期跟你關鍵字最相關的論文 —— 適合寫 cover letter 時引用（「we engage with their recent X, Y, Z」）。

**範例**：
```
/ja-related → 「PCS 近 5 年 embodied cognition 相關論文」
/ja-related → 「QRP 近期 self-state autoethnography 論文，top 3」
```

**你會拿到**：排序好的論文清單（title、作者、年份、citation 數、DOI），依 keyword match + recency + citation 評分。Markdown 格式，可直接貼進 cover letter。

### Contributor commands（路由到 `journal-atlas-contribute` skill）

#### `/ja-contribute`

Cold Contribute 模式 —— 從零提出一個新期刊條目。

**範例**：
```
/ja-contribute
> 「我想加入 Behavioral and Brain Sciences 的條目。我有在那發表過。」
```

**流程**：AI 用 OpenAlex 自動生成骨架 → 走 7 個 Soft Metadata 子段的結構化訪談（Epistemological Leanings / Framing / Methodological Preferences / Voice & Style / Reviewer Pool / Sensitive Topics / Practical Concerns）+ Strategic Notes → 生成符合 TEMPLATE 規範的完整 entry → 寫入 `dist/contributed_<slug>.md` → 引導你開 PR。

#### `/ja-validate`

Validate & Augment 模式 —— 用你的經驗升級既有 entry。

**範例**：
```
/ja-validate
> 「我去年投過 PCS。我們 entry 對 Reviewer Pool 的描述準確嗎？」
```

**流程**：AI 讀 PCS entry → quote Reviewer Pool 的宣稱 → 請你確認 / 修正 / 補充 → 繼續走其他你有經驗的 Soft Metadata 段 → 生成 Markdown patch → 寫入 `dist/patch_pcs_2026-05-16.md` → 引導你開 PR。

**這是推薦的貢獻路徑** —— 替 Estimated entry 補上第一手證據最有效率的方式。
