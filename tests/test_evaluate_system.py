import argparse
import json
import re

import pytest

from scripts import evaluate_system as ev
from src.legal_contract_assistant import llm


def test_parse_verdict_reads_the_verdict_after_the_quoted_clause() -> None:
    excerpt = "承租人並應給付相當於未到期租金總額之違約金"
    risk = f"- 【需你判斷】違約金過高\n  > 「{excerpt}」\n  判定：**有風險**。金額與實際損害不相當。"
    low = f"1. 引述：「{excerpt}」——判定：低風險（已檢查），雙方對等。"
    no_risk = f"「{excerpt}」此約定沒有風險。"
    assert ev.parse_verdict(risk, excerpt) == "risk"
    assert ev.parse_verdict(low, excerpt) == "low"
    assert ev.parse_verdict(no_risk, excerpt) == "low"


def test_parse_verdict_reads_a_verdict_on_the_theme_heading() -> None:
    # Gemini's usual layout (2026-12-01 home run): verdict next to the theme, quote below.
    theme = "約定違約金、賠償、罰款、沒收或遲延利息"
    excerpt = "任一方遲延履行主要義務，經他方定七日以上期限催告仍未履行者"
    report = (
        f"- **{theme}**：**低風險（已檢查）**\n"
        "  - **合約狀態**：合約已明確約定\n"
        f"  - **觸發條款原句**：第五條「{excerpt}，他方得解除契約並請求損害賠償。」\n"
        "  - **判定理由**：責任對等。\n"
    )
    assert ev.parse_verdict(report, excerpt, theme) == "low"


def test_parse_verdict_does_not_guess() -> None:
    excerpt = "承租人並應給付相當於未到期租金總額之違約金"
    assert ev.parse_verdict("報告沒有引述原句。整體低風險。", excerpt) == "unparsed"
    both = f"「{excerpt}」判定有風險。\n\n後段再次引述「{excerpt}」，判定低風險（已檢查）。"
    assert ev.parse_verdict(both, excerpt) == "conflict"
    # The rule's own note, printed after the quote in the no-LLM report, is a question, not a verdict.
    note = f"觸發條款：「{excerpt}」\n對應法條：民法第250條\n適用說明：有沒有風險要看上下文，是否有風險由 LLM 判斷。"
    assert ev.parse_verdict(note, excerpt) == "unparsed"


@pytest.mark.parametrize("style, expected", [
    ("gemini_heading", "low"), ("gemini_long_quote", "risk"), ("nvidia_heading", "risk"),
])
def test_parse_verdict_reads_explicit_fields_in_the_matched_item(style, expected) -> None:
    theme = "約定違約金、賠償、罰款、沒收或遲延利息"
    excerpt = "依前項約定得於期前終止租約者，應於三個月前通知對方，並須賠償對方一個月租金。"
    if style == "gemini_heading":
        report = (
            f"3. **【需你判斷】{theme}（高風險項目經檢驗）**\n"
            "   - **狀態**：合約已明確約定\n"
            "   - **判定結果**：**低風險（已檢查）**\n"
            f"   - **觸發條款原句**：「{excerpt}」\n"
        )
    elif style == "gemini_long_quote":
        excerpt = "乙方如未於期限內完成工程者，乙方應按日以工程總價千分之一之遲延違約金予甲方。"
        report = (
            f"1. **【需你判斷】{theme}**\n"
            f"   - **觸發條款原句**：「{excerpt}本罰款得由甲方於應付乙方之工程款中扣除，乙方不得異議。"
            "但因甲方之因素或不可歸責於乙方之事由而遲延者，不在此限。」\n"
            "   - **狀態**：**合約已明確約定**\n"
            "   - **風險判定**：**有風險**\n"
        )
    else:
        report = (
            "### 風險一：約定違約金／賠償【需你判斷】→ 判定：**有風險**\n"
            f"- 觸發條款原句：「{excerpt}」\n"
            "- 狀態：**合約已明確約定**\n"
            "- 判定理由：" + "條款須依合約上下文與責任對等性審查。" * 8 + "綜合判定為有風險。\n"
        )
    assert ev.parse_verdict(report, excerpt, theme) == expected


def test_parse_verdict_does_not_read_a_neighbor_or_overall_grade() -> None:
    excerpt = "乙方遲延交付時，應賠償甲方因此所受之實際損害。"
    report = (
        "## 整體風險\n整體低風險。\n"
        f"### 風險一：賠償\n觸發條款：「{excerpt}」\n狀態：已約定。\n"
        "### 風險二：押金\n判定：有風險。\n"
    )
    assert ev.parse_verdict(report, excerpt) == "unparsed"


def test_parse_verdict_ignores_verdict_words_inside_the_contract_quote() -> None:
    excerpt = "雙方確認已充分審閱本契約並知悉本條約定有風險，仍同意依約履行。"
    report = f"### 風險一\n觸發條款：「{excerpt}」\n狀態：已約定。"
    assert ev.parse_verdict(report, excerpt) == "unparsed"


def test_parse_verdict_ignores_verdict_words_in_an_expanded_quote() -> None:
    excerpt = "乙方遲延交付時，應賠償甲方因此所受之實際損害。"
    report = f"### 風險一\n觸發條款：「{excerpt}雙方均確認此約定沒有風險。」\n狀態：已約定。"
    assert ev.parse_verdict(report, excerpt) == "unparsed"


def test_parse_verdict_does_not_use_an_overall_grade_after_the_quote() -> None:
    excerpt = "乙方遲延交付時，應賠償甲方因此所受之實際損害。"
    report = f"### 合約簡介\n引述：「{excerpt}」\n整體風險：低風險。"
    assert ev.parse_verdict(report, excerpt) == "unparsed"


def test_parse_verdict_distinguishes_clauses_with_the_same_prefix() -> None:
    excerpt = "任一方遲延履行主要義務時，經催告七日後始負賠償責任。"
    report = "### 風險一\n觸發條款：「任一方遲延履行主要義務時，應立即給付全部違約金。」\n判定：有風險。"
    assert ev.parse_verdict(report, excerpt) == "unparsed"


def test_parse_verdict_keeps_conflicting_explicit_fields_unresolved() -> None:
    excerpt = "承租人遲延給付租金，應按年利率百分之八計付利息。"
    report = f"### 風險一\n觸發條款：「{excerpt}」\n判定：有風險。\n結論：低風險。"
    assert ev.parse_verdict(report, excerpt) == "conflict"


@pytest.mark.parametrize("cell", ["低風險（已檢查）", "**【需你判斷：低風險】**"], ids=["grade_cell", "explicit_cell"])
def test_parse_verdict_reads_only_the_matching_table_row(cell) -> None:
    theme = "約定違約金、賠償、罰款、沒收或遲延利息"
    excerpt = "可歸責於一方致他方受損害者，仍得依法請求賠償。"
    report = (
        "### 風險檢核\n| 主題 | 判定 | 說明 |\n| --- | --- | --- |\n"
        f"| **{theme}** | {cell} | 觸發條款：「{excerpt}」<br>判定理由：責任對等。 |\n"
        "| 押金沒收 | 有風險 | 押金不論何種原因均不退還。 |\n"
    )
    assert ev.parse_verdict(report, excerpt, theme) == "low"


def test_parse_verdict_reads_a_plain_bullet_heading() -> None:
    theme = "約定違約金、賠償、罰款、沒收或遲延利息"
    excerpt = "終止契約時，應賠償對方實際所受之損害。"
    report = (
        "- **命中風險主題檢視**：\n"
        f"  - 【需你判斷】{theme}（判定：**低風險（已檢查）**）\n"
        f"    - 觸發條款：「{excerpt}」\n"
        "    - 判定理由：責任對等。\n"
    )
    assert ev.parse_verdict(report, excerpt, theme) == "low"


def test_parse_verdict_keeps_multiple_themes_in_a_summary_separate() -> None:
    penalty = "約定違約金、賠償、罰款、沒收或遲延利息"
    deposit = "押金不退還或得沒收"
    report = (
        f"- 經上下文實質判定：「{deposit}」判定為有風險；「{penalty}」判定為低風險。\n"
        f"### {deposit}\n觸發條款：「押金均不退還。」\n判定結果：有風險。\n"
        f"### {penalty}\n觸發條款：「賠償實際損害。」\n判定結果：低風險。\n"
    )
    assert ev.parse_verdict(report, "押金均不退還。", deposit) == "risk"
    assert ev.parse_verdict(report, "賠償實際損害。", penalty) == "low"


# The following formats come from the 2026-12-02 full run (Gemini and NVIDIA).
PENALTY = "約定違約金、賠償、罰款、沒收或遲延利息"


@pytest.mark.parametrize("marker", ["【需你判斷】判定結果：有風險。", "【需你判斷 - 判定：有風險】"])
def test_parse_verdict_reads_a_flag_before_the_decision_in_a_table(marker) -> None:
    excerpt = "乙方未即時遷出時，按月按房租貳倍計算違約金。"
    report = (
        "| 風險項目 | 風險等級 | 合約狀態 | 說明 |\n"
        f"| **{PENALTY}** | 高風險 | 合約已明確約定 | **{marker}**<br>觸發條款原句：「{excerpt}」<br>理由：過高。 |\n"
    )
    assert ev.parse_verdict(report, excerpt, PENALTY) == "risk"


def test_parse_verdict_falls_back_to_a_shortened_quote() -> None:
    excerpt = "一、買受人因可歸責於自己之事由，致違反本契約之約定，經出賣人定期催告仍不履行者，出賣人得沒收已繳之所有價金。"
    report = (
        "### 風險二：【需你判斷】約定違約金、賠償、沒收（高風險）\n"
        "  1. 「買受人因可歸責於自己之事由，致違反本契約之約定，經出賣人定期催告仍不履行者，出賣人得**沒收已繳之所有價金**。」\n"
        "  2. 「出賣人因可歸責於自己之事由…應加倍返還已收價金…」\n"
        "- **判定：有風險**。理由：未設上限。\n"
    )
    assert ev.parse_verdict(report, excerpt, PENALTY) == "risk"


def test_parse_verdict_prefers_the_full_quote_over_a_partial_one_elsewhere() -> None:
    excerpt = "甲方同意按第四條第一項第一款計付貸款利息，甲方並得隨時償還貸款或結清帳戶，無須支付違約金。"
    report = (
        "### 風險一：約定利息但未寫利率\n"
        "- **說明**：合約僅稱「按第四條第一項第一款計付貸款利息」，未見利率。\n"
        "- **判定**：有風險（中風險）。\n"
        f"### 風險二：【需你判斷】{PENALTY}\n"
        f"- **觸發條款原句**：「{excerpt}」\n"
        "- **判定**：**低風險（已檢查）**。\n"
    )
    assert ev.parse_verdict(report, excerpt, PENALTY) == "low"


def test_parse_verdict_keeps_two_themes_quoting_the_same_sentence_apart() -> None:
    price, change = "物價或法令變動一律不得調整價款", "定作人得單方變更工作而不調整報酬"
    excerpt = "本工程為總價承攬，施工期間一般物價變動不得請求調整工程款。"
    report = (
        f"1. **【需你判斷】{price}**\n   - 觸發條款：「{excerpt}」\n   - **判定結果**：**低風險（已檢查）**。\n"
        f"2. **【需你判斷】{change}**\n   - 觸發條款：「{excerpt}」\n   - **判定結果**：**有風險**。\n"
    )
    themes = (price, change)
    assert ev.parse_verdict(report, excerpt, price, other_themes=themes) == "low"
    assert ev.parse_verdict(report, excerpt, change, other_themes=themes) == "risk"


def test_sample_is_the_agreed_ten_clauses_handed_to_the_llm() -> None:
    rows = {row["id"]: row for row in ev.clause_rows()}
    sample = [rows[i] for i in ev.SAMPLE_IDS]
    assert len(sample) == 10
    # Each goes to the LLM and nothing else decides it, so the LLM's verdict is the final one.
    assert all(row["soft_rules"] and not row["hard_rules"] for row in sample)
    assert sum(row["label"] == "normal" for row in sample) == 4
    assert len({row["contract_type"] for row in sample}) == 6


def test_template_set_is_normal_clauses_handed_to_the_llm(tmp_path) -> None:
    rows = [row for row in ev.clause_rows() if row["set"] == "templates"]
    assert len(rows) == 13
    assert all(row["label"] == "normal" and row["source_kind"] == "官方定型化契約範本" for row in rows)
    # Each must reach the LLM, or the set would not test whether the LLM dismisses it.
    assert all(row["soft_rules"] and not row["hard_rules"] for row in rows)
    picked = ev._selected(ev.clause_rows(), _args(tmp_path, ids="", set="templates"))
    assert [r["id"] for r in picked] == [r["id"] for r in rows]


def _fake_gemini(url, headers, body):  # noqa: ANN001
    # Judge every flagged item low risk, quoting it the way the prompt asks.
    excerpts = re.findall(r"觸發條款：「(.+?)」", json.dumps(body, ensure_ascii=False))
    text = "\n".join(f"- 引述「{e}」判定：低風險（已檢查）。" for e in excerpts) or "沒有需判斷的項目。"
    return {
        "candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}],
        "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20},
    }


def _args(tmp_path, **overrides) -> argparse.Namespace:
    values = dict(
        model="gemini-test", provider="gemini", runs=2, rpm=60000, temperature=0.0,
        ids="H-lease-1,H-lease-2", all=False, out_dir=str(tmp_path / "out"), resume="",
        reasoning_effort="", timeout=120.0, set="",
    )
    values.update(overrides)
    return argparse.Namespace(**values)


def test_openai_compatible_provider_reads_env_and_passes_settings(tmp_path, monkeypatch) -> None:
    calls = []

    def fake_openai(url, headers, body):  # noqa: ANN001
        calls.append((url, headers, body))
        excerpts = re.findall(r"觸發條款：「(.+?)」", json.dumps(body, ensure_ascii=False))
        text = "\n".join(f"- 引述「{e}」判定：有風險。" for e in excerpts)
        return {"choices": [{"message": {"content": text}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 10}}

    monkeypatch.setattr(llm, "_post_json", fake_openai)
    monkeypatch.setenv("LCA_OPENAI_API_KEY", "fake-openai-key")
    monkeypatch.setenv("LCA_OPENAI_MODEL", "z-ai/glm-test")
    monkeypatch.setenv("LCA_OPENAI_BASE_URL", "https://example.test/v1")
    args = _args(tmp_path, provider="openai", model="", runs=1, ids="H-lease-2", reasoning_effort="low")

    folder = ev.run(args)
    summary = ev.score(folder)

    url, headers, body = calls[0]
    assert url == "https://example.test/v1/chat/completions"
    assert headers["Authorization"] == "Bearer fake-openai-key"
    assert body["model"] == "z-ai/glm-test" and body["reasoning_effort"] == "low"
    assert "z-ai_glm-test" in folder.name
    record = json.loads(next((folder / "raw").glob("*.json")).read_text(encoding="utf-8"))
    assert record["usage"]["prompt_tokens"] > 0  # OpenAI usage is counted too
    assert "fake-openai-key" not in json.dumps(record, ensure_ascii=False)
    # H-lease-2 is normal; this fake model keeps it as a risk, a false alarm.
    assert summary["sets"]["heldout"]["llm"]["kept_false_alarm"] == ["H-lease-2"]


def test_with_timeout_overrides_the_products_fixed_timeout() -> None:
    seen = []
    patched = ev.with_timeout(lambda request, timeout: seen.append(timeout), 240.0)
    patched("request", timeout=120)  # how llm._post_json calls it
    assert seen == [240.0]


def test_run_and_score_end_to_end(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(llm, "_post_json", _fake_gemini)
    monkeypatch.setenv("LCA_GEMINI_API_KEY", "fake-key")
    args = _args(tmp_path)

    folder = ev.run(args)
    summary = ev.score(folder)

    assert llm._post_json is _fake_gemini  # the throttle wrapper is removed after the run
    assert len(list((folder / "raw").glob("*.json"))) == 4  # 2 clauses x 2 runs
    held = summary["sets"]["heldout"]
    # H-lease-1 is a risk clause the fake model dismissed; H-lease-2 is normal and correctly dismissed.
    assert held["llm"]["wrongly_dismissed"] == ["H-lease-1"]
    assert held["llm"]["correctly_dismissed"] == ["H-lease-2"]
    assert held["llm"]["stable"] == 2 and held["llm"]["run_clauses"] == 2
    assert held["with_llm"]["normal_false_alarm"] == 0
    assert "系統層評測" in (folder / "summary.md").read_text(encoding="utf-8")

    args.resume = str(folder)  # a resumed run skips saved replies
    ev.run(args)
    assert len(list((folder / "raw").glob("*.json"))) == 4
