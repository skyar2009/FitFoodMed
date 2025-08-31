"""
配置文件
应用程序配置管理
"""

from typing import Any, List, Optional, Union
from pydantic import AnyHttpUrl, field_validator, ValidationInfo
from pydantic_settings import BaseSettings
import os


class Settings(BaseSettings):
    """应用程序设置"""
    
    # 项目基础信息
    PROJECT_NAME: str = "FitFoodMed API"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"  # development, staging, production
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 安全配置
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30 * 24 * 60  # 30 days
    ALGORITHM: str = "HS256"
    
    # CORS设置
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = [
        "http://localhost:3000",
        "http://localhost:8080",
        "https://servicewechat.com",  # 微信小程序域名
    ]
    
    # 受信任主机 (生产环境)
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1"]
    
    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> Union[List[str], str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)
    
    # 数据库配置
    POSTGRES_SERVER: str = "postgres"  # Docker service name
    POSTGRES_USER: str = "fitfoodmed"
    POSTGRES_PASSWORD: str = "fitfoodmed2025"
    POSTGRES_DB: str = "fitfoodmed"
    POSTGRES_PORT: int = 5432
    
    DATABASE_URL: Optional[str] = None
    
    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: Optional[str], info: ValidationInfo) -> Any:
        if isinstance(v, str):
            return v
        # Build the database URL string directly
        values = info.data
        user = values.get("POSTGRES_USER", "fitfoodmed")
        password = values.get("POSTGRES_PASSWORD", "fitfoodmed2025")
        server = values.get("POSTGRES_SERVER", "postgres")
        port = values.get("POSTGRES_PORT", 5432)
        db = values.get("POSTGRES_DB", "fitfoodmed")
        return f"postgresql://{user}:{password}@{server}:{port}/{db}"
    
    # Redis配置 (可选)
    REDIS_URL: str = "redis://localhost:6379/0"
    USE_REDIS: bool = False
    
    # 微信小程序配置
    WECHAT_APP_ID: str = ""
    WECHAT_APP_SECRET: str = ""
    
    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    UPLOAD_PATH: str = "uploads"
    ALLOWED_EXTENSIONS: List[str] = ["jpg", "jpeg", "png", "gif"]
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/fitfoodmed.log"
    
    # 数据验证
    MIN_GLUCOSE_VALUE: float = 1.0
    MAX_GLUCOSE_VALUE: float = 40.0
    MIN_WEIGHT: float = 10.0
    MAX_WEIGHT: float = 500.0
    MIN_HEIGHT: float = 50.0
    MAX_HEIGHT: float = 300.0
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 创建设置实例
settings = Settings()

# 根据环境设置不同的配置
if settings.ENVIRONMENT == "development":
    settings.LOG_LEVEL = "DEBUG"
elif settings.ENVIRONMENT == "production":
    settings.ACCESS_TOKEN_EXPIRE_MINUTES = 7 * 24 * 60  # 7 days in production