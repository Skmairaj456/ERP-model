"""
PP ERP — FastAPI application entry point.
Production-ready: env-based config, CORS, security headers, logging, health.
"""
import logging
import sys
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from strawberry.fastapi import GraphQLRouter

from app.api.v1.graphql.schema import schema
from app.api.v1.rest.router import api_router
from app.config import get_settings
from app.core.deps import get_current_user_from_request
from app.core.tenant import set_tenant_context
from app.infrastructure.db.session import get_async_session_factory, init_db, set_db_available
from app.middleware import (
    TenantResolutionMiddleware,
    RequestIdLoggingMiddleware,
    RateLimitMiddleware,
)


def _configure_logging() -> None:
    settings = get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%SZ",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    # Reduce noise from third-party loggers in production
    if settings.environment == "production":
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""

    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Initialize DB and resources on startup; cleanup on shutdown."""
    log = logging.getLogger("app")
    settings = get_settings()
    if not settings.debug and not settings.cors_origins_list:
        log.warning(
            "Production mode with no CORS_ORIGINS set. "
            "Set CORS_ORIGINS to your frontend origin(s) (comma-separated) in .env"
        )
    try:
        await init_db()
        log.info("Database initialized")
    except Exception as e:
        log.warning("DB init failed (tables may not exist): %s", e)
        set_db_available(False)
    yield
    log.info("Shutting down")


def create_app() -> FastAPI:
    _configure_logging()
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="Workflow-first, AI-native ERP — unified data, GraphQL API, multi-tenant",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
    )

    # Security headers first
    app.add_middleware(SecurityHeadersMiddleware)

    # CORS — production: set CORS_ORIGINS to your frontend URL(s)
    origins = settings.cors_origins_list
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    app.add_middleware(TenantResolutionMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestIdLoggingMiddleware)

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    async def get_graphql_context(request: Request) -> dict:
        """Build GraphQL context: request + current_user (with roles/permissions)."""
        current_user = None
        factory = get_async_session_factory()
        async with factory() as session:
            try:
                current_user = await get_current_user_from_request(request, session)
                if current_user:
                    set_tenant_context(current_user.tenant_id)
            finally:
                await session.close()
        return {"request": request, "current_user": current_user}

    graphql_app = GraphQLRouter(
        schema,
        path=settings.graphql_path,
        context_getter=get_graphql_context,
    )
    app.include_router(graphql_app, prefix=settings.api_v1_prefix)

    @app.get("/")
    async def root() -> dict:
        payload: dict = {
            "service": settings.app_name,
            "health": "/health",
            "graphql": f"{settings.api_v1_prefix}{settings.graphql_path}",
        }
        if settings.debug:
            payload["docs"] = "/docs"
        return payload

    @app.get("/health")
    async def health() -> dict:
        from app.infrastructure.db.session import get_db_available
        return {
            "status": "ok",
            "service": settings.app_name,
            "environment": settings.environment,
            "db": "connected" if get_db_available() else "disconnected",
        }

    @app.get("/api/v1/db-status")
    async def db_status() -> dict:
        from app.infrastructure.db.session import get_db_available
        return {"connected": get_db_available()}

    return app


app = create_app()
