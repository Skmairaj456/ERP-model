"""
PP ERP — Auth REST routes: login, register (JWT).
Full implementation: User model, password hashing, JWT with user id and tenant.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.auth.service import ensure_default_member_role, assign_user_to_role, get_user_role_names
from app.core.auth import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.core.deps import get_db, require_user
from app.domain.auth.models import CurrentUser
from app.infrastructure.db.models.tenant import Tenant
from app.infrastructure.db.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    tenant_slug: str | None = None  # Which org to log into; required for real auth


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    org_name: str = "My Organization"
    org_slug: str = "my-org"
    name: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    tenant_slug: str | None = None


class UserMeResponse(BaseModel):
    id: str
    email: str
    name: str | None
    tenant_slug: str
    is_active: bool

    class Config:
        from_attributes = True


def _normalize_slug(s: str, max_len: int = 64) -> str:
    slug = (s or "").strip().lower().replace(" ", "-")
    return "".join(c for c in slug if c.isalnum() or c == "-")[:max_len] or "my-org"


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Login with email/password. Requires tenant_slug (org) to resolve user.
    Returns JWT with user id and tenant.
    """
    from app.infrastructure.db.session import get_db_available

    tenant_slug = (body.tenant_slug or "").strip() or "acme"

    if not get_db_available():
        raise HTTPException(
            status_code=503,
            detail="Database unavailable. Cannot authenticate.",
        )

    # Resolve tenant
    result = await session.execute(select(Tenant).where(Tenant.slug == tenant_slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Find user by email + tenant
    result = await session.execute(
        select(User).where(
            User.tenant_id == tenant.id,
            User.email == body.email.lower(),
        )
    )
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    roles = await get_user_role_names(session, user.id)
    token = create_access_token(
        sub=str(user.id),
        tenant_slug=tenant.slug,
        tenant_id=str(tenant.id),
        email=user.email,
        roles=roles,
    )
    return TokenResponse(access_token=token, tenant_slug=tenant.slug)


@router.post("/register", response_model=TokenResponse)
async def register(
    body: RegisterRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Register: create org (tenant) and user with hashed password. Returns JWT.
    If tenant slug already exists, only create user in that tenant (email must be unique per tenant).
    """
    from app.infrastructure.db.session import get_db_available

    if not get_db_available():
        raise HTTPException(
            status_code=503,
            detail="Database unavailable. Cannot register.",
        )

    slug = _normalize_slug(body.org_slug or body.org_name) or "my-org"
    org_name = (body.org_name or "My Organization").strip() or "My Organization"

    result = await session.execute(select(Tenant).where(Tenant.slug == slug))
    existing_tenant = result.scalar_one_or_none()

    if existing_tenant:
        tenant = existing_tenant
        # Check user doesn't already exist in this tenant
        result = await session.execute(
            select(User).where(
                User.tenant_id == tenant.id,
                User.email == body.email.lower(),
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=400,
                detail="A user with this email already exists in this organization.",
            )
    else:
        tenant = Tenant(
            slug=slug,
            name=org_name,
            plan="starter",
        )
        session.add(tenant)
        await session.flush()

    password_hash = hash_password(body.password)
    user = User(
        tenant_id=tenant.id,
        email=body.email.lower(),
        password_hash=password_hash,
        name=(body.name or "").strip() or None,
        is_active=True,
    )
    session.add(user)
    await session.flush()

    member_role = await ensure_default_member_role(session, tenant.id)
    await assign_user_to_role(session, user.id, member_role.id)

    roles = await get_user_role_names(session, user.id)
    token = create_access_token(
        sub=str(user.id),
        tenant_slug=tenant.slug,
        tenant_id=str(tenant.id),
        email=user.email,
        roles=roles,
    )
    return TokenResponse(access_token=token, tenant_slug=tenant.slug)


@router.get("/me", response_model=UserMeResponse)
async def get_current_user_me(
    session: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_user),
) -> UserMeResponse:
    """Return current authenticated user. Requires valid JWT."""
    res_tenant = await session.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = res_tenant.scalar_one_or_none()
    tenant_slug = tenant.slug if tenant else ""
    res_user = await session.execute(select(User).where(User.id == current_user.user_id))
    user = res_user.scalar_one_or_none()
    return UserMeResponse(
        id=str(current_user.user_id),
        email=current_user.email,
        name=user.name if user else None,
        tenant_slug=tenant_slug,
        is_active=user.is_active if user else False,
    )
