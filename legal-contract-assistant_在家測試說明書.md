# legal-contract-assistant 在家測試說明書

2026-11-30 在公司電腦寫成。取代 `legal-contract-assistant_回家測試清單.md`。

分成兩部分：第一部分你自己做，第二部分整段複製給 Codex。

---

## 第一部分：你自己做（Codex 開始前）

### 1. 取得最新分支

在專案根目錄（PowerShell）：

```powershell
git fetch origin
git switch docs/contract-test-set
git pull
git log --oneline -1   # 應該是 fdf5e24 Send the Gemini key in a header instead of the URL
```

### 2. 虛擬環境

已經有 `.venv` 就跳過。沒有的話：

```powershell
uv venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt -r requirements-dev.txt
```

### 3. 安裝支援 NVIDIA 顯示卡的 PyTorch

直接安裝 `requirements-rag.txt` 時，連帶安裝的 PyTorch 在 Windows 上很可能是只用 CPU 的版本。這是第三方資料的說法，官方頁面沒有明講，裝完用最後一行指令確認。所以要先從 PyTorch 官方套件庫裝支援 CUDA 的版本：

1. 執行 `nvidia-smi`，看右上角的 `CUDA Version`（驅動程式支援的最高 CUDA 版本）。
2. 打開 https://pytorch.org/get-started/locally/ ，選 Windows、Pip、Python，以及不高於上一步數字的 CUDA 版本，抄下它給的 `--index-url`（例如 `https://download.pytorch.org/whl/cu128`；這裡的版本號只是例子）。
3. 安裝：

```powershell
uv pip install --python .venv\Scripts\python.exe torch --index-url <上一步的網址>
uv pip install --python .venv\Scripts\python.exe -r requirements-rag.txt
.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"
```

最後一行要印出 `True`。如果是 `False`，代表第二行把 PyTorch 換成了 CPU 版，或者驅動程式版本太舊，先處理好再繼續。

### 4. 金鑰

在專案根目錄新增 `.env`，內容只有一行：

```
LCA_GEMINI_API_KEY=你的金鑰
```

`.env` 已經寫在 `.gitignore` 裡，不會被提交。fdf5e24 之後，金鑰改放在請求標頭送出，不會出現在網址、錯誤訊息或 `raw\` 的紀錄裡。

### 5. 確認模型名稱還能用

```powershell
$key = (Get-Content .env | Where-Object { $_ -like "LCA_GEMINI_API_KEY=*" }) -replace '^LCA_GEMINI_API_KEY=', ''
(Invoke-RestMethod "https://generativelanguage.googleapis.com/v1beta/models" -Headers @{ "x-goog-api-key" = $key }).models.name | Select-String flash
```

清單裡有 `models/gemini-flash-latest` 就照預設跑。沒有的話，挑一個 flash 模型，告訴 Codex 用 `--model <名稱>`。

---

## 第二部分：給 Codex 的任務說明（整段複製）

```text
這是分派進來的任務，請自行完成，不要再分派給其他代理。

## 背景
專案：legal-contract-assistant（台灣合約審查助手，規則 + 法條檢索 + LLM）。
分支：docs/contract-test-set，最新提交 fdf5e24（PR #10）。
環境已經準備好：.venv、支援 CUDA 的 PyTorch、RAG 套件、.env 裡的 Gemini 金鑰。
所有指令都在專案根目錄用 PowerShell 執行。

## 規則
- 不要讀取、印出或複製 .env 的內容。需要金鑰的程式會自己讀。
- 不要修改任何程式碼、規則或測試資料。這次只跑測試，然後整理結果。
- 不要 git commit 或 git push。
- 遇到下列情況就停下來回報，不要自己繞過：
  - 安裝或下載失敗
  - 網路被擋
  - 指令跑超過 30 分鐘沒有進度
  - 測試數量與預期不符
- 只寫實際的輸出。沒跑到的步驟寫「未執行」並說明原因。

## 步驟
1. 跑測試，預期 135 passed：
   .venv\Scripts\python.exe -m pytest -q

2. 檢索評測。第一次會下載 BAAI/bge-m3（約 2.3 GB），並替約 3,700 條法條建索引：
   .venv\Scripts\python.exe -m scripts.evaluate_retrieval
   輸出 reports\retrieval_evaluation.md。把關鍵字、向量、混合三種檢索的 R@5、R@12、MRR 列成表。
   公司電腦上的關鍵字數字（沒有向量）如下，要放在一起比較：
   - full_curated：R@5 0.40、R@12 0.58、MRR 0.226
   - clause_curated：R@5 0.58、R@12 0.76、MRR 0.441

3. LLM 評測（真的呼叫 Gemini；模型名稱如果使用者另外指定，就換掉 --model）：
   .venv\Scripts\python.exe -m scripts.evaluate_llm run --model gemini-flash-latest
   .venv\Scripts\python.exe -m scripts.evaluate_llm score reports\llm_eval\<剛產生的資料夾>
   回報 summary.md 的重點，以及失敗筆數和錯誤訊息。
   錯誤訊息如果出現 key= 或像金鑰的字串，立刻停下並告訴使用者，不要把那段內容貼出來。

4. 整理違約金類條款（只整理，不判斷對錯）：
   在第 3 步的 raw\ 回覆裡，找出所有標了【需你判斷】的風險項目，做成一張表，欄位是：
   - 案例 ID
   - 條款原句
   - LLM 的判定（有風險／低風險（已檢查）／沒有判定）
   - 有沒有引述原句（有／沒有）
   - 整體等級，以及是否落在提示給的兩個等級之間
   最後一欄「判定是否正確」留空，給使用者自己填。

## 產出
寫一份 reports\home_test_2026-12.md，包含：
- 每一步實際執行的指令與關鍵輸出
- 檢索三種方法的比較表
- LLM 評測摘要
- 第 4 步的表格
- 未執行或失敗的項目
不要提交這份檔案。
```

---

## 第三部分：Codex 跑完之後（你自己做）

1. 填 `reports\home_test_2026-12.md` 第 4 步表格的「判定是否正確」那一欄。保留測試集的標準答案是你標的，這一欄不要交給模型填。
2. 確認 `reports\llm_eval\` 底下沒有金鑰：
   `Get-ChildItem reports\llm_eval -Recurse -File | Select-String -Pattern 'key=|AIza' -List`（沒有輸出就是沒找到）
   （`AIza` 是 Google API 金鑰常見的開頭。）
3. 要不要提交結果，以及提交哪些檔案，由你決定。要帶回公司分析的有：
   - `reports\retrieval_evaluation.md`
   - `reports\llm_eval\<資料夾>\`（含 `raw\`）
   - `reports\home_test_2026-12.md`
