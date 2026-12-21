# 自動化 Scripts

> 2026-12-18 自 [README](../../README.zh-Hant.md) 移來；除標題層級與相對連結外，內文未改。
這份清單比英文版舊；目前的完整清單見 [docs/SCRIPTS.md](../SCRIPTS.md)（英文）。


`skills/journal-atlas/scripts/` 下 9 個 Python 3.10+ scripts，MIT 授權。從 skill root 執行：`cd skills/journal-atlas && python scripts/<name>.py`。

| Script | 用途 | 典型用法 |
|--------|------|---------|
| `query_journals.py` | 結構化布林過濾（publisher / OA model / h-index / quartile / AI policy / embargo / methodology） | `--field psychology --quartile Q1 --no-ai-permission-gate` |
| `fit_score.py` | 加權軟性適配評分 + 硬性條件淘汰。主題占該刊文章的十分之一，或達到 500 篇，就得滿分；文章數少的表格，分數會接近中間值。至少有一個主題相符的刊物排在前面（[設定方式](../status/TOPIC_SHARE_2026-12.md)） | `--topics "embodied cognition" --methodology theoretical --word-count 12000` |
| `similar_journals.py` | 8 維度加權相似度 | `--target phenomenology-and-the-cognitive-sciences --top-n 5` |
| `related_papers.py` | OpenAlex Works API 在指定期刊內搜尋 | `--journal pcs --keywords "embodied cognition,self-state"` |
| `import_openalex.py` | 從 OpenAlex 生成符合 v1.3 schema 的 entry | `--issn 1568-7759 --field psychology --dry-run` |
| `validate_structure.py` | Schema 驗證；CI 每個 PR 都會跑 | （不帶參數即驗證全部） |
| `bundle_for_upload.py` | 合併 journal 檔案上傳 ChatGPT GPT（20 檔上限） | `--out-dir dist/` |
| `update_metrics.py` | 從 OpenAlex 刷新既有 entries metrics；提出 diff | `--field psychology --apply` |
| `topic_trend_scan.py` | 掃描期刊近期 topic 分佈；keyword 存在檢查 | `--issn 0959-3543 --keywords "BDSM,autoethnography"` |

完整設定與範例見 [scripts/README.md](../../skills/journal-atlas/scripts/README.md)。
