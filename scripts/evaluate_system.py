"""System-level evaluation: the judgment a user finally sees, rules plus the LLM.

Every judgment clause (eval/judgment_clauses.jsonl = tuning set,
eval/judgment_heldout.jsonl = held-out set; scored separately) gets a final
verdict:
- a non-llm_review rule fires -> risk (the rules decide, no model call);
- only llm_review rules fire (penalty, compensation, forfeiture, late
  interest) -> the LLM's verdict on those items;
- no rule fires -> normal.
"missing" rules are left out as in evaluate_judgments, since one clause never
holds the rest of a contract. Clauses labelled rule_scope "skip" are not scored.

Only the clauses handed to the LLM are sent to the model. Each one runs through
the product flow unchanged (build_context, the Gemini provider, its prompt and
statute tools), so the prompt also carries the "not stated" items a lone clause
triggers; they do not affect the score, which reads only the verdict on the
【需你判斷】 items. The verdict is read from the report (parse_verdict): right
after the rule theme and after the quoted trigger text, the first of 有風險 /
低風險 (or 沒有風險 / 無風險), questions such as 有沒有風險 excluded. Reports
where it cannot be found, or where two places disagree, are listed, not guessed.
Checked against the 42 items hand-sorted from the 2026-12-01 Gemini run: all agree.

    python -m scripts.evaluate_system run [--runs 2] [--ids A,B | --set templates | --all]
    python -m scripts.evaluate_system run --provider openai --reasoning-effort low --timeout 240
    python -m scripts.evaluate_system score reports/system_eval/<run folder>

--provider openai uses any OpenAI-compatible endpoint set in LCA_OPENAI_BASE_URL,
LCA_OPENAI_MODEL and LCA_OPENAI_API_KEY (environment or .env; the key may be
left out for a localhost server such as Ollama or LM Studio).

By default the run covers SAMPLE_IDS (10 clauses agreed with the user on
2026-12-01) twice; --all covers every clause handed to the LLM.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from scripts.evaluate import ROOT
from scripts.evaluate_judgments import fired_rules, load_clauses
from scripts.evaluate_llm import RecordingTool, Throttle, read_api_key
from src.legal_contract_assistant import llm
from src.legal_contract_assistant.contract_review import ContractReviewService
from src.legal_contract_assistant.llm import (
    GeminiLLMProvider,
    ModelConfig,
    NoopLLMProvider,
    OpenAICompatibleLLMProvider,
)
from src.legal_contract_assistant.review_rules import load_seed_review_rules
from src.legal_contract_assistant.statute_tools import StatuteRetrievalTool

SETS = {
    "tuning": ROOT / "eval" / "judgment_clauses.jsonl",
    "heldout": ROOT / "eval" / "judgment_heldout.jsonl",
    # Penalty-type clauses from official model contracts; all normal (added 2026-12-01).
    "templates": ROOT / "eval" / "template_clauses.jsonl",
    # Lawful wordings that hard rules flagged before 2026-12-01; labels checked by the user.
    "probes": ROOT / "eval" / "lawful_probes.jsonl",
}
SET_NAMES = {
    "tuning": "調整集（第一批判決條款）",
    "heldout": "保留測試集（第二批判決條款）",
    "templates": "範本集（官方定型化契約範本條款，全為正常）",
    "probes": "合法寫法集（自擬，原本被一般規則誤判，全為正常）",
}
# All four normal clauses handed to the LLM, plus one risk clause per contract
# type that only llm_review rules flag (held-out set first; it has no loan clause).
SAMPLE_IDS = (
    "H-lease-2", "H-lease-4", "H-work-7", "H-work-9",
    "H-lease-1", "H-work-2", "H-labor-1", "H-sale-3", "H-mandate-3", "loan_05",
)

_NOISE = re.compile(r"[\s*`>#|_~「」『』\"“”…\.。，,：:；;、（）()\-—]")
# 有沒有風險 / 是否有風險 / 有無風險 are questions, not verdicts.
_VERDICT = re.compile(r"低風險|(?<!有)沒有風險|(?<!有)無風險|(?<![否沒])有風險")


def _flat(text: str) -> str:
    return _NOISE.sub("", text)


def _verdicts_after(flat: str, anchor: str, reach: int) -> set[str]:
    found = set()
    start = 0
    while anchor and (pos := flat.find(anchor, start)) != -1:
        match = _VERDICT.search(flat[pos + len(anchor): pos + reach])
        if match:
            found.add("risk" if match.group() == "有風險" else "low")
        start = pos + 1
    return found


def parse_verdict(report: str, excerpt: str, theme: str = "", window: int = 60) -> str:
    """'risk', 'low', 'unparsed' (no verdict found) or 'conflict'.

    Looks after the quoted trigger text, and right after the rule theme, where
    Gemini usually puts the verdict on the item heading. Every place found must
    agree; otherwise the item is a conflict for a person to read.
    """
    flat, key = _flat(report), _flat(excerpt)
    verdicts = _verdicts_after(flat, key[:12], len(key) + window)
    flat_theme = _flat(theme)
    verdicts |= _verdicts_after(flat, flat_theme, len(flat_theme) + 20)
    if len(verdicts) == 1:
        return verdicts.pop()
    return "conflict" if verdicts else "unparsed"


def clause_rows() -> list[dict[str, Any]]:
    rules = load_seed_review_rules()
    rows = []
    for set_name, path in SETS.items():
        for clause in load_clauses(path):
            if clause["rule_scope"] == "skip":
                continue
            fired = fired_rules(clause, rules)
            rows.append({
                **clause,
                "set": set_name,
                "hard_rules": sorted(rid for rid, rule in fired.items() if not rule.llm_review),
                "soft_rules": sorted(rid for rid, rule in fired.items() if rule.llm_review),
            })
    return rows


def _selected(rows: list[dict[str, Any]], args: argparse.Namespace) -> list[dict[str, Any]]:
    llm_rows = [r for r in rows if r["soft_rules"] and not r["hard_rules"]]
    if args.all:
        return llm_rows
    if getattr(args, "set", ""):
        return [r for r in llm_rows if r["set"] == args.set]
    ids = [i.strip() for i in args.ids.split(",") if i.strip()] if args.ids else list(SAMPLE_IDS)
    by_id = {r["id"]: r for r in llm_rows}
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        raise SystemExit(f"not a clause handed to the LLM: {', '.join(unknown)}")
    return [by_id[i] for i in ids]


def _env(name: str) -> str:
    """A setting from the environment, else from .env (same names as evaluate_env_models)."""
    value = os.environ.get(name, "")
    env_file = ROOT / ".env"
    if not value and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, _, raw = line.partition("=")
            if key.strip() == name:
                value = raw.strip().strip('"').strip("'")
    return value


def _provider_settings(args: argparse.Namespace) -> tuple[str, str, str | None]:
    """(api key, model, base url) for the chosen provider."""
    if args.provider == "noop":
        return "", args.model or "noop", None
    if args.provider == "gemini":
        key = read_api_key()
        if not key:
            raise SystemExit("LCA_GEMINI_API_KEY is not set (environment or .env).")
        return key, args.model or "gemini-flash-latest", None
    # Any OpenAI-compatible endpoint: NVIDIA, or a local server such as Ollama / LM Studio.
    base_url = _env("LCA_OPENAI_BASE_URL")
    model = args.model or _env("LCA_OPENAI_MODEL")
    key = _env("LCA_OPENAI_API_KEY")
    local = (urlsplit(base_url).hostname or "") in ("localhost", "127.0.0.1")
    if not base_url or not model or not (key or local):
        raise SystemExit("Set LCA_OPENAI_BASE_URL, LCA_OPENAI_MODEL and LCA_OPENAI_API_KEY (environment or .env).")
    return key or "not-needed", model, base_url


def with_timeout(urlopen, seconds: float):  # noqa: ANN001, ANN201
    """urlopen that ignores the product's fixed 120 s and waits `seconds` (slow reasoning models)."""
    return lambda request, *_, **__: urlopen(request, timeout=seconds)


def run(args: argparse.Namespace) -> Path:
    api_key, model, base_url = _provider_settings(args)
    args.model = model
    out = (
        Path(args.resume)
        if args.resume
        else Path(args.out_dir) / f"{datetime.now():%Y%m%d-%H%M%S}-{model.replace('/', '_')}"
    )
    raw_dir = out / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    throttle = Throttle(rpm=args.rpm)
    original_post, original_urlopen = llm._post_json, llm.urlopen
    effort = getattr(args, "reasoning_effort", "")
    timeout = getattr(args, "timeout", 120.0)

    def post(url: str, headers: dict[str, str], body: dict) -> dict:
        if effort and args.provider == "openai":
            body = {**body, "reasoning_effort": effort}
        payload = original_post(url, headers, body)
        if "usageMetadata" not in payload and "usage" in payload:  # OpenAI usage -> the fields Throttle counts
            usage = payload["usage"]
            payload = {**payload, "usageMetadata": {"promptTokenCount": usage.get("prompt_tokens", 0),
                                                    "candidatesTokenCount": usage.get("completion_tokens", 0)}}
        return payload

    llm._post_json = throttle.wrap(post)  # count tokens and pace every request
    llm.urlopen = with_timeout(original_urlopen, timeout)
    try:
        _run_clauses(args, api_key, base_url, out, raw_dir, throttle)
    finally:
        llm._post_json, llm.urlopen = original_post, original_urlopen
    score(out)
    return out


def _run_clauses(
    args: argparse.Namespace, api_key: str, base_url: str | None, out: Path, raw_dir: Path, throttle: Throttle
) -> None:
    service = ContractReviewService()
    service.initialize()
    selected = _selected(clause_rows(), args)
    config = ModelConfig(provider=args.provider, model=args.model, temperature=args.temperature, base_url=base_url)
    if not (out / "run.json").exists():
        (out / "run.json").write_text(json.dumps({
            "model": args.model, "provider": args.provider, "base_url": base_url, "runs": args.runs,
            "temperature": args.temperature, "reasoning_effort": getattr(args, "reasoning_effort", "") or None,
            "timeout_seconds": getattr(args, "timeout", 120.0),
            "clauses": [r["id"] for r in selected], "started": datetime.now().isoformat(timespec="seconds"),
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    for row in selected:
        context = replace(service.build_context(row["clause"], contract_type=row["contract_type"]), model_config=config)
        items = [{"rule_id": f.rule_id, "theme": f.theme, "excerpt": f.clause_excerpt}
                 for f in context.risk_findings if f.llm_review]
        for run_no in range(1, args.runs + 1):
            path = raw_dir / f"{row['set']}__{row['id']}__{run_no}.json"
            if path.exists():
                continue
            before = vars(throttle.stats).copy()
            tool = RecordingTool(StatuteRetrievalTool(service.statute_lookup))
            record: dict[str, Any] = {
                "set": row["set"], "id": row["id"], "run": run_no, "label": row["label"],
                "soft_rules": row["soft_rules"], "items": items,
            }
            try:
                if args.provider == "noop":
                    provider = NoopLLMProvider(model_config=config)
                elif args.provider == "gemini":
                    provider = GeminiLLMProvider(config, api_key=api_key, tool_runner=tool)
                else:
                    provider = OpenAICompatibleLLMProvider(config, api_key=api_key, tool_runner=tool)
                record["report"] = provider.generate_report(context)
                record["error"] = None
            except Exception as error:  # noqa: BLE001 - record and continue with the next clause
                record.update(report="", error=f"{type(error).__name__}: {error}")
            record["usage"] = {k: round(v - before[k], 2) for k, v in vars(throttle.stats).items()}
            path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"{row['id']} #{run_no}: {'ERROR ' + record['error'] if record['error'] else 'ok'}")


def _run_verdict(record: dict[str, Any]) -> str:
    """One report: risk if any flagged item is judged risky, low if all are low."""
    if record.get("error"):
        return "error"
    verdicts = [parse_verdict(record["report"], item["excerpt"], item.get("theme", "")) for item in record["items"]]
    if "risk" in verdicts:
        return "risk"
    if verdicts and all(v == "low" for v in verdicts):
        return "low"
    return "unparsed"


def score(folder: Path) -> dict[str, Any]:
    records: dict[str, list[dict[str, Any]]] = {}
    for path in sorted((folder / "raw").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        records.setdefault(record["id"], []).append(record)

    sets: dict[str, Any] = {}
    for set_name in SETS:
        rows = [r for r in clause_rows() if r["set"] == set_name]
        detail = []
        for row in rows:
            rules_verdict = "risk" if row["hard_rules"] or row["soft_rules"] else "normal"
            runs = [_run_verdict(rec) for rec in records.get(row["id"], [])]
            if row["hard_rules"] or not row["soft_rules"]:
                final = rules_verdict
            elif not runs:
                final = "not_run"
            elif len(set(runs)) == 1 and runs[0] in ("risk", "low"):
                final = "risk" if runs[0] == "risk" else "normal"
            elif all(v in ("risk", "low") for v in runs):
                final = "unstable"
            else:
                final = "unparsed"
            detail.append({"id": row["id"], "label": row["label"], "rules": rules_verdict,
                           "final": final, "runs": runs, "clause": row["clause"]})
        sets[set_name] = _summarize(detail)
    summary = {"folder": folder.name, "sets": sets}
    (folder / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "summary.md").write_text(to_markdown(summary), encoding="utf-8")
    return summary


def _summarize(detail: list[dict[str, Any]]) -> dict[str, Any]:
    def metrics(key: str) -> dict[str, int]:
        known = [d for d in detail if d[key] in ("risk", "normal")]
        return {
            "risk_caught": sum(d["label"] == "risk" and d[key] == "risk" for d in known),
            "risk_total": sum(d["label"] == "risk" for d in known),
            "normal_false_alarm": sum(d["label"] == "normal" and d[key] == "risk" for d in known),
            "normal_total": sum(d["label"] == "normal" for d in known),
            "excluded": len(detail) - len(known),
        }

    ran = [d for d in detail if d["runs"]]
    pick = lambda label, final: [d["id"] for d in ran if d["label"] == label and d["final"] == final]  # noqa: E731
    return {
        "clauses": len(detail),
        "rules_only": metrics("rules"),
        "with_llm": metrics("final"),
        "llm": {
            "run_clauses": len(ran),
            "wrongly_dismissed": pick("risk", "normal"),
            "correctly_dismissed": pick("normal", "normal"),
            "correctly_kept": pick("risk", "risk"),
            "kept_false_alarm": pick("normal", "risk"),
            "unstable": [d["id"] for d in ran if d["final"] == "unstable"],
            "unparsed": [d["id"] for d in ran if d["final"] == "unparsed"],
            "stable": sum(len(set(d["runs"])) == 1 for d in ran),
            "not_run": [d["id"] for d in detail if d["final"] == "not_run"],
        },
        "detail": detail,
    }


def _ratio(a: int, b: int) -> str:
    return f"{a}/{b}（{a / b:.0%}）" if b else "—"


def to_markdown(summary: dict[str, Any]) -> str:
    out = [
        "# 系統層評測（條款：規則＋LLM）",
        "",
        "每條條款最後呈現的判斷：一般規則觸發即為風險；只有違約金類（llm_review）規則觸發時，採用 LLM 對【需你判斷】項目的判定；"
        "沒有規則觸發為正常。只把交給 LLM 的條款送進產品流程；單條條款缺少合約其他部分，LLM 判斷時的資訊比實際合約少。"
        "判定從報告中規則主題緊接的文字與被引述的觸發原句後面讀出（排除「有沒有風險」等問句），讀不到或前後矛盾時列為無法解析，不代為推測。"
        "解析方式曾以 2026-12-01 在家 Gemini 回覆的 42 項人工整理結果核對，42 項一致。",
        "",
        f"結果資料夾：`{summary['folder']}`",
    ]
    for set_name, s in summary["sets"].items():
        r, w, m = s["rules_only"], s["with_llm"], s["llm"]
        out += [
            "",
            f"## {SET_NAMES[set_name]}，{s['clauses']} 條",
            "",
            "| 指標 | 只有規則（沒有 LLM 時的產品） | 規則＋LLM |",
            "| --- | --- | --- |",
            f"| 風險條款判為風險 | {_ratio(r['risk_caught'], r['risk_total'])} | {_ratio(w['risk_caught'], w['risk_total'])} |",
            f"| 正常條款判為風險（誤報） | {_ratio(r['normal_false_alarm'], r['normal_total'])} "
            f"| {_ratio(w['normal_false_alarm'], w['normal_total'])} |",
            f"| 不計入（未跑 LLM、不穩定或無法解析） | {r['excluded']} 條 | {w['excluded']} 條 |",
            "",
            f"LLM 判斷的條款：{m['run_clauses']} 條，每次判定都一致 {m['stable']} 條。",
            "",
            "| LLM 的判定 | 條款 |",
            "| --- | --- |",
            f"| 風險條款被判低風險（漏判） | {'、'.join(m['wrongly_dismissed']) or '—'} |",
            f"| 正常條款被判低風險（正確排除） | {'、'.join(m['correctly_dismissed']) or '—'} |",
            f"| 風險條款維持風險 | {'、'.join(m['correctly_kept']) or '—'} |",
            f"| 正常條款維持風險（誤報） | {'、'.join(m['kept_false_alarm']) or '—'} |",
            f"| 各次判定不一致 | {'、'.join(m['unstable']) or '—'} |",
            f"| 無法解析或出錯 | {'、'.join(m['unparsed']) or '—'} |",
        ]
        if m["not_run"]:
            out += ["", f"交給 LLM 但這次沒跑：{'、'.join(m['not_run'])}。"]
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="call the model on the clauses handed to it and save every reply")
    run_parser.add_argument("--provider", choices=("gemini", "openai", "noop"), default="gemini",
                            help="openai = any OpenAI-compatible endpoint from LCA_OPENAI_* (NVIDIA, Ollama ...)")
    run_parser.add_argument("--model", default="", help="default: gemini-flash-latest, or LCA_OPENAI_MODEL")
    run_parser.add_argument("--reasoning-effort", default="", help="openai only, e.g. low (NVIDIA GLM)")
    run_parser.add_argument("--timeout", type=float, default=120.0, help="seconds per request")
    run_parser.add_argument("--runs", type=int, default=2, help="runs per clause (stability)")
    run_parser.add_argument("--ids", default="", help="comma-separated clause ids instead of the default sample")
    run_parser.add_argument("--all", action="store_true", help="every clause handed to the LLM")
    run_parser.add_argument("--set", default="", choices=("", *SETS), help="every clause of one set handed to the LLM")
    run_parser.add_argument("--rpm", type=float, default=8.0, help="requests per minute")
    run_parser.add_argument("--temperature", type=float, default=0.2)
    run_parser.add_argument("--out-dir", default=str(ROOT / "reports" / "system_eval"))
    run_parser.add_argument("--resume", default="", help="continue a stopped run folder; saved replies are skipped")
    score_parser = sub.add_parser("score", help="score a saved run folder")
    score_parser.add_argument("folder")
    args = parser.parse_args()
    if args.command == "run":
        folder = run(args)
        print((folder / "summary.md").read_text(encoding="utf-8"))
        print(f"saved: {folder}")
    else:
        score(Path(args.folder))
        print((Path(args.folder) / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
