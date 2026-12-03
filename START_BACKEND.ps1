# MailClean Pro - Backend Development Server
# ===========================================
# Starts the FastAPI backend in development mode

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host " MailClean Pro - Backend Server" -ForegroundColor White
Write-Host " Mavrix Technologies" -ForegroundColor Gray
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host ""

# Navigate to backend directory
Set-Location backend

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
.\venv\Scripts\Activate.ps1

# Set environment
$env:PYTHONPATH = "."

# Start Uvicorn server
Write-Host "Starting FastAPI server on http://localhost:8000" -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Gray
Write-Host ""
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
