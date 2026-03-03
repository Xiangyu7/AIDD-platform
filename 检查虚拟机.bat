@echo off
echo ========================================
echo 检查并启动AlphaFold-Ubuntu虚拟机
echo ========================================

REM 检查虚拟机列表
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" list vms

echo.
echo 如果上面看到 "AlphaFold-Ubuntu"，说明虚拟机已创建
echo 如果没有，请先运行 创建虚拟机.bat
echo.
pause
