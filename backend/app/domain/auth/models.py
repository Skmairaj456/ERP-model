"""Domain models for auth: current user context with roles and permissions."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class CurrentUser:
    """
    Authenticated user context: id, tenant, roles, and resolved permissions.
    Attached to request/GraphQL context; used by has_permission and guards.
    """
    user_id: UUID
    tenant_id: UUID
    email: str
    roles: tuple[str, ...]
    permissions: frozenset[str]

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions

    def has_any_role(self, *role_names: str) -> bool:
        return any(r in self.roles for r in role_names)
