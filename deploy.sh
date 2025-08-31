#!/bin/bash

# FitFoodMed 阿里云部署脚本
# 使用方法: ./deploy.sh [dev|prod]

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 默认环境
ENVIRONMENT=${1:-prod}

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}FitFoodMed Docker 部署脚本${NC}"
echo -e "${GREEN}环境: ${ENVIRONMENT}${NC}"
echo -e "${GREEN}========================================${NC}"

# 检查Docker和Docker Compose
check_dependencies() {
    echo -e "${YELLOW}检查依赖...${NC}"
    
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}Docker 未安装，请先安装Docker${NC}"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        echo -e "${RED}Docker Compose 未安装，请先安装Docker Compose${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✓ 依赖检查通过${NC}"
}

# 配置阿里云Docker镜像加速器
configure_aliyun_mirror() {
    echo -e "${YELLOW}配置阿里云Docker镜像加速器...${NC}"
    
    # 创建docker配置目录
    sudo mkdir -p /etc/docker
    
    # 配置镜像加速器
    # 注意：需要替换YOUR_ALIYUN_MIRROR_ID为你的阿里云镜像加速器地址
    # 获取地址：https://cr.console.aliyun.com/cn-hangzhou/instances/mirrors
    cat > /tmp/daemon.json <<EOF
{
  "registry-mirrors": [
    "https://0mesim67.mirror.aliyuncs.com",
    "https://docker.mirrors.ustc.edu.cn",
    "https://hub-mirror.c.163.com"
  ],
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "100m",
    "max-file": "3"
  }
}
EOF
    
    sudo mv /tmp/daemon.json /etc/docker/daemon.json
    
    # 重启Docker服务
    sudo systemctl daemon-reload
    sudo systemctl restart docker
    
    echo -e "${GREEN}✓ 阿里云镜像加速器配置完成${NC}"
}

# 创建环境配置文件
setup_environment() {
    echo -e "${YELLOW}设置环境变量...${NC}"
    
    if [ ! -f .env ]; then
        if [ -f .env.example ]; then
            cp .env.example .env
            echo -e "${YELLOW}请编辑 .env 文件，配置必要的环境变量${NC}"
            echo -e "${YELLOW}配置完成后重新运行此脚本${NC}"
            exit 0
        else
            echo -e "${RED}.env.example 文件不存在${NC}"
            exit 1
        fi
    fi
    
    echo -e "${GREEN}✓ 环境变量配置完成${NC}"
}

# 构建镜像
build_images() {
    echo -e "${YELLOW}构建Docker镜像...${NC}"
    
    # 使用阿里云镜像构建
    docker-compose build --no-cache
    
    echo -e "${GREEN}✓ 镜像构建完成${NC}"
}

# 启动服务
start_services() {
    echo -e "${YELLOW}启动服务...${NC}"
    
    # 停止旧容器
    docker-compose down
    
    # 启动新容器
    if [ "$ENVIRONMENT" = "dev" ]; then
        docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
    else
        docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
    fi
    
    echo -e "${GREEN}✓ 服务启动完成${NC}"
}

# 健康检查
health_check() {
    echo -e "${YELLOW}执行健康检查...${NC}"
    
    # 等待服务启动
    sleep 10
    
    # 检查容器状态
    docker-compose ps
    
    # 检查后端服务
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "${GREEN}✓ 后端服务正常${NC}"
    else
        echo -e "${RED}✗ 后端服务异常${NC}"
    fi
    
}

# 显示服务信息
show_info() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}部署完成！${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo -e "后端API: http://localhost:8000"
    echo -e "API文档: http://localhost:8000/docs"
    echo -e ""
    echo -e "微信小程序后端API服务已启动"
    echo -e "请配置Nginx反向代理: sudo ./setup-nginx.sh"
    echo -e ""
    echo -e "常用命令:"
    echo -e "  查看日志: docker-compose logs -f [service_name]"
    echo -e "  停止服务: docker-compose down"
    echo -e "  重启服务: docker-compose restart"
    echo -e "  查看状态: docker-compose ps"
}

# 主流程
main() {
    check_dependencies
    
    # 仅在首次部署时配置镜像加速器
    if [ ! -f /etc/docker/daemon.json ]; then
        configure_aliyun_mirror
    fi
    
    setup_environment
    build_images
    start_services
    health_check
    show_info
}

# 执行主流程
main