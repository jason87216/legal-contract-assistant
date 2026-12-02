# Legal Contract Assistant｜台灣合約審查助手

> 以本機法條、審查規則與可替換的 AI 模型，產生可追溯的合約風險報告。

Legal Contract Assistant 是一個面向台灣買賣、租賃、勞動、承攬、委任與借貸合約的初步審查工具。使用者可貼上文字或上傳 TXT、可擷取文字的 PDF、DOCX（上限 8 MB），選擇審查立場，再以純本機 dry-run 或外部／本機模型產生 Markdown 報告。

報告會整理風險主題、缺漏事項、修改建議、相關法條與來源網址。模型只能使用系統提供或工具查得的法條證據；正式使用仍應由合格法律專業人員確認。

> 本工具只提供初步風險整理，不構成法律意見。

## 企業問題

一般聊天模型可以快速閱讀合約，但若沒有受控的法條來源、審查規則與引用限制，容易產生無法追溯或過度自信的法律敘述。

這個專案將合約審查拆成可驗證的工程流程：

1. 接收合約文字與使用者選擇的合約類型、審查立場。
2. 以本機規則辨識風險主題、缺漏項目與初步風險。
3. 從 SQLite 法條快取或可替換檢索器取得候選法條。
4. 必要時讓模型透過唯讀工具補查法條。
5. 將法條、來源與審查上下文交給報告產生器。
6. 輸出固定結構的 Markdown 報告供人類複核。

## 為什麼不只是 LLM 包裝

### 法條證據先於模型文字

法條名稱、條號、內容與來源網址來自本機快取或檢索工具。Prompt 明確限制模型只能引用 related articles、candidate articles 或工具查詢結果，不能自由補充未提供的法條、判決或函釋。

### 規則與模型責任分離

Python 規則先辨識明確風險與缺漏，並以 13 條 `llm_review` 規則標出需看上下文的候選條款。模型將【需你判斷】項目判為「有風險」或「低風險（已檢查）」，逐項檢查 `llm_checklist` 並撰寫可追溯報告。未使用模型時，dry-run 將候選條款列為風險並標示「需人工確認」，檢查清單也交由人工確認。

### 檢索與生成保持分離

法條搜尋、候選條文排序與精確條號查詢由後端工具處理；模型只取得整理後的證據。檢索失敗時不會要求模型自行補造法源。

### 工具能力可以重用

GUI、CLI、MCP server 與模型 native tool calling 共用法條搜尋、候選法條檢索與精確條文查詢能力，避免每個介面複製一套法律資料邏輯。

## 架構

    React GUI / CLI / MCP client
                 |
                 v
             FastAPI
                 |
                 v
        ContractReviewService
          |              |
          v              v
    Review rules    Statute retrieval tools
                         |
                         v
                    SQLite cache
                         |
                         v
          Native tool calling / dry-run
                         |
                         v
              Markdown review report

## 核心能力

### 合約與立場

- 買賣、租賃、勞動、承攬、委任、借貸或選「不指定模式」（`auto`／`unknown`，不自動分類）；
- 中立、甲方或乙方審查立場；
- 貼上文字或上傳 TXT、PDF、DOCX（8 MB 上限；PDF 必須含可選取文字，不含 OCR）；
- 長合約截斷警告與明確停止原因。

### 可追溯檢索

- **官方法條資料**：以法務部全國法規資料庫開放資料 API 匯入 16 部與合約相關的法律及勞動基準法施行細則，共約 3,700 條，包括民法、消費者保護法、民事訴訟法、勞動基準法、勞工保險條例、勞工退休金條例、就業服務法、性別平等工作法、勞資爭議處理法、土地法、租賃住宅市場發展及管理條例；記錄資料日期，可隨官方每週更新重新匯入；
- **精選法條（候選範圍）**：依合約類型把條文分成主要與次要兩層，並標註中文主題（`contract_scope_seed.json`）。例如租賃的主要條文是民法第 421～456 條、土地法第 97～100 條與租賃住宅條例第 5～12 條；耕作地、基地租賃與各類合約共用的債編通則列為次要。範圍另外納入審查規則引用的法條與 38 條人工標註主題的條文，共約 550 條。報告的候選法條只在這個範圍內檢索，主要條文排序優先，條文使用官方現行版本；
- **風險規則對應法條**：98 條審查規則依合約類型套用，各自指定法律依據。87 條比對特定寫法（`match`），11 條檢查必要約定是否缺漏（`missing`）。其中 13 條以 `llm_review` 標記需看上下文的用詞，命中後交由模型判定。
- **交給模型判斷的檢查清單**：無法從字面穩定判斷的事項（例如標的規格是否足以特定、保固範圍是否明確）不寫成規則，改列入 `llm_checklist_seed.json`，連同可參考的法條交給模型逐項檢查，dry-run 報告則列為需人工確認；
- 依合約類型、風險主題與法律用語搜尋，候選法條合併、排序並附官方來源網址；
- 預設使用關鍵字檢索（`keyword`），可選用本機向量（`vector`）與混合檢索（`hybrid`，以倒數排名融合結果）。詳見 [RAG 檢索說明](docs/RAG.md)。
- 精確條號查詢（例如 勞動基準法 第 9-1 條）；

### 模型與工具邊界

- OpenAI-compatible、Anthropic 與 Gemini provider boundary；
- 支援本機 llama.cpp 與 Ollama；
- 模型可呼叫 search statutes 與 lookup article 等唯讀工具；
- 後端執行工具並把結果送回模型；
- API key 僅保存於本機環境檔，並在 GUI 遮罩顯示。

## 責任邊界

| 本機規則與檢索 | LLM | 人類 |
| --- | --- | --- |
| 辨識明確風險與缺漏，標出 13 條 `llm_review` 規則命中的候選項目 | 將【需你判斷】項目判為「有風險」或「低風險（已檢查）」，檢查 `llm_checklist` 並撰寫可追溯報告 | 確認合約事實與商業背景，處理 dry-run 標示「需人工確認」的項目 |
| 提供法條、條號與來源網址 | 必要時呼叫核准的唯讀工具 | 驗證法條時效與適用性 |
| 限制可引用的法律資料 | 不得自行創造未提供的法源 | 決定是否採納修改建議 |

## 技術證據

| 能力 | 專案中的證據 |
| --- | --- |
| Python / FastAPI | 合約審查服務、API 與本機 GUI backend |
| React / TypeScript | 合約輸入、Provider 設定與 Markdown 報告介面 |
| SQLite | 法條快取、審查規則與可重建的本機資料 |
| Tool Calling | 多種 provider 的 native tool protocol 與共用唯讀法條工具 |
| MCP | 對外提供法條搜尋、候選檢索與精確查詢 |
| Testing | Provider contract、API、法條檢索與報告引用測試 |
| Windows delivery | 雙擊啟動、PowerShell runtime 與 release zip 流程 |

## 展示方式

建議面試時先使用 dry-run，證明即使沒有 API key，系統仍具備本機規則、法條檢索、來源網址與固定報告結構；再切換模型，說明 provider 是可替換邊界。

可展示：

- 同一份租賃合約在甲方與乙方立場下的不同建議；
- 法條引用與官方來源連結；
- 模型 native tool calls 使用後端法條工具；
- API key 遮罩與純本機 dry-run。

## 90 筆標註案例離線評估

使用內附標註資料包，測量合約分類、規則風險、主題命中、法條映射與 dry-run 報告結構：

```bash
python -m scripts.evaluate --out-dir reports
```

評估結果與解讀限制見 [reports/evaluation.md](reports/evaluation.md)。審查規則已改寫為通用寫法，不再貼合測試包的特定字串；測試包標籤沿用舊規則主題，由 `scripts/testpack_theme_map.json` 對應到新規則，改交模型判斷的主題不計入規則命中率。**這批資料曾用於撰寫規則，數字不代表獨立測試的真實法律審查準確率。**

執行會重新輸出 `reports/evaluation.md`（評估指標表）與 `reports/evaluation.json`（各案例細節）；GitHub Actions 會在 CI 中產生 `offline-evaluation` artifact 供下載。**這不是 LLM 回答準確率，也不代表法律審查正確率。** `citation_relevance` 是法條映射命中的代理指標，並非人工法律相關性評分；每筆只有一個預期風險主題，不能宣稱完整多標籤 Recall。

### 其他評測

評測涵蓋六類合約，包含 90 筆標註案例、110 筆產生案例（`scripts.evaluate_generated`）、31 份由國考題庫種子改寫的整份合約、62 條法院判決條款（30＋32）、13 條官方定型化契約範本條款及 11 條合法寫法探針。另有候選法條檢索、LLM 第一階段對照（`scripts.evaluate_llm`）及結合規則與 LLM 的系統層評測（`scripts.evaluate_system`）。現有各條款集的結果均已檢視，並用來調整規則、標註或解析器，因此屬開發與回歸集，分數不代表未見資料的獨立盲測準確率。詳見[評測計畫與執行說明](docs/EVALUATION_PLAN.md)。

### 候選法條檢索評測

比較報告「候選法條」的不同檢索做法：查詢用整份合約或只用被規則命中的條款，搜尋範圍是精選法條（候選範圍）或全部匯入法條。標準答案是預期風險主題所屬規則引用的法條，指標為前 5、前 12 名命中率（R@5、R@12）與平均倒數排名（MRR）：

```bash
python -m scripts.evaluate_retrieval --out-dir reports
```

輸出 `reports/retrieval_evaluation.md` 與 `reports/retrieval_evaluation.json`。測試包同時用於撰寫規則與詞表，數字只用來比較做法，不代表準確率。

## 體驗與深入閱讀

- [一般使用者快速開始](START_HERE.zh-TW.md)
- [繁體中文操作手冊](USER_GUIDE.zh-TW.md)
- [本機開發、Provider 與測試說明](DEVELOPMENT.md)
- [架構概覽](docs/overview.md)
- [評測計畫與執行說明](docs/EVALUATION_PLAN.md)：規則、檢索、LLM 各項評測的指令、資料與解讀限制

## 安全與限制

- 使用遠端模型時，合約文字可能送往所選 provider；敏感合約應優先使用 dry-run 或受控本機模型。
- .env、API key 與本機資料庫不應提交。
- 支援 TXT、含文字層的 PDF 與 DOCX；掃描 PDF、圖片與舊版 .doc 不支援，需先 OCR 或轉換。
- 法條資料依匯入當時的官方資料日期；本機快取與模型輸出都不能取代最新官方法規確認與專業法律意見。

## 授權條款

MIT License。詳見 [LICENSE](LICENSE)。

法條資料來源：法務部全國法規資料庫開放資料（[中文法律](https://law.moj.gov.tw/api/Ch/Law/JSON)，亦列於[政府資料開放平臺](https://data.gov.tw/dataset/18289)），依[政府資料開放授權條款－第1版](https://data.gov.tw/license)使用；資料日期記錄於 `src/legal_contract_assistant/data/official_statutes.json`。
