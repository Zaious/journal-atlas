# Journal Atlas

> 🌐 **Languages**: [English](README.md) | 繁體中文

[![License: CC BY-SA 4.0](https://img.shields.io/badge/Content-CC%20BY--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-sa/4.0/)
[![License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE-CODE)
[![Schema](https://img.shields.io/badge/Schema-v1.3-green.svg)](skills/journal-atlas/TEMPLATE.md)
[![Status](https://img.shields.io/badge/Status-Pre--release%20(seeding)-orange.svg)](#%E7%89%88%E6%9C%AC%E8%88%87%E5%93%81%E8%B3%AA%E5%88%86%E5%B1%A4-tier-system)

### ▶ [立刻試用 — journal-atlas.chroniclecore.com](https://journal-atlas.chroniclecore.com/zh-hant/)

貼上摘要，拿到帶引註的推薦。不用註冊、不用安裝。跑的是跟下面那個 skill
完全相同的知識庫與評分程式碼。

<img src="docs/media/readme-hero.zh-Hant.png" width="720" alt="一篇論文的兩句描述，下面是排好順序的三本期刊，每本附契合分數，以及這個分數有多少比例有實際資料。">

*用一篇範例論文實際跑出來的篩選結果（語料版本 `jcdl2026-59-gcd10978`，2026-11-25）。長條表示這個分數有多少比例有實際資料可依據。*

**一個開放的知識庫，收錄那些決定投稿能否撐過審查、卻沒有任何期刊索引會記錄的資訊——以及讀取這些資訊的 agent skill。**

實際被嚴格執行的字數上限、作者付不起的費用、沒人提起的倫理審查要求、審稿人群怎麼看待你的方法：這些就是學術期刊的**軟性元資料（soft metadata）**。以主題比對為主的推薦工具看不到它，語言模型則會用流暢的猜測填補空缺。在這裡，AI 依一條規則完成第一輪蒐集——有來源 URL 的事實，或附上原因的空白——每個 entry 帶有一個 Tier，標示它的證據被查核到什麼程度；投過稿或審過稿的人，可以確認、修正或補上只有他們才知道的事（`/ja-validate`）。內容封裝為 agent skill，可在 Claude Code、Claude Desktop、ChatGPT 安裝。

*生成式資訊應用（generative information access）的一個示範案例，且模型不碰排序：* AI 先把證據收進資料庫；硬性條件、評分與證據涵蓋率由程式碼計算；AI 再解釋留下來的候選，需要時也能比較。 [論文](https://doi.org/10.1145/3805696.3846515) · [線上示範](https://journal-atlas.chroniclecore.com/zh-hant/)

> **分層名稱的限制（2026-11-22）：** 第一手人類報告：<!--n:total-->537<!--/n--> 筆中 <!--n:first_hand-->12<!--/n--> 筆含有（`### First-hand reports` 小節的紀錄，或 `personal experience 年份`、`contributed by @帳號`），其中 <!--n:first_hand_public_log-->12<!--/n--> 筆引自作者本人公開的投稿紀錄（`via: public log <網址>`），而非貢獻者親自寫入；兩種都沒有人核實過。三種分層都是維護者與 AI 協作寫成，尚無外部貢獻者。Sourced（有附來源）指「宣稱附有具體數字與來源」，不是「有人驗證過」；Estimated（估計值）指它改編自同類期刊的共通常識、並非逐刊查證，也不是有人審過這一筆。詳見 [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md)。
>
> 2026-11-24 之前這兩層叫 Tier 1 與 Tier 2；JCDL 2026 論文（tag `jcdl2026`）沿用舊名。這些名稱不代表有人驗證過任何內容。

> **狀態（2026-07）：Pre-release。** 399 個種子 entries：379 篇期刊跨 9 個領域
> （新增 `philosophy/`）+ 20 個會議跨 4 個子領域（HCI / ML / NLP / Data Mining）。
> 品質分層：**11 Sourced**（有附來源）· **152 Estimated**（估計值）·
> **236 AI-Researched**（v2 覆蓋優先轉向、逐刊 AI 研究並附 signal_quality）· **0 Skeleton**。
> Schema **v1.3** — 新增 `Venue type` 欄位 + `Conference Specifics` 區塊。
> 另外 8 個 Society Registry entries（`references/societies/`，schema `society-v1`）
> 涵蓋 ACM SIGCHI / SIGACCESS / ACL / APS / APA / Cell Press / Nature Portfolio / PLOS。
> 見 [版本與品質分層](#%E7%89%88%E6%9C%AC%E8%88%87%E5%93%81%E8%B3%AA%E5%88%86%E5%B1%A4-tier-system) 與 [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md)。

---

## 快速開始

```bash
# 1. 安裝（Claude Code 主 session）
/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas
# 重啟 Claude Code

# 2. 自然提問
/ja-recommend
> 「我有一篇 12,000 字、研究 embodied cognition 的理論論文。
>   沒有 IRB，沒有 APC 預算。請推薦適合的期刊。」
```

你會得到帶有資料庫證據引用的排序推薦、硬性條件淘汰結果、拒稿後備鏈條與戰略註記。

### 不用安裝就能試

[`demo/`](demo/) 是一個小型網頁 app，跑的是 skill 使用的同一條管線：自由描述 →
`fit_score.py` 掃過全部 399 篇 → 串流輸出推薦。三個階段、無資料庫、請求之間不留存任何東西。

它直接重用未經修改的 `fit_score.py`，而不是把評分邏輯重寫一遍；後端可跑 Gemini 或
Claude（`.env` 裡的 `LLM_PROVIDER` 決定）。每個候選以可展開的卡片呈現，帶著它的證據
tier 與真實的引註文章數——這是「推薦來自可查核的紀錄、而非模型記憶」的可見證明。

安裝與啟動說明見 [demo/README.md](demo/README.md)。

---

## 安裝方式

### Option 1：Claude Code via plugin marketplace（推薦）

在 Claude Code **主 session**（不是 worktree 子 session——那種環境不開放 `/plugin`）：

```
/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas
```

重啟 Claude Code。兩個 skill（`journal-atlas` + `journal-atlas-contribute`）與所有 8 個 slash command 隨即可用。

### Option 1b：Claude Code via 手動 `git clone`（fallback）

如果你在 worktree session 或環境沒有 `/plugin`：

```bash
# Windows PowerShell
git clone https://github.com/Zaious/journal-atlas.git $HOME\.claude\plugins\journal-atlas

# macOS / Linux
git clone https://github.com/Zaious/journal-atlas.git ~/.claude/plugins/journal-atlas
```

重啟 Claude Code。Plugin（skills + commands）就會可用。

### Option 2：Claude Desktop

1. Clone 本 repo：`git clone https://github.com/Zaious/journal-atlas.git`
2. 在 Claude Desktop 新建一個 Project
3. 把 `skills/journal-atlas/references/journals/` 下的 `.md` 檔上傳作為 Project Knowledge
4. 把 `skills/journal-atlas/SKILL.md` 內容貼進 Project Instructions
5. （可選）同樣方式加入 `skills/journal-atlas-contribute/SKILL.md`，啟用貢獻工作流

### Option 3：ChatGPT（GPT Builder）

1. Clone 本 repo
2. 從 repo root 跑 `cd skills/journal-atlas && python scripts/bundle_for_upload.py` —— 把 journal 檔案合併成符合 ChatGPT 20 檔上限的 bundles
3. 把 `dist/` 下的 bundles 上傳到 GPT 的 Knowledge 區
4. 把 `skills/journal-atlas/SKILL.md` 內容貼進 GPT Instructions

### Option 4：純瀏覽知識庫

在 GitHub 上瀏覽 [`skills/journal-atlas/references/journals/`](skills/journal-atlas/references/journals/)。每個期刊就是一份可讀的 Markdown 頁。不需要 AI。

不熟 SSCI、JCR 分區、APC、鑽石開放取用這些名詞？請看[名詞解釋](skills/journal-atlas/references/glossary.zh-Hant.md)。

---

## Skills 總覽

Plugin 包含**兩個 skill**，各自處理不同工作流：

- **`journal-atlas` —— 顧問（Advisor）。** 當你**有一篇論文、需要決策**時使用：推薦、比較、拒稿應對、結構化查詢、橫向探索。
- **`journal-atlas-contribute` —— 貢獻者（Contributor）。** 當你**有經驗想分享**時使用：驗證既有 entry、貢獻新期刊、生成可提交 PR 的 patch。

能力、entry-count-aware 設計與兩種貢獻模式見 [docs/zh-Hant/COMMANDS.md](docs/zh-Hant/COMMANDS.md#skills-總覽)。

---

## Slash Commands

所有命令都用 `ja-` 前綴避免 namespace 衝突。`$ARGUMENTS` passthrough 讓你能一行帶細節直接觸發。

| 命令 | 做什麼 |
|---|---|
| `/ja-recommend` | 完整 6 步推薦工作流。若你沒提供論文屬性，AI 會主動問。 |
| `/ja-compare` | 兩家以上指定期刊的 head-to-head 比較。 |
| `/ja-fallback` | 拒稿應對 —— 走特定期刊的 Rejection Fallback Chain。 |
| `/ja-query` | 結構化布林過濾 —— 跑 `scripts/query_journals.py` 並呈現表格。 |
| `/ja-similar` | 依演算法找跟目標最相似的期刊 —— 比人工策劃的 Rejection Fallback Chain 更廣。 |
| `/ja-related` | 找出特定期刊近期跟你關鍵字最相關的論文 —— 適合寫 cover letter 時引用。 |
| `/ja-contribute` | Cold Contribute 模式 —— 從零提出一個新期刊條目。 |
| `/ja-validate` | Validate & Augment 模式 —— 用你的經驗升級既有 entry。 |

範例與每個命令會回傳什麼，見 [docs/zh-Hant/COMMANDS.md](docs/zh-Hant/COMMANDS.md#slash-commands)。

---

## 工作流範例

端到端範例（對話與典型輸出）見 [docs/zh-Hant/WORKFLOWS.md](docs/zh-Hant/WORKFLOWS.md)：

1. [找一家適合你論文的期刊](docs/zh-Hant/WORKFLOWS.md#workflow-1找一家適合你論文的期刊) —— `/ja-recommend`
2. [比較指定期刊](docs/zh-Hant/WORKFLOWS.md#workflow-2比較指定期刊) —— `/ja-compare`
3. [拒稿應對](docs/zh-Hant/WORKFLOWS.md#workflow-3拒稿應對) —— `/ja-fallback`
4. [結構化查詢（條件過濾）](docs/zh-Hant/WORKFLOWS.md#workflow-4結構化查詢條件過濾) —— `/ja-query`
5. [找相似期刊（橫向探索）](docs/zh-Hant/WORKFLOWS.md#workflow-5找相似期刊橫向探索) —— `/ja-similar`
6. [cover letter 準備](docs/zh-Hant/WORKFLOWS.md#workflow-6cover-letter-準備) —— `/ja-related`
7. [貢獻你的投稿經驗](docs/zh-Hant/WORKFLOWS.md#workflow-7貢獻你的投稿經驗) —— `/ja-validate`

---

## 涵蓋範圍與收錄現況

**Journal Atlas 不是一個通用期刊資料庫。** 它是文獻版圖裡某一塊區域的深掘地圖：
質性與詮釋取向的人文社會科學，加上計算領域裡研究「人」的那部分。先看這張表，
再看任何一則推薦。

### 語料庫裡實際有什麼

399 篇 curated entries，截至 2026-07-30：

| 領域 | 篇數 | Sourced | Estimated | AI-Researched |
|---|---:|---:|---:|---:|
| 心理學 | 160 | 8 | 52 | 100 |
| 哲學 | 106 | 0 | 0 | **106** |
| HCI（期刊） | 60 | 0 | 30 | 30 |
| 認知科學 | 17 | 0 | 17 | 0 |
| 生物學 | 15 | 0 | 15 | 0 |
| HCI（會議） | 10 | 0 | 10 | 0 |
| 綜合型（*Nature*、*Science*、PNAS、PLOS ONE…） | 8 | 0 | 8 | 0 |
| ML 會議（NeurIPS、ICML、ICLR、AAAI、CVPR） | 5 | 0 | 5 | 0 |
| 醫學（*NEJM*、*Lancet*、*JAMA*、*BMJ*、*Annals*） | 5 | 0 | 5 | 0 |
| 質性方法 | 5 | 3 | 2 | 0 |
| NLP 會議（ACL、EMNLP、NAACL） | 3 | 0 | 3 | 0 |
| 物理 | 3 | 0 | 3 | 0 |
| 資料探勘會議（KDD、WWW） | 2 | 0 | 2 | 0 |

四個彼此相鄰的領域 —— 心理學、哲學、HCI、認知科學 —— 佔了**語料庫的 88%
（399 篇中的 353 篇）**。其餘全部是刻意挑選的稀疏樣本：五本綜合型頂刊、五本綜合
醫學期刊、主要的 ML/NLP 會議。它們是地標，不是覆蓋。

哪些領域查證為零、為什麼分佈長這樣、單篇 entry 有多完整，見 [docs/zh-Hant/COVERAGE.md](docs/zh-Hant/COVERAGE.md)。

---

## 版本與品質分層 Tier System

每個 entry 有兩個正交維度：

**Evidence Quality**（`Sourced` ↔ `Estimated`）—— Soft Metadata 宣稱有沒有附來源（不是「有沒有人驗證過」；目前沒有任何一筆經人驗證）。

**Completeness**（`Skeleton` ↔ filled）—— Soft Metadata 是否已被書寫。

生命週期：

```
Skeleton ──[依同類期刊常識書寫 Soft Metadata]──► Estimated
（尚無分層標記，> [!NOTE] banner）   （> [!WARNING] banner）
                                              │
                              [證據累積：文章計數、
                               來源 URL、第一手經驗]
                                              ▼
                                          Sourced
                                        （無 banner）
```

當前分佈：**11 Sourced · 152 Estimated · 236 AI-Researched · 0 Skeleton = 共 399**（379 期刊 + 20 會議）。

與 tier 無關的另一層標記：14 篇帶有**出版狀態橫幅**——12 篇經查證已停刊或更名（每篇都寫明後繼刊，讓被拒的稿子有地方去），2 篇標為休眠（十餘年查無出刊，但也查不到停刊公告）。推薦一個根本無法收稿的刊物，浪費的是作者要不回來的時間，所以這些寧可標記也不默默排進名次。AI-Researched 是 v2 覆蓋優先轉向引入的第三種證據基礎，見 [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md#a-third-evidence-basis-ai-researched-2026-07)。

完整方法論與升級路徑見 [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md)。

---

## 這一路是怎麼走到這裡的

問任何一個夠強的模型「我這篇該投哪裡」，你會拿到該領域最有名的幾本刊，而且不管模型是否真的知道這本刊，語氣一樣篤定；真正決定結果的費用預算、字數上限、倫理審查、審稿人群，沒有一份是機器讀得到的。
Journal Atlas 2026-05-12 起步，是一個研究者拿自己的投稿問題做的 dogfood（22 → 163 篇）；2026-07-13 轉向廣度（ISSN spine 加上 AI 研究 pipeline，同一天從 163 篇到 399 篇）；接著花十天找出它哪裡錯了，2026-07-31 公開。
2026-12-16 起，第二個 AI agent —— [Muse](https://muse.ai/) 上的 **Meta** —— 負責社群研究並開 pull request，每個 PR 都先對照來源審查，再由維護者決定合併什麼（[英文說明](docs/HISTORY.md#2026-12-16--12-17-a-second-agent-doing-the-legwork)）。

完整歷史（依 commit 日期）見 [docs/zh-Hant/HISTORY.md](docs/zh-Hant/HISTORY.md)。

---

## 自動化 Scripts

`skills/journal-atlas/scripts/` 下的 Python 3.10+ scripts，MIT 授權。各自做什麼見 [docs/zh-Hant/SCRIPTS.md](docs/zh-Hant/SCRIPTS.md)（目前的完整清單見英文版 [docs/SCRIPTS.md](docs/SCRIPTS.md)）；設定見 [scripts/README.md](skills/journal-atlas/scripts/README.md)。

---

## 貢獻：真正有用的兩件事

上面那張覆蓋表已經把兩個洞講精確了，而它們需要兩種不同的協助。其他都是次要的。

兩個洞的具體內容見 [docs/zh-Hant/CONTRIBUTING_PATHS.md](docs/zh-Hant/CONTRIBUTING_PATHS.md)。

### 路徑一 —— 把你整個領域帶進來，用我們用過的方法

**這是槓桿最大的貢獻，而且它不是一本一本填的苦工。** 2026-07-13 那次 236 篇的
擴張是**一次** AI 研究執行跑過一份目標清單，而那套程序是公開的，你可以把它指向
你自己的領域：[**WO2_SOFT_METADATA_BATCH.md**](docs/workorders/WO2_SOFT_METADATA_BATCH.md)。

步驟，以及決定這是幫忙還是傷害的兩條規則，見 [docs/zh-Hant/CONTRIBUTING_PATHS.md](docs/zh-Hant/CONTRIBUTING_PATHS.md#路徑一--把你整個領域帶進來用我們用過的方法)。

### 路徑二 —— 回填只有你知道的那部分

**如果你投過或審過某本期刊，你手上握有這個專案用任何其他方式都拿不到的資料。** `/ja-validate <journal name>` 會用對話訪談你，然後把 PR-ready 的 patch 寫進 `dist/`。**一本期刊就是實質貢獻。**
它會問哪些問題、你的說法跟現有 entry 牴觸時怎麼處理，見 [docs/zh-Hant/CONTRIBUTING_PATHS.md](docs/zh-Hant/CONTRIBUTING_PATHS.md#路徑二--回填只有你知道的那部分)。

### 其他路徑

- **`/ja-contribute`** —— 從零冷啟一篇新 entry
- **[Submission Experience report](.github/ISSUE_TEMPLATE/submission-experience.md)** —— 結構化的投稿後回顧 issue
- **傳統 PR** —— 複製 [`TEMPLATE.md`](skills/journal-atlas/TEMPLATE.md)，填你知道的，其餘留白
- **指出某篇寫錯了** —— 見[覺得關於某期刊的描述有誤？](#%e8%a6%ba%e5%be%97%e9%97%9c%e6%96%bc%e6%9f%90%e6%9c%9f%e5%88%8a%e7%9a%84%e6%8f%8f%e8%bf%b0%e6%9c%89%e8%aa%a4)

品質標準、命名規範與審查指引見 [CONTRIBUTING.md](CONTRIBUTING.md)。唯一不可談判
的那條：**空白勝過猜測。**

### 覺得關於某期刊的描述有誤？

Soft Metadata 會對真實、具名的期刊做主觀描述——審稿文化、框架期待、政治
傾向等。如果某項描述不準確，有正式的更正管道：開一則
[Dispute a Claim](.github/ISSUE_TEMPLATE/dispute-claim.md) issue。任何人都可以
提出，編輯或讀者一視同仁，判斷依據是提出的證據而非提出者的身分。爭議處理
期間，該條目會掛上 `Disputed` 標記並指明爭議欄位，確保該項聲稱不會被呈現得
跟無爭議的一樣有把握。

完整政策（適用範圍、處理結果、回應時效承諾）見
[docs/GOVERNANCE.md](docs/GOVERNANCE.md)。

---

## 使用案例

完整多輪對話 transcript，端到端展示 skill 能做什麼：

- **[Self-State Dynamics in Altered-State Autoethnography](use-cases/self-state-altered-states-autoethnography.md)**（EN）/ **[自我狀態動力學 vs 改變意識狀態自我民族誌](use-cases/zh-Hant/self-state-altered-states-autoethnography.md)**（繁中）—— 8 輪對話涵蓋推薦、條件變更、拒稿應對、比較裁決、超出 coverage 誠實處理

[`use-cases/`](use-cases/) 內含貢獻 case study 的 template 與投稿指引。

---

## 這個 repo 不做的事

- **不是期刊排名工具。** 我們提供 metadata，你決定優先序。
- **不是 predatory journal 黑名單。** 用 [Cabells](https://www2.cabells.com/)。
- **不是 Scimago / JCR 的替代品。** 我們把它們的量化指標當輔助；我們的價值是那些沒有的軟性元資料。
- **不是論文發現工具。** 跨網路找跟你研究相關的論文，請用 [Connected Papers](https://www.connectedpapers.com/)、[Research Rabbit](https://www.researchrabbit.ai/)、[Litmaps](https://www.litmaps.com/) 或 [Semantic Scholar](https://www.semanticscholar.org/)。我們的 `/ja-related` 只在**指定期刊內**找相關論文 —— 適合 cover letter 準備。

---

## 鄰近工具

Journal Atlas 跟以下工具搭配良好 —— 每個工具回答不同問題：

| 工具 | 回答什麼問題 |
|------|------------|
| **Journal Atlas**（本 repo）| 「哪個期刊適合我這篇論文，投過去會碰到什麼？」 |
| [B!SON](https://service.tib.eu/bison/) | 「給定 abstract，哪些 OA 期刊演算法上 match？」 |
| [Cabells](https://www2.cabells.com/) | 「這家期刊是 predatory 嗎？」 |
| [Scimago](https://www.scimagojr.com/) / [JCR](https://jcr.clarivate.com/) | 「這家期刊的書目計量排名？」 |
| [Connected Papers](https://www.connectedpapers.com/) | 「跟我的關鍵論文叢聚的有哪些？」 |
| [Research Rabbit](https://www.researchrabbit.ai/) | 「我這篇的智識鄰域長什麼樣？」 |
| [Semantic Scholar](https://www.semanticscholar.org/) | 「這個主題的全網文獻有哪些？」 |

典型工作流會混用幾個：

1. 用 B!SON 發現候選期刊
2. 讀 Journal Atlas 條目，了解該期刊軟性條件
3. 用 Cabells 交叉確認非 predatory
4. 用 `/ja-related` 在選定期刊內找要引用的論文

---

## 譜系 Lineage

Journal Atlas 立基於 20 年期刊推薦器的傳統，從 JANE（2007）到 B!SON；特別感謝 Mark E. Eaton 的 [Open Journal Matcher](https://github.com/MarkEEaton/open-journal-matcher)，它在 2022 年下線時邀請後人接手。
這些系統、本專案欠 OJM 的，以及 Journal Atlas 加進譜系的三件事，見 [docs/zh-Hant/LINEAGE.md](docs/zh-Hant/LINEAGE.md)。

我們跟 B!SON 互補，不競爭。用 B!SON 發現候選 OA 期刊，再讀 Journal Atlas 該期刊頁面，了解投稿*實際上*會碰到什麼。完整資料來源與參考資料見 [INSPIRATION.md](INSPIRATION.md)。

---

## 致謝

**創始作者**：Meng-Han Lee（[Zaious](https://zaious.dev/)），獨立 HCI 研究者、AI Agent Architect。[Agentic Social Affordance Framework (ASAF)](https://doi.org/10.5281/zenodo.19652278) 的提出者。

**AI Agent Team**：ChronicleCore —— 在 Zaious 主導下協作的多 agent 系統。架構師：Cardinal（樞機師 / Yui）。其他成員會隨貢獻陸續列名。完整團隊與貢獻者名冊見 [AUTHORS.md](AUTHORS.md)。

由研究者打造、為研究者打造、由社群維護。

影響本專案設計的工具、論文、概念完整列表見 [INSPIRATION.md](INSPIRATION.md) —— 包括 ScienceClaw venue-templates 語料庫，為若干 entries 貢獻了 Format 與家族層 Soft Metadata 內容。

---

## 授權

Journal Atlas 採**雙 libre/open 授權**模式：

- **內容**（Markdown 檔、期刊條目、文件、模板）—— [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/)（CC BY-SA 4.0）—— 與 Wikipedia 採用相同的 copyleft 授權。
- **程式碼**（`skills/journal-atlas/scripts/` 下所有檔案）—— [MIT License](LICENSE-CODE)

**所有使用都必須保留 attribution。** 偏好引用格式見 [CITATION.cff](CITATION.cff)，完整作者清單見 [AUTHORS.md](AUTHORS.md)。

**ShareAlike（copyleft）保護知識共享。** 你可以為任何目的（包括商業用途）分享與修改 Journal Atlas 的內容，但衍生作品必須以同樣的 CC BY-SA 4.0 授權釋出。這阻止了專屬軟體的吸收，確保知識庫真正自由。

此雙授權模式與 Free Software Foundation 的 Four Freedoms、Open Source Initiative 的 Open Source Definition、以及 Creative Commons 的 Definition of Free Cultural Works 對齊。

**合作與整合** —— 若你需要超越授權範圍的深度合作（客製化資料集、長期整合等），請聯絡 **Meng-Han Lee：zaious.design@gmail.com**。

完整授權細節：[LICENSE](LICENSE) | [LICENSE-CODE](LICENSE-CODE)
