"""
CGM连续血糖监测相关的Pydantic模式
数据验证和序列化
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from decimal import Decimal


# ========================================
# CGM设备相关模式
# ========================================

class CGMDeviceBase(BaseModel):
    device_id: str = Field(..., max_length=50, description="设备唯一标识")
    device_model: str = Field(..., max_length=50, description="设备型号")
    manufacturer: str = Field(..., max_length=30, description="制造商")
    firmware_version: Optional[str] = Field(None, max_length=20, description="固件版本")


class CGMDeviceCreate(CGMDeviceBase):
    """创建CGM设备"""
    user_id: int = Field(..., description="用户ID")
    sensor_serial_number: Optional[str] = Field(None, description="传感器序列号")
    sensor_start_time: Optional[datetime] = Field(None, description="传感器启用时间")
    sensor_life_hours: int = Field(336, description="传感器寿命(小时)")
    reading_interval_minutes: int = Field(5, description="读数间隔(分钟)")


class CGMDeviceUpdate(BaseModel):
    """更新CGM设备"""
    device_model: Optional[str] = None
    firmware_version: Optional[str] = None
    sensor_serial_number: Optional[str] = None
    connection_status: Optional[str] = Field(None, regex="^(connected|disconnected|error)$")
    is_active: Optional[bool] = None
    alert_settings: Optional[Dict[str, Any]] = None


class CGMDevice(CGMDeviceBase):
    """CGM设备完整信息"""
    id: int
    user_id: int
    sensor_start_time: Optional[datetime]
    sensor_expiry_time: Optional[datetime]
    connection_status: str
    is_active: bool
    last_sync_time: Optional[datetime]
    sensor_remaining_hours: int
    is_sensor_expired: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ========================================
# 血糖读数相关模式
# ========================================

class GlucoseReadingBase(BaseModel):
    """血糖读数基础模式"""
    reading_time: datetime = Field(..., description="血糖读数时间")
    glucose_value: Decimal = Field(..., ge=1.0, le=40.0, description="血糖值(mmol/L)")
    glucose_unit: str = Field("mmol/L", regex="^(mmol/L|mg/dL)$")
    
    @validator('glucose_value')
    def validate_glucose_value(cls, v):
        # 确保精度为2位小数
        return round(v, 2)


class GlucoseReadingCreate(GlucoseReadingBase):
    """创建单个血糖读数"""
    trend_direction: Optional[str] = Field(None, regex="^(rising_fast|rising|stable|falling|falling_fast|unknown)$")
    trend_rate: Optional[Decimal] = Field(None, description="变化率 mmol/L/min")
    signal_strength: Optional[int] = Field(None, ge=0, le=100, description="信号强度")
    data_quality: str = Field("normal", regex="^(normal|low_signal|sensor_error|calibration_needed|interference)$")
    battery_level: Optional[int] = Field(None, ge=0, le=100, description="电池电量")
    sensor_age_hours: Optional[int] = Field(None, ge=0, description="传感器使用时长")
    skin_temperature: Optional[Decimal] = Field(None, description="皮肤温度")
    ambient_temperature: Optional[Decimal] = Field(None, description="环境温度")
    raw_data: Optional[Dict[str, Any]] = Field(None, description="原始数据")


class BatchGlucoseReadingCreate(BaseModel):
    """批量血糖读数创建"""
    device_id: str = Field(..., description="设备ID")
    readings: List[GlucoseReadingCreate] = Field(..., min_items=1, max_items=100, description="血糖读数列表")
    api_version: str = Field("v1", description="API版本")
    
    @validator('readings')
    def validate_readings_count(cls, v):
        if len(v) > 100:
            raise ValueError('单次最多上传100个读数')
        return v


class GlucoseReading(GlucoseReadingBase):
    """血糖读数完整信息"""
    id: int
    user_id: int
    device_id: str
    received_at: datetime
    trend_direction: Optional[str]
    signal_strength: Optional[int]
    data_quality: str
    battery_level: Optional[int]
    glucose_level_category: str
    is_critical: bool
    minutes_ago: int
    
    class Config:
        from_attributes = True


class GlucoseReadingQuery(BaseModel):
    """血糖读数查询参数"""
    start_time: Optional[datetime] = Field(None, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    device_id: Optional[str] = Field(None, description="设备ID")
    data_quality: Optional[str] = Field(None, description="数据质量过滤")
    glucose_min: Optional[Decimal] = Field(None, ge=0, description="血糖最小值")
    glucose_max: Optional[Decimal] = Field(None, le=50, description="血糖最大值")
    limit: int = Field(100, ge=1, le=1000, description="返回数量限制")
    offset: int = Field(0, ge=0, description="偏移量")


# ========================================
# 血糖告警相关模式
# ========================================

class GlucoseAlertBase(BaseModel):
    """血糖告警基础模式"""
    alert_type: str = Field(..., description="告警类型")
    glucose_value: Optional[Decimal] = Field(None, description="触发告警的血糖值")
    severity: str = Field(..., regex="^(low|medium|high|critical)$", description="严重程度")


class GlucoseAlertCreate(GlucoseAlertBase):
    """创建血糖告警"""
    user_id: int
    cgm_reading_id: Optional[int] = None
    alert_message: Optional[str] = None


class GlucoseAlert(GlucoseAlertBase):
    """血糖告警完整信息"""
    id: int
    user_id: int
    alert_time: datetime
    is_acknowledged: bool
    is_resolved: bool
    notification_sent: bool
    alert_description: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ========================================
# 统计数据相关模式
# ========================================

class CGMHourlyStatsBase(BaseModel):
    """CGM小时统计基础模式"""
    hour_timestamp: datetime
    reading_count: int
    avg_glucose: Decimal
    min_glucose: Decimal
    max_glucose: Decimal


class CGMHourlyStat(CGMHourlyStatsBase):
    """CGM小时统计完整信息"""
    id: int
    user_id: int
    device_id: str
    data_coverage_minutes: Optional[int]
    tir_3_9_to_10_0: Optional[Decimal]  # 目标范围时间
    coefficient_of_variation: Optional[Decimal]  # 变异系数
    created_at: datetime
    
    class Config:
        from_attributes = True


class CGMDailyStatsBase(BaseModel):
    """CGM日统计基础模式"""
    date_recorded: date
    total_readings: int
    avg_glucose: Decimal
    data_completeness_percentage: Optional[Decimal]


class CGMDailyStat(CGMDailyStatsBase):
    """CGM日统计完整信息"""
    id: int
    user_id: int
    device_id: str
    glucose_management_indicator: Optional[Decimal]  # GMI
    estimated_hba1c: Optional[Decimal]
    tir_normal_3_9_to_10_0: Optional[Decimal]        # 正常范围时间
    coefficient_of_variation: Optional[Decimal]       # 变异系数
    diabetes_risk_level: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ========================================
# 响应模式
# ========================================

class BatchUploadResponse(BaseModel):
    """批量上传响应"""
    success: bool
    message: str
    processed_count: int
    failed_count: int = 0
    device_id: str
    upload_time: datetime
    errors: List[str] = []


class CGMOverviewResponse(BaseModel):
    """CGM概览响应"""
    user_id: int
    latest_glucose: Optional[Decimal]
    latest_reading_time: Optional[datetime]
    trend_direction: Optional[str]
    glucose_level_category: str
    minutes_since_last_reading: Optional[int]
    
    # 今日统计
    today_avg_glucose: Optional[Decimal]
    today_tir: Optional[Decimal]
    today_readings_count: int
    
    # 设备状态
    active_devices_count: int
    devices_status: List[Dict[str, Any]]
    
    # 未处理告警
    unresolved_alerts_count: int
    latest_alert: Optional[GlucoseAlert]


class GlucoseTrendResponse(BaseModel):
    """血糖趋势响应"""
    user_id: int
    device_id: str
    time_range: str
    data_points: List[Dict[str, Any]]
    statistics: Dict[str, Any]
    trend_analysis: Dict[str, Any]


# ========================================
# 分析报告模式
# ========================================

class GlucoseAnalysisReport(BaseModel):
    """血糖分析报告"""
    user_id: int
    report_period: str  # daily, weekly, monthly
    start_date: date
    end_date: date
    
    # 基础统计
    total_readings: int
    avg_glucose: Decimal
    glucose_variability: Decimal
    
    # 时间范围分析
    time_in_ranges: Dict[str, Decimal]
    
    # 风险评估
    hypoglycemia_risk: str
    hyperglycemia_risk: str
    overall_control: str
    
    # 建议
    recommendations: List[str]
    
    generated_at: datetime


# ========================================
# 设备同步相关模式  
# ========================================

class DeviceSyncStatus(BaseModel):
    """设备同步状态"""
    device_id: str
    last_sync_time: Optional[datetime]
    sync_status: str  # success, failed, in_progress
    last_reading_time: Optional[datetime]
    pending_readings_count: int
    battery_level: Optional[int]
    connection_quality: str


class SyncHistoryQuery(BaseModel):
    """同步历史查询"""
    device_id: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    sync_status: Optional[str] = None
    limit: int = Field(50, ge=1, le=200)