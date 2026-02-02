"""
PP ERP — Async SQLAlchemy engine and session factory.
Tenant context is set per-request; session uses it for scoping.
"""
from collections.abc import AsyncGenerator
from contextvars import ContextVar
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import get_settings
from app.infrastructure.db.base import Base

# Import models so they are registered with Base.metadata (for create_all / Alembic)
from app.infrastructure.db import models  # noqa: F401

# Tenant ID for current request (set by middleware / GraphQL context)
tenant_context: ContextVar[Optional[UUID]] = ContextVar("tenant_id", default=None)

# Set to False when init_db fails (e.g. DNS); app returns demo data when True DB unavailable
db_available: bool = True


def get_db_available() -> bool:
    return db_available


def set_db_available(value: bool) -> None:
    global db_available
    db_available = value


_engine = None
_async_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            echo=settings.database_echo,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
    return _engine


def get_async_session_factory() -> async_sessionmaker[AsyncSession]:
    global _async_session_factory
    if _async_session_factory is None:
        _async_session_factory = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
    return _async_session_factory


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency: yields async session. Tenant is applied via context or filters."""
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


async def init_db() -> None:
    """Create tables (for dev). In production use Alembic migrations."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def set_tenant_id(tenant_id: Optional[UUID]) -> None:
    tenant_context.set(tenant_id)


def get_tenant_id() -> Optional[UUID]:
    return tenant_context.get()
