#!/usr/bin/env python
"""
创建初始数据库迁移
"""
import os
import sys
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).parent))

from alembic.config import Config
from alembic import command

def create_initial_migration():
    """创建初始迁移"""
    alembic_cfg = Config("alembic.ini")
    
    # 生成迁移
    command.revision(
        alembic_cfg,
        autogenerate=True,
        message="Initial migration - create all tables"
    )
    
    print("Initial migration created successfully!")
    print("Run 'alembic upgrade head' to apply the migration.")

if __name__ == "__main__":
    create_initial_migration()