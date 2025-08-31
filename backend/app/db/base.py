from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from app.core.config import settings
from app.db.base_class import Base

# Import all models here to ensure they are registered with SQLAlchemy
from app.models.user import User
from app.models.body_metrics import BodyMetrics, GlucoseRecord
from app.models.cgm import (
    CGMDevice, 
    CGMGlucoseReading,
    CGMHourlyStat,
    CGMDailyStat,
    GlucoseAlert
)

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)