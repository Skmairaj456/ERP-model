"""
PP ERP — Tenant resolution middleware.
Resolves tenant from X-Tenant-Slug / X-Tenant-ID and sets tenant context for the request.
When DB is unavailable, accepts X-Tenant-Slug: acme as demo tenant.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.config import get_settings
from app.constants import DEMO_TENANT_ID
from app.infrastructure.db.session import (
    get_async_session_factory,
    set_tenant_id,
    get_db_available,
)
from app.core.tenant import resolve_tenant


class TenantResolutionMiddleware(BaseHTTPMiddleware):
    """
    Resolve tenant from request headers and set tenant context.
    Skip paths that don't need tenant (e.g. /health, /docs).
    When DB unavailable, treat X-Tenant-Slug: acme as demo tenant.
    """

    skip_paths = ("/", "/health", "/docs", "/redoc", "/openapi.json", "/api/v1/db-status")

    async def dispatch(self, request: Request, call_next):
        # Exact match for root; prefix match for the rest (so "/" does not match all paths)
        if request.url.path == "/" or any(
            request.url.path.startswith(p) for p in self.skip_paths if p != "/"
        ):
            return await call_next(request)

        if not get_db_available():
            # Demo mode: accept acme without DB
            slug = request.headers.get(get_settings().tenant_header_slug)
            if slug and slug.strip().lower() == "acme":
                set_tenant_id(DEMO_TENANT_ID)
            else:
                set_tenant_id(None)
            return await call_next(request)

        try:
            factory = get_async_session_factory()
            async with factory() as session:
                tenant = await resolve_tenant(session, request)
                if tenant:
                    set_tenant_id(tenant.id)
                else:
                    set_tenant_id(None)
        except Exception:
            set_tenant_id(None)

        return await call_next(request)
