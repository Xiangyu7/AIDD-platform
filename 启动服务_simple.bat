@echo off
set PYTHON=C:\ProgramData\anaconda3\envs\aidd-new\python.exe
set DIR=C:\Users\Administrator\Desktop\AIDD_Workspace\AIDD-advanced

echo AIDD Platform - Starting Services...
echo.

echo Starting Preprocess Service...
start "AIDD-8001" cmd /k "cd /d %DIR% && %PYTHON% services\service_preprocess.py"
timeout /t 3 /nobreak >nul

echo Starting Inference Service...
start "AIDD-8002" cmd /k "cd /d %DIR% && %PYTHON% services\service_inference.py"
timeout /t 3 /nobreak >nul

echo Starting Generation Service...
start "AIDD-8003" cmd /k "cd /d %DIR% && %PYTHON% services\service_generation.py"
timeout /t 3 /nobreak >nul

echo Starting Orchestration Service...
start "AIDD-8004" cmd /k "cd /d %DIR% && %PYTHON% services\service_orchestration.py"

echo.
echo All services started!
echo.
echo Please open browser and visit: http://localhost:8004/docs
pause
