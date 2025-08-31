#!/bin/bash

# 数据库备份脚本
# 使用方法: ./backup.sh

set -e

# 配置
BACKUP_DIR="/backup"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="fitfoodmed_backup_${TIMESTAMP}.sql"
CONTAINER_NAME="fitfoodmed-postgres"

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}开始备份数据库...${NC}"

# 创建备份目录
docker exec ${CONTAINER_NAME} mkdir -p ${BACKUP_DIR}

# 执行备份
docker exec ${CONTAINER_NAME} pg_dump -U fitfoodmed fitfoodmed > ${BACKUP_DIR}/${BACKUP_FILE}

# 压缩备份文件
docker exec ${CONTAINER_NAME} gzip ${BACKUP_DIR}/${BACKUP_FILE}

echo -e "${GREEN}✓ 备份完成: ${BACKUP_FILE}.gz${NC}"

# 清理旧备份（保留最近7天）
docker exec ${CONTAINER_NAME} find ${BACKUP_DIR} -name "*.gz" -mtime +7 -delete

echo -e "${GREEN}✓ 旧备份清理完成${NC}"