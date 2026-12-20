[CmdletBinding()]
param(
    [string]$ReportDirectory = (Join-Path $env:TEMP "joko-ai-security-audit")
)

$ErrorActionPreference = "Stop"

function Require-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found. Install Git and Gitleaks first."
    }
}

Require-Command "git"
Require-Command "gitleaks"

$repoRoot = (& git rev-parse --show-toplevel 2>$null)
if (-not $repoRoot) {
    throw "Run this script from inside a cloned JOKO-AI repository."
}
Set-Location $repoRoot

New-Item -ItemType Directory -Force -Path $ReportDirectory | Out-Null
$historyReport = Join-Path $ReportDirectory "gitleaks-history-redacted.json"
$workingReport = Join-Path $ReportDirectory "gitleaks-working-tree-redacted.json"

Write-Host "Fetching all remote branches and tags..."
git fetch --all --tags --prune
if ($LASTEXITCODE -ne 0) { throw "git fetch failed." }

Write-Host "Scanning all refs and reachable Git history. Secret values are redacted."
gitleaks git --log-opts="--all" --redact --report-format=json --report-path="$historyReport" .
$historyExit = $LASTEXITCODE

Write-Host "Scanning the current working tree."
gitleaks dir --redact --report-format=json --report-path="$workingReport" .
$workingExit = $LASTEXITCODE

Write-Host ""
Write-Host "Reports saved outside the repository:"
Write-Host "  $historyReport"
Write-Host "  $workingReport"
Write-Host "Do not commit or publicly share these reports."

if ($historyExit -eq 0 -and $workingExit -eq 0) {
    Write-Host "No findings reported by Gitleaks in these scans."
    exit 0
}

if ($historyExit -gt 1 -or $workingExit -gt 1) {
    Write-Warning "A scan encountered an execution error. Inspect the local Gitleaks output."
    exit 2
}

Write-Warning "Potential findings exist. Do not make the repository public yet."
Write-Host "Share only rule IDs, file paths, commit IDs, and line numbers—not matched values."
exit 1
