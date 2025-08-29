# FitFoodMed 完整项目文档

## 项目概述

FitFoodMed是一个药食同源减重记录小程序，核心功能是记录用户的减重过程和CGM连续血糖监测。项目采用前后端分离架构，支持24小时不间断的血糖数据自动传输。

**技术栈:**
- 前端：微信小程序 + TypeScript
- 后端：Python + FastAPI + SQLAlchemy
- 数据库：PostgreSQL + Redis

## 项目结构

```
FitFoodMed/
├── frontend/                    # 微信小程序前端
├── backend/                     # FastAPI后端服务
│   ├── app/
│   │   ├── api/v1/endpoints/   # API端点
│   │   ├── core/               # 核心配置
│   │   ├── models/             # 数据模型
│   │   ├── schemas/            # Pydantic模式
│   │   └── main.py            # 应用入口
│   └── requirements.txt        # Python依赖
├── database/                   # 数据库相关
│   ├── init.sql               # 基础表创建
│   ├── cgm_tables.sql         # CGM系统表
│   ├── schema_design.md       # 数据库设计文档
│   └── glucose_monitoring_design.md  # CGM设计文档
├── docs/                       # 项目文档
└── CLAUDE.md                   # 项目管理文档
```

---

## 一、数据库设计

### 1.1 基础表结构

#### users - 用户基础信息表
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    openid VARCHAR(100) UNIQUE NOT NULL,      -- 微信用户唯一标识
    nickname VARCHAR(100),                    -- 用户昵称
    avatar_url TEXT,                         -- 头像URL
    
    -- 基础生理信息
    gender SMALLINT NOT NULL,                -- 性别 (1:男, 2:女, 0:未知)
    birth_date DATE,                         -- 出生日期
    height DECIMAL(5,2),                     -- 身高(cm)
    
    -- 目标设置
    target_weight DECIMAL(5,2),              -- 目标体重(kg)
    target_body_fat DECIMAL(5,2),            -- 目标体脂率(%)
    target_date DATE,                        -- 目标达成日期
    
    -- 健康状况
    health_conditions JSONB DEFAULT '{}',    -- 健康状况记录
    medications JSONB DEFAULT '{}',          -- 用药情况
    activity_level SMALLINT DEFAULT 2,       -- 活动水平 1-5
    
    -- 系统字段
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    deleted_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);
```

#### body_metrics - 身体指标记录表
```sql
CREATE TABLE body_metrics (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    measured_at TIMESTAMP WITH TIME ZONE NOT NULL,
    measurement_type SMALLINT DEFAULT 1,     -- 测量类型
    
    -- 基础指标
    weight DECIMAL(5,2),                     -- 体重(kg)
    body_fat_percentage DECIMAL(5,2),        -- 体脂率(%)
    bmi DECIMAL(5,2),                        -- BMI指数
    
    -- 肌肉相关
    muscle_mass DECIMAL(5,2),                -- 肌肉重量(kg)
    muscle_percentage DECIMAL(5,2),          -- 肌肉率(%)
    lean_body_mass DECIMAL(5,2),             -- 瘦体重(kg)
    
    -- 脂肪分布
    visceral_fat_level DECIMAL(5,2),         -- 内脏脂肪等级
    subcutaneous_fat DECIMAL(5,2),           -- 皮下脂肪(%)
    
    -- 水分相关
    body_water_percentage DECIMAL(5,2),      -- 体水分率(%)
    body_water_mass DECIMAL(5,2),            -- 体水分重量(kg)
    intracellular_water DECIMAL(5,2),        -- 细胞内水分(%)
    extracellular_water DECIMAL(5,2),        -- 细胞外水分(%)
    
    -- 血糖相关指标
    fasting_glucose DECIMAL(5,2),            -- 空腹血糖
    postprandial_glucose DECIMAL(5,2),       -- 餐后血糖
    hba1c DECIMAL(4,2),                      -- 糖化血红蛋白
    
    -- 其他指标
    bone_mass DECIMAL(5,2),                  -- 骨量
    protein_percentage DECIMAL(5,2),         -- 蛋白质
    basal_metabolic_rate INTEGER,            -- 基础代谢率
    metabolic_age SMALLINT,                  -- 代谢年龄
    
    -- 血压相关
    systolic_pressure SMALLINT,              -- 收缩压
    diastolic_pressure SMALLINT,             -- 舒张压
    heart_rate SMALLINT,                     -- 心率
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### 1.2 CGM连续血糖监测系统表

#### cgm_devices - CGM设备管理表
```sql
CREATE TABLE cgm_devices (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id VARCHAR(50) UNIQUE NOT NULL,   -- 设备唯一标识
    
    -- 设备信息
    device_model VARCHAR(50) NOT NULL,       -- 设备型号
    manufacturer VARCHAR(30) NOT NULL,       -- 制造商
    firmware_version VARCHAR(20),
    
    -- 传感器信息
    sensor_serial_number VARCHAR(50),
    sensor_start_time TIMESTAMP WITH TIME ZONE,
    sensor_expiry_time TIMESTAMP WITH TIME ZONE,
    sensor_life_hours INTEGER DEFAULT 336,   -- 传感器寿命
    
    -- 设备状态
    is_active BOOLEAN DEFAULT TRUE,
    connection_status VARCHAR(20) DEFAULT 'connected',
    last_sync_time TIMESTAMP WITH TIME ZONE,
    reading_interval_minutes INTEGER DEFAULT 5,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### cgm_glucose_readings - CGM血糖读数表 (核心)
```sql
CREATE TABLE cgm_glucose_readings (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id VARCHAR(50) NOT NULL,
    
    -- 核心时间戳
    reading_time TIMESTAMP WITH TIME ZONE NOT NULL,
    received_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- 血糖数据
    glucose_value DECIMAL(5,2) NOT NULL,     -- 血糖值 mmol/L
    glucose_unit VARCHAR(10) DEFAULT 'mmol/L',
    
    -- 数据质量
    signal_strength SMALLINT,                 -- 信号强度 0-100
    data_quality VARCHAR(20) DEFAULT 'normal',
    is_calibration BOOLEAN DEFAULT FALSE,
    
    -- 血糖趋势
    trend_direction VARCHAR(20),              -- 趋势方向
    trend_rate DECIMAL(4,2),                  -- 变化率
    
    -- 设备状态
    battery_level SMALLINT,                   -- 电池电量
    sensor_age_hours INTEGER,
    
    -- 原始数据
    raw_data JSONB,
    data_source VARCHAR(30) DEFAULT 'device',
    
    UNIQUE(user_id, device_id, reading_time)
);
```

#### glucose_alerts - 血糖告警记录表
```sql
CREATE TABLE glucose_alerts (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    cgm_reading_id BIGINT REFERENCES cgm_glucose_readings(id),
    
    alert_type VARCHAR(30) NOT NULL,         -- 告警类型
    glucose_value DECIMAL(5,2),
    alert_time TIMESTAMP WITH TIME ZONE NOT NULL,
    severity VARCHAR(20) NOT NULL,           -- 严重程度
    
    -- 告警状态
    is_acknowledged BOOLEAN DEFAULT FALSE,
    is_resolved BOOLEAN DEFAULT FALSE,
    notification_sent BOOLEAN DEFAULT FALSE,
    
    alert_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

---

## 二、后端API接口

### 2.1 项目配置

#### FastAPI应用入口 (`app/main.py`)
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="FitFoodMed API",
    description="减重记录小程序后端API - 用户健康数据管理系统",
    version="1.0.0"
)

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://servicewechat.com"],  # 微信小程序域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "FitFoodMed API is running!",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "database": "connected"}
```

#### 配置管理 (`app/core/config.py`)
```python
from pydantic import BaseSettings, PostgresDsn
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "FitFoodMed API"
    API_V1_STR: str = "/api/v1"
    
    # 数据库配置
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "password"
    POSTGRES_DB: str = "fitfoodmed"
    DATABASE_URL: Optional[PostgresDsn] = None
    
    # 微信小程序配置
    WECHAT_APP_ID: str = ""
    WECHAT_APP_SECRET: str = ""
    
    # 安全配置
    SECRET_KEY: str = "your-secret-key"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30 * 24 * 60
    
    class Config:
        env_file = ".env"

settings = Settings()
```

### 2.2 数据模型 (`app/models/`)

#### 用户模型 (`models/user.py`)
```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, DECIMAL, SmallInteger
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    openid = Column(String(100), unique=True, nullable=False, index=True)
    nickname = Column(String(100))
    gender = Column(SmallInteger, nullable=False)
    birth_date = Column(Date)
    height = Column(DECIMAL(5, 2))
    
    # 关系定义
    body_metrics = relationship("BodyMetrics", back_populates="user")
    cgm_devices = relationship("CGMDevice", back_populates="user")
    cgm_readings = relationship("CGMGlucoseReading", back_populates="user")
    glucose_alerts = relationship("GlucoseAlert", back_populates="user")
    
    @property
    def age(self) -> int:
        if not self.birth_date:
            return 0
        today = date.today()
        return today.year - self.birth_date.year
```

#### CGM设备模型 (`models/cgm.py`)
```python
class CGMDevice(Base):
    __tablename__ = "cgm_devices"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    device_id = Column(String(50), unique=True, nullable=False, index=True)
    device_model = Column(String(50), nullable=False)
    manufacturer = Column(String(30), nullable=False)
    
    # 关系定义
    user = relationship("User", back_populates="cgm_devices")
    glucose_readings = relationship("CGMGlucoseReading", back_populates="device")

class CGMGlucoseReading(Base):
    __tablename__ = "cgm_glucose_readings"
    
    id = Column(BigInteger, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    device_id = Column(String(50), ForeignKey("cgm_devices.device_id"))
    
    reading_time = Column(DateTime(timezone=True), nullable=False, index=True)
    glucose_value = Column(DECIMAL(5, 2), nullable=False)
    trend_direction = Column(String(20))
    signal_strength = Column(SmallInteger)
    data_quality = Column(String(20), default='normal')
    
    @property
    def glucose_level_category(self) -> str:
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
```

### 2.3 数据验证模式 (`app/schemas/`)

#### CGM相关模式 (`schemas/cgm.py`)
```python
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

class CGMDeviceCreate(BaseModel):
    device_id: str = Field(..., max_length=50)
    device_model: str = Field(..., max_length=50)
    manufacturer: str = Field(..., max_length=30)
    user_id: int

class GlucoseReadingCreate(BaseModel):
    reading_time: datetime = Field(..., description="血糖读数时间")
    glucose_value: Decimal = Field(..., ge=1.0, le=40.0, description="血糖值(mmol/L)")
    trend_direction: Optional[str] = Field(None, regex="^(rising_fast|rising|stable|falling|falling_fast)$")
    signal_strength: Optional[int] = Field(None, ge=0, le=100)
    
    @validator('glucose_value')
    def validate_glucose_value(cls, v):
        return round(v, 2)

class BatchGlucoseReadingCreate(BaseModel):
    device_id: str = Field(..., description="设备ID")
    readings: List[GlucoseReadingCreate] = Field(..., min_items=1, max_items=100)
    api_version: str = Field("v1", description="API版本")

class BatchUploadResponse(BaseModel):
    success: bool
    message: str
    processed_count: int
    failed_count: int = 0
    device_id: str
    upload_time: datetime
    errors: List[str] = []
```

### 2.4 API端点 (`app/api/v1/endpoints/`)

#### CGM接口 (`endpoints/cgm.py`)

##### 核心接口 - 批量血糖数据上传
```python
@router.post("/glucose-readings/batch", response_model=BatchUploadResponse)
async def upload_glucose_readings(
    batch_data: BatchGlucoseReadingCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    批量上传血糖读数 - 设备自动传输核心接口
    
    支持设备每5分钟自动批量传输血糖数据
    - 单次最多上传100个读数
    - 自动去重和数据质量验证
    - 实时异常检测和告警
    """
    try:
        # 验证设备归属
        device = cgm_service.get_device_by_id(db, batch_data.device_id, current_user.id)
        if not device:
            raise HTTPException(status_code=404, detail="设备不存在")
        
        # 批量处理血糖数据
        result = await cgm_service.batch_create_readings(
            db, batch_data, current_user.id, background_tasks
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Batch upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail="数据上传处理失败")
```

##### 设备管理接口
```python
@router.post("/devices", response_model=CGMDevice)
async def register_cgm_device(
    device: CGMDeviceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """注册新的CGM设备"""
    # 检查设备是否已存在
    existing_device = db.query(CGMDevice).filter(
        CGMDevice.device_id == device.device_id
    ).first()
    
    if existing_device:
        raise HTTPException(status_code=400, detail="设备ID已存在")
    
    return cgm_service.create_device(db, device, current_user.id)

@router.get("/devices", response_model=List[CGMDevice])
async def get_user_cgm_devices(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取用户的CGM设备列表"""
    return cgm_service.get_user_devices(db, current_user.id)
```

##### 血糖数据查询接口
```python
@router.get("/glucose-readings", response_model=List[GlucoseReading])
async def get_glucose_readings(
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    device_id: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """查询血糖读数 - 支持多维度筛选"""
    return cgm_service.get_glucose_readings(db, current_user.id, {
        "start_time": start_time,
        "end_time": end_time,
        "device_id": device_id,
        "limit": limit
    })

@router.get("/glucose-readings/latest", response_model=GlucoseReading)
async def get_latest_glucose_reading(
    device_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取最新血糖读数"""
    reading = cgm_service.get_latest_reading(db, current_user.id, device_id)
    if not reading:
        raise HTTPException(status_code=404, detail="未找到血糖数据")
    return reading
```

##### 实时监控接口
```python
@router.get("/overview", response_model=CGMOverviewResponse)
async def get_cgm_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """CGM监控概览 - 返回用户CGM系统总体状态"""
    return await cgm_service.get_user_overview(db, current_user.id)

@router.get("/trend-analysis", response_model=GlucoseTrendResponse)
async def get_glucose_trend_analysis(
    device_id: str,
    time_range: str = Query("24h", regex="^(1h|6h|12h|24h|7d|30d)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """血糖趋势分析 - 支持多时间范围分析"""
    return await cgm_service.get_trend_analysis(
        db, current_user.id, device_id, time_range
    )
```

##### 血糖告警接口
```python
@router.get("/alerts", response_model=List[GlucoseAlert])
async def get_glucose_alerts(
    unresolved_only: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """获取血糖告警记录"""
    return cgm_service.get_user_alerts(db, current_user.id, unresolved_only, limit)

@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_glucose_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """确认血糖告警"""
    alert = alert_service.acknowledge_alert(db, alert_id, current_user.id)
    if not alert:
        raise HTTPException(status_code=404, detail="告警不存在")
    return {"message": "告警已确认", "alert_id": alert_id}
```

---

## 三、完整API接口列表

### 3.1 CGM连续血糖监测接口

| 方法 | 路径 | 功能描述 | 状态 |
|------|------|----------|------|
| **设备管理** |
| POST | `/cgm/devices` | 注册CGM设备 | ✅ |
| GET | `/cgm/devices` | 获取用户设备列表 | ✅ |
| GET | `/cgm/devices/{device_id}` | 获取指定设备信息 | ✅ |
| PUT | `/cgm/devices/{device_id}` | 更新设备信息 | ✅ |
| **血糖数据** |
| POST | `/cgm/glucose-readings/batch` | **批量上传血糖数据** | ✅ |
| GET | `/cgm/glucose-readings` | 查询血糖读数 | ✅ |
| GET | `/cgm/glucose-readings/latest` | 获取最新血糖读数 | ✅ |
| **实时监控** |
| GET | `/cgm/overview` | CGM监控概览 | ✅ |
| GET | `/cgm/realtime-monitor` | 实时监控数据 | ✅ |
| **趋势分析** |
| GET | `/cgm/trend-analysis` | 血糖趋势分析 | ✅ |
| GET | `/cgm/daily-pattern` | 血糖日内模式分析 | ✅ |
| **血糖告警** |
| GET | `/cgm/alerts` | 获取告警记录 | ✅ |
| POST | `/cgm/alerts/{alert_id}/acknowledge` | 确认告警 | ✅ |
| POST | `/cgm/alerts/{alert_id}/resolve` | 解决告警 | ✅ |
| **统计分析** |
| GET | `/cgm/statistics/hourly` | 获取小时级统计 | ✅ |
| GET | `/cgm/statistics/daily` | 获取日级统计 | ✅ |
| **分析报告** |
| GET | `/cgm/reports/analysis` | 生成血糖分析报告 | ✅ |
| **设备同步** |
| GET | `/cgm/sync-status` | 获取设备同步状态 | ✅ |
| POST | `/cgm/sync/{device_id}` | 触发设备同步 | ✅ |
| **数据导出** |
| GET | `/cgm/export/glucose-data` | 导出血糖数据 | ✅ |

### 3.2 基础用户接口 (待开发)

| 方法 | 路径 | 功能描述 | 状态 |
|------|------|----------|------|
| **用户管理** |
| POST | `/auth/wechat-login` | 微信登录 | 🔄 |
| GET | `/users/profile` | 获取用户信息 | 🔄 |
| PUT | `/users/profile` | 更新用户信息 | 🔄 |
| **身体指标** |
| POST | `/body-metrics` | 记录身体指标 | 🔄 |
| GET | `/body-metrics` | 查询身体指标 | 🔄 |
| GET | `/body-metrics/latest` | 获取最新指标 | 🔄 |

---

## 四、数据库文件

### 4.1 数据库脚本文件

| 文件 | 描述 | 状态 |
|------|------|------|
| `database/init.sql` | 基础数据库表创建 | ✅ |
| `database/cgm_tables.sql` | CGM系统完整表结构 | ✅ |
| `database/schema_design.md` | 数据库设计文档 | ✅ |
| `database/glucose_monitoring_design.md` | CGM系统设计文档 | ✅ |

### 4.2 核心数据表

| 表名 | 记录数预估 | 描述 | 重要性 |
|------|------------|------|--------|
| `users` | 10K-100K | 用户基础信息 | ⭐⭐⭐ |
| `cgm_glucose_readings` | 100M+ | CGM血糖读数(高频) | ⭐⭐⭐ |
| `cgm_devices` | 10K-50K | CGM设备信息 | ⭐⭐⭐ |
| `glucose_alerts` | 1M+ | 血糖告警记录 | ⭐⭐ |
| `body_metrics` | 1M+ | 身体指标记录 | ⭐⭐ |
| `cgm_hourly_stats` | 10M+ | 小时级统计 | ⭐ |
| `cgm_daily_stats` | 100K+ | 日级统计 | ⭐ |

---

## 五、技术实现要点

### 5.1 高频数据处理

**核心挑战:** CGM设备每5分钟传输一次数据，单用户每天288个数据点

**解决方案:**
```python
# 批量插入优化
@router.post("/glucose-readings/batch")
async def upload_glucose_readings(batch_data: BatchGlucoseReadingCreate):
    # 1. 数据验证
    # 2. 去重处理 (基于user_id + device_id + reading_time)
    # 3. 批量插入
    # 4. 异步触发告警检测
    # 5. 异步计算统计数据
```

**数据库优化:**
```sql
-- 复合索引优化时序查询
CREATE INDEX idx_cgm_user_time ON cgm_glucose_readings (user_id, reading_time DESC);

-- 分区表 (未来扩展)
CREATE TABLE cgm_glucose_readings_2025_01 PARTITION OF cgm_glucose_readings
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
```

### 5.2 实时告警系统

**触发器实现:**
```sql
CREATE OR REPLACE FUNCTION cgm_glucose_alert_trigger()
RETURNS TRIGGER AS $$
BEGIN
    -- 检查严重低血糖 (<3.0 mmol/L)
    IF NEW.glucose_value < 3.0 THEN
        INSERT INTO glucose_alerts (user_id, alert_type, glucose_value, alert_time, severity)
        VALUES (NEW.user_id, 'severe_hypoglycemia', NEW.glucose_value, NEW.reading_time, 'critical');
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
```

### 5.3 专业医疗指标计算

**TIR (Time In Range) 计算:**
```python
def calculate_tir(glucose_readings: List[float]) -> Dict[str, float]:
    total_readings = len(glucose_readings)
    
    ranges = {
        'very_low': sum(1 for x in glucose_readings if x < 3.0),
        'low': sum(1 for x in glucose_readings if 3.0 <= x <= 3.8),
        'normal': sum(1 for x in glucose_readings if 3.9 <= x <= 10.0),
        'high': sum(1 for x in glucose_readings if 10.1 <= x <= 13.9),
        'very_high': sum(1 for x in glucose_readings if x > 13.9)
    }
    
    return {k: (v / total_readings) * 100 for k, v in ranges.items()}
```

---

## 六、接口调用示例

### 6.1 设备注册
```bash
curl -X POST "https://api.fitfoodmed.com/api/v1/cgm/devices" \
-H "Authorization: Bearer {token}" \
-H "Content-Type: application/json" \
-d '{
    "device_id": "abbott_libre2_001",
    "device_model": "FreeStyle Libre 2",
    "manufacturer": "Abbott",
    "user_id": 123
}'
```

### 6.2 批量上传血糖数据 (核心)
```bash
curl -X POST "https://api.fitfoodmed.com/api/v1/cgm/glucose-readings/batch" \
-H "Authorization: Bearer {token}" \
-H "Content-Type: application/json" \
-d '{
    "device_id": "abbott_libre2_001",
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
            "signal_strength": 92
        }
    ]
}'
```

### 6.3 获取监控概览
```bash
curl -X GET "https://api.fitfoodmed.com/api/v1/cgm/overview" \
-H "Authorization: Bearer {token}"
```

---

## 七、部署依赖

### 7.1 Python依赖 (`requirements.txt`)
```
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
pydantic==2.5.0
python-jose[cryptography]==3.3.0
redis==5.0.1
```

### 7.2 数据库依赖
- PostgreSQL 13+
- Redis 6+ (可选，用于缓存)

### 7.3 部署命令
```bash
# 安装依赖
pip install -r requirements.txt

# 创建数据库
createdb fitfoodmed

# 初始化数据库
psql fitfoodmed < database/init.sql
psql fitfoodmed < database/cgm_tables.sql

# 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## 八、开发进度总结

### ✅ 已完成
- 完整的CGM连续血糖监测系统设计
- 高频数据存储优化 (每5分钟自动传输)
- 专业血糖管理指标计算
- 实时告警系统
- 完整的API接口设计 (20+个端点)
- 数据库表结构和索引优化

### 🔄 进行中
- 基础用户管理接口
- 微信小程序前端开发

### ⏳ 待开发
- 身体指标记录功能
- 数据分析和报表
- 微信登录集成
- 消息推送功能

---

**文档版本:** v1.0  
**最后更新:** 2025-08-28  
**项目状态:** 核心CGM系统设计完成，可开始开发实现