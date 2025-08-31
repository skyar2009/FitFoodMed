# FitFoodMed 数据输入方式设计

## 设计原则

根据不同健康指标的特性和测量方式，采用差异化的数据输入策略：

### 📊 **血糖数据 = 仅机器自动传输**
- **原因**: 血糖变化快速，需要连续监测
- **设备**: CGM连续血糖监测仪 (雅培、美敦力、德康等)
- **频率**: 每5分钟自动传输
- **优势**: 数据准确、实时监控、无遗漏

### 💪 **其他身体指标 = 支持人工输入 + 设备导入**
- **原因**: 变化相对缓慢，适合定期手动记录
- **指标**: 体重、体脂率、肌肉量、血压等
- **方式**: 手动输入为主，设备导入为辅

## 详细输入方式设计

### 1. 血糖数据 - CGM设备专用

#### 支持的CGM设备
| 品牌 | 型号 | 传输方式 | 数据频率 |
|------|------|----------|----------|
| Abbott | FreeStyle Libre 2 | API自动传输 | 每1分钟 |
| Dexcom | G6, G7 | API自动传输 | 每1分钟 |
| Medtronic | MiniMed系列 | API自动传输 | 每5分钟 |

#### 数据传输接口
```
POST /api/v1/cgm/glucose-readings/batch
```

#### 数据格式
```json
{
    "device_id": "abbott_libre2_001",
    "readings": [
        {
            "reading_time": "2025-08-28T10:00:00Z",
            "glucose_value": 6.8,
            "trend_direction": "stable",
            "signal_strength": 95
        }
    ]
}
```

### 2. 身体指标 - 灵活输入方式

#### 2.1 手动输入 (主要方式)

**快速录入模式** - 日常使用
```
POST /api/v1/body-metrics/quick-record
```
```json
{
    "weight": 70.5,
    "body_fat_percentage": 15.8,
    "measured_at": "2025-08-28T08:00:00Z",
    "notes": "晨起空腹测量"
}
```

**完整录入模式** - 详细记录
```
POST /api/v1/body-metrics/record
```
```json
{
    "weight": 70.5,
    "body_fat_percentage": 15.8,
    "muscle_mass": 55.2,
    "muscle_percentage": 42.5,
    "visceral_fat_level": 8,
    "body_water_percentage": 58.3,
    "systolic_pressure": 120,
    "diastolic_pressure": 80,
    "heart_rate": 72,
    "measurement_device": "小米体脂秤Pro",
    "notes": "健身后测量"
}
```

#### 2.2 设备数据导入 (辅助方式)

**支持的智能设备**
| 设备类型 | 品牌型号 | 导入格式 | 包含指标 |
|----------|----------|----------|----------|
| 智能体脂秤 | 小米体脂秤2/Pro | CSV | 体重、体脂、肌肉量、水分 |
| 智能体脂秤 | 华为智能体脂秤 | JSON | 体重、体脂、内脏脂肪、BMI |
| 智能体重计 | 欧姆龙HBF系列 | XML | 体重、体脂、肌肉量 |
| 血压计 | 欧姆龙电子血压计 | CSV | 收缩压、舒张压、心率 |

**导入接口**
```
POST /api/v1/body-metrics/import-from-device
```

#### 2.3 第三方应用同步 (未来扩展)

**可能的集成应用**
- Apple Health / 苹果健康
- Google Fit
- 华为健康
- 小米运动

## 数据流设计

### 血糖数据流 (自动化)
```
CGM设备 → API批量传输 → 数据验证 → 数据库存储 → 实时分析 → 概览显示
   ↓
自动告警检测 (可选启用)
```

### 身体指标数据流 (手动+自动)
```
方式1: 用户手动输入 → 数据验证 → 数据库存储 → 趋势分析
方式2: 智能设备 → 数据导入 → 格式转换 → 数据验证 → 数据库存储
方式3: 第三方应用 → API同步 → 数据验证 → 数据库存储
```

## 用户体验设计

### 1. 录入便利性

#### 快速录入场景
- **晨起称重**: 仅录入体重，自动记录时间
- **健身后**: 体重+体脂率+简短备注
- **体检后**: 完整指标录入

#### 输入提醒
- 根据用户习惯智能提醒录入时间
- 异常值输入时给出确认提示
- 缺失关键指标时的友好提醒

### 2. 数据兼容性

#### 单位自动转换
```python
# 支持多种计量单位
weight_units = ["kg", "lb", "斤"]
height_units = ["cm", "ft/in", "m"]
glucose_units = ["mmol/L", "mg/dL"]

# 自动转换为标准单位存储
```

#### 设备数据格式适配
```python
# 小米体脂秤数据适配
def adapt_xiaomi_scale_data(raw_data):
    return {
        "weight": raw_data["weight_kg"],
        "body_fat_percentage": raw_data["fat_percentage"],
        "muscle_mass": raw_data["muscle_kg"],
        "body_water_percentage": raw_data["water_percentage"]
    }
```

### 3. 离线支持

#### 离线数据缓存
- 小程序本地存储未上传的手动输入数据
- 网络恢复后自动同步
- 数据时间戳保持准确性

#### 设备离线处理
- CGM设备离线时在设备端缓存数据
- 连接恢复后批量同步历史数据
- 确保数据完整性

## API接口总结

### 血糖相关 (仅机器)
| 接口 | 方法 | 说明 |
|------|------|------|
| `/cgm/glucose-readings/batch` | POST | **CGM设备批量上传血糖数据** |
| `/cgm/glucose-readings` | GET | 查询血糖历史数据 |
| `/cgm/glucose-readings/latest` | GET | 获取最新血糖读数 |

### 身体指标相关 (人工+设备)
| 接口 | 方法 | 说明 |
|------|------|------|
| `/body-metrics/quick-record` | POST | **快速手动录入** (体重+体脂) |
| `/body-metrics/record` | POST | **完整手动录入** (所有指标) |
| `/body-metrics/import-from-device` | POST | **设备数据导入** |
| `/body-metrics/records` | GET | 查询身体指标历史 |
| `/body-metrics/history` | GET | 获取趋势分析 |

### 用户管理
| 接口 | 方法 | 说明 |
|------|------|------|
| `/body-metrics/profile` | GET/PUT | 用户基础信息管理 |
| `/body-metrics/goals` | POST | 设置减重目标 |
| `/body-metrics/input-methods` | GET | 查看支持的输入方式 |

## 实现优先级

### Phase 1: 核心功能
1. ✅ CGM血糖自动传输系统
2. 🔄 身体指标手动输入 (快速录入 + 完整录入)
3. 🔄 基础数据查询和展示

### Phase 2: 增强功能
1. ⏳ 智能设备数据导入
2. ⏳ 趋势分析和目标管理
3. ⏳ 数据验证和输入建议

### Phase 3: 高级功能
1. ⏳ 第三方应用数据同步
2. ⏳ 离线数据支持
3. ⏳ 智能分析和建议系统

---

**设计原则总结:**
- **血糖 = 机器专用** (准确性和连续性要求)
- **其他指标 = 人机兼容** (灵活性和便利性并重)
- **用户体验优先** (简单易用，智能提醒)
- **数据质量保证** (验证机制，异常检测)

这样的设计既保证了血糖监测的专业性，又给了用户足够的灵活性来记录其他健康指标。