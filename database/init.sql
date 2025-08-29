-- FitFoodMed 数据库初始化脚本
-- 减重记录小程序 - 数据库表创建
-- Author: Tom
-- Date: 2025-08-28

-- 设置数据库编码
SET client_encoding = 'UTF8';

-- 创建扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =============================================
-- 1. 用户基础信息表
-- =============================================
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    openid VARCHAR(100) UNIQUE NOT NULL,
    nickname VARCHAR(100),
    avatar_url TEXT,
    
    -- 基础生理信息
    gender SMALLINT NOT NULL CHECK (gender IN (0, 1, 2)),
    birth_date DATE CHECK (birth_date <= CURRENT_DATE AND birth_date >= '1900-01-01'),
    height DECIMAL(5,2) CHECK (height BETWEEN 50.00 AND 300.00),
    
    -- 目标设置
    target_weight DECIMAL(5,2) CHECK (target_weight BETWEEN 20.00 AND 500.00),
    target_body_fat DECIMAL(5,2) CHECK (target_body_fat BETWEEN 3.00 AND 60.00),
    target_date DATE CHECK (target_date >= CURRENT_DATE),
    
    -- 健康状况 (JSON格式)
    health_conditions JSONB DEFAULT '{}',
    medications JSONB DEFAULT '{}',
    activity_level SMALLINT DEFAULT 2 CHECK (activity_level BETWEEN 1 AND 5),
    
    -- 系统字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN DEFAULT TRUE
);

-- 用户表索引
CREATE INDEX idx_users_openid ON users(openid);
CREATE INDEX idx_users_created_at ON users(created_at);
CREATE INDEX idx_users_active ON users(is_active) WHERE is_active = TRUE;

-- 用户表注释
COMMENT ON TABLE users IS '用户基础信息表';
COMMENT ON COLUMN users.gender IS '性别: 0-未知, 1-男, 2-女';
COMMENT ON COLUMN users.activity_level IS '活动水平: 1-久坐, 2-轻度, 3-中度, 4-重度, 5-极重度';
COMMENT ON COLUMN users.health_conditions IS '健康状况JSON: {"diabetes": true, "hypertension": false}';

-- =============================================
-- 2. 身体指标记录表  
-- =============================================
CREATE TABLE body_metrics (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- 测量时间信息
    measured_at TIMESTAMP WITH TIME ZONE NOT NULL,
    measurement_type SMALLINT DEFAULT 1 CHECK (measurement_type BETWEEN 1 AND 3),
    
    -- 基础指标
    weight DECIMAL(5,2) CHECK (weight BETWEEN 10.00 AND 500.00),
    body_fat_percentage DECIMAL(5,2) CHECK (body_fat_percentage BETWEEN 3.00 AND 60.00),
    bmi DECIMAL(5,2) CHECK (bmi BETWEEN 10.00 AND 60.00),
    
    -- 肌肉相关
    muscle_mass DECIMAL(5,2) CHECK (muscle_mass BETWEEN 5.00 AND 150.00),
    muscle_percentage DECIMAL(5,2) CHECK (muscle_percentage BETWEEN 20.00 AND 70.00),
    lean_body_mass DECIMAL(5,2) CHECK (lean_body_mass BETWEEN 10.00 AND 200.00),
    
    -- 脂肪分布
    visceral_fat_level DECIMAL(5,2) CHECK (visceral_fat_level BETWEEN 1.00 AND 30.00),
    subcutaneous_fat DECIMAL(5,2) CHECK (subcutaneous_fat BETWEEN 5.00 AND 50.00),
    
    -- 水分相关
    body_water_percentage DECIMAL(5,2) CHECK (body_water_percentage BETWEEN 40.00 AND 75.00),
    body_water_mass DECIMAL(5,2) CHECK (body_water_mass BETWEEN 10.00 AND 100.00),
    intracellular_water DECIMAL(5,2) CHECK (intracellular_water BETWEEN 20.00 AND 50.00),
    extracellular_water DECIMAL(5,2) CHECK (extracellular_water BETWEEN 10.00 AND 30.00),
    
    -- 血糖相关指标 (重点)
    fasting_glucose DECIMAL(5,2) CHECK (fasting_glucose BETWEEN 2.00 AND 30.00),
    postprandial_glucose DECIMAL(5,2) CHECK (postprandial_glucose BETWEEN 2.00 AND 40.00),
    hba1c DECIMAL(4,2) CHECK (hba1c BETWEEN 3.00 AND 15.00),
    glucose_measurement_time VARCHAR(20) CHECK (glucose_measurement_time IN ('fasting', '1h_after', '2h_after', 'random')),
    
    -- 其他重要指标
    bone_mass DECIMAL(5,2) CHECK (bone_mass BETWEEN 1.00 AND 10.00),
    protein_percentage DECIMAL(5,2) CHECK (protein_percentage BETWEEN 10.00 AND 30.00),
    basal_metabolic_rate INTEGER CHECK (basal_metabolic_rate BETWEEN 800 AND 3000),
    metabolic_age SMALLINT CHECK (metabolic_age BETWEEN 10 AND 80),
    
    -- 血压相关
    systolic_pressure SMALLINT CHECK (systolic_pressure BETWEEN 70 AND 250),
    diastolic_pressure SMALLINT CHECK (diastolic_pressure BETWEEN 40 AND 150),
    heart_rate SMALLINT CHECK (heart_rate BETWEEN 30 AND 200),
    
    -- 记录相关
    notes TEXT,
    measurement_device VARCHAR(100),
    data_source VARCHAR(50) DEFAULT 'manual' CHECK (data_source IN ('manual', 'device', 'import', 'api')),
    
    -- 系统字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 身体指标表索引
CREATE INDEX idx_body_metrics_user_measured ON body_metrics(user_id, measured_at DESC);
CREATE INDEX idx_body_metrics_user_created ON body_metrics(user_id, created_at DESC);
CREATE INDEX idx_body_metrics_measured_at ON body_metrics(measured_at DESC);
CREATE INDEX idx_body_metrics_glucose ON body_metrics(user_id, measured_at) WHERE fasting_glucose IS NOT NULL OR postprandial_glucose IS NOT NULL;

-- 身体指标表注释
COMMENT ON TABLE body_metrics IS '身体指标记录表 - 核心时序数据';
COMMENT ON COLUMN body_metrics.measurement_type IS '测量类型: 1-日常测量, 2-专业体检, 3-健身房测量';
COMMENT ON COLUMN body_metrics.glucose_measurement_time IS '血糖测量时间点: fasting-空腹, 1h_after-餐后1小时, 2h_after-餐后2小时, random-随机';

-- =============================================
-- 3. 血糖详细记录表
-- =============================================
CREATE TABLE glucose_records (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body_metrics_id BIGINT REFERENCES body_metrics(id) ON DELETE SET NULL,
    
    -- 测量信息
    measured_at TIMESTAMP WITH TIME ZONE NOT NULL,
    glucose_value DECIMAL(5,2) NOT NULL CHECK (glucose_value BETWEEN 1.00 AND 40.00),
    measurement_context VARCHAR(30) NOT NULL CHECK (measurement_context IN 
        ('fasting', 'before_meal', 'after_meal_1h', 'after_meal_2h', 'bedtime', 'random')),
    
    -- 餐食相关信息
    meal_type VARCHAR(20) CHECK (meal_type IN ('breakfast', 'lunch', 'dinner', 'snack')),
    meal_description TEXT,
    meal_time TIMESTAMP WITH TIME ZONE,
    carbohydrate_intake DECIMAL(6,2) CHECK (carbohydrate_intake BETWEEN 0.00 AND 500.00),
    
    -- 其他影响因素
    exercise_before_test BOOLEAN DEFAULT FALSE,
    stress_level SMALLINT CHECK (stress_level BETWEEN 1 AND 5),
    sleep_hours DECIMAL(3,1) CHECK (sleep_hours BETWEEN 0.0 AND 24.0),
    medication_taken BOOLEAN DEFAULT FALSE,
    medication_details TEXT,
    
    -- 记录信息
    notes TEXT,
    device_info VARCHAR(100),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 血糖记录表索引
CREATE INDEX idx_glucose_records_user_measured ON glucose_records(user_id, measured_at DESC);
CREATE INDEX idx_glucose_records_context ON glucose_records(measurement_context);
CREATE INDEX idx_glucose_records_glucose_value ON glucose_records(glucose_value);
CREATE INDEX idx_glucose_records_user_context ON glucose_records(user_id, measurement_context, measured_at DESC);

-- 血糖记录表注释
COMMENT ON TABLE glucose_records IS '血糖详细记录表 - 专门记录血糖相关数据';
COMMENT ON COLUMN glucose_records.measurement_context IS '测量场景: fasting-空腹, before_meal-餐前, after_meal_1h-餐后1小时, after_meal_2h-餐后2小时, bedtime-睡前, random-随机';
COMMENT ON COLUMN glucose_records.stress_level IS '压力水平: 1-很低, 2-低, 3-中等, 4-高, 5-很高';

-- =============================================
-- 4. 创建更新时间触发器
-- =============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为所有需要的表创建更新触发器
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_body_metrics_updated_at BEFORE UPDATE ON body_metrics 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_glucose_records_updated_at BEFORE UPDATE ON glucose_records 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =============================================
-- 5. 创建视图 - 用于常用查询
-- =============================================

-- 用户最新身体指标视图
CREATE VIEW user_latest_metrics AS
SELECT DISTINCT ON (bm.user_id)
    u.id as user_id,
    u.nickname,
    u.gender,
    u.height,
    u.target_weight,
    bm.id as metrics_id,
    bm.measured_at,
    bm.weight,
    bm.body_fat_percentage,
    bm.bmi,
    bm.muscle_mass,
    bm.muscle_percentage,
    bm.fasting_glucose,
    bm.postprandial_glucose,
    bm.hba1c,
    bm.systolic_pressure,
    bm.diastolic_pressure,
    bm.heart_rate
FROM users u
LEFT JOIN body_metrics bm ON u.id = bm.user_id
WHERE u.is_active = TRUE AND u.deleted_at IS NULL
ORDER BY bm.user_id, bm.measured_at DESC;

COMMENT ON VIEW user_latest_metrics IS '用户最新身体指标视图';

-- 血糖趋势分析视图
CREATE VIEW glucose_trend_analysis AS
SELECT 
    user_id,
    DATE(measured_at) as measurement_date,
    measurement_context,
    AVG(glucose_value) as avg_glucose,
    MIN(glucose_value) as min_glucose,
    MAX(glucose_value) as max_glucose,
    COUNT(*) as measurement_count,
    EXTRACT(HOUR FROM measured_at) as measurement_hour
FROM glucose_records
WHERE measured_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY user_id, DATE(measured_at), measurement_context, EXTRACT(HOUR FROM measured_at)
ORDER BY user_id, measurement_date DESC, measurement_context;

COMMENT ON VIEW glucose_trend_analysis IS '血糖趋势分析视图 - 近30天数据统计';

-- =============================================
-- 6. 导入CGM连续血糖监测系统
-- =============================================
-- 注意：需要确保cgm_tables.sql文件在同一目录下
-- \i cgm_tables.sql

-- =============================================
-- 7. 插入初始化测试数据
-- =============================================

-- 创建测试用户 (开发环境)
INSERT INTO users (openid, nickname, gender, birth_date, height, target_weight, activity_level) VALUES
('test_openid_001', '测试用户1', 1, '1990-05-15', 175.00, 70.00, 2),
('test_openid_002', '测试用户2', 2, '1995-03-20', 160.00, 55.00, 3);

-- 打印初始化完成信息
SELECT 'FitFoodMed 基础数据库初始化完成!' as status;
SELECT '基础表已创建: users, body_metrics, glucose_records' as basic_tables;
SELECT 'CGM连续血糖监测系统请单独执行: cgm_tables.sql' as cgm_info;
SELECT 'Tables created:' as info, COUNT(*) as table_count FROM information_schema.tables WHERE table_schema = 'public';
SELECT 'Indexes created:' as info, COUNT(*) as index_count FROM pg_indexes WHERE schemaname = 'public';