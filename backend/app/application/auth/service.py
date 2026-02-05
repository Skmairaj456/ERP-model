"""
Load current user with roles and permissions for request context.
Tenant-isolated: only roles/permissions for the user's tenant.
Default role "member" created per tenant with basic permissions.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.auth.models import CurrentUser
from app.domain.auth.permissions import Permission
from app.infrastructure.db.models.user import User
from app.infrastructure.db.models.role import Role
from app.infrastructure.db.models.user_role import UserRole
from app.infrastructure.db.models.role_permission import RolePermission

DEFAULT_MEMBER_ROLE_NAME = "member"
DEFAULT_MEMBER_PERMISSIONS = (
    Permission.TENANT_VIEW,
    Permission.PARTY_VIEW,
    Permission.TRANSACTION_VIEW,
    Permission.PRODUCT_VIEW,
)


async def ensure_default_member_role(session: AsyncSession, tenant_id: UUID) -> Role:
    """Create tenant-scoped 'member' role with basic permissions if not exists. Return the role."""
    result = await session.execute(
        select(Role).where(Role.tenant_id == tenant_id, Role.name == DEFAULT_MEMBER_ROLE_NAME)
    )
    role = result.scalar_one_or_none()
    if role:
        return role
    role = Role(tenant_id=tenant_id, name=DEFAULT_MEMBER_ROLE_NAME)
    session.add(role)
    await session.flush()
    for perm in DEFAULT_MEMBER_PERMISSIONS:
        rp = RolePermission(role_id=role.id, permission=perm)
        session.add(rp)
    await session.flush()
    return role


async def assign_user_to_role(session: AsyncSession, user_id: UUID, role_id: UUID) -> None:
    """Link user to role (idempotent)."""
    result = await session.execute(
        select(UserRole).where(UserRole.user_id == user_id, UserRole.role_id == role_id)
    )
    if result.scalar_one_or_none():
        return
    session.add(UserRole(user_id=user_id, role_id=role_id))
    await session.flush()


async def get_user_role_names(session: AsyncSession, user_id: UUID) -> list[str]:
    """Return role names for a user (for JWT payload)."""
    stmt = (
        select(Role.name)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
    )
    result = await session.execute(stmt)
    return [row[0] for row in result.fetchall()]


async def load_current_user(session: AsyncSession, user: User) -> CurrentUser:
    """
    Load user's role names and resolved permissions (union of all role permissions).
    Returns CurrentUser for request context and RBAC checks.
    """
    role_names = await get_user_role_names(session, user.id)
    role_names = tuple(role_names)

    if not role_names:
        return CurrentUser(
            user_id=user.id,
            tenant_id=user.tenant_id,
            email=user.email,
            roles=(),
            permissions=frozenset(),
        )

    stmt_perms = (
        select(RolePermission.permission)
        .join(Role, Role.id == RolePermission.role_id)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user.id)
        .distinct()
    )
    result_perms = await session.execute(stmt_perms)
    permissions = frozenset(row[0] for row in result_perms.fetchall())

    return CurrentUser(
        user_id=user.id,
        tenant_id=user.tenant_id,
        email=user.email,
        roles=role_names,
        permissions=permissions,
    )
