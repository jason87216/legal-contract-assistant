# 解析器修正與離線核對（2026-12-02）

發布註記：評測／修正完成後，使用者另行授權 push；下文『未提交或推送』保留各階段當時的狀態。本次只發布程式、摘要及原始評測回覆；stdout／stderr、pytest 與 console 日誌只保留在本機。

依使用者「先修」授權，僅修改判定擷取方式、回歸測試與說明。未修改產品提示詞、規則或評測資料，未直接檢視／複製 .env，未新增模型呼叫，未提交或推送。

## 修正

- 以完整引述或主題定位項目區塊／表格列，再讀明確判定欄位及標題判定；支援引述前判定、長引述、縮寫主題及一般條列。
- 隔離相鄰條款、多主題摘要、契約引述字詞與整體等級；缺漏或矛盾仍保持 unparsed／conflict，不猜判定。
- 未改 parse_verdict 介面。未標欄位的短句仍有保守的 60 字元備援，僅搜尋匹配項目內完整引述之後；未知版型或任意敘述仍可能無法解析。

## 驗證

- 完整測試（本機紀錄：`pytest.txt`）：**160 passed in 32.20s**，原 147 項加 13 項回歸測試；系統層模組 21 項通過。
- [134 項離線回放](audit.json)：91 項人工整理全部一致，含 1 項生成失敗、沒有判定的記錄，仍維持 unparsed。這驗證文字擷取，不是法律結論正確性。
- 只改變 4 項原本漏抓的解析結果，其餘 130 項不變；3 項是本次系統層案例，另 1 項是先前 Gemini 3.8 的舊回覆。
- 回歸測試涵蓋：三個已知格式、表格各列、一般條列、多主題摘要、相同前綴不同條款、引述內容、整體等級及明確判定衝突。
- 首輪失敗重現（本機紀錄：`../parser_fix_red_2026-12-02.txt`） 與 [修正前解析快照](before.json) 保留。

## 原始 40 份回覆離線重算

原始 raw、run.json 與摘要未覆寫；只複製 raw 及 run.json 到 rescored，再呼叫既有 score。每個來源檔案均核對 SHA-256，內容不變；各目錄 provenance.json 保留來源與修正版解析器雜湊。

| 項目 | Gemini 修正前 | Gemini 修正後 | NVIDIA 修正前 | NVIDIA 修正後 |
| --- | --- | --- | --- | --- |
| 漏判 | `loan_05` | `loan_05` | 無 | 無 |
| 正確排除 | `H-lease-2` | `H-lease-2`、`H-lease-4` | 無 | 無 |
| 保留風險且符合標籤 | `H-lease-1`、`H-labor-1`、`H-mandate-3` | `H-lease-1`、`H-labor-1`、`H-work-2`、`H-mandate-3` | `loan_05`、`H-lease-1`、`H-labor-1`、`H-work-2`、`H-mandate-3` | `loan_05`、`H-lease-1`、`H-labor-1`、`H-work-2`、`H-mandate-3` |
| 誤報 | `H-work-7` | `H-work-7` | `H-lease-2`、`H-work-7`、`H-work-9` | `H-lease-2`、`H-lease-4`、`H-work-7`、`H-work-9` |
| 各次不一致 | `H-work-9`、`H-sale-3` | `H-work-9`、`H-sale-3` | `H-sale-3` | `H-sale-3` |
| 無法解析 | `H-lease-4`、`H-work-2` | 無 | `H-lease-4` | 無 |

無法解析歸零不代表判定都符合標籤：NVIDIA 的四條正常樣本現在都列為誤報。Gemini 與 NVIDIA 原本各次不一致的條款也仍存在。下列新摘要是同一批回覆重新擷取，沒有重新生成。
- [Gemini 修正後摘要](rescored/20261201-201111-gemini-flash-latest/summary.md)
- [NVIDIA 修正後摘要](rescored/20261201-202120-z-ai_glm-5.3-flash/summary.md)
- [新舊比較 JSON](rescoring.json)；三份單次補跑也已離線核對，判定不變。

## 重現

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m scripts.evaluate_system score reports\parser_fix_2026-12-02\rescored\20261201-201111-gemini-flash-latest
.venv\Scripts\python.exe -m scripts.evaluate_system score reports\parser_fix_2026-12-02\rescored\20261201-202120-z-ai_glm-5.3-flash
```

score 只讀取保存的回覆，不讀 API 設定、不呼叫模型。未執行擴大測試。當前 --all 為 46 條，每模型 --runs 3 會產生 138 份報告。

修改檔案：scripts/evaluate_system.py、tests/test_evaluate_system.py、docs/EVALUATION_PLAN.md；本報告與主報告另記錄新舊差異。
