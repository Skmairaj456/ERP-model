"""
PP ERP — REST v1 router (tenant-scoped routes under /api/v1).
"""
from fastapi import APIRouter

from app.api.v1.rest.routes import tenants, ai_inventory

api_router = APIRouter()
api_router.include_router(tenants.router)
api_router.include_router(ai_inventory.router)
