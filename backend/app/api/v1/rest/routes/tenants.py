"""
PP ERP — Tenant REST routes (tenant-scoped and admin).
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.deps import get_db, require_tenant, require_user
from app.infrastructure.db.models.tenant import Tenant
from app.infrastructure.db.models.user import User

router = APIRouter(prefix="/tenants", tags=["tenants"])


class TenantResponse(BaseModel):
    id: UUID
    slug: str
    name: str
    plan: str

    class Config:
        from_attributes = True


@router.get("/me", response_model=TenantResponse)
async def get_current_tenant(
    tenant: Tenant = Depends(require_tenant),
    _user: User = Depends(require_user),
) -> TenantResponse:
    """Return the tenant for the current user (requires JWT)."""
    return TenantResponse.model_validate(tenant)


@router.get("/{tenant_id}", response_model=TenantResponse)
async def get_tenant_by_id(
    tenant_id: UUID,
    session: AsyncSession = Depends(get_db),
    current: Tenant = Depends(require_tenant),
    _user: User = Depends(require_user),
) -> TenantResponse:
    """Return tenant by ID. Caller must be in same tenant (current.id == tenant_id)."""
    if current.id != tenant_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return TenantResponse.model_validate(tenant)
