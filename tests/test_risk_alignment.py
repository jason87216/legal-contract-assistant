"""Each matched risk must carry its own clause, articles and suggestion."""

import pytest

from src.legal_contract_assistant.contract_review import (
    ContractReviewService,
    clause_excerpt,
)
from src.legal_contract_assistant.statute_cache import ContractStatuteCache
from src.legal_contract_assistant.statute_lookup import StatuteLookupService

# Triggers several lease rules. The first (出租人得隨時或立即終止租約) cites three
# articles, which used to shift every later risk onto the wrong article when
# pairing by position.
CONTRACT = (
    "第一條【租賃標的】房屋位於臺北市。\n"
    "第八條【特殊約定】\n"
    "甲方如有自用需要，得立即終止契約，乙方不得請求補償。"
    "所有修繕費用均由乙方自行負擔，甲方不負任何責任。"
)


def _service(tmp_path) -> ContractReviewService:  # noqa: ANN001
    service = ContractReviewService(StatuteLookupService(ContractStatuteCache(tmp_path / "c.db")))
    service.initialize()
    return service


def test_each_finding_uses_its_own_rule_basis(tmp_path) -> None:
    service = _service(tmp_path)
    rules = {rule.risk_theme: rule for rule in service.statute_lookup.cache.list_review_rules()}

    context = service.build_context(CONTRACT, contract_type="lease")

    assert [finding.theme for finding in context.risk_findings] == list(context.risk_themes)
    assert len(context.risk_findings) >= 2
    for finding in context.risk_findings:
        expected = [f"{law} 第 {no} 條" for law, no in rules[finding.theme].legal_basis]
        assert [article.citation for article in finding.articles] == expected
        assert finding.suggestion == rules[finding.theme].suggestion


def test_finding_quotes_the_triggering_sentence(tmp_path) -> None:
    context = _service(tmp_path).build_context(CONTRACT, contract_type="lease")

    excerpts = {finding.rule_id: finding.clause_excerpt for finding in context.risk_findings}
    assert (
        excerpts["lease_high_landlord_terminate_at_will"]
        == "甲方如有自用需要，得立即終止契約，乙方不得請求補償。"
    )
    # A "missing" rule has no clause to quote.
    assert excerpts["lease_medium_missing_inventory"] == "（合約中未見相關約定）"


def test_report_lists_clause_articles_and_rule_suggestion_per_risk(tmp_path) -> None:
    service = _service(tmp_path)
    context = service.build_context(CONTRACT, contract_type="lease")
    report = service.generate_markdown_report(CONTRACT, contract_type="lease")

    for finding in context.risk_findings:
        assert f"問題：{finding.theme}（{finding.level}）" in report
        assert f"觸發條款：「{finding.clause_excerpt}」" in report
        assert f"對應法條：{finding.citations}" in report
        assert f"修改建議：{finding.suggestion}" in report
    assert "補明確義務、期限、通知方式" not in report


def test_party_perspectives_give_per_risk_advice(tmp_path) -> None:
    service = _service(tmp_path)
    tenant = service.generate_markdown_report(CONTRACT, "lease", review_perspective="party_b")
    landlord = service.generate_markdown_report(CONTRACT, "lease", review_perspective="party_a")
    neutral = service.generate_markdown_report(CONTRACT, "lease")

    theme = "出租人得隨時或立即終止租約"
    assert f"- {theme}：談判時要求修改或刪除，可援引租賃住宅市場發展及管理條例 第 10 條" in tenant
    assert f"- {theme}：若要保留此約定，應先確認是否符合租賃住宅市場發展及管理條例 第 10 條" in landlord
    assert "逐項：" not in neutral


def test_report_without_matched_rules_has_no_borrowed_citation(tmp_path) -> None:
    report = _service(tmp_path).generate_markdown_report(
        "出租人與承租人約定租金每月一萬元，押金二個月，租期一年，租期屆滿返還押金。"
        "修繕由出租人負責。附屬設備清單如附件。",
        "lease",
    )

    assert "1. 問題：未命中風險規則；仍應人工複核" in report
    section = report.split("## 八、逐項修改建議")[1].split("## 九")[0]
    assert "法條" not in section


def test_clause_excerpt_trims_long_sentences_around_the_match() -> None:
    text = "前言。" + "甲" * 200 + "不得解除契約" + "乙" * 200 + "。結尾"
    start = text.index("不得解除契約")

    excerpt = clause_excerpt(text, start, start + 6, max_length=40)

    assert "不得解除契約" in excerpt
    assert excerpt.startswith("…") and excerpt.endswith("…")
    assert len(excerpt) == 42


def test_every_rule_citation_resolves_to_an_official_article(tmp_path) -> None:
    service = _service(tmp_path)

    unresolved = [
        (rule.rule_id, law_name, article_no)
        for rule in service.statute_lookup.cache.list_review_rules()
        for law_name, article_no in rule.legal_basis
        if service.statute_lookup.lookup(law_name, article_no, allow_live_query=False).article
        is None
    ]

    assert unresolved == []


NONCOMPETE = (
    "甲方（雇主）僱用乙方（勞工）。\n"
    "第八條【特殊約定】\n"
    "乙方離職後三年內不得於臺灣地區從事與甲方相同或類似之工作，甲方無須另給補償。"
)


def test_noncompete_cites_specific_articles_with_basis_note(tmp_path) -> None:
    service = _service(tmp_path)
    context = service.build_context(NONCOMPETE, contract_type="labor")
    report = service.generate_markdown_report(NONCOMPETE, contract_type="labor")

    finding = next(f for f in context.risk_findings if f.rule_id == "labor_high_noncompete_unlawful")
    assert [article.citation for article in finding.articles] == [
        "勞動基準法 第 9-1 條",
        "勞動基準法施行細則 第 7-2 條",
        "勞動基準法施行細則 第 7-3 條",
    ]
    assert "勞動基準法 第 1 條" not in finding.citations
    assert f"   - 適用說明：{finding.basis_note}" in report
    assert "二年" in finding.basis_note


def test_missing_rules_fire_only_when_the_wording_is_absent(tmp_path) -> None:
    service = _service(tmp_path)
    base = "出租人與承租人約定租金每月一萬元，押金二個月。"

    without = service.build_context(base, contract_type="lease")
    with_return = service.build_context(base + "租期屆滿返還押金。", contract_type="lease")

    assert "lease_medium_missing_deposit_return" in {f.rule_id for f in without.risk_findings}
    assert "lease_medium_missing_deposit_return" not in {f.rule_id for f in with_return.risk_findings}


def test_rules_are_limited_to_the_selected_contract_type(tmp_path) -> None:
    # A labor rule must not fire on a lease even when the wording matches.
    text = "出租人與承租人約定租金。雇主僱用勞工，乙方於試用期間不給薪。"

    context = _service(tmp_path).build_context(text, contract_type="lease")

    assert all(not f.rule_id.startswith("labor_") for f in context.risk_findings)


def test_llm_checklist_goes_to_the_prompt_and_dry_run_report(tmp_path) -> None:
    from src.legal_contract_assistant.llm import _build_user_prompt

    service = _service(tmp_path)
    context = service.build_context(CONTRACT, contract_type="lease")
    report = service.generate_markdown_report(CONTRACT, contract_type="lease")

    assert context.llm_checklist
    assert all(item in _build_user_prompt(context) for item in context.llm_checklist)
    assert f"規則未判斷，請人工檢查：{context.llm_checklist[0]}" in report


def test_penalty_wordings_are_flagged_for_the_model_whatever_the_cap(tmp_path) -> None:
    """User decision 2026-11-30: any penalty, compensation, forfeiture or late
    interest wording is flagged, caps or not; the model judges it, and without a
    model it counts as a risk. Only sentences saying no penalty is charged pass."""
    service = _service(tmp_path)

    def penalty(text: str) -> list[str]:
        context = service.build_context("買方與賣方約定價金。" + text, contract_type="sale")
        return [f.clause_excerpt for f in context.risk_findings
                if f.rule_id == "shared_high_penalty" and f.llm_review]

    assert penalty("違約金不得超過契約總價百分之十。") == ["違約金不得超過契約總價百分之十。"]
    assert penalty("乙方應給付不超過新臺幣伍拾萬元之懲罰性違約金。") != []
    assert penalty("每逾一日之賠償金以遲延部分總金額千分之三累積計付，但最高不超過百分之二十。") != []
    assert penalty("依當月承攬報酬百分之十至百分之四十計罰。") != []
    assert penalty("買受人已繳價金全部沒收。") != []
    assert penalty("逾期付款者，按年息百分之五計付遲延利息。") != []
    assert penalty("乙方得隨時提前清償，甲方不收取違約金。") == []
    assert penalty("屆期完成點交後，雙方互不負任何賠償責任。") == []

    context = service.build_context(
        "買方與賣方約定價金。乙方遲延者每日按價金千分之一計付違約金。", contract_type="sale"
    )
    # Counting the flagged hit, one high-risk rule makes it medium risk; without
    # it the level is what the same contract gets with no penalty clause.
    assert context.risk_level == "中風險"
    assert context.risk_level_without_llm_review == service.build_context(
        "買方與賣方約定價金。", contract_type="sale"
    ).risk_level
    report = service.generate_markdown_report(
        "買方與賣方約定價金。乙方遲延者每日按價金千分之一計付違約金。", contract_type="sale"
    )
    # Without a model the hit is shown as a plain risk, with no hand-off wording.
    assert "約定違約金、賠償、罰款、沒收或遲延利息（高風險）" in report
    assert "需你判斷" not in report and "交給 LLM" not in report


def test_llm_review_findings_are_marked_in_the_model_prompt(tmp_path) -> None:
    from src.legal_contract_assistant.llm import REPORT_SYSTEM_PROMPT, _build_user_prompt

    service = _service(tmp_path)
    flagged = service.build_context(
        "買方與賣方約定價金。乙方遲延者每日按價金千分之一計付違約金。", contract_type="sale"
    )
    prompt = _build_user_prompt(flagged)
    assert "【需你判斷】約定違約金" in prompt
    assert "低風險（已檢查）" in prompt
    assert "【需你判斷】" in REPORT_SYSTEM_PROMPT

    plain = service.build_context("買方與賣方約定價金。", contract_type="sale")
    assert "低風險（已檢查）" not in _build_user_prompt(plain)


def test_rule_cited_articles_are_never_cut(tmp_path) -> None:
    from src.legal_contract_assistant.contract_review import RELATED_ARTICLE_LIMIT, collect_related_articles

    lookup = _service(tmp_path).statute_lookup
    cited = [lookup.lookup("民法", str(no), allow_live_query=False).article for no in range(421, 433)]
    assert all(cited) and len(cited) > RELATED_ARTICLE_LIMIT

    articles = collect_related_articles(lookup, "lease", ["repair", "rent"], finding_articles=cited)
    assert articles[: len(cited)] == cited  # all required articles, first
    assert len(articles) == len(cited)  # no supplementary article beyond the limit

    few = collect_related_articles(lookup, "lease", ["repair", "rent"], finding_articles=cited[:2])
    assert few[:2] == cited[:2] and len(few) == RELATED_ARTICLE_LIMIT


def test_yaml_header_never_reaches_retrieval_or_the_model(tmp_path) -> None:
    header = "---\r\ncase_id: lease_21\r\nexpected_risk_level: 高風險\r\nexpected_risk_themes:\r\n  - 押金\r\n---\r\n"
    context = _service(tmp_path).build_context(header + "出租人與承租人約定租金每月一萬元。", contract_type="lease")

    assert context.contract_text == "出租人與承租人約定租金每月一萬元。"
    assert "expected_risk" not in " ".join(context.extracted_keywords)


def test_contract_opening_with_a_rule_line_keeps_its_text() -> None:
    from src.legal_contract_assistant.contract_review import strip_frontmatter

    text = "---\n第一條 租金每月一萬元。\n---\n第二條 押金二個月。"
    assert strip_frontmatter(text) == text
    assert strip_frontmatter("﻿---\nnote: x\n---\n本文") == "本文"


def test_deposit_cap_reads_decimal_months(tmp_path) -> None:
    service = _service(tmp_path)

    def over_cap(text: str) -> bool:
        context = service.build_context("出租人與承租人約定租金。" + text, contract_type="lease")
        return any(f.rule_id == "lease_high_deposit_over_cap" for f in context.risk_findings)

    assert not over_cap("押金為1.8個月租金。")
    assert not over_cap("押金為2個月租金。")
    assert not over_cap("押金為2.0個月租金。")
    assert not over_cap("押金為二個月租金。")
    # Anything above the two-month cap fires, decimals included (2026-12-02).
    assert over_cap("押金為2.5個月租金。")
    assert over_cap("押金為二個半月租金。")
    assert over_cap("押金為3.5個月租金。")
    assert over_cap("押金為三個月租金。")
    assert over_cap("押金為12個月租金。")


@pytest.mark.parametrize(
    ("clause", "fires"),
    [
        # A clause that forbids collecting the deposit is not a deposit collected.
        ("出租人不得收取押金三個月租金。", False),
        ("甲方禁止收取相當於三個月租金之押金。", False),
        ("出租人不另收取押金三個月。", False),
        # A floor or a ceiling above two months still allows over-cap deposits.
        ("押金不得低於三個月租金。", True),
        ("押金不得超過三個月租金。", True),
        ("押金三個月，乙方不得要求減少。", True),
    ],
)
def test_deposit_cap_reads_prohibitions_by_sentence(tmp_path, clause: str, fires: bool) -> None:
    context = _service(tmp_path).build_context("出租人與承租人約定租金。" + clause, contract_type="lease")

    assert any(f.rule_id == "lease_high_deposit_over_cap" for f in context.risk_findings) is fires


@pytest.mark.parametrize(
    ("clause", "fires"),
    [
        ("借款年利率16%。", False),
        ("借款年利率16.0%。", False),
        ("借款年利率16.5%。", True),
        ("借款年利率16.05%。", True),
        ("借款年利率5.17%。", False),  # "17" inside 5.17 is not the rate
        ("借款年利率20%。", True),
        ("借款年利率百分之二十。", True),
        ("借款月利率1.33%。", False),  # 15.96 % a year
        ("借款月利率1.333%。", False),  # 15.996 % a year
        ("借款月利率1.334%。", True),  # 16.008 % a year
        ("借款月利率1.34%。", True),  # 16.08 % a year
        ("借款月利率1.4%。", True),
        ("借款月利率12%。", True),
        ("借款月利率1%。", False),
        ("借款月息1.35分。", True),
        ("借款月息一分四。", True),
        ("借款月息一分。", False),
    ],
)
def test_interest_cap_reads_decimals(tmp_path, clause: str, fires: bool) -> None:
    context = _service(tmp_path).build_context("貸與人與借款人約定借款本金。" + clause, contract_type="loan")

    assert any(f.rule_id == "shared_high_interest_over_cap" for f in context.risk_findings) is fires


# Wordings from the contract test set (eval/ 2026-11-27): (type, clause, rule, fires)
CONTRACT_SET_WORDINGS = [
    ("loan", "借款人屆期未清償時，抵押物座落○○地號土地所有權直接移轉給貸與人。", "loan_medium_collateral_forfeiture", True),
    ("sale", "買方因可歸責於己的事由致契約不能履行時，已付定金不予返還。", "sale_high_deposit_forfeited", True),
    ("labor", "乙方若因公發生職業災害致傷病，同意僅由勞工保險給付補償，甲方無須再負擔任何雇主職災補償責任。",
     "labor_high_occupational_injury_waived", True),
    ("work", "因物價大幅波動致工料成本增加時，承攬人均不得請求調整契約總價。", "work_medium_price_adjustment_barred", True),
    ("work", "本工程之瑕疵擔保責任期間定為十年。", "work_medium_warranty_period_overlong", True),
    ("work", "本工程之保固期間為一年。", "work_medium_warranty_period_overlong", False),
    ("work", "施工期間之工安事故，不論定作人有無指示不當或監督過失，全由承攬人承擔全部責任。",
     "work_high_owner_fault_shifted", True),
    ("mandate", "委託人無論於何時終止本契約，均應給付全額約定報酬。", "mandate_high_full_fee_on_termination", True),
    ("labor", "乙方離職後一年內不得從事與甲方相同之工作，且甲方無須給付離職後競業禁止補償金。",
     "labor_high_noncompete_unlawful", True),
    ("work", "定作人得無條件單方通知解除本契約，且不補償承攬人已支出之成本。",
     "work_high_termination_without_compensation", True),
    ("work", "若定作人主觀認定未達驗收標準，得拒絕給付全部承攬報酬。", "work_medium_acceptance_at_owner_discretion", True),
    ("lease", "房屋稅、地價稅及出租人因本租賃所生之綜合所得稅，概由承租人全數代為負擔。", "lease_medium_taxes_on_tenant", True),
    ("lease", "營業所生之一切水電費、瓦斯費及稅捐由乙方自行負擔。", "lease_medium_taxes_on_tenant", False),
    ("lease", "承租人遺留於房屋內之任何物品，出租人得不經催告逕行處分或丟棄。", "lease_medium_left_property_disposal", True),
    ("lease", "雙方應就修繕項目及預算事先協商後進行修繕。", "lease_medium_repair_by_later_agreement", False),
    ("lease", "修繕費用由雙方另行協商。", "lease_medium_repair_by_later_agreement", True),
    ("lease", "乙方受破產宣告或存款帳戶遭拒絕往來時，甲方得立即以書面終止契約。", "lease_high_landlord_terminate_at_will", False),
    ("lease", "承租人遲付租金達二個月租額時，出租人得逕行終止契約，無須催告。", "lease_high_landlord_terminate_at_will", True),
    ("lease", "屆期完成點交後，雙方互不負任何賠償或違約責任。", "shared_high_liability_fully_excluded", False),
    ("loan", "乙方得隨時提前清償，甲方不收取違約金。", "shared_high_penalty", False),
    ("loan", "甲方不得向乙方加收任何提前清償違約金或手續費。", "loan_medium_early_repayment_barred", False),
    ("loan", "借款人在借款期間內不得提前清償。", "loan_medium_early_repayment_barred", True),
    ("loan", "乙方得提前清償本金，惟預扣之利息不予退還。", "loan_high_interest_deducted_upfront", False),
    ("labor", "乙方離職時應交回任職期間保管之公司財物與識別證件。", "labor_high_deposit_or_documents_held", False),
    ("labor", "甲方得保管乙方之身分證。", "labor_high_deposit_or_documents_held", True),
    ("labor", "工作危害健康經通知改善無效、不依勞動契約給付報酬者，乙方得終止契約。", "labor_high_disguised_contracting", False),
    ("labor", "乙方如有勞動基準法第十二條第一項各款事由，甲方得不經預告終止勞動契約。", "labor_medium_dismissal_at_will", False),
    ("labor", "甲方得因業務緊縮，無須預告逕行通知乙方終止勞動契約。", "labor_medium_dismissal_at_will", True),
]
CONTEXT = {"loan": "借款人向貸與人借款。", "sale": "買方與賣方約定價金。", "lease": "出租人與承租人約定租金。",
           "labor": "雇主僱用勞工，按月給付工資。", "work": "承攬人為定作人完成工作。", "mandate": "委任人委任受任人處理事務。"}


def test_contract_set_wordings() -> None:
    from src.legal_contract_assistant.review_rules import load_seed_review_rules, triggered_rules

    rules = load_seed_review_rules()
    wrong = [
        (rule_id, text)
        for kind, text, rule_id, fires in CONTRACT_SET_WORDINGS
        if (rule_id in {h.rule.rule_id for h in triggered_rules(CONTEXT[kind] + text, rules, kind)}) != fires
    ]
    assert wrong == []
