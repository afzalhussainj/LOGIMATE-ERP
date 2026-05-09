# LOGIMATE setup script (Windows PowerShell)
# Run from repo root: .\scripts\setup.ps1

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

Write-Host "LOGIMATE setup" -ForegroundColor Cyan
Write-Host ""

# 1. Python venv
if (-not (Test-Path "venv")) {
    Write-Host "Creating Python venv..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "  venv created." -ForegroundColor Green
} else {
    Write-Host "Python venv already exists." -ForegroundColor Green
}

Write-Host "Activate with: .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host ""

# 2. Frontend (npm)
if (Get-Command npm -ErrorAction SilentlyContinue) {
    Write-Host "Installing frontend dependencies (npm install)..." -ForegroundColor Yellow
    Set-Location frontend
    npm install
    Set-Location $root
    Write-Host "  Frontend dependencies installed." -ForegroundColor Green
} else {
    Write-Host "npm not found. Install Node.js from https://nodejs.org then run:" -ForegroundColor Yellow
    Write-Host "  cd frontend && npm install" -ForegroundColor White
}
Write-Host ""

# 3. Env files
if (Test-Path "frontend\.env") {
    Write-Host "frontend\.env exists." -ForegroundColor Green
} else {
    Copy-Item "frontend\.env.example" "frontend\.env"
    Write-Host "Created frontend\.env from .env.example." -ForegroundColor Green
}
Write-Host ""
Write-Host "Done. Next: cd frontend && npm run dev" -ForegroundColor Cyan
