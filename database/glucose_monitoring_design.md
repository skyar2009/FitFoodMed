# 连续血糖监测(CGM)数据存储设计

## 设计背景

连续血糖监测设备(如雅培瞬感、美敦力等)会每1-5分钟自动记录一次血糖值，24小时不间断监测。这种高频时序数据需要专门的存储和查询优化策略。

## 数据特征分析

### 数据量预估
- **采样频率**: 每5分钟一次
- **每日数据点**: 288个数据点/天 (24*60/5)
- **每月数据点**: 约8,640个数据点
- **每年数据点**: 约105,120个数据点
- **单用户3年数据**: 约31万个数据点

### 数据特点
- **高频写入**: 每5分钟批量插入
- **时序查询**: 按时间范围查询趋势
- **聚合分析**: 需要按小时/天/周统计
- **实时监控**: 异常值告警
- **数据压缩**: 历史数据可考虑压缩存储

## 数据库设计方案

### 方案一：时序数据库专用表 (推荐)

```sql
-- 连续血糖监测原始数据表
CREATE TABLE cgm_glucose_readings (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id VARCHAR(50) NOT NULL,          -- 设备唯一标识
    
    -- 时间戳 (关键字段)
    reading_time TIMESTAMP WITH TIME ZONE NOT NULL,  -- 血糖读数时间
    
    -- 血糖数据
    glucose_value DECIMAL(5,2) NOT NULL CHECK (glucose_value BETWEEN 1.0 AND 40.0),
    glucose_unit VARCHAR(10) DEFAULT 'mmol/L' CHECK (glucose_unit IN ('mmol/L', 'mg/dL')),
    
    -- 数据质量标识
    signal_strength SMALLINT,                -- 信号强度 0-100
    data_quality VARCHAR(20) DEFAULT 'normal', -- normal, low_signal, sensor_error, calibration_needed
    is_calibration BOOLEAN DEFAULT FALSE,    -- 是否为校准数据
    
    -- 趋势指标
    trend_direction VARCHAR(20),             -- rising_fast, rising, stable, falling, falling_fast
    trend_rate DECIMAL(4,2),                 -- 变化率 mmol/L per minute
    
    -- 设备信息
    battery_level SMALLINT,                  -- 电池电量百分比
    sensor_age_hours INTEGER,                -- 传感器使用时长(小时)
    
    -- 原始数据
    raw_data JSONB,                          -- 设备原始返回的完整数据
    
    -- 接收信息
    received_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    api_version VARCHAR(10) DEFAULT 'v1',
    
    -- 索引字段
    date_partition DATE GENERATED ALWAYS AS (DATE(reading_time)) STORED
);
```

### 方案二：分区表设计 (大数据量优化)

```sql
-- 创建分区表 (按月分区)
CREATE TABLE cgm_glucose_readings_partitioned (
    -- 同上字段...
) PARTITION BY RANGE (reading_time);

-- 创建分区 (按月)
CREATE TABLE cgm_glucose_readings_202501 PARTITION OF cgm_glucose_readings_partitioned
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

CREATE TABLE cgm_glucose_readings_202502 PARTITION OF cgm_glucose_readings_partitioned
    FOR VALUES FROM ('2025-02-01') TO ('2025-03-01');

-- 可以通过脚本自动创建未来的分区
```

## 索引优化策略

```sql
-- 主要查询索引
CREATE INDEX idx_cgm_user_time ON cgm_glucose_readings (user_id, reading_time DESC);
CREATE INDEX idx_cgm_time_range ON cgm_glucose_readings (reading_time DESC);
CREATE INDEX idx_cgm_device_time ON cgm_glucose_readings (device_id, reading_time DESC);

-- 按日期分区的索引
CREATE INDEX idx_cgm_date_partition ON cgm_glucose_readings (date_partition, user_id);

-- 数据质量查询索引
CREATE INDEX idx_cgm_quality ON cgm_glucose_readings (data_quality, user_id) WHERE data_quality != 'normal';

-- 异常值监控索引
CREATE INDEX idx_cgm_abnormal_readings ON cgm_glucose_readings (user_id, reading_time) 
    WHERE glucose_value > 11.1 OR glucose_value < 3.9;
```

## 聚合数据表

为提高查询性能，预计算常用的聚合数据：

```sql
-- 小时级聚合数据
CREATE TABLE cgm_hourly_stats (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    hour_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- 统计数据
    reading_count INTEGER,
    avg_glucose DECIMAL(5,2),
    min_glucose DECIMAL(5,2),
    max_glucose DECIMAL(5,2),
    glucose_std_dev DECIMAL(5,2),
    
    -- 时间范围指标
    time_in_range_percentage DECIMAL(5,2),   -- 3.9-10.0 mmol/L
    time_above_range_percentage DECIMAL(5,2), -- >10.0 mmol/L
    time_below_range_percentage DECIMAL(5,2), -- <3.9 mmol/L
    
    -- 变异性指标
    coefficient_of_variation DECIMAL(5,2),
    mean_amplitude_glycemic_excursion DECIMAL(5,2),
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- 日级聚合数据
CREATE TABLE cgm_daily_stats (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date_recorded DATE NOT NULL,
    
    -- 基础统计
    reading_count INTEGER,
    data_coverage_percentage DECIMAL(5,2),   -- 数据覆盖率
    avg_glucose DECIMAL(5,2),
    glucose_management_indicator DECIMAL(5,2), -- GMI指标
    
    -- 时间范围分析
    tir_3_9_to_10_0 DECIMAL(5,2),           -- 标准范围内时间
    tir_3_9_to_7_8 DECIMAL(5,2),            -- 严格范围内时间
    tar_level1 DECIMAL(5,2),                -- 轻度高血糖时间 (10.1-13.9)
    tar_level2 DECIMAL(5,2),                -- 重度高血糖时间 (>13.9)
    tbr_level1 DECIMAL(5,2),                -- 轻度低血糖时间 (3.0-3.8)
    tbr_level2 DECIMAL(5,2),                -- 重度低血糖时间 (<3.0)
    
    -- 变异性分析
    cv_percentage DECIMAL(5,2),              -- 变异系数
    glucose_variability DECIMAL(5,2),
    
    created_at TIMESTAMP DEFAULT NOW(),
    
    UNIQUE(user_id, date_recorded)
);
```

## 数据处理流程

### 1. 数据接收API设计

```python
# 批量接收CGM数据的API结构
{
    "device_id": "abbott_freestyle_001",
    "user_id": 123,
    "readings": [
        {
            "reading_time": "2025-08-28T10:00:00Z",
            "glucose_value": 6.8,
            "trend_direction": "stable",
            "signal_strength": 95,
            "battery_level": 78
        },
        {
            "reading_time": "2025-08-28T10:05:00Z",
            "glucose_value": 7.1,
            "trend_direction": "rising",
            "signal_strength": 92,
            "battery_level": 78
        }
        // ... 更多读数
    ]
}
```

### 2. 数据写入优化

```sql
-- 批量插入优化
INSERT INTO cgm_glucose_readings 
(user_id, device_id, reading_time, glucose_value, trend_direction, signal_strength, battery_level, raw_data)
VALUES 
    (1, 'device001', '2025-08-28 10:00:00+00', 6.8, 'stable', 95, 78, '{}'),
    (1, 'device001', '2025-08-28 10:05:00+00', 7.1, 'rising', 92, 78, '{}')
ON CONFLICT (user_id, device_id, reading_time) 
DO UPDATE SET 
    glucose_value = EXCLUDED.glucose_value,
    trend_direction = EXCLUDED.trend_direction,
    signal_strength = EXCLUDED.signal_strength,
    updated_at = NOW();
```

### 3. 实时告警触发器

```sql
-- 创建异常血糖值告警触发器
CREATE OR REPLACE FUNCTION glucose_alert_trigger()
RETURNS TRIGGER AS $$
BEGIN
    -- 检查严重低血糖
    IF NEW.glucose_value < 3.0 THEN
        INSERT INTO glucose_alerts (user_id, alert_type, glucose_value, reading_time, severity)
        VALUES (NEW.user_id, 'severe_hypoglycemia', NEW.glucose_value, NEW.reading_time, 'critical');
    
    -- 检查严重高血糖
    ELSIF NEW.glucose_value > 16.7 THEN
        INSERT INTO glucose_alerts (user_id, alert_type, glucose_value, reading_time, severity)
        VALUES (NEW.user_id, 'severe_hyperglycemia', NEW.glucose_value, NEW.reading_time, 'critical');
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER cgm_glucose_alert 
    AFTER INSERT ON cgm_glucose_readings
    FOR EACH ROW 
    EXECUTE FUNCTION glucose_alert_trigger();
```

## 查询性能优化

### 1. 常用查询模式

```sql
-- 最近24小时血糖趋势
SELECT reading_time, glucose_value, trend_direction
FROM cgm_glucose_readings 
WHERE user_id = $1 
  AND reading_time >= NOW() - INTERVAL '24 hours'
ORDER BY reading_time DESC;

-- 按小时聚合的日内血糖模式
SELECT 
    EXTRACT(HOUR FROM reading_time) as hour,
    AVG(glucose_value) as avg_glucose,
    COUNT(*) as reading_count
FROM cgm_glucose_readings 
WHERE user_id = $1 
  AND date_partition >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY EXTRACT(HOUR FROM reading_time)
ORDER BY hour;
```

### 2. 数据清理策略

```sql
-- 定期清理过期原始数据 (保留1年)
DELETE FROM cgm_glucose_readings 
WHERE reading_time < NOW() - INTERVAL '1 year';

-- 数据归档到历史表
INSERT INTO cgm_glucose_readings_archive 
SELECT * FROM cgm_glucose_readings 
WHERE reading_time < NOW() - INTERVAL '6 months';
```

## 优势总结

1. **高性能写入**: 批量插入优化，支持每5分钟大量数据
2. **灵活查询**: 多维度索引支持各种分析需求
3. **实时监控**: 触发器实现异常值实时告警
4. **数据完整性**: 设备信息和数据质量追踪
5. **扩展性**: 分区表支持海量历史数据
6. **分析友好**: 预计算聚合数据提高查询效率

这个设计能很好地支持CGM设备的连续数据传输需求，你觉得如何？