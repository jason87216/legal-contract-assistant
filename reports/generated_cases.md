# 產生案例檢查（110 筆）

規則曾依這批案例調整，這是回歸檢查，不是準確率。

違約金、賠償、沒收、遲延利息等規則（llm_review）只負責標出、由 LLM 判斷，在正常與相近案例上的命中不算誤報；沒有 LLM 時照規則列為風險。被它們標出的：正常 10 筆、相近 16 筆。

| 類型 | 正常無誤報 | 風險命中 | 相近不誤報 | 混淆分類正確 |
| --- | --- | --- | --- | --- |
| loan | 4/4 | 21/21 | 7/7 | — |
| mandate | 4/4 | 24/24 | 8/8 | 0/3 |
| work | 4/4 | 24/24 | 8/8 | 0/3 |

| 規則 | 風險命中 | 相近不誤報 |
| --- | --- | --- |
| `loan_high_compound_interest` | 3/3 | 1/1 |
| `loan_high_interest_deducted_upfront` | 3/3 | 1/1 |
| `loan_high_lender_unilateral_rate` | 3/3 | 1/1 |
| `loan_medium_early_repayment_barred` | 3/3 | 1/1 |
| `loan_medium_guarantor_waives_rights` | 3/3 | 1/1 |
| `loan_medium_missing_interest_rate` | 3/3 | 1/1 |
| `loan_medium_missing_repayment_date` | 3/3 | 1/1 |
| `mandate_high_full_fee_on_termination` | 3/3 | 1/1 |
| `mandate_high_prepaid_fee_non_refundable` | 3/3 | 1/1 |
| `mandate_medium_expenses_on_agent` | 3/3 | 1/1 |
| `mandate_medium_free_subdelegation` | 3/3 | 1/1 |
| `mandate_medium_missing_report_duty` | 3/3 | 1/1 |
| `mandate_medium_missing_scope` | 3/3 | 1/1 |
| `mandate_medium_overbroad_authority` | 3/3 | 1/1 |
| `mandate_medium_termination_barred` | 3/3 | 1/1 |
| `work_high_defect_liability_excluded` | 3/3 | 1/1 |
| `work_high_pay_when_paid` | 3/3 | 1/1 |
| `work_high_termination_without_compensation` | 3/3 | 1/1 |
| `work_medium_acceptance_at_owner_discretion` | 3/3 | 1/1 |
| `work_medium_missing_completion_date` | 3/3 | 1/1 |
| `work_medium_missing_ip_ownership` | 3/3 | 1/1 |
| `work_medium_unilateral_change_no_price` | 3/3 | 1/1 |
| `work_medium_warranty_period_short` | 3/3 | 1/1 |

## 混淆案例分類錯誤

- confusable_work_1（標題與用語寫作「委託設計網站服務」，但實質約定交付具體網站成品、依規格驗收及一年瑕疵保固，屬於承攬）：分類成 sale
- confusable_work_2（以「顧問式內容企劃委託」為名，但實質約定完成二十篇文案與十張圖檔之定額成果交付與驗收，屬於承攬）：分類成 sale
- confusable_work_3（表面使用「委託技術支援與系統導入」及分期請款，實質要求完成客製API串接成果並負瑕疵擔保，屬於承攬）：分類成 sale
- confusable_mandate_1（名為「經營優化專案顧問合約」且提及產出月報，實質為按月提供專業諮詢勞務、不保證營業績效結果，屬於委任）：分類成 sale
- confusable_mandate_2（標題寫「數位廣告投放專案合約」，但核心為代操帳戶事務處理且明確不保證轉換率或銷售成果，屬於委任）：分類成 unknown
- confusable_mandate_3（標題像「土地開發評估專案包案」，實質為代理甲方進行調查、接洽及行政送件事務而不以成交為報酬條件，屬於委任）：分類成 lease
