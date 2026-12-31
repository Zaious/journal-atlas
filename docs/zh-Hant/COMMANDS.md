# Skills 與 Slash Commands

Plugin 有兩個 skill，以及八個通往它們的命令。不用命令、直接用平常的話問也可以。

## Skills 總覽

### `journal-atlas`：顧問（Advisor）

有論文、需要做決定時用：推薦、比較、拒稿後的下一步、條件篩選、找相似期刊。

它會
- 套用硬性條件：出版狀態、語言、字數上限、費用預算、OA 需求、AI 政策、倫理審查
- 用 `scripts/fit_score.py` 依六個維度排序剩下的刊物，並說明每個分數有多少建立在資料上
- 把最佳候選的條目整篇讀完並引用
- 用同樣的條件檢查推薦刊物的後備選項
- 說明每個說法的來源；條目沒寫的就留作未知

知識庫有 <!--n:total-->1013<!--/n--> 篇條目，無法一次讀完，所以 skill 一定先排序或
篩選。條目用 OpenAlex 的名稱記錄主題。你可以用一般的詞：skill 會把它們
換成這些名稱，並告訴你用了哪些。

**已停刊**或**不開放投稿**的刊物絕不推薦。有兩種會留在結果裡並附警告：
**暫停收稿至某日**的刊物，以及**可能停擺**的刊物（找不到近期的期數，請先確認它收稿）。

如果你在提問時講到自己在某本刊物的親身經驗（投稿、審稿、實際被收的費用），skill 會先回答
你的問題。回答完之後，它可能問一次：願不願意把這段經驗整理成一則第一手回報。你說不要、
或直接繼續問別的，它就不會再問。你說好的話，草稿只包含你講過的內容；你會先看到全文，再由你自己貼到表單送出。

### `journal-atlas-contribute`：貢獻者（Contributor）

有某本期刊的經驗想分享時用。不需要 GitHub 帳號。

| 模式 | 何時用 | 流程 |
|------|--------|-----|
| **Mode B：Validate & Augment**（建議） | 該刊已有條目 | AI 讀條目，逐條引述其中的說法，記下你確認、修正或補充的內容與年份，寫成 patch。 |
| **Mode A：Cold Contribute** | 該刊沒有條目 | 你願意的話，AI 先從 OpenAlex 收集事實，再訪談你，寫成完整條目。 |

結果存成 `dist/patch_<slug>_<date>.md` 或 `dist/contributed_<slug>.md`。接著由你自己送出：
貼到[表單](https://journal-atlas.chroniclecore.com/zh-hant/contribute/)，或開 pull request。
skill 不會送出任何內容。維護者決定之前，什麼都不會公開。

## Slash Commands

命令的全名以 plugin 名稱開頭，例如 `/journal-atlas:ja-recommend`。在選單裡輸入
`/ja-` 就找得到。命令後面寫的內容會一併傳入。

下面的範例只列提問，不列結果，因為結果會隨知識庫改變。

### Advisor commands（路由到 `journal-atlas` skill）

#### `/journal-atlas:ja-recommend`

完整的推薦流程。缺什麼會問：主題、方法、長度、語言、費用預算、OA 需求、AI 對文字做了什麼
（沒有、潤飾或起草）、倫理審查、敏感內容。

```
/journal-atlas:ja-recommend 7,000 字的英文訪談研究，主題是護理師如何使用排班 app。
已通過倫理審查。沒有費用預算，可以接受付費牆。AI 只改過文法。
```

**你會拿到**：排序清單，附引用的證據、風險、各路徑的費用、證據覆蓋率與後備刊物；
以及考慮過但淘汰的刊物表，附理由。

#### `/journal-atlas:ja-compare`

比較你指定的兩本以上期刊。

```
/journal-atlas:ja-compare Behaviour & Information Technology 和 Interacting with Computers，
同一篇論文，但必須立即開放近用
```

**你會拿到**：依維度的表格（主題、方法、AI 政策、字數上限、費用、禁止公開期、審稿文化、
敏感主題），每本期刊有一個結論。

#### `/journal-atlas:ja-fallback`

被拒之後投哪裡。

```
/journal-atlas:ja-fallback Teaching and Teacher Education 拒了我對教師閱讀習慣的問卷調查。
審稿人認為樣本太小。9,000 字，沒有費用預算。
```

**你會拿到**：該刊後備期刊（Rejection Fallback Chain）裡的刊物，每一本都用你論文的條件檢查過，
以及投下一本前該改什麼的建議。不是每筆條目都有登錄後備期刊；沒有的話 skill 會直說，並改提
相似期刊。

#### `/journal-atlas:ja-query`

由 `scripts/query_journals.py` 產生的篩選清單，AI 不加判斷。

```
/journal-atlas:ja-query 字數上限 10,000 以上的 Sage 期刊
/journal-atlas:ja-query 訪談研究接受度 3/5 以上的期刊
/journal-atlas:ja-query 收中文稿件的期刊
/journal-atlas:ja-query HCI 期刊，依 h-index 排序
```

**你會拿到**：一張表。條目沒寫該項數值的刊物不會在表裡；回答會說有幾本只因為這個
原因被略去。「HCI」指期刊；要研討會請直接說。條目一律不收影響係數的數字，
多數條目也沒有分區（quartile）與接受率，所以「Q1 期刊」清單離完整很遠。

#### `/journal-atlas:ja-similar`

從條目計算出與某本期刊相似的期刊。

```
/journal-atlas:ja-similar 哪些期刊最像 Behaviour & Information Technology？列十本。
```

**你會拿到**：排序清單，附各維度的貢獻（主題、方法、出版商、OA 模式、h-index、字數上限、
AI 政策、禁止公開期）。比較時不考慮你論文的條件。

#### `/journal-atlas:ja-related`

某本期刊裡符合你關鍵字的論文，用於 cover letter，或看該刊是否還在刊登你的主題。
會透過網路讀 OpenAlex。不需要金鑰。

```
/journal-atlas:ja-related Journal of Medical Internet Research 近 5 年談護理師與
排班（nurses、scheduling）的論文
```

**你會拿到**：排序的論文，附標題、作者、年份、引用數與 DOI；要貼上時可輸出 Markdown。

### Contributor commands（路由到 `journal-atlas-contribute` skill）

#### `/journal-atlas:ja-validate`

用你的經驗改進既有條目。**這是最有用的貢獻**：很少條目帶有第一手回報。

```
/journal-atlas:ja-validate 我去年投過 Teaching and Teacher Education。
```

#### `/journal-atlas:ja-contribute`

新增一本還沒有條目的期刊。

```
/journal-atlas:ja-contribute 我想替一本我發表過的期刊新增條目。
```

兩者都把結果存進 `dist/`，並給你要貼到表單的文字。不想被訪談的話，直接用
[表單](https://journal-atlas.chroniclecore.com/zh-hant/contribute/)。
