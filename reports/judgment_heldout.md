# 判決條款評測（保留測試集）

判決書引述的條款逐條跑規則。這批原是保留的測試集：標註由 Claude Code 擬、使用者審核確認後才第一次跑規則，預期規則也在跑規則前依規則主題指定（2026-11-30，第一次：風險抓到 10/19、正常誤報 1/12）。第一次計分後，使用者改了 4 條標註，並決定違約金、賠償、沒收、遲延利息類條款改由 LLM 判斷，規則跟著改；所以這份分數已不是規則在未見過資料上的表現。

| 指標 | 結果 |
| --- | --- |
| 風險條款被抓到（預期規則有觸發） | 10/16（62%） |
| 正常條款誤報（任一規則觸發） | 0/12（0%） |
| 正常條款只被交 LLM 判斷的規則標出（不算誤報；沒有 LLM 時列為風險） | 3 條 |
| 觸發的規則中屬於預期規則 | 10/14（71%） |
| 抓到的風險條款：法院適用條文被規則法條涵蓋 | — |
| 不計分（交給 LLM 檢查或使用者決定不計） | 4 條 |

| 類型 | 風險抓到 | 正常誤報 |
| --- | --- | --- |
| labor | 1/3（33%） | — |
| lease | 2/3（67%） | 0/3（0%） |
| loan | 1/1（100%） | 0/1（0%） |
| mandate | 1/3（33%） | 0/1（0%） |
| sale | 3/3（100%） | 0/2（0%） |
| work | 2/3（67%） | 0/5（0%） |

## 逐條結果

觸發規則後面有 * 的只負責標出用詞，由 LLM 依上下文判斷；正常條款只被這類規則標出時記為「標出交 LLM」，不算誤報。沒有 LLM 時，產品照規則把它們列為風險。

| 條款 | 標註 | 結果 | 預期規則 | 觸發規則 | 法院條文（規則涵蓋） |
| --- | --- | --- | --- | --- | --- |
| H-lease-1 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | — |
| H-lease-2 | normal | 標出交 LLM | — | shared_high_penalty* | — |
| H-lease-3 | normal | 正常 | — | — | — |
| H-lease-4 | normal | 不計分 | — | shared_high_penalty* | — |
| H-lease-5 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | — |
| H-lease-6 | normal | 正常 | — | — | — |
| H-lease-7 | risk | 漏抓 | lease_medium_deposit_landlord_discretion | — | — |
| H-labor-1 | risk | 抓到 | labor_high_resignation_penalty、labor_medium_minimum_service、shared_high_penalty | shared_high_penalty* | — |
| H-labor-2 | risk | 漏抓 | labor_medium_overtime_preapproval_only | — | — |
| H-labor-3 | risk | 漏抓 | labor_medium_bonus_revocable | — | — |
| H-work-1 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | — |
| H-work-2 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | — |
| H-work-3 | normal | 正常 | — | — | — |
| H-work-4 | normal | 正常 | — | — | — |
| H-work-5 | normal | 正常 | — | — | — |
| H-work-6 | risk | 漏抓 | — | — | — |
| H-work-7 | normal | 標出交 LLM | — | shared_high_penalty* | — |
| H-work-8 | risk | 不計分 | — | shared_high_penalty* | — |
| H-work-9 | normal | 標出交 LLM | — | shared_high_penalty* | — |
| H-sale-1 | normal | 正常 | — | — | — |
| H-sale-2 | risk | 不計分 | — | shared_high_penalty* | — |
| H-sale-3 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | — |
| H-sale-4 | risk | 抓到 | sale_high_deposit_forfeited、shared_high_penalty | shared_high_penalty* | — |
| H-sale-5 | risk | 不計分 | — | shared_high_penalty* | — |
| H-sale-6 | risk | 抓到 | shared_high_penalty | shared_high_penalty* | — |
| H-sale-7 | normal | 正常 | — | — | — |
| H-loan-1 | risk | 抓到 | shared_high_penalty | shared_high_interest_over_cap、shared_high_penalty* | — |
| H-loan-2 | normal | 正常 | — | — | — |
| H-mandate-1 | risk | 漏抓 | mandate_high_full_fee_on_termination | — | — |
| H-mandate-2 | risk | 漏抓 | — | — | — |
| H-mandate-3 | risk | 抓到 | mandate_high_full_fee_on_termination、shared_high_penalty | shared_high_penalty* | — |
| H-mandate-4 | normal | 正常 | — | — | — |

## 漏抓與誤報的條款

- **H-lease-7** 漏抓（使用者審核：風險）：承租人退租點交時，需將房間清潔度回復成入住時的狀態，否則出租人得自保證金逕行扣除清潔費。
- **H-labor-2** 漏抓（使用者審核：風險（加班自 19:01 起算））：員工若有加班之必要，應事先提出申請，且應經主管核准後，於申請期間內加班；此外，加班時間則約定自19:01開始。
- **H-labor-3** 漏抓（離職即放棄激勵金；最接近的規則是獎金得單方取消）：員工於離職時即放棄激勵金之請求。
- **H-work-6** 漏抓（契約結束後的競業限制；沒有適用於承攬的對應規則，預期會漏抓）：非經甲方同意，乙方於合約終止、屆滿或解除後一年內不得再演出其他虛擬網紅。
- **H-mandate-1** 漏抓（使用者審核：風險）：受託人有下列情形之一者，應一次全部給付本條上述第一款所約定之服務報酬：（一）委託期間內，委託人將本契約不動產標的物出售或另行委託第三者仲介者。
- **H-mandate-2** 漏抓（雙方代理；沒有對應規則，預期會漏抓）：…同意以下列條件委託…仲介銷售，並同意受託人得同時接受買方之委託。
