# 譜系 Lineage

> 2026-12-18 自 [README](../../README.zh-Hant.md) 移來。


Journal Atlas 立基於 20 年期刊推薦器的傳統。我們承認前人工作，將自己定位在這個譜系**之內**，而非之外。

| 年份 | 系統 | 方法 | 狀態 |
|------|------|------|------|
| 2007 | [JANE](https://jane.biosemantics.org/)（Schuemie & Kors, *Bioinformatics*）| PubMed 文本相似度 | 運作中，僅限生醫 |
| 2007 | [eTBLAST](https://pubmed.ncbi.nlm.nih.gov/17452348/)（Errami et al., *Nucleic Acids Research*）| 三合一：reviewer + journal + duplicate detection | Server 已關 |
| 2015 | [Elsevier Journal Finder](https://journalfinder.elsevier.com/)（Kang et al., *RecSys*）| NLP + Okapi BM25，限 Elsevier 自家 catalog | 運作中，vendor lock-in |
| 2018 | [Maglet](https://ieeexplore.ieee.org/document/8660987/)（Mohtaj & Tavakkoli, *IST*）| 波斯語區域推薦器 | 學術出版 |
| 2022 | [Open Journal Matcher](https://github.com/MarkEEaton/open-journal-matcher)（Eaton, CUNY）| spaCy word vectors over DOAJ；提出「[pervious technology](https://academicworks.cuny.edu/kb_pubs/261)」概念 | 2022/07 下線 |
| 2021– | [B!SON](https://service.tib.eu/bison/)（TIB + SLUB Dresden，BMBF-funded）| Elasticsearch + BM25 + OpenCitations + ML semantic | **當前 OA 推薦的 state of the art** |

## 向 Open Journal Matcher（OJM）致敬

本專案特別感謝 **Mark E. Eaton 的 Open Journal Matcher**（2020-2022）。2022 年 7 月，Eaton 把 OJM 下線，寫道：

> *「我希望有人能接手我未完成的工作，做出類似的東西，或基於 OJM 的程式碼擴充。學術期刊推薦這塊不該完全留給大型出版商。」*
> —— Eaton (2022), [The last days of the Open Journal Matcher](https://kingsboroughlibtech.commons.gc.cuny.edu/2022/07/29/the-last-days-of-the-open-journal-matcher/)

**Journal Atlas 是對這份邀請的一個回應。**

Eaton 的對應論文 [*On the ethics of working with library technology*](https://academicworks.cuny.edu/kb_pubs/261) 提出了「**pervious technology**」概念 —— 使用者可深入、修改、調整的工具。Journal Atlas 把這個想法擴展：OJM 在「程式碼層」是 pervious 的，Journal Atlas 在「資料層」是 pervious 的。**知識本身就是產品**，不是維護者一停就跟著結束的託管服務。

## 用圖書館的話來說

Open Journal Matcher 是圖書館員做的，而這個專案的兩半，圖書館實務早有名稱。技術服務建立館藏：採訪、編目、權威控制。讀者服務依館藏回答一個人的問題。Journal Atlas 也是這樣組織的，兩項工作都由 AI 在維護者的指示下擔任。

| 圖書館實務 | 在 Journal Atlas |
|---|---|
| 參考晤談 | skill 先問清楚論文，才開始推薦（[SKILL.md](../../skills/journal-atlas/SKILL.md) 第 1 步） |
| 編目紀錄與其來源 | 每個投稿去處一個條目；每項事實附來源連結，每個條目標示證據查核到哪一級 |
| 紀錄裡的「未詳」 | 寫明原因的空白，不用猜測填補 |
| 權威控制 | 部分做到：以 ISSN 為鍵的 spine 把同一本期刊在不同來源的紀錄接起來（[spine/](../../skills/journal-atlas/scripts/spine/)） |
| 更正紀錄 | [爭議處理流程](../GOVERNANCE.md)與 `Disputed` 標記 |

這裡說的是工作怎麼分，不是宣稱具備館員的專業判斷：沒有任何一級代表有人查核過該條目，README 說明[分級](../../README.zh-Hant.md#版本與品質分層-tier-system)的地方就這樣寫。本專案的營運獨立於任何出版社，條目與程式碼任何人都可以依其授權分叉。

## Journal Atlas 加進譜系的三件事

語料庫是看得見的那部分，但它不是貢獻本身。這三件裡有兩件是**方法**，而方法可以
移轉到這個專案永遠不會涵蓋的領域。

**1. 一套判斷適配性的方法** —— [`fit_score.py`](../../skills/journal-atlas/scripts/fit_score.py)
加上 [CONSUMPTION_CONTRACT.md](../../skills/journal-atlas/CONSUMPTION_CONTRACT.md)。硬性
條件負責淘汰，六個加權維度負責排序活下來的。真正讓它能用的紀律在於它怎麼處理無知：
沒有證據的維度回傳**未知**而不是中位數，剩下的權重重新正規化，然後結果依「已知的
有多少」按比例往中性收縮。所以分數出來時帶著證據覆蓋率，而 `62.5/100 · 45%
evidence` 讀起來就是一個比 `73.0/100 · 75% evidence` 更弱的主張。這一整套跟期刊
沒有任何關係，換個領域照樣成立。

**2. 一套用 AI 建語料庫而不編造的方法** ——
[WO2_SOFT_METADATA_BATCH.md](../workorders/WO2_SOFT_METADATA_BATCH.md)。每個場域
跑三層（政策、定位、經驗），跨語言來源是強制不是選配，而決定一切的只有一條規則：
**有來源 URL 的事實，或是一個記下了理由的空白。** `review_time：SciRev 回傳 0 篇
評論` 是一個正確的輸出。這條 pipeline 就是一天之內把語料庫從 163 帶到 399 的東西，
也是貢獻者可以指向自己領域的東西。

**3. 標準是可以 fork 的，不必吵。** 兩種歧見走兩種機制。如果某個**宣稱**錯了，
[爭議流程](../GOVERNANCE.md)就地更正。如果你覺得**標準**錯了 —— Estimated 太寬鬆、
AI-Researched 根本不該出貨、權重校準有問題 —— 你 fork、改規則、跑你自己的版本。
這件事在這裡特別便宜，正是因為沒有服務需要複製：clone 一個 repo、改 Markdown，
完成。兩個標準不同的語料庫可以對不同的讀者都是對的，而那是一個只有單一託管答案的
工具做不到的事。

我們跟 B!SON 互補，不競爭。用 B!SON 發現候選 OA 期刊，再讀 Journal Atlas 該期刊頁面，了解投稿*實際上*會碰到什麼。完整資料來源與參考資料見 [INSPIRATION.md](../../INSPIRATION.md)。
