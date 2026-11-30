param(
    [ValidateSet("standard", "rag_demo")]
    [string]$RetrievalMode = "rag_demo",

    [string]$Text = "lease repair deposit refund",

    [ValidateSet("auto", "sale", "labor", "lease")]
    [string]$ContractType = "lease",

    [string]$Url = "http://127.0.0.1:8787/api/review",

    [switch]$Pause
)

$ErrorActionPreference = "Stop"

$healthUrl = $Url -replace "/api/review$", "/api/health"

Write-Host "Target API: $Url"
Write-Host "Checking API health: $healthUrl"

try {
    $health = Invoke-RestMethod -Method Get -Uri $healthUrl
    Write-Host "API status: $($health.status), version: $($health.version)"
    Write-Host ""
}
catch {
    Write-Host "API connection failed." -ForegroundColor Red
    Write-Host "The local GUI backend is not reachable at $healthUrl"
    Write-Host "Start or restart start-gui.vbs, then run this switcher again."
    Write-Host ""
    Write-Host "Original error:"
    Write-Host $_.Exception.Message
    if ($Pause) {
        Write-Host ""
        Read-Host "Press Enter to close"
    }
    exit 1
}

$body = @{
    text = $Text
    contract_type = $ContractType
    provider = "noop"
    use_llm = "false"
    retrieval_mode = $RetrievalMode
}

try {
    $response = Invoke-RestMethod `
        -Method Post `
        -Uri $Url `
        -ContentType "application/x-www-form-urlencoded" `
        -Body $body

    $matchReasons = @($response.candidate_articles | ForEach-Object { $_.match_reason })
    $usedRagVector = $matchReasons -contains "rag_vector_similarity"

    Write-Host "Retrieval mode: $($response.generation.retrieval_mode)"
    Write-Host "RAG vector retrieval: $(if ($usedRagVector) { 'YES' } else { 'NO' })"
    Write-Host "Contract type:  $($response.contract_type)"
    Write-Host "Risk level:     $($response.risk_level)"
    Write-Host "Candidates:     $($response.candidate_articles.Count)"
    Write-Host ""
    Write-Host "Top candidate statutes:"
    $response.candidate_articles |
        Select-Object -First 5 law_name, article_no, score, match_reason, source_url |
        Format-Table -AutoSize
}
catch {
    Write-Host "Request failed:" -ForegroundColor Red
    Write-Host "API is reachable, but /api/review returned an error."
    Write-Host "If RetrievalMode is rag_demo, confirm the local embedding model is running and the RAG database was ingested."
    Write-Host ""
    Write-Host $_.Exception.Message
}

if ($Pause) {
    Write-Host ""
    Read-Host "Press Enter to close"
}
