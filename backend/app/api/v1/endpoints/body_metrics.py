"""
身体指标管理API端点
支持用户手动输入各项身体指标（除血糖外）
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta, date
import logging

from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.models.body_metrics import BodyMetrics
from app.schemas.body_metrics import (
    BodyMetricsManualInput, BodyMetricsQuickInput, BodyMetricsUpdate,
    BodyMetricsResponse, BodyMetricsHistory, UserProfileUpdate
)
from app.services.body_metrics_service import body_metrics_service

router = APIRouter()
logger = logging.getLogger(__name__)


# ========================================
# 身体指标录入接口
# ========================================

@router.post("/record", response_model=BodyMetricsResponse, status_code=status.HTTP_201_CREATED)
async def record_body_metrics(
    metrics: BodyMetricsManualInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    录入身体指标 - 完整模式
    
    支持录入所有身体指标：
    - 体重 (必填)
    - 体脂率、肌肉量、肌肉率
    - 内脏脂肪、体水分率
    - 基础代谢率、骨量
    - 血压、心率
    
    **注意：血糖数据不在此接口，需通过CGM设备自动传输**
    """
    try:
        # 自动计算BMI
        if current_user.height and metrics.weight:
            height_m = float(current_user.height) / 100
            bmi = float(metrics.weight) / (height_m ** 2)
        else:
            bmi = None
        
        # 创建身体指标记录
        db_metrics = body_metrics_service.create_manual_record(
            db, metrics, current_user.id, bmi
        )
        
        logger.info(f"Body metrics recorded manually for user {current_user.id}")
        return db_metrics
        
    except Exception as e:
        logger.error(f"Failed to record body metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="身体指标录入失败"
        )


@router.post("/quick-record", response_model=BodyMetricsResponse)
async def quick_record_body_metrics(
    metrics: BodyMetricsQuickInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    快速录入身体指标
    
    简化版录入，只需要：
    - 体重 (必填)
    - 体脂率 (可选)
    - 简短备注 (可选)
    
    适用场景：
    - 每日快速称重记录
    - 家用体重秤简单数据
    - 临时记录
    """
    try:
        # 转换为完整模式
        full_metrics = BodyMetricsManualInput(
            weight=metrics.weight,
            measured_at=metrics.measured_at,
            body_fat_percentage=metrics.body_fat_percentage,
            notes=metrics.notes
        )
        
        # 计算BMI
        bmi = None
        if current_user.height:
            height_m = float(current_user.height) / 100
            bmi = float(metrics.weight) / (height_m ** 2)
        
        db_metrics = body_metrics_service.create_manual_record(
            db, full_metrics, current_user.id, bmi
        )
        
        return db_metrics
        
    except Exception as e:
        logger.error(f"Quick record failed: {str(e)}")
        raise HTTPException(status_code=500, detail="快速录入失败")


# ========================================
# 身体指标查询接口
# ========================================

@router.get("/records", response_model=List[BodyMetricsResponse])
async def get_body_metrics_records(
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    limit: int = Query(30, ge=1, le=100, description="返回数量限制"),
    offset: int = Query(0, ge=0, description="偏移量"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    查询身体指标记录
    
    支持按时间范围筛选用户手动输入的身体指标记录
    默认返回最近30条记录
    """
    # 默认查询最近30天
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    records = body_metrics_service.get_user_records(
        db, current_user.id, start_date, end_date, limit, offset
    )
    
    return records


@router.get("/records/latest", response_model=BodyMetricsResponse)
async def get_latest_body_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取最新的身体指标记录"""
    
    latest_record = body_metrics_service.get_latest_record(db, current_user.id)
    if not latest_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未找到身体指标记录"
        )
    
    return latest_record


@router.get("/records/{record_id}", response_model=BodyMetricsResponse)
async def get_body_metrics_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取指定的身体指标记录"""
    
    record = body_metrics_service.get_record_by_id(db, record_id, current_user.id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="记录不存在"
        )
    
    return record


# ========================================
# 身体指标修改接口
# ========================================

@router.put("/records/{record_id}", response_model=BodyMetricsResponse)
async def update_body_metrics_record(
    record_id: int,
    metrics_update: BodyMetricsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    更新身体指标记录
    
    允许用户修改已录入的身体指标数据
    - 支持部分字段更新
    - 自动重新计算BMI
    - 记录修改时间
    """
    
    record = body_metrics_service.update_record(
        db, record_id, metrics_update, current_user.id
    )
    
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="记录不存在或无权限修改"
        )
    
    return record


@router.delete("/records/{record_id}")
async def delete_body_metrics_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    删除身体指标记录
    
    软删除用户录入的身体指标记录
    """
    
    success = body_metrics_service.delete_record(db, record_id, current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="记录不存在或无权限删除"
        )
    
    return {"message": "记录已删除", "record_id": record_id}


# ========================================
# 趋势分析接口
# ========================================

@router.get("/history", response_model=BodyMetricsHistory)
async def get_body_metrics_history(
    days: int = Query(30, ge=7, le=365, description="查询天数"),
    include_trends: bool = Query(True, description="是否包含趋势分析"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    获取身体指标历史趋势
    
    分析指定时间范围内的身体指标变化：
    - 体重变化趋势
    - 体脂率变化
    - 肌肉量变化
    - 目标达成进度
    - 每周平均变化率
    """
    
    history = await body_metrics_service.get_history_analysis(
        db, current_user.id, days, include_trends
    )
    
    return history


@router.get("/progress")
async def get_weight_loss_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    获取减重进度分析
    
    基于用户目标计算减重进度：
    - 起始体重 vs 当前体重 vs 目标体重
    - 已减重量和剩余目标
    - 预计达成时间
    - 每周减重速率
    """
    
    progress = await body_metrics_service.calculate_weight_loss_progress(
        db, current_user.id
    )
    
    return progress


# ========================================
# 用户基础信息管理
# ========================================

@router.get("/profile", response_model=dict)
async def get_user_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    获取用户完整档案
    
    包含：
    - 基础信息（身高、性别、年龄等）
    - 目标设置
    - 最新身体指标
    - 减重进度概览
    """
    
    profile = body_metrics_service.get_user_complete_profile(db, current_user.id)
    return profile


@router.put("/profile")
async def update_user_profile(
    profile_update: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    更新用户基础信息
    
    可更新：
    - 身高、性别、出生日期
    - 减重目标设置
    - 活动水平
    
    **注意：身高更新会影响BMI计算**
    """
    
    updated_user = body_metrics_service.update_user_profile(
        db, current_user.id, profile_update
    )
    
    return {"message": "用户信息更新成功", "user_id": updated_user.id}


# ========================================
# 数据兼容性接口
# ========================================

@router.post("/import-from-device")
async def import_data_from_smart_scale(
    device_type: str = Query(..., description="设备类型: xiaomi_scale, huawei_scale, etc"),
    data_file: str = Query(..., description="设备导出的数据文件内容"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    从智能设备导入数据
    
    支持从各种智能体脂秤导入历史数据：
    - 小米体脂秤
    - 华为体脂秤  
    - 欧姆龙体重计
    - 其他支持导出功能的设备
    
    数据格式自动识别和转换
    """
    
    try:
        imported_records = await body_metrics_service.import_device_data(
            db, current_user.id, device_type, data_file
        )
        
        return {
            "message": "设备数据导入成功",
            "imported_count": len(imported_records),
            "device_type": device_type
        }
        
    except Exception as e:
        logger.error(f"Device data import failed: {str(e)}")
        raise HTTPException(status_code=500, detail="设备数据导入失败")


@router.get("/input-methods")
async def get_supported_input_methods():
    """
    获取支持的数据输入方式
    
    返回系统支持的所有数据录入方式：
    - 手动输入
    - 设备导入
    - 第三方应用同步
    """
    
    return {
        "manual_input": {
            "supported": True,
            "fields": [
                "weight", "body_fat_percentage", "muscle_mass", 
                "visceral_fat_level", "body_water_percentage",
                "blood_pressure", "heart_rate"
            ],
            "description": "用户手动输入各项指标"
        },
        "device_import": {
            "supported": True,
            "compatible_devices": [
                {"brand": "小米", "models": ["体脂秤2", "体脂秤Pro"], "data_format": "csv"},
                {"brand": "华为", "models": ["智能体脂秤"], "data_format": "json"},
                {"brand": "欧姆龙", "models": ["HBF-702T"], "data_format": "xml"}
            ],
            "description": "从智能设备导入历史数据"
        },
        "glucose_monitoring": {
            "supported": True,
            "method": "cgm_device_only",
            "compatible_devices": [
                {"brand": "Abbott", "models": ["FreeStyle Libre 2"], "connection": "api"},
                {"brand": "Dexcom", "models": ["G6", "G7"], "connection": "api"},
                {"brand": "Medtronic", "models": ["MiniMed"], "connection": "api"}
            ],
            "description": "血糖数据仅支持CGM设备自动传输，不支持手动输入"
        }
    }


# ========================================
# 数据验证和提醒
# ========================================

@router.post("/validate-input")
async def validate_body_metrics_input(
    metrics: BodyMetricsManualInput,
    current_user: User = Depends(deps.get_current_user)
):
    """
    验证身体指标输入数据
    
    在用户提交前验证数据合理性：
    - 数值范围检查
    - 逻辑一致性检查
    - 异常值提醒
    
    返回验证结果和建议
    """
    
    validation_result = body_metrics_service.validate_input_data(metrics, current_user)
    
    return {
        "is_valid": validation_result["is_valid"],
        "warnings": validation_result["warnings"],
        "suggestions": validation_result["suggestions"],
        "auto_calculated": validation_result["auto_calculated"]
    }


@router.get("/input-suggestions")
async def get_input_suggestions(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    获取录入建议
    
    基于用户历史数据和目标，提供录入建议：
    - 建议测量频率
    - 关注指标提醒
    - 异常值检查建议
    """
    
    suggestions = body_metrics_service.get_input_suggestions(db, current_user.id)
    
    return {
        "measurement_frequency": suggestions["frequency"],
        "focus_metrics": suggestions["focus_metrics"],
        "next_measurement_reminder": suggestions["next_reminder"],
        "goal_tracking": suggestions["goal_tracking"]
    }


# ========================================
# 对比分析接口
# ========================================

@router.get("/compare")
async def compare_body_metrics(
    compare_period: str = Query("weekly", regex="^(weekly|monthly|quarterly)$"),
    metric_type: str = Query("weight", regex="^(weight|body_fat|muscle|all)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    身体指标对比分析
    
    对比不同时间周期的身体指标变化：
    - weekly: 周对比
    - monthly: 月对比  
    - quarterly: 季度对比
    
    可选择对比的指标类型：
    - weight: 体重
    - body_fat: 体脂
    - muscle: 肌肉
    - all: 全部指标
    """
    
    comparison = await body_metrics_service.compare_metrics_by_period(
        db, current_user.id, compare_period, metric_type
    )
    
    return comparison


# ========================================
# 目标管理接口
# ========================================

@router.post("/goals")
async def set_body_metrics_goals(
    target_weight: Optional[Decimal] = Query(None, description="目标体重"),
    target_body_fat: Optional[Decimal] = Query(None, description="目标体脂率"),
    target_date: Optional[date] = Query(None, description="目标达成日期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    设置身体指标目标
    
    用户可以设置：
    - 目标体重
    - 目标体脂率
    - 目标达成时间
    
    系统将基于目标计算每日/每周建议变化量
    """
    
    goals = body_metrics_service.set_user_goals(
        db, current_user.id, target_weight, target_body_fat, target_date
    )
    
    return {
        "message": "目标设置成功",
        "goals": goals,
        "daily_target_change": goals["daily_target_change"],
        "estimated_timeline": goals["estimated_timeline"]
    }


@router.get("/goals/progress")
async def get_goals_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    获取目标达成进度
    
    分析用户当前相对于目标的进度：
    - 目标完成百分比
    - 预计达成时间
    - 当前减重速率
    - 是否需要调整目标或方案
    """
    
    progress = await body_metrics_service.analyze_goals_progress(db, current_user.id)
    
    return progress