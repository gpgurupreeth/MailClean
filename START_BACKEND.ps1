# MailClean Pro — Start backend server
# 
# Uses --reload for development (auto-restarts on code changes).
# WARNING: --reload wipes in-memory state on every file save.
# If you are actively verifying a file, do not save backend files mid-run,
# or use the production start command below instead.
#
# Development (auto-reload, state lost on file save):
#   uvicorn app.main:app --reload --port 8000
#
# Stable (no reload, state persists across requests):
#   uvicorn app.main:app --port 8000

Set-Location "$PSScriptRoot\backend"

if (-not (Test-Path ".\venv\Scripts\Activate.ps1")) {
    Write-Error "Virtual environment not found. Run: python -m venv venv && pip install -r requirements.txt"
    exit 1
}

. .\venv\Scripts\Activate.ps1

Write-Host ""
Write-Host "Starting MailClean Pro backend..." -ForegroundColor Cyan
Write-Host ""
Write-Host "  API:   http://localhost:8000" -ForegroundColor Green
Write-Host "  Docs:  http://localhost:8000/api/docs" -ForegroundColor Green
Write-Host "  Mode:  stable (no --reload)" -ForegroundColor Yellow
Write-Host ""
Write-Host "  To use auto-reload instead:" -ForegroundColor Gray
Write-Host "    uvicorn app.main:app --reload --port 8000" -ForegroundColor Gray
Write-Host "  Note: --reload clears uploaded files from memory on every code save." -ForegroundColor Gray
Write-Host ""

uvicorn app.main:app --port 8000
