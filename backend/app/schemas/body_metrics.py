"""
身体指标人工输入相关的Pydantic模式
支持用户手动记录体重、体脂率等指标
"""

from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime, date
from decimal import Decimal


class BodyMetricsManualInput(BaseModel):
    """身体指标人工输入模式"""
    
    # 必填基础指标
    weight: Decimal = Field(..., ge=10.0, le=500.0, description="体重(kg)")
    measured_at: datetime = Field(..., description="测量时间")
    
    # 可选身体成分指标
    body_fat_percentage: Optional[Decimal] = Field(None, ge=3.0, le=60.0, description="体脂率(%)")
    muscle_mass: Optional[Decimal] = Field(None, ge=5.0, le=150.0, description="肌肉重量(kg)")
    muscle_percentage: Optional[Decimal] = Field(None, ge=20.0, le=70.0, description="肌肉率(%)")
    
    # 可选脂肪分布
    visceral_fat_level: Optional[Decimal] = Field(None, ge=1.0, le=30.0, description="内脏脂肪等级")
    
    # 可选水分指标
    body_water_percentage: Optional[Decimal] = Field(None, ge=40.0, le=75.0, description="体水分率(%)")
    
    # 可选其他指标
    bone_mass: Optional[Decimal] = Field(None, ge=1.0, le=10.0, description="骨量(kg)")
    basal_metabolic_rate: Optional[int] = Field(None, ge=800, le=3000, description="基础代谢率(kcal/day)")
    
    # 可选血压指标
    systolic_pressure: Optional[int] = Field(None, ge=70, le=250, description="收缩压(mmHg)")
    diastolic_pressure: Optional[int] = Field(None, ge=40, le=150, description="舒张压(mmHg)")
    heart_rate: Optional[int] = Field(None, ge=30, le=200, description="心率(bpm)")
    
    # 测量环境
    measurement_device: Optional[str] = Field(None, max_length=100, description="测量设备")
    notes: Optional[str] = Field(None, max_length=500, description="备注")
    
    @validator('weight')
    def validate_weight(cls, v):
        return round(v, 2)
    
    @validator('body_fat_percentage', 'muscle_percentage', 'body_water_percentage', pre=True)
    def validate_percentages(cls, v):
        if v is not None:
            return round(v, 2)
        return v


class BodyMetricsQuickInput(BaseModel):
    """快速输入模式 - 只录入核心指标"""
    
    weight: Decimal = Field(..., ge=10.0, le=500.0, description="体重(kg)")
    measured_at: Optional[datetime] = Field(None, description="测量时间，默认当前时间")
    body_fat_percentage: Optional[Decimal] = Field(None, ge=3.0, le=60.0, description="体脂率(%)")
    notes: Optional[str] = Field(None, max_length=200, description="简短备注")
    
    @validator('measured_at', pre=True, always=True)
    def set_measured_at(cls, v):
        return v or datetime.utcnow()


class BodyMetricsUpdate(BaseModel):
    """更新身体指标"""
    
    weight: Optional[Decimal] = Field(None, ge=10.0, le=500.0)
    body_fat_percentage: Optional[Decimal] = Field(None, ge=3.0, le=60.0)
    muscle_mass: Optional[Decimal] = Field(None, ge=5.0, le=150.0)
    muscle_percentage: Optional[Decimal] = Field(None, ge=20.0, le=70.0)
    visceral_fat_level: Optional[Decimal] = Field(None, ge=1.0, le=30.0)
    body_water_percentage: Optional[Decimal] = Field(None, ge=40.0, le=75.0)
    systolic_pressure: Optional[int] = Field(None, ge=70, le=250)
    diastolic_pressure: Optional[int] = Field(None, ge=40, le=150)
    heart_rate: Optional[int] = Field(None, ge=30, le=200)
    notes: Optional[str] = Field(None, max_length=500)


class BodyMetricsResponse(BaseModel):
    """身体指标响应"""
    
    id: int
    user_id: int
    measured_at: datetime
    
    # 基础指标
    weight: Optional[Decimal]
    bmi: Optional[Decimal]  # 自动计算
    body_fat_percentage: Optional[Decimal]
    
    # 肌肉相关
    muscle_mass: Optional[Decimal]
    muscle_percentage: Optional[Decimal]
    
    # 其他指标
    visceral_fat_level: Optional[Decimal]
    body_water_percentage: Optional[Decimal]
    basal_metabolic_rate: Optional[int]
    
    # 血压
    systolic_pressure: Optional[int]
    diastolic_pressure: Optional[int] 
    heart_rate: Optional[int]
    
    # 记录信息
    measurement_device: Optional[str]
    data_source: str  # 'manual' for 人工输入
    notes: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class BodyMetricsHistory(BaseModel):
    """身体指标历史记录"""
    
    user_id: int
    date_range: str
    total_records: int
    
    # 趋势数据
    weight_trend: List[dict]  # [{"date": "2025-08-28", "value": 70.5}]
    body_fat_trend: List[dict]
    muscle_trend: List[dict]
    
    # 统计分析
    weight_change: Decimal  # 相比起始的变化
    avg_weight: Decimal
    goal_progress: Optional[Decimal]  # 目标达成进度%
    
    # 变化趋势
    trend_direction: str  # 'improving', 'stable', 'declining'
    weekly_change_avg: Decimal
    
    generated_at: datetime


class UserProfileUpdate(BaseModel):
    """用户基础信息更新"""
    
    nickname: Optional[str] = Field(None, max_length=100)
    gender: Optional[int] = Field(None, ge=0, le=2, description="0:未知, 1:男, 2:女")
    birth_date: Optional[date] = Field(None, description="出生日期")
    height: Optional[Decimal] = Field(None, ge=50.0, le=300.0, description="身高(cm)")
    
    # 目标设置
    target_weight: Optional[Decimal] = Field(None, ge=20.0, le=500.0, description="目标体重")
    target_body_fat: Optional[Decimal] = Field(None, ge=3.0, le=60.0, description="目标体脂率")
    target_date: Optional[date] = Field(None, description="目标达成日期")
    
    # 生活方式
    activity_level: Optional[int] = Field(None, ge=1, le=5, description="活动水平")
    
    @validator('birth_date')
    def validate_birth_date(cls, v):
        if v and v > date.today():
            raise ValueError('出生日期不能大于当前日期')
        return v
    
    @validator('target_date')
    def validate_target_date(cls, v):
        if v and v < date.today():
            raise ValueError('目标日期不能小于当前日期')
        return v