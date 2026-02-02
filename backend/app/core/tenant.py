"""
PP ERP — Tenant resolution from request.
Resolve tenant by header (X-Tenant-Slug or X-Tenant-ID) or config default.
"""
from uuid import UUID

from fastapi import Request, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.infrastructure.db.models.tenant import Tenant
from app.infrastructure.db.session import set_tenant_id, get_tenant_id


async def resolve_tenant(
    session: AsyncSession,
    request: Request | None = None,
) -> Tenant | None:
    """
    Resolve current tenant from request headers or config default.
    Returns Tenant model or None if not found / not provided.
    Does NOT set tenant context; caller should call set_tenant_id(tenant.id).
    """
    settings = get_settings()
    slug: str | None = None
    tenant_uuid: UUID | None = None

    if request:
        slug = request.headers.get(settings.tenant_header_slug)
        raw_id = request.headers.get(settings.tenant_header_id)
        if raw_id:
            try:
                tenant_uuid = UUID(raw_id)
            except ValueError:
                pass
    if not slug and not tenant_uuid:
        slug = settings.default_tenant_slug
        if settings.default_tenant_id:
            try:
                tenant_uuid = UUID(settings.default_tenant_id)
            except ValueError:
                pass

    if tenant_uuid:
        result = await session.execute(
            select(Tenant).where(Tenant.id == tenant_uuid)
        )
        return result.scalar_one_or_none()
    if slug:
        result = await session.execute(
            select(Tenant).where(Tenant.slug == slug)
        )
        return result.scalar_one_or_none()
    return None


def set_tenant_context(tenant_id: UUID | None) -> None:
    """Set tenant ID in context var for current request."""
    set_tenant_id(tenant_id)


def get_current_tenant_id() -> UUID | None:
    """Return tenant ID from context (set by middleware/dependency)."""
    return get_tenant_id()
