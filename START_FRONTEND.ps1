# MailClean Pro — Start frontend dev server

Set-Location "$PSScriptRoot\frontend"

if (-not (Test-Path ".\node_modules")) {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    npm install
}

Write-Host ""
Write-Host "Starting MailClean Pro frontend..." -ForegroundColor Cyan
Write-Host ""
Write-Host "  App:   http://localhost:5173" -ForegroundColor Green
Write-Host ""

npm run dev
