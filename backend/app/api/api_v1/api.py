"""
API路由聚合
"""
from fastapi import APIRouter

# 暂时注释掉cgm路由，先让服务启动
# from app.api.v1.endpoints import cgm

api_router = APIRouter()

# 注册各模块路由
# api_router.include_router(cgm.router, prefix="/cgm", tags=["CGM"])

# 健康检查路由
@api_router.get("/health")
async def api_health():
    return {"status": "ok", "api_version": "v1"}