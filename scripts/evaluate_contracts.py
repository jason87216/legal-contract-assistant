"""Score the rules on whole contracts built from exam questions (eval/contract_testset/).

    python -m scripts.evaluate_contracts [--out reports/contract_testset.md]

Each contract runs through the rules of its type, as in the app. Scoring is per
labeled clause (manifest.jsonl, "planted"):
- a risk clause is caught when a rule's pattern match overlaps it;
- a normal clause has a false alarm when any rule's match overlaps it;
- a match in unlabeled text also counts as a false alarm (the rest of each
  contract was written to be fair, and the user labeled the extra sentences
  found on review).
Matches that lie only inside an article heading are ignored, so a heading such
as 「第五條（違約金）」 neither catches nor misses anything. "missing" rules are
listed but not scored. The contract-level risk level is listed, not scored:
no expected level was labeled.

First scored on 2026-11-27 with the rules unchanged; the rules were then
changed to fix the misses and false alarms, so this is now a tuning set.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from scripts.evaluate import ROOT
from src.legal_contract_assistant.contract_review import detect_missing_items, estimate_risk_level
from src.legal_contract_assistant.review_rules import load_seed_review_rules, rules_for_contract_type

SET_DIR = ROOT / "eval" / "contract_testset"
HEADING = re.compile(r"^\s*第[一二三四五六七八九十百零]+條[^\n]*$", re.M)
SOURCES = {"direct": "Antigravity 自寫", "extra": "額外句子"}


def load_manifest(set_dir: Path = SET_DIR) -> list[dict[str, Any]]:
    lines = (set_dir / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def contract_text(row: dict[str, Any], set_dir: Path = SET_DIR) -> str:
    return (set_dir / "contracts" / f"{row['id']}.txt").read_text(encoding="utf-8")


def score_contract(row: dict[str, Any], text: str, rules) -> dict[str, Any]:
    heads = [(m.start(), m.end()) for m in HEADING.finditer(text)]
    spans = [(text.find(c["text"]), text.find(c["text"]) + len(c["text"])) for c in row["planted"]]
    flagged: list[set[str]] = [set() for _ in spans]
    unlabeled, missing = [], []
    llm_review = {rule.rule_id for rule in rules if rule.llm_review}
    for rule in rules_for_contract_type(rules, row["contract_type"]):
        if rule.search(text) is None:
            continue
        if rule.kind == "missing":
            missing.append(rule.rule_id)
            continue
        for m in re.finditer(rule.pattern, text):
            s, e = m.start(), m.end()
            if any(a <= s and e <= b for a, b in heads):
                continue
            hit = [k for k, (a, b) in enumerate(spans) if s < b and e > a]
            for k in hit:
                flagged[k].add(rule.rule_id)
            if not hit:
                unlabeled.append({"rule": rule.rule_id, "excerpt": text[max(0, s - 15):e + 15].replace("\n", " "),
                                  "llm_review": rule.rule_id in llm_review})
    level, _ = estimate_risk_level(text, row["contract_type"], detect_missing_items(text, row["contract_type"]))
    clauses = [
        {"seed": c["seed"], "label": c["label"], "text": c["text"], "fired": sorted(f),
         "outcome": _outcome(c["label"], f, llm_review)}
        for c, f in zip(row["planted"], flagged)
    ]
    return {"id": row["id"], "kind": row["kind"], "contract_type": row["contract_type"], "level": level,
            "clauses": clauses, "unlabeled": unlabeled, "missing": missing}


def _outcome(label: str, fired: set[str], llm_review: set[str]) -> str:
    """llm_review rules only flag wording for the model: a normal clause flagged
    by them alone is "llm_review", not a false alarm."""
    if label == "risk":
        return "caught" if fired else "missed"
    if not fired:
        return "clean"
    return "llm_review" if fired <= llm_review else "false_alarm"


def evaluate_contracts(set_dir: Path = SET_DIR) -> dict[str, Any]:
    rules = load_seed_review_rules()
    rows = [score_contract(row, contract_text(row, set_dir), rules) for row in load_manifest(set_dir)]
    tally: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        for c in r["clauses"]:
            src = SOURCES.get(c["seed"], "種子")
            for group in ("全部", "類別:" + r["kind"], "來源:" + src, "類型:" + r["contract_type"]):
                tally[(group, c["label"])][0] += c["outcome"] in ("caught", "false_alarm")
                tally[(group, c["label"])][1] += 1
    return {"rows": rows, "tally": dict(tally),
            "unlabeled_hits": sum(1 for r in rows for u in r["unlabeled"] if not u["llm_review"]),
            "unlabeled_llm_review": sum(1 for r in rows for u in r["unlabeled"] if u["llm_review"]),
            "normal_llm_review": sum(1 for r in rows for c in r["clauses"] if c["outcome"] == "llm_review")}


def _cell(tally, key) -> str:
    hit, total = tally.get(key, (0, 0))
    return f"{hit}/{total}" if total else "—"


def to_markdown(result: dict[str, Any]) -> str:
    tally = result["tally"]
    groups = list(dict.fromkeys(g for g, _ in sorted(tally, key=lambda k: (k[0] != "全部", k[0]))))
    out = ["# 題庫合約評測", "",
           "整份合約跑該類型的規則，逐條計分已標註的條款。只出現在條次標題的字眼不計。2026-11-27 第一次計分後依結果調整過規則，屬調整集。", "",
           "| 分組 | 風險條款被抓到 | 正常條款誤報 |", "| --- | --- | --- |"]
    out += [f"| {g} | {_cell(tally, (g, 'risk'))} | {_cell(tally, (g, 'normal'))} |" for g in groups]
    out += ["", f"未標註文字中的規則觸發（視為誤報）：{result['unlabeled_hits']} 處"]
    out += ["", "違約金、賠償、沒收、遲延利息等規則（llm_review）只負責標出、由 LLM 判斷，不算誤報；沒有 LLM 時照規則列為風險。"
            f"被它們標出的：正常條款 {result.get('normal_llm_review', 0)} 條、未標註文字 {result.get('unlabeled_llm_review', 0)} 處。"]
    problems = [(r["id"], c) for r in result["rows"] for c in r["clauses"] if c["outcome"] in ("missed", "false_alarm")]
    if problems:
        out += ["", "## 漏抓與誤報", ""]
        out += [f"- **{i}**（{c['seed']}）{'漏抓' if c['outcome'] == 'missed' else '誤報 ' + '、'.join(c['fired'])}：{c['text']}"
                for i, c in problems]
    extra = [(r["id"], u) for r in result["rows"] for u in r["unlabeled"] if not u["llm_review"]]
    if extra:
        out += ["", "## 未標註文字的觸發", ""] + [f"- {i}：{u['rule']}：…{u['excerpt']}…" for i, u in extra]
    out += ["", "## 整份合約的等級（沒有標註預期等級，只列出）", "",
            "| 合約 | 類別 | 標為風險的條款 | 程式判定 | 「缺少某約定」規則（不計分） |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {r['id']} | {r['kind']} | {sum(c['label'] == 'risk' for c in r['clauses'])} | {r['level']} "
            f"| {'、'.join(r['missing']) or '—'} |" for r in result["rows"]]
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--set-dir", default=str(SET_DIR))
    parser.add_argument("--out", default=str(ROOT / "reports" / "contract_testset.md"))
    args = parser.parse_args()
    markdown = to_markdown(evaluate_contracts(Path(args.set_dir)))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(markdown, encoding="utf-8")
    print(markdown)


if __name__ == "__main__":
    main()
