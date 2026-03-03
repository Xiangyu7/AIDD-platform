@echo off
echo ========================================
echo 设置Ubuntu ISO镜像并启动虚拟机
echo ========================================

REM 首先检查虚拟机是否存在
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" showvminfo "AlphaFold-Ubuntu"

if errorlevel 1 (
    echo 虚拟机不存在，正在创建...
    goto create_vm
)

echo.
echo 虚拟机已存在，正在设置ISO镜像...
goto setup_iso

:create_vm
REM 创建虚拟机
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" createvm --name "AlphaFold-Ubuntu" --ostype "Ubuntu_64" --register

REM 设置内存和CPU
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" modifyvm "AlphaFold-Ubuntu" --memory 32768 --cpus 16 --vram 128

REM 设置网络为NAT
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" modifyvm "AlphaFold-Ubuntu" --nic1 nat

REM 创建存储控制器
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" storagectl "AlphaFold-Ubuntu" --name "SATA" --add sata

REM 创建虚拟硬盘 (200GB)
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" createmedium disk --filename "C:\Users\Administrator\VirtualBox VMs\AlphaFold-Ubuntu\AlphaFold-Ubuntu.vdi" --sizebytes 200000 --format VDI

REM 附加硬盘
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" storageattach "AlphaFold-Ubuntu" --storagectl "SATA" --port 0 --device 0 --type hdd --medium "C:\Users\Administrator\VirtualBox VMs\AlphaFold-Ubuntu\AlphaFold-Ubuntu.vdi"

:setup_iso
REM 创建IDE控制器用于光盘
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" storagectl "AlphaFold-Ubuntu" --name "IDE" --add ide

REM 附加ISO镜像到IDE控制器
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" storageattach "AlphaFold-Ubuntu" --storagectl "IDE" --port 0 --device 0 --type dvddrive --medium "G:\ubuntu-24.04.4-live-server-amd64.iso"

REM 设置启动顺序
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" modifyvm "AlphaFold-Ubuntu" --boot1 dvd --boot2 disk --boot3 none

echo.
echo ========================================
echo ISO镜像已设置完成！
echo ========================================
echo.
echo 现在VirtualBox应该已经自动启动了虚拟机
echo 如果没有自动启动，请手动：
echo 1. 打开VirtualBox
echo 2. 选择 AlphaFold-Ubuntu
echo 3. 点击"启动"
echo.
echo 安装时请设置:
echo   用户名: aidd
echo   密码: aidd1234
echo.
pause
