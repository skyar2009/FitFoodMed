# FitFoodMed 数据库设计文档

## 项目概述
减重记录小程序数据库设计，核心功能为记录用户减重过程中的各项身体指标变化。

## 数据库设计原则
1. **数据完整性**：确保关键指标数据的准确性和完整性
2. **可扩展性**：支持未来新增指标和功能模块
3. **查询效率**：优化时序数据查询性能
4. **数据安全**：用户隐私数据加密存储

## 核心表结构设计

### 1. 用户基础信息表 (users)

用于存储用户的基本信息，这些信息相对稳定，用于个性化计算和分析。

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,                    -- 用户ID
    openid VARCHAR(100) UNIQUE NOT NULL,      -- 微信用户唯一标识
    nickname VARCHAR(100),                    -- 用户昵称
    avatar_url TEXT,                         -- 头像URL
    
    -- 基础生理信息
    gender SMALLINT NOT NULL,                -- 性别 (1:男, 2:女, 0:未知)
    birth_date DATE,                         -- 出生日期
    height DECIMAL(5,2),                     -- 身高(cm)
    
    -- 目标设置
    target_weight DECIMAL(5,2),              -- 目标体重(kg)
    target_body_fat DECIMAL(5,2),            -- 目标体脂率(%)
    target_date DATE,                        -- 目标达成日期
    
    -- 健康状况
    health_conditions JSONB,                 -- 健康状况记录 (糖尿病、高血压等)
    medications JSONB,                       -- 用药情况
    activity_level SMALLINT DEFAULT 2,       -- 活动水平 (1:久坐 2:轻度 3:中度 4:重度 5:极重度)
    
    -- 系统字段
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    deleted_at TIMESTAMP,                    -- 软删除
    is_active BOOLEAN DEFAULT TRUE
);

-- 索引
CREATE INDEX idx_users_openid ON users(openid);
CREATE INDEX idx_users_created_at ON users(created_at);
```

### 2. 身体指标记录表 (body_metrics)

核心表，记录用户各项身体指标的时序数据。

```sql
CREATE TABLE body_metrics (
    id BIGSERIAL PRIMARY KEY,                -- 记录ID
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- 测量时间信息
    measured_at TIMESTAMP NOT NULL,          -- 测量时间
    measurement_type SMALLINT DEFAULT 1,     -- 测量类型 (1:日常测量 2:专业体检 3:健身房测量)
    
    -- 基础指标
    weight DECIMAL(5,2),                     -- 体重(kg)
    body_fat_percentage DECIMAL(5,2),        -- 体脂率(%)
    bmi DECIMAL(5,2),                        -- BMI指数
    
    -- 肌肉相关
    muscle_mass DECIMAL(5,2),                -- 肌肉重量(kg)
    muscle_percentage DECIMAL(5,2),          -- 肌肉率(%)
    lean_body_mass DECIMAL(5,2),             -- 瘦体重(kg)
    
    -- 脂肪分布
    visceral_fat_level DECIMAL(5,2),         -- 内脏脂肪等级
    subcutaneous_fat DECIMAL(5,2),           -- 皮下脂肪(%)
    
    -- 水分相关
    body_water_percentage DECIMAL(5,2),      -- 体水分率(%)
    body_water_mass DECIMAL(5,2),            -- 体水分重量(kg)
    intracellular_water DECIMAL(5,2),        -- 细胞内水分(%)
    extracellular_water DECIMAL(5,2),        -- 细胞外水分(%)
    
    -- 血糖相关指标 (核心重点)
    fasting_glucose DECIMAL(5,2),            -- 空腹血糖(mmol/L)
    postprandial_glucose DECIMAL(5,2),       -- 餐后血糖(mmol/L)
    hba1c DECIMAL(4,2),                      -- 糖化血红蛋白(%)
    glucose_measurement_time VARCHAR(20),     -- 血糖测量时间点 (fasting/1h_after/2h_after)
    
    -- 其他重要指标
    bone_mass DECIMAL(5,2),                  -- 骨量(kg)
    protein_percentage DECIMAL(5,2),         -- 蛋白质(%)
    basal_metabolic_rate INTEGER,            -- 基础代谢率(kcal/day)
    metabolic_age SMALLINT,                  -- 代谢年龄
    
    -- 血压相关
    systolic_pressure SMALLINT,              -- 收缩压(mmHg)
    diastolic_pressure SMALLINT,             -- 舒张压(mmHg)
    heart_rate SMALLINT,                     -- 心率(bpm)
    
    -- 记录相关
    notes TEXT,                              -- 备注信息
    measurement_device VARCHAR(100),          -- 测量设备
    data_source VARCHAR(50) DEFAULT 'manual', -- 数据来源 (manual/device/import)
    
    -- 系统字段
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 索引 (时序数据查询优化)
CREATE INDEX idx_body_metrics_user_measured ON body_metrics(user_id, measured_at DESC);
CREATE INDEX idx_body_metrics_user_created ON body_metrics(user_id, created_at DESC);
CREATE INDEX idx_body_metrics_measured_at ON body_metrics(measured_at);
```

### 3. 血糖详细记录表 (glucose_records)

专门记录血糖相关的详细数据，支持多次测量和不同时间点的记录。

```sql
CREATE TABLE glucose_records (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body_metrics_id BIGINT REFERENCES body_metrics(id) ON DELETE SET NULL,
    
    -- 测量信息
    measured_at TIMESTAMP NOT NULL,
    glucose_value DECIMAL(5,2) NOT NULL,     -- 血糖值(mmol/L)
    measurement_context VARCHAR(30) NOT NULL, -- 测量场景 (fasting/before_meal/after_meal_1h/after_meal_2h/bedtime/random)
    
    -- 餐食相关信息
    meal_type VARCHAR(20),                   -- 餐次 (breakfast/lunch/dinner/snack)
    meal_description TEXT,                   -- 餐食描述
    meal_time TIMESTAMP,                     -- 进餐时间
    carbohydrate_intake DECIMAL(6,2),        -- 碳水化合物摄入(g)
    
    -- 其他影响因素
    exercise_before_test BOOLEAN DEFAULT FALSE, -- 测试前是否运动
    stress_level SMALLINT,                   -- 压力水平 (1-5)
    sleep_hours DECIMAL(3,1),                -- 睡眠时长
    medication_taken BOOLEAN DEFAULT FALSE,   -- 是否服药
    medication_details TEXT,                 -- 用药详情
    
    -- 记录信息
    notes TEXT,
    device_info VARCHAR(100),                -- 血糖仪信息
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_glucose_records_user_measured ON glucose_records(user_id, measured_at DESC);
CREATE INDEX idx_glucose_records_context ON glucose_records(measurement_context);
```

## 数据类型说明

### 精度选择考虑：
- **DECIMAL(5,2)**：支持999.99的范围，适合体重、体脂率等
- **DECIMAL(4,2)**：支持99.99的范围，适合百分比类指标
- **DECIMAL(3,1)**：支持999.9的范围，适合睡眠时长等

### 血糖正常值参考：
- **空腹血糖**：3.9-6.1 mmol/L (正常), 6.1-7.0 mmol/L (异常), >7.0 mmol/L (糖尿病)
- **餐后2小时血糖**：<7.8 mmol/L (正常), 7.8-11.1 mmol/L (异常), >11.1 mmol/L (糖尿病)
- **糖化血红蛋白**：<6.5% (正常), 6.5-7.0% (边缘), >7.0% (糖尿病)

## 设计考虑

### 1. 数据完整性
- 外键约束确保数据关联性
- 非空约束保证关键数据完整
- 检查约束验证数值范围合理性

### 2. 查询性能
- 复合索引优化时序数据查询
- 分区考虑（按时间分区）
- 适当的数据类型选择

### 3. 扩展性
- JSONB字段支持灵活的附加信息
- 预留字段支持未来功能
- 软删除机制保护历史数据

### 4. 隐私安全
- 敏感数据加密存储
- 访问控制和审计日志
- 数据脱敏机制

下一步需要：
1. 创建具体的SQL建表脚本
2. 添加数据验证约束
3. 设计索引优化策略
4. 准备测试数据