-- =============================================
-- CGM连续血糖监测数据表创建脚本
-- 支持24小时不间断血糖数据自动传输
-- Author: Tom
-- Date: 2025-08-28
-- =============================================

-- =============================================
-- 1. 连续血糖监测原始数据表
-- =============================================
CREATE TABLE cgm_glucose_readings (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id VARCHAR(50) NOT NULL,          -- 设备唯一标识
    
    -- 核心时间戳字段
    reading_time TIMESTAMP WITH TIME ZONE NOT NULL,  -- 血糖读数时间 (设备时间)
    received_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(), -- 服务器接收时间
    
    -- 血糖数据
    glucose_value DECIMAL(5,2) NOT NULL CHECK (glucose_value BETWEEN 1.0 AND 40.0),
    glucose_unit VARCHAR(10) DEFAULT 'mmol/L' CHECK (glucose_unit IN ('mmol/L', 'mg/dL')),
    
    -- 数据质量指标
    signal_strength SMALLINT CHECK (signal_strength BETWEEN 0 AND 100),
    data_quality VARCHAR(20) DEFAULT 'normal' CHECK (data_quality IN 
        ('normal', 'low_signal', 'sensor_error', 'calibration_needed', 'interference')),
    is_calibration BOOLEAN DEFAULT FALSE,    -- 是否为校准数据点
    
    -- 血糖趋势分析
    trend_direction VARCHAR(20) CHECK (trend_direction IN 
        ('rising_fast', 'rising', 'stable', 'falling', 'falling_fast', 'unknown')),
    trend_rate DECIMAL(4,2),                 -- 变化率 mmol/L per minute
    
    -- 设备状态信息
    battery_level SMALLINT CHECK (battery_level BETWEEN 0 AND 100),
    sensor_age_hours INTEGER CHECK (sensor_age_hours >= 0),
    sensor_expiry_time TIMESTAMP WITH TIME ZONE,
    
    -- 温度补偿 (某些设备支持)
    skin_temperature DECIMAL(4,1),           -- 皮肤温度
    ambient_temperature DECIMAL(4,1),        -- 环境温度
    
    -- 完整原始数据备份
    raw_data JSONB,                          -- 设备API返回的原始JSON数据
    
    -- 数据来源和版本
    api_version VARCHAR(10) DEFAULT 'v1',
    data_source VARCHAR(30) DEFAULT 'device' CHECK (data_source IN 
        ('device', 'manual', 'api', 'import', 'simulation')),
    
    -- 分区键 (提高查询性能)
    date_partition DATE GENERATED ALWAYS AS (DATE(reading_time AT TIME ZONE 'UTC')) STORED,
    
    -- 确保同一设备同一时间点不重复
    UNIQUE(user_id, device_id, reading_time)
);

-- =============================================
-- 2. CGM数据索引优化
-- =============================================

-- 主查询索引 (用户+时间降序)
CREATE INDEX idx_cgm_user_time ON cgm_glucose_readings (user_id, reading_time DESC);

-- 设备查询索引
CREATE INDEX idx_cgm_device_time ON cgm_glucose_readings (device_id, reading_time DESC);

-- 时间范围查询索引
CREATE INDEX idx_cgm_time_range ON cgm_glucose_readings (reading_time DESC);

-- 按日期分区查询索引
CREATE INDEX idx_cgm_date_user ON cgm_glucose_readings (date_partition, user_id);

-- 数据质量问题查询索引
CREATE INDEX idx_cgm_quality_issues ON cgm_glucose_readings (user_id, data_quality, reading_time) 
    WHERE data_quality != 'normal';

-- 异常血糖值监控索引
CREATE INDEX idx_cgm_glucose_alerts ON cgm_glucose_readings (user_id, reading_time, glucose_value) 
    WHERE glucose_value > 11.1 OR glucose_value < 3.9;

-- 最新数据查询索引
CREATE INDEX idx_cgm_latest_readings ON cgm_glucose_readings (user_id, received_at DESC);

-- =============================================
-- 3. 小时级聚合统计表
-- =============================================
CREATE TABLE cgm_hourly_stats (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id VARCHAR(50) NOT NULL,
    hour_timestamp TIMESTAMP WITH TIME ZONE NOT NULL, -- 整点时间戳
    
    -- 基础统计
    reading_count INTEGER NOT NULL,
    data_coverage_minutes INTEGER, -- 该小时内有效数据覆盖的分钟数
    
    -- 血糖统计值
    avg_glucose DECIMAL(5,2) NOT NULL,
    min_glucose DECIMAL(5,2) NOT NULL,
    max_glucose DECIMAL(5,2) NOT NULL,
    median_glucose DECIMAL(5,2),
    glucose_std_dev DECIMAL(5,2),
    
    -- 时间范围分析 (百分比)
    tir_3_9_to_10_0 DECIMAL(5,2),           -- 标准目标范围时间
    tir_3_9_to_7_8 DECIMAL(5,2),            -- 严格目标范围时间
    tar_level1_10_1_to_13_9 DECIMAL(5,2),   -- 轻度高血糖时间
    tar_level2_above_13_9 DECIMAL(5,2),     -- 重度高血糖时间
    tbr_level1_3_0_to_3_8 DECIMAL(5,2),     -- 轻度低血糖时间
    tbr_level2_below_3_0 DECIMAL(5,2),      -- 重度低血糖时间
    
    -- 血糖变异性
    coefficient_of_variation DECIMAL(5,2),   -- CV%
    glucose_variability DECIMAL(5,2),        -- 血糖变异指标
    
    -- 趋势分析
    rising_trend_count INTEGER,             -- 上升趋势次数
    falling_trend_count INTEGER,            -- 下降趋势次数
    rapid_change_count INTEGER,             -- 快速变化次数
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(user_id, device_id, hour_timestamp)
);

-- 小时统计表索引
CREATE INDEX idx_cgm_hourly_user_time ON cgm_hourly_stats (user_id, hour_timestamp DESC);
CREATE INDEX idx_cgm_hourly_device_time ON cgm_hourly_stats (device_id, hour_timestamp DESC);

-- =============================================
-- 4. 日级聚合统计表
-- =============================================
CREATE TABLE cgm_daily_stats (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id VARCHAR(50) NOT NULL,
    date_recorded DATE NOT NULL,
    
    -- 数据完整性
    total_readings INTEGER NOT NULL,
    expected_readings INTEGER DEFAULT 288, -- 每5分钟288个读数
    data_completeness_percentage DECIMAL(5,2),
    missing_data_periods JSONB, -- 记录缺失数据的时间段
    
    -- 核心血糖指标
    avg_glucose DECIMAL(5,2) NOT NULL,
    glucose_management_indicator DECIMAL(5,2), -- GMI = 3.31 + 0.02392 × 平均血糖
    estimated_hba1c DECIMAL(4,2), -- 估算糖化血红蛋白
    
    -- 血糖范围分布 (国际标准)
    tir_very_low_below_3_0 DECIMAL(5,2),     -- <3.0 mmol/L (极低)
    tir_low_3_0_to_3_8 DECIMAL(5,2),         -- 3.0-3.8 mmol/L (低)
    tir_normal_3_9_to_10_0 DECIMAL(5,2),     -- 3.9-10.0 mmol/L (正常)
    tir_high_10_1_to_13_9 DECIMAL(5,2),      -- 10.1-13.9 mmol/L (高)
    tir_very_high_above_13_9 DECIMAL(5,2),   -- >13.9 mmol/L (极高)
    
    -- 严格控制范围 (糖尿病患者)
    tir_tight_3_9_to_7_8 DECIMAL(5,2),       -- 3.9-7.8 mmol/L
    
    -- 血糖变异性分析
    coefficient_of_variation DECIMAL(5,2),   -- 变异系数 CV%
    standard_deviation DECIMAL(5,2),         -- 标准差
    j_index DECIMAL(5,2),                    -- J指数
    lbgi DECIMAL(5,2),                       -- 低血糖指数
    hbgi DECIMAL(5,2),                       -- 高血糖指数
    adrr DECIMAL(5,2),                       -- 平均日风险范围
    
    -- 昼夜节律分析
    dawn_phenomenon BOOLEAN,                 -- 是否存在黎明现象
    night_hypoglycemia_risk DECIMAL(5,2),   -- 夜间低血糖风险评分
    
    -- 餐后血糖分析
    breakfast_peak_avg DECIMAL(5,2),        -- 早餐后峰值均值
    lunch_peak_avg DECIMAL(5,2),            -- 午餐后峰值均值
    dinner_peak_avg DECIMAL(5,2),           -- 晚餐后峰值均值
    
    -- 数据质量评估
    sensor_accuracy_score DECIMAL(5,2),     -- 传感器准确性评分
    signal_quality_score DECIMAL(5,2),      -- 信号质量评分
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(user_id, device_id, date_recorded)
);

-- 日统计表索引
CREATE INDEX idx_cgm_daily_user_date ON cgm_daily_stats (user_id, date_recorded DESC);
CREATE INDEX idx_cgm_daily_gmi ON cgm_daily_stats (glucose_management_indicator);

-- =============================================
-- 5. 血糖告警记录表
-- =============================================
CREATE TABLE glucose_alerts (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    cgm_reading_id BIGINT REFERENCES cgm_glucose_readings(id),
    
    alert_type VARCHAR(30) NOT NULL CHECK (alert_type IN (
        'severe_hypoglycemia',    -- <3.0 mmol/L
        'hypoglycemia',           -- 3.0-3.8 mmol/L
        'hyperglycemia',          -- 10.1-13.9 mmol/L
        'severe_hyperglycemia',   -- >13.9 mmol/L
        'rapid_rise',             -- 快速上升
        'rapid_fall',             -- 快速下降
        'sensor_error',           -- 传感器错误
        'calibration_needed',     -- 需要校准
        'sensor_expiry'           -- 传感器即将过期
    )),
    
    -- 告警详情
    glucose_value DECIMAL(5,2),
    alert_time TIMESTAMP WITH TIME ZONE NOT NULL,
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    
    -- 告警状态
    is_acknowledged BOOLEAN DEFAULT FALSE,
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    is_resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMP WITH TIME ZONE,
    
    -- 通知状态
    notification_sent BOOLEAN DEFAULT FALSE,
    notification_method VARCHAR(20), -- sms, push, email
    
    alert_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 告警表索引
CREATE INDEX idx_glucose_alerts_user_time ON glucose_alerts (user_id, alert_time DESC);
CREATE INDEX idx_glucose_alerts_unresolved ON glucose_alerts (user_id, is_resolved) WHERE is_resolved = FALSE;
CREATE INDEX idx_glucose_alerts_severity ON glucose_alerts (severity, alert_time);

-- =============================================
-- 6. 设备管理表
-- =============================================
CREATE TABLE cgm_devices (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id VARCHAR(50) UNIQUE NOT NULL,
    
    -- 设备信息
    device_model VARCHAR(50) NOT NULL,       -- 'Abbott FreeStyle Libre 2'
    manufacturer VARCHAR(30) NOT NULL,       -- 'Abbott', 'Medtronic', 'Dexcom'
    firmware_version VARCHAR(20),
    
    -- 传感器信息
    sensor_serial_number VARCHAR(50),
    sensor_start_time TIMESTAMP WITH TIME ZONE,
    sensor_expiry_time TIMESTAMP WITH TIME ZONE,
    sensor_warmup_hours INTEGER DEFAULT 1,   -- 传感器预热时间
    sensor_life_hours INTEGER DEFAULT 336,   -- 传感器寿命 (14天)
    
    -- 校准设置
    requires_calibration BOOLEAN DEFAULT FALSE,
    calibration_frequency_hours INTEGER,     -- 校准频率
    last_calibration_time TIMESTAMP WITH TIME ZONE,
    
    -- 设备状态
    is_active BOOLEAN DEFAULT TRUE,
    connection_status VARCHAR(20) DEFAULT 'connected',
    last_sync_time TIMESTAMP WITH TIME ZONE,
    
    -- 设备配置
    reading_interval_minutes INTEGER DEFAULT 5,
    alert_settings JSONB DEFAULT '{}',       -- 告警配置
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 设备表索引
CREATE INDEX idx_cgm_devices_user ON cgm_devices (user_id);
CREATE INDEX idx_cgm_devices_active ON cgm_devices (is_active) WHERE is_active = TRUE;

-- =============================================
-- 7. 创建触发器函数
-- =============================================

-- 实时血糖告警触发器
CREATE OR REPLACE FUNCTION cgm_glucose_alert_trigger()
RETURNS TRIGGER AS $$
BEGIN
    -- 检查严重低血糖 (<3.0 mmol/L)
    IF NEW.glucose_value < 3.0 AND NEW.data_quality = 'normal' THEN
        INSERT INTO glucose_alerts (user_id, cgm_reading_id, alert_type, glucose_value, alert_time, severity)
        VALUES (NEW.user_id, NEW.id, 'severe_hypoglycemia', NEW.glucose_value, NEW.reading_time, 'critical');
    
    -- 检查低血糖 (3.0-3.8 mmol/L)
    ELSIF NEW.glucose_value BETWEEN 3.0 AND 3.8 AND NEW.data_quality = 'normal' THEN
        INSERT INTO glucose_alerts (user_id, cgm_reading_id, alert_type, glucose_value, alert_time, severity)
        VALUES (NEW.user_id, NEW.id, 'hypoglycemia', NEW.glucose_value, NEW.reading_time, 'high');
    
    -- 检查严重高血糖 (>13.9 mmol/L)
    ELSIF NEW.glucose_value > 13.9 AND NEW.data_quality = 'normal' THEN
        INSERT INTO glucose_alerts (user_id, cgm_reading_id, alert_type, glucose_value, alert_time, severity)
        VALUES (NEW.user_id, NEW.id, 'severe_hyperglycemia', NEW.glucose_value, NEW.reading_time, 'critical');
    
    -- 检查高血糖 (10.1-13.9 mmol/L)
    ELSIF NEW.glucose_value BETWEEN 10.1 AND 13.9 AND NEW.data_quality = 'normal' THEN
        INSERT INTO glucose_alerts (user_id, cgm_reading_id, alert_type, glucose_value, alert_time, severity)
        VALUES (NEW.user_id, NEW.id, 'hyperglycemia', NEW.glucose_value, NEW.reading_time, 'medium');
    END IF;
    
    -- 检查快速变化趋势
    IF NEW.trend_direction IN ('rising_fast', 'falling_fast') AND NEW.data_quality = 'normal' THEN
        INSERT INTO glucose_alerts (user_id, cgm_reading_id, alert_type, glucose_value, alert_time, severity)
        VALUES (NEW.user_id, NEW.id, 
                CASE WHEN NEW.trend_direction = 'rising_fast' THEN 'rapid_rise' ELSE 'rapid_fall' END,
                NEW.glucose_value, NEW.reading_time, 'medium');
    END IF;
    
    -- 检查传感器状态
    IF NEW.data_quality IN ('sensor_error', 'calibration_needed') THEN
        INSERT INTO glucose_alerts (user_id, cgm_reading_id, alert_type, glucose_value, alert_time, severity)
        VALUES (NEW.user_id, NEW.id, NEW.data_quality, NEW.glucose_value, NEW.reading_time, 'low');
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 创建触发器
CREATE TRIGGER cgm_glucose_alert_trigger 
    AFTER INSERT ON cgm_glucose_readings
    FOR EACH ROW 
    EXECUTE FUNCTION cgm_glucose_alert_trigger();

-- =============================================
-- 8. 创建聚合数据计算函数
-- =============================================

-- 计算小时级统计数据
CREATE OR REPLACE FUNCTION calculate_hourly_cgm_stats(
    p_user_id INTEGER,
    p_start_time TIMESTAMP WITH TIME ZONE,
    p_end_time TIMESTAMP WITH TIME ZONE DEFAULT NULL
)
RETURNS VOID AS $$
DECLARE
    hour_ts TIMESTAMP WITH TIME ZONE;
BEGIN
    IF p_end_time IS NULL THEN
        p_end_time := p_start_time + INTERVAL '1 hour';
    END IF;
    
    -- 循环处理每个小时
    FOR hour_ts IN 
        SELECT generate_series(
            date_trunc('hour', p_start_time),
            date_trunc('hour', p_end_time - INTERVAL '1 second'),
            INTERVAL '1 hour'
        )
    LOOP
        INSERT INTO cgm_hourly_stats (
            user_id, device_id, hour_timestamp,
            reading_count, avg_glucose, min_glucose, max_glucose,
            tir_3_9_to_10_0, tar_level1_10_1_to_13_9, tbr_level1_3_0_to_3_8,
            coefficient_of_variation
        )
        SELECT 
            p_user_id,
            device_id,
            hour_ts,
            COUNT(*),
            AVG(glucose_value),
            MIN(glucose_value),
            MAX(glucose_value),
            ROUND(COUNT(*) FILTER (WHERE glucose_value BETWEEN 3.9 AND 10.0) * 100.0 / COUNT(*), 2),
            ROUND(COUNT(*) FILTER (WHERE glucose_value BETWEEN 10.1 AND 13.9) * 100.0 / COUNT(*), 2),
            ROUND(COUNT(*) FILTER (WHERE glucose_value BETWEEN 3.0 AND 3.8) * 100.0 / COUNT(*), 2),
            ROUND(STDDEV(glucose_value) * 100.0 / AVG(glucose_value), 2)
        FROM cgm_glucose_readings
        WHERE user_id = p_user_id
          AND reading_time >= hour_ts
          AND reading_time < hour_ts + INTERVAL '1 hour'
          AND data_quality = 'normal'
        GROUP BY device_id
        HAVING COUNT(*) > 0
        ON CONFLICT (user_id, device_id, hour_timestamp)
        DO UPDATE SET
            reading_count = EXCLUDED.reading_count,
            avg_glucose = EXCLUDED.avg_glucose,
            min_glucose = EXCLUDED.min_glucose,
            max_glucose = EXCLUDED.max_glucose,
            tir_3_9_to_10_0 = EXCLUDED.tir_3_9_to_10_0,
            updated_at = NOW();
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- =============================================
-- 9. 表注释
-- =============================================
COMMENT ON TABLE cgm_glucose_readings IS 'CGM连续血糖监测原始数据表 - 支持每5分钟自动传输';
COMMENT ON TABLE cgm_hourly_stats IS 'CGM小时级聚合统计 - 提高查询性能';
COMMENT ON TABLE cgm_daily_stats IS 'CGM日级综合分析 - 包含完整的血糖管理指标';
COMMENT ON TABLE glucose_alerts IS '血糖异常告警记录 - 实时监控和通知';
COMMENT ON TABLE cgm_devices IS 'CGM设备管理 - 设备注册和状态跟踪';

-- 完成提示
SELECT 'CGM连续血糖监测数据库结构创建完成!' as status,
       'Tables: cgm_glucose_readings, cgm_hourly_stats, cgm_daily_stats, glucose_alerts, cgm_devices' as tables_created;