# 自動化 Scripts

Scripts 在 `skills/journal-atlas/scripts/`，需要 Python 3.10 以上，MIT 授權。它們會自己
找到條目，從哪個資料夾執行都可以。本頁的指令以 repo clone 的根目錄為準。

## 選刊用

這些只需要 Python。只有 `related_papers.py` 與 `topic_trend_scan.py` 會用到網路。

| Script | 用途 | 參數範例 |
|--------|------|---------|
| `query_journals.py` | 依條件篩選：出版商、OA 模式、費用、h-index、分區、AI 預先許可、禁止公開期、接受的方法、投稿語言、字數上限或中文字數上限 | `--field psychology --publisher Sage --min-word-limit 10000` |
| `fit_score.py` | 替一篇論文排序刊物：先套硬性條件，再加權計分。主題占該刊文章的十分之一就得滿分；沒到十分之一但有 500 篇，得 90 分。文章數少的表格，分數會接近中間值。主題分數有八分之三看該刊其他文章的題目離這篇論文多近（[怎麼定的](../status/SCORING_2027-01-01b.md)，英文）。至少有一個主題相符的刊物排在前面（[設定方式](../status/TOPIC_SHARE_2026-12.md)） | `--topics "Mobile Health and mHealth Applications,Innovative Human-Technology Interaction" --methodology "qualitative interviews" --word-count 7000` |
| `similar_journals.py` | 依八個維度找與某刊相似的刊物 | `--target behaviour-and-information-technology --top-n 5` |
| `query_calls.py` | 依主題與截止日查詢開放中的徵稿：先列條目記錄的特刊與研討會截止日，一筆一則，附收費（通常免費、金額或不明）、字數上限與 AI 規則，再列彙整站的徵稿；並列出每筆的來源，以及憑什麼知道背後是誰。`--outcome journal` 只留錄取論文會登在期刊的研討會（另有 `proceedings`、`selected`、`abstracts`、`none`） | `--words "generative AI,human-AI" --within-days 90` |
| `related_papers.py` | 某刊中符合關鍵字的論文，取自 OpenAlex | `--journal JMIR --keywords "nurses,scheduling"` |
| `topic_trend_scan.py` | 某刊在各 OpenAlex 主題下發表了多少篇；指定的關鍵字有沒有出現 | `--issn 0144-929X --keywords "nurses"` |

```bash
python skills/journal-atlas/scripts/query_journals.py --publisher Sage --min-word-limit 10000
python skills/journal-atlas/scripts/fit_score.py --topics "Mobile Health and mHealth Applications,Innovative Human-Technology Interaction" --word-count 7000 --apc-budget 0 --ai-usage editing
python skills/journal-atlas/scripts/related_papers.py --journal JMIR --keywords "nurses,scheduling"
```

- **主題**：用一般的詞就可以。條目用的是 OpenAlex 的主題名稱，`fit_score.py` 會印出它把
  每個詞讀成什麼。如果它警告某個主題對不上任何刊物，就改用它建議的名稱，或
  `skills/journal-atlas/references/topic_words.json` 裡的名稱。
- **先看以 WARNING 開頭的行。** 它們會說明：條目對這個題目涵蓋不足、某個主題對不上任何
  刊物或範圍太廣，以及沒有人查證過某刊是否收論文所用的語言。這時前幾名只是線索，不是推薦。
  如果題目有涵蓋、但相關刊物被你自己設的條件排除，會另有一行說明是哪些條件。
- **順序**：符合題目的刊物排最前面；其中先列已知收論文所用語言的，再列符合預算的。給了幾個
  主題時，對上得少的刊物排在對上得多的之後。算的是各主題相符強度的總和，不是符合幾個：只有一個主題很相符，或兩個主題都只沾到一點，
  都不如兩個主題都相符。
- **AI 使用**：`--ai-usage` 可填 `none`（預設）、`editing`（AI 只潤飾作者自己的文字）或
  `drafting`（AI 寫了部分文字）。
- **請讀 `fit_score.py` 在每本刊物下面印出的內容。** Hard blockers 不計分，只有一種例外：官方寫明不收論文這個題目的刊物，排在其他同主題刊物之後（用 `--subjects` 以你自己的話寫題目）。費用附註提到
  協議或減免時，請先確認你適用；這些刊物排在符合預算的刊物之後。費用那一行包含條目記載的投稿費與頁面費。篇幅附註會說明
  參考文獻是否不計入字數。
- **已停刊或不開放投稿的刊物**：`fit_score.py` 會淘汰，另外兩支會略去。要看它們，在
  `query_journals.py` 加 `--include-ceased`。暫停收稿至某日或可能停擺的刊物會保留，並附警告。
- **資料夾**：`hci` 只指期刊。所有研討會用 `conferences`，單一領域用 `conferences/hci`。
  這個選項在 `query_journals.py` 叫 `--field`，在 `fit_score.py` 叫 `--fields`。
- **未知的數值**：`query_journals.py` 會印出有幾本刊物只因為條目沒寫該項數值而被略去。
  它們也可能適合。
- **沒有金鑰時的 OpenAlex**：用網路的 scripts 沒有金鑰也能跑，但每日額度很小，且由同一個
  網路的所有人共用。設定了 `OPENALEX_API_KEY` 就會使用（免費，在
  [openalex.org/settings/api](https://openalex.org/settings/api) 取得）。它們絕不送出
  電子郵件地址。

## 把條目帶到別處用

| Script | 用途 | 參數範例 |
|--------|------|---------|
| `package_for_claude_ai.py` | 產生 claude.ai Skills 上傳用的 zip | `--out-dir dist` |
| `bundle_for_upload.py` | 把所有條目合併成最多 20 個檔案，供 ChatGPT 專案使用，附索引與一段可貼進指示欄位的短文 | `--out-dir dist/chatgpt` |

ChatGPT 一個專案能放幾個檔案，視方案而定。Free 方案請在 `bundle_for_upload.py` 加
`--max-files 5`。

## 維護條目用

| Script | 用途 | 參數範例 |
|--------|------|---------|
| `import_openalex.py` | 從 OpenAlex 產生新條目的草稿。需要 `pyalex` 與網路 | `--issn 0144-929X --field hci --dry-run` |
| `update_metrics.py` | 從 OpenAlex 更新 h-index、兩年平均被引、i10-index 與作品數；沒有要求寫入時只顯示變更。更新日期記在「Metrics refreshed」，絕不改「Last verified」。需要 `pyalex` 與網路 | `--field psychology --apply` |
| `validate_structure.py` | 檢查條目是否符合模板；沒有東西可檢查時會失敗。CI 會跑 | （無：檢查全部） |
| `compare_entries.py` | 列出你改了條目之後，對作者來說有什麼不同：還能不能推薦、是否停刊、語言、費用、AI 規定、字數上限與截止日，改前改後並列。它不判斷哪一版正確。結果變了，條目的 Changelog 卻沒有新增一列，就會失敗。比較的起點是你的分支離開 `origin/main` 的地方，還沒提交的修改也算在內。CI 會跑 | `--base HEAD` |
| `lint_content.py` | 結構以外的檢查：高分卻沒有引用、Sourced 條目裡的佔位符、缺 `signal_quality`、網頁上看不到的隱藏文字；並檢查 git 追蹤的所有檔案裡有沒有個人電腦上的磁碟路徑。CI 會跑，與已知清單比對 | （無） |
| `sync_counts.py` | 把目前的條目數寫進各文件 | `--check` |
| `check_docs.py` | 檢查文件：連結、標題、條目數，以及中英文版是否一致。`--expired-calls` 列出已過截止日的徵稿；`--monthly-report` 再加上過舊的條目與失效連結。CI 會跑 | （無） |
| `build_topic_words.py` | 重建 `references/topic_words.json`，它把一般的詞換成主題名稱。新增條目後執行。需要網路，或把存好的主題清單當作參數 | （無） |
| `collect_calls.py` | 從每個採用的網站讀徵稿，更新 `data/calls-for-papers/`：一則徵稿一筆，過期的標成過期，對得上條目的連到條目，沒有條目的期刊列成候選清單，每一筆都記下它的刊物或活動查得到什麼（有條目、或本機建好 ISSN spine 與機構清單時查到的訊號）。[四項依據](../../data/calls-for-papers/README.md#what-gets-in)一項都沒有的不寫入。絕不寫入條目。請求之間會等待、遵守 `robots.txt`，網站拒絕自動讀取就跳過（[格式與規則](../../data/calls-for-papers/README.md)，英文）。需要網路 | `--dry-run` |
| `check_call_pages.py` | 讀 Springer 和 Taylor & Francis 清單上每則新徵稿自己的頁面，列出清單沒寫的條件：要先交摘要，或只收特定作者。它不做決定；更正寫進 `overrides.json` |
| `validate_calls.py` | 檢查 `data/calls-for-papers/`：只有已知欄位、沒有人名、沒有公告內文、連到的條目確實存在、每一筆都至少有四項依據之一。CI 會跑 | （無） |
| `weekly.py` | 把一週的變化寫進 `data/weekly/`，網站顯示在 `/weekly/`：新徵稿、兩週內截止的徵稿、新收的期刊與研討會，以及記錄有變的收費、字數上限與 AI 規定。拿週一零時（UTC）的儲存庫和目前的檔案比對，所以需要 git 歷史。CI 每週一執行並開一個 PR | `--day 2027-01-03` |
| `query_spine.py` | 條目以外的期刊的事實。需要先自行建立資料庫（[做法](../../skills/journal-atlas/scripts/spine/README.md)） | `--cas-zone 1,2 --uncurated-only` |

```bash
pip install -r skills/journal-atlas/scripts/requirements.txt
python skills/journal-atlas/scripts/validate_structure.py
```

網站另有一份方法名稱清單。改過條目後也要重建：

```bash
python demo/backend/build_method_vocabulary.py
```

`scripts/spine/` 裡的 scripts 用來建立那個資料庫與協助維護，需要 `pyalex`。同一個
資料夾的 `build_institutions.py` 不需要任何套件：它從已下載到本機的 ROR 資料檔裁出
機構清單，`collect_calls.py` 拿徵稿的網址去比對這份清單。其中
`detect_defunct.py` 尋找已停刊的期刊，它**只回報、不改條目**：第一次完整執行時，它判為
停刊的 20 本裡至少有 6 本仍在出刊，因為 OpenAlex 對小型、人文與非英語刊物的收錄很差。
所以橫幅只在另外查證之後才寫。

更多範例見 [scripts/README.md](../../skills/journal-atlas/scripts/README.md)（英文）。
