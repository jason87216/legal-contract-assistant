$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $ProjectRoot

$HostAddress = "127.0.0.1"
$Port = 8787
$AppUrl = "http://${HostAddress}:$Port"

function Test-PortInUse {
    param(
        [string]$Address,
        [int]$PortNumber
    )

    $Client = [System.Net.Sockets.TcpClient]::new()
    try {
        $AsyncResult = $Client.BeginConnect($Address, $PortNumber, $null, $null)
        if (-not $AsyncResult.AsyncWaitHandle.WaitOne(300)) {
            return $false
        }
        $Client.EndConnect($AsyncResult)
        return $true
    }
    catch {
        return $false
    }
    finally {
        $Client.Close()
    }
}

if (Test-PortInUse -Address $HostAddress -PortNumber $Port) {
    Write-Warning "Port $Port is already in use. A local service may already be running at $AppUrl."
    Write-Warning "Opening the existing URL instead of starting another server. Stop the old PowerShell window with Ctrl+C if you need to restart."
    Start-Process $AppUrl
    exit 1
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python was not found. Install Python 3.11+ and try again."
}

$VenvCreated = $false
if (-not (Test-Path -LiteralPath ".venv")) {
    python -m venv .venv
    $VenvCreated = $true
}

$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$RequirementsFile = Join-Path $ProjectRoot "requirements.txt"
$RequirementsStamp = Join-Path $ProjectRoot ".venv\.lca-requirements.sha256"
$RequirementsHash = (Get-FileHash -LiteralPath $RequirementsFile -Algorithm SHA256).Hash
$InstalledHash = ""
if (Test-Path -LiteralPath $RequirementsStamp) {
    $InstalledHash = (Get-Content -LiteralPath $RequirementsStamp -Raw).Trim()
}

function Test-Dependencies {
    $ErrorActionPreference = "Continue"
    & $Python -c "import fastapi, uvicorn, mcp, dotenv, pypdf, docx" *> $null
    return ($LASTEXITCODE -eq 0)
}

# Install only for a new .venv, a changed requirements.txt, or missing packages,
# so a prepared environment can start without network access.
if ($VenvCreated -or ($InstalledHash -ne $RequirementsHash) -or -not (Test-Dependencies)) {
    & $Python -m pip install -r $RequirementsFile
    if ($LASTEXITCODE -eq 0) {
        Set-Content -LiteralPath $RequirementsStamp -Value $RequirementsHash -Encoding ascii
    }
    elseif (Test-Dependencies) {
        Write-Warning "pip install failed (offline?). The installed packages still import, so starting with the current environment."
    }
    else {
        throw "Installing Python packages failed and required packages are missing. Check the network connection and run start-gui.ps1 again."
    }
}

$FrontendPackage = Join-Path $ProjectRoot "frontend\package.json"
$FrontendIndex = Join-Path $ProjectRoot "frontend\dist\index.html"
if ((Test-Path -LiteralPath $FrontendPackage) -and -not (Test-Path -LiteralPath $FrontendIndex)) {
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        throw "npm was not found. Install Node.js 20.19+ and try again."
    }
    Push-Location -LiteralPath (Join-Path $ProjectRoot "frontend")
    npm install
    npm run build
    Pop-Location
}

$Server = Start-Process -FilePath $Python `
    -ArgumentList @("-m", "uvicorn", "src.legal_contract_assistant.web_app:app", "--host", $HostAddress, "--port", "$Port") `
    -NoNewWindow -PassThru
$null = $Server.Handle  # keep the handle so ExitCode is readable after exit

# Open the browser only after the backend answers its health check.
$HealthUrl = "$AppUrl/api/health"
$TimeoutSeconds = 60
$Deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$Ready = $false
while ((Get-Date) -lt $Deadline) {
    if ($Server.HasExited) {
        throw "The server stopped during startup (exit code $($Server.ExitCode)). Run start-gui.ps1 in PowerShell to see the error."
    }
    try {
        $Response = Invoke-WebRequest -Uri $HealthUrl -UseBasicParsing -TimeoutSec 2
        if ($Response.StatusCode -eq 200) {
            $Ready = $true
            break
        }
    }
    catch {
        Start-Sleep -Milliseconds 500
    }
}

if ($Ready) {
    Start-Process $AppUrl
}
else {
    Write-Warning "The server did not answer $HealthUrl within $TimeoutSeconds seconds. Open $AppUrl manually once it is ready."
}

$Server.WaitForExit()
exit $Server.ExitCode
