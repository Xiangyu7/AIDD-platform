@echo off
REM ============================================================================
REM AIDD Platform - Complete Startup Script
REM Usage: Double-click this file or run from CMD
REM ============================================================================

echo.
echo ============================================================
echo AIDD Platform - Starting All Services
echo ============================================================
echo.

REM Check Python
set PYTHON=C:\ProgramData\anaconda3\envs\aidd-new\python.exe

echo [1/4] Checking Python environment...
if not exist "%PYTHON%" (
    echo ERROR: Python not found at %PYTHON%
    echo Please install Anaconda and create 'aidd-new' environment
    pause
    exit /b 1
)
echo Found: %PYTHON%

REM Install dependencies if needed
echo.
echo [2/4] Checking dependencies...
"%PYTHON%" -c "import fastapi" 2>nul
if errorlevel 1 (
    echo Installing FastAPI and dependencies...
    "%PYTHON%" -m pip install fastapi uvicorn pydantic python-multipart -q
)

echo Dependencies OK

REM Kill existing services on ports
echo.
echo [3/4] Cleaning up existing processes...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":800" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)

REM Start services
echo.
echo [4/4] Starting services...
echo.

REM Service 1: Preprocess (Port 8001)
echo Starting Preprocess Service on port 8001...
start "AIDD-Preprocess" cmd /k "cd /d %CD% && %PYTHON% services\service_preprocess.py"
timeout /t 3 /nobreak >nul

REM Service 2: Inference (Port 8002)
echo Starting Inference Service on port 8002...
start "AIDD-Inference" cmd /k "cd /d %CD% && %PYTHON% services\service_inference.py"
timeout /t 3 /nobreak >nul

REM Service 3: Generation (Port 8003)
echo Starting Generation Service on port 8003...
start "AIDD-Generation" cmd /k "cd /d %CD% && %PYTHON% services\service_generation.py"
timeout /t 3 /nobreak >nul

REM Service 4: Orchestration (Port 8004)
echo Starting Orchestration Service on port 8004...
start "AIDD-Orchestration" cmd /k "cd /d %CD% && %PYTHON% services\service_orchestration.py"

echo.
echo ============================================================
echo All services started successfully!
echo ============================================================
echo.
echo Service URLs:
echo   - Preprocess:    http://localhost:8001
echo   - Inference:     http://localhost:8002
echo   - Generation:    http://localhost:8003
echo   - Orchestration: http://localhost:8004
echo.
echo API Documentation:
echo   - http://localhost:8001/docs
echo   - http://localhost:8002/docs
echo   - http://localhost:8003/docs
echo   - http://localhost:8004/docs
echo.
echo ============================================================
echo Note: Keep these windows open to run services
echo To stop: Close all opened windows or run taskkill
echo ============================================================

pause
