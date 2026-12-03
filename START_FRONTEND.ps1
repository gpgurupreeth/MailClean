# MailClean Pro - Frontend Development Server
# =============================================
# Starts the React + Vite frontend in development mode

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host " MailClean Pro - Frontend Server" -ForegroundColor White
Write-Host " Mavrix Technologies" -ForegroundColor Gray
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host ""

# Navigate to frontend directory
Set-Location frontend

# Start Vite development server
Write-Host "Starting Vite development server on http://localhost:5173" -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Gray
Write-Host ""
npm run dev
