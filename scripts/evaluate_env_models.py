"""Use configured models with the existing evaluator; leave its source unchanged."""
from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from dotenv import dotenv_values
from scripts import evaluate_llm as ev
from src.legal_contract_assistant import llm


def bridge_usage(payload):
    if "usageMetadata" not in payload and "usage" in payload:
        usage = payload["usage"]
        payload = {**payload, "usageMetadata": {
            "promptTokenCount": usage.get("prompt_tokens", 0),
            "candidatesTokenCount": usage.get("completion_tokens", 0),
        }}
    return payload


def openai_baseline(model, key, contract, temperature, base_url):
    payload = llm._post_json(
        f"{base_url.rstrip('/')}/chat/completions",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        body={"model": model, "messages": [
            {"role": "system", "content": ev.BASELINE_SYSTEM},
            {"role": "user", "content": ev.BASELINE_TASK.format(contract=contract)},
        ], "temperature": temperature, "max_tokens": 8192},
    )
    choice = (payload.get("choices") or [{}])[0]
    content = (choice.get("message") or {}).get("content") or ""
    if not content.strip():
        raise RuntimeError(f"No final baseline text; finish_reason={choice.get('finish_reason')}")
    return content


def self_check():
    payload = bridge_usage({"usage": {"prompt_tokens": 12, "completion_tokens": 7}})
    assert payload["usageMetadata"] == {"promptTokenCount": 12, "candidatesTokenCount": 7}
    captured = []
    original = llm._post_json
    def fake_post(url, headers, body):
        captured.append((url, headers, body))
        return {"choices": [{"message": {"content": "checked"}, "finish_reason": "stop"}]}
    llm._post_json = fake_post
    try:
        assert openai_baseline("from-env", "fake-key", "sample", 0.2, "https://example.test/v1") == "checked"
        url, headers, body = captured[0]
        assert url == "https://example.test/v1/chat/completions"
        assert headers["Authorization"] == "Bearer fake-key"
        assert body["model"] == "from-env" and body["messages"][1]["content"] == ev.BASELINE_TASK.format(contract="sample")
        assert "fake-key" not in url and "fake-key" not in json.dumps(body)
    finally:
        llm._post_json = original
    print("self-check passed (no network, no credentials)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("gemini", "nvidia"))
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--cases", default=str(ev.CASES_FILE))
    parser.add_argument("--resume", default="")
    parser.add_argument("--out-dir", default=str(ROOT / "reports" / "model_comparison_2026-12"))
    parser.add_argument("--rpm", type=float, default=8.0)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--reasoning-effort", choices=("low", "high", "max"))
    args = parser.parse_args()
    if args.self_check:
        self_check()
        return
    if not args.provider:
        parser.error("--provider is required")
    values = dotenv_values(ROOT / ".env")
    prefix = "LCA_GEMINI" if args.provider == "gemini" else "LCA_OPENAI"
    def setting(suffix):
        name = f"{prefix}_{suffix}"
        return values.get(name) or os.environ.get(name) or ""
    key, args.model = setting("API_KEY"), setting("MODEL")
    base_url = setting("BASE_URL") or (ev.GEMINI_URL if args.provider == "gemini" else "")
    if not key or not args.model or not base_url:
        raise SystemExit(f"Missing {prefix} API_KEY, MODEL or BASE_URL setting")
    parsed = urlsplit(base_url)
    host = "generativelanguage.googleapis.com" if args.provider == "gemini" else "integrate.api.nvidia.com"
    if parsed.scheme != "https" or parsed.hostname != host or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise SystemExit("Configured endpoint is not the expected official provider endpoint")
    secrets = [v for k, v in values.items() if v and ("API_KEY" in k or "TOKEN" in k)] + [key]
    selected = ev.load_selected_cases(Path(args.cases))[:args.limit or None]
    resuming = bool(args.resume)
    folder = Path(args.resume) if resuming else Path(args.out_dir) / (
        f"{datetime.now():%Y%m%d-%H%M%S}-{args.provider}-{args.model.replace('/', '_')}"
    )
    folder.mkdir(parents=True, exist_ok=True)
    if resuming:
        meta_path = folder / "run.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta["model"] != args.model or meta["provider"] != args.provider or meta["temperature"] != args.temperature:
            raise SystemExit("Resume would mix model/provider/temperature settings")
        history = meta.setdefault("extensions", [])
        history.append({"previous_cases": meta["cases"], "previous_runs": meta["runs"], "at": datetime.now().isoformat(timespec="seconds")})
        meta.update(cases=[c["case_id"] for c in selected], runs=args.runs)
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (folder / "transport.json").write_text(json.dumps({
        "provider": args.provider, "model": args.model, "base_url": base_url,
        "model_setting": f"{prefix}_MODEL", "configuration_source": ".env then process environment",
        "adapter": "Existing evaluator and prompts; existing provider classes; OpenAI token usage mapped to evaluator fields",
        "timeout_seconds": args.timeout,
        "reasoning_effort": args.reasoning_effort or "provider default",
        "scorer_changed": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    original_post = llm._post_json
    original_urlopen = llm.urlopen
    llm.urlopen = lambda request, timeout=120: original_urlopen(request, timeout=args.timeout)
    def checked_post(url, headers, body):
        started = time.monotonic()
        if args.provider == "nvidia" and args.reasoning_effort:
            body = {**body, "reasoning_effort": args.reasoning_effort}
        try:
            payload = original_post(url, headers, body)
        except Exception as error:
            if any(secret in str(error) for secret in secrets):
                raise SystemExit("Sensitive data detected in exception; content withheld") from None
            event = {"at": datetime.now().isoformat(timespec="seconds"), "success": False,
                     "seconds": round(time.monotonic() - started, 3),
                     "error_type": type(error).__name__,
                     "http_status": getattr(error.__cause__, "code", None)}
            with (folder / "api_calls.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(event) + "\n")
            raise
        serialized = json.dumps(payload, ensure_ascii=False)
        if any(secret in serialized for secret in secrets) or re.search(r"key=|AIza[0-9A-Za-z_-]{20,}|nvapi-[0-9A-Za-z_-]{20,}", serialized):
            raise SystemExit("Sensitive pattern detected in response; content withheld")
        event = {"at": datetime.now().isoformat(timespec="seconds"), "success": True,
                 "response_model": payload.get("modelVersion", payload.get("model")),
                 "seconds": round(time.monotonic() - started, 3),
                 "finish_reason": (payload.get("candidates") or [{}])[0].get("finishReason") if "candidates" in payload else (payload.get("choices") or [{}])[0].get("finish_reason"),
                 "usage": payload.get("usageMetadata", payload.get("usage", {}))}
        with (folder / "api_calls.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + "\n")
        return bridge_usage(payload)
    llm._post_json = checked_post
    ev.read_api_key = lambda: key
    ev.GEMINI_URL = base_url
    def factory(config, api_key, tool_runner=None):
        config = replace(config, provider="gemini" if args.provider == "gemini" else "openai", base_url=base_url)
        cls = llm.GeminiLLMProvider if args.provider == "gemini" else llm.OpenAICompatibleLLMProvider
        return cls(config, api_key=api_key, tool_runner=tool_runner)
    ev.GeminiLLMProvider = factory
    if args.provider == "nvidia":
        ev._baseline_report = lambda model, api_key, contract, temperature: openai_baseline(model, api_key, contract, temperature, base_url)
    args.resume, args.skip_baseline, args.no_tools = str(folder), False, False
    os.environ.setdefault("HF_HOME", str(ROOT / ".cache" / "huggingface"))
    print(json.dumps({"started": str(folder), "provider": args.provider, "model": args.model, "cases": len(selected), "runs": args.runs}, ensure_ascii=False), flush=True)
    result = ev.run(args)
    print(ev.to_markdown(ev.score(result)), flush=True)
    print(f"saved: {result}", flush=True)


if __name__ == "__main__":
    main()
