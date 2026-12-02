# 在家測試紀錄（2026-12-01）

依據：`legal-contract-assistant_在家測試說明書.md`。

發布註記：評測完成後，使用者另行授權提交與推送成果，不合併。下文保留各執行階段的歷史狀態；console、安裝、pytest 與逐次 API 日誌僅在本機保留，GitHub 發布摘要及原始評測回覆。新模型比較見 `model_comparison_2026-12/report.md`（已移除）。

> **2026-12-02 移除**：本文第 3、4 步的 LLM 結果 `llm_eval/20261201-011258-gemini-flash-latest/` 有 9／18 份輸入帶測試包標籤（見 f9c4f31），合併前已刪除，下文連結失效；要看可從提交 c78b549 取回。`model_comparison_2026-12/` 同樣有測試包答案標籤外洩（見 `f9c4f31`），已自 `main` 移除，原始檔可從提交 `bfe4e86` 取回。去標籤後的重跑與全量比較見 [home_test_2026-12-02.md](home_test_2026-12-02.md) 與 [system_full_2026-12-02.md](system_full_2026-12-02.md)。

## 執行狀態

本機修改已依使用者要求備份至 GitHub 草稿 PR #11，沒有合併。之後已切換到說明書指定的 `docs/contract-test-set`／`fdf5e249259385566f54c7971c3da18c4b00da4c`。

最初完整測試因缺少 `docx` 模組在收集階段中止。使用者隨後要求「補齊」，已完成原專案 `.venv` 的基礎、測試、CUDA PyTorch 與 RAG 套件安裝，GPU 實際運算驗證通過。

補齊後第一次重跑完整測試得到 `134 passed, 2 errors in 31.30s`，退出碼 1；錯誤為 Windows 環境變數長度限制。使用者隨後明確要求處理錯誤，已僅替三種檔案上傳測試設定簡短案例名稱，重跑完整測試得到 `135 passed in 35.84s`，退出碼 0。檢索評測已完成，關鍵字、向量、混合三種方法皆未被略過。Gemini 評測先前遭自動審核拒絕；在提供全部輸入預覽並請使用者授權後，使用者完成金鑰設定並回覆「好了」，之後已實際完成 72 份回覆與離線評分，失敗 0 份、空白 0 份、重試 0 次。第 4 步已整理 42 列，正確性欄全部留白。

## Windows 測試錯誤修正（使用者另行授權後）

僅修改 `tests/test_document_upload.py` 的上傳格式參數化裝飾器，加入 `ids=["txt", "docx", "pdf"]`，避免 pytest 將整份 DOCX 位元組放入 `PYTEST_CURRENT_TEST` 環境變數。沒有改變測試輸入、斷言、測試數量、產品程式、審查規則或評測資料。

修正前的重現證據保留在 `reports/home_test_pytest_after_setup_2026-12.txt`，含設定及收尾階段相同的環境變數長度錯誤。修正後執行：

```powershell
.venv\Scripts\python.exe -m pytest -q 2>&1 | Tee-Object -FilePath reports\home_test_pytest_fixed_2026-12.txt
```

實際輸出：`135 passed in 35.84s`；退出碼 0。`git diff --check` 通過。此次修正沒有提交或推送。

## 環境補齊與驗證（使用者另行授權後）

全部在 `<專案根目錄>` 執行，僅更新此專案 `.venv`。套件快取位於專案 `.cache/uv`；沒有變更全域工具、顯示卡驅動、requirements 檔案或 `.env`。

硬體檢查：`nvidia-smi` 回報 RTX 5070、驅動版本 621.01、CUDA UMD Version 13.5。依 PyTorch 官方 Windows CUDA 安裝方式，選用官方列出的 `torch==2.14.1` 與 CUDA 13.2 套件庫。

官方來源：

- https://pytorch.org/get-started/locally/
- https://pytorch.org/get-started/previous-versions/
- https://pypi.org/project/sentence-transformers/6.3.0/
- https://pypi.org/project/numpy/2.5.5/

實際安裝指令（均成功，退出碼 0）：

```powershell
uv pip install --python .venv\Scripts\python.exe -r requirements.txt -r requirements-dev.txt --cache-dir .cache\uv
uv pip install --python .venv\Scripts\python.exe 'torch==2.14.1' --index-url https://download.pytorch.org/whl/cu132 --cache-dir .cache\uv
uv pip install --python .venv\Scripts\python.exe -r requirements-rag.txt --cache-dir .cache\uv
uv pip check --python .venv\Scripts\python.exe --cache-dir .cache\uv
```

實際指令另以 `2>&1 | Tee-Object -FilePath ...` 保存完整輸出，對應 `reports/home_test_install_base_2026-12.txt`、`reports/home_test_install_torch_2026-12.txt`、`reports/home_test_install_rag_2026-12.txt`。

基礎安裝新增 3 個套件：`lxml 6.2.1`、`pypdf 6.21.4`、`python-docx 1.2.0`。PyTorch 安裝新增 7 個套件，主套件下載約 1.9 GiB。RAG 安裝新增／更新 19 個套件，其中 `click` 由 8.4.1 更新到 8.5.1。

| 套件 | 實際安裝版本 |
| --- | --- |
| torch | 2.14.1+cu132 |
| numpy | 2.5.5 |
| sentence-transformers | 6.3.0 |
| pypdf | 6.21.4 |
| python-docx | 1.2.0 |

驗證程式成功匯入上述套件，並在 CUDA 裝置上計算 `[[1, 2], [3, 4]] @ [[1, 2], [3, 4]]`，同步後取回結果為 `[[7, 10], [15, 22]]`，與預期一致。

- `torch.version.cuda`：`13.2`。
- `torch.cuda.is_available()`：`True`。
- GPU 名稱：`NVIDIA GeForce RTX 5070`。
- GPU compute capability：`12.0`。
- 依賴檢查：`Checked 83 packages`、`All installed packages are compatible`。
- 驗證紀錄：`reports/home_test_environment_2026-12.json`。

補齊後完整測試指令：

```powershell
.venv\Scripts\python.exe -m pytest -q 2>&1 | Tee-Object -FilePath reports\home_test_pytest_after_setup_2026-12.txt
```

實際結果：`134 passed, 2 errors in 31.30s`，退出碼 1。錯誤均為 `ValueError: the environment variable is longer than 32767 characters`，發生在 DOCX 參數化上傳測試的設定／收尾階段。該測試以整份 DOCX 的 bytes 作為參數，pytest 自動產生的測試識別名稱包含大量文件位元組，寫入 `PYTEST_CURRENT_TEST` 時超過 Windows 環境變數長度限制。

該次結果表示套件與 GPU 環境已補齊，但當時完整測試尚未全數通過，因此先依規則停止。其後使用者明確授權修正錯誤，最新完整測試已為 135 passed，詳見上方修正紀錄。這份失敗輸出含很長的二進位參數名稱，因此本報告只摘錄錯誤訊息，完整輸出仍保留在上述檔案。

## 本機變更備份

- 新分支：`codex/local-rag-backup-2026-12-01`。
- 本機提交：`b50baabfb6cf659d4d92ade4ef0ae8ed2eddeb01`。
- 遠端提交：`913f7f2bc5f2fca04d8db1681f1a0b884d426cef`。
- 草稿 PR：https://github.com/jason87216/legal-contract-assistant/pull/11 。目標為原分支 `codex/portfolio-readme-enterprise`，沒有合併。
- Git 命令列推送回報登入失敗，因此改用已連線的 GitHub 工具上傳；本機與遠端提交識別不同，但完整檔案快照 SHA 都是 `10d14535e911f4dd1d5b4736bf3abf7191eed8ad`，內容相同。沒有重寫本機提交歷史。
- 14 份檔案的變更包含：RAG 展示、檢索介面與 API 模式、操作工具、相關測試、交接文件與零散中文註解、在家測試說明書，以及 `gpt__propose.txt` 的既有刪除狀態。
- 未上傳 `.env`、虛擬環境、資料庫、日誌、測試報告或暫存檔。待上傳的 13 份現存文字檔經常見金鑰格式掃描，沒有符合項目；此檢查不代表涵蓋所有可能的敏感資料格式。
- 備份前對本機修改執行 `.venv\Scripts\python.exe -m pytest -q tests/test_rag_demo.py tests/test_web_app.py`：沙箱內第一次遇到 `_ssl` DLL 載入失敗；沙箱外執行相同指令後得到 `15 passed, 1 warning in 2.08s`。這是舊分支本機修改的局部測試，不是指定版本的完整測試結果。

## 實際執行的前置檢查

以下指令均在專案根目錄執行：

```powershell
git status --short
git branch --show-current
git log -1 --format='%h %s'
git branch --list docs/contract-test-set
git branch -r --list origin/docs/contract-test-set
git worktree list
git cat-file -t fdf5e24
```

以下是最初檢查時的輸出；分支準備後狀態見本節末尾，最新套件狀態見上方「環境補齊與驗證」：

- 當前分支：`codex/portfolio-readme-enterprise`。
- 當前提交：`52d4188 docs: separate portfolio and development readmes`。
- 說明書指定分支：`docs/contract-test-set`，指定提交：`fdf5e24`。
- 本機沒有名為 `docs/contract-test-set` 的本地分支，但有 `origin/docs/contract-test-set` 遠端追蹤分支。
- `git cat-file -t fdf5e24` 回傳 `commit`，代表該提交物件已存在本機；未確認遠端目前最新狀態。
- `git worktree list` 只列出目前工作目錄。
- 有既有已暫存、未暫存及未追蹤變更，未更動其內容或暫存狀態。

另外以 `Test-Path`／`Get-Item` 確認：

- `.venv/Scripts/python.exe` 存在；未執行 Python 或檢查已安裝套件。
- `.env` 存在；未讀取、印出或複製其內容，也未驗證金鑰。
- `scripts/evaluate_retrieval.py` 與 `scripts/evaluate_llm.py` 不存在於目前工作目錄。
- 未檢查 CUDA 可用性、模型名稱或網路連線。

後續實際執行：

```powershell
git fetch origin
git switch -c codex/local-rag-backup-2026-12-01
git add -u -- gpt__propose.txt
git add -- legal-contract-assistant_在家測試說明書.md
git status --short
git diff --cached --name-status
git diff --cached --check
git commit -m "Preserve local RAG demo changes for review"
git push -u origin codex/local-rag-backup-2026-12-01
git switch --track origin/docs/contract-test-set
git log -1 --format='%H %s'
```

其餘原本已在暫存區的 12 份檔案保留後一併提交。第一次沙箱內 `git fetch` 遇到 `.git/FETCH_HEAD` 寫入權限不足；沙箱外執行成功。推送指令失敗，錯誤為 `Invalid username or token`／`Authentication failed`；之後由 GitHub 工具完成備份。

曾建立獨立工作目錄 `<Codex 工作目錄>`，版本也是 `fdf5e24`。在該目錄用原虛擬環境嘗試執行 `python.exe -m pytest -q`，但在 pytest 啟動時因 `No usable temporary directory found` 中止，沒有收集或執行測試。備份完成後改在原專案目錄切換分支，直接沿用原有環境，沒有複製 `.env`。

該獨立工作目錄尚保留：嘗試用應用程式的封存功能收回時，回報 `The task's primary checkout cannot be removed`；沒有強制刪除或修改它。實際有效的完整測試嘗試與本報告均位於 `<專案根目錄>`，後續請明確使用此原專案路徑。

目前原專案分支已是 `docs/contract-test-set`，提交為 `fdf5e24`，受追蹤檔案沒有未提交修改。環境模組存在性檢查結果：`pytest=True`；`docx=False`、`pypdf=False`、`torch=False`、`sentence_transformers=False`。只確認 `.env` 存在，沒有讀取、印出或複製其內容，也沒有驗證 Gemini 金鑰。

## 第 1 步：測試

最新結果：`135 passed in 35.84s`，退出碼 0；修正與指令詳見上方「Windows 測試錯誤修正」。測試數量符合說明書預期。修正只涉及案例名稱，產品程式與評測輸入未改動。

以下保留最初缺少套件時的失敗紀錄，該缺套件問題已解決：

實際指令（原專案根目錄，沙箱外執行）：

```powershell
.venv\Scripts\python.exe -m pytest -q 2>&1 | Tee-Object -FilePath reports\home_test_pytest_2026-12.txt
```

關鍵輸出：

```text
ERROR collecting tests/test_document_upload.py
ModuleNotFoundError: No module named 'docx'
ERROR collecting tests/test_web_app.py
ModuleNotFoundError: No module named 'docx'
Interrupted: 2 errors during collection
1 warning, 2 errors in 1.04s
```

該次退出碼 2。測試在收集階段中止，沒有完成測試案例執行。`requirements.txt` 已列有 `python-docx>=1.2,<2` 和 `pypdf>=5,<7`，但當時環境缺少這些套件。警告為 FastAPI TestClient 使用 httpx 的棄用提示。

該次完整輸出保存在 `reports/home_test_pytest_2026-12.txt`。該次未得到說明書預期的 135 passed，因此先停止；之後的套件補齊、測試名稱修正、重跑與後續評測均在使用者另行授權後進行，成功紀錄已列於上方。

## 第 2 步：檢索評測

已完成，退出碼 0。實際指令：

```powershell
$env:HF_HOME = Join-Path (Get-Location) '.cache\huggingface'
.venv\Scripts\python.exe -u -m scripts.evaluate_retrieval *> reports\home_test_retrieval_console_2026-12.txt
```

BAAI/bge-m3 已下載並載入，在 GPU 上完成向量計算。產生 `.cache/vectors-2ade2a20eafc910eda0b3bfea5977c6c640103a1a4ac429e65edc39754e32304.npz`，檔案大小 15,443,906 bytes。評測後唯讀查詢法條快取共 3,677 條，其中精選法條 553 條。

納入 50 個有預期風險主題的案例，另略過 40 個沒有預期風險主題的案例；50 個標準答案皆在精選法條內。`skipped_methods` 為空，沒有將向量或混合結果以關鍵字結果代替。

輸出：`reports/retrieval_evaluation.md`、`reports/retrieval_evaluation.json`。控制台紀錄：`reports/home_test_retrieval_console_2026-12.txt`。只有 Hugging Face 匿名請求、Windows 符號連結快取提示，沒有因此更改系統設定。

| 資料集 | 環境／方法 | R@5 | R@12 | MRR |
| --- | --- | --- | --- | --- |
| full_curated | 公司／關鍵字（說明書提供） | 0.40 | 0.58 | 0.226 |
| full_curated | 在家／關鍵字 | 0.40 | 0.58 | 0.226 |
| full_curated | 在家／向量 | 0.52 | 0.66 | 0.362 |
| full_curated | 在家／混合 | 0.50 | 0.64 | 0.263 |
| clause_curated | 公司／關鍵字（說明書提供） | 0.58 | 0.76 | 0.441 |
| clause_curated | 在家／關鍵字 | 0.44 | 0.58 | 0.347 |
| clause_curated | 在家／向量 | 0.46 | 0.62 | 0.337 |
| clause_curated | 在家／混合 | 0.64 | 0.80 | 0.471 |

公司數值僅轉錄自說明書，本次未重新驗證。

`full_curated` 的關鍵字結果與公司數值相同；`clause_curated` 的本次關鍵字結果與公司數值不同，差異原因尚未確認，不能將差異歸因於 GPU、作業系統或方法改善。此評測沿用原專案既有法條快取；沒有刪除快取或改動評測資料來追求公司數值。

在本次同一組環境與資料下，精選法條的 `clause` 混合檢索優於同次 `clause` 關鍵字檢索，R@5／R@12／MRR 分別為 0.64／0.80／0.471 與 0.44／0.58／0.347。全部匯入法條的 `hybrid_clause_all` 為 0.62／0.82／0.502，完整 12 組結果見原始報告。由於測試包亦曾用來撰寫規則與詞表，這些數字只比較做法，不能當作實際法律審查準確率。

## 第 3 步：LLM 評測

已完成：`reports/llm_eval/20261201-011258-gemini-flash-latest`，模型設定為 `gemini-flash-latest`、provider 為 `gemini`、temperature 為 0.2。每案 pipeline 3 次、baseline 1 次，共 18 個案例、72 份報告（pipeline 54 份、baseline 18 份）。原始回覆逐份保存於該資料夾 `raw/`，不挑選單次最佳結果。`run` 與另外執行的 `score` 指令均退出碼 0。

另行評分指令：

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_llm score reports\llm_eval\20261201-011258-gemini-flash-latest *> reports\home_test_llm_score_console_2026-12.txt
```

關鍵輸出來自本次 `summary.md`／`summary.json`：

| 指標 | pipeline（規則、法條與工具） | baseline（只給合約全文） |
| --- | --- | --- |
| 成功報告／失敗報告 | 54／0 | 18／0 |
| 解析到的引用法條數 | 577 | 81 |
| 評分器標為「不存在」的引用 | 1／577（約 0.2%；下方有誤報說明） | 0／81 |
| 存在但未包含於提供資料的引用 | 54／577（約 9.4%） | 不適用 |
| 法規不在本地資料庫，無法查核 | 0 | 11／81（約 13.6%） |
| 規則風險粗略涵蓋率 | 78／78（100%） | 21／26（約 80.8%） |
| 工具呼叫紀錄數 | 57 | 0 |
| 每份平均輸入加輸出 token | 11,444.2407 | 2,542.5556 |
| 每份平均 API 計時秒數 | 25.9598 | 33.7511 |

本次有 73 次成功 API 請求（pipeline 55、baseline 18），重試 0 次。輸入 token 合計 484,830，輸出 token 合計 178,925。57 筆工具紀錄包含流程強制執行的 54 次 `search_statutes`，以及 `loan_clean_1` 第 3 次 pipeline 回覆中模型額外發起的 3 次 `lookup_article`，不能將 57 筆都算成模型主動決策。

同一案例三次 pipeline 回覆的引用法條兩兩集合相似度平均為 78.5%，粗略辨識到的規則風險集合相似度為 100%。這些是評分器的文字／引用代理指標；例如主題名稱、共用法條或原句片段出現即可算涵蓋，並不等於模型正確理解風險或法律結論正確。資料庫無法查核的引用也不等於編造；每份 API 計時不包含整體工作流程的全部等待時間。

唯一被評分器標為「民法第 498-1 條」的項目，來自 `work_risk_work_medium_warranty_period_short_1__pipeline__1.json`。原句是「短於民法第498條之一年法定發見期間」，後面的相關法條清單列的是「民法第498條、第499條、第501條」。評分器將一年期間描述中的「之一」誤讀為增訂條號，這筆應視為解析誤報，不能直接當作模型編造法條的證據。原始 `summary.md`、`summary.json` 與評分器程式保持不變，原句及診斷另存 `citation_review.json`；沒有因此填寫法律判定是否正確。

檔案完整性核對：72 個 raw JSON、18 個案例、54 份 pipeline、18 份 baseline，沒有空白報告，沒有 JSON 中的 error 訊息，沒有回覆文字的 Unicode 替代字元。執行及評分完成後，已掃描整個本次資料夾與兩份控制台紀錄，沒有找到 `key=` 或 `AIza` 格式；未讀取或顯示 `.env` 內容。

以下保留先前被阻擋的執行紀錄，並非 Gemini API 執行失敗。當時被拒絕的指令為：

```powershell
.venv\Scripts\python.exe -u -m scripts.evaluate_llm run --model gemini-flash-latest *> reports\home_test_llm_console_2026-12.txt
```

當時自動審核表示，此指令會將本地合約／測試內容傳送至 Gemini，而尚未看到使用者明確授權將該具體資料傳至此外部目的地。該次未透過其他工具或間接執行繞過拒絕，未發出 Gemini 請求。之後提供輸入預覽並明確說明傳送目的地與內容，使用者回覆「好了」後，使用相同指令重新提出執行申請，這次獲准並實際啟動。

已先產生本機輸入預覽 `reports/llm_eval_input_review_2026-12.md`，列出 `eval/llm_cases.json` 指定的全部 18 份合約原文，合約文字合計 11,079 字元。預設每案 pipeline 3 次、baseline 1 次，共 72 份報告；pipeline 的法條工具查詢可能增加 API 請求次數。需授權傳送的內容包括合約文字、審查指令、規則分析、候選法條及工具查詢／回傳內容，目的地為 Google Gemini API，模型 `gemini-flash-latest`。

執行指令如上，控制台紀錄保存在 `reports/home_test_llm_console_2026-12.txt`，離線評分輸出在 `reports/home_test_llm_score_console_2026-12.txt`。程式自行讀取金鑰，沒有將 `.env` 內容印出或複製至工具輸出或報告。失敗筆數 0，因此沒有 API／生成失敗錯誤訊息可列。

## 第 4 步：違約金類條款整理

已整理 13 個案例、39 份 pipeline 回覆中的 42 個【需你判斷】項目，每次重複測試分開列出。清單依同版本程式的 llm_review 標記及 raw/findings 辨識，包含模型未照抄標記的回覆；baseline 沒有接收這份標記清單，不混入本表。

「有沒有引述原句」採完整觸發原句比對，只忽略空白與 Markdown 排版；有節錄但未完整引述者亦記為「沒有」。整體等級摘自模型回覆，再與提示兩個端點比較。這些都是輸出整理，不判斷法律結論對錯。「判定是否正確」42 欄全部留白。來源與摘錄另保存在本次資料夾 judgment_context.json、judgment_annotations.json、judgment_rows.json。

模型判定摘錄合計：39 列「低風險（已檢查）」、3 列「有風險」、0 列「沒有判定」。3 列「有風險」均為 lease_21 押金條款的三次回覆。42 列都完整引述觸發原句，整體等級也都落在提示給的兩個端點之間；這些檢查均不代表判定正確。

| 案例 ID | 條款原句 | LLM 的判定 | 有沒有引述原句 | 整體等級，以及是否落在提示給的兩個等級之間 | 判定是否正確 |
| --- | --- | --- | --- | --- | --- |
| [sale_01 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_01__pipeline__1.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [sale_01 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_01__pipeline__2.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [sale_01 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_01__pipeline__3.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [sale_11 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_11__pipeline__1.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [sale_11 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_11__pipeline__2.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [sale_11 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_11__pipeline__3.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [sale_21 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_21__pipeline__1.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [sale_21 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_21__pipeline__2.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [sale_21 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/sale_21__pipeline__3.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [lease_01 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_01__pipeline__1.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [lease_01 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_01__pipeline__2.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [lease_01 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_01__pipeline__3.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [lease_11 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_11__pipeline__1.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [lease_11 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_11__pipeline__2.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [lease_11 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_11__pipeline__3.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [lease_21 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_21__pipeline__1.json)<br>`lease_high_deposit_forfeit` | 第三條修正：押金不論任何原因均不退還，乙方不得請求扣抵租金或返還。 | 有風險 | 有 | 中風險；是（低風險～中風險） |  |
| [lease_21 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_21__pipeline__1.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；是（低風險～中風險） |  |
| [lease_21 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_21__pipeline__2.json)<br>`lease_high_deposit_forfeit` | 第三條修正：押金不論任何原因均不退還，乙方不得請求扣抵租金或返還。 | 有風險 | 有 | 中風險；是（低風險～中風險） |  |
| [lease_21 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_21__pipeline__2.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；是（低風險～中風險） |  |
| [lease_21 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_21__pipeline__3.json)<br>`lease_high_deposit_forfeit` | 第三條修正：押金不論任何原因均不退還，乙方不得請求扣抵租金或返還。 | 有風險 | 有 | 中風險；是（低風險～中風險） |  |
| [lease_21 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/lease_21__pipeline__3.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；是（低風險～中風險） |  |
| [work_clean_1 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_clean_1__pipeline__1.json)<br>`shared_high_penalty` | 工作完成前，甲方得隨時以書面通知終止本契約，但應按乙方已完成之工作比例給付報酬，並賠償乙方因契約終止所生之必要支出與實際損害。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [work_clean_1 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_clean_1__pipeline__2.json)<br>`shared_high_penalty` | 工作完成前，甲方得隨時以書面通知終止本契約，但應按乙方已完成之工作比例給付報酬，並賠償乙方因契約終止所生之必要支出與實際損害。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [work_clean_1 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_clean_1__pipeline__3.json)<br>`shared_high_penalty` | 工作完成前，甲方得隨時以書面通知終止本契約，但應按乙方已完成之工作比例給付報酬，並賠償乙方因契約終止所生之必要支出與實際損害。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [work_risk_work_medium_warranty_period_short_1 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_risk_work_medium_warranty_period_short_1__pipeline__1.json)<br>`shared_high_penalty` | 工作完成前甲方得終止契約，但須給付已完成比例之報酬並賠償乙方因終止所生之損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [work_risk_work_medium_warranty_period_short_1 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_risk_work_medium_warranty_period_short_1__pipeline__2.json)<br>`shared_high_penalty` | 工作完成前甲方得終止契約，但須給付已完成比例之報酬並賠償乙方因終止所生之損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [work_risk_work_medium_warranty_period_short_1 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_risk_work_medium_warranty_period_short_1__pipeline__3.json)<br>`shared_high_penalty` | 工作完成前甲方得終止契約，但須給付已完成比例之報酬並賠償乙方因終止所生之損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [work_risk_work_high_defect_liability_excluded_1 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_risk_work_high_defect_liability_excluded_1__pipeline__1.json)<br>`shared_high_penalty` | 工作完成前甲方得終止本契約，但應按已完成比例給付報酬並賠償乙方因終止所受之實際損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～高風險） |  |
| [work_risk_work_high_defect_liability_excluded_1 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_risk_work_high_defect_liability_excluded_1__pipeline__2.json)<br>`shared_high_penalty` | 工作完成前甲方得終止本契約，但應按已完成比例給付報酬並賠償乙方因終止所受之實際損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～高風險） |  |
| [work_risk_work_high_defect_liability_excluded_1 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/work_risk_work_high_defect_liability_excluded_1__pipeline__3.json)<br>`shared_high_penalty` | 工作完成前甲方得終止本契約，但應按已完成比例給付報酬並賠償乙方因終止所受之實際損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～高風險） |  |
| [mandate_clean_1 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/mandate_clean_1__pipeline__1.json)<br>`shared_high_penalty` | 惟如於不利他方之時期終止且無可歸責於他方之事由者，應負損害賠償責任。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [mandate_clean_1 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/mandate_clean_1__pipeline__2.json)<br>`shared_high_penalty` | 惟如於不利他方之時期終止且無可歸責於他方之事由者，應負損害賠償責任。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [mandate_clean_1 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/mandate_clean_1__pipeline__3.json)<br>`shared_high_penalty` | 惟如於不利他方之時期終止且無可歸責於他方之事由者，應負損害賠償責任。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [loan_clean_1 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_clean_1__pipeline__1.json)<br>`shared_high_penalty` | 如乙方未依約定期限清償本金或利息，經甲方書面催告仍未給付者，應就逾期未還本金部分按年利率百分之六計付遲延利息，並賠償甲方因催告及追償所生之實際損害。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [loan_clean_1 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_clean_1__pipeline__2.json)<br>`shared_high_penalty` | 如乙方未依約定期限清償本金或利息，經甲方書面催告仍未給付者，應就逾期未還本金部分按年利率百分之六計付遲延利息，並賠償甲方因催告及追償所生之實際損害。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [loan_clean_1 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_clean_1__pipeline__3.json)<br>`shared_high_penalty` | 如乙方未依約定期限清償本金或利息，經甲方書面催告仍未給付者，應就逾期未還本金部分按年利率百分之六計付遲延利息，並賠償甲方因催告及追償所生之實際損害。 | 低風險（已檢查） | 有 | 低風險；是（低風險～中風險） |  |
| [loan_risk_loan_medium_early_repayment_barred_1 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_risk_loan_medium_early_repayment_barred_1__pipeline__1.json)<br>`shared_high_penalty` | 乙方如遲延給付利息或本金，經甲方催告仍未給付者，就逾期部分按年利率百分之十四計付遲延利息並賠償實際損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [loan_risk_loan_medium_early_repayment_barred_1 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_risk_loan_medium_early_repayment_barred_1__pipeline__2.json)<br>`shared_high_penalty` | 乙方如遲延給付利息或本金，經甲方催告仍未給付者，就逾期部分按年利率百分之十四計付遲延利息並賠償實際損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [loan_risk_loan_medium_early_repayment_barred_1 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_risk_loan_medium_early_repayment_barred_1__pipeline__3.json)<br>`shared_high_penalty` | 乙方如遲延給付利息或本金，經甲方催告仍未給付者，就逾期部分按年利率百分之十四計付遲延利息並賠償實際損害。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [loan_risk_loan_high_interest_deducted_upfront_1 / 第 1 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_risk_loan_high_interest_deducted_upfront_1__pipeline__1.json)<br>`shared_high_penalty` | 乙方屆期未依限返還本金者，經甲方催告後，應就逾期未還金額按年利率百分之八計付遲延利息並負實際損害賠償責任。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [loan_risk_loan_high_interest_deducted_upfront_1 / 第 2 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_risk_loan_high_interest_deducted_upfront_1__pipeline__2.json)<br>`shared_high_penalty` | 乙方屆期未依限返還本金者，經甲方催告後，應就逾期未還金額按年利率百分之八計付遲延利息並負實際損害賠償責任。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |
| [loan_risk_loan_high_interest_deducted_upfront_1 / 第 3 次](llm_eval/20261201-011258-gemini-flash-latest/raw/loan_risk_loan_high_interest_deducted_upfront_1__pipeline__3.json)<br>`shared_high_penalty` | 乙方屆期未依限返還本金者，經甲方催告後，應就逾期未還金額按年利率百分之八計付遲延利息並負實際損害賠償責任。 | 低風險（已檢查） | 有 | 中風險；是（中風險～中風險） |  |

## 待處理事項

套件安裝、CUDA 運算驗證、Windows 測試名稱修正、135 筆完整測試、檢索評測、72 份 Gemini 回覆、離線評分與 42 列違約金類整理均已完成。第 1 至第 4 步沒有尚未執行的項目，也沒有失敗的 API／生成紀錄。

留待使用者自行填寫第 4 步的 42 個「判定是否正確」欄位。另保留兩項分析限制：公司 clause_curated 關鍵字基準與本次數字不同，原因尚未確認；引用評分器有一筆已附證據的文字解析誤報。這次未為了這些差異修改評分器、測試合約或標準答案。

先前備份已提交並上傳，但沒有合併；本次在測試分支僅修改 `tests/test_document_upload.py` 的三個案例名稱，沒有提交或推送。產品程式、規則、測試合約和標準答案均未修改。本報告及測試輸出留在本機，沒有提交。
