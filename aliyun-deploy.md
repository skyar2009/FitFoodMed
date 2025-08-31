# FitFoodMed 阿里云部署指南

## 准备工作

### 1. 阿里云ECS服务器配置
- 推荐配置：2核4G以上
- 操作系统：Ubuntu 22.04 LTS 或 CentOS 8
- 安全组开放端口：80, 443, 8000, 5432, 6379

### 2. 安装Docker和Docker Compose
```bash
# Ubuntu
curl -fsSL https://get.docker.com | bash -s docker --mirror Aliyun
sudo usermod -aG docker $USER

# 安装Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 3. 配置阿里云镜像加速器
1. 登录阿里云容器镜像服务：https://cr.console.aliyun.com
2. 点击左侧菜单"镜像工具" -> "镜像加速器"
3. 复制你的专属加速器地址（格式：https://xxxx.mirror.aliyuncs.com）
4. 编辑deploy.sh，将YOUR_ALIYUN_MIRROR_ID替换为你的ID
5. 或者直接配置Docker：
```bash
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json <<-'EOF'
{
  "registry-mirrors": ["https://你的ID.mirror.aliyuncs.com"]
}
EOF
sudo systemctl daemon-reload
sudo systemctl restart docker
```

## 部署步骤

### 1. 克隆项目
```bash
git clone https://github.com/TomSunAI/FitFoodMed.git
cd FitFoodMed
```

### 2. 配置环境变量
```bash
cp .env.example .env
vim .env  # 编辑配置文件，设置数据库密码、密钥等
```

重要配置项：
- `POSTGRES_PASSWORD`: 数据库密码（必须修改）
- `REDIS_PASSWORD`: Redis密码（必须修改）
- `SECRET_KEY`: JWT密钥（必须修改）
- `ALIYUN_ACCESS_KEY_ID`: 阿里云AccessKey（OSS存储）
- `ALIYUN_OSS_BUCKET`: OSS存储桶名称
- `WECHAT_APP_ID`: 微信小程序AppID
- `WECHAT_APP_SECRET`: 微信小程序密钥

### 3. 执行部署脚本
```bash
chmod +x deploy.sh
sudo ./deploy.sh prod
```

### 4. 配置Nginx反向代理（可选）
如果需要使用域名访问：
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 5. 配置SSL证书（推荐）
```bash
# 使用Let's Encrypt免费证书
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## 运维管理

### 查看服务状态
```bash
docker-compose ps
```

### 查看日志
```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f postgres
```

### 重启服务
```bash
docker-compose restart backend
```

### 备份数据库
```bash
chmod +x scripts/backup.sh
./scripts/backup.sh
```

### 恢复数据库
```bash
chmod +x scripts/restore.sh
./scripts/restore.sh backup_file.sql.gz
```

### 更新代码
```bash
git pull
docker-compose build backend
docker-compose up -d backend
```

## 监控和告警

### 配置阿里云云监控
1. 安装云监控插件
```bash
wget https://cms-agent-cn-hangzhou.oss-cn-hangzhou.aliyuncs.com/cms-go-agent/cms_go_agent_install-1.5.sh
sudo bash cms_go_agent_install-1.5.sh
```

2. 在阿里云控制台配置告警规则
- CPU使用率 > 80%
- 内存使用率 > 80%
- 磁盘使用率 > 80%

### 日志管理
建议使用阿里云日志服务（SLS）收集和分析日志

## 性能优化

### 1. 数据库优化
编辑postgresql.conf：
```conf
shared_buffers = 256MB
max_connections = 200
effective_cache_size = 1GB
```

### 2. Redis优化
编辑redis.conf：
```conf
maxmemory 512mb
maxmemory-policy allkeys-lru
```

### 3. Docker资源限制
在docker-compose.yml中添加：
```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 1G
```

## 故障排查

### 服务无法启动
```bash
# 查看详细错误
docker-compose logs backend
docker-compose logs postgres

# 检查端口占用
netstat -tlnp | grep 8000
```

### 数据库连接失败
```bash
# 测试数据库连接
docker exec -it fitfoodmed-postgres psql -U fitfoodmed
```

### 内存不足
```bash
# 查看内存使用
free -h
docker stats
```

## 安全建议

1. **定期更新**：定期更新Docker和系统包
2. **备份策略**：配置自动备份，建议每日备份
3. **访问控制**：限制数据库端口只能本地访问
4. **密钥管理**：使用阿里云密钥管理服务（KMS）
5. **日志审计**：启用操作日志审计

## 技术支持

如有问题，请提交Issue：https://github.com/TomSunAI/FitFoodMed/issues