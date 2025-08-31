#!/bin/bash

# 数据库恢复脚本
# 使用方法: ./restore.sh backup_file.sql.gz

set -e

# 检查参数
if [ $# -eq 0 ]; then
    echo "使用方法: ./restore.sh backup_file.sql.gz"
    exit 1
fi

# 配置
BACKUP_FILE=$1
CONTAINER_NAME="fitfoodmed-postgres"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}准备恢复数据库...${NC}"
echo -e "${RED}警告: 此操作将覆盖现有数据！${NC}"
read -p "确定要继续吗? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "操作已取消"
    exit 0
fi

# 解压备份文件
echo -e "${YELLOW}解压备份文件...${NC}"
gunzip -c ${BACKUP_FILE} > temp_restore.sql

# 恢复数据库
echo -e "${YELLOW}恢复数据库...${NC}"
docker exec -i ${CONTAINER_NAME} psql -U fitfoodmed fitfoodmed < temp_restore.sql

# 清理临时文件
rm temp_restore.sql

echo -e "${GREEN}✓ 数据库恢复完成${NC}"