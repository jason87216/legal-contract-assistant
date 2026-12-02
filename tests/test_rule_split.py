"""Rules vs LLM split (2026-12-01): context-dependent rules go to the LLM,
clear thresholds stay in rules, and 不得 is not read as a permission."""
import json
from pathlib import Path
from types import SimpleNamespace

from scripts.evaluate_judgments import fired_rules
from src.legal_contract_assistant import llm
from src.legal_contract_assistant.review_rules import load_seed_review_rules

ROOT = Path(__file__).resolve().parents[1]
RULES = load_seed_review_rules()


def _hard(text: str, contract_type: str) -> list[str]:
    fired = fired_rules({"clause": text, "contract_type": contract_type, "expected_rules": []}, RULES)
    return sorted(rule_id for rule_id, rule in fired.items() if not rule.llm_review)


def test_lawful_probes_no_longer_trip_hard_rules() -> None:
    rows = [json.loads(line) for line in (ROOT / "eval" / "lawful_probes.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 11
    assert {row["id"]: _hard(row["clause"], row["contract_type"]) for row in rows} == {row["id"]: [] for row in rows}


def test_clear_violations_are_still_caught() -> None:
    # The thresholds and the negation fix must not hide the wordings the rules exist for.
    assert "labor_high_deposit_or_documents_held" in _hard("勞工到職時應繳交保證金新臺幣一萬元予雇主。", "labor")
    assert "labor_high_deposit_or_documents_held" in _hard("雇主得保管勞工之身分證件至離職為止。", "labor")
    assert "labor_high_wage_deduction" in _hard("勞工遲到者，雇主得扣減當月工資。", "labor")
    assert "loan_medium_early_repayment_barred" in _hard("借款人於借款期間五年內不得提前清償。", "loan")
    assert "loan_medium_guarantor_waives_rights" in _hard("保證人同意預先拋棄先訴抗辯權及其他一切抗辯權利。", "loan")
    assert "loan_medium_guarantor_waives_rights" in _hard("保證人拋棄民法第七百五十四條之權利。", "loan")


def _finding(theme: str, llm_review: bool) -> SimpleNamespace:
    return SimpleNamespace(theme=theme, level="中風險", clause_excerpt="…", citations="…",
                           basis_note="", suggestion="", llm_review=llm_review)


def test_noop_report_separates_items_needing_judgment() -> None:
    # Without an LLM, an llm_review hit is shown as "needs checking", not as a settled risk.
    context = SimpleNamespace(risk_findings=[_finding("最低服務年限約定", True), _finding("結婚或懷孕即須離職", False)])
    first, second = llm._detailed_suggestions(context).split("2. 問題")
    assert "需人工確認" in first and "合約已明確約定" in second
    level = llm._noop_risk_level(SimpleNamespace(risk_level="中風險", risk_level_without_llm_review="低風險"))
    assert level.startswith("中風險") and "則為低風險" in level
    assert llm._noop_risk_level(SimpleNamespace(risk_level="高風險", risk_level_without_llm_review="高風險")) == "高風險"
