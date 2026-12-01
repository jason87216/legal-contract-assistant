# 規則與 LLM 分工逐條分析（2026-12-01）

來源：Antigravity（Gemini 4 Neon High）提出、Claude Code 查證。原文照錄，只移除本機檔案連結；方括號內是原本的檔案或行號。文中「合法例」都是推論，未實跑。Claude Code 實跑查證的結果與實際採納的範圍，見 `docs/EVALUATION_PLAN.md`「規則與 LLM 的分工」。

### 總體立場檢驗

**核心結論：部分同意使用者立場，但反對大幅全面改交 LLM。**

- **同意的部分**：現行 98 條規則中只有 4 條（`4.1%`）標 `llm_review: true`，其餘 94 條命中即定罪、LLM 不得推翻（[src/legal_contract_assistant/llm.py:28]），**一般規則比例確實過高**。逐條核對 [src/legal_contract_assistant/data/review_rules_seed.json] 全部 87 條 `match` 規則後，有 **44 條（連同現行 4 條共 48 條，占 55.2%）** 在實務上存在完全合法的常見寫法，且多條規則的 `basis_note` 本身就已承認「需看上下文／合法特約屬誤報」（例如 `labor_medium_minimum_service` 的 [basis_note:1210] 甚至直寫「合理與否交由 LLM 判斷」，卻未開 `llm_review: true`）。
- **不同意的部分**：
  1. **30 條（34.5%）必須留規則**：屬強行法禁令（禁孕、扣證件、禁申訴、免職災、預免故意／重大過失、不得酌減違約金等）或具明確法定數字上限（利率 >16%、押金 >2 個月、競業 >2 年），交給 LLM 只會增加漏判與波動。
  2. **9 條（10.3%）應「規則加門檻」而非交 LLM**：法律或官方範本已有客觀門檻（分期 1/5、遲付租金 2 個月、遺留物催告、承攬保固 1 年／5 年、複利 1 年且催告、房貸綁約 ≤3 年／利率 12%、保證人僅拋棄先訴抗辯等），補條件比交 LLM 更準且零成本。
  3. **不建議一次把 `llm_review` 從 4 擴到 48**：在現行 `NoopLLMProvider` 計分方式、違約金導向的提示詞（[llm.py:669-678]）與評測集結構下，一次全面放寬會嚴重破壞無 LLM 模式體驗、稀釋規則回歸防線，且缺乏對應主題的系統層評測樣本。建議**分批推進**（先改 P0 的 14 條高誤報規則，並先補 `Noop` 區分顯示與通用化提示詞）。

> 說明：本任務為唯讀分析、未執行 shell 指令，下方所有「字面可能命中但其實合法」條款皆依 `review_rules_seed.json` 之 `pattern` 與 `requires` 逐字核對，統一標記為 **「推論」**。

---

### 一、87 條 `match` 規則逐條分類（[review_rules_seed.json]）

統計：**留規則 30 條｜規則加門檻 9 條｜改交 LLM 48 條（含現行已標 4 條、可新增 44 條）**，合計 87 條。

#### 1. 買賣契約（`sale`，13 條）

| rule_id（行號） | 分類 | 一句理由（改交 LLM 附字面可能命中但合法寫法與驗證狀態） |
| --- | --- | --- |
| `sale_high_buyer_rescission_barred`（[L3]） | 改交 LLM | 不辨主詞且把「禁止無故任意解約」與「排除法定解除權」混為一談。合法例（推論）：「買賣契約成立後，非因法定事由，買方不得任意解除本契約。」 |
| `sale_high_condition_not_disclosed`（[L27]） | 留規則 | 明示拒絕揭露或告知事故、泡水、火燒、里程等重大屋況／車況，高度牴觸民法 §355 II、§366。 |
| `sale_high_early_risk_transfer`（[L51]） | 留規則 | 簽約／付款起或「不論是否交付」即由買方承擔滅失風險，顯著偏離民法 §373 且實務幾無正當理由。 |
| `sale_high_seller_may_postpone_delivery`（[L71]） | 改交 LLM | 第二分支會誤抓假日順延或有上限之不可抗力展延（`basis_note:91` 亦自承）。合法例（推論）：「買方與賣方約定，交貨日遇國定假日自動順延至次一工作日。」 |
| `sale_high_substitute_goods`（[L95]） | 改交 LLM | 停產時經買方同意或提供不低於原規格同級品並許解約即屬合法（`basis_note:115`）。合法例（推論）：「原廠停產時，賣方經買方書面同意得以同級品替代交付，不同意者得無條件解約。」 |
| `sale_high_warranty_excluded`（[L119]） | 改交 LLM | 中古現況折價交易或僅免商業保固而保留法定瑕疵擔保原則有效（民法 §366、`basis_note:143`）。合法例（推論）：「本標的為中古屋現況折價買賣，除賣方故意不告知瑕疵外，免除瑕疵擔保責任。」 |
| `sale_high_deposit_forfeited`（[L147]） | 改交 LLM（現行已標） | 民法 §249 定金沒收合法，風險取決於定金比例與是否對等加倍返還。合法例（推論）：「買賣總價一千萬元，付定金五十萬元；買方違約賣方得沒收定金，賣方違約應加倍返還。」 |
| `sale_medium_acceptance_period_short`（[L164]） | 改交 LLM | 依標的性質而定，生鮮或簡單現貨當日點收外觀數量合於民法 §356（`basis_note:176`）。合法例（推論）：「本買賣標的為生鮮蔬果，買方應於送達當日完成外觀與數量點收，隱蔽瑕疵仍依民法辦理。」 |
| `sale_medium_buyer_bears_repairs`（[L180]） | 改交 LLM | 規則不辨保固期內外或是否可歸責於買方（`basis_note:200`）。合法例（推論）：「一年保固期滿後或因買方不當操作致故障者，買方應自行送修並負擔費用。」 |
| `sale_medium_cooling_off_excluded`（[L204]） | 改交 LLM | 消保法 §19 僅限通訊／訪問消費交易，客製化、易腐商品與 B2B 均可合法排除（`basis_note:216`）。合法例（推論）：「本買賣標的為依買方指定尺寸客製化之家具，依合理例外準則不適用七日鑑賞期。」 |
| `sale_medium_full_payment_before_delivery`（[L220]） | 改交 LLM | 先付款後出貨屬網購與小額現貨常態，風險取決於金額、交期與履約保障（`basis_note:236`）。合法例（推論）：「買方下單匯款，賣方收到全部貨款後即安排出貨，並提供七日鑑賞期及保固。」 |
| `sale_medium_installment_acceleration`（[L240]） | 規則加門檻 | 民法 §389 有明確「五分之一（20%）」法定門檻，規則應補排除已載明五分之一門檻或總期數 ≤5 期情形。 |
| `sale_medium_vague_delivery_time`（[L280]） | 規則加門檻 | 應補排除同句已有「最遲／不得晚於」確定期限或框架買賣「依各次採購訂單約定」之明確條件。 |

#### 2. 租賃契約（`lease`，18 條）

| rule_id（行號） | 分類 | 一句理由（改交 LLM 附字面可能命中但合法寫法與驗證狀態） |
| --- | --- | --- |
| `lease_high_deposit_forfeit`（[L304]） | 改交 LLM（現行已標） | 抵充欠租或合理違約金後無餘額與一律沒收不同，須依上下文判斷。合法例（推論）：「承租人未提前通知解約致違約金（上限一個月）及欠租抵充押金無餘額者，該押金不予退還。」 |
| `lease_high_deposit_over_cap`（[L325]） | 留規則 | 租賃條例 §7 I 與土地法 §99 有明確二個月法定上限；現行 2.5 個月小數與否定句漏／誤報屬程式修補（[EVALUATION_PLAN.md:300]）。 |
| `lease_high_landlord_entry_any_time`（[L345]） | 留規則 | 出租人未經通知同意隨時入屋嚴重侵害居住安寧與使用收益權（民法 §423）；僅須微調排除緊急危難搶修。 |
| `lease_high_landlord_rent_adjustment`（[L365]） | 改交 LLM | 商用長約依 CPI／固定上限調租或續約調整均屬合法常態，須區分租期內單方任意漲租。合法例（推論）：「本五年期商辦租約自第三年起，出租人得依主計總處物價指數年增率（上限3%）調整租金。」 |
| `lease_high_landlord_terminate_at_will`（[L385]） | 留規則 | 住宅出租人提前終止受租賃條例 §10 嚴格列舉與預告期拘束，隨時／無預告收回幾乎必然違法。 |
| `lease_high_repair_request_barred`（[L409]） | 留規則 | 剝奪承租人催告修繕與減租權直接牴觸民法 §430、§435 與租賃條例 §8（僅可補排除「可歸責承租人所致」）。 |
| `lease_high_repairs_all_on_tenant`（[L433]） | 留規則 | 將「所有／一切／不論原因」修繕全嫁承租人，在住宅租賃違法、在商租亦為重大風險提示，宜保留確定警示。 |
| `lease_high_sublease_without_consent`（[L453]） | 留規則 | `requires` 已限住宅用語，明示住宅轉租無須出租人書面同意直接違反租賃條例 §9 強制規定。 |
| `lease_high_tenant_termination_barred`（[L469]） | 改交 LLM | 定期租約依法本無任意提前終止權，官方範本亦容許勾選「不得提前終止」（`basis_note:485`）。合法例（推論）：「本租約為定期租賃，除租賃條例第11條法定事由外，承租人租期屆滿前不得提前終止租約。」 |
| `lease_high_terminate_for_short_rent_arrears`（[L489]） | 規則加門檻 | 民法 §440 II「二個月」是明確數字門檻，應補換算日數 `<60 日`、排除「欠租達二個月後催告 N 日」並限房屋租賃。 |
| `lease_medium_deposit_landlord_discretion`（[L513]） | 改交 LLM | 租賃條例 §7 II 本許押金抵充欠債，是否不當取決於有無限定欠租／憑證及點交程序。合法例（推論）：「退租點交確認有欠租或可歸責承租人之損害並附修繕收據者，出租人得逕自押金扣抵，餘額無息返還。」 |
| `lease_medium_landlord_entry_discretion`（[L529]） | 改交 LLM | 民法 §429 II 許保存必要行為，有事前通知與同意即屬合法（`basis_note:545`）。合法例（推論）：「出租人為保存租賃房屋必要時得進入檢查，惟應於三日前書面通知並經承租人同意。」 |
| `lease_medium_left_property_disposal`（[L549]） | 規則加門檻 | 租賃條例 §12 II 要件明確為「定相當期限催告」，現行未排除同句已載明「催告」程序者（`basis_note:561`），可直接加條件。 |
| `lease_medium_no_inventory`（[L621]） | 改交 LLM | 空屋、素地或毛胚屋無附屬設備，採現況拍照點交而不列設備清單屬正常。合法例（推論）：「本租賃標的為無附傢俱之空屋，不另製作設備清單，交屋屋況以現場為準並共同拍照存證。」 |
| `lease_medium_taxes_on_tenant`（[L641]） | 改交 LLM | 民法 §427 為任意規定，住宅租賃不得轉嫁稅負，但商辦未稅價轉由承租人負擔稅捐屬常見議價條件。合法例（推論）：「本商業辦公室租約之租金為未稅優惠價，因營業使用依法須扣繳之租賃所得稅由承租人負擔。」 |
| `lease_medium_repair_by_later_agreement`（[L657]） | 改交 LLM | 須看主約是否已劃分一般修繕責任，僅就不可抗力等例外約定雙方協議屬合理。合法例（推論）：「結構與自然耗損由出租人修繕，人為損壞由承租人修繕；不可抗力致特殊修繕由雙方協議分攤。」 |
| `lease_medium_fees_set_by_landlord`（[L677]） | 改交 LLM | 分租套房依分表與台電費率由房東結算附帳單完全合法（`basis_note:693` 稱須看計價方式）。合法例（推論）：「本套房電費依獨立分表度數及台電當期平均費率，每兩個月由房東結算並檢附帳單影本通知房客。」 |
| `lease_medium_left_property_by_later_agreement`（[L697]） | 改交 LLM | 租賃條例 §12 II 許另約且有法定兜底，保留退租協商留用或折價空間未必不利。合法例（推論）：「租期屆滿後承租人所留固定裝潢或遺留物，得由雙方協議折價留用。」 |

#### 3. 勞動契約（`labor`，27 條）

| rule_id（行號） | 分類 | 一句理由（改交 LLM 附字面可能命中但合法寫法與驗證狀態） |
| --- | --- | --- |
| `labor_high_complaint_barred`（[L713]） | 留規則 | 限制勞工申訴、檢舉或提告直接違反勞基法 §74，無合法空間。 |
| `labor_high_deposit_or_documents_held`（[L733]） | 留規則 | 收保證金或扣留身分證件等直接違反就業服務法 §5 II 強制禁止規定。 |
| `labor_high_disguised_contracting`（[L749]） | 改交 LLM | 從屬性須看實質管控，`requires` 不辨否定詞，正當外包駐點約也會誤中。合法例（推論）：「雙方為承攬關係，乙方駐點人員僅須遵守廠區門禁出勤與安全工作規則，不受甲方指揮監督。」 |
| `labor_high_exempt_hours_claim`（[L773]） | 改交 LLM | 經公告且報核備之勞基法 §84-1 責任制契約合法（`basis_note:793`）。合法例（推論）：「本勞動契約職務屬勞動部公告之勞基法第84條之1保全業責任制工作者，雙方另以書面約定並報主管機關核備。」 |
| `labor_high_marriage_pregnancy_termination`（[L797]） | 留規則 | 禁婚／禁孕條款直接違反性別平等工作法 §11，絕對無效。 |
| `labor_high_no_attendance`（[L813]） | 留規則 | 明示不製作或不保存出勤紀錄直接違反勞基法 §30 V（且已避開「無須打卡」）。 |
| `labor_high_no_pay_detail`（[L829]） | 留規則 | 明示不提供或禁止要求工資計算明細直接違反勞基法 §23 I，正則亦已緊縮不誤抓電子薪資單。 |
| `labor_high_no_social_insurance`（[L845]） | 留規則 | 雇主拒辦勞健保、職災或勞退屬重大強行法違反（建議微調把通用「保險」縮限為法定社會保險以避商保誤報）。 |
| `labor_high_noncompete_unlawful`（[L897]） | 留規則 | 勞基法 §9-1 明定離職後競業不得逾 2 年且須補償，屬明確法定數字與強制要件（可再補抓 >24 個月／終身）。 |
| `labor_high_occupational_injury_waived`（[L921]） | 留規則 | 免除雇主勞基法 §59 職災無過失補償責任直接違法無效。 |
| `labor_high_overtime_included_in_wage`（[L937]） | 改交 LLM | 實務承認定額加班費若明定底薪與涵蓋時數、超時另計且不低於法定標準即有效（`basis_note:953`）。合法例（推論）：「勞工月薪六萬元已包含固定加班費一萬元（對應每月前20小時平日加班），超過時數另依法補足且不低於勞基法標準。」 |
| `labor_high_resignation_penalty`（[L957]） | 改交 LLM（現行已標） | 具合法最低服務年限培訓／補償基礎且按比例返還者有效（勞基法 §15-1）。合法例（推論）：「雇主出資三十萬元送勞工海外認證培訓並約定最低服務二年，無正當理由提前離職者按未滿期間比例返還訓練費作為違約金。」 |
| `labor_high_unpaid_probation`（[L982]） | 留規則 | 試用期仍屬勞動關係，不給工資直接違反勞基法 §21、§22。 |
| `labor_high_unused_leave_no_pay`（[L1002]） | 留規則 | 未休特休不折現或不給薪直接違反勞基法 §38 IV（可微調排除同句「已依法折發工資後歸零」）。 |
| `labor_high_wage_deduction`（[L1018]） | 改交 LLM | 依法代扣勞健保稅款與請事假／曠職按比例不給薪皆合法，但目前全部命中（建議拆出 §26 預扣抵充違約金留規則）。合法例（推論）：「勞工請事假或曠職時，雇主得依未出勤時數比例扣減工資，並依法代扣勞健保自付額及所得稅。」 |
| `labor_medium_annual_leave_by_employer`（[L1038]） | 留規則 | 特休依法應由勞工排定（勞基法 §38 II），由雇主排定／指定直接違法。 |
| `labor_medium_attendance_by_supervisor`（[L1054]） | 改交 LLM | 禁止調閱出勤紀錄違法（宜拆分留規則），但「加班時數由主管核定」配合刷卡紀錄屬正常簽核流程。合法例（推論）：「勞工延長工時應填報申請單，加班時數由主管核定並以實際刷卡出勤紀錄核實給付加班費。」 |
| `labor_medium_bonus_revocable`（[L1070]） | 改交 LLM | 恩惠性、非經常性獎金雇主具裁量權，須區分是否屬勞基法 §2 工資（`basis_note:1086`）。合法例（推論）：「年終獎金屬非經常性恩惠給與，雇主得視盈餘調整或不發，不影響固定工資。」 |
| `labor_medium_broad_transfer`（[L1090]） | 改交 LLM | 跨縣市或關係企業調動只要符合勞基法 §10-1 五原則及配套補助即合法（`basis_note:1102`）。合法例（推論）：「雇主因經營必要，得依勞基法第10條之1五原則調派勞工至外縣市分公司，並提供住宿交通補助。」 |
| `labor_medium_confidentiality_overbroad`（[L1106]） | 改交 LLM | 第三分支連完全合法之「離職後保守營業秘密」皆誤報，須依範圍與期間判斷（`basis_note:1122`）。合法例（推論）：「勞工於離職後二年內應保守雇主已標示機密之營業秘密，公開資訊與個人專業知識不在此限。」 |
| `labor_medium_dismissal_at_will`（[L1126]） | 改交 LLM | 僅排除出現「第12條」字樣，實務直接列舉曠工三日、重大侮辱等法定懲戒事由會誤報（`basis_note:1146`）。合法例（推論）：「勞工無正當理由連續曠工三日或對雇主實施重大侮辱者，雇主得不經預告終止勞動契約。」 |
| `labor_medium_guarantor_joint_liability`（[L1150]） | 留規則 | 人事保證依法具補充性（民法 §756-2），勞動契約約定連帶保證幾乎必然違法或顯失公平。 |
| `labor_medium_ip_beyond_duty`（[L1170]） | 留規則 | 非職務發明與離職後創作歸雇主直接違反專利法 §8、§9（強制無效）。 |
| `labor_medium_minimum_service`（[L1198]） | 改交 LLM | `basis_note:1210` 已明言「合理與否交由 LLM 判斷」，有專業培訓／合理補償即合法（勞基法 §15-1）。合法例（推論）：「雇主全額出資六十萬元安排勞工赴德國原廠認證培訓，依勞基法第15條之1約定最低服務年限二年。」 |
| `labor_medium_overtime_preapproval_only`（[L1214]） | 改交 LLM | 加班事前申請制本身合法（`basis_note:1230`），風險取決於是否封殺緊急補報與雇主受領勞務。合法例（推論）：「勞工加班採申請制，未經核准原則不予認定加班；但緊急業務事後補報且雇主受領勞務者仍依法給薪。」 |
| `labor_medium_rules_by_later_notice`（[L1234]） | 改交 LLM | 勞基法 §70 許雇主公告工作規則，且「另行公告」連員工福利辦法皆會命中（`basis_note:1254`）。合法例（推論）：「本勞動契約未盡之員工福利與年度旅遊補助辦法，依雇主另行公告辦理，勞動條件不低於勞基法。」 |
| `labor_medium_unlimited_duties`（[L1258]） | 留規則 | 已避開一般「其他主管交辦事項」，僅抓「一切／所有／任何」與「不以職務說明為限」之過度概括條款。 |

#### 4. 承攬契約（`work`，9 條）

| rule_id（行號） | 分類 | 一句理由（改交 LLM 附字面可能命中但合法寫法與驗證狀態） |
| --- | --- | --- |
| `work_high_defect_liability_excluded`（[L1274]） | 改交 LLM | 連民法 §496 法定免責（定作人供料或指示所致瑕疵）及定作人擅改程式碼免保固都會誤報。合法例（推論）：「依民法第496條，瑕疵係因定作人供給材料性質或指示而生者，承攬人不負瑕疵擔保責任。」 |
| `work_medium_warranty_period_short`（[L1298]） | 規則加門檻 | 民法 §498、§499、§501 有明確 1 年／建築物 5 年禁止減短門檻，現行未換算月數（如 18 個月誤報、建築 2 年漏抓）。 |
| `work_high_termination_without_compensation`（[L1322]） | 改交 LLM | 未區分民法 §511 任意終止與「因承攬人違約終止」，後者無須賠償承攬人完全合法。合法例（推論）：「因可歸責於承攬人之事由致逾期完工逾三十日經催告仍未完成，定作人得終止本契約，且無須對承攬人負賠償責任。」 |
| `work_medium_acceptance_at_owner_discretion`（[L1342]） | 留規則 | 以定作人「主觀認定／全權決定／不可爭議」作驗收標準本質即欠客觀性（僅可微調排除「依規格書認定」）。 |
| `work_high_pay_when_paid`（[L1362]） | 改交 LLM | 分包工程於業主撥款後付款若設有最長付款期限上限（非無上限停止條件）實務常見且合理（`basis_note:1374`）。合法例（推論）：「本承攬工程各期款項，甲方於業主撥款後七日內支付乙方，惟最遲不得逾完工驗收合格後六十日。」 |
| `work_medium_unilateral_change_no_price`（[L1378]） | 改交 LLM | 總價承攬 ±5% 數量誤差不調價，或承攬人未經同意擅自追加自行吸收，均為工程常態。合法例（推論）：「本總價承攬工程實作數量微幅調整在5%以內者總價維持不變，超過5%部分雙方另行議價。」 |
| `work_medium_price_adjustment_barred`（[L1398]） | 改交 LLM | 短工期或小額工程不隨物價指數調價完全合理（如 `H-work-3` 公共工程範本條款經使用者標為正常）。合法例（推論）：「本室內裝修承攬工程工期僅二個月，施工期間一般物價波動不予調整工程款，重大情事變更仍依民法辦理。」 |
| `work_medium_warranty_period_overlong`（[L1418]） | 改交 LLM | 民法 §501 許加長保固，建築結構體保固 15 年屬內政部預售屋範本標準，須看工程標的性質。合法例（推論）：「本新建建築承攬工程之主要結構體保固期間為15年，一般機電設備保固期間為1年。」 |
| `work_high_owner_fault_shifted`（[L1442]） | 留規則 | 約定不論定作人有無過失／指示不當均全由承攬人負責，直接牴觸民法 §189 但書與 §222。 |

#### 5. 委任契約（`mandate`，6 條）

| rule_id（行號） | 分類 | 一句理由（改交 LLM 附字面可能命中但合法寫法與驗證狀態） |
| --- | --- | --- |
| `mandate_medium_termination_barred`（[L1502]） | 改交 LLM | 限制有償委任終止之效力學說實務有爭議（`basis_note:1514`），且附預告／交接程序之限制屬合理。合法例（推論）：「為避免損害委任事務進行，任一方未於三十日前書面通知並辦理交接前，不得任意終止契約。」 |
| `mandate_high_full_fee_on_termination`（[L1518]） | 留規則 | 提前終止仍須付未履行部分全額報酬明顯違反民法 §548 II（且 `H-mandate-1`、`H-mandate-3` 皆為典型風險）。 |
| `mandate_high_prepaid_fee_non_refundable`（[L1538]） | 改交 LLM | 未區分「全部預收款不退」與「僅就已完成階段費用或已代墊規費不退」（後者合於民法 §548 II）。合法例（推論）：「委任人提前終止者，受任人應按比例退還未執行月份顧問費，惟已執行月份顧問費及已代墊規費不予退還。」 |
| `mandate_medium_overbroad_authority`（[L1558]） | 改交 LLM | 民法 §534 承認概括委任，若已特定標的事務且排除重大處分即完全合法。合法例（推論）：「委任人就本案商標註冊申請全權委任受任人辦理行政程序，惟和解、拋棄及讓與須另經書面特別授權。」 |
| `mandate_medium_free_subdelegation`（[L1578]） | 改交 LLM | 民法 §537 許經同意或依習慣複委任，事務所指派所內人員協辦並負同一責任屬行業常態。合法例（推論）：「本委任事務由受任人（律師事務所）得指派所內其他受僱律師協辦，受任人就其行為負同一責任。」 |
| `mandate_medium_expenses_on_agent`（[L1598]） | 改交 LLM | 民法 §545、§546 為任意規定，顧問包乾價含小額交通郵費屬常見商業條件（`basis_note:1614`）。合法例（推論）：「本委任專案包乾顧問費二十萬元已含大台北地區一般交通費及郵寄費，由受任人自行負擔，政府規費另計。」 |

#### 6. 借貸契約（`loan`，6 條）

| rule_id（行號） | 分類 | 一句理由（改交 LLM 附字面可能命中但合法寫法與驗證狀態） |
| --- | --- | --- |
| `loan_high_interest_deducted_upfront`（[L1654]） | 留規則 | 預扣利息與本金扣收屬典型巧取重利陷阱（民法 §206、§474），具高度警示價值。 |
| `loan_high_compound_interest`（[L1674]） | 規則加門檻 | 民法 §207 I 合法複利要件明確（「書面約定＋遲付逾一年＋經催告不償還」），現行僅排除條號「207條」，可直接補入要件排除。 |
| `loan_high_lender_unilateral_rate`（[L1690]） | 改交 LLM | 台灣銀行房貸／信貸幾乎全面採機動利率，依公開指數調整屬合法標準條款。合法例（推論）：「本購屋借款採機動利率，銀行得依定儲利率指數變動調整利率，並於調整後十五日內通知借款人。」 |
| `loan_medium_early_repayment_barred`（[L1710]） | 規則加門檻 | 有明確數字門檻：民法 §204（利率 >12% 且逾 1 年禁止限制）與金管會購屋貸款範本（綁約期 ≤3 年合法），現行毫無門檻。 |
| `loan_medium_guarantor_waives_rights`（[L1726]） | 規則加門檻 | 民法 §739-1／§746① 明確僅容許拋棄「先訴抗辯權」；現行誤要求句中出現「僅」字才排除，改為排除單純拋棄先訴抗辯權即可。 |
| `loan_medium_collateral_forfeiture`（[L1746]） | 改交 LLM | 民法 §873-1 明文承認流抵約定有效，合理性取決於有無鑑價清算、差額返還與登記配套。合法例（推論）：「本借款屆期未清償時，抵押物所有權移屬債權人，雙方應辦理流抵登記，鑑價超過擔保債權餘額部分返還借款人。」 |

#### 7. 通用規則（`shared`，8 條）

| rule_id（行號） | 分類 | 一句理由（改交 LLM 附字面可能命中但合法寫法與驗證狀態） |
| --- | --- | --- |
| `shared_high_intent_gross_exclusion`（[L1794]） | 留規則 | 民法 §222 強制禁止預先免除故意或重大過失責任，絕對無效。 |
| `shared_high_interest_over_cap`（[L1810]） | 留規則 | 民法 §205 有明確週年 16% 法定上限；現行 `16.x%` 漏抓與 `H-loan-1`「按遲延利率20%計違約金」誤抓（[reports/judgment_heldout.md:55]）屬程式修補。 |
| `shared_high_liability_fully_excluded`（[L1826]） | 改交 LLM | 不可抗力免責或因他方違約／違法使用之免責均常寫「不負任何責任」，須看免責前提。合法例（推論）：「因地震、颱風等不可抗力事由致不能履行者，受影響一方無須負擔任何違約或損害賠償責任。」 |
| `shared_high_penalty`（[L1850]） | 改交 LLM（現行已標） | 違約金、賠償、遲延利息合法與否完全取決於上限、對等性與實際損害比例（民法 §250、§252）。合法例（推論）：「一方未於一個月前通知逕行終止租約者，應賠償他方最高不超過一個月租金之違約金。」 |
| `shared_high_penalty_reduction_waived`（[L1871]） | 留規則 | 民法 §252 酌減權屬法院職權，預先約定不得請求酌減不生拘束力，無合法空間。 |
| `shared_high_review_period_waived`（[L1887]） | 留規則 | 消保法 §11-1 II 明文禁止預先放棄審閱期，B2B 實務極少出現此字眼，宜保持強制防線。 |
| `shared_high_terms_by_later_notice`（[L1903]） | 改交 LLM | 「另行公告」連行政／履行通知都抓，附預告與解約退費權之條款修訂亦合法（`basis_note:1923`）。合法例（推論）：「出租人轉達大樓管委會之停水電保養時間及社區公約更新，將另行公告通知承租人。」 |
| `shared_medium_no_receipt`（[L1927]） | 規則加門檻 | 民法 §324 受領證書權宜留規則，但應加排除同句已約定「以銀行匯款／轉帳紀錄或電子發票為憑，不另開紙本收據」者。 |

---

### 二、11 條 `missing` 規則簡短評估

現行 [src/legal_contract_assistant/contract_review.py:341-345] 中，任何一條 `missing` 中風險規則命中就會把原本「低風險」的合約直接拉升為「中風險」（見 [reports/contract_testset.md:34,41,46,50,58]，5 份 0 風險條款的正常合約全因此被判中風險）。逐條檢視：**缺漏並非一律是風險**，11 條明顯分為兩組：

| rule_id（行號） | 缺漏是否一律是風險？ | 簡短評估 |
| --- | --- | --- |
| `labor_high_noncompete_missing_compensation`（[L873]） | **幾乎一律是（留規則）** | 已限定出現競業條款才查；無補償依勞基法 §9-1 直接無效，與金額無關（僅需避開在職兼職限制）。 |
| `work_medium_missing_ip_ownership`（[L1486]） | **多數是（留規則）** | 已限定軟體／設計／文案等創作承攬，依著作權法 §12 未約定財產權歸受聘人，影響重大。 |
| `lease_medium_missing_deposit_return`（[L565]） | **多數是（留規則）** | 已限定提到押金才查；收押金卻未寫返還時點與扣抵規則，實務極易起爭議。 |
| `loan_medium_missing_interest_rate`（[L1778]） | **多數是（留規則）** | 已限定提到利息／計息才查；提計息不寫利率幾乎必屬疏漏（雖民法 §203 補 5%）。 |
| `sale_medium_missing_delivery_date`（[L256]） | **視交易型態而定** | 期貨／大額訂購是風險；現貨銀貨兩訖、或框架合約以訂單另定交期（`basis_note:276`）則正常。 |
| `lease_medium_missing_inventory`（[L581]） | **視標的而定** | 附家電套房須清單；空屋、車位、毛胚商辦、素地不附設備無清單需求（`basis_note:597`）。 |
| `lease_medium_missing_repair_terms`（[L601]） | **視標的與型態而定** | 未寫時民法 §429 依法由出租人負擔，不致失權；住宅租賃較需明確（租賃條例 §8 II），車位／短租則未必。 |
| `work_medium_missing_completion_date`（[L1466]） | **視合約型態而定** | 單案工程／開發缺完工日是風險；年度維護／開口合約依各次工單排期屬正常。 |
| `mandate_medium_missing_report_duty`（[L1618]） | **視金額與期間而定** | 長期財務／顧問專案須約定回報頻率；單次小額代辦有民法 §540 法定兜底，未必構成風險。 |
| `mandate_medium_missing_scope`（[L1634]） | **實質是風險，但易因用語誤報** | 實務多以具體行為描述事務或寫於附件，未必出現「委任範圍」等 8 詞，單靠關鍵字易誤判。 |
| `loan_medium_missing_repayment_date`（[L1762]） | **視借貸關係與金額而定** | 商業／大額借貸未定還款日風險高（民法 §478 可催告一個月收回）；親友無期借貸或循環額度未必寫固定日。 |

建議：上述後 7 條缺漏不適合直接把整份合約拉到「中風險」，可考慮降為「缺漏提醒／`llm_review`」或改由 [llm_checklist_seed.json] 覆核。

---

### 三、影響評估：若 `llm_review` 規則數從 4 擴充至 N

#### (a) 沒有 LLM 時的產品行為（`NoopLLMProvider`）
- 現行 [contract_review.py:222-224, 331-350] 與 [llm.py:161-186] 在 `noop` 模式下，**完全不區分** `llm_review` 與一般規則，照樣標記「合約已明確約定，條款內容需檢討」，且全部計入 `HIGH_RISK_MIN_RULES = 3` 推升整體等級。
- 目前僅 4 條 `llm_review`，在無 LLM 模式下已造成大量正常樣本亮紅燈：測試包低風險案例 **20 筆**（[reports/evaluation.md:19]）、產生案例正常 **10 筆**／相近 **16 筆**（[reports/generated_cases.md:5]）、題庫合約未標註文字 **10 處**（[reports/contract_testset.md:24]）、官方範本 **13/13 條**全報風險。
- 若把 N 擴大至 18～48（特別是會命中銀行浮動利率、離職保密、定期租約不得提前終止、網購先付款後出貨等高頻規則），**推測**在無 LLM 模式下幾乎所有正常商務／銀行／勞動合約都會被誤標多個高／中風險，造成嚴重警報疲勞；**前提配套**：應在 `NoopLLMProvider` 將 `llm_review` 命中獨立分段為「待人工覆核線索」，且不計入確定高風險計數。

#### (b) LLM 呼叫的穩定性與成本
- **API 呼叫次數**：對單份完整合約，因所有命中規則都在單次 `_build_user_prompt`（[llm.py:634-734]）一併送出，線上呼叫次數仍為 1～2 次（視是否觸發工具查詢）。
- **Token 成本與截斷風險**：[llm.py:672] 要求每條【需你判斷】都引述原句、給理由並標示「有風險」或「低風險（已檢查）」。N 越大，單份合約同時出現 5～10 條【需你判斷】的機率大增，輸出長度膨脹，**推測**更容易觸及 `max_output_tokens = 8192`（[llm.py:51]）或出現漏項／`parse_verdict` 無法解析（`unparsed`）。
- **提示詞不匹配風險（關鍵程式碼問題）**：現行 [llm.py:670-671] 的 `judgment_rules` 寫死為「規則只認出用詞（例如違約金、賠償、沒收、遲延利息）…是否雙方對等、金額與實際損害是否相當」。若把非違約金類規則標為 `llm_review: true` 卻不改這段提示詞，模型缺乏對應判準（例如 §84-1 核備、§15-1 培訓對價、§19 合理例外、§496 定作人供料等），判定一致率將明顯下滑。
- **整體等級計算不穩**：[llm.py:673-675] 讓模型在 `risk_level` 與 `risk_level_without_llm_review` 區間內自行依「高風險 3 條以上為高風險」重算等級。N 擴大後兩端點常拉開成「低風險～高風險」，增加小模型算術或前後次不一致風險。

#### (c) 對現有評測的影響（`evaluate_judgments`、`evaluate_system` 與其他回歸腳本）
1. **`scripts/evaluate_judgments.py`**（[L67-L68]）：
   - 風險條款只要預期規則觸發仍算 `caught`，不因 `llm_review` 降分；但正常條款若只命中 `llm_review` 規則會改記 `llm_review`（不計誤報）。若盲目把過多規則改 `llm_review`，規則層的「正常誤報率」會被動歸零，喪失抓 regex 寫太寬的訊號。
   - 連帶影響其他三個回歸腳本：[scripts/evaluate.py:129,146] 的 `risk_level_accuracy` 區間變寬而失真；[scripts/evaluate_generated.py:72,85] 的 `near_miss` 與 [scripts/evaluate_contracts.py:87] 的正常／未標註誤報會大量被豁免。
2. **`scripts/evaluate_system.py`**（[L115-L143, L280-L300]）：
   - 條款進入 `llm_rows` 的條件為 `soft_rules and not hard_rules`（[L133]）。
   - 以現行 [reports/judgment_clauses.md]、[reports/judgment_heldout.md] 與 [eval/template_clauses.jsonl] 盤點：
     - 目前 `llm_rows` 共 **36 條**：調整集 7 條（`labor_01/03/05`、`sale_01/02/04`、`loan_05`）、保留集 16 條、範本集 13 條。
     - 若上述建議的 44 條全部改為 `llm_review: true`，現有 62 條判決條款中會**多出 3 條**進入調整集 `llm_rows`（`lease_04`、`labor_04`、`work_05`，調整集由 7 → 10 條；保留集 16 條與範本集 13 條不變，合計 36 → 39 條）。
   - **最大評測缺口**：[eval/template_clauses.jsonl] 現有 13 條全部都是違約金類！每新開一類 `llm_review` 規則，若不補收對應主題的正常範本條款與風險條款進系統層評測，`evaluate_system.py` 就完全測不到 LLM 對新規則的誤報／漏判率；而補收後 `--all` 與 `--set templates` 的模型呼叫次數也會等比例增加（每補 10 條 × 2 runs = 多 20～40 次 API 呼叫）。

---

### 四、結論：優先修改順序與預估工作量

不建議一次擴到 48 條；建議依「**誤報衝擊最大、且 `basis_note` 自身已指出須看上下文**」的原則分三階段推進，並先修 9 條「規則加門檻」：

#### 第 0 步：先補架構前置（避免改完反效果）
1. **通用化 [llm.py:669-678] 的 `judgment_rules`**：移除「僅限違約金／賠償」字樣，改指示模型依每條規則附帶的 `適用說明（basis_note）` 檢核上下文要件與例外，維持固定輸出「有風險／低風險（已檢查）」以相容 `parse_verdict`。
2. **調整 `NoopLLMProvider` 呈現（[llm.py:161-186]）**：區分「確定規則風險」與「需依上下文確認項目」，避免無 LLM 模式誤報暴增。
- **預估工作量**：0.5～1 天（含單元測試更新）。

#### P0（最優先，建議立即執行）：9 條「規則加門檻」＋ 14 條高誤報「改交 LLM」
- **9 條規則加門檻**（純確定邏輯修補，不耗 LLM 成本、立即消除已知誤報）：
  1. `loan_medium_early_repayment_barred`（加利率 12% 與綁約 ≤3 年門檻）
  2. `work_medium_warranty_period_short`（換算 `<12 個月` 與建築 `<5 年`）
  3. `lease_high_terminate_for_short_rent_arrears`（換算 `<60 日`、排除欠二月後催告與非房屋）
  4. `sale_medium_installment_acceleration`（排除已寫五分之一門檻）
  5. `lease_medium_left_property_disposal`（排除已寫「催告」）
  6. `loan_high_compound_interest`（排除已寫「遲付逾一年且經催告」）
  7. `loan_medium_guarantor_waives_rights`（排除單純拋棄先訴抗辯權，不要求「僅」字）
  8. `shared_medium_no_receipt`（排除以匯款／轉帳紀錄或電子發票為憑）
  9. `sale_medium_vague_delivery_time`（排除同句含最遲期限或框架約「依訂單」）
  - *(順帶修補兩條留規則之已知數值 bug：`shared_high_interest_over_cap` 的 `16.x%` 與 `H-loan-1` 違約金誤抓、`lease_high_deposit_over_cap` 的 `2.5 個月`)*
- **14 條最優先改交 LLM**（`llm_review` 由 4 → 18 條，皆為實務標準合法條款極常誤報且 `basis_note` 自身高度認同者）：
  1. `labor_medium_minimum_service`（`basis_note` 已直寫交 LLM）
  2. `lease_high_tenant_termination_barred`（定期租約官方範本選項）
  3. `loan_high_lender_unilateral_rate`（銀行機動利率房貸幾乎全誤報）
  4. `labor_medium_confidentiality_overbroad`（合法離職後保密條款誤報）
  5. `labor_high_exempt_hours_claim`（合法核備 §84-1 誤報）
  6. `labor_high_overtime_included_in_wage`（合法定額加班費誤報）
  7. `labor_high_wage_deduction`（請假／曠職按比例不給薪與代扣勞健保誤報；建議同步把 §26 預扣抵充違約金拆出留規則）
  8. `labor_medium_bonus_revocable`（恩惠性年終獎金誤報）
  9. `labor_medium_overtime_preapproval_only`（合法加班申請制誤報）
  10. `sale_high_warranty_excluded`（中古現況交易／僅免商業保固誤報）
  11. `sale_medium_cooling_off_excluded`（客製化／易腐合理例外與 B2B 誤報）
  12. `work_high_defect_liability_excluded`（民法 §496 法定免責誤報）
  13. `work_high_termination_without_compensation`（承攬人違約終止不賠償誤報）
  14. `shared_high_liability_fully_excluded`（不可抗力／他方違約免責誤報）
- **預估工作量**：2～3 天（含改種子檔與 regex、補 20～30 條對應主題範本與風險樣本進 `eval/template_clauses.jsonl` 或新評測集、重跑全部回歸測試與系統層實測）。

#### P1（次優先，視 P0 系統層穩定度再擴大）：16 條商業條件／裁量類改交 LLM（18 → 34 條）
- `sale_high_buyer_rescission_barred`、`sale_high_seller_may_postpone_delivery`、`sale_high_substitute_goods`、`sale_medium_acceptance_period_short`、`sale_medium_buyer_bears_repairs`、`sale_medium_full_payment_before_delivery`、`lease_high_landlord_rent_adjustment`、`lease_medium_fees_set_by_landlord`、`lease_medium_taxes_on_tenant`、`labor_high_disguised_contracting`、`labor_medium_broad_transfer`、`labor_medium_dismissal_at_will`、`labor_medium_rules_by_later_notice`、`work_high_pay_when_paid`、`work_medium_unilateral_change_no_price`、`work_medium_price_adjustment_barred`、`work_medium_warranty_period_overlong`、`shared_high_terms_by_later_notice`（可挑前 16 條分批上線）。
- **預估工作量**：2～3 天（主要時間花在補收各主題合法範本條款與驗證 LLM 穩定性）。

#### P2（低優先，可視需求微調）：其餘 12～14 條低頻語境規則＋檢討 7 條可選 `missing` 規則
- 包含 `lease_medium_deposit_landlord_discretion`、`lease_medium_landlord_entry_discretion`、`lease_medium_no_inventory`、`lease_medium_repair_by_later_agreement`、`lease_medium_left_property_by_later_agreement`、`labor_medium_attendance_by_supervisor`、`mandate_medium_termination_barred`、`mandate_high_prepaid_fee_non_refundable`、`mandate_medium_overbroad_authority`、`mandate_medium_free_subdelegation`、`mandate_medium_expenses_on_agent`、`loan_medium_collateral_forfeiture`，以及將非必備 `missing` 規則與風險等級脫鉤。
- **預估工作量**：1.5～2 天。

> 總計若只做**高 CP 值的「第 0 步＋P0」**（9 條加門檻＋14 條改交 LLM，使 `llm_review` 達 18 條），約需 **2.5～4 個工作天**即可消除大多數真實合約誤報，同時把 LLM 成本、不穩定風險與無 LLM 模式衝擊控制在可管理範圍內。

---

*(註：若後續需要把上方 48 條「推論」範例轉為 Python「實測」，可由主代理授權執行 `fired_rules` 批次腳本逐條驗證。)*
