# 工作流範例

每個任務一段對話，說明該輸入什麼、會得到什麼。

**回答是節錄，而名稱帶「Invented」「Imaginary」「Made-Up」的期刊並不存在。** 方括號代表
skill 從條目取得的值。不要把這裡的任何內容當成某本期刊的資訊。

每個命令的全名是 `/journal-atlas:` 加上名稱，例如 `/journal-atlas:ja-recommend`。不用
命令、直接提問也可以。

## Workflow 1：找一家適合你論文的期刊

**情境**：你有一篇論文，需要找期刊。

```
> /journal-atlas:ja-recommend
< 論文談什麼、用什麼方法？多長、用什麼語言寫？有費用預算嗎？一定要開放近用嗎？
< AI 對文字做了什麼：沒有、潤飾還是起草？有倫理審查嗎？

> 7,000 字的英文訪談研究，談護理師如何使用排班 app。已通過倫理審查，沒有費用預算，
> 可以接受付費牆。沒有用 AI。

< [排序所有刊物，並檢查主題詞被讀成什麼；整篇讀完最佳候選；檢查各項限制、
<  hard blockers 與警告]

< 使用的主題名稱：[名稱]
<
< 1. Invented Journal of Work and Apps
<    為什麼適合：[主題名稱] 有 [篇數] 篇；質性訪談 [n]/5
<    要留意：條目寫的是常見長度，不是上限。請先問編輯。
<    費用：訂閱路徑 $0，開放近用 [費用]
<    證據：AI-Researched，覆蓋率 [n]%
<    被拒的話，下一本：Imaginary Review of Practice
< 2. ……
<
< 考慮過但淘汰：
<    Made-Up Quarterly：字數上限 [n]，低於 7,000
<    [某刊]：已停刊；由 [後繼刊物] 接續
```

## Workflow 2：比較指定期刊

**情境**：在兩三本期刊之間選擇。

```
> /journal-atlas:ja-compare Invented Journal of Work and Apps 和 Imaginary
> Review of Practice，7,000 字，沒有費用預算，必須立即開放近用

< [依維度的表格；每格引用條目]
< 結論：照目前的條件兩本都不合。第一本的開放近用要 [費用]，而你的預算是 $0。第二本
< 最多收 [n] 字。如果付費牆其實可以接受，第一本不用錢。
```

## Workflow 3：拒稿應對

**情境**：被拒了，下一步？

```
> /journal-atlas:ja-fallback Invented Journal of Work and Apps 拒了我對教師閱讀
> 習慣的問卷調查；審稿人 2 認為樣本太小。9,000 字，$0。

< [讀 Rejection Fallback Chain，逐一檢查其中的刊物]
< 後備鏈裡的刊物：
<   Imaginary Review of Practice：符合你的條件。條目寫 [引文]。
<   Made-Up Quarterly：不可行，字數上限是 [n]。
<   [第三本]：已停刊，略去。
< 投第一本之前：說明教師是怎麼選的、這個樣本能說明什麼，因為條目要求 [引文]。
< 後備鏈以外的相似期刊（計算所得，沒有依主題查過）：……
```

條目沒有後備鏈時，skill 會直說，並改提相似期刊。

## Workflow 4：結構化查詢（條件過濾）

**情境**：你要的是篩選清單，不是推薦。

```
> /journal-atlas:ja-query Sage 的心理學期刊，字數上限 10,000 以上

< [執行 query_journals.py --field psychology --publisher Sage --min-word-limit 10000]
<
< 找到 [n] 本：心理學、Sage、字數上限 10,000 以上
< | name | h_index | word_limit | ……
<
< 另有 [n] 本只因為條目沒寫字數上限而被略去，它們也可能適合。
```

## Workflow 5：找相似期刊（橫向探索）

**情境**：後備鏈幫不上忙，想再往外找。

```
> /journal-atlas:ja-similar 哪些期刊最像 Invented Journal of Work and Apps？

< 從條目計算所得，不是推薦：
< 1. [期刊]，相似度 [0-1]：共同主題 [名稱]，同一出版商
< 2. ……
< 我還沒有用你的字數和預算檢查這些。要檢查嗎？
```

## Workflow 6：cover letter 準備

**情境**：已選好期刊，想找該刊的論文來對話。

```
> /journal-atlas:ja-related Journal of Medical Internet Research 近 5 年的
> nurses、scheduling

< [從 OpenAlex 讀該刊的論文，排序含有你關鍵字的]
< 1. [標題]（[年份]），[作者]，被引 [n] 次，DOI
< 2. ……
```

引用之前請先讀過：排序只看關鍵字、年份與被引次數。

## Workflow 7：貢獻你的投稿經驗

**情境**：你投過或審過某本期刊。不需要 GitHub 帳號。

```
> /journal-atlas:ja-validate 我去年投過 Invented Journal of Work and Apps，
> 想分享經驗。

< 條目寫「[關於審稿人的引文]」，來源是 [來源]。和你看到的一致嗎？

> 兩位審稿人是醫療背景。第三位要求多寫方法。

< 我會把這一點加進 Reviewer Pool Characteristics，標明是親身經驗與年份。可以嗎？……
<
< 留三項紀錄：哪一年、結果如何、可以怎麼稱呼你？

[……其他說法……]

< 已存到 dist/patch_[slug]_[date].md。我不會送出，由你自己送：
<   1. 你把這段文字貼到 https://journal-atlas.chroniclecore.com/zh-hant/contribute/
<   2. 或你在 GitHub 開 pull request，我帶你做
```

## Workflow 8：細讀一則徵稿或一本期刊

**情境**：有一則徵稿吸引了你，你想先弄懂它在想什麼，再去管截稿日。這件事沒有命令，直接說就好。

```
> 陪我讀這則徵稿：Imaginary Journal of Repair 的「Good Enough」。[連結或貼上原文]

< 哪一句讓你停下來？

> 講有人一直讓老機器繼續運轉的那句。

< 原文的意思是：它反對把修理只當成恢復正常的一個步驟。你也是這樣讀的嗎？
```

接下來一次走一步：這則徵稿把什麼當成理所當然、是誰在問、這個題目在那本期刊裡常不常見，以及你怎麼看。
它不會替你想題目；覺得「不適合我」就停在那裡，也很好。步驟寫在
[close_reading.md](../../skills/journal-atlas/references/close_reading.md)（英文）。
