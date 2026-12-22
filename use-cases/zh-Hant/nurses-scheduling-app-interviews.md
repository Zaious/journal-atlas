# 一篇排班 app 的訪談研究

> 🌐 **Languages**: [English](../nurses-scheduling-app-interviews.md) | 繁體中文
>
> **日期**：2026-12-22
> **領域**：hci（與醫療照護相鄰）
> **論文的性質**：為本頁虛構。沒有人寫過或投過這篇論文。
> **結果的性質**：取自當天的程式輸出與條目。這是一份走查，不是對話紀錄；條目更新後，結果會不同。

作者有一篇篇幅不長的質性論文，沒有錢付出版費用。本頁依序走過三次變化：必須立即開放取用、第一本期刊拒稿、作者問起知識庫沒有涵蓋的領域。

## 論文屬性

- **主題／關鍵字**：護理師如何使用手機 app 安排班表
- **方法**：質性訪談
- **字數**：英文 7,000 字
- **APC 預算**：$0
- **是否必須 OA**：起初否，後來是
- **AI 使用**：無
- **IRB**：有
- **敏感內容**：無

## 這個案例展示什麼

- [x] **Soft Metadata 推薦**：候選期刊與背後的事實
- [x] **條件改變的連鎖反應**：不花錢又要開放取用，會刪掉什麼
- [x] **拒稿後的走法**：沒有登錄後備鏈條時怎麼辦
- [x] **誠實面對沒有涵蓋的領域**：護理期刊
- [x] **比較**：三本期刊並列

## 走查

### 1. 第一個問題

> **作者**：「我有一篇 7,000 字的訪談研究，談護理師如何使用排班 app。有倫理審查許可，沒有費用預算。哪些期刊適合？」

先用條目所使用的主題名稱描述論文，再計分（在 `skills/journal-atlas/` 底下執行）：

```bash
python scripts/fit_score.py \
    --topics "Innovative Human-Technology Interaction,Usability and User Interface Design,Mobile Health and mHealth Applications,Electronic Health Records Systems,Healthcare Technology and Patient Monitoring" \
    --methodology qualitative --word-count 7000 --apc-budget 0
```

排在前面的期刊裡，有三本主題符合、有一條不必付開放取用費用的途徑，而且已登錄的事實足以討論：

| | Interacting with Computers | International Journal of Human-Computer Studies | Computer Supported Cooperative Work (CSCW) |
|---|---|---|---|
| 符合的主題（文章數） | Usability 366、Human-Technology Interaction 266 | Human-Technology Interaction 301、Usability 259 | Usability 146、Human-Technology Interaction 111 |
| 篇幅 | 長篇論文建議 7,000–12,000 字 | 未訂上限 | 未登錄 |
| 不選開放取用的費用 | 未登錄任何費用 | 無 | 未登錄任何費用 |
| 開放取用的費用 | GBP 3,142 | USD 3,000 | USD 3,390 |
| 同儕審查 | 雙向匿名 | 單向匿名 | 單盲 |
| 第一次答覆 | 三到五個月內回覆 | 25 天 | 17 天（中位數） |

有些很容易想到的名字不在名單上，因為它們向每位作者收費，而預算是零：

| 被排除 | 登錄的費用 |
|---|---|
| ACM Transactions on Computer-Human Interaction | USD 1,800 |
| PACM HCI (CSCW) | USD 1,000 |
| Journal of Medical Internet Research | USD 3,350 |
| npj Digital Medicine | USD 4,290 |

這些是定價。作者的機構可能有涵蓋費用的協議，所以放棄其中任何一本之前，應該先問圖書館。

條目沒說的事同樣重要：第一張表的三本期刊，審稿人如何看待訪談研究，都還標著 `(pending)`。這裡的符合，依據是主題、篇幅與費用，不是關於方法的證據。

### 2. 補助單位要求立即開放取用

> **作者**：「補助單位要求文章在刊出當天就開放。預算還是零。」

同一個指令加上 `--require-oa`，會刪掉 *International Journal of Human-Computer Studies* 與 *Computer Supported Cooperative Work*：它們登錄的立即開放取用途徑只有付費一種。

有一本主題符合的期刊，登錄為作者與讀者都免費：**Journal of Human-Technology Relations**。它收最多 10,000 字的研究論文，採雙向匿名審查。它的主題表很小（符合的主題只有 9 篇），所以要先讀它的收稿範圍與最近幾期。

*Interacting with Computers* 仍留在名單上，但對這位作者來說是錯的：它的費用以英鎊登錄，而這項檢查只比較美元金額。費用欄出現其他幣別時，必須由人來讀。

### 3. 第一本期刊拒稿

> **作者**：「第一本期刊以不符範圍為由拒稿。接下來呢？」

三筆條目都還沒有後備鏈條，誠實的回答就是直說。另外有兩條路：

- 回到第 1 步的名單。條件沒有變，另外兩本仍是候選。
- 執行 `similar_journals.py`，但要小心解讀。以 *International Journal of Human-Computer Studies* 為目標，排第一的是 *Contemporary Educational Psychology*，因為出版社、開放取用模式與規模也計入。到第五名的 *Human-Computer Interaction*，才與這篇論文的主題相同。

### 4. 沒有涵蓋的領域

> **作者**：「那護理期刊呢？」

知識庫只有一本護理期刊，談心理社會與精神衛生護理；沒有綜合護理或護理資訊的期刊。它沒辦法為這個領域排名，而憑模型記憶列出的名單，背後沒有任何條目支持。這裡該問的是圖書館員或護理領域的同事。

## 重點

- **預算比主題更能決定結果。** 還沒談到適不適合，零預算就已經刪掉最知名的幾個開放取用去處。
- **免費刊登與立即開放是兩個問題。** 訂閱制期刊可以滿足前者，卻過不了後者。
- **空白也是資訊。** 沒有關於訪談研究的紀錄，表示作者該去看最近幾期，不表示這個方法受歡迎或不受歡迎。
- **費用欄要自己讀。** 幣別、定價與機構協議，不是一個篩選條件能解決的。

## 授權

本案例採 [CC BY-SA 4.0](../../LICENSE) 授權。
