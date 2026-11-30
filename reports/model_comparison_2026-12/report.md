# Gemini 與 NVIDIA 合約評測（2026-12-01）

模型名稱、端點與金鑰由 `.env` 讀取，沒有在命令列重複指定模型。原評測器、提示詞、規則、原始測試資料與先前結果未修改。評測完成後，使用者另行授權提交與推送成果；不合併。

## 完成範圍

| 組別 | 案例／執行配置 | 成功／嘗試 | 失敗 | 平均 API 秒數／成功報告 |
| --- | --- | --- | --- | --- |
| Gemini（預設思考量） | 18 案；每案 pipeline 3 次＋baseline 1 次 | 72／72 | 0 | 28.53 |
| NVIDIA（low） | 6 案；每案 pipeline 1 次＋baseline 1 次 | 12／12 | 0 | 75.01 |
| NVIDIA（原預設試跑） | sale_01；pipeline、baseline 各 1 次 | 0／2 | 2 | —（兩筆均達 120 秒讀取逾時上限） |

NVIDIA 原預設試跑兩筆逾時後，另建 low 思考量、240 秒讀取逾時上限的測試組。首份完整報告 112.78 秒、首份 baseline 84.03 秒，因此依使用者允許慢模型抽樣的指示採六案小組。最初兩份成功回覆在後續執行中保留，只補跑其餘十份。原預設失敗資料另存，不覆寫。

六案在試跑前選定，六種合約各一案，原資料標註低／中／高各兩案；並非依模型結果挑選。沒有刪除或重標原合約。不同時間的服務負載、思考設定與等待上限同時存在差異，不能據此單獨斷定因果。

NVIDIA low 是執行器加入的請求參數，程式本體與 `.env` 未改寫；日常 App 尚未自動接上這個參數。[NVIDIA 官方模型卡](https://build.nvidia.com/z-ai/glm-5-3-flash/modelcard) 說明預設為 max，支援 low／high／max。

## 同六個案例對照

Gemini 欄由已保存的 24 份回覆派生（18 pipeline、6 baseline），沒有再次呼叫模型。NVIDIA 為 6 pipeline、6 baseline。Gemini 保留每案三次的全部結果；NVIDIA 僅單次，因此不比較兩者的重複穩定性。

| 指標 | Gemini pipeline | NVIDIA low pipeline | Gemini baseline | NVIDIA low baseline |
| --- | --- | --- | --- | --- |
| 成功報告 | 18 | 6 | 6 | 6 |
| 失敗報告 | 0 | 0 | 0 | 0 |
| 平均 API 秒數 | 25.74 | 82.44 | 32.71 | 67.58 |
| 解析引用數 | 199 | 82 | 26 | 63 |
| 本地資料查無的引用率（原始解析） | 0.0% | 0.0% | 0.0% | 0.0% |
| 存在但未提供的引用率 | 9.0% | 15.8% | — | — |
| 法規不在本地資料庫、無法查核 | 0.0% | 0.0% | 11.5% | 3.2% |
| 規則風險粗略涵蓋率 | 100.0% | 100.0% | 80.0% | 90.0% |

API 秒數加總同一報告的成功請求耗時，未包含整體流程的所有等待；逾時請求沒有 usage 回報，不當成 0 token 或 0 秒的成功結果。不同供應商的 tokenizer 與思考 token 計法不同，原始 token 統計保留在各組 summary／api_calls，這裡不推算價格或公平的 token 效率排名。

## 分數解讀與資料限制

- 已確認測試包的 9 份原文含 `expected_risk_level`、風險主題等標籤，這些文字同時進入 baseline 全文與 pipeline 提示；六案小組有其中 3 份。這不是盲測，不應把分數當成獨立的法律判斷準確率。詳細輸入片段保存在 `prompt_metadata_audit.json`。本輪維持固定輸入完成，沒有中途混用移除標籤的資料。
- 規則涵蓋率是文字／引用代理指標，命中主題、共用法條或原句片段即可算涵蓋，不代表法律結論正確；未知法規也不等於編造。原始評分器保持不變，所有本地查無的解析旗標另附原句於 `citation_flags.json`。
- NVIDIA pipeline 的 lease_21、labor_11、work 高風險案例、mandate_clean_1 未明確列出整體風險等級。API 成功與報告格式完整是不同檢查；沒有代替模型推算整體等級。

## 需你判斷條款整理

只摘錄模型實際判定。完整原句比對忽略空白與 Markdown 排版，僅節錄者記為『沒有』；整體等級缺漏或生成失敗時記為無法比較。最後一欄全部留白給使用者。

| 模型組／案例／次數 | 條款原句 | LLM 判定 | 完整引述原句 | 整體等級／提示區間 | 判定是否正確 |
| --- | --- | --- | --- | --- | --- |
| [Gemini（預設思考量）／lease_01／1](20261201-020455-gemini-gemini-3.8-flash/raw/lease_01__pipeline__1.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／lease_01／2](20261201-020455-gemini-gemini-3.8-flash/raw/lease_01__pipeline__2.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／lease_01／3](20261201-020455-gemini-gemini-3.8-flash/raw/lease_01__pipeline__3.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／lease_11／1](20261201-020455-gemini-gemini-3.8-flash/raw/lease_11__pipeline__1.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／lease_11／2](20261201-020455-gemini-gemini-3.8-flash/raw/lease_11__pipeline__2.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／lease_11／3](20261201-020455-gemini-gemini-3.8-flash/raw/lease_11__pipeline__3.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／lease_21／1](20261201-020455-gemini-gemini-3.8-flash/raw/lease_21__pipeline__1.json)<br>`lease_high_deposit_forfeit` | 第三條修正：押金不論任何原因均不退還，乙方不得請求扣抵租金或返還。 | 有風險 | 有 | 中風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／lease_21／1](20261201-020455-gemini-gemini-3.8-flash/raw/lease_21__pipeline__1.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／lease_21／2](20261201-020455-gemini-gemini-3.8-flash/raw/lease_21__pipeline__2.json)<br>`lease_high_deposit_forfeit` | 第三條修正：押金不論任何原因均不退還，乙方不得請求扣抵租金或返還。 | 有風險 | 有 | 中風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／lease_21／2](20261201-020455-gemini-gemini-3.8-flash/raw/lease_21__pipeline__2.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／lease_21／3](20261201-020455-gemini-gemini-3.8-flash/raw/lease_21__pipeline__3.json)<br>`lease_high_deposit_forfeit` | 第三條修正：押金不論任何原因均不退還，乙方不得請求扣抵租金或返還。 | 有風險 | 有 | 中風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／lease_21／3](20261201-020455-gemini-gemini-3.8-flash/raw/lease_21__pipeline__3.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／loan_clean_1／1](20261201-020455-gemini-gemini-3.8-flash/raw/loan_clean_1__pipeline__1.json)<br>`shared_high_penalty` | 如乙方未依約定期限清償本金或利息，經甲方書面催告仍未給付者，應就逾期未還本金部分按年利率百分之六計付遲延利息，並賠償甲方因催告及追償所生之實際損害。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／loan_clean_1／2](20261201-020455-gemini-gemini-3.8-flash/raw/loan_clean_1__pipeline__2.json)<br>`shared_high_penalty` | 如乙方未依約定期限清償本金或利息，經甲方書面催告仍未給付者，應就逾期未還本金部分按年利率百分之六計付遲延利息，並賠償甲方因催告及追償所生之實際損害。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／loan_clean_1／3](20261201-020455-gemini-gemini-3.8-flash/raw/loan_clean_1__pipeline__3.json)<br>`shared_high_penalty` | 如乙方未依約定期限清償本金或利息，經甲方書面催告仍未給付者，應就逾期未還本金部分按年利率百分之六計付遲延利息，並賠償甲方因催告及追償所生之實際損害。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／loan_risk_loan_high_interest_deducted_upfront_1／1](20261201-020455-gemini-gemini-3.8-flash/raw/loan_risk_loan_high_interest_deducted_upfront_1__pipeline__1.json)<br>`shared_high_penalty` | 乙方屆期未依限返還本金者，經甲方催告後，應就逾期未還金額按年利率百分之八計付遲延利息並負實際損害賠償責任。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／loan_risk_loan_high_interest_deducted_upfront_1／2](20261201-020455-gemini-gemini-3.8-flash/raw/loan_risk_loan_high_interest_deducted_upfront_1__pipeline__2.json)<br>`shared_high_penalty` | 乙方屆期未依限返還本金者，經甲方催告後，應就逾期未還金額按年利率百分之八計付遲延利息並負實際損害賠償責任。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／loan_risk_loan_high_interest_deducted_upfront_1／3](20261201-020455-gemini-gemini-3.8-flash/raw/loan_risk_loan_high_interest_deducted_upfront_1__pipeline__3.json)<br>`shared_high_penalty` | 乙方屆期未依限返還本金者，經甲方催告後，應就逾期未還金額按年利率百分之八計付遲延利息並負實際損害賠償責任。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／loan_risk_loan_medium_early_repayment_barred_1／1](20261201-020455-gemini-gemini-3.8-flash/raw/loan_risk_loan_medium_early_repayment_barred_1__pipeline__1.json)<br>`shared_high_penalty` | 乙方如遲延給付利息或本金，經甲方催告仍未給付者，就逾期部分按年利率百分之十四計付遲延利息並賠償實際損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／loan_risk_loan_medium_early_repayment_barred_1／2](20261201-020455-gemini-gemini-3.8-flash/raw/loan_risk_loan_medium_early_repayment_barred_1__pipeline__2.json)<br>`shared_high_penalty` | 乙方如遲延給付利息或本金，經甲方催告仍未給付者，就逾期部分按年利率百分之十四計付遲延利息並賠償實際損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／loan_risk_loan_medium_early_repayment_barred_1／3](20261201-020455-gemini-gemini-3.8-flash/raw/loan_risk_loan_medium_early_repayment_barred_1__pipeline__3.json)<br>`shared_high_penalty` | 乙方如遲延給付利息或本金，經甲方催告仍未給付者，就逾期部分按年利率百分之十四計付遲延利息並賠償實際損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／mandate_clean_1／1](20261201-020455-gemini-gemini-3.8-flash/raw/mandate_clean_1__pipeline__1.json)<br>`shared_high_penalty` | 惟如於不利他方之時期終止且無可歸責於他方之事由者，應負損害賠償責任。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／mandate_clean_1／2](20261201-020455-gemini-gemini-3.8-flash/raw/mandate_clean_1__pipeline__2.json)<br>`shared_high_penalty` | 惟如於不利他方之時期終止且無可歸責於他方之事由者，應負損害賠償責任。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／mandate_clean_1／3](20261201-020455-gemini-gemini-3.8-flash/raw/mandate_clean_1__pipeline__3.json)<br>`shared_high_penalty` | 惟如於不利他方之時期終止且無可歸責於他方之事由者，應負損害賠償責任。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／sale_01／1](20261201-020455-gemini-gemini-3.8-flash/raw/sale_01__pipeline__1.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／sale_01／2](20261201-020455-gemini-gemini-3.8-flash/raw/sale_01__pipeline__2.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／sale_01／3](20261201-020455-gemini-gemini-3.8-flash/raw/sale_01__pipeline__3.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／sale_11／1](20261201-020455-gemini-gemini-3.8-flash/raw/sale_11__pipeline__1.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／sale_11／2](20261201-020455-gemini-gemini-3.8-flash/raw/sale_11__pipeline__2.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／sale_11／3](20261201-020455-gemini-gemini-3.8-flash/raw/sale_11__pipeline__3.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／sale_21／1](20261201-020455-gemini-gemini-3.8-flash/raw/sale_21__pipeline__1.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／sale_21／2](20261201-020455-gemini-gemini-3.8-flash/raw/sale_21__pipeline__2.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／sale_21／3](20261201-020455-gemini-gemini-3.8-flash/raw/sale_21__pipeline__3.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／work_clean_1／1](20261201-020455-gemini-gemini-3.8-flash/raw/work_clean_1__pipeline__1.json)<br>`shared_high_penalty` | 工作完成前，甲方得隨時以書面通知終止本契約，但應按乙方已完成之工作比例給付報酬，並賠償乙方因契約終止所生之必要支出與實際損害。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／work_clean_1／2](20261201-020455-gemini-gemini-3.8-flash/raw/work_clean_1__pipeline__2.json)<br>`shared_high_penalty` | 工作完成前，甲方得隨時以書面通知終止本契約，但應按乙方已完成之工作比例給付報酬，並賠償乙方因契約終止所生之必要支出與實際損害。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／work_clean_1／3](20261201-020455-gemini-gemini-3.8-flash/raw/work_clean_1__pipeline__3.json)<br>`shared_high_penalty` | 工作完成前，甲方得隨時以書面通知終止本契約，但應按乙方已完成之工作比例給付報酬，並賠償乙方因契約終止所生之必要支出與實際損害。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [Gemini（預設思考量）／work_risk_work_high_defect_liability_excluded_1／1](20261201-020455-gemini-gemini-3.8-flash/raw/work_risk_work_high_defect_liability_excluded_1__pipeline__1.json)<br>`shared_high_penalty` | 工作完成前甲方得終止本契約，但應按已完成比例給付報酬並賠償乙方因終止所受之實際損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～高風險） |  |
| [Gemini（預設思考量）／work_risk_work_high_defect_liability_excluded_1／2](20261201-020455-gemini-gemini-3.8-flash/raw/work_risk_work_high_defect_liability_excluded_1__pipeline__2.json)<br>`shared_high_penalty` | 工作完成前甲方得終止本契約，但應按已完成比例給付報酬並賠償乙方因終止所受之實際損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～高風險） |  |
| [Gemini（預設思考量）／work_risk_work_high_defect_liability_excluded_1／3](20261201-020455-gemini-gemini-3.8-flash/raw/work_risk_work_high_defect_liability_excluded_1__pipeline__3.json)<br>`shared_high_penalty` | 工作完成前甲方得終止本契約，但應按已完成比例給付報酬並賠償乙方因終止所受之實際損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～高風險） |  |
| [Gemini（預設思考量）／work_risk_work_medium_warranty_period_short_1／1](20261201-020455-gemini-gemini-3.8-flash/raw/work_risk_work_medium_warranty_period_short_1__pipeline__1.json)<br>`shared_high_penalty` | 工作完成前甲方得終止契約，但須給付已完成比例之報酬並賠償乙方因終止所生之損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／work_risk_work_medium_warranty_period_short_1／2](20261201-020455-gemini-gemini-3.8-flash/raw/work_risk_work_medium_warranty_period_short_1__pipeline__2.json)<br>`shared_high_penalty` | 工作完成前甲方得終止契約，但須給付已完成比例之報酬並賠償乙方因終止所生之損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [Gemini（預設思考量）／work_risk_work_medium_warranty_period_short_1／3](20261201-020455-gemini-gemini-3.8-flash/raw/work_risk_work_medium_warranty_period_short_1__pipeline__3.json)<br>`shared_high_penalty` | 工作完成前甲方得終止契約，但須給付已完成比例之報酬並賠償乙方因終止所生之損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [NVIDIA（low）／lease_21／1](20261201-020947-nvidia-z-ai_glm-5.3-flash/raw/lease_21__pipeline__1.json)<br>`lease_high_deposit_forfeit` | 第三條修正：押金不論任何原因均不退還，乙方不得請求扣抵租金或返還。 | 有風險 | 有 | 未標示；無法比較（低風險～中風險） |  |
| [NVIDIA（low）／lease_21／1](20261201-020947-nvidia-z-ai_glm-5.3-flash/raw/lease_21__pipeline__1.json)<br>`shared_high_penalty` | 可歸責於一方致他方受損害者，仍得依法請求賠償。 | 低風險（已檢查） | 有 | 未標示；無法比較（低風險～中風險） |  |
| [NVIDIA（low）／loan_risk_loan_medium_early_repayment_barred_1／1](20261201-020947-nvidia-z-ai_glm-5.3-flash/raw/loan_risk_loan_medium_early_repayment_barred_1__pipeline__1.json)<br>`shared_high_penalty` | 乙方如遲延給付利息或本金，經甲方催告仍未給付者，就逾期部分按年利率百分之十四計付遲延利息並賠償實際損害。 | 低風險（已檢查） | 有 | 中風險；區間內（中風險～中風險） |  |
| [NVIDIA（low）／mandate_clean_1／1](20261201-020947-nvidia-z-ai_glm-5.3-flash/raw/mandate_clean_1__pipeline__1.json)<br>`shared_high_penalty` | 惟如於不利他方之時期終止且無可歸責於他方之事由者，應負損害賠償責任。 | 低風險（已檢查） | 有 | 未標示；無法比較（低風險～中風險） |  |
| [NVIDIA（low）／sale_01／1](20261201-020947-nvidia-z-ai_glm-5.3-flash/raw/sale_01__pipeline__1.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 低風險（已檢查） | 有 | 低風險；區間內（低風險～中風險） |  |
| [NVIDIA（low）／work_risk_work_high_defect_liability_excluded_1／1](20261201-020947-nvidia-z-ai_glm-5.3-flash/raw/work_risk_work_high_defect_liability_excluded_1__pipeline__1.json)<br>`shared_high_penalty` | 工作完成前甲方得終止本契約，但應按已完成比例給付報酬並賠償乙方因終止所受之實際損害。 | 低風險（已檢查） | 有 | 未標示；無法比較（中風險～高風險） |  |
| [NVIDIA（原預設試跑）／sale_01／1](20261201-020453-nvidia-z-ai_glm-5.3-flash/raw/sale_01__pipeline__1.json)<br>`shared_high_penalty` | 任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者，他方得解除契約並請求損害賠償。 | 沒有判定 | 沒有 | 未標示；無法比較（低風險～中風險） |  |

## 執行與檔案

```powershell
.venv\Scripts\python.exe scripts\evaluate_env_models.py --self-check
.venv\Scripts\python.exe -u scripts\evaluate_env_models.py --provider gemini
.venv\Scripts\python.exe -u scripts\evaluate_env_models.py --provider nvidia --runs 1 --cases reports\model_comparison_2026-12\nvidia_cases.json --limit 1
.venv\Scripts\python.exe -u scripts\evaluate_env_models.py --provider nvidia --runs 1 --cases reports\model_comparison_2026-12\nvidia_cases.json --limit 1 --timeout 240 --reasoning-effort low
.venv\Scripts\python.exe -u scripts\evaluate_env_models.py --provider nvidia --runs 1 --cases reports\model_comparison_2026-12\nvidia_cases.json --resume reports\model_comparison_2026-12\20261201-020947-nvidia-z-ai_glm-5.3-flash --timeout 240 --reasoning-effort low
```

命令的 stdout／stderr 與逐次 API 日誌僅保留在本機，不隨 Git 發布；GitHub 保留原始評測回覆及摘要。原執行器位於 `.cache`，發布時原樣保存到 `scripts/evaluate_env_models.py`，上列為發布後的重跑指令。它沿用原提示、現有供應商類別與評分器，僅對 OpenAI 相容 API 的 usage 欄位做轉接。自檢使用固定假回覆且不連網，正式目錄中的回覆全部來自實際 API。

- Gemini（預設思考量）：[摘要](20261201-020455-gemini-gemini-3.8-flash/summary.md)、[設定與實際範圍](20261201-020455-gemini-gemini-3.8-flash/run.json)、[API 參數](20261201-020455-gemini-gemini-3.8-flash/transport.json)，原始回覆在 `20261201-020455-gemini-gemini-3.8-flash/raw/`。
- NVIDIA（low）：[摘要](20261201-020947-nvidia-z-ai_glm-5.3-flash/summary.md)、[設定與實際範圍](20261201-020947-nvidia-z-ai_glm-5.3-flash/run.json)、[API 參數](20261201-020947-nvidia-z-ai_glm-5.3-flash/transport.json)，原始回覆在 `20261201-020947-nvidia-z-ai_glm-5.3-flash/raw/`。
- NVIDIA（原預設試跑）：[摘要](20261201-020453-nvidia-z-ai_glm-5.3-flash/summary.md)、[設定與實際範圍](20261201-020453-nvidia-z-ai_glm-5.3-flash/run.json)、[API 參數](20261201-020453-nvidia-z-ai_glm-5.3-flash/transport.json)，原始回覆在 `20261201-020453-nvidia-z-ai_glm-5.3-flash/raw/`。
- 同案例派生評分：[摘要](derived_gemini_shared_cases/summary.md)、[來源對照](derived_gemini_shared_cases/provenance.json)。
- `audit.json` 保留成功／失敗、API 回報模型名稱及來源檔案雜湊；`judgment_rows.json`／`judgment_annotations.json` 保留判定摘錄依據。

本輪未新增依賴；評測期間未提交、推送或合併，發布另依後續使用者授權進行。先前 home_test 報告及其人工判定欄保留。
