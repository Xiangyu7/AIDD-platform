@echo off
echo ========================================
echo 一键创建虚拟机并启动
echo ========================================

REM 检查虚拟机是否存在，存在则删除（重新创建）
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" showvminfo "AlphaFold-Ubuntu" 2>nul
if %errorlevel% equ 0 (
    echo 虚拟机已存在，正在删除...
    "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" controlvm "AlphaFold-Ubuntu" poweroff 2>nul
    "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" unregistervm "AlphaFold-Ubuntu" --delete 2>nul
)

echo 正在创建新虚拟机...

REM 创建虚拟机
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" createvm --name "AlphaFold-Ubuntu" --ostype "Ubuntu_64" --register

REM 设置内存和CPU
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" modifyvm "AlphaFold-Ubuntu" --memory 32768 --cpus 16 --vram 128

REM 设置网络为NAT
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" modifyvm "AlphaFold-Ubuntu" --nic1 nat

REM 创建SATA存储控制器
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" storagectl "AlphaFold-Ubuntu" --name "SATA" --add sata

REM 创建虚拟硬盘
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" createmedium disk --filename "C:\Users\Administrator\VirtualBox VMs\AlphaFold-Ubuntu\AlphaFold-Ubuntu.vdi" --sizebytes 200000 --format VDI

REM 附加硬盘
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" storageattach "AlphaFold-Ubuntu" --storagectl "SATA" --port 0 --device 0 --type hdd --medium "C:\Users\Administrator\VirtualBox VMs\AlphaFold-Ubuntu\AlphaFold-Ubuntu.vdi"

REM 创建IDE控制器用于光盘
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" storagectl "AlphaFold-Ubuntu" --name "IDE" --add ide

REM 附加ISO镜像
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" storageattach "AlphaFold-Ubuntu" --storagectl "IDE" --port 0 --device 0 --type dvddrive --medium "G:\ubuntu-24.04.4-live-server-amd64.iso"

REM 设置启动顺序
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" modifyvm "AlphaFold-Ubuntu" --boot1 dvd --boot2 disk --boot3 none

echo.
echo ========================================
echo 虚拟机创建完成，正在启动...
echo ========================================
echo.

REM 启动虚拟机
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" startvm "AlphaFold-Ubuntu"

echo.
echo 如果虚拟机窗口没有打开，请手动打开VirtualBox并启动
pause
