"""
数据库连接和会话管理
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import settings
from app.db.base_class import Base

# 创建数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 依赖注入函数
def get_db() -> Session:
    """
    获取数据库会话
    使用依赖注入在请求结束后自动关闭会话
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 创建所有表（仅在开发环境使用）
def init_db():
    """
    初始化数据库表
    注意：生产环境应该使用 Alembic 迁移
    """
    Base.metadata.create_all(bind=engine)

# 检查数据库连接
def check_database_connection():
    """
    检查数据库连接是否正常
    """
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False