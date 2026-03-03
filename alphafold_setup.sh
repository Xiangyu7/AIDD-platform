#!/bin/bash

# AlphaFold 3 环境配置脚本

echo "=========================================="
echo "开始配置AlphaFold 3环境"
echo "=========================================="

# 1. 更新系统
echo "[1/7] 更新系统..."
sudo apt update && sudo apt upgrade -y

# 2. 安装基础依赖
echo "[2/7] 安装基础依赖..."
sudo apt install -y build-essential cmake wget git python3-dev python3-pip python3-venv curl

# 3. 安装Docker
echo "[3/7] 安装Docker..."
sudo apt install -y docker.io
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -aG docker aidd

# 4. 安装NVIDIA驱动（可选，用于GPU加速）
echo "[4/7] 检查NVIDIA驱动..."
nvidia-smi || echo "未检测到NVIDIA GPU，跳过驱动安装"

# 5. 安装Docker Compose
echo "[5/7] 安装Docker Compose..."
sudo curl -L "https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 6. 克隆AlphaFold 3
echo "[6/7] 克隆AlphaFold 3..."
cd ~
git clone https://github.com/google-deepmind/alphafold3.git
cd alphafold3

# 7. 安装AlphaFold 3依赖
echo "[7/7] 安装AlphaFold 3依赖..."
pip3 install -e .

echo "=========================================="
echo "环境配置完成！"
echo "=========================================="
echo ""
echo "下一步："
echo "1. 重启虚拟机: sudo reboot"
echo "2. 重启后，AlphaFold 3就可以使用了"
echo ""
