@echo off
echo ========================================
echo 创建AlphaFold-Ubuntu虚拟机
echo ========================================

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

REM 设置启动顺序
"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" modifyvm "AlphaFold-Ubuntu" --boot1 dvd --boot2 disk --boot3 none

echo.
echo ========================================
echo 虚拟机创建完成！
echo ========================================
echo.
echo 下一步：
echo 1. 打开VirtualBox (开始菜单搜索 VirtualBox)
echo 2. 选择 "AlphaFold-Ubuntu" 虚拟机
echo 3. 点击 "设置" -> "存储"
echo 4. 点击 "添加光盘" -> 选择 "G:\ubuntu-24.04.4-live-server-amd64.iso"
echo 5. 点击 "启动" 开始安装Ubuntu
echo.
echo Ubuntu安装用户名: aidd
echo Ubuntu安装密码: aidd1234
echo.
pause
