@echo off
chcp 65001 >nul
title AIDD Platform 启动器

echo ========================================
echo   AIDD Platform 一键启动
echo   清理端口 + 启动服务 + 内网穿透
echo ========================================
echo.

set PYTHON=C:\ProgramData\anaconda3\envs\aidd-new\python.exe
set WORKDIR=C:\Users\Administrator\Desktop\AIDD_Workspace\AIDD-advanced
set NATAPP_TOKEN=af87358f88a3c9db

echo [1/5] 清理旧进程和端口...
echo    关闭 python.exe...
taskkill /F /IM python.exe 2>nul
echo    关闭 natapp.exe...
taskkill /F /IM natapp.exe 2>nul
echo    清理8001端口...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8001" ^| findstr "LISTENING"') do taskkill /F /PID %%a 2>nul
echo    清理8002端口...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8002" ^| findstr "LISTENING"') do taskkill /F /PID %%a 2>nul
echo    清理8003端口...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8003" ^| findstr "LISTENING"') do taskkill /F /PID %%a 2>nul
echo    清理8004端口...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8004" ^| findstr "LISTENING"') do taskkill /F /PID %%a 2>nul
echo    清理完成！
echo.

echo [2/5] 启动 natapp 内网穿透...
start "natapp" cmd /k "cd /d %WORKDIR% && natapp.exe -authtoken=%NATAPP_TOKEN%"
timeout /t 3 /nobreak >nul
echo    natapp 已启动
echo.

echo [3/5] 启动后端服务...
echo    启动预处理服务 (8001)...
start "S1-预处理" cmd /k "%PYTHON% %WORKDIR%\services\service_preprocess.py"
timeout /t 2 /nobreak >nul

echo    启动评估服务 (8002)...
start "S2-评估" cmd /k "%PYTHON% %WORKDIR%\services\service_inference.py"
timeout /t 2 /nobreak >nul

echo    启动生成服务 (8003)...
start "S3-生成" cmd /k "%PYTHON% %WORKDIR%\services\service_generation.py"
timeout /t 2 /nobreak >nul

echo    启动编排服务 (8004)...
start "S4-编排" cmd /k "%PYTHON% %WORKDIR%\services\service_orchestration.py"
timeout /t 3 /nobreak >nul
echo.

echo [4/5] 等待服务启动...
timeout /t 5 /nobreak >nul

echo [5/5] 检查端口状态...
echo.
echo ========================================
echo   端口状态：
echo ========================================
netstat -ano | findstr "LISTENING" | findstr "800"
echo.

echo ========================================
echo   启动完成！
echo ========================================
echo.
echo 本地访问：
echo   API文档: http://localhost:8004/docs
echo   Web界面: http://localhost:3000
echo.
echo 外网访问：
echo   查看natapp窗口获取外网地址
echo   域名: www.novadrag.com (需配置CNAME)
echo.
echo 按任意键退出...
pause >nul
