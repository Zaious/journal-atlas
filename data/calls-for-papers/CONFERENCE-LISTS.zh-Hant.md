# 取自四份人工維護清單的研討會

[`calls.json`](calls.json) 裡醫學、自然科學、工程、經濟與資訊領域的研討會，取自四個公開的 GitHub repo。
這些清單由人工維護，並附上每場研討會自己的網頁。本專案只從中取用事實：名稱、日期、地點與網址。

## 清單

| 清單 | 領域 | 取用範圍 |
|---|---|---|
| [Conference Map](https://github.com/conference-map/conference-map)（`conference-map`） | 醫學、生命科學、工程、物理、化學、地球科學、數學、經濟與商管、社會科學 | 還有日期未到的每一屆。它的規則：日期必須來自官方頁，不得推估 |
| [hci-deadlines](https://github.com/hci-deadlines/conf-database)（`hci-deadlines`） | 人機互動 | 還有日期未到的每一屆；收哪些研討會由它的維護者挑選 |
| [CCF Deadlines](https://github.com/ccfddl/ccf-deadlines)（`ccfddl`） | 資訊科學 | 還有日期未到，且中國計算機學會評為 A、B、C，或 CORE 評為 A*、A、B 的研討會。其餘不收 |
| [Venue Radar](https://github.com/gon-uri/venue-radar)（`venue-radar`） | 機器學習、神經科學、醫療資訊、控制 | 只取它標為已確認的日期。推估日期、個別工作坊的論文、限會員的徵稿，以及它引用的 ICORE 與 CCF 等級，都不取用 |

資訊領域的研討會若在本庫有條目，會連到該條目。條目本身已有未到的截止日時，以條目為準，這裡不重複列出。
兩份清單有同一屆時，依上表的順序取用。條目與清單、或兩份清單的日期不同時，收集程式會逐筆印出。

## 每筆紀錄的意思

- `deadline` 是還開放的那一輪裡，作者最先要趕的日期。摘要必交而日期已過時，後面的全文不再收新作者，該輪視為截止。
- `submit`：`abstract`（投摘要、短摘或提案，清單沒有列出之後的全文截止日；研討會仍可能要求全文）、`paper`（投論文）、
  `late`（主要一輪已過，只剩最新成果補投、海報或其他附屬形式）、`null`（清單沒寫）。
- `dates` 列出該屆所有日期。`track` 是 `regular`、`late-breaking`、`side-format` 或 `invited`；
  `for` 是 `abstract`、`paper` 或 `optional-paper`。這兩項由清單的備註判讀，備註原文不存。
  只適用於會議某一部分的日期（會前活動、與期刊合辦的投稿管道、提早審查、線上報告）算 `side-format`，
  `deadline` 取主要徵稿的日期。某個日期只收口頭報告或只收海報時，以 `part`（`talk` 或 `poster`）註明。
- 某個日期的網址若帶有文件金鑰參數，會被金鑰掃描誤判，該日期就不存 `page`；`official_url` 仍保留。
- 清單標為 `unstated` 的時區照樣寫 `unstated`。
- 截止時間寫 00:00 的，存成前一天。寫 11:59 UTC 的，等於地球上最晚時區（AoE）前一天結束，存成那一天。
- 清單說日期是暫定的，`note` 會註明。
- 依據是 `curated-list`：清單收錄了它，並附官方頁。這不表示本專案逐筆核對過日期。

## 與官方頁的比對

2026-12-23 隨機抽出下列研討會，與它們自己的網頁比對。

| 清單 | 抽出 | 讀到網頁 | 日期相同 | 不同 | 沒讀到 |
|---|---|---|---|---|---|
| Conference Map | 16 | 15 | 15 | 0 | 1 筆拒絕讀取 |
| CCF Deadlines | 15 | 14 | 13 | 1 | 1 筆不執行網頁程式就沒有內容 |
| hci-deadlines（全部） | 7 | 5 | 5 | 0 | 1 筆拒絕讀取；1 筆不執行網頁程式就沒有內容 |

不同的那筆是 ISIT 2027：截止日已從 1 月 10 日延到 1 月 15 日。更正寫在 [`overrides.json`](overrides.json)，
清單改了日期後，更正自動失效。投稿前請到研討會自己的網頁確認日期。

Venue Radar 於 2026-12-30 加入，有 34 場研討會只來自這份清單，34 場的日期都在研討會自己的網頁上對到了。
ICME 2027 與 ECAI 2027 的官方頁日期比清單晚，這裡採用官方頁的日期。

## 署名與授權

- 會議資料來自 Conference Map（https://confmap.xiangzi34.com），
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本專案的更動：每屆一筆、日期依輪次歸組、備註改成固定分類。
- 依據 Gonzalo Uribarri 與貢獻者的 Venue Radar（https://github.com/gon-uri/venue-radar），
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本專案的更動：只取已確認的日期、每屆一筆、日期依輪次歸組。
- hci-deadlines 與 CCF Deadlines 採 MIT 授權，原文如下：

```text
CCF Deadlines: Copyright (c) 2021 CCFDDL
hci-deadlines: Copyright (c) 2026 hci-deadlines

MIT License

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
