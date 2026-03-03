@echo off
chcp 65001 >nul
title AIDD Platform

echo ========================================
echo   AIDD Platform 启动器
echo   清理端口 + 启动服务
echo ========================================
echo.

set PYTHON=C:\ProgramData\anaconda3\envs\aidd-new\python.exe
set WORKDIR=C:\Users\Administrator\Desktop\AIDD_Workspace\AIDD-advanced

echo [1/4] 清理占用端口的进程...
echo    查找占用8001-8004端口的进程...

for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8001" ^| findstr "LISTENING"') do (
    echo    终止8001端口进程: %%a
    taskkill /F /PID %%a 2>nul
)

for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8002" ^| findstr "LISTENING"') do (
    echo    终止8002端口进程: %%a
    taskkill /F /PID %%a 2>nul
)

for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8003" ^| findstr "LISTENING"') do (
    echo    终止8003端口进程: %%a
    taskkill /F /PID %%a 2>nul
)

for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8004" ^| findstr "LISTENING"') do (
    echo    终止8004端口进程: %%a
    taskkill /F /PID %%a 2>nul
)

echo    清理python进程...
taskkill /F /IM python.exe 2>nul

echo    完成清理
echo.

echo [2/4] 启动 natapp 内网穿透...
start "natapp" cmd /k "cd /d %WORKDIR% && natapp.exe -authtoken=af87358f88a3c9db"
timeout /t 3 /nobreak >nul
echo.

echo [3/4] 启动后端服务...
echo    启动预处理服务 (8001)...
start "preprocess" cmd /k "%PYTHON% %WORKDIR%\services\service_preprocess.py"
timeout /t 2 /nobreak >nul

echo    启动评估服务 (8002)...
start "inference" cmd /k "%PYTHON% %WORKDIR%\services\service_inference.py"
timeout /t 2 /nobreak >nul

echo    启动生成服务 (8003)...
start "generation" cmd /k "%PYTHON% %WORKDIR%\services\service_generation.py"
timeout /t 2 /nobreak >nul

echo    启动编排服务 (8004)...
start "orchestration" cmd /k "%PYTHON% %WORKDIR%\services\service_orchestration.py"
timeout /t 3 /nobreak >nul
echo.

echo [4/4] 检查端口...
timeout /t 2 /nobreak >nul
netstat -ano | findstr "LISTENING" | findstr "800"
echo.

echo ========================================
echo   启动完成！
echo ========================================
echo.
echo 本地访问：
echo   API: http://localhost:8004/docs
echo.
echo 请查看natapp窗口获取外网地址
echo.
pause
