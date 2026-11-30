# 題庫合約評測

整份合約跑該類型的規則，逐條計分已標註的條款。只出現在條次標題的字眼不計。2026-11-27 第一次計分後依結果調整過規則，屬調整集。

| 分組 | 風險條款被抓到 | 正常條款誤報 |
| --- | --- | --- |
| 全部 | 39/39 | 0/31 |
| 來源:Antigravity 自寫 | 18/18 | 0/6 |
| 來源:種子 | 19/19 | 0/15 |
| 來源:額外句子 | 2/2 | 0/10 |
| 類別:direct | 15/15 | 0/7 |
| 類別:multi | 8/8 | 0/10 |
| 類別:single | 9/9 | 0/8 |
| 類別:stress | 7/7 | 0/6 |
| 類型:labor | 10/10 | 0/6 |
| 類型:lease | 7/7 | 0/12 |
| 類型:loan | 8/8 | 0/5 |
| 類型:mandate | 2/2 | 0/3 |
| 類型:sale | 5/5 | 0/3 |
| 類型:work | 7/7 | 0/2 |

未標註文字中的規則觸發（視為誤報）：0 處

違約金、賠償、沒收、遲延利息等規則（llm_review）只負責標出、由 LLM 判斷，不算誤報；沒有 LLM 時照規則列為風險。被它們標出的：正常條款 0 條、未標註文字 10 處。

## 整份合約的等級（沒有標註預期等級，只列出）

| 合約 | 類別 | 標為風險的條款 | 程式判定 | 「缺少某約定」規則（不計分） |
| --- | --- | --- | --- | --- |
| loan_s_L1 | single | 1 | 中風險 | loan_medium_missing_repayment_date |
| loan_s_L2 | single | 1 | 中風險 | — |
| loan_s_L3 | single | 1 | 中風險 | — |
| loan_s_L4 | single | 1 | 中風險 | — |
| loan_s_L5 | single | 0 | 中風險 | loan_medium_missing_repayment_date |
| lease_s_R1 | single | 1 | 中風險 | lease_medium_missing_inventory |
| lease_s_R2 | single | 0 | 低風險 | — |
| lease_s_R3 | single | 1 | 中風險 | — |
| sale_s_S1 | single | 1 | 中風險 | sale_medium_missing_delivery_date |
| sale_s_S2 | single | 1 | 中風險 | — |
| sale_s_S3 | single | 0 | 低風險 | — |
| mandate_s_M2 | single | 0 | 中風險 | mandate_medium_missing_scope |
| labor_s_B1 | single | 1 | 中風險 | — |
| loan_m_1 | multi | 2 | 中風險 | — |
| loan_m_2 | multi | 2 | 中風險 | — |
| lease_m_1 | multi | 1 | 中風險 | — |
| lease_m_2 | multi | 0 | 中風險 | lease_medium_missing_deposit_return、lease_medium_missing_inventory |
| sale_m_1 | multi | 2 | 中風險 | — |
| sale_m_2 | multi | 1 | 中風險 | sale_medium_missing_delivery_date |
| mandate_d_1 | direct | 2 | 高風險 | mandate_medium_missing_report_duty |
| mandate_d_2 | direct | 0 | 中風險 | mandate_medium_missing_scope |
| labor_d_1 | direct | 2 | 中風險 | — |
| labor_d_2 | direct | 2 | 中風險 | — |
| labor_d_3 | direct | 2 | 中風險 | — |
| labor_d_4 | direct | 0 | 低風險 | — |
| work_d_1 | direct | 2 | 高風險 | work_medium_missing_ip_ownership |
| work_d_2 | direct | 2 | 中風險 | work_medium_missing_completion_date、work_medium_missing_ip_ownership |
| work_d_3 | direct | 3 | 中風險 | work_medium_missing_ip_ownership |
| work_d_4 | direct | 0 | 中風險 | work_medium_missing_completion_date、work_medium_missing_ip_ownership |
| lease_x_1 | stress | 4 | 中風險 | — |
| labor_x_1 | stress | 3 | 中風險 | — |
