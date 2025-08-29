"""
CGM连续血糖监测API端点
专门用于血糖数据的设备自动传输 - 仅支持机器传输，不支持人工输入
支持设备数据接收、查询、分析等功能
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta, date
import logging

from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.models.cgm import CGMDevice, CGMGlucoseReading, GlucoseAlert, CGMHourlyStat, CGMDailyStat
from app.schemas.cgm import (
    CGMDeviceCreate, CGMDeviceUpdate, CGMDevice,
    BatchGlucoseReadingCreate, GlucoseReading, GlucoseReadingQuery,
    BatchUploadResponse, CGMOverviewResponse, GlucoseTrendResponse,
    GlucoseAlert as GlucoseAlertSchema, CGMHourlyStat as HourlyStatSchema,
    CGMDailyStat as DailyStatSchema, GlucoseAnalysisReport,
    DeviceSyncStatus, SyncHistoryQuery
)
from app.services.cgm_service import cgm_service
from app.services.alert_service import alert_service

router = APIRouter()
logger = logging.getLogger(__name__)


# ========================================
# CGM设备管理
# ========================================

@router.post("/devices", response_model=CGMDevice, status_code=status.HTTP_201_CREATED)
async def register_cgm_device(
    device: CGMDeviceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    注册新的CGM设备
    
    - **device_id**: 设备唯一标识符
    - **device_model**: 设备型号 (如: FreeStyle Libre 2)
    - **manufacturer**: 制造商 (如: Abbott, Dexcom)
    - **sensor_life_hours**: 传感器寿命，默认336小时(14天)
    """
    try:
        # 检查设备是否已存在
        existing_device = db.query(CGMDevice).filter(
            CGMDevice.device_id == device.device_id
        ).first()
        
        if existing_device:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="设备ID已存在"
            )
        
        # 创建设备
        db_device = cgm_service.create_device(db, device, current_user.id)
        
        logger.info(f"CGM device registered: {device.device_id} for user {current_user.id}")
        return db_device
        
    except Exception as e:
        logger.error(f"Failed to register CGM device: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="设备注册失败"
        )


@router.get("/devices", response_model=List[CGMDevice])
async def get_user_cgm_devices(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user),
    include_inactive: bool = Query(False, description="是否包含非活跃设备")
):
    """获取用户的CGM设备列表"""
    devices = cgm_service.get_user_devices(db, current_user.id, include_inactive)
    return devices


@router.get("/devices/{device_id}", response_model=CGMDevice)
async def get_cgm_device(
    device_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取指定CGM设备信息"""
    device = cgm_service.get_device_by_id(db, device_id, current_user.id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="设备不存在"
        )
    return device


@router.put("/devices/{device_id}", response_model=CGMDevice)
async def update_cgm_device(
    device_id: str,
    device_update: CGMDeviceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """更新CGM设备信息"""
    device = cgm_service.update_device(db, device_id, device_update, current_user.id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="设备不存在"
        )
    return device


# ========================================
# 血糖数据接收 (核心功能)
# ========================================

@router.post("/glucose-readings/batch", response_model=BatchUploadResponse)
async def upload_glucose_readings(
    batch_data: BatchGlucoseReadingCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    批量上传血糖读数 (设备自动传输核心接口)
    
    支持设备每5分钟自动批量传输血糖数据
    - 单次最多上传100个读数
    - 自动去重(相同时间点)
    - 实时异常检测和告警
    - 数据质量验证
    
    **设备调用示例:**
    ```json
    {
        "device_id": "abbott_libre2_001",
        "readings": [
            {
                "reading_time": "2025-08-28T10:00:00Z",
                "glucose_value": 6.8,
                "trend_direction": "stable",
                "signal_strength": 95,
                "battery_level": 78
            }
        ]
    }
    ```
    """
    try:
        # 验证设备归属
        device = cgm_service.get_device_by_id(db, batch_data.device_id, current_user.id)
        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="设备不存在或无权限"
            )
        
        # 批量处理血糖数据
        result = await cgm_service.batch_create_readings(
            db, batch_data, current_user.id, background_tasks
        )
        
        # 记录上传日志
        logger.info(
            f"Batch glucose upload: device={batch_data.device_id}, "
            f"user={current_user.id}, processed={result.processed_count}"
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch upload failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="数据上传处理失败"
        )


@router.get("/glucose-readings", response_model=List[GlucoseReading])
async def get_glucose_readings(
    query: GlucoseReadingQuery = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    查询血糖读数
    
    支持多维度筛选:
    - 时间范围筛选
    - 设备筛选
    - 数据质量筛选
    - 血糖值范围筛选
    """
    readings = cgm_service.get_glucose_readings(db, current_user.id, query)
    return readings


@router.get("/glucose-readings/latest", response_model=GlucoseReading)
async def get_latest_glucose_reading(
    device_id: Optional[str] = Query(None, description="设备ID，为空则返回最新设备数据"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取最新血糖读数"""
    reading = cgm_service.get_latest_reading(db, current_user.id, device_id)
    if not reading:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未找到血糖数据"
        )
    return reading


# ========================================
# 实时监控和概览
# ========================================

@router.get("/overview", response_model=CGMOverviewResponse)
async def get_cgm_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    CGM监控概览
    
    返回用户的CGM监控总览信息:
    - 最新血糖值和趋势
    - 今日统计数据
    - 设备状态
    - 未处理告警
    """
    overview = await cgm_service.get_user_overview(db, current_user.id)
    return overview


@router.get("/realtime-monitor")
async def get_realtime_monitor(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    实时监控数据 (WebSocket或长轮询)
    
    返回最近24小时的实时监控数据，适用于:
    - 实时图表显示
    - 异常值监控
    - 趋势预警
    """
    data = await cgm_service.get_realtime_monitor_data(db, current_user.id)
    return JSONResponse(content=data)


# ========================================
# 血糖趋势分析
# ========================================

@router.get("/trend-analysis", response_model=GlucoseTrendResponse)
async def get_glucose_trend_analysis(
    device_id: str,
    time_range: str = Query("24h", regex="^(1h|6h|12h|24h|7d|30d)$", description="时间范围"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    血糖趋势分析
    
    - **time_range**: 1h(1小时), 6h(6小时), 12h(12小时), 24h(24小时), 7d(7天), 30d(30天)
    
    返回趋势数据和统计分析:
    - 血糖曲线数据
    - TIR(目标范围时间)
    - 变异性分析
    - 昼夜模式分析
    """
    trend_data = await cgm_service.get_trend_analysis(
        db, current_user.id, device_id, time_range
    )
    return trend_data


@router.get("/daily-pattern")
async def get_daily_glucose_pattern(
    days: int = Query(7, ge=1, le=30, description="分析天数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    血糖日内模式分析
    
    分析指定天数内的血糖日内变化模式:
    - 24小时血糖平均曲线
    - 餐后血糖模式
    - 夜间血糖稳定性
    - 黎明现象检测
    """
    pattern_data = await cgm_service.get_daily_pattern_analysis(
        db, current_user.id, days
    )
    return JSONResponse(content=pattern_data)


# ========================================
# 血糖告警管理
# ========================================

@router.get("/alerts", response_model=List[GlucoseAlertSchema])
async def get_glucose_alerts(
    unresolved_only: bool = Query(False, description="仅显示未解决的告警"),
    limit: int = Query(50, ge=1, le=200, description="返回数量限制"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取血糖告警记录"""
    alerts = cgm_service.get_user_alerts(db, current_user.id, unresolved_only, limit)
    return alerts


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_glucose_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """确认血糖告警"""
    alert = alert_service.acknowledge_alert(db, alert_id, current_user.id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="告警不存在"
        )
    return {"message": "告警已确认", "alert_id": alert_id}


@router.post("/alerts/{alert_id}/resolve")
async def resolve_glucose_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """解决血糖告警"""
    alert = alert_service.resolve_alert(db, alert_id, current_user.id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="告警不存在"
        )
    return {"message": "告警已解决", "alert_id": alert_id}


# ========================================
# 统计分析数据
# ========================================

@router.get("/statistics/hourly", response_model=List[HourlyStatSchema])
async def get_hourly_statistics(
    device_id: str,
    start_date: date = Query(..., description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期，默认为开始日期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取小时级血糖统计数据"""
    if not end_date:
        end_date = start_date
    
    stats = cgm_service.get_hourly_stats(
        db, current_user.id, device_id, start_date, end_date
    )
    return stats


@router.get("/statistics/daily", response_model=List[DailyStatSchema])
async def get_daily_statistics(
    device_id: str,
    start_date: date = Query(..., description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期，默认为开始日期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取日级血糖统计数据"""
    if not end_date:
        end_date = start_date
    
    stats = cgm_service.get_daily_stats(
        db, current_user.id, device_id, start_date, end_date
    )
    return stats


# ========================================
# 分析报告
# ========================================

@router.get("/reports/analysis", response_model=GlucoseAnalysisReport)
async def generate_glucose_analysis_report(
    report_period: str = Query("weekly", regex="^(daily|weekly|monthly)$", description="报告周期"),
    device_id: Optional[str] = Query(None, description="设备ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    生成血糖分析报告
    
    - **report_period**: daily(日报), weekly(周报), monthly(月报)
    
    包含:
    - 血糖控制总体评估
    - TIR分析和目标达成情况
    - 变异性和稳定性分析
    - 低/高血糖风险评估
    - 个性化改善建议
    """
    report = await cgm_service.generate_analysis_report(
        db, current_user.id, report_period, device_id
    )
    return report


# ========================================
# 设备同步状态
# ========================================

@router.get("/sync-status", response_model=List[DeviceSyncStatus])
async def get_device_sync_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取设备同步状态"""
    sync_status = cgm_service.get_devices_sync_status(db, current_user.id)
    return sync_status


@router.post("/sync/{device_id}")
async def trigger_device_sync(
    device_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """触发设备数据同步"""
    # 验证设备归属
    device = cgm_service.get_device_by_id(db, device_id, current_user.id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="设备不存在"
        )
    
    # 后台任务触发同步
    background_tasks.add_task(cgm_service.trigger_device_sync, db, device_id)
    
    return {"message": "同步任务已启动", "device_id": device_id}


# ========================================
# 数据导出
# ========================================

@router.get("/export/glucose-data")
async def export_glucose_data(
    format: str = Query("csv", regex="^(csv|excel|json)$", description="导出格式"),
    start_date: date = Query(..., description="开始日期"),
    end_date: date = Query(..., description="结束日期"),
    device_id: Optional[str] = Query(None, description="设备ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    导出血糖数据
    
    - **format**: csv, excel, json
    - 支持时间范围和设备筛选
    - 包含完整的血糖数据和统计信息
    """
    export_data = await cgm_service.export_glucose_data(
        db, current_user.id, format, start_date, end_date, device_id
    )
    
    # 根据格式返回相应的响应
    if format == "json":
        return JSONResponse(content=export_data)
    else:
        # CSV和Excel格式返回文件下载
        from fastapi.responses import StreamingResponse
        import io
        
        output = io.BytesIO(export_data)
        filename = f"glucose_data_{start_date}_{end_date}.{format}"
        
        return StreamingResponse(
            io.BytesIO(output.getvalue()),
            media_type=f"application/{format}",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )