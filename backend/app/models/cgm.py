"""
CGM连续血糖监测相关数据模型
支持24小时自动数据传输
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Text, DECIMAL, SmallInteger, BigInteger, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime, date
from typing import Optional

from app.db.base_class import Base


class CGMDevice(Base):
    """CGM设备管理模型"""
    
    __tablename__ = "cgm_devices"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_id = Column(String(50), unique=True, nullable=False, index=True)
    
    # 设备信息
    device_model = Column(String(50), nullable=False)
    manufacturer = Column(String(30), nullable=False)
    firmware_version = Column(String(20))
    
    # 传感器信息
    sensor_serial_number = Column(String(50))
    sensor_start_time = Column(DateTime(timezone=True))
    sensor_expiry_time = Column(DateTime(timezone=True))
    sensor_warmup_hours = Column(Integer, default=1)
    sensor_life_hours = Column(Integer, default=336)  # 14天
    
    # 校准设置
    requires_calibration = Column(Boolean, default=False)
    calibration_frequency_hours = Column(Integer)
    last_calibration_time = Column(DateTime(timezone=True))
    
    # 设备状态
    is_active = Column(Boolean, default=True)
    connection_status = Column(String(20), default='connected')
    last_sync_time = Column(DateTime(timezone=True))
    
    # 设备配置
    reading_interval_minutes = Column(Integer, default=5)
    alert_settings = Column(JSONB, default={})
    
    # 系统字段
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系定义
    user = relationship("User", back_populates="cgm_devices")
    glucose_readings = relationship("CGMGlucoseReading", back_populates="device")
    
    @property
    def sensor_remaining_hours(self) -> int:
        """传感器剩余使用时间"""
        if not self.sensor_expiry_time:
            return 0
        remaining = self.sensor_expiry_time - datetime.utcnow()
        return max(0, int(remaining.total_seconds() / 3600))
    
    @property
    def is_sensor_expired(self) -> bool:
        """传感器是否已过期"""
        if not self.sensor_expiry_time:
            return False
        return datetime.utcnow() >= self.sensor_expiry_time
    
    def __repr__(self):
        return f"<CGMDevice(id={self.id}, device_id={self.device_id}, model={self.device_model})>"


class CGMGlucoseReading(Base):
    """CGM血糖读数模型 - 核心时序数据表"""
    
    __tablename__ = "cgm_glucose_readings"
    
    id = Column(BigInteger, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    device_id = Column(String(50), ForeignKey("cgm_devices.device_id"), nullable=False)
    
    # 核心时间戳
    reading_time = Column(DateTime(timezone=True), nullable=False, index=True)  # 设备时间
    received_at = Column(DateTime(timezone=True), default=datetime.utcnow)     # 服务器接收时间
    
    # 血糖数据
    glucose_value = Column(DECIMAL(5, 2), nullable=False)  # mmol/L
    glucose_unit = Column(String(10), default='mmol/L')
    
    # 数据质量
    signal_strength = Column(SmallInteger)  # 0-100
    data_quality = Column(String(20), default='normal')
    is_calibration = Column(Boolean, default=False)
    
    # 血糖趋势
    trend_direction = Column(String(20))  # rising_fast, rising, stable, falling, falling_fast
    trend_rate = Column(DECIMAL(4, 2))    # mmol/L per minute
    
    # 设备状态
    battery_level = Column(SmallInteger)   # 0-100
    sensor_age_hours = Column(Integer)
    
    # 环境数据 (部分设备支持)
    skin_temperature = Column(DECIMAL(4, 1))
    ambient_temperature = Column(DECIMAL(4, 1))
    
    # 原始数据备份
    raw_data = Column(JSONB)
    
    # 数据来源
    api_version = Column(String(10), default='v1')
    data_source = Column(String(30), default='device')
    
    # 分区键 (生成列)
    date_partition = Column(Date)  # 在SQL中定义为GENERATED ALWAYS AS
    
    # 关系定义
    user = relationship("User", back_populates="cgm_readings")
    device = relationship("CGMDevice", back_populates="glucose_readings")
    alerts = relationship("GlucoseAlert", back_populates="cgm_reading")
    
    @property
    def glucose_level_category(self) -> str:
        """血糖水平分类"""
        if self.glucose_value < 3.0:
            return 'severe_low'
        elif 3.0 <= self.glucose_value <= 3.8:
            return 'low'
        elif 3.9 <= self.glucose_value <= 10.0:
            return 'normal'
        elif 10.1 <= self.glucose_value <= 13.9:
            return 'high'
        else:
            return 'severe_high'
    
    @property
    def is_critical(self) -> bool:
        """是否为危急值"""
        return self.glucose_value < 3.0 or self.glucose_value > 16.7
    
    @property
    def minutes_ago(self) -> int:
        """距现在多少分钟"""
        delta = datetime.utcnow() - self.reading_time.replace(tzinfo=None)
        return int(delta.total_seconds() / 60)
    
    def __repr__(self):
        return f"<CGMGlucoseReading(id={self.id}, glucose={self.glucose_value}, time={self.reading_time})>"


class GlucoseAlert(Base):
    """血糖告警记录模型"""
    
    __tablename__ = "glucose_alerts"
    
    id = Column(BigInteger, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    cgm_reading_id = Column(BigInteger, ForeignKey("cgm_glucose_readings.id"), nullable=True)
    
    # 告警信息
    alert_type = Column(String(30), nullable=False)
    glucose_value = Column(DECIMAL(5, 2))
    alert_time = Column(DateTime(timezone=True), nullable=False)
    severity = Column(String(20), nullable=False)  # low, medium, high, critical
    
    # 告警状态
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_at = Column(DateTime(timezone=True))
    is_resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime(timezone=True))
    
    # 通知状态
    notification_sent = Column(Boolean, default=False)
    notification_method = Column(String(20))  # sms, push, email
    
    alert_message = Column(Text)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    
    # 关系定义
    user = relationship("User", back_populates="glucose_alerts")
    cgm_reading = relationship("CGMGlucoseReading", back_populates="alerts")
    
    @property
    def alert_description(self) -> str:
        """告警描述"""
        descriptions = {
            'severe_hypoglycemia': '严重低血糖 (<3.0 mmol/L)',
            'hypoglycemia': '低血糖 (3.0-3.8 mmol/L)',
            'hyperglycemia': '高血糖 (10.1-13.9 mmol/L)',
            'severe_hyperglycemia': '严重高血糖 (>13.9 mmol/L)',
            'rapid_rise': '血糖快速上升',
            'rapid_fall': '血糖快速下降',
            'sensor_error': '传感器错误',
            'calibration_needed': '需要校准',
            'sensor_expiry': '传感器即将过期'
        }
        return descriptions.get(self.alert_type, self.alert_type)
    
    def __repr__(self):
        return f"<GlucoseAlert(id={self.id}, type={self.alert_type}, severity={self.severity})>"


class CGMHourlyStat(Base):
    """CGM小时级统计模型"""
    
    __tablename__ = "cgm_hourly_stats"
    
    id = Column(BigInteger, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_id = Column(String(50), nullable=False)
    hour_timestamp = Column(DateTime(timezone=True), nullable=False)
    
    # 基础统计
    reading_count = Column(Integer, nullable=False)
    data_coverage_minutes = Column(Integer)  # 该小时内有效数据覆盖分钟数
    
    # 血糖统计值
    avg_glucose = Column(DECIMAL(5, 2), nullable=False)
    min_glucose = Column(DECIMAL(5, 2), nullable=False)
    max_glucose = Column(DECIMAL(5, 2), nullable=False)
    median_glucose = Column(DECIMAL(5, 2))
    glucose_std_dev = Column(DECIMAL(5, 2))
    
    # 时间范围分析
    tir_3_9_to_10_0 = Column(DECIMAL(5, 2))      # 标准目标范围
    tir_3_9_to_7_8 = Column(DECIMAL(5, 2))       # 严格目标范围
    tar_level1_10_1_to_13_9 = Column(DECIMAL(5, 2))  # 轻度高血糖
    tar_level2_above_13_9 = Column(DECIMAL(5, 2))    # 重度高血糖
    tbr_level1_3_0_to_3_8 = Column(DECIMAL(5, 2))    # 轻度低血糖
    tbr_level2_below_3_0 = Column(DECIMAL(5, 2))     # 重度低血糖
    
    # 变异性指标
    coefficient_of_variation = Column(DECIMAL(5, 2))   # CV%
    glucose_variability = Column(DECIMAL(5, 2))
    
    # 趋势统计
    rising_trend_count = Column(Integer)
    falling_trend_count = Column(Integer)
    rapid_change_count = Column(Integer)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<CGMHourlyStat(id={self.id}, hour={self.hour_timestamp}, avg_glucose={self.avg_glucose})>"


class CGMDailyStat(Base):
    """CGM日级统计模型"""
    
    __tablename__ = "cgm_daily_stats"
    
    id = Column(BigInteger, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_id = Column(String(50), nullable=False)
    date_recorded = Column(Date, nullable=False)
    
    # 数据完整性
    total_readings = Column(Integer, nullable=False)
    expected_readings = Column(Integer, default=288)  # 每5分钟288个读数
    data_completeness_percentage = Column(DECIMAL(5, 2))
    missing_data_periods = Column(JSONB)  # 缺失时间段
    
    # 核心血糖指标
    avg_glucose = Column(DECIMAL(5, 2), nullable=False)
    glucose_management_indicator = Column(DECIMAL(5, 2))  # GMI
    estimated_hba1c = Column(DECIMAL(4, 2))             # 估算HbA1c
    
    # 血糖范围分布 (国际标准)
    tir_very_low_below_3_0 = Column(DECIMAL(5, 2))
    tir_low_3_0_to_3_8 = Column(DECIMAL(5, 2))
    tir_normal_3_9_to_10_0 = Column(DECIMAL(5, 2))
    tir_high_10_1_to_13_9 = Column(DECIMAL(5, 2))
    tir_very_high_above_13_9 = Column(DECIMAL(5, 2))
    tir_tight_3_9_to_7_8 = Column(DECIMAL(5, 2))        # 严格控制范围
    
    # 血糖变异性分析
    coefficient_of_variation = Column(DECIMAL(5, 2))     # CV%
    standard_deviation = Column(DECIMAL(5, 2))
    j_index = Column(DECIMAL(5, 2))                      # J指数
    lbgi = Column(DECIMAL(5, 2))                         # 低血糖指数
    hbgi = Column(DECIMAL(5, 2))                         # 高血糖指数
    adrr = Column(DECIMAL(5, 2))                         # 平均日风险范围
    
    # 昼夜节律
    dawn_phenomenon = Column(Boolean)                     # 黎明现象
    night_hypoglycemia_risk = Column(DECIMAL(5, 2))     # 夜间低血糖风险
    
    # 餐后血糖分析
    breakfast_peak_avg = Column(DECIMAL(5, 2))
    lunch_peak_avg = Column(DECIMAL(5, 2))
    dinner_peak_avg = Column(DECIMAL(5, 2))
    
    # 数据质量评估
    sensor_accuracy_score = Column(DECIMAL(5, 2))
    signal_quality_score = Column(DECIMAL(5, 2))
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def gmi_equivalent_hba1c(self) -> float:
        """GMI等效HbA1c值"""
        if self.glucose_management_indicator:
            return float(self.glucose_management_indicator)
        return 0.0
    
    @property
    def diabetes_risk_level(self) -> str:
        """糖尿病风险等级"""
        if not self.estimated_hba1c:
            return 'unknown'
        
        hba1c = float(self.estimated_hba1c)
        if hba1c < 6.5:
            return 'normal'
        elif hba1c < 7.0:
            return 'pre_diabetes'
        elif hba1c < 8.0:
            return 'diabetes_controlled'
        else:
            return 'diabetes_uncontrolled'
    
    def __repr__(self):
        return f"<CGMDailyStat(id={self.id}, date={self.date_recorded}, avg_glucose={self.avg_glucose})>"