# 讓 AI 助理連進來（MCP）

> 🌐 **Languages**: [English](../MCP.md) | 繁體中文

別人的 AI 助理可以透過 [Model Context Protocol](https://modelcontextprotocol.io/)
直接讀 Journal Atlas。怎麼加進 Claude、Claude Code 或 ChatGPT，寫在
[網站上](https://journal-atlas.chroniclecore.com/zh-hant/connect/)。

| | |
|---|---|
| 網址 | `https://api.journal-atlas.chroniclecore.com/mcp` |
| 傳輸方式 | Streamable HTTP，不保留連線階段；協定版本 `2026-07-28`，以及較早以 `initialize` 開頭的版本 |
| 登入 | 不需要 |
| 能做什麼 | 讀取。沒有任何工具會改動資料 |
| 模型呼叫 | 沒有。論文由助理自己讀；伺服器用和網站相同的程式篩選與計分 |
| 上限 | 所有使用者合計每分鐘 120 次，配對同時最多兩次。到上限時，回答會說要等多久 |
| 程式碼 | [`demo/backend/mcp_server.py`](../../demo/backend/mcp_server.py) |

## 工具

| 工具 | 要什麼 | 給什麼 |
|---|---|---|
| `find_topic_names` | 1 到 6 個簡短的英文詞組 | 條目使用的主題名稱，以及各有多少期刊或會議。找不到時給最接近的名稱，並標明不算符合 |
| `match_venues` | 主題、方法、長度、預算、AI 使用、倫理審查、刊物類型等；作者沒說的，填「未說明」 | 最多 10 個去處，附分數、同分數目、警告與空白欄位；套用了哪些限制、哪些沒套用，並各附一個可以問作者的問題；篩掉多少、為什麼；指名的期刊為什麼不在名單上 |
| `filter_venues` | 領域、出版社、費用、長度、語言等條件 | 所有符合的去處，依名稱排列，以及有多少因為條目空白而無法判斷 |
| `find_calls` | 字詞、類型、截止日、刊物、費用 | 今天仍開放的徵稿，附來源與讀取日期。期刊自己頁面上的徵稿，和彙整網站上的分開列 |
| `search` | 名稱、縮寫、ISSN 或主題 | 最多 10 個期刊、會議或徵稿，附編號 |
| `fetch` | 一個編號 | 一個刊物或一則徵稿的完整紀錄，附來源，最多 24,000 字元 |

`search` 和 `fetch` 的名稱與格式，依 ChatGPT 研究功能的要求。

## 怎麼讀這些回答

- **分數不是錄取機率。**它比較的是條目的記載和送來的條件，沒有拿投稿結果驗證過。同分就是相等，先後沒有意義。
- **等級說的是條目怎麼寫成。**沒有一個等級代表有人查證過。每個去處都附上等級、最後查證日期和空白的欄位。
- **空白代表不知道**，不代表沒有費用、規定或限制。
- **沒有說明的限制不會套用**，並列在 `not_stated`。
- 使用這份資料要遵守的其他事項，見[使用約定](../../skills/journal-atlas/CONSUMPTION_CONTRACT.md)（英文）。

## 留下什麼

伺服器不儲存送來的任何內容。它只計算每天每個工具回答了幾次、沒能回答幾次，總數公開在
[`/api/usage`](https://api.journal-atlas.chroniclecore.com/api/usage)。發生預期外的錯誤時，日誌只記錯誤種類和程式碼的行號，不記訊息，因為訊息裡可能有送來的內容。見[隱私](https://journal-atlas.chroniclecore.com/zh-hant/privacy/#assistants)。

## 自己架設

這個網址是網站後端的一部分，後端在哪裡跑，它就在哪裡的 `/mcp`（[demo/README.md](../../demo/README.md)），不需要模型金鑰。它只回應 `MCP_ALLOWED_HOSTS` 裡列出的主機名稱，用逗號分隔；請改成你自己的。由網頁送出的請求會被拒絕。
