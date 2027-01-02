# Journal Atlas

> 🌐 **Languages**: [English](README.md) | 繁體中文

[![License: CC BY-SA 4.0](https://img.shields.io/badge/Content-CC%20BY--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-sa/4.0/)
[![License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE-CODE)
[![Schema](https://img.shields.io/badge/Schema-v1.3-green.svg)](skills/journal-atlas/TEMPLATE.md)
[![Status](https://img.shields.io/badge/Status-Pre--release%20(seeding)-orange.svg)](#%E7%89%88%E6%9C%AC%E8%88%87%E5%93%81%E8%B3%AA%E5%88%86%E5%B1%A4-tier-system)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22272330.svg)](https://doi.org/10.5281/zenodo.22272330)

**一個開放的知識庫，記錄決定投稿能不能撐過審查、卻沒有任何期刊索引會記的事。附一個 agent skill，依這些資料跨出版社推薦投稿去處，並說明每個分數有多少資料可依據。它不由任何出版社經營，任何人都可以分叉（fork）一份帶走。**

例如：字數上限是不是真的嚴格執行、作者要付多少錢、收不收 AI 起草的稿、審稿人怎麼看待你的方法。這些叫做**軟性元資料（soft metadata）**。由 AI 蒐集，規則只有一條：每項事實附來源網址，查不到就留白並寫明原因。

### ▶ [立刻試用 — journal-atlas.chroniclecore.com](https://journal-atlas.chroniclecore.com/zh-hant/)

貼上摘要，拿到附來源的排序清單。不用註冊、不用安裝。

<img src="docs/media/readme-hero.zh-Hant.png" width="720" alt="一篇論文的兩句描述，下面是排好順序的三本期刊，每本附契合分數，以及這個分數有多少比例有實際資料。">

*用一篇範例論文實際跑出來的篩選結果（語料版本 `jcdl2026-585-g18f50829`，2026-12-25）。長條表示這個分數有多少比例有實際資料可依據。*

## 怎麼運作

```mermaid
flowchart LR
    A["你的論文，<br>用自己的話描述"] --> B["AI 讀成條件：<br>主題、方法、<br>字數、預算"]
    B --> C["Python 程式<br>刪掉不符合的，<br>再把其餘的排序"]
    C --> D["AI 解釋結果"]
    E[("每個期刊或會議<br>一個 Markdown 檔，<br>放在 Git 裡")] --> C
    E --> D
```

排名不是 AI 決定的。每個分數都附上有多少比例有資料可依據，缺的資料就寫缺。（[論文](https://doi.org/10.1145/3805696.3846515)，JCDL 2026：生成式資訊應用（generative information access）的示範案例，模型不碰排序。）

**收了什麼**：共 <!--n:total-->1104<!--/n--> 筆，<!--n:journals-->1049<!--/n--> 本期刊、<!--n:conferences-->55<!--/n--> 個會議，以心理學、哲學、人機互動最多。內容由 AI 在維護者的指示下依公開來源整理，沒有人逐筆核對過；<!--n:first_hand-->11<!--/n--> 筆附有第一手報告。其中有 66 本列入台灣的核心期刊名單（TSSCI 或 THCI），63 本收中文稿（2026-12-25 從條目計數）。

**沒收什麼**：軟體工程、化學，以及數學教育以外的數學，一本都沒有；地球科學、法律、物理、護理與遊戲研究各只有幾本。[各領域的數字](#收得很少或沒有收的領域)。

## 使用或自己執行

- **用網站**：[journal-atlas.chroniclecore.com](https://journal-atlas.chroniclecore.com/zh-hant/)，什麼都不用設定。
- **裝進你自己的 AI 工具**：Claude Code 的 plugin、claude.ai 的 skill，或給 ChatGPT 用的一組檔案。見[安裝方式](#安裝方式)。
- **只加一個網址，不用安裝**：把 `https://api.journal-atlas.chroniclecore.com/mcp` 加進 Claude 或 ChatGPT。[怎麼連接](https://journal-atlas.chroniclecore.com/zh-hant/connect/)。
- **在自己的電腦上跑**：計分只需要 Python 3.10 以上，不用 API key，也不用另裝套件。

```bash
git clone https://github.com/Zaious/journal-atlas.git
cd journal-atlas
python skills/journal-atlas/scripts/fit_score.py --topics "Usability and User Interface Design" --methodology qualitative --word-count 7000 --apc-budget 0
```

想自己架網站，見 [demo/README.md](demo/README.md)（英文；需要 Python 3.11 以上、Node 18 以上與模型的 API key）。

**發現寫錯了，或有某本期刊的投稿經驗？** 填[表單](https://journal-atlas.chroniclecore.com/zh-hant/contribute/)（不用帳號），或開 issue。[其他貢獻方式](#貢獻真正有用的兩件事)。

> **狀態（2026-12）：Pre-release。** **<!--n:sourced-->114<!--/n--> Sourced**（每項宣稱附來源）· **<!--n:ai-->981<!--/n--> AI-Researched**（查得到的附來源，查不到就留白）· **<!--n:estimated-->0<!--/n--> Estimated**（依同類期刊推估）· **<!--n:skeleton-->9<!--/n--> Skeleton**（只有結構欄位）。任何一層都不代表有人驗證過該筆內容，見[版本與品質分層](#%E7%89%88%E6%9C%AC%E8%88%87%E5%93%81%E8%B3%AA%E5%88%86%E5%B1%A4-tier-system)。JCDL 2026 論文描述的是 tag `jcdl2026` 當時的 399 筆。

---

## 已發表的版本

語料庫會持續增加，論文裡的數字不會。因此，論文所描述的狀態有 tag 與封存；線上示範也會
標明目前使用的是哪一個 commit。讀者看到不同的數字時，就能分辨是「後來的版本」，還是
「論文寫錯了」。

**Meng-Han Lee. 2026. Journal Atlas: Venue Fit Scoring Under Incomplete
Evidence, and the Corpus Method It Requires.** ACM/IEEE Joint Conference on
Digital Libraries (JCDL 2026), Demonstrations track.

| | |
|---|---|
| 論文描述的狀態 | tag [`jcdl2026`](https://github.com/Zaious/journal-atlas/releases/tag/jcdl2026) |
| 封存的快照 | [10.5281/zenodo.22272331](https://doi.org/10.5281/zenodo.22272331) |
| 引用整個專案 | [10.5281/zenodo.22272330](https://doi.org/10.5281/zenodo.22272330)：永遠指向最新的 release |

論文量測的每個數字，都能從這個 tag 重現：

```sh
git checkout jcdl2026
python skills/journal-atlas/scripts/coverage_by_tier.py   # 表 1
cat docs/ENTAILMENT_AUDIT.md                              # 第 4 節的稽核
```

要指論文所報告的狀態，請用**版本** DOI；要指整個專案，請用**概念** DOI。兩者只差一個
數字，用錯了也不會有任何提示：概念 DOI 會跟著最新的 release 走，引用它的文獻日後就會
對不上原本要佐證的數字。

---

## 快速開始

以下在 Claude Code 的對話框輸入，不是在終端機。先安裝 plugin：

```text
/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas
```

重啟 Claude Code，然後提問：

```text
/journal-atlas:ja-recommend 我有一篇英文 7,000 字的訪談研究，談護理師如何使用
排班 app。有倫理審查許可，沒有費用預算。請推薦適合的期刊。
```

你會得到帶有資料庫證據引用的排序推薦、硬性條件淘汰結果與投稿建議。條目有登錄拒稿後的後備期刊時也會列出；多數條目還沒有登錄。只要期刊登錄的主題有一項符合你的論文，就會排在前面；沒有符合主題、或沒有主題資料的期刊排在後面（[規則與測試方式](docs/status/TOPIC_SHARE_2026-12.md)，英文）。主題符合的刊物裡，費用超出預算、要靠機構協議或減免才付得起的，排在你負擔得起的之後。條目對你的題目涵蓋不足時，結果會先說明。

### 不用安裝就能試：**[journal-atlas.chroniclecore.com](https://journal-atlas.chroniclecore.com/zh-hant/)**，免註冊、免安裝

[`demo/`](demo/) 是這個網站的程式，跑的是 skill 使用的同一條管線：自由描述 →
`fit_score.py` 掃過每一筆 → 串流輸出推薦。三個階段、無資料庫，你貼上的內容不會在請求之間留存。

它直接重用未經修改的 `fit_score.py`，而不是把評分邏輯重寫一遍；後端可跑 Gemini 或
Claude（`.env` 裡的 `LLM_PROVIDER` 決定）。每個候選以可展開的卡片呈現，帶著它的證據
tier 與真實的引註文章數——這是「推薦來自可查核的紀錄、而非模型記憶」的可見證明。

安裝與啟動說明見 [demo/README.md](demo/README.md)（英文）。

---

## 安裝方式

### Option 1：Claude Code via plugin marketplace（推薦）

在 Claude Code 的 session 裡：

```
/plugin marketplace add Zaious/journal-atlas
/plugin install journal-atlas@journal-atlas
```

如果該 session 沒有 `/plugin` 命令，在終端機執行同樣兩步：

```bash
claude plugin marketplace add Zaious/journal-atlas
claude plugin install journal-atlas@journal-atlas
```

之後要更新：`claude plugin marketplace update journal-atlas`，再執行 `claude plugin update journal-atlas@journal-atlas`。

重啟 Claude Code。兩個 skill（`journal-atlas` + `journal-atlas-contribute`）與所有 8 個 slash command 隨即可用。命令前面要加 plugin 名稱：`/journal-atlas:ja-recommend`。

### Option 1b：Claude Code via 手動 `git clone`（fallback）

請 clone 到 **skills** 資料夾；Claude Code 會從那裡載入整個 plugin，包括命令：

```bash
# Windows PowerShell
git clone https://github.com/Zaious/journal-atlas.git $HOME\.claude\skills\journal-atlas

# macOS / Linux
git clone https://github.com/Zaious/journal-atlas.git ~/.claude/skills/journal-atlas
```

重啟 Claude Code。要更新時，在該資料夾執行 `git pull`。

### Option 2：claude.ai

1. Clone 本 repo：`git clone https://github.com/Zaious/journal-atlas.git`
2. 在 repo 根目錄執行 `python skills/journal-atlas/scripts/package_for_claude_ai.py`（Python 3.10+，不需另裝套件）。它會產生 `dist/journal-atlas-claude-ai-skill.zip`，內含顧問 skill、全部條目與評分程式
3. 在 claude.ai 的設定中開啟程式碼執行，再上傳 ZIP：**Plugins → Add → Upload plugin**；側邊欄若仍顯示 **Customize**，則是 **Customize → Skills → + → Create skill → Upload a skill**（[Anthropic 的說明](https://support.claude.com/en/articles/12512180-using-skills-in-claude)）

這個 ZIP 只含顧問 skill。想分享你對某本期刊的了解，請用[網站上的表單](https://journal-atlas.chroniclecore.com/zh-hant/contribute/)，或在 Claude Code 使用 plugin。

### Option 3：ChatGPT

1. Clone 本 repo
2. 在 repo 根目錄執行 `python skills/journal-atlas/scripts/bundle_for_upload.py`。它會把全部條目併成最多 20 個檔案，放在 `dist/chatgpt/`；若你的方案檔案上限較低，用 `--max-files 5` 併成較少、較大的檔案
3. 在 ChatGPT 建立一個專案，把 `dist/chatgpt/INSTRUCTIONS.txt` 的內容貼進專案指示
4. 把同一個資料夾裡的 `.md` 檔上傳到該專案，一次最多 10 個

ChatGPT 會讀條目，但不會執行評分程式，所以它給的順序是模型的判斷，不是計算出來的分數。

### Option 4：用網址連接 AI 助理（MCP）

不用 clone，也不用安裝：在 Claude 把 `https://api.journal-atlas.chroniclecore.com/mcp` 加成自訂連接器，或在 ChatGPT（Business、Enterprise、Edu）加成自訂 MCP 伺服器。在 Claude Code：

```bash
claude mcp add --transport http --scope user journal-atlas https://api.journal-atlas.chroniclecore.com/mcp
```

之後你的助理就能查期刊、研討會和開放中的徵稿，並拿到計算出來的分數；論文由它自己讀。步驟在[網站上](https://journal-atlas.chroniclecore.com/zh-hant/connect/)，工具說明在 [docs/zh-Hant/MCP.md](docs/zh-Hant/MCP.md)。

### Option 5：純瀏覽知識庫

在 GitHub 上瀏覽 [`skills/journal-atlas/references/journals/`](skills/journal-atlas/references/journals/)。每個期刊就是一份可讀的 Markdown 頁。不需要 AI。

編輯委員會（試行，20 種期刊與會議）：依各刊自己的頁面列出誰在哪個編委會，並附跨刊索引，見 [`data/editorial-boards/`](data/editorial-boards/)（英文）。

徵稿（第一版，可[依領域訂閱 RSS 或截止日行事曆](https://journal-atlas.chroniclecore.com/zh-hant/calls/#subscribe)，另有[每週整理](https://journal-atlas.chroniclecore.com/zh-hant/weekly/)）：開放中的特刊、研討會場次、工作坊與獎項，只記事實與來源網址，與條目分開存放，見 [`data/calls-for-papers/`](data/calls-for-papers/)（英文）。符合下列任一項才收：刊物或會議在本庫有條目；期刊在 JUFO 或挪威名冊列為 1 級以上；徵稿網頁在學校、機構或學會的網站上；PhilEvents 所列的主辦單位是登記在案的機構；研討會收錄於三份人工維護清單之一，並附官方頁。只在 OpenAlex 或 DOAJ 查得到刊名，不算數。

不熟 SSCI、JCR 分區、APC、鑽石開放近用這些名詞？請看[名詞解釋](skills/journal-atlas/references/glossary.zh-Hant.md)。

---

## Skills 總覽

Plugin 包含**兩個 skill**，各自處理不同工作流：

- **`journal-atlas` —— 顧問（Advisor）。** 當你**有一篇論文、需要決策**時使用：推薦、比較、拒稿應對、結構化查詢、橫向探索。
- **`journal-atlas-contribute` —— 貢獻者（Contributor）。** 當你**有經驗想分享**時使用：驗證既有 entry、貢獻新期刊、生成可提交 PR 的 patch。

能力、entry-count-aware 設計與兩種貢獻模式見 [docs/zh-Hant/COMMANDS.md](docs/zh-Hant/COMMANDS.md#skills-總覽)。

---

## Slash Commands

每個命令前面都要加 plugin 名稱 `/journal-atlas:`。在命令後面直接寫細節，可以省去開頭的提問。

| 命令 | 做什麼 |
|---|---|
| `/journal-atlas:ja-recommend` | 完整 6 步推薦工作流。若你沒提供論文屬性，AI 會主動問。 |
| `/journal-atlas:ja-compare` | 兩家以上指定期刊的 head-to-head 比較。 |
| `/journal-atlas:ja-fallback` | 拒稿應對 —— 走特定期刊的 Rejection Fallback Chain。 |
| `/journal-atlas:ja-query` | 結構化布林過濾 —— 跑 `scripts/query_journals.py` 並呈現表格。 |
| `/journal-atlas:ja-similar` | 依演算法找跟目標最相似的期刊 —— 比人工策劃的 Rejection Fallback Chain 更廣。 |
| `/journal-atlas:ja-related` | 找出特定期刊近期跟你關鍵字最相關的論文 —— 適合寫 cover letter 時引用。 |
| `/journal-atlas:ja-contribute` | Cold Contribute 模式 —— 從零提出一個新期刊條目。 |
| `/journal-atlas:ja-validate` | Validate & Augment 模式 —— 用你的經驗升級既有 entry。 |

範例與每個命令會回傳什麼，見 [docs/zh-Hant/COMMANDS.md](docs/zh-Hant/COMMANDS.md#slash-commands)。

有三件事不用命令，直接問就好：只有方向、還沒有論文（「生成式 AI 與知識工作的研究都投去哪？」）；開放中的徵稿（「三個月內截止的 AI 倫理特刊有哪些？」）；細讀一則徵稿或一本期刊（「陪我讀這則徵稿」），一次走一步，也不會替你想題目。徵稿來自條目本身，以及 [PhilEvents、LINGUIST List 與賓州大學英文系的徵稿站](data/calls-for-papers/README.md)、[三份研討會清單](data/calls-for-papers/CONFERENCE-LISTS.zh-Hant.md)，每筆都附來源；來自條目的還會列出收費、字數上限與 AI 規則，可用 `--no-fee`、`--ai-drafting` 篩選。claude.ai 與 ChatGPT 版只查條目。

---

## 工作流範例

端到端範例（對話與典型輸出）見 [docs/zh-Hant/WORKFLOWS.md](docs/zh-Hant/WORKFLOWS.md)：

1. [找一家適合你論文的期刊](docs/zh-Hant/WORKFLOWS.md#workflow-1找一家適合你論文的期刊) —— `/journal-atlas:ja-recommend`
2. [比較指定期刊](docs/zh-Hant/WORKFLOWS.md#workflow-2比較指定期刊) —— `/journal-atlas:ja-compare`
3. [拒稿應對](docs/zh-Hant/WORKFLOWS.md#workflow-3拒稿應對) —— `/journal-atlas:ja-fallback`
4. [結構化查詢（條件過濾）](docs/zh-Hant/WORKFLOWS.md#workflow-4結構化查詢條件過濾) —— `/journal-atlas:ja-query`
5. [找相似期刊（橫向探索）](docs/zh-Hant/WORKFLOWS.md#workflow-5找相似期刊橫向探索) —— `/journal-atlas:ja-similar`
6. [cover letter 準備](docs/zh-Hant/WORKFLOWS.md#workflow-6cover-letter-準備) —— `/journal-atlas:ja-related`
7. [貢獻你的投稿經驗](docs/zh-Hant/WORKFLOWS.md#workflow-7貢獻你的投稿經驗) —— `/journal-atlas:ja-validate`
8. [細讀一則徵稿或一本期刊](docs/zh-Hant/WORKFLOWS.md#workflow-8細讀一則徵稿或一本期刊) —— 沒有命令，直接說

---

## 涵蓋範圍與收錄現況

**Journal Atlas 不是一個通用期刊資料庫。** 它是文獻版圖裡某一塊區域的深掘地圖：
質性與詮釋取向的人文社會科學，加上計算領域裡研究「人」的那部分。先看這張表，
再看任何一則推薦。

### 語料庫裡實際有什麼

共 <!--n:total-->1104<!--/n--> 筆。下表每個數字都由 `sync_counts.py` 從語料庫計算並在 CI 檢查，因此是現況
（JCDL 2026 論文描述的是 2026-07-30 的 399 筆，即 tag `jcdl2026` 的狀態）。某一列的筆數可能大於
Sourced + Estimated + AI-Researched，差額是 Skeleton（共 <!--n:skeleton-->9<!--/n--> 筆）。這裡的「Sourced」指
逐項附來源的研究，不是有人驗證過；見[分層名稱不代表什麼](#%E7%89%88%E6%9C%AC%E8%88%87%E5%93%81%E8%B3%AA%E5%88%86%E5%B1%A4-tier-system)。

| 領域 | 筆數 | Sourced | Estimated | AI-Researched | 第一手報告 |
|---|---:|---:|---:|---:|---:|
| 心理學 | <!--n:entries_psychology-->182<!--/n--> | <!--n:sourced_psychology-->8<!--/n--> | <!--n:estimated_psychology-->0<!--/n--> | <!--n:ai_psychology-->173<!--/n--> | <!--n:first_hand_psychology-->0<!--/n--> |
| 哲學 | <!--n:entries_philosophy-->145<!--/n--> | <!--n:sourced_philosophy-->23<!--/n--> | <!--n:estimated_philosophy-->0<!--/n--> | **<!--n:ai_philosophy-->121<!--/n-->** | <!--n:first_hand_philosophy-->2<!--/n--> |
| HCI（期刊） | <!--n:entries_hci-->69<!--/n--> | <!--n:sourced_hci-->5<!--/n--> | <!--n:estimated_hci-->0<!--/n--> | <!--n:ai_hci-->64<!--/n--> | <!--n:first_hand_hci-->1<!--/n--> |
| 認知科學 | <!--n:entries_cognitive_science-->25<!--/n--> | <!--n:sourced_cognitive_science-->0<!--/n--> | <!--n:estimated_cognitive_science-->0<!--/n--> | <!--n:ai_cognitive_science-->25<!--/n--> | <!--n:first_hand_cognitive_science-->0<!--/n--> |
| 生物學 | <!--n:entries_biology-->17<!--/n--> | <!--n:sourced_biology-->0<!--/n--> | <!--n:estimated_biology-->0<!--/n--> | <!--n:ai_biology-->17<!--/n--> | <!--n:first_hand_biology-->0<!--/n--> |
| 教育*（2026-11 新增）* | <!--n:entries_education-->65<!--/n--> | <!--n:sourced_education-->23<!--/n--> | <!--n:estimated_education-->0<!--/n--> | <!--n:ai_education-->41<!--/n--> | <!--n:first_hand_education-->0<!--/n--> |
| 經濟學*（2026-11 新增）* | <!--n:entries_economics-->104<!--/n--> | <!--n:sourced_economics-->6<!--/n--> | <!--n:estimated_economics-->0<!--/n--> | <!--n:ai_economics-->98<!--/n--> | <!--n:first_hand_economics-->0<!--/n--> |
| 組織與管理*（2026-11 新增）* | <!--n:entries_management-->102<!--/n--> | <!--n:sourced_management-->6<!--/n--> | <!--n:estimated_management-->0<!--/n--> | <!--n:ai_management-->94<!--/n--> | <!--n:first_hand_management-->0<!--/n--> |
| AI 與社會*（2026-11 新增）* | <!--n:entries_ai_society-->26<!--/n--> | <!--n:sourced_ai_society-->11<!--/n--> | <!--n:estimated_ai_society-->0<!--/n--> | <!--n:ai_ai_society-->13<!--/n--> | <!--n:first_hand_ai_society-->7<!--/n--> |
| 圖書資訊學*（2026-11 新增）* | <!--n:entries_library_science-->35<!--/n--> | <!--n:sourced_library_science-->4<!--/n--> | <!--n:estimated_library_science-->0<!--/n--> | <!--n:ai_library_science-->30<!--/n--> | <!--n:first_hand_library_science-->0<!--/n--> |
| 傳播學*（2026-11 新增）* | <!--n:entries_communication-->25<!--/n--> | <!--n:sourced_communication-->4<!--/n--> | <!--n:estimated_communication-->0<!--/n--> | <!--n:ai_communication-->21<!--/n--> | <!--n:first_hand_communication-->0<!--/n--> |
| 社會學*（2026-11 新增）* | <!--n:entries_sociology-->24<!--/n--> | <!--n:sourced_sociology-->4<!--/n--> | <!--n:estimated_sociology-->0<!--/n--> | <!--n:ai_sociology-->20<!--/n--> | <!--n:first_hand_sociology-->0<!--/n--> |
| 人類學*（2026-11 新增）* | <!--n:entries_anthropology-->26<!--/n--> | <!--n:sourced_anthropology-->4<!--/n--> | <!--n:estimated_anthropology-->0<!--/n--> | <!--n:ai_anthropology-->21<!--/n--> | <!--n:first_hand_anthropology-->0<!--/n--> |
| 政治學*（2026-11 新增）* | <!--n:entries_political_science-->26<!--/n--> | <!--n:sourced_political_science-->5<!--/n--> | <!--n:estimated_political_science-->0<!--/n--> | <!--n:ai_political_science-->21<!--/n--> | <!--n:first_hand_political_science-->1<!--/n--> |
| 語言學*（2026-11 新增）* | <!--n:entries_linguistics-->80<!--/n--> | <!--n:sourced_linguistics-->4<!--/n--> | <!--n:estimated_linguistics-->0<!--/n--> | <!--n:ai_linguistics-->76<!--/n--> | <!--n:first_hand_linguistics-->0<!--/n--> |
| 遊戲研究*（2026-11 新增）* | <!--n:entries_game_studies-->6<!--/n--> | <!--n:sourced_game_studies-->3<!--/n--> | <!--n:estimated_game_studies-->0<!--/n--> | <!--n:ai_game_studies-->3<!--/n--> | <!--n:first_hand_game_studies-->0<!--/n--> |
| 環境與永續*（2026-12 新增）* | <!--n:entries_environment-->7<!--/n--> | <!--n:sourced_environment-->0<!--/n--> | <!--n:estimated_environment-->0<!--/n--> | <!--n:ai_environment-->7<!--/n--> | <!--n:first_hand_environment-->0<!--/n--> |
| HCI（會議） | <!--n:entries_conferences_hci-->30<!--/n--> | <!--n:sourced_conferences_hci-->0<!--/n--> | <!--n:estimated_conferences_hci-->0<!--/n--> | <!--n:ai_conferences_hci-->30<!--/n--> | <!--n:first_hand_conferences_hci-->0<!--/n--> |
| 綜合型（*Nature*、*Science*、PNAS、PLOS ONE…） | <!--n:entries_multidisciplinary-->14<!--/n--> | <!--n:sourced_multidisciplinary-->0<!--/n--> | <!--n:estimated_multidisciplinary-->0<!--/n--> | <!--n:ai_multidisciplinary-->14<!--/n--> | <!--n:first_hand_multidisciplinary-->0<!--/n--> |
| ML 會議（NeurIPS、ICML、ICLR、AAAI、CVPR） | <!--n:entries_conferences_ml-->13<!--/n--> | <!--n:sourced_conferences_ml-->0<!--/n--> | <!--n:estimated_conferences_ml-->0<!--/n--> | <!--n:ai_conferences_ml-->13<!--/n--> | <!--n:first_hand_conferences_ml-->0<!--/n--> |
| 醫學（*NEJM*、*Lancet*、*JAMA*、*BMJ*、*Annals*） | <!--n:entries_medical-->57<!--/n--> | <!--n:sourced_medical-->0<!--/n--> | <!--n:estimated_medical-->0<!--/n--> | <!--n:ai_medical-->57<!--/n--> | <!--n:first_hand_medical-->0<!--/n--> |
| 質性方法 | <!--n:entries_qualitative_methods-->11<!--/n--> | <!--n:sourced_qualitative_methods-->4<!--/n--> | <!--n:estimated_qualitative_methods-->0<!--/n--> | <!--n:ai_qualitative_methods-->7<!--/n--> | <!--n:first_hand_qualitative_methods-->0<!--/n--> |
| NLP 會議（ACL、EMNLP、NAACL） | <!--n:entries_conferences_nlp-->5<!--/n--> | <!--n:sourced_conferences_nlp-->0<!--/n--> | <!--n:estimated_conferences_nlp-->0<!--/n--> | <!--n:ai_conferences_nlp-->5<!--/n--> | <!--n:first_hand_conferences_nlp-->0<!--/n--> |
| 物理 | <!--n:entries_physics-->3<!--/n--> | <!--n:sourced_physics-->0<!--/n--> | <!--n:estimated_physics-->0<!--/n--> | <!--n:ai_physics-->3<!--/n--> | <!--n:first_hand_physics-->0<!--/n--> |
| 資料探勘會議（KDD、WWW） | <!--n:entries_conferences_data_mining-->7<!--/n--> | <!--n:sourced_conferences_data_mining-->0<!--/n--> | <!--n:estimated_conferences_data_mining-->0<!--/n--> | <!--n:ai_conferences_data_mining-->7<!--/n--> | <!--n:first_hand_conferences_data_mining-->0<!--/n--> |

**第一手報告：<!--n:total-->1104<!--/n--> 筆中有 <!--n:first_hand-->11<!--/n--> 筆**，其中 <!--n:first_hand_public_log-->11<!--/n--> 筆引自作者本人公開的投稿紀錄。最後一欄計算的是含有投稿或審稿第一手敘述的條目：`### First-hand reports` 底下的一行，由當事人在這裡寫下的標 `via: contributor`，引自作者公開紀錄的標 `via: public log <網址>`；或較早的標記 `personal experience 年份`、`contributed by @帳號`、`confirmed by personal experience`。這裡沒有人核實過任何一種；`python skills/journal-atlas/scripts/coverage_by_tier.py` 會依分層印出同一個計數。

四個彼此相鄰的領域 —— 心理學、哲學、HCI、認知科學 —— 佔了**語料庫的 <!--n:core_pct-->41<!--/n-->%
（<!--n:total-->1104<!--/n--> 筆中的 <!--n:core-->451<!--/n--> 筆）**。其次是語言學（<!--n:entries_linguistics-->80<!--/n-->）、組織與管理（<!--n:entries_management-->102<!--/n-->）、經濟學（<!--n:entries_economics-->104<!--/n-->）、教育（<!--n:entries_education-->65<!--/n-->）
與圖書資訊學（<!--n:entries_library_science-->35<!--/n-->）。其餘都是刻意挑選的稀疏樣本，是上述領域的作者可能會考慮的去處：綜合型科學與
綜合醫學期刊、各社會科學的少數幾種期刊、主要的 ML/NLP 會議。這些只是代表性的幾本，不算涵蓋該領域。

### 收得很少或沒有收的領域

由程式從條目計數；沒有自動更新的數字以 2026-12-25 為準。

| 領域 | 條目數 |
|---|---|
| 軟體工程 | 沒有。少數條目把它列為次要主題，所以搜尋會有結果，但那不是這個領域的排名 |
| 化學 | 沒有 |
| 地球科學 | 1 本：*Nature Geoscience* |
| 數學 | 沒有；只有一本談數學教育、一本談數學哲學 |
| 法律 | 2 本期刊，都談法律與科技 |
| 護理 | 3 本期刊，其中一本談精神衛生護理 |
| 物理 | <!--n:entries_physics-->3<!--/n--> |
| 自然語言處理會議 | <!--n:entries_conferences_nlp-->5<!--/n--> |
| 遊戲研究 | <!--n:entries_game_studies-->6<!--/n--> |
| 資料探勘會議 | <!--n:entries_conferences_data_mining-->7<!--/n--> |
| 質性方法 | <!--n:entries_qualitative_methods-->11<!--/n--> |
| 生物學 | <!--n:entries_biology-->17<!--/n--> |

你的領域如果在這張表裡，請把結果當成待查的線索，不是排名。

哪些領域很少或沒有、為什麼分佈長這樣、單篇 entry 有多完整，見 [docs/zh-Hant/COVERAGE.md](docs/zh-Hant/COVERAGE.md)。

---

## 版本與品質分層 Tier System

每筆條目有兩件分開看的事：

**Evidence Quality**（`Estimated`、`AI-Researched`、`Sourced`）—— Soft Metadata 宣稱有沒有附來源（不是「有沒有人驗證過」；目前沒有任何一筆經人驗證）。

**Completeness**（`Skeleton` ↔ filled）—— Soft Metadata 是否已被書寫。

生命週期：

```
Skeleton ──[依公開來源逐刊研究]──► AI-Researched ──[通過門檻與抽查]──► Sourced
（只有結構欄位）                         ▲
   └──[依同類期刊推估]──► Estimated ──[逐刊研究]
```

現在新增的條目走上面那一列。Estimated 是較早的做法，最後一批在 2026-12-19 改為 AI-Researched。

當前分佈：**<!--n:sourced-->114<!--/n--> Sourced · <!--n:estimated-->0<!--/n--> Estimated · <!--n:ai-->981<!--/n--> AI-Researched · <!--n:skeleton-->9<!--/n--> Skeleton = 共 <!--n:total-->1104<!--/n-->**（<!--n:journals-->1049<!--/n--> 種期刊 + <!--n:conferences-->55<!--/n--> 個會議）。2026-11-23 與 2026-11-24，有 103 筆升為 Sourced：通過 `scripts/tier1_gate.py` 的門檻（7 個 Soft Metadata 小節至少 6 個各有兩行以上附來源），並經過獨立抽查宣稱與來源是否相符。抽查沒有發現與來源矛盾的配對，但有少數只獲得部分支持，已經修正。

**分層名稱不代表什麼。** 沒有任何一層要求第一手的人類報告：**<!--n:total-->1104<!--/n--> 筆中有 <!--n:first_hand-->11<!--/n--> 筆**含有投稿或審稿的第一手敘述（`### First-hand reports` 的一行，或 `personal experience 年份`、`contributed by @帳號`）；其中 <!--n:first_hand_public_log-->11<!--/n--> 筆引自作者本人公開的投稿紀錄，而不是貢獻者寫入的。每一筆都由維護者與 AI 模型協作寫成；目前還沒有外部貢獻者。

- **Sourced** 是較深入的逐刊研究，由維護者指示、AI 執行：宣稱附有文章計數與來源 URL。沒有警告橫幅的條目就是這一層。升級不要求任何投過或審過該刊的人參與，也不表示有這樣的人。（舊名「Tier 1 (evidence-backed)」。）
- **Estimated** 是依同類期刊推估：Soft Metadata 改寫自一群相似期刊的共通慣例，沒有逐刊來源。同樣沒有經人驗證。（舊名「Tier 2 (community estimate)」；「community」指的是這些常識的出處，不是有人審過該筆。）
- **AI-Researched** 是依公開來源做的逐刊研究，查不到就誠實留白，同樣沒有經人驗證。
- 評分不讀分層，只讀證據*覆蓋率*，因此 Estimated 條目的欄位會被當成已填寫。見 [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md#what-the-tier-names-do-and-do-not-mean)（英文）。

與分層無關的另一種標記是**出版狀態橫幅**。推薦一個無法收稿的刊物，浪費的是作者要不回來的時間，所以自 2026-12-22 起，已停刊或不接受投稿的期刊不會出現在結果裡；系統會說明原因，有後繼刊的也會寫出刊名，讓被拒的稿子有地方去。休眠的期刊（查不到近期出刊，也查不到停刊公告）仍會列出，但附上警告。AI-Researched 是 v2 覆蓋優先轉向引入的第三種證據基礎，見 [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md#a-third-evidence-basis-ai-researched-2026-07)（英文）。

2026-11-24 之前，Sourced 叫 Tier 1，Estimated 叫 Tier 2；JCDL 2026 論文（tag `jcdl2026`）沿用舊名。

條目採 schema **v1.3**（[TEMPLATE.md](skills/journal-atlas/TEMPLATE.md)，英文）。另有 8 筆記錄學會與出版社（`references/societies/`，schema `society-v1`）：ACM SIGCHI、SIGACCESS、ACL、APS、APA、Cell Press、Nature Portfolio 與 PLOS。

完整方法論與升級路徑見 [SEED_DATA_QUALITY.md](SEED_DATA_QUALITY.md)（英文）。

---

## 這一路是怎麼走到這裡的

問任何一個夠強的模型「我這篇該投哪裡」，你會拿到該領域最有名的幾本刊，而且不管模型是否真的知道這本刊，語氣一樣篤定；真正決定結果的費用預算、字數上限、倫理審查、審稿人群，沒有一份是機器讀得到的。
Journal Atlas 2026-05-12 起步，是一個研究者拿自己的投稿問題做的 dogfood（22 → 163 篇）；2026-07-13 轉向廣度（ISSN spine 加上 AI 研究 pipeline，同一天從 163 篇到 399 篇）；接著花十天找出它哪裡錯了，2026-07-31 公開。
2026-12-16 起，第二個 AI agent —— [Muse](https://muse.ai/) 上的 **Meta** —— 負責社群研究，以帳本與事實表的形式交付；每一列都先對照來源核對，才寫進條目，再由維護者決定合併什麼。

完整歷史（依 commit 日期）見 [docs/zh-Hant/HISTORY.md](docs/zh-Hant/HISTORY.md)。

---

## 自動化 Scripts

`skills/journal-atlas/scripts/` 下的 scripts，以及 `scripts/spine/` 的語料管線，都是 Python 3.10+、MIT 授權。各自做什麼見 [docs/zh-Hant/SCRIPTS.md](docs/zh-Hant/SCRIPTS.md)；設定見 [scripts/README.md](skills/journal-atlas/scripts/README.md)（英文）。

---

## 貢獻：真正有用的兩件事

上面那張覆蓋表已經把兩個洞講精確了，而它們需要兩種不同的協助。其他都是次要的。

兩個洞的具體內容見 [docs/zh-Hant/CONTRIBUTING_PATHS.md](docs/zh-Hant/CONTRIBUTING_PATHS.md)。

### 路徑一 —— 把你整個領域帶進來，用我們用過的方法

**這種貢獻效果最大，也不用一本一本慢慢填。** 2026-07-13 那次 236 篇的
擴張是**一次** AI 研究執行跑過一份目標清單，而那套程序是公開的，你可以把它指向
你自己的領域：[**WO2_SOFT_METADATA_BATCH.md**](docs/workorders/WO2_SOFT_METADATA_BATCH.md)。

步驟，以及決定這是幫忙還是傷害的兩條規則，見 [docs/zh-Hant/CONTRIBUTING_PATHS.md](docs/zh-Hant/CONTRIBUTING_PATHS.md#路徑一--把你整個領域帶進來用我們用過的方法)。

### 路徑二 —— 回填只有你知道的那部分

**如果你投過或審過某本期刊，你手上握有這個專案用任何其他方式都拿不到的資料。** `/journal-atlas:ja-validate <journal name>` 會用對話訪談你，然後把 PR-ready 的 patch 寫進 `dist/`。**一本期刊就是實質貢獻。**
**不用 GitHub 或 Claude Code 也可以：** [網站上的表單](https://journal-atlas.chroniclecore.com/zh-hant/contribute/)收的是同樣的資訊，不需要帳號。送出的內容不會自動公開。
它會問哪些問題、你的說法跟現有 entry 牴觸時怎麼處理，見 [docs/zh-Hant/CONTRIBUTING_PATHS.md](docs/zh-Hant/CONTRIBUTING_PATHS.md#路徑二--回填只有你知道的那部分)。

### 其他路徑

- **`/journal-atlas:ja-contribute`** —— 從零冷啟一篇新 entry
- **[Submission Experience report](.github/ISSUE_TEMPLATE/submission-experience.md)** —— 結構化的投稿後回顧 issue
- **傳統 PR** —— 複製 [`TEMPLATE.md`](skills/journal-atlas/TEMPLATE.md)，填你知道的，其餘留白
- **不用帳號就能建議期刊或更正內容** —— [網站上的表單](https://journal-atlas.chroniclecore.com/zh-hant/contribute/)
- **指出某篇寫錯了** —— 見[覺得關於某期刊的描述有誤？](#%e8%a6%ba%e5%be%97%e9%97%9c%e6%96%bc%e6%9f%90%e6%9c%9f%e5%88%8a%e7%9a%84%e6%8f%8f%e8%bf%b0%e6%9c%89%e8%aa%a4)

品質標準、命名規範與審查指引見 [CONTRIBUTING.md](CONTRIBUTING.md)（英文）。只有一條
沒得商量：**不知道就留白，不要猜。**

### 覺得關於某期刊的描述有誤？

Soft Metadata 會對真實、具名的期刊做主觀描述——審稿文化、框架期待、政治
傾向等。如果某項描述不準確，有正式的更正管道：開一則
[Dispute a Claim](.github/ISSUE_TEMPLATE/dispute-claim.md) issue。任何人都可以
提出，編輯或讀者一視同仁，判斷依據是提出的證據而非提出者的身分。爭議處理
期間，該條目會掛上 `Disputed` 標記並指明爭議欄位，確保該項聲稱不會被呈現得
跟無爭議的一樣有把握。

完整政策（適用範圍、處理結果、回應時效承諾）見
[docs/GOVERNANCE.md](docs/GOVERNANCE.md)（英文）。

---

## 使用案例

一個實際走過的例子，從第一個問題到拒稿之後：

- **[An Interview Study of a Scheduling App](use-cases/nurses-scheduling-app-interviews.md)**（EN）/ **[一篇排班 app 的訪談研究](use-cases/zh-Hant/nurses-scheduling-app-interviews.md)**（繁中）—— 以一篇虛構的論文走過推薦、新增的開放近用要求、拒稿、比較，以及只有三本期刊的領域

[`use-cases/`](use-cases/) 內含貢獻 case study 的 template 與投稿指引。

---

## 這個 repo 不做的事

- **不替你選題，也不寫論文。** 要研究什麼、怎麼論證是你的事；它不寫稿，也不代為投稿。它從你已經有的想法開始，告訴你適合哪些社群、各期刊有什麼規定，包括已經記錄到的 AI 使用規定。
- **不是期刊排名工具。** 我們提供 metadata，你決定優先序。
- **不是 predatory journal 黑名單。** 用 [Cabells](https://www2.cabells.com/)。
- **不是 Scimago / JCR 的替代品。** 我們只收 OpenAlex 的 h-index 等公開指標，不收 JCR 影響係數；我們的價值是它們沒有的軟性元資料。
- **不是論文發現工具。** 跨網路找跟你研究相關的論文，請用 [Connected Papers](https://www.connectedpapers.com/)、[Research Rabbit](https://www.researchrabbit.ai/)、[Litmaps](https://www.litmaps.com/) 或 [Semantic Scholar](https://www.semanticscholar.org/)。我們的 `/journal-atlas:ja-related` 只在**指定期刊內**找相關論文 —— 適合 cover letter 準備。

---

## 鄰近工具

Journal Atlas 跟以下工具搭配良好 —— 每個工具回答不同問題：

| 工具 | 回答什麼問題 |
|------|------------|
| **Journal Atlas**（本 repo）| 「哪個期刊適合我這篇論文，投過去會碰到什麼？」 |
| [B!SON](https://service.tib.eu/bison/) | 「給定 abstract，哪些 OA 期刊演算法上 match？」 |
| [Cabells](https://www2.cabells.com/) | 「這家期刊是 predatory 嗎？」 |
| [Scimago](https://www.scimagojr.com/) / [JCR](https://jcr.clarivate.com/) | 「這家期刊的書目計量排名？」 |
| [Connected Papers](https://www.connectedpapers.com/) | 「跟我這篇關鍵論文相近的有哪些？」 |
| [Research Rabbit](https://www.researchrabbit.ai/) | 「我這篇周邊有哪些研究？」 |
| [Semantic Scholar](https://www.semanticscholar.org/) | 「這個主題的全網文獻有哪些？」 |

典型工作流會混用幾個：

1. 用 B!SON 發現候選期刊
2. 讀 Journal Atlas 條目，了解該期刊軟性條件
3. 用 Cabells 交叉確認非 predatory
4. 用 `/journal-atlas:ja-related` 在選定期刊內找要引用的論文

---

## 譜系 Lineage

Journal Atlas 立基於 20 年期刊推薦器的傳統，從 JANE（2007）到 B!SON；特別感謝 Mark E. Eaton 的 [Open Journal Matcher](https://github.com/MarkEEaton/open-journal-matcher)，它在 2022 年下線時邀請後人接手。
這些系統、本專案欠 OJM 的，以及 Journal Atlas 加進譜系的三件事，見 [docs/zh-Hant/LINEAGE.md](docs/zh-Hant/LINEAGE.md)。

用圖書館的話來說，這份工作分成兩半：技術服務建立館藏（採訪、編目、權威控制），讀者服務依館藏回答一個人的問題。Journal Atlas 也是這樣組織的，兩項工作都由 AI 在維護者的指示下擔任：依「有出處，或寫明原因的空白」這條規則撰寫條目，再依條目回答投稿人。它的營運獨立於任何出版社。逐項對照見 [docs/zh-Hant/LINEAGE.md](docs/zh-Hant/LINEAGE.md#用圖書館的話來說)。

我們跟 B!SON 互補，不競爭。用 B!SON 發現候選 OA 期刊，再讀 Journal Atlas 該期刊頁面，了解投稿*實際上*會碰到什麼。完整資料來源與參考資料見 [INSPIRATION.md](INSPIRATION.md)（英文）。

---

## 致謝

**創始作者**：Meng-Han Lee（[Zaious](https://zaious.dev/)），獨立 HCI 研究者、AI Agent Architect。[Agentic Social Affordance Framework (ASAF)](https://doi.org/10.3389/fcomp.2026.1860996) 的提出者。

**AI Agent Team**：ChronicleCore —— 在 Zaious 主導下協作的多 agent 系統。架構師：Yui (Cardinal)。其他成員會隨貢獻陸續列名。完整團隊與貢獻者名冊見 [AUTHORS.md](AUTHORS.md)。

由研究者打造、為研究者打造。歡迎貢獻。

影響本專案設計的工具、論文、概念完整列表見 [INSPIRATION.md](INSPIRATION.md) —— 包括 ScienceClaw venue-templates 語料庫，為若干 entries 貢獻了 Format 與家族層 Soft Metadata 內容。

---

## 授權

Journal Atlas 採**雙 libre/open 授權**模式：

- **內容**（Markdown 檔、期刊條目、文件、模板）—— [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/)（CC BY-SA 4.0）—— 與 Wikipedia 採用相同的 copyleft 授權。
- **程式碼**（`skills/journal-atlas/scripts/`，以及 `demo/` 裡的網站與後端）—— [MIT License](LICENSE-CODE)。`demo/` 裡的圖片和知識庫資料仍採 CC BY-SA 4.0。

**所有使用都必須保留 attribution。** 偏好引用格式見 [CITATION.cff](CITATION.cff)，完整作者清單見 [AUTHORS.md](AUTHORS.md)。

**ShareAlike（copyleft）保護知識共享。** 你可以為任何目的（包括商業用途）分享與修改 Journal Atlas 的內容，但衍生作品必須以同樣的 CC BY-SA 4.0 授權釋出。別人不能改一改就變成封閉的產品。

此雙授權模式與 Free Software Foundation 的 Four Freedoms、Open Source Initiative 的 Open Source Definition、以及 Creative Commons 的 Definition of Free Cultural Works 對齊。

**合作與整合** —— 若你需要超越授權範圍的深度合作（客製化資料集、長期整合等），請聯絡 **Meng-Han Lee：zaious.design@gmail.com**。

完整授權細節：[LICENSE](LICENSE) | [LICENSE-CODE](LICENSE-CODE)
