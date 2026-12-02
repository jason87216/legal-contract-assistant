import { ChangeEvent, FormEvent, useEffect, useState } from "react";

type ProviderId = "openai" | "openrouter" | "llama_cpp" | "ollama" | "anthropic" | "gemini";
type ContractType = "auto" | "sale" | "labor" | "lease" | "work" | "mandate" | "loan";
type ReviewPerspective = "neutral" | "party_a" | "party_b";

type ProviderState = {
  provider: ProviderId;
  label: string;
  configured: boolean;
  api_key_mask: string | null;
  base_url: string;
  model: string;
  models: string[];
};

type HealthResponse = {
  status: string;
  version: string;
};

type ReviewResponse = {
  markdown: string;
  contract_type: string;
  contract_type_label: string;
  risk_level: string;
  review_mode: "ai_review" | "rule_screening";
  llm_review_count: number;
  risk_themes: string[];
  generation: {
    provider: string;
    model: string;
    used_llm: boolean;
    long_contract: boolean;
    max_output_tokens: number;
    stop_reason: string | null;
    warning: string | null;
    status: "dry_run" | "completed" | "warning";
  };
  related_articles: Array<{
    citation: string;
    source_url: string;
  }>;
};

const CONTRACT_TYPES: Array<{ value: ContractType; label: string }> = [
  { value: "auto", label: "不指定模式" },
  { value: "sale", label: "買賣合約" },
  { value: "labor", label: "勞動合約" },
  { value: "lease", label: "租賃合約" },
  { value: "work", label: "承攬合約" },
  { value: "mandate", label: "委任合約" },
  { value: "loan", label: "借貸合約" },
];

const REVIEW_PERSPECTIVES: Array<{ value: ReviewPerspective; label: string }> = [
  { value: "neutral", label: "中立審查" },
  { value: "party_a", label: "甲方立場" },
  { value: "party_b", label: "乙方立場" },
];

function App() {
  const [providers, setProviders] = useState<ProviderState[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<ProviderId>("openai");
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [model, setModel] = useState("");
  const [longContract, setLongContract] = useState(false);
  const [contractType, setContractType] = useState<ContractType>("auto");
  const [reviewPerspective, setReviewPerspective] = useState<ReviewPerspective>("neutral");
  const [contractText, setContractText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [useLlm, setUseLlm] = useState(false);
  const [result, setResult] = useState<ReviewResponse | null>(null);
  const [status, setStatus] = useState("尚未審查");
  const [reviewError, setReviewError] = useState("");
  const [loading, setLoading] = useState(false);
  const [appVersion, setAppVersion] = useState("");

  const currentProvider = providers.find((item) => item.provider === selectedProvider);

  useEffect(() => {
    void refreshHealth();
    void refreshSettings();
  }, []);

  useEffect(() => {
    if (currentProvider) {
      setBaseUrl(currentProvider.base_url);
      setModel(currentProvider.model);
      setApiKey("");
    }
  }, [currentProvider?.provider]);

  async function refreshHealth() {
    try {
      const response = await fetch("/api/health");
      if (!response.ok) throw new Error();
      const data = (await response.json()) as HealthResponse;
      setAppVersion(data.version || "");
    } catch {
      setStatus("無法取得服務狀態");
    }
  }

  async function refreshSettings() {
    try {
      const response = await fetch("/api/settings");
      if (!response.ok) throw new Error();
      const data = await response.json();
      const normalizedProviders = (data.providers ?? []).map((item: Partial<ProviderState>) => ({
        ...item,
        models: item.models ?? (item.model ? [item.model] : []),
      })) as ProviderState[];
      setProviders(normalizedProviders);
      if (normalizedProviders.length > 0 && !normalizedProviders.some((item) => item.provider === selectedProvider)) {
        setSelectedProvider(normalizedProviders[0].provider);
      }
    } catch {
      setStatus("無法讀取供應商設定");
    }
  }

  async function readJsonBody(response: Response): Promise<Record<string, unknown>> {
    const raw = await response.text();
    if (!raw) return {};
    try {
      const parsed: unknown = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? (parsed as Record<string, unknown>) : {};
    } catch {
      return {};
    }
  }

  async function updateProvider(response: Response, failureMessage: string) {
    const data = await readJsonBody(response);
    if (!response.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : `${failureMessage}（HTTP ${response.status}）`);
    }
    const provider = data.provider as ProviderState | undefined;
    if (!provider) {
      throw new Error(failureMessage);
    }
    setProviders((items) => items.map((item) => item.provider === provider.provider ? provider : item));
    setBaseUrl(provider.base_url);
    setModel(provider.model);
    setApiKey("");
  }

  async function saveProvider(event: FormEvent) {
    event.preventDefault();
    setStatus("正在保存 API 設定...");
    try {
      const response = await fetch("/api/settings/provider", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider: selectedProvider, api_key: apiKey, base_url: baseUrl, model }),
      });
      await updateProvider(response, "API 設定保存失敗");
      setStatus("API 設定已保存");
    } catch (error) {
      setStatus(error instanceof Error ? `API 設定保存失敗：${error.message}` : "API 設定保存失敗");
    }
  }

  async function clearProvider() {
    setStatus("正在清除 API key...");
    try {
      const response = await fetch(`/api/settings/provider/${selectedProvider}`, { method: "DELETE" });
      await updateProvider(response, "API key 清除失敗");
      setStatus("API key 已清除");
    } catch (error) {
      setStatus(error instanceof Error ? `API key 清除失敗：${error.message}` : "API key 清除失敗");
    }
  }

  async function submitReview(event: FormEvent) {
    event.preventDefault();
    setResult(null);
    setReviewError("");
    setLoading(true);
    setStatus("正在產生審查報告...");
    try {
      if (useLlm && apiKey.trim()) {
        throw new Error("API key 已輸入但尚未保存；請先按左側「保存設定」再開始審查。");
      }
      if (useLlm && currentProvider && baseUrl.trim() !== currentProvider.base_url) {
        throw new Error("Base URL 已修改但尚未保存；請先按左側「保存設定」再開始審查。");
      }

      const formData = new FormData();
      formData.set("text", contractText);
      formData.set("contract_type", contractType);
      formData.set("review_perspective", reviewPerspective);
      formData.set("provider", selectedProvider);
      formData.set("model", model);
      formData.set("long_contract", String(longContract));
      formData.set("use_llm", String(useLlm));
      if (selectedFile) formData.set("file", selectedFile);

      const response = await fetch("/api/review", { method: "POST", body: formData });
      const data = await readJsonBody(response);
      if (!response.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : `HTTP ${response.status}`);
      }
      const review = normalizeReviewResponse(data as Partial<ReviewResponse>);
      setResult(review);
      setStatus(review.review_mode === "ai_review"
        ? (review.generation.warning ? "AI 審查完成（含生成警告）" : "AI 審查完成")
        : "規則初篩完成（未呼叫模型）");
    } catch (error) {
      setResult(null);
      setStatus("審查失敗");
      setReviewError(error instanceof Error ? error.message : "無法取得審查報告");
    } finally {
      setLoading(false);
    }
  }

  function normalizeReviewResponse(data: Partial<ReviewResponse>): ReviewResponse {
    return {
      markdown: data.markdown ?? "",
      contract_type: data.contract_type ?? contractType,
      contract_type_label: data.contract_type_label ?? contractType,
      risk_level: data.risk_level ?? "unknown",
      review_mode: data.review_mode ?? (data.generation?.used_llm ? "ai_review" : "rule_screening"),
      llm_review_count: data.llm_review_count ?? 0,
      risk_themes: data.risk_themes ?? [],
      related_articles: data.related_articles ?? [],
      generation: data.generation ?? {
        provider: selectedProvider,
        model: model || "unknown",
        used_llm: false,
        long_contract: longContract,
        max_output_tokens: 8192,
        stop_reason: "missing_generation_status",
        warning: "後端未回傳 generation 狀態；請關閉目前的 start-gui.ps1 視窗後重新啟動，確保載入新版後端。",
        status: "warning",
      },
    };
  }

  function onFileChange(event: ChangeEvent<HTMLInputElement>) {
    setSelectedFile(event.target.files?.[0] ?? null);
  }

  async function copyReport() {
    if (!result) return;
    try {
      await navigator.clipboard.writeText(result.markdown);
      setStatus("已複製 Markdown 報告");
    } catch {
      setStatus("無法複製 Markdown 報告");
    }
  }

  function downloadReport() {
    if (!result) return;
    const blob = new Blob([result.markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "contract-review-report.md";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <main className="shell">
      <section className="hero">
        <p className="eyebrow">Local Taiwan Contract Review Agent</p>
        <h1>台灣合約審查 Agent</h1>
        {appVersion ? <p className="version-label">版本 {appVersion}</p> : null}
        <p>
          以本地 SQLite 法條與規則為基礎，可選擇 API 模型產生 Markdown
          審查報告。API key 僅保存於本機 .env。
        </p>
      </section>

      <section className="panel grid-two">
        <form onSubmit={saveProvider} className="card">
          <h2>API 設定</h2>
          <label>
            模型供應商
            <select
              value={selectedProvider}
              onChange={(event) => setSelectedProvider(event.target.value as ProviderId)}
            >
              {providers.map((provider) => (
                <option key={provider.provider} value={provider.provider}>
                  {provider.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            API key
            <input
              type="password"
              value={apiKey}
              placeholder={
                currentProvider?.configured
                  ? `已設定 ${currentProvider.api_key_mask}`
                  : "貼上 API key"
              }
              onChange={(event) => setApiKey(event.target.value)}
            />
          </label>
          <label>
            Base URL
            <input value={baseUrl} onChange={(event) => setBaseUrl(event.target.value)} />
          </label>
          <label>
            常用模型
            <select value={model} onChange={(event) => setModel(event.target.value)}>
              {(currentProvider?.models ?? []).map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
              {model && !(currentProvider?.models ?? []).includes(model) ? (
                <option value={model}>{model}</option>
              ) : null}
            </select>
          </label>
          <label>
            自訂模型名稱
            <input
              value={model}
              placeholder="可手動輸入供應商支援的新模型名"
              onChange={(event) => setModel(event.target.value)}
            />
          </label>
          <div className="button-row">
            <button type="submit">保存設定</button>
            <button type="button" className="ghost" onClick={clearProvider}>
              清除 key
            </button>
          </div>
        </form>

        <form onSubmit={submitReview} className="card review-form">
          <h2>合約輸入</h2>
          <label>
            合約模式
            <select
              value={contractType}
              onChange={(event) => setContractType(event.target.value as ContractType)}
            >
              {CONTRACT_TYPES.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            審查立場
            <select
              value={reviewPerspective}
              onChange={(event) => setReviewPerspective(event.target.value as ReviewPerspective)}
            >
              {REVIEW_PERSPECTIVES.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            合約檔案上傳（TXT／PDF／DOCX，最多 8 MB）
            <input type="file" accept=".txt,.pdf,.docx,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={onFileChange} />
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={useLlm}
              onChange={(event) => setUseLlm(event.target.checked)}
            />
            使用 API 模型產生報告；未勾選時使用本地 dry-run 報告。
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={longContract}
              onChange={(event) => setLongContract(event.target.checked)}
            />
            長合約模式：使用此供應商的高輸出上限；免費模型仍可能因平台限制被截斷。
          </label>
          <label>
            合約文字
            <textarea
              value={contractText}
              onChange={(event) => setContractText(event.target.value)}
              placeholder="貼上合約全文，或上傳 TXT／PDF／DOCX（掃描 PDF 暫不支援）。"
            />
          </label>
          <button type="submit" disabled={loading}>
            {loading ? "審查中..." : "產生審查報告"}
          </button>
        </form>
      </section>

      <section className="panel result-panel">
        <div className="result-heading">
          <div>
            <p className="eyebrow">Status</p>
            <h2>{status}</h2>
          </div>
          <div className="button-row">
            <button type="button" className="ghost" onClick={copyReport} disabled={!result}>
              複製
            </button>
            <button type="button" className="ghost" onClick={downloadReport} disabled={!result}>
              下載 .md
            </button>
          </div>
        </div>
        {result ? (
          <>
            <div className="summary-strip">
              <span>{result.review_mode === "ai_review"
                ? `模式：AI 審查（${result.generation.provider}/${result.generation.model}）`
                : "模式：規則初篩（dry-run）"}</span>
              <span>{result.contract_type_label}</span>
              <span>規則初篩風險：{result.risk_level}{result.llm_review_count > 0
                ? `（含 ${result.llm_review_count} 項待判斷條款，以報告結論與人工複核為準）`
                : ""}</span>
              <span>{result.related_articles.length} 個法條引用</span>
            </div>
            {result.generation.warning ? (
              <p className="warning-box">{result.generation.warning}</p>
            ) : null}
            <pre className="markdown-preview">{result.markdown}</pre>
          </>
        ) : reviewError ? (
          <p className="warning-box" role="alert">{reviewError}</p>
        ) : (
          <p className="empty-state">設定模型、輸入合約後，審查報告會顯示在這裡。</p>
        )}
      </section>
    </main>
  );
}

export default App;
