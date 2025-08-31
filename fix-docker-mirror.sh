#!/bin/bash

# Docker镜像加速器修复脚本
set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}修复Docker镜像加速器配置${NC}"
echo -e "${GREEN}========================================${NC}"

# 停止Docker服务
echo -e "${YELLOW}停止Docker服务...${NC}"
sudo systemctl stop docker

# 创建Docker配置目录
sudo mkdir -p /etc/docker

# 配置镜像加速器
echo -e "${YELLOW}配置Docker镜像加速器...${NC}"
sudo tee /etc/docker/daemon.json <<EOF
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.m.daocloud.io",
    "https://dockerhub.icu",
    "https://docker.nju.edu.cn",
    "https://0mesim67.mirror.aliyuncs.com"
  ],
  "insecure-registries": [],
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "100m",
    "max-file": "3"
  }
}
EOF

# 启动Docker服务
echo -e "${YELLOW}启动Docker服务...${NC}"
sudo systemctl daemon-reload
sudo systemctl start docker

# 等待Docker启动
sleep 5

# 验证配置
echo -e "${YELLOW}验证配置...${NC}"
docker info | grep -A 10 "Registry Mirrors"

echo -e "${GREEN}✓ Docker镜像加速器配置完成${NC}"
echo -e ""
echo -e "${YELLOW}测试拉取镜像...${NC}"

# 测试拉取
docker pull redis:7-alpine

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 镜像拉取成功${NC}"
else
    echo -e "${RED}✗ 镜像拉取失败，尝试其他方案${NC}"
fi