# 評測計畫與執行說明

本文件列出專案所有評測：每一項量什麼、用哪些資料、怎麼執行、結果放哪裡，以及能與不能據此宣稱什麼。定位是作品等級：方法與取捨要說清楚，樣本小但誠實標示。

## 資料分兩組

| 資料 | 位置 | 用途 | 能否用來調整規則 |
| --- | --- | --- | --- |
| 調整集 | `tw_contract_review_testpack_v1.zip`（90 筆）、`eval/generated_cases/`（Antigravity 產生 110 筆）、`eval/judgment_clauses.jsonl`（判決書引述的條款 30 條，2026-11-26 起）、`eval/contract_testset/`（題庫案例寫成的整份合約 31 份，2026-11-27 起）、`eval/judgment_heldout.jsonl`（判決條款 32 條，2026-11-30 起，見第 5b 步） | 回歸測試：改規則後不能變差 | 可以；分數不代表準確率 |
| 範本集（違約金類 13 條） | 官方定型化契約範本 | 誤報：合法條款不應被判成風險 | 只能謹慎修誤報 |

判決集、題庫合約集、第二批判決條款第一次評分時，規則都沒有依它們調整過，那次的分數記在第 5、5b、6 步；之後依結果改了規則或分工，所以都改列調整集。規則在沒看過的資料上的表現，只有這三次第一次評分。

## 規則與 LLM 的分工（使用者決定，2026-11-30）

- 違約金、賠償、罰款、計罰、沒收、遲延利息：規則只負責標出，不看有沒有上限、酌減等字眼；有沒有風險由 LLM 依上下文判斷，判定沒有風險時報告標「低風險（已檢查）」。這類規則在種子檔標 `"llm_review": true`（`shared_high_penalty`、`labor_high_resignation_penalty`、`sale_high_deposit_forfeited`、`lease_high_deposit_forfeit`）。
- 2026-12-01 擴大（使用者認為一般規則比例太高）：Antigravity（Gemini 4 Neon High）逐條分類 87 條比對規則，提出 48 條該交 LLM、9 條該加門檻（全為推論，未實跑）；Claude Code 以自擬的合法寫法實跑規則查證。只改兩邊都確認的部分：
  - 再交 LLM 9 條：`labor_medium_minimum_service`、`labor_high_exempt_hours_claim`、`labor_medium_confidentiality_overbroad`、`labor_medium_rules_by_later_notice`、`shared_high_terms_by_later_notice`、`sale_medium_full_payment_before_delivery`、`work_medium_price_adjustment_barred`、`work_medium_unilateral_change_no_price`、`mandate_medium_free_subdelegation`（共 13 條 `llm_review`）。
  - 加門檻 2 條：限制提前清償同句寫明三年以內不觸發（金管會購屋貸款範本）；只拋棄先訴抗辯權不觸發（民法 §746①）。
  - 修否定句：「不得」裡的「得」曾被當成「得（可以）」，6 條規則的許可用語前加排除；保證金規則排除「不得收取保證金」這類禁止句。
  - 提示詞的【需你判斷】改為通用寫法，要 LLM 先看各項「適用說明」列的合法條件。
  - 驗證：`eval/lawful_probes.jsonl` 11 條自擬合法寫法（標註經使用者確認），修改前全部命中一般規則，修改後 0 條；`tests/test_rule_split.py` 另確認典型違規寫法仍會觸發。
  - 其餘建議（agy 的 P0 尚有 5 條、P1 約 16 條、P2 約 12 條，以及 7 條缺漏規則不該一律拉高等級）未做，列入尚未完成。agy 的逐條分析全文：`docs/RULE_SPLIT_REVIEW_2026-12-01.md`。
- 沒有 LLM 時（noop），這些命中仍計入風險等級，但逐項建議標「需人工確認」，整體等級附上「若確認都合理則為某等級」（2026-12-01 起）。
- 其他規則照舊由規則判斷，包括利率、押金上限等有明確界線的規則（Codex 與 Antigravity 都指出這類規則仍有適用範圍與數值讀取的問題，見已知限制）。
- 字面上看不出的風險（雙方代理、加班起算時點）加進 `llm_checklist_seed.json`。
- 評測裡，`llm_review` 規則在正常條款或低風險案例上的命中不算誤報，另外列出數量（報告寫「標出交 LLM」）；測試包的風險等級落在「全部判低風險」與「全部算風險」之間就算對。沒有 LLM 時這些命中在產品上會顯示為風險，數量就是報告裡列的那個。

## 整份合約的風險等級

- 觸發 3 條以上不同的高風險規則，整份合約是高風險。
- 觸發 1～2 條高風險規則，或任何中風險規則，整份合約是中風險。
- 沒有觸發規則時是低風險，但 3 項以上必要條款沒有寫到時改判中風險。

同一條規則在合約中出現多次只算一條。每條觸發的規則仍逐項列在報告裡，門檻只影響整份合約的等級標籤（使用者決定，2026-11-26）。

所有分數都要連同規則版本（commit 編號）一起記錄。

## 環境準備

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
# 只有要測 RAG 時才需要（約 2 GB，含 PyTorch 與模型下載）
.venv\Scripts\python.exe -m pip install -r requirements-rag.txt
```

LLM 評測需要 Gemini API key，放在環境變數或專案根目錄的 `.env`（不要提交）：

```
LCA_GEMINI_API_KEY=你的key
```

確認可用的免費模型名稱（模型名稱會變動，執行前先查）：

```powershell
$key = $env:LCA_GEMINI_API_KEY
(Invoke-RestMethod "https://generativelanguage.googleapis.com/v1beta/models" -Headers @{ "x-goog-api-key" = $key }).models.name
```

## 要執行的測試（依序）

### 1. 單元測試（不呼叫模型）

```powershell
.venv\Scripts\python.exe -m pytest -q
```

預期全部通過。包含調整集的回歸測試（測試包 90 筆、產生案例 110 筆），以及 LLM 評測流程用假回應的端到端測試。

### 2. 規則：測試包 90 筆

```powershell
.venv\Scripts\python.exe -m scripts.evaluate --out-dir reports
```

輸出 `reports/evaluation.md`。測試包標籤沿用舊規則主題，`scripts/testpack_theme_map.json` 對應到新規則；改交 LLM 的主題不計分。測試包每筆只標一個風險主題，且沿用「一條高風險就是高風險」的舊定義，所以計算風險等級正確率時，標為高風險的案例改以中風險比對（`expected_level()`）。

### 3. 規則：產生案例 110 筆

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_generated
```

輸出 `reports/generated_cases.md`：正常合約誤報、各規則不同寫法的命中、相近合法寫法的誤報、類型混淆案例的分類。混淆案例分類錯誤是已知限制（使用者自選類型，分類器只需夠用）。

### 4. 檢索：關鍵字、向量、混合（需要 RAG 選裝套件）

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_retrieval --out-dir reports
```

輸出 `reports/retrieval_evaluation.md`。沒裝選裝套件時，向量與混合會標示略過。第一次執行會下載向量模型並建立索引（約 3,700 條法條），之後讀快取。詳見 [RAG 說明](RAG.md)。

標準答案是規則引用的法條，有資料洩漏，只能比較做法，不代表檢索準確率。原本計畫在判決集完成後改用法院實際適用的條文，2026-12-02 決定收尾，不做。

### 5. 規則：判決條款 30 條

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_judgments
```

輸出 `reports/judgment_clauses.md`。資料在 `eval/judgment_clauses.jsonl`：6 類合約各 5 條，取自地方法院判決書引述的條款，只保留條款、案號、法院適用的條文與標註，不含當事人姓名。每條逐一跑該類型的規則；「缺少某約定」類的規則因為單一條款看不到整份合約而不計，除非標註本來就預期它。

| 指標 | 定義 |
| --- | --- |
| 風險條款被抓到 | 標為風險的條款，預期規則至少一條觸發 |
| 正常條款誤報 | 標為正常的條款，有任何規則觸發 |
| 觸發的規則中屬於預期規則 | 觸發次數中，有幾次是標註預期的 |
| 法院適用條文被規則法條涵蓋 | 抓到的風險條款，法院適用的條文有幾條出現在觸發規則的法律依據 |

結果：

| 指標 | 第一次評分（規則未調整） | 審核並調整規則後 |
| --- | --- | --- |
| 風險條款被抓到 | 8/13 | 13/13 |
| 正常條款誤報 | 1/16 | 0/15 |
| 觸發的規則中屬於預期規則 | 9/10 | 14/14 |
| 法院適用條文被規則法條涵蓋 | 6/9 | 7/15 |
| 不計分 | 1 條 | 2 條 |

只有第一次評分可以當作規則在沒看過的條款上的表現。調整後的分數依這批條款改過規則，只能當回歸檢查。法院條文涵蓋率下降，是因為新抓到的條款（例如 lease_04 的民法 §432、§438，labor_04 的勞基法 §9-1）不在觸發規則的法律依據裡。

使用者審核（2026-11-26）後的修改：
- 標註：work_05 改為風險（預期 `shared_high_liability_fully_excluded`）。work_02 不計分（`rule_scope: "skip"`）。labor_04 的預期規則改為 `labor_medium_confidentiality_overbroad`。sale_01、loan_05 的違約金維持風險，因為風險提醒不等於法院會判無效。
- 規則：
  - `shared_high_penalty`：加入「違約賠償金」（labor_01）。
  - `shared_high_liability_fully_excluded`：加入「無須…負擔任何…責任」（work_05）。
  - `lease_medium_deposit_landlord_discretion`：加入「出租人得逕自押金內扣除」（lease_04）。
  - `labor_medium_confidentiality_overbroad`：加入離職後保密、營業秘密義務，requires 補上「受雇」寫法（labor_04）。
  - `shared_high_interest_over_cap`：加入「月息 N 分」的口語寫法（loan_04）。
  - `lease_high_deposit_over_cap`：月數改成完整讀取小數，「1.8個月」不再被讀成「8個月」，「3.5個月」照樣觸發（lease_01 誤報）。
- 調整前後，產生案例 110 筆的報告內容相同，新寫法沒有造成新的誤報。

限制：
- 標註由 Claude Code 完成，使用者已審核。第一次評分後補標過兩處（labor_01、labor_03 漏標「有寫就是高風險」的違約金規則），已寫在該條的 note。
- 委任 5 條都是正常條款，找不到判決引述的委任風險條款，所以委任只量誤報。
- 部分條款是判決轉述的約定內容而非契約原文（`source_kind`），口語寫法較多。
- 法院條文只列判決書明文引用的實體法條；判決沒引用時留空，不算進涵蓋率。

### 5b. 規則：第二批判決條款 32 條

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_judgments --heldout --clauses eval/judgment_heldout.jsonl --out reports/judgment_heldout.md
```

資料在 `eval/judgment_heldout.jsonl`：20 份 114 年度判決摘出的 32 條（租賃 7、勞動 3、承攬 9、買賣 7、借貸 2、委任 4），不與第 5 步重複，不含當事人姓名。原本要當未見過的測試集：標註由 Claude Code 擬、使用者審核確認後才第一次跑規則；預期規則也在跑規則前，由 Claude Code 依規則主題指定（使用者沒有逐條審）。

| 指標 | 第一次評分（2026-11-30） | 改標註與分工後 |
| --- | --- | --- |
| 風險條款被抓到 | 10/19 | 10/16 |
| 正常條款誤報 | 1/12 | 0/12（另 3 條標出交 LLM） |
| 不計分 | 1 條 | 4 條 |

第一次評分後的修改：
- 標註：H-work-7 改為正常（違約金設有上限，原擬標錯）；H-sale-2、H-work-8、H-lease-4 改為交 LLM、不計入規則分數。只回頭檢查了漏抓與誤報的條款，所以改標只會讓分數變好。
- 分工：違約金類改由 LLM 判斷（見「規則與 LLM 的分工」）。
- 因此只有第一次評分算規則在沒看過的資料上的表現。

剩下的漏抓：H-lease-7、H-labor-2、H-labor-3、H-mandate-1 有對應規則但沒觸發；H-work-6（承攬契約的競業限制）、H-mandate-2（雙方代理）沒有對應規則。沒有依這些漏抓改規則。

### 6. 規則：題庫合約 31 份

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_contracts
```

輸出 `reports/contract_testset.md`。資料在 `eval/contract_testset/`，做法與種子出處見該資料夾的 README：

1. 從國家考試民法選擇題（不動產經紀人、司法特考、律師與司法官第一試）挑出直接考約定效力的題目，寫成 13 條種子。
2. 使用者審核種子標註。
3. Antigravity 把種子寫進整份合約，勞動、承攬、委任另外自寫條款。
4. 使用者審核自寫條款，以及合約中多出來的句子。

整份合約照 app 的方式跑該類型的規則，逐條計分已標註的 70 條條款：

| 指標 | 定義 |
| --- | --- |
| 風險條款被抓到 | 標為風險的條款，有任一規則的觸發位置與它重疊 |
| 正常條款誤報 | 標為正常的條款，有任一規則的觸發位置與它重疊 |
| 未標註文字的觸發 | 觸發位置不在任何已標註條款上，也算誤報 |

只出現在條次標題的字眼不計。「缺少某約定」類規則、整份合約的風險等級只列出，不計分（沒有標註預期等級）。

結果：

| 指標 | 第一次評分（規則未調整） | 依結果調整規則後 |
| --- | --- | --- |
| 風險條款被抓到 | 25/39 | 39/39 |
| 正常條款誤報 | 10/31 | 0/31 |
| 未標註文字的觸發 | 0 | 0 |

第一次評分的細項：種子條款抓到 15/19、誤報 0/15；Antigravity 自寫的條款抓到 8/18（承攬 2/7）、誤報 0/6；多出來的句子誤報 10/10，多是否定句（「不收取違約金」）、對等約定（「雙方互不負」）與照抄法條（勞基法 §12、§14）。

依結果修改的規則（2026-11-27）：
- 新增 6 條：
  - `loan_medium_collateral_forfeiture`：流押約定，民法 §873-1。
  - `sale_high_deposit_forfeited`：定金不予返還，民法 §249。
  - `labor_high_occupational_injury_waived`：免除職災補償，勞基法 §59。
  - `work_medium_price_adjustment_barred`：物價變動不得調整價款，民法 §227-2。
  - `work_medium_warranty_period_overlong`：保固 6 年以上，民法 §498、§499、§501。§501 允許契約加長保固期間，這條只是風險提醒。
  - `work_high_owner_fault_shifted`：不論定作人有無過失全由承攬人負責，民法 §189、§222。
- 補寫法：全額「約定」報酬、「不補償」、「主觀認定」「不可爭議」、「離職後競業禁止補償金」、出租人的「所得稅」、「遺留於房屋內之任何物品」。
- 排除合法寫法：
  - 「不收取／不得加收違約金」
  - 「雙方互不負」
  - 「預扣之利息不予退還」
  - 水電瓦斯費後面的「稅捐」
  - 協商修繕「項目、預算」
  - 交回「公司財物」
  - 「改善無效、不依勞動契約」
  - 引用勞基法 §12 的懲戒解僱
  - 承租人破產、拒絕往來時終止
- 調整前後，測試包 90 筆、產生案例 110 筆、判決集 30 條的報告內容相同。

限制：
- 合約由模型產生，條款寫法比真實合約整齊。種子只有 13 條，部分排除條件寫得很窄（例如破產、拒絕往來）。
- 生成時有 17 個條次標題直接寫出風險，已改成中性標題。改之前有 3 條條款是靠標題字眼觸發的，所以標題字眼不計分。
- 只有第一次評分可以當作規則在沒看過的合約上的表現。

### 7. LLM 第一階段（需要 Gemini key）

先用 1 份合約試跑，確認 key、模型名稱與網路都正常：

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_llm run --model <模型名稱> --limit 1 --runs 1
```

再跑完整一輪：

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_llm run --model <模型名稱>
```

- 合約：`eval/llm_cases.json` 固定 18 份，6 類合約各一份正常、中風險、高風險。
- 兩種做法：
  - **pipeline**：規則、法條、候選法條與法條查詢工具，同一份合約跑 3 次（穩定性）；
  - **baseline**：只給合約全文和同樣的報告要求，不給法條也不給工具，跑 1 次。
- 呼叫次數：pipeline 每份 1～2 次（有工具呼叫時 2 次），54 份；baseline 18 份；合計約 72～126 次。預設每分鐘 8 次（`--rpm`），約 10～16 分鐘。遇到 429 或 5xx 會自動等待重試。
- 免費額度有每日上限，執行前到 Google AI Studio 確認。額度用完中斷時，用 `--resume <結果資料夾>` 接續，已存的回覆不會重跑。
- 每次回覆存在 `reports/llm_eval/<時間>-<模型>/raw/`，`summary.md` 是結果。要改計分方式時，不必重新呼叫模型：

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_llm score reports/llm_eval/<結果資料夾>
```

指標（都不需要標準答案）：

| 指標 | 定義 | 解讀 |
| --- | --- | --- |
| 不存在的法條 | 報告引用的法條在匯入法規中不存在（例如 民法 第 9999 條） | 編造法條，越低越好 |
| 存在但未提供 | 法條存在，但不在提供給模型的法條或工具結果中 | pipeline 違反「只能引用提供的法條」 |
| 法規不在資料庫 | 引用了未匯入的法規（例如 票據法） | 無法自動查核，需人工看 |
| 規則風險有寫進報告 | 規則找到的風險，報告有提到主題、引用其法條或引述觸發條款 | 近似判斷；baseline 看模型自己能否找到同樣的風險 |
| 穩定性 | pipeline 同一合約 3 次的引用法條、寫進報告的風險，兩兩相似度（Jaccard） | 越高越穩定 |
| 工具呼叫、token、秒數 | 每份報告的成本 | 比較成本 |

最值得看的是 pipeline 與 baseline 兩欄的差距：規則與法條提供給模型後，編造法條與遺漏風險是否明顯下降。

變化做法（選做）：`--no-tools` 跑沒有工具的 pipeline，比較工具的貢獻；`LCA_RETRIEVAL_METHOD=hybrid` 環境變數讓候選法條與工具改用混合檢索，比較 RAG 開關。

### 7b. 系統層：判決條款經規則加 LLM（需要 Gemini key）

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_system run
```

- 每條判決條款最後呈現的判斷：一般規則觸發為風險；只有需上下文判斷的 `llm_review` 規則觸發時採用 LLM 的判定；沒有規則觸發為正常。只把交給 LLM 的條款送進產品流程。
- 預設只跑與使用者議定的 10 條（`SAMPLE_IDS`：交給 LLM 的 4 條正常條款，加上 6 類合約各 1 條風險條款），每條 2 次，共 20 份報告（2026-12-01 決定）。有不穩定跡象時，由使用者決定是否擴大。依 2026-12-02 現有資料，`--all --runs 3` 會含調整集 8、保留集 16、範本集 13、合法寫法集 9，共 46 條、每模型 138 份報告；工具互動可能讓 API 請求多於報告數。
- 調整集與保留測試集分開計分。輸出 `reports/system_eval/<時間>-<模型>/summary.md`：只有規則／規則加 LLM 的風險判對與誤報，以及 LLM 漏判、正確排除、不一致、無法解析的條款。
- 判定從匹配完整引述或主題的項目區塊／表格列讀出，支援引述前後的明確判定欄位；不把相鄰條款、引述字詞或整體等級當作該項判定。讀不到或判定矛盾時仍列為無法解析，不代為推測。改計分時不必重新呼叫模型：`python -m scripts.evaluate_system score <結果資料夾>`。若要保留歷史分數，先將原始 `raw/` 複製到新結果資料夾再離線計分。
- 第二個模型（2026-12-01 決定，同樣 10 條比較）：OpenAI 相容的端點都能跑，設定沿用 `LCA_OPENAI_BASE_URL`、`LCA_OPENAI_MODEL`、`LCA_OPENAI_API_KEY`。NVIDIA GLM 預設思考量曾逾時，所以加 low 與 240 秒：
  `.venv\Scripts\python.exe -m scripts.evaluate_system run --provider openai --reasoning-effort low --timeout 240`
  本機模型（Ollama、LM Studio）把 `LCA_OPENAI_BASE_URL` 指到 localhost 即可，不需要金鑰。只有 10 條，模型間的差距只當參考。
- 範本集（`eval/template_clauses.jsonl`，2026-12-01 加入）：判決條款裡交給 LLM 的正常條款只有 4 條，量不出 LLM 會不會誤報，所以從官方定型化契約範本摘 13 條違約金類條款，全部標為正常：住宅租賃 3、預售屋買賣 5、個人購屋貸款 3、不動產委託銷售 2。13 條都只命中違約金類規則，所以只有規則時全部是誤報（13/13）。範本只是主管機關的參考範本，不是法定強制規定；標正常的依據是「主管機關擬訂、供消費者參考」。範本留白處填入範本允許的上限或下限，寫在每條的 `note`。措辭比真實合約規矩，這批只證明標準寫法不會誤報。室內裝修範本的網站擋下自動下載，沒有收。另外計分：
  `.venv\Scripts\python.exe -m scripts.evaluate_system run --set templates`（13 條 x 2 次 = 26 次呼叫）
- 合法寫法集（`eval/lawful_probes.jsonl`，2026-12-01 加入）：測新交給 LLM 的非違約金規則，11 條中 9 條交 LLM。自擬、依法條撰寫，標註經使用者確認，但未經法院或主管機關確認，只當壓力測試：
  `.venv\Scripts\python.exe -m scripts.evaluate_system run --set probes`（9 條 x 2 次 = 18 次呼叫）
- 解析器另以 2026-12-01 NVIDIA GLM 回覆的 5 項核對（4 項判定一致，1 項 Codex 標「沒有判定」、解析器標無法解析），樣本小。
- 限制：單條條款缺少合約其他部分；提示詞裡也會帶入單條觸發的「合約未約定」項目（不影響計分）。錨定（LLM 是否附和規則標記）不測（2026-12-01 決定縮小範圍）。
- 2026-12-02 全量結果（Codex 在家執行 `--all --runs 3`，Gemini 與 NVIDIA GLM 各 138 份，原始回覆與原生分數在 `reports/system_full_2026-12-02.md`）。之後同日做了兩件事，都不重新呼叫模型：
  - 標註：labor_04 與 P-labor-3 合併處理，離職後限期保守營業秘密標為正常（使用者決定；法院個案當競業禁止審查，不採為通則）。題庫合約的 B1 同一句意思，3 處一併改為正常。
  - 解析器：補上三種格式（表格內「【需你判斷】判定結果：」等旗標在前的寫法；引述被縮短或少了「一、」時，以 15 字以上的片段比對，只在完整引述與主題都對不到時才用；兩個主題引用同一句時，以標題分開）。在全部 368 項已存回覆上比對：原本已解析的結果都不變，原本 11 項未解析或衝突的都讀得到，逐項與報告原文相符。
  - 以新解析器與新標註離線重算（未覆寫原生結果）：

    | 模型 | 漏判 | 正確排除 | 正確保留風險 | 誤報 | 各次不一致 | 無法解析 |
    | --- | ---: | ---: | ---: | ---: | ---: | ---: |
    | Gemini | 3（sale_01、loan_05、H-sale-3） | 21 | 13 | 3（H-work-7、P-labor-2、P-sale-1） | 6 | 0 |
    | NVIDIA GLM | 0 | 8 | 16 | 11 | 11 | 0 |

  - 主要模型選 Gemini（使用者決定，2026-12-02）：範本集 13 條全部正確排除，誤報少；代價是漏判 3 條。NVIDIA 只當對照。
  - 不再繼續測試（使用者決定，2026-12-02）。四個條款集都看過結果、也據以改過標註或解析器，往後一律當開發集；要宣稱準確率，需另收從未看過的條款，凍結修改後只跑一次。

### 8. 帶回來的結果

把以下檔案帶回（或推上 GitHub）即可分析：

- `reports/evaluation.md`、`reports/generated_cases.md`、`reports/judgment_clauses.md`、`reports/judgment_heldout.md`、`reports/contract_testset.md`、`reports/retrieval_evaluation.md`
- `reports/llm_eval/<結果資料夾>/` 整個資料夾（含 `raw/`，可重新計分）

## 尚未完成

| 項目 | 狀態 |
| --- | --- |
| 範本集：官方範本轉文字，跑規則看誤報 | 縮小範圍：只收違約金類條款 13 條，用於系統層評測（第 7b 步）；整份範本跑規則不做 |
| 判決集：6 類合約各 5 條短條款 | 已審核，依審核調整規則後改列調整集 |
| 判決集計分 | 已完成（`scripts/evaluate_judgments.py`） |
| 題庫合約集：考題種子寫成整份合約 31 份 | 已計分，依結果調整規則後改列調整集（`scripts/evaluate_contracts.py`） |
| 第二批判決條款 32 條 | 已計分；改標註與分工後改列調整集 |
| 違約金類改由 LLM 判斷 | 規則、提示詞、評測已改；去標籤後 2026-12-02 重跑完成 |
| 去掉標籤後重跑 | 2026-12-02 完成：檢索 12 組、LLM 評測 72 份（`reports/home_test_2026-12-02.md`） |
| 系統層評測：判決條款經規則加 LLM，計最後呈現的判斷 | 2026-12-02 完成全量（見第 7b 步）；解析器修正後兩模型都無未解析。錨定比較不做 |
| 新的保留集（從未看過的條款） | 不做（2026-12-02 決定收尾）；現有分數只代表開發集 |
| LLM 第二階段：評審模型、檢查清單判斷、規則外的風險 | 待做；評審需先與人工判斷校準 |
| 規則與 LLM 分工擴大的其餘部分 | 2026-12-01 只做兩邊都確認的 9 條交 LLM、2 條加門檻與否定句修正；agy 其餘建議（含分期加速到期 1/5、遲付租金二個月等門檻、7 條缺漏規則與風險等級脫鉤）待做，每交一類規則給 LLM 要補該類的正常條款 |

## 已知限制

- 調整集曾用於撰寫或調整規則，分數不代表真實準確率。2026-12-02 起保留集、範本集、合法寫法集也看過結果並據以修改標註與解析器，同樣只算開發集。
- 「規則風險有寫進報告」是字面近似判斷，可能低估換句話說的報告。
- 引用法條擷取以「法規名稱＋第 N 條」為準；沒寫法規名稱的條號（例如合約第五條）不計。2026-12-02 起「條之」後接百分比或時間單位不當增訂條號（「民法第 205 條之 16%」是第 205 條）；原 Gemini 去標籤重跑的「編造 0.2%」因此變 0.0%，前後比較見 `reports/citation_parser_fix_2026-12-02/`。
- LLM 結果會隨模型版本與溫度變動，記錄時要寫明模型名稱與日期。
- 明確界線類規則的讀取問題（2026-11-30 Codex 指出、Claude Code 驗證）2026-12-02 已修一部分，仍由規則判斷：
  - 已修：「押金 2.5 個月」「二個半月」「年利率 16.5%」「月利率 1.34%」（換算年利率 16.08%）會觸發，「月利率 1.33%」不觸發；「不得收取押金三個月租金」不觸發。順帶修正「週年利率 1.91%」被讀成 91% 的誤觸發（H-loan-1）與「月息 10%」漏抓（loan_03）。正反案例見 `tests/test_risk_alignment.py`。
  - 仍有限制：「押金不得超過三個月」仍觸發（允許收取逾二個月）；同句先寫禁止、再寫實際收取的混合寫法會漏判；國字小數（百分之十六點五）不辨識；押金上限只適用住宅租賃與房屋租賃、競業規定只適用勞工（Antigravity 指出），規則沒有區分。
- 單條評測與整份合約不同：規則的 `requires` 看整段輸入，例如 H-labor-2 單條寫「員工」，加班規則要求的「勞工」等字樣不在同一段，單條時不觸發。
- 標註口徑：違約金類條款的「風險／正常」標註保留給 LLM 評測當答案，規則層只看有沒有標出。
- 測試包標籤外洩（2026-12-01 在家的 Codex 發現 LLM 輸入含標籤，Claude Code 查證並擴大範圍）：測試包 90 份合約文字開頭都有 YAML 標頭（`expected_risk_level`、`expected_risk_themes`、`scenario`、`note`），`load_cases()` 原本整段保留，規則、檢索與 LLM 都看得到答案。已改為讀取時去掉標頭（`strip_front_matter()`）；2026-12-02 起產品端 `build_context()` 也先去掉這種標頭，GUI／CLI 直接貼測試包檔案時，檢索與 LLM 一樣看不到答案。修正前後在同一環境比較：
  - 規則（測試包 90 筆）：逐案比對所有欄位，0 筆改變，規則分數不受影響。
  - 檢索（關鍵字）：`full_curated` 由 R@5 0.40／R@12 0.58／MRR 0.226 降為 0.32／0.42／0.136；`clause_curated` 由 0.44／0.58／0.347 變為 0.44／0.56／0.345。修正前的整份合約檢索分數有一部分來自標籤裡的風險主題詞。向量與混合要重跑才知道。
  - LLM：`eval/llm_cases.json` 的 18 份中，來自測試包的 9 份（sale、lease、labor 各 3 份）曾帶標籤。2026-12-01 在家跑的 Gemini 與 NVIDIA 結果（`reports/llm_eval/20261201-*`、`reports/model_comparison_2026-12/`）因輸入帶標籤已自 `main` 移除，可分別從提交 `c78b549`、`bfe4e86` 取回。去標籤後的重跑見 `reports/home_test_2026-12-02.md`。產生案例 110 筆、題庫合約、判決條款沒有這種標頭。
