#!/bin/bash

# Nginx反向代理配置脚本
# 用于在服务器上配置Nginx反向代理

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}FitFoodMed Nginx反向代理配置${NC}"
echo -e "${GREEN}========================================${NC}"

# 检查Nginx是否安装
if ! command -v nginx &> /dev/null; then
    echo -e "${RED}Nginx未安装，正在安装...${NC}"
    sudo apt update
    sudo apt install -y nginx
fi

# 备份原有配置
if [ -f /etc/nginx/sites-enabled/fitfoodmed ]; then
    echo -e "${YELLOW}备份原有配置...${NC}"
    sudo cp /etc/nginx/sites-enabled/fitfoodmed /etc/nginx/sites-enabled/fitfoodmed.bak.$(date +%Y%m%d_%H%M%S)
fi

# 复制配置文件
echo -e "${YELLOW}安装Nginx配置...${NC}"

# 检查使用哪种配置方式
if [ -d /etc/nginx/sites-available ]; then
    # Debian/Ubuntu方式
    sudo cp nginx-proxy.conf /etc/nginx/sites-available/fitfoodmed
    sudo ln -sf /etc/nginx/sites-available/fitfoodmed /etc/nginx/sites-enabled/fitfoodmed
    
    # 如果存在默认站点，询问是否禁用
    if [ -f /etc/nginx/sites-enabled/default ]; then
        echo -e "${YELLOW}检测到默认站点配置${NC}"
        read -p "是否禁用默认站点? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            sudo rm -f /etc/nginx/sites-enabled/default
            echo -e "${GREEN}✓ 已禁用默认站点${NC}"
        fi
    fi
else
    # CentOS/RHEL方式
    sudo cp nginx-proxy.conf /etc/nginx/conf.d/fitfoodmed.conf
fi

# 测试配置
echo -e "${YELLOW}测试Nginx配置...${NC}"
sudo nginx -t

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 配置测试通过${NC}"
    
    # 重载Nginx
    echo -e "${YELLOW}重载Nginx...${NC}"
    sudo systemctl reload nginx
    
    echo -e "${GREEN}✓ Nginx配置完成${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}访问地址: http://your-server-ip:8020${NC}"
    echo -e "${GREEN}API文档: http://your-server-ip:8020/docs${NC}"
    echo -e "${GREEN}========================================${NC}"
    
    # 检查防火墙
    if command -v ufw &> /dev/null; then
        echo -e "${YELLOW}配置防火墙规则...${NC}"
        sudo ufw allow 8020/tcp
        echo -e "${GREEN}✓ 防火墙规则已添加${NC}"
    fi
    
    # 显示Nginx状态
    echo -e "\n${YELLOW}Nginx服务状态:${NC}"
    sudo systemctl status nginx --no-pager
    
else
    echo -e "${RED}✗ 配置测试失败，请检查配置文件${NC}"
    exit 1
fi

echo -e "\n${GREEN}提示：${NC}"
echo -e "1. 确保Docker服务正在运行: docker-compose ps"
echo -e "2. 查看Nginx日志: tail -f /var/log/nginx/fitfoodmed_*.log"
echo -e "3. 如需HTTPS，请编辑配置文件并配置SSL证书"