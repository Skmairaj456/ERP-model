"""
PP ERP — FastAPI dependencies for multi-tenancy, DB session, and auth.
Use these in route handlers and GraphQL context.
Tenant context is set by TenantResolutionMiddleware or by auth (JWT).
When DB is unavailable, demo tenant (acme) is returned without hitting DB.
"""
from collections.abc import AsyncGenerator
from uuid import UUID
from types import SimpleNamespace

from fastapi import Depends, Request, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import DEMO_TENANT_ID
from app.core.auth import decode_access_token, get_sub_as_uuid
from app.domain.auth.models import CurrentUser
from app.application.auth.service import load_current_user
from app.infrastructure.db.session import get_async_session_factory, get_db_available
from app.infrastructure.db.models.tenant import Tenant
from app.infrastructure.db.models.user import User
from app.core.tenant import resolve_tenant, set_tenant_context, get_current_tenant_id

# Demo tenant returned when DB is down and X-Tenant-Slug: acme is sent
DemoTenant = SimpleNamespace(
    id=DEMO_TENANT_ID,
    slug="acme",
    name="Acme Inc",
    plan="starter",
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield async DB session. Commits on success, rolls back on error. One session per request."""
    factory = get_async_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_tenant_from_request(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> Tenant | None:
    """
    Resolve tenant from request (header or config default) and set tenant context.
    Use when middleware is not used (e.g. tests). Otherwise tenant is set by middleware.
    Returns Tenant or None.
    """
    tenant = await resolve_tenant(session, request)
    if tenant:
        set_tenant_context(tenant.id)
    else:
        set_tenant_context(None)
    return tenant


async def get_current_tenant_optional(
    session: AsyncSession = Depends(get_db),
) -> Tenant | None:
    """Load current tenant from context (set by middleware). Returns demo tenant when DB down and slug acme."""
    tenant_id = get_current_tenant_id()
    if not tenant_id:
        return None
    if not get_db_available() and tenant_id == DEMO_TENANT_ID:
        return DemoTenant  # type: ignore[return-value]
    result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
    return result.scalar_one_or_none()


async def require_tenant(
    tenant: Tenant | None = Depends(get_current_tenant_optional),
) -> Tenant:
    """Dependency that raises 403 when no tenant in context. Use for tenant-scoped routes."""
    if tenant is None:
        raise HTTPException(
            status_code=403,
            detail="Tenant required. Set X-Tenant-Slug or X-Tenant-ID header.",
        )
    return tenant


def get_tenant_id_dep() -> UUID | None:
    """Return current tenant ID from context (no DB). For use in GraphQL resolvers."""
    return get_current_tenant_id()


# ----- Auth (JWT) -----


def _get_bearer_token(request: Request) -> str | None:
    """Extract Bearer token from Authorization header."""
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        return None
    return auth[7:].strip() or None


async def get_current_user_optional(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> CurrentUser | None:
    """
    Validate JWT and load current user with roles and permissions.
    Returns None if no/invalid token. Sets tenant context when valid.
    """
    token = _get_bearer_token(request)
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    user_id = get_sub_as_uuid(payload)
    if not user_id:
        return None
    if not get_db_available():
        return None
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        return None
    set_tenant_context(user.tenant_id)
    current = await load_current_user(session, user)
    return current


async def require_user(
    current_user: CurrentUser | None = Depends(get_current_user_optional),
) -> CurrentUser:
    """Dependency that raises 401 when no valid JWT. Returns CurrentUser with roles/permissions."""
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated. Provide a valid Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return current_user


def require_permission_dep(permission: str):
    """Dependency factory: require auth + permission. Use as Depends(require_permission_dep(Permission.X))."""

    async def _inner(current_user: CurrentUser = Depends(require_user)) -> CurrentUser:
        from app.application.auth.guards import require_permission
        require_permission(current_user, permission)
        return current_user

    return _inner


async def get_current_user_from_request(
    request: Request,
    session: AsyncSession,
) -> CurrentUser | None:
    """
    Build CurrentUser from request (JWT) and session. For use in GraphQL context getter.
    Does not set tenant context; caller may set it from current_user.tenant_id if needed.
    """
    token = _get_bearer_token(request)
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    user_id = get_sub_as_uuid(payload)
    if not user_id:
        return None
    if not get_db_available():
        return None
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        return None
    return await load_current_user(session, user)
