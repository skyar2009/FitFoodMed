#!/bin/bash

# Docker镜像加速器配置脚本
# 用于配置阿里云Docker镜像加速器

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Docker镜像加速器配置工具${NC}"
echo -e "${GREEN}========================================${NC}"

# 检查是否安装了Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Docker未安装，请先安装Docker${NC}"
    exit 1
fi

echo -e "${YELLOW}请选择镜像加速器配置方式：${NC}"
echo "1) 使用阿里云镜像加速器（需要提供你的专属ID）"
echo "2) 使用公共镜像加速器（中科大、网易等）"
echo "3) 手动配置"
read -p "请选择 (1-3): " choice

case $choice in
    1)
        echo -e "${YELLOW}配置阿里云镜像加速器${NC}"
        echo -e "${BLUE}获取你的专属加速器地址：${NC}"
        echo -e "${BLUE}1. 访问 https://cr.console.aliyun.com${NC}"
        echo -e "${BLUE}2. 点击左侧菜单'镜像工具' -> '镜像加速器'${NC}"
        echo -e "${BLUE}3. 复制你的加速器地址中的ID部分${NC}"
        echo -e "${BLUE}   例如: https://xxxx.mirror.aliyuncs.com 中的 xxxx${NC}"
        echo ""
        read -p "请输入你的阿里云镜像加速器ID: " ALIYUN_ID
        
        if [ -z "$ALIYUN_ID" ]; then
            echo -e "${RED}ID不能为空${NC}"
            exit 1
        fi
        
        MIRRORS="[\"https://${ALIYUN_ID}.mirror.aliyuncs.com\", \"https://docker.mirrors.ustc.edu.cn\", \"https://hub-mirror.c.163.com\"]"
        ;;
    2)
        echo -e "${YELLOW}配置公共镜像加速器${NC}"
        MIRRORS="[\"https://docker.mirrors.ustc.edu.cn\", \"https://hub-mirror.c.163.com\", \"https://registry.docker-cn.com\"]"
        ;;
    3)
        echo -e "${YELLOW}请手动编辑 /etc/docker/daemon.json${NC}"
        exit 0
        ;;
    *)
        echo -e "${RED}无效选择${NC}"
        exit 1
        ;;
esac

# 创建Docker配置目录
sudo mkdir -p /etc/docker

# 备份现有配置
if [ -f /etc/docker/daemon.json ]; then
    echo -e "${YELLOW}备份现有配置...${NC}"
    sudo cp /etc/docker/daemon.json /etc/docker/daemon.json.bak.$(date +%Y%m%d_%H%M%S)
fi

# 写入新配置
echo -e "${YELLOW}写入Docker配置...${NC}"
cat > /tmp/daemon.json <<EOF
{
  "registry-mirrors": ${MIRRORS},
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "100m",
    "max-file": "3"
  },
  "storage-driver": "overlay2",
  "live-restore": true
}
EOF

sudo mv /tmp/daemon.json /etc/docker/daemon.json

# 重启Docker服务
echo -e "${YELLOW}重启Docker服务...${NC}"
sudo systemctl daemon-reload
sudo systemctl restart docker

# 验证配置
echo -e "${YELLOW}验证配置...${NC}"
docker info | grep -A 5 "Registry Mirrors"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✓ Docker镜像加速器配置完成！${NC}"
echo -e "${GREEN}========================================${NC}"

# 测试拉取镜像
echo -e "${YELLOW}测试拉取镜像...${NC}"
docker pull hello-world

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 镜像拉取成功，加速器配置正常${NC}"
else
    echo -e "${RED}✗ 镜像拉取失败，请检查配置${NC}"
fi