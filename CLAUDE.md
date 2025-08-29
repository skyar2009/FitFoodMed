# FitFoodMed 微信小程序开发项目

## 项目概述
FitFoodMed是一个药食同源小程序，面向用户记录使用特定产品过程的应用。用户可以通过小程序记录、跟踪和管理特定产品的使用情况，提供个性化的健康管理解决方案。

## 项目信息
- **项目名称**: FitFoodMed
- **项目类型**: 微信小程序
- **项目描述**: 药食同源小程序 - 用户产品使用记录管理系统
- **Git仓库**: https://github.com/TomSunAI/FitFoodMed.git

## 技术架构
### 整体架构
采用前后端分离的三层架构设计：
- **前端层**: 微信小程序 + TypeScript
- **后端层**: Python + FastAPI + SQLAlchemy
- **数据层**: PostgreSQL + Redis(缓存)

### 技术栈详细
```
前端：微信小程序原生 + TypeScript
- 开发工具：微信开发者工具 + VSCode
- 类型支持：miniprogram-api-typings
- 代码规范：Prettier + TSLint

后端：Python + FastAPI + SQLAlchemy
- API框架：FastAPI (高性能异步框架)
- ORM：SQLAlchemy (数据库操作)
- 认证：JWT Token
- 文档：自动生成API文档

数据库：PostgreSQL + Redis
- 主数据库：PostgreSQL (关系型数据存储)
- 缓存：Redis (会话缓存，性能优化)
- 部署：独立部署，支持水平扩展
```

## 项目结构
```
FitFoodMed/
├── frontend/          # 微信小程序前端 (TypeScript)
├── backend/           # FastAPI后端服务
├── database/          # 数据库相关文件
├── docs/              # 项目文档
├── CLAUDE.md          # 项目管理文档
└── README.md          # 项目说明
```

## 项目初始化
- 创建时间：2025-08-28
- 工作目录：/Users/tom/Desktop/FitFoodMed
- 初始化状态：项目刚开始，准备进行基础架构搭建

## 核心功能规划
### 用户管理
- 微信登录授权
- 用户信息管理
- 个人设置

### 产品管理
- 产品信息录入
- 产品分类管理
- 产品搜索功能

### 使用记录
- 日常使用记录
- 使用效果跟踪
- 图片上传功能

### 数据分析
- 使用统计图表
- 趋势分析
- 个性化建议

## 开发计划
### 第一阶段：基础架构搭建 (当前阶段)
- [x] 创建项目目录结构
- [x] 初始化Git仓库并关联远程仓库
- [x] 确定技术栈和架构设计
- [ ] 数据库设计和建表
- [ ] 后端API基础框架搭建
- [ ] 前端小程序基础结构创建

### 第二阶段：核心功能开发
- [ ] 用户认证系统
- [ ] 产品管理功能
- [ ] 使用记录功能
- [ ] 图片上传和存储

### 第三阶段：数据分析和优化
- [ ] 数据统计分析
- [ ] 性能优化
- [ ] 用户体验优化
- [ ] 功能测试

## 开发环境配置
### 前端开发
```bash
# 微信开发者工具
# 安装TypeScript支持
npm install miniprogram-api-typings

# 代码格式化
npm install prettier tslint
```

### 后端开发  
```bash
# Python环境
pip install fastapi uvicorn sqlalchemy psycopg2-binary

# 启动开发服务器
uvicorn main:app --reload
```

### 数据库
```bash
# PostgreSQL安装和配置
# 创建数据库
createdb fitfoodmed

# Redis缓存 (可选)
redis-server
```

## 当前进度
- 2025-08-28：项目初始化完成，数据库和后端API设计完成

### 最新完成的工作
#### CGM连续血糖监测系统 (重点突破)
- ✅ **高频数据存储设计**：支持每5分钟自动传输，24小时不间断
- ✅ **专业血糖管理指标**：TIR、GMI、变异性分析、昼夜节律等
- ✅ **实时监控告警系统**：危急值自动告警、趋势预警
- ✅ **多层次数据聚合**：原始数据→小时统计→日统计→长期趋势
- ✅ **完整API接口**：设备注册、批量数据上传、实时监控、趋势分析

#### 数据库设计完成
- ✅ **基础表结构**：users, body_metrics, glucose_records
- ✅ **CGM专用表**：cgm_glucose_readings, cgm_hourly_stats, cgm_daily_stats, glucose_alerts, cgm_devices
- ✅ **性能优化**：时序数据索引、分区表设计、实时触发器

#### 后端API框架
- ✅ **FastAPI基础架构**：配置管理、数据模型、路由结构
- ✅ **数据验证模式**：Pydantic schemas for CGM
- ✅ **API接口设计**：10大类接口，50+个端点

## 重要提醒
- 遵循微信小程序开发规范
- 保持代码风格一致性
- 数据库设计优先，考虑扩展性
- 及时更新此文档记录开发进度