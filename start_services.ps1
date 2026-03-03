# AIDD Platform - Start All Services (PowerShell)
# Usage: .\start_services.ps1

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "AIDD Platform - Starting All Services" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# Function to check if port is in use
function Test-Port {
    param([int]$Port)
    $connection = New-Object System.Net.Sockets.TcpClient
    try {
        $connection.Connect("127.0.0.1", $Port)
        $connection.Close()
        return $true
    } catch {
        return $false
    }
}

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Check Python environment
Write-Host "`nChecking Python environment..." -ForegroundColor Yellow
$PythonPath = "C:\ProgramData\anaconda3\envs\aidd-new\python.exe"
if (Test-Path $PythonPath) {
    Write-Host "Found Python at: $PythonPath" -ForegroundColor Green
} else {
    Write-Host "Python not found at expected path, using default..." -ForegroundColor Yellow
    $PythonPath = "python"
}

# Start Preprocess Service (Port 8001)
Write-Host "`nStarting Preprocess Service on port 8001..." -ForegroundColor Yellow
if (Test-Port -Port 8001) {
    Write-Host "Port 8001 already in use, skipping..." -ForegroundColor Green
} else {
    Start-Process -FilePath $PythonPath -ArgumentList "services\service_preprocess.py" -WorkingDirectory $ScriptDir -WindowStyle Hidden
    Write-Host "Preprocess service started" -ForegroundColor Green
}

Start-Sleep -Seconds 2

# Start Inference Service (Port 8002)
Write-Host "`nStarting Inference Service on port 8002..." -ForegroundColor Yellow
if (Test-Port -Port 8002) {
    Write-Host "Port 8002 already in use, skipping..." -ForegroundColor Green
} else {
    Start-Process -FilePath $PythonPath -ArgumentList "services\service_inference.py" -WorkingDirectory $ScriptDir -WindowStyle Hidden
    Write-Host "Inference service started" -ForegroundColor Green
}

Start-Sleep -Seconds 2

# Start Generation Service (Port 8003)
Write-Host "`nStarting Generation Service on port 8003..." -ForegroundColor Yellow
if (Test-Port -Port 8003) {
    Write-Host "Port 8003 already in use, skipping..." -ForegroundColor Green
} else {
    Start-Process -FilePath $PythonPath -ArgumentList "services\service_generation.py" -WorkingDirectory $ScriptDir -WindowStyle Hidden
    Write-Host "Generation service started" -ForegroundColor Green
}

Start-Sleep -Seconds 2

# Start Orchestration Service (Port 8004)
Write-Host "`nStarting Orchestration Service on port 8004..." -ForegroundColor Yellow
if (Test-Port -Port 8004) {
    Write-Host "Port 8004 already in use, skipping..." -ForegroundColor Green
} else {
    Start-Process -FilePath $PythonPath -ArgumentList "services\service_orchestration.py" -WorkingDirectory $ScriptDir -WindowStyle Hidden
    Write-Host "Orchestration service started" -ForegroundColor Green
}

Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host "All services started!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Service URLs:" -ForegroundColor White
Write-Host "  - Preprocess API:    http://localhost:8001" -ForegroundColor White
Write-Host "  - Inference API:     http://localhost:8002" -ForegroundColor White
Write-Host "  - Generation API:    http://localhost:8003" -ForegroundColor White
Write-Host "  - Orchestration API: http://localhost:8004" -ForegroundColor White
Write-Host ""
Write-Host "API Documentation:" -ForegroundColor White
Write-Host "  - http://localhost:8001/docs" -ForegroundColor White
Write-Host "  - http://localhost:8002/docs" -ForegroundColor White
Write-Host "  - http://localhost:8003/docs" -ForegroundColor White
Write-Host "  - http://localhost:8004/docs" -ForegroundColor White
Write-Host ""
Write-Host "Press any key to exit (services will keep running)..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
