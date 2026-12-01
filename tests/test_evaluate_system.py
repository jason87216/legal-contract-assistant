import argparse
import json
import re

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
