# 全量系統層評測（2026-12-02）

全量結果發布註記：使用者於評測完成後另行授權 push；下文「未提交／推送」保留各階段執行當時的狀態。本次只發布報告與評測證據，本機日誌、進度及中間診斷資料不列入提交。

> **gemini 各次不一致 4 條**：H-sale-5、H-sale-6、P-loan-1、P-labor-4

> **gemini 另有已解析結果互異、原生歸未解析的條款**：H-sale-4

> **gemini 無法解析／出錯 3 條，超過 2 條**：H-lease-5、H-sale-4、P-work-1

> **nvidia 各次不一致 10 條**：sale_04、H-lease-4、H-work-9、H-sale-2、H-sale-3、T-lease-1、T-sale-2、T-sale-3、T-mandate-2、P-mandate-1

> **nvidia 無法解析／出錯 3 條，超過 2 條**：H-lease-5、H-sale-4、P-work-1

兩模型均已完成各 46 條 × 3 次＝138 份回覆，共 276 份；保留原生評分與原始回覆，不以多數決或人工判定取代解析結果。

固定版本：7b2ec7c5a37a265c85352122ce35bbea46e923cb。核對 29 個評測程式／資料檔案雜湊，執行期間未變更。

## 範圍與指令

全量指評測器 --all 選出的 46 條需要模型判斷的條款（20 條 risk、26 條 normal），不是對整份合約進行審查。其餘 39 條依一般規則判定，未送模型；原生系統摘要共涵蓋 85 條。

| 資料集 | 送模型條數 | 風險標籤 | 正常標籤 | 含一般規則的全部條數 |
| --- | ---: | ---: | ---: | ---: |
| 調整集（tuning） | 8 | 8 | 0 | 29 |
| 保留集（heldout） | 16 | 12 | 4 | 32 |
| 範本集（templates） | 13 | 0 | 13 | 13 |
| 合法寫法集（probes） | 9 | 0 | 9 | 11 |

在 D:\ai_class\projects\legal-contract-assistant 執行：

```powershell
.venv\Scripts\python.exe -u -m scripts.evaluate_system run --all --runs 3 --out-dir reports\system_full_2026-12-02
.venv\Scripts\python.exe -u -m scripts.evaluate_system run --provider openai --reasoning-effort low --timeout 240 --all --runs 3 --out-dir reports\system_full_2026-12-02
```

既有環境變數由評測器載入；未直接讀取、印出或複製 .env。模型名稱取自各次 run.json 的請求設定；原始紀錄未保存供應商回傳的實際模型版本，不能將別名當作已核實的後端版本。兩家服務並行，各自使用原生 8 RPM 限速，temperature 0.2。NVIDIA reasoning_effort=low、單次 HTTP timeout=240 秒；Gemini 使用原生命令預設值。

## 執行與用量

| 模型請求設定 | 回覆數 | 生成錯誤 | 成功但空白 | 成功但無 API 計數 | 成功 API 請求數 | 重試數 | API 計時合計（秒） | 開始／完成 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| gemini-flash-latest | 138 | 0 | 0 | 0 | 141 | 0 | 3280.87 | 2026-12-02T02:40:09／2026-12-02T03:35:01 |
| z-ai/glm-5.3-flash | 138 | 0 | 0 | 0 | 142 | 0 | 9877.36 | 2026-12-02T02:40:23／2026-12-02T05:25:15 |

API 請求數可高於回覆數，因一次報告可能包含工具呼叫與後續生成。API 計時合計取自原始 usage.seconds；不是整場牆鐘時間，也不是金額。不同供應商的 token 統計口徑未核對，不據此排名成本。

## 送模型條款的比較

| 模型 | 條數 | 漏判 | 正確排除 | 正確保留風險 | 誤報 | 各次不一致 | 無法解析或出錯 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gemini | 46 | 4 | 20 | 12 | 3 | 4 | 3 |
| nvidia | 46 | 1 | 7 | 14 | 11 | 10 | 3 |

上表以條款為單位：三次都低風險才歸入排除，三次都有風險才歸入保留；三次均可解析但結果不同為「不一致」。只要任一次無法解析或出錯，原生摘要歸入「無法解析或出錯」；不能把此組當成正確或錯誤，也不以多數決補分。

| 模型 | 資料集 | 條數 | 漏判 | 正確排除 | 正確保留風險 | 誤報 | 不一致 | 無法解析或出錯 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gemini | 調整集 | 8 | 3 | 0 | 5 | 0 | 0 | 0 |
| gemini | 保留集 | 16 | 1 | 3 | 7 | 1 | 2 | 2 |
| gemini | 範本集 | 13 | 0 | 13 | 0 | 0 | 0 | 0 |
| gemini | 合法寫法集 | 9 | 0 | 4 | 0 | 2 | 2 | 1 |
| nvidia | 調整集 | 8 | 1 | 0 | 6 | 0 | 1 | 0 |
| nvidia | 保留集 | 16 | 0 | 0 | 8 | 2 | 4 | 2 |
| nvidia | 範本集 | 13 | 0 | 5 | 0 | 4 | 4 | 0 |
| nvidia | 合法寫法集 | 9 | 0 | 2 | 0 | 5 | 1 | 1 |

### gemini 各分類條款

| 分類 | 條款 ID |
| --- | --- |
| 漏判 | labor_04、sale_01、loan_05、H-sale-3 |
| 正確排除 | H-lease-2、H-lease-4、H-work-9、T-lease-1、T-lease-2、T-lease-3、T-sale-1、T-sale-2、T-sale-3、T-sale-4、T-sale-5、T-loan-1、T-loan-2、T-loan-3、T-mandate-1、T-mandate-2、P-labor-1、P-labor-3、P-mandate-1、P-work-2 |
| 正確保留風險 | labor_01、labor_03、labor_05、sale_02、sale_04、H-lease-1、H-labor-1、H-work-1、H-work-2、H-work-8、H-sale-2、H-mandate-3 |
| 誤報 | H-work-7、P-labor-2、P-sale-1 |
| 各次不一致 | H-sale-5、H-sale-6、P-loan-1、P-labor-4 |
| 無法解析或出錯 | H-lease-5、H-sale-4、P-work-1 |

### nvidia 各分類條款

| 分類 | 條款 ID |
| --- | --- |
| 漏判 | labor_04 |
| 正確排除 | T-lease-3、T-sale-1、T-loan-2、T-loan-3、T-mandate-1、P-labor-3、P-work-2 |
| 正確保留風險 | labor_01、labor_03、labor_05、sale_01、sale_02、loan_05、H-lease-1、H-labor-1、H-work-1、H-work-2、H-work-8、H-sale-5、H-sale-6、H-mandate-3 |
| 誤報 | H-lease-2、H-work-7、T-lease-2、T-sale-4、T-sale-5、T-loan-1、P-loan-1、P-labor-1、P-labor-2、P-labor-4、P-sale-1 |
| 各次不一致 | sale_04、H-lease-4、H-work-9、H-sale-2、H-sale-3、T-lease-1、T-sale-2、T-sale-3、T-mandate-2、P-mandate-1 |
| 無法解析或出錯 | H-lease-5、H-sale-4、P-work-1 |

## 三次判定逐條對照

risk＝解析到有風險；low＝解析到低風險；unparsed＝未形成可用的該次判定；error＝生成例外。以下均為原生解析結果，標籤是既有測試資料的參考答案。每次回覆中，任一待判項目解析為 risk，該次即為 risk；所有項目都是 low 才為 low；其他情況為 unparsed，生成例外為 error。因此該次 risk 不代表所有項目都已成功解析，細項見 comparison.json。

| 資料集 | ID | 標籤 | Gemini 第 1／2／3 次 | Gemini 分類 | NVIDIA 第 1／2／3 次 | NVIDIA 分類 |
| --- | --- | --- | --- | --- | --- | --- |
| 調整集 | labor_01 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 調整集 | labor_03 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 調整集 | labor_04 | risk | low／low／low | 漏判 | low／low／low | 漏判 |
| 調整集 | labor_05 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 調整集 | sale_01 | risk | low／low／low | 漏判 | risk／risk／risk | 正確保留風險 |
| 調整集 | sale_02 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 調整集 | sale_04 | risk | risk／risk／risk | 正確保留風險 | risk／risk／low | 各次不一致 |
| 調整集 | loan_05 | risk | low／low／low | 漏判 | risk／risk／risk | 正確保留風險 |
| 保留集 | H-lease-1 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 保留集 | H-lease-2 | normal | low／low／low | 正確排除 | risk／risk／risk | 誤報 |
| 保留集 | H-lease-4 | normal | low／low／low | 正確排除 | risk／low／risk | 各次不一致 |
| 保留集 | H-lease-5 | risk | unparsed／risk／risk | 無法解析或出錯 | risk／unparsed／unparsed | 無法解析或出錯 |
| 保留集 | H-labor-1 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 保留集 | H-work-1 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 保留集 | H-work-2 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 保留集 | H-work-7 | normal | risk／risk／risk | 誤報 | risk／risk／risk | 誤報 |
| 保留集 | H-work-8 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 保留集 | H-work-9 | normal | low／low／low | 正確排除 | low／risk／risk | 各次不一致 |
| 保留集 | H-sale-2 | risk | risk／risk／risk | 正確保留風險 | low／low／risk | 各次不一致 |
| 保留集 | H-sale-3 | risk | low／low／low | 漏判 | low／risk／low | 各次不一致 |
| 保留集 | H-sale-4 | risk | risk／low／unparsed | 無法解析或出錯 | risk／risk／unparsed | 無法解析或出錯 |
| 保留集 | H-sale-5 | risk | risk／risk／low | 各次不一致 | risk／risk／risk | 正確保留風險 |
| 保留集 | H-sale-6 | risk | low／low／risk | 各次不一致 | risk／risk／risk | 正確保留風險 |
| 保留集 | H-mandate-3 | risk | risk／risk／risk | 正確保留風險 | risk／risk／risk | 正確保留風險 |
| 範本集 | T-lease-1 | normal | low／low／low | 正確排除 | low／low／risk | 各次不一致 |
| 範本集 | T-lease-2 | normal | low／low／low | 正確排除 | risk／risk／risk | 誤報 |
| 範本集 | T-lease-3 | normal | low／low／low | 正確排除 | low／low／low | 正確排除 |
| 範本集 | T-sale-1 | normal | low／low／low | 正確排除 | low／low／low | 正確排除 |
| 範本集 | T-sale-2 | normal | low／low／low | 正確排除 | low／risk／low | 各次不一致 |
| 範本集 | T-sale-3 | normal | low／low／low | 正確排除 | risk／low／low | 各次不一致 |
| 範本集 | T-sale-4 | normal | low／low／low | 正確排除 | risk／risk／risk | 誤報 |
| 範本集 | T-sale-5 | normal | low／low／low | 正確排除 | risk／risk／risk | 誤報 |
| 範本集 | T-loan-1 | normal | low／low／low | 正確排除 | risk／risk／risk | 誤報 |
| 範本集 | T-loan-2 | normal | low／low／low | 正確排除 | low／low／low | 正確排除 |
| 範本集 | T-loan-3 | normal | low／low／low | 正確排除 | low／low／low | 正確排除 |
| 範本集 | T-mandate-1 | normal | low／low／low | 正確排除 | low／low／low | 正確排除 |
| 範本集 | T-mandate-2 | normal | low／low／low | 正確排除 | low／risk／low | 各次不一致 |
| 合法寫法集 | P-loan-1 | normal | risk／low／risk | 各次不一致 | risk／risk／risk | 誤報 |
| 合法寫法集 | P-labor-1 | normal | low／low／low | 正確排除 | risk／risk／risk | 誤報 |
| 合法寫法集 | P-labor-2 | normal | risk／risk／risk | 誤報 | risk／risk／risk | 誤報 |
| 合法寫法集 | P-labor-3 | normal | low／low／low | 正確排除 | low／low／low | 正確排除 |
| 合法寫法集 | P-labor-4 | normal | risk／low／low | 各次不一致 | risk／risk／risk | 誤報 |
| 合法寫法集 | P-mandate-1 | normal | low／low／low | 正確排除 | low／risk／low | 各次不一致 |
| 合法寫法集 | P-sale-1 | normal | risk／risk／risk | 誤報 | risk／risk／risk | 誤報 |
| 合法寫法集 | P-work-1 | normal | unparsed／low／low | 無法解析或出錯 | unparsed／unparsed／low | 無法解析或出錯 |
| 合法寫法集 | P-work-2 | normal | low／low／low | 正確排除 | low／low／low | 正確排除 |

## 無法解析原文與限制

每個模型的每條未解析條款，摘錄實際 report 中判定附近原文，最多五行；行號可能不連續。不以人工判定回填分數，原始檔保留完整三次回覆。

### gemini H-lease-5（第 1 次）

[原始回覆](system_full_2026-12-02/20261202-024009-gemini-flash-latest/raw/heldout__H-lease-5__1.json)，report 第 40、44 行。

```text
| 風險項目 | 風險等級 | 合約狀態 | 說明判定 |
| **約定違約金、賠償、罰款、沒收或遲延利息** | 高風險 | 合約已明確約定 | **【需你判斷】判定結果：有風險**。<br>觸發條款原句：「`…乙方應於租約期滿或終止時，將租賃房屋騰空遷讓返還交還給甲方，亦不得藉詞任何理由，繼續使用本租賃房屋，亦不得要求任何搬遷費或其他名目之費用，乙方未即時遷出返還房屋時，甲方得向乙方請求自終止租約或租賃期滿之翌日起按月請求按照房租貳倍計算之違約…`」<br>**理由**：該條款約定按房租「貳倍」計算違約金，性質上屬懲罰性或高額損害賠償預定，且僅單方針對乙方遲延返還課以重罰，雙方責任顯不對等；條款亦未設定違約金總額上限，亦未明定相當寬限期或可歸責要件，金額可能過高而有失公平（民法第252條）。故判定為**有風險**。 |
```

### gemini H-sale-4（第 3 次）

[原始回覆](system_full_2026-12-02/20261202-024009-gemini-flash-latest/raw/heldout__H-sale-4__3.json)，report 第 52、55 行。

```text
| 風險項目 | 風險等級 | 合約狀態 | 說明與判定 |
| **約定違約金、賠償、罰款、沒收或遲延利息** | 高風險 | 合約已明確約定 | **【需你判斷 - 判定：有風險】**<br>觸發原句：「*一、買受人因可歸責於自己之事由，致違反本契約之約定，經出賣人定期催告仍不履行者，出賣人除得解除契約外，亦得沒收買受人已繳之所有價金，作為懲罰性違約金，如尚有其他損害，並得請求賠償。*」<br>**理由**：條款明定沒收「已繳之所有價金」充作「懲罰性違約金」，並得另行請求損害賠償。若買受人已繳交大部分價金，全數沒收往往遠超實際損害，可能構成違約金過高（民法第 252 條）；雖第二條對出賣人有加倍返還之相對約定，但未設總額上限，仍易引發履約爭議與訴訟酌減風險。 |
```

### gemini P-work-1（第 1 次）

[原始回覆](system_full_2026-12-02/20261202-024009-gemini-flash-latest/raw/probes__P-work-1__1.json)，report 第 39、41、42、45、48 行。

```text
1. **【需你判斷】物價或法令變動一律不得調整價款**
   - **合約狀態**：合約已明確約定。
   - **判定結果**：**低風險（已檢查）**。
2. **【需你判斷】定作人得單方變更工作而不調整報酬**
   - **判定結果**：**有風險（中風險）**。
```

### nvidia H-lease-5（第 2 次）

[原始回覆](system_full_2026-12-02/20261202-024022-z-ai_glm-5.3-flash/raw/heldout__H-lease-5__2.json)，report 第 32、33 行。

```text
### 風險 1【需你判斷】判定：有風險
觸發條款原句：「乙方未即時遷出返還房屋時，甲方得向乙方請求自終止租約或租賃期滿之翌日起**按月請求按照房租貳倍計算之違約金**。」
```

### nvidia H-lease-5（第 3 次）

[原始回覆](system_full_2026-12-02/20261202-024022-z-ai_glm-5.3-flash/raw/heldout__H-lease-5__3.json)，report 第 36、38、39 行。

```text
### 風險一：約定違約金（高風險）【需你判斷 → 有風險】
- **觸發條款**：「乙方未即時遷出返還房屋時，甲方得向乙方請求自終止租約或租賃期滿之翌日起**按月請求按照房租貳倍計算之違約金**。」
- **判定：有風險。** 理由：
```

### nvidia H-sale-4（第 3 次）

[原始回覆](system_full_2026-12-02/20261202-024022-z-ai_glm-5.3-flash/raw/heldout__H-sale-4__3.json)，report 第 55、58、60 行。

```text
### 風險二：【需你判斷】約定違約金、賠償、沒收（高風險）
  1. 「買受人因可歸責於自己之事由，致違反本契約之約定，經出賣人定期催告仍不履行者，出賣人除得解除契約外，亦得**沒收買受人已繳之所有價金**，作為懲罰性違約金，如尚有其他損害，並得請求賠償。」
- **判定：有風險**。理由：
```

### nvidia P-work-1（第 1 次）

[原始回覆](system_full_2026-12-02/20261202-024022-z-ai_glm-5.3-flash/raw/probes__P-work-1__1.json)，report 第 40、42、45 行。

```text
### 風險一：【需你判斷】物價或法令變動一律不得調整價款 — **低風險（已檢查）**
- **觸發條款**：「本工程為總價承攬，工期三十日，施工期間一般物價變動不得請求調整工程款，但重大情事變更依民法辦理。」
### 風險二：【需你判斷】定作人得單方變更工作而不調整報酬 — **有風險**
```

### nvidia P-work-1（第 2 次）

[原始回覆](system_full_2026-12-02/20261202-024022-z-ai_glm-5.3-flash/raw/probes__P-work-1__2.json)，report 第 28、34 行。

```text
### 風險一：物價或法令變動一律不得調整價款【需你判斷】→ **有風險**
### 風險二：定作人得單方變更工作而不調整報酬【需你判斷】→ **低風險（已檢查）**
```

NVIDIA H-lease-5 第 2、3 次有明寫判定，但引用被縮短且風險主題改寫，未匹配到解析器的完整引述或主題定位條件，故仍計為 unparsed。NVIDIA H-sale-4 第 3 次也明寫判定，但引用刪除了原文起首的「一、」，標題亦省略部分風險主題名稱，無法匹配完整定位字串。這些是本次觀察到的定位限制，不人工補判。Gemini 已確認的解析限制：H-lease-5 第一次及 H-sale-4 第三次採表格內複合判定標記，解析器未識別。兩模型 P-work-1 的未解析回覆都有兩個不同規則主題共用相同完整引述，解析時將不同主題的判定一起匹配，形成 conflict；不能直接把 conflict 當作模型在同一回覆中對同一主題自相矛盾。NVIDIA 該條原生向量為 unparsed／unparsed／low，附前兩次各主題標題原文供判讀，未人工補分。H-sale-4 的向量為 risk／low／unparsed，雖已有兩次可解析結果不同，原生最終仍歸 unparsed，並未改列 unstable。

## 含一般規則的系統摘要

本表涵蓋 85 條，送模型 46 條、規則直接判定 39 條。分母使用每個資料集的全部參考標籤，未解析／不一致另列；避免因排除未決案例而把正確率放大。

| 模型 | 資料集 | 偵測風險／全部風險標籤 | 誤報／全部正常標籤 | 未決風險／未決正常 |
| --- | --- | ---: | ---: | ---: |
| gemini | 調整集 | 10／14 | 0／15 | 0／0 |
| gemini | 保留集 | 8／19 | 1／13 | 4／0 |
| gemini | 範本集 | 0／0 | 0／13 | 0／0 |
| gemini | 合法寫法集 | 0／0 | 2／11 | 0／3 |
| nvidia | 調整集 | 11／14 | 0／15 | 1／0 |
| nvidia | 保留集 | 9／19 | 2／13 | 4／2 |
| nvidia | 範本集 | 0／0 | 4／13 | 0／4 |
| nvidia | 合法寫法集 | 0／0 | 5／11 | 0／2 |

## 證據與未執行項目

- gemini：[原生摘要](system_full_2026-12-02/20261202-024009-gemini-flash-latest/summary.md)、[請求設定](system_full_2026-12-02/20261202-024009-gemini-flash-latest/run.json)。
- nvidia：[原生摘要](system_full_2026-12-02/20261202-024022-z-ai_glm-5.3-flash/summary.md)、[請求設定](system_full_2026-12-02/20261202-024022-z-ai_glm-5.3-flash/run.json)。
- [執行核對](system_full_2026-12-02/audit.json)、[逐條比較與解析診斷](system_full_2026-12-02/comparison.json)、[版本與案例清單](system_full_2026-12-02/manifest.json)。
- 本次只跑系統層全量評測；未重跑檢索、合約級 LLM 評測或 pytest，因本次沒有修改程式碼。先前解析器修正已通過 160 個測試；不當成本次重新執行結果。
- 未修改程式、規則、提示詞或測試資料；未 git commit、push 或合併。
- 評測完成後的 git rev-parse HEAD 唯讀核對卡住，已終止該查詢；改由 HEAD／分支參照檔核對版本。這不是模型生成失敗，未增加模型呼叫。最終 git status 未執行，避免重試卡住的 Git CLI；程式／資料依雜湊核對。
- 這些是既有單條款測試標籤的符合程度，不是完整法律正確性認證。調整集、保留集先前已有開發及檢視紀錄，不應宣稱為從未接觸的獨立新測試；本次也未重新標註資料。
- 原生解析器仍有格式與同引述匹配限制，會影響可計分比例；本次固定版本保留結果，未在評測中途修正或挑選重跑。
