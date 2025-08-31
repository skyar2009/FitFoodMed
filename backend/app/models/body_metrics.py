"""
身体指标模型
定义用户身体测量数据相关的数据库模型
"""

from sqlalchemy import Column, Integer, ForeignKey, DateTime, Date, DECIMAL, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base_class import Base


class BodyMetrics(Base):
    """身体指标记录模型"""
    
    __tablename__ = "body_metrics"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 外键
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # 记录信息
    record_date = Column(Date, nullable=False, index=True)
    record_time = Column(DateTime, default=datetime.utcnow)
    
    # 基础指标
    weight = Column(DECIMAL(5, 2))  # 体重(kg)
    body_fat_percentage = Column(DECIMAL(5, 2))  # 体脂率(%)
    muscle_mass = Column(DECIMAL(5, 2))  # 肌肉量(kg)
    bone_mass = Column(DECIMAL(5, 2))  # 骨量(kg)
    water_percentage = Column(DECIMAL(5, 2))  # 水分率(%)
    
    # 围度测量
    waist_circumference = Column(DECIMAL(5, 2))  # 腰围(cm)
    hip_circumference = Column(DECIMAL(5, 2))  # 臀围(cm)
    chest_circumference = Column(DECIMAL(5, 2))  # 胸围(cm)
    arm_circumference = Column(DECIMAL(5, 2))  # 臂围(cm)
    thigh_circumference = Column(DECIMAL(5, 2))  # 大腿围(cm)
    
    # 其他指标
    bmi = Column(DECIMAL(5, 2))  # BMI指数
    visceral_fat_level = Column(Integer)  # 内脏脂肪等级
    metabolic_age = Column(Integer)  # 代谢年龄
    
    # 备注
    notes = Column(Text)
    
    # 系统字段
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系定义
    user = relationship("User", back_populates="body_metrics")
    
    def __repr__(self):
        return f"<BodyMetrics(id={self.id}, user_id={self.user_id}, date={self.record_date}, weight={self.weight})>"
    
    def calculate_bmi(self, height: float) -> float:
        """
        计算BMI指数
        BMI = 体重(kg) / 身高(m)²
        """
        if not self.weight or not height:
            return 0.0
        height_m = height / 100  # 转换为米
        return float(self.weight) / (height_m ** 2)


class GlucoseRecord(Base):
    """血糖记录模型"""
    
    __tablename__ = "glucose_records"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 外键
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # 记录信息
    record_time = Column(DateTime, nullable=False, index=True)
    
    # 血糖值
    glucose_value = Column(DECIMAL(5, 2), nullable=False)  # 血糖值(mmol/L)
    
    # 测量时机
    # 1: 空腹, 2: 餐前, 3: 餐后1小时, 4: 餐后2小时, 5: 睡前, 6: 凌晨, 7: 随机
    measurement_timing = Column(Integer, nullable=False)
    
    # 备注
    notes = Column(Text)
    meal_description = Column(Text)  # 餐食描述
    
    # 系统字段
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系定义
    user = relationship("User", back_populates="glucose_records")
    
    def __repr__(self):
        return f"<GlucoseRecord(id={self.id}, user_id={self.user_id}, time={self.record_time}, value={self.glucose_value})>"