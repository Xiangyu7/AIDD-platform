@echo off
REM AIDD Platform - Start All Services (CMD)
REM Usage: start_services.bat

echo ==========================================
echo AIDD Platform - Starting All Services
echo ==========================================

set PYTHON=C:\ProgramData\anaconda3\envs\aidd-new\python.exe

echo.
echo Starting Preprocess Service on port 8001...
start /B "" "%PYTHON%" services\service_preprocess.py > nul 2>&1
echo Preprocess service started

timeout /t 2 /nobreak > nul

echo.
echo Starting Inference Service on port 8002...
start /B "" "%PYTHON%" services\service_inference.py > nul 2>&1
echo Inference service started

timeout /t 2 /nobreak > nul

echo.
echo Starting Generation Service on port 8003...
start /B "" "%PYTHON%" services\service_generation.py > nul 2>&1
echo Generation service started

timeout /t 2 /nobreak > nul

echo.
echo Starting Orchestration Service on port 8004...
start /B "" "%PYTHON%" services\service_orchestration.py > nul 2>&1
echo Orchestration service started

echo.
echo ==========================================
echo All services started!
echo ==========================================
echo.
echo Service URLs:
echo   - Preprocess API:    http://localhost:8001
echo   - Inference API:     http://localhost:8002
echo   - Generation API:    http://localhost:8003
echo   - Orchestration API: http://localhost:8004
echo.
echo API Documentation:
echo   - http://localhost:8001/docs
echo   - http://localhost:8002/docs
echo   - http://localhost:8003/docs
echo   - http://localhost:8004/docs
echo.
echo Press any key to exit (services will keep running)...
pause > nul
