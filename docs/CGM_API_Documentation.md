# CGM连续血糖监测系统 API接口文档

## 概述

FitFoodMed CGM API 提供完整的连续血糖监测功能，支持24小时不间断的血糖数据自动传输、实时监控、趋势分析和智能告警。

**API基础信息:**
- 基础URL: `https://api.fitfoodmed.com/api/v1/cgm`
- 认证方式: Bearer Token (JWT)
- 数据格式: JSON
- 字符编码: UTF-8

## 1. 设备管理接口

### 1.1 注册CGM设备

**POST** `/devices`

为用户注册新的CGM设备(如雅培瞬感、美敦力等)

**请求体:**
```json
{
    "device_id": "abbott_libre2_001",
    "device_model": "FreeStyle Libre 2", 
    "manufacturer": "Abbott",
    "firmware_version": "1.2.3",
    "sensor_serial_number": "SN123456789",
    "sensor_start_time": "2025-08-28T08:00:00Z",
    "sensor_life_hours": 336,
    "reading_interval_minutes": 5
}
```

**响应:**
```json
{
    "id": 1,
    "device_id": "abbott_libre2_001",
    "device_model": "FreeStyle Libre 2",
    "manufacturer": "Abbott", 
    "user_id": 123,
    "sensor_start_time": "2025-08-28T08:00:00Z",
    "sensor_expiry_time": "2025-09-11T08:00:00Z",
    "connection_status": "connected",
    "is_active": true,
    "sensor_remaining_hours": 334,
    "is_sensor_expired": false,
    "created_at": "2025-08-28T10:30:00Z"
}
```

### 1.2 获取用户设备列表

**GET** `/devices?include_inactive=false`

**响应:**
```json
[
    {
        "id": 1,
        "device_id": "abbott_libre2_001",
        "device_model": "FreeStyle Libre 2",
        "connection_status": "connected",
        "sensor_remaining_hours": 334,
        "last_sync_time": "2025-08-28T10:25:00Z"
    }
]
```

## 2. 血糖数据上传接口 (核心功能)

### 2.1 批量上传血糖读数

**POST** `/glucose-readings/batch`

**这是核心接口**，支持CGM设备每5分钟自动批量传输血糖数据。

**请求体:**
```json
{
    "device_id": "abbott_libre2_001",
    "api_version": "v1",
    "readings": [
        {
            "reading_time": "2025-08-28T10:00:00Z",
            "glucose_value": 6.8,
            "glucose_unit": "mmol/L",
            "trend_direction": "stable",
            "trend_rate": 0.0,
            "signal_strength": 95,
            "data_quality": "normal",
            "battery_level": 78,
            "sensor_age_hours": 48,
            "skin_temperature": 36.5,
            "raw_data": {
                "original_value": 122.4,
                "unit": "mg/dL",
                "device_timestamp": 1693219200
            }
        },
        {
            "reading_time": "2025-08-28T10:05:00Z", 
            "glucose_value": 7.1,
            "trend_direction": "rising",
            "signal_strength": 92,
            "battery_level": 78
        }
    ]
}
```

**参数说明:**
- `glucose_value`: 血糖值，支持1.0-40.0 mmol/L
- `trend_direction`: 趋势方向 (rising_fast/rising/stable/falling/falling_fast)
- `signal_strength`: 信号强度 0-100%
- `data_quality`: 数据质量 (normal/low_signal/sensor_error/calibration_needed)

**响应:**
```json
{
    "success": true,
    "message": "数据上传成功",
    "processed_count": 2,
    "failed_count": 0,
    "device_id": "abbott_libre2_001",
    "upload_time": "2025-08-28T10:30:15Z",
    "errors": []
}
```

**错误处理:**
```json
{
    "success": false,
    "message": "部分数据上传失败",
    "processed_count": 1,
    "failed_count": 1,
    "errors": [
        "读数时间 2025-08-28T10:05:00Z 的血糖值超出正常范围"
    ]
}
```

## 3. 血糖数据查询接口

### 3.1 查询血糖读数

**GET** `/glucose-readings?start_time=2025-08-28T00:00:00Z&end_time=2025-08-28T23:59:59Z&limit=100`

**查询参数:**
- `start_time`: 开始时间 (ISO 8601格式)
- `end_time`: 结束时间
- `device_id`: 设备ID筛选
- `data_quality`: 数据质量筛选
- `glucose_min`: 血糖最小值筛选
- `glucose_max`: 血糖最大值筛选
- `limit`: 返回数量 (1-1000，默认100)
- `offset`: 偏移量

**响应:**
```json
[
    {
        "id": 12345,
        "user_id": 123,
        "device_id": "abbott_libre2_001",
        "reading_time": "2025-08-28T10:00:00Z",
        "received_at": "2025-08-28T10:00:15Z",
        "glucose_value": 6.8,
        "glucose_unit": "mmol/L",
        "trend_direction": "stable",
        "signal_strength": 95,
        "data_quality": "normal",
        "battery_level": 78,
        "glucose_level_category": "normal",
        "is_critical": false,
        "minutes_ago": 30
    }
]
```

### 3.2 获取最新血糖读数

**GET** `/glucose-readings/latest?device_id=abbott_libre2_001`

返回最新的一条血糖记录，用于实时监控显示。

## 4. 实时监控接口

### 4.1 CGM监控概览

**GET** `/overview`

返回用户CGM系统的总体概览信息。

**响应:**
```json
{
    "user_id": 123,
    "latest_glucose": 7.2,
    "latest_reading_time": "2025-08-28T10:25:00Z",
    "trend_direction": "rising",
    "glucose_level_category": "normal",
    "minutes_since_last_reading": 5,
    
    "today_avg_glucose": 6.8,
    "today_tir": 85.5,
    "today_readings_count": 144,
    
    "active_devices_count": 1,
    "devices_status": [
        {
            "device_id": "abbott_libre2_001",
            "connection_status": "connected",
            "battery_level": 78,
            "sensor_remaining_hours": 334
        }
    ],
    
    "unresolved_alerts_count": 2,
    "latest_alert": {
        "id": 456,
        "alert_type": "hyperglycemia",
        "glucose_value": 11.5,
        "severity": "medium",
        "alert_time": "2025-08-28T09:30:00Z"
    }
}
```

### 4.2 实时监控数据

**GET** `/realtime-monitor`

返回最近24小时的实时监控数据，适用于图表展示。

**响应:**
```json
{
    "user_id": 123,
    "time_range": "24h",
    "data_points": [
        {
            "time": "2025-08-28T10:00:00Z",
            "glucose": 6.8,
            "trend": "stable",
            "quality": "normal"
        }
    ],
    "current_status": {
        "glucose_level": "normal",
        "trend_direction": "rising",
        "alert_count": 0
    }
}
```

## 5. 血糖趋势分析接口

### 5.1 趋势分析

**GET** `/trend-analysis?device_id=abbott_libre2_001&time_range=24h`

**时间范围选项:**
- `1h`: 1小时
- `6h`: 6小时  
- `12h`: 12小时
- `24h`: 24小时
- `7d`: 7天
- `30d`: 30天

**响应:**
```json
{
    "user_id": 123,
    "device_id": "abbott_libre2_001", 
    "time_range": "24h",
    "data_points": [
        {
            "time": "2025-08-28T10:00:00Z",
            "glucose": 6.8,
            "trend_rate": 0.0
        }
    ],
    "statistics": {
        "avg_glucose": 7.1,
        "min_glucose": 5.2,
        "max_glucose": 11.8,
        "time_in_range_percent": 78.5,
        "coefficient_of_variation": 24.2
    },
    "trend_analysis": {
        "overall_trend": "stable",
        "volatility": "low",
        "peak_times": ["07:30", "12:30", "19:00"],
        "trough_times": ["03:00", "10:00", "16:00"]
    }
}
```

### 5.2 血糖日内模式分析

**GET** `/daily-pattern?days=7`

分析指定天数内的血糖日内变化模式。

**响应:**
```json
{
    "user_id": 123,
    "analysis_days": 7,
    "daily_pattern": {
        "hourly_averages": [
            {"hour": 0, "avg_glucose": 6.2, "std_dev": 0.8},
            {"hour": 1, "avg_glucose": 6.0, "std_dev": 0.6}
        ],
        "meal_responses": {
            "breakfast_peak": {"avg_peak": 8.5, "time_to_peak": 90},
            "lunch_peak": {"avg_peak": 9.2, "time_to_peak": 75},
            "dinner_peak": {"avg_peak": 8.8, "time_to_peak": 85}
        },
        "dawn_phenomenon": {
            "detected": true,
            "rise_start_time": "05:30",
            "peak_time": "07:00", 
            "rise_magnitude": 1.8
        }
    }
}
```

## 6. 血糖告警接口

### 6.1 获取告警记录

**GET** `/alerts?unresolved_only=true&limit=50`

**告警类型:**
- `severe_hypoglycemia`: 严重低血糖 (<3.0 mmol/L)
- `hypoglycemia`: 低血糖 (3.0-3.8 mmol/L)
- `hyperglycemia`: 高血糖 (10.1-13.9 mmol/L)
- `severe_hyperglycemia`: 严重高血糖 (>13.9 mmol/L)
- `rapid_rise`: 血糖快速上升
- `rapid_fall`: 血糖快速下降
- `sensor_error`: 传感器错误

**响应:**
```json
[
    {
        "id": 789,
        "user_id": 123,
        "alert_type": "hyperglycemia",
        "glucose_value": 11.2,
        "alert_time": "2025-08-28T14:30:00Z",
        "severity": "medium",
        "is_acknowledged": false,
        "is_resolved": false,
        "notification_sent": true,
        "alert_description": "高血糖 (10.1-13.9 mmol/L)",
        "created_at": "2025-08-28T14:30:05Z"
    }
]
```

### 6.2 确认告警

**POST** `/alerts/789/acknowledge`

**响应:**
```json
{
    "message": "告警已确认",
    "alert_id": 789
}
```

### 6.3 解决告警

**POST** `/alerts/789/resolve`

## 7. 统计分析接口

### 7.1 小时级统计

**GET** `/statistics/hourly?device_id=abbott_libre2_001&start_date=2025-08-28&end_date=2025-08-28`

**响应:**
```json
[
    {
        "id": 123,
        "user_id": 123,
        "device_id": "abbott_libre2_001",
        "hour_timestamp": "2025-08-28T10:00:00Z",
        "reading_count": 12,
        "data_coverage_minutes": 60,
        "avg_glucose": 7.2,
        "min_glucose": 6.5,
        "max_glucose": 8.1,
        "tir_3_9_to_10_0": 100.0,
        "coefficient_of_variation": 8.5,
        "created_at": "2025-08-28T11:00:00Z"
    }
]
```

### 7.2 日级统计

**GET** `/statistics/daily?device_id=abbott_libre2_001&start_date=2025-08-28`

**响应:**
```json
[
    {
        "id": 456,
        "user_id": 123,
        "device_id": "abbott_libre2_001",
        "date_recorded": "2025-08-28",
        "total_readings": 288,
        "data_completeness_percentage": 98.6,
        "avg_glucose": 7.1,
        "glucose_management_indicator": 7.2,
        "estimated_hba1c": 6.8,
        "tir_normal_3_9_to_10_0": 82.5,
        "coefficient_of_variation": 22.1,
        "diabetes_risk_level": "normal",
        "created_at": "2025-08-29T00:30:00Z"
    }
]
```

## 8. 分析报告接口

### 8.1 生成血糖分析报告

**GET** `/reports/analysis?report_period=weekly&device_id=abbott_libre2_001`

**响应:**
```json
{
    "user_id": 123,
    "report_period": "weekly",
    "start_date": "2025-08-22",
    "end_date": "2025-08-28",
    
    "total_readings": 2016,
    "avg_glucose": 7.2,
    "glucose_variability": 1.8,
    
    "time_in_ranges": {
        "very_low_below_3_0": 0.5,
        "low_3_0_to_3_8": 2.1,
        "normal_3_9_to_10_0": 78.2,
        "high_10_1_to_13_9": 18.7,
        "very_high_above_13_9": 0.5
    },
    
    "hypoglycemia_risk": "低风险",
    "hyperglycemia_risk": "中风险", 
    "overall_control": "良好",
    
    "recommendations": [
        "您的血糖控制整体良好，目标范围时间达到78.2%",
        "建议关注餐后血糖管理，减少高血糖时间",
        "保持当前的血糖监测频率"
    ],
    
    "generated_at": "2025-08-28T15:30:00Z"
}
```

## 9. 设备同步接口

### 9.1 获取设备同步状态

**GET** `/sync-status`

**响应:**
```json
[
    {
        "device_id": "abbott_libre2_001",
        "last_sync_time": "2025-08-28T10:25:00Z",
        "sync_status": "success",
        "last_reading_time": "2025-08-28T10:25:00Z", 
        "pending_readings_count": 0,
        "battery_level": 78,
        "connection_quality": "excellent"
    }
]
```

### 9.2 触发设备同步

**POST** `/sync/abbott_libre2_001`

手动触发设备数据同步。

**响应:**
```json
{
    "message": "同步任务已启动",
    "device_id": "abbott_libre2_001"
}
```

## 10. 数据导出接口

### 10.1 导出血糖数据

**GET** `/export/glucose-data?format=csv&start_date=2025-08-01&end_date=2025-08-28&device_id=abbott_libre2_001`

**支持格式:**
- `csv`: CSV文件
- `excel`: Excel文件  
- `json`: JSON数据

**CSV导出示例:**
```csv
时间,血糖值(mmol/L),趋势,数据质量,信号强度,电池电量
2025-08-28 10:00:00,6.8,stable,normal,95,78
2025-08-28 10:05:00,7.1,rising,normal,92,78
```

## 错误代码和处理

### 常见HTTP状态码

- `200`: 请求成功
- `201`: 创建成功
- `400`: 请求参数错误
- `401`: 未授权访问
- `404`: 资源不存在
- `409`: 资源冲突 (如设备ID重复)
- `422`: 数据验证失败
- `500`: 服务器内部错误

### 错误响应格式

```json
{
    "error": {
        "code": "INVALID_GLUCOSE_VALUE",
        "message": "血糖值必须在1.0-40.0 mmol/L范围内",
        "details": {
            "field": "glucose_value", 
            "value": 45.0,
            "constraint": "1.0 <= value <= 40.0"
        }
    }
}
```

## 使用建议

### 1. 设备集成最佳实践

1. **批量上传**: 每5分钟收集一批数据后统一上传，而不是单条发送
2. **错误重试**: 网络错误时实现指数退避重试机制
3. **数据缓存**: 设备端缓存未上传数据，确保数据不丢失
4. **时间同步**: 确保设备时间准确，避免时间戳错误

### 2. 数据查询优化

1. **分页查询**: 大量数据查询时使用limit和offset分页
2. **时间范围**: 避免查询过长时间范围，建议单次查询不超过30天
3. **缓存利用**: 频繁查询的数据考虑客户端缓存

### 3. 告警处理

1. **实时监控**: 对critical级别告警实现实时推送
2. **告警去重**: 避免相同类型告警频繁触发
3. **智能提醒**: 基于用户习惯智能调整告警阈值

---

**API版本**: v1.0  
**文档更新**: 2025-08-28  
**技术支持**: api-support@fitfoodmed.com