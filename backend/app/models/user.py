"""
用户模型
定义用户相关的数据库模型
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Text, DECIMAL, SmallInteger, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime, date

from app.db.base_class import Base


class User(Base):
    """用户基础信息模型"""
    
    __tablename__ = "users"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 微信相关
    openid = Column(String(100), unique=True, nullable=False, index=True)
    nickname = Column(String(100))
    avatar_url = Column(Text)
    
    # 基础生理信息
    gender = Column(SmallInteger, nullable=False)  # 0: 未知, 1: 男, 2: 女
    birth_date = Column(Date)
    height = Column(DECIMAL(5, 2))  # 身高(cm)
    
    # 目标设置
    target_weight = Column(DECIMAL(5, 2))  # 目标体重(kg)
    target_body_fat = Column(DECIMAL(5, 2))  # 目标体脂率(%)
    target_date = Column(Date)  # 目标达成日期
    
    # 健康状况
    health_conditions = Column(JSONB, default={})  # 健康状况记录
    medications = Column(JSONB, default={})  # 用药情况
    activity_level = Column(SmallInteger, default=2)  # 活动水平 1-5
    
    # 系统字段
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime)  # 软删除
    is_active = Column(Boolean, default=True)
    
    # 关系定义
    body_metrics = relationship("BodyMetrics", back_populates="user")
    glucose_records = relationship("GlucoseRecord", back_populates="user")
    cgm_devices = relationship("CGMDevice", back_populates="user")
    cgm_readings = relationship("CGMGlucoseReading", back_populates="user")
    glucose_alerts = relationship("GlucoseAlert", back_populates="user")
    
    def __repr__(self):
        return f"<User(id={self.id}, nickname={self.nickname}, openid={self.openid})>"
    
    @property
    def age(self) -> int:
        """计算年龄"""
        if not self.birth_date:
            return 0
        today = date.today()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
    
    @property
    def is_male(self) -> bool:
        """是否为男性"""
        return self.gender == 1
    
    @property
    def is_female(self) -> bool:
        """是否为女性"""
        return self.gender == 2
    
    def calculate_bmr(self) -> float:
        """
        计算基础代谢率 (Basal Metabolic Rate)
        使用 Mifflin-St Jeor 方程
        男性: BMR = 10 × 体重(kg) + 6.25 × 身高(cm) - 5 × 年龄 + 5
        女性: BMR = 10 × 体重(kg) + 6.25 × 身高(cm) - 5 × 年龄 - 161
        """
        if not all([self.height, self.birth_date]):
            return 0.0
        
        # 需要最新体重数据，这里返回公式，实际计算在service层
        age = self.age
        height = float(self.height)
        
        if self.is_male:
            return lambda weight: 10 * weight + 6.25 * height - 5 * age + 5
        else:
            return lambda weight: 10 * weight + 6.25 * height - 5 * age - 161