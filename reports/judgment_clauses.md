# 判決條款評測

判決書引述的條款逐條跑規則。標註由 Claude Code 完成、使用者已審核；審核後依這批條款調整過規則，屬調整集，不是未見過的測試集。

| 指標 | 結果 |
| --- | --- |
| 風險條款被抓到（預期規則有觸發） | 12/12（100%） |
| 正常條款誤報（任一規則觸發） | 0/16（0%） |
| 正常條款只被交 LLM 判斷的規則標出（不算誤報；沒有 LLM 時列為風險） | 1 條 |
| 觸發的規則中屬於預期規則 | 14/16（88%） |
| 抓到的風險條款：法院適用條文被規則法條涵蓋 | 8/14（57%） |
| 不計分（交給 LLM 檢查或使用者決定不計） | 2 條 |

| 類型 | 風險抓到 | 正常誤報 |
| --- | --- | --- |
| labor | 3/3（100%） | 0/2（0%） |
| lease | 1/1（100%） | 0/4（0%） |
| loan | 3/3（100%） | 0/1（0%） |
| mandate | — | 0/5（0%） |
| sale | 4/4（100%） | 0/1（0%） |
| work | 1/1（100%） | 0/3（0%） |

## 逐條結果

觸發規則後面有 * 的只負責標出用詞，由 LLM 依上下文判斷；正常條款只被這類規則標出時記為「標出交 LLM」，不算誤報。沒有 LLM 時，產品照規則把它們列為風險。

| 條款 | 標註 | 結果 | 預期規則 | 觸發規則 | 法院條文（規則涵蓋） |
| --- | --- | --- | --- | --- | --- |
| lease_01 | normal | 正常 | — | — | — |
| lease_02 | normal | 正常 | — | — | — |
| lease_03 | normal | 正常 | — | — | 民法§98 |
| lease_04 | risk | 抓到 | lease_medium_deposit_landlord_discretion | lease_medium_deposit_landlord_discretion | 民法§432、民法§438 |
| lease_05 | normal | 正常 | — | — | — |
| labor_01 | risk | 抓到 | labor_high_resignation_penalty、labor_medium_minimum_service、shared_high_penalty | shared_high_penalty* | 勞動基準法§15-1 |
| labor_02 | normal | 正常 | — | — | — |
| labor_03 | risk | 抓到 | labor_high_resignation_penalty、labor_medium_minimum_service、shared_high_penalty | shared_high_penalty* | 勞動基準法§15-1 |
| labor_04 | normal | 標出交 LLM | — | labor_medium_confidentiality_overbroad* | 勞動基準法§9-1 |
| labor_05 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | 勞動基準法§9-1 |
| sale_01 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | 民法§250✓、民法§252✓ |
| sale_02 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | — |
| sale_03 | normal | 正常 | — | — | 民法§356、民法§359 |
| sale_04 | risk | 抓到 | sale_medium_installment_acceleration、shared_high_penalty | shared_high_penalty* | 民法§252✓ |
| sale_05 | risk | 抓到 | shared_high_interest_over_cap、shared_high_penalty | shared_high_interest_over_cap、shared_high_penalty* | 民法§250✓、民法§252✓ |
| work_01 | normal | 正常 | — | — | 民法§263、民法§511 |
| work_02 | risk | 不計分 | work_high_pay_when_paid | — | 民法§101、民法§490 |
| work_03 | normal | 正常 | — | — | 民法§493 |
| work_04 | normal | 正常 | — | — | — |
| work_05 | risk | 抓到 | shared_high_liability_fully_excluded | shared_high_liability_fully_excluded、shared_high_penalty* | — |
| mandate_01 | normal | 正常 | — | — | 民法§548、民法§549 |
| mandate_02 | normal | 正常 | — | — | 民法§548 |
| mandate_03 | normal | 正常 | — | — | 民法§547 |
| mandate_04 | normal | 正常 | — | — | — |
| mandate_05 | normal | 正常 | — | — | — |
| loan_01 | risk | 不計分 | — | — | 民法§205、民法§206 |
| loan_02 | normal | 正常 | — | — | — |
| loan_03 | risk | 抓到 | loan_high_interest_deducted_upfront、shared_high_interest_over_cap | loan_high_interest_deducted_upfront、shared_high_interest_over_cap | 民法§205✓、民法§474✓ |
| loan_04 | risk | 抓到 | loan_high_interest_deducted_upfront、shared_high_interest_over_cap | shared_high_interest_over_cap | 民法§205✓、民法§206 |
| loan_05 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | — |
