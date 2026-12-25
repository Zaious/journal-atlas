# 一篇排班 app 的訪談研究

> 🌐 **Languages**: [English](../nurses-scheduling-app-interviews.md) | 繁體中文
>
> **日期**：2026-12-25（條目與計分改變後重跑；初版 2026-12-22）
> **領域**：hci（與醫療照護相鄰）
> **論文的性質**：為本頁虛構。沒有人寫過或投過這篇論文。
> **結果的性質**：取自當天的程式輸出與條目，版本是 commit `45cef169`。這是一份逐步示範，不是對話紀錄；條目或計分更新後，結果會不同。

作者有一篇篇幅不長的質性論文，沒有錢付出版費用。本頁依序走過三次變化：必須立即開放近用、第一本期刊拒稿、作者問起一個知識庫只收了三本期刊的領域。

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
- [x] **條件改變的連鎖反應**：不花錢又要開放近用，會刪掉什麼
- [x] **拒稿後的走法**：沒有登錄後備期刊時怎麼辦
- [x] **誠實面對收得很少的領域**：護理期刊
- [x] **比較**：三本期刊並列

## 逐步示範

### 1. 第一個問題

> **作者**：「我有一篇 7,000 字的訪談研究，談護理師如何使用排班 app。有倫理審查許可，沒有費用預算。哪些期刊適合？」

先用條目所使用的主題名稱描述論文，再計分（在 `skills/journal-atlas/` 底下執行）：

```bash
python scripts/fit_score.py \
    --topics "Innovative Human-Technology Interaction,Usability and User Interface Design,Mobile Health and mHealth Applications,Electronic Health Records Systems,Healthcare Technology and Patient Monitoring" \
    --methodology qualitative --word-count 7000 --apc-budget 0
```

893 筆條目裡有 738 筆通過，其中 43 筆主題符合。程式在名單之前先印出一段警告：

> WARNING: the entries searched do not cover the subject well. Venues that publish much on each topic: "Mobile Health and mHealth Applications" (2), "Electronic Health Records Systems" (1), "Healthcare Technology and Patient Monitoring" (1). Treat the first places as leads and not as recommendations.

意思是條目對這個題目涵蓋不足，前幾名只能當線索，不是推薦。這篇論文偏科技的一半，知識庫收得多；偏醫療的一半收得很少。名單裡沒有一筆符合五個主題中的三個以上。在預算負擔得起的刊物裡，與題目相符得少的排在後面，即使分數比較高。計算時把各主題相符的強度加總，所以兩個很弱的相符，不會勝過一個很強的。

前十名裡有三本期刊，有不必付開放近用費用的途徑，已登錄的事實也足以討論，這裡當作線索列出：

| | Human-Computer Interaction | Interacting with Computers | International Journal of Human-Computer Studies |
|---|---|---|---|
| 名次 | 3 | 5 | 8 |
| 符合的主題（文章數） | Usability 228、Human-Technology Interaction 187（歷年） | Human-Technology Interaction 42、Usability 21（2021–2025 年共 235 篇） | Human-Technology Interaction 46、Usability 29（2021–2025 年共 625 篇） |
| 篇幅 | 未訂上限 | 長篇論文建議 7,000–12,000 字 | 未訂上限 |
| 不選開放近用的費用 | 通常免費：條目有寫明 | 通常免費：未登錄任何收費 | 通常免費：條目有寫明 |
| 開放近用的費用 | USD 4,536 | GBP 3,142 | USD 3,000 |
| 同儕審查 | 單向匿名 | 雙向匿名 | 單向匿名 |
| 第一次答覆 | 12 天（平均） | 三到五個月內回覆 | 25 天 |

程式對這三本都加註：沒有紀錄說明是否收投稿費。這一項要自己查。

排在它們前面的，要先查證。第一名是 *International Journal of Mobile Human Computer Interaction*，條目記了開放近用的費用，但沒寫開放近用是不是可以不選，所以程式把費用標成「unknown」，並提醒要自己查。第 2 與第 4 名是研討會系列，完全沒有登錄費用。

有四個知名的名字向每位作者收費，程式的處理分成兩種：

| 名稱 | 登錄的費用 | 程式怎麼處理 |
|---|---|---|
| ACM Transactions on Computer-Human Interaction | USD 1,800 | 留在名單，第 27 名，附註記 |
| PACM HCI (CSCW) | USD 1,000 | 留在名單，第 28 名，附註記 |
| Journal of Medical Internet Research | USD 3,350 | 刪除：超出預算 |
| npj Digital Medicine | USD 4,290 | 刪除：超出預算 |

兩本 ACM 期刊的註記說：除非作者的機構有 ACM Open 協議，否則要付這筆費用，所以排在預算負擔得起的刊物之後。它們的分數比前面多數刊物高；機構如果有協議，它們就該排在前面。所以對這兩本，第一件事是問圖書館。另外兩本的費用是定價，也值得問一下圖書館。

條目沒說的事同樣重要：第一張表的三本期刊，對訪談研究的接受程度都還標著 `(pending)`。這裡的符合，依據是主題、篇幅與費用，不是關於方法的證據。

### 2. 補助單位要求立即開放近用

> **作者**：「補助單位要求文章在刊出當天就開放。預算還是零。」

同一個指令加上 `--require-oa`，第一張表的三本期刊全部刪掉：它們登錄的立即開放近用途徑只有付費一種。幣別不影響結果，*Interacting with Computers* 被刪除的理由就是「APC GBP 3,142 exceeds budget $0」。

主題符合的還剩 26 筆，其中只有一本登錄為作者與讀者都免費：**Journal of Human-Technology Relations**，排在第 6 名。它收最多 10,000 字的研究論文，採雙向匿名審查。它的規模很小：2021 到 2025 年共 35 篇，符合主題的 2 篇，所以要先讀它的收稿範圍與最近幾期。

其餘有 16 筆是 ACM 的期刊與會議，一筆是 Frontiers 的分區，都附有「除非機構有協議，否則要付費」的註記；另有八筆程式不知道費用，例如 *Interaction design & architecture(s)*：「open access; fee not read, check it」。這些要由人去查。

### 3. 第一本期刊拒稿

> **作者**：「第一本期刊以不符範圍為由拒稿。接下來呢？」

三筆條目都還沒有登錄後備期刊，誠實的回答就是直說。另外有兩條路：

- 回到第 1 步的名單。條件沒有變，另外兩本仍是候選。
- 執行 `similar_journals.py`，但要小心解讀。以 *International Journal of Human-Computer Studies* 為目標，排第一的是 *Consciousness and Cognition*，因為研究方法、出版社、開放近用模式與規模也計入。第二名的 *Human-Computer Interaction* 才與這篇論文的主題相同。

### 4. 只有三本期刊的領域

> **作者**：「那護理期刊呢？」

知識庫有三本護理期刊：*Journal of Advanced Nursing*、*International Journal of Nursing Studies*，以及一本談心理社會與精神衛生護理的期刊。沒有護理資訊的期刊。

第一次的名單沒有帶出它們，因為描述論文時只用了科技與病歷系統的主題。再加上「Nursing Roles and Practices」與「Nursing education and management」兩個主題，前兩本就排到第 3 與第 11 名：

| | Journal of Advanced Nursing | International Journal of Nursing Studies |
|---|---|---|
| 篇幅 | 8,000 字 | 2,000–7,000 字，不含參考文獻與表格 |
| 投稿費 | 無 | 未登錄 |
| 開放近用的費用 | USD 5,540 | USD 5,200 |
| 同儕審查 | 雙向匿名 | 雙向匿名 |
| 第一次答覆 | 5 天（中位數，2025 年） | 9 天 |
| 訪談研究 | 接受 | 未登錄 |

其實用一個普通的詞也可以。改用 `--topics "nurses,scheduling app"`，程式會說沒有刊物登錄「scheduling app」，而同樣這兩本排在第 1 與第 2 名。第 3 名就是一本師資培育的期刊，可見名單很快就離開了護理領域。

這是線索，不是這個領域的排名。兩本綜合護理期刊看不出還有哪些選擇，而憑模型記憶列出更長的名單，背後沒有任何條目支持。其餘的該問圖書館員或護理領域的同事。

## 重點

- **預算很早就決定了結果。** 零預算刪掉 81 筆，其中 37 筆是因為不選開放近用也要付的費用，例如投稿費。最知名的兩本留了下來，但排在所有主題符合、預算也負擔得起的刊物之後。
- **先看警告，再看名單。** 條目幾乎沒有涵蓋題目的一半時，前幾名看起來仍然像是答案。
- **用什麼主題詞，決定看得到什麼。** 加上兩個護理主題，就帶出第一次漏掉的兩本期刊。
- **免費刊登與立即開放是兩個問題。** 訂閱制期刊可以滿足前者，卻過不了後者。
- **空白也是資訊。** 沒有關於訪談研究的紀錄，表示作者該去看最近幾期，不表示這個方法受歡迎或不受歡迎。
- **費用欄要自己讀。** 定價、機構協議與標成「unknown」的費用，不是一個篩選條件能解決的。

## 授權

本案例採 [CC BY-SA 4.0](../../LICENSE) 授權。
